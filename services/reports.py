"""
services/reports.py -- Excel (.xlsx) Export Report Generator
Exports employee, task, department, and delayed-task reports as proper
Excel files with auto-sized columns and styled headers.
"""
import io
from datetime import date, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from models.employee import Employee
from models.task import Task
from models.department import Department
from models.task_assignment import TaskAssignment


# ── Style constants ────────────────────────────────────────────────────────────
HEADER_FILL  = PatternFill("solid", fgColor="4F46E5")   # indigo
HEADER_FONT  = Font(bold=True, color="FFFFFF", size=11)
BODY_FONT    = Font(size=10)
CENTER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=False)
LEFT_ALIGN   = Alignment(horizontal="left",   vertical="center")
THIN_BORDER  = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)
ALT_FILL = PatternFill("solid", fgColor="EEF2FF")   # light indigo stripe


def _build_wb(title: str, headers: list, rows: list) -> io.BytesIO:
    """
    Build a styled .xlsx workbook from headers + rows list.
    Returns an in-memory BytesIO buffer ready for send_file().
    """
    wb = Workbook()
    ws = wb.active
    ws.title = title
    ws.freeze_panes = "A2"     # freeze header row

    # ── Write header row ─────────────────────────────────────────────────
    ws.append(headers)
    header_row = ws[1]
    for cell in header_row:
        cell.fill      = HEADER_FILL
        cell.font      = HEADER_FONT
        cell.alignment = CENTER_ALIGN
        cell.border    = THIN_BORDER

    # ── Write data rows ──────────────────────────────────────────────────
    for row_idx, row_data in enumerate(rows, start=2):
        ws.append(row_data)
        fill = ALT_FILL if row_idx % 2 == 0 else None
        for col_idx, cell in enumerate(ws[row_idx], start=1):
            cell.font      = BODY_FONT
            cell.border    = THIN_BORDER
            cell.alignment = LEFT_ALIGN
            if fill:
                cell.fill  = fill

    # ── Auto-size columns ────────────────────────────────────────────────
    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = 0
        col_letter = get_column_letter(col_idx)
        for cell in col_cells:
            try:
                cell_len = len(str(cell.value)) if cell.value is not None else 0
                max_len  = max(max_len, cell_len)
            except Exception:
                pass
        # Add padding; cap at 60 chars
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

    # ── Row height ───────────────────────────────────────────────────────
    ws.row_dimensions[1].height = 20
    for row_idx in range(2, ws.max_row + 1):
        ws.row_dimensions[row_idx].height = 16

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _fmt_date(d) -> str:
    """Return date as DD-MM-YYYY string (plain text — never shows ####)."""
    if d is None:
        return ""
    if isinstance(d, (date, datetime)):
        return d.strftime("%d-%m-%Y")
    return str(d)


def _get_task_assignees(task_id: int) -> str:
    """Comma-separated names of all employees assigned to a task."""
    assignments = (
        TaskAssignment.query
        .filter_by(task_id=task_id)
        .join(Employee, Employee.emp_id == TaskAssignment.emp_id)
        .all()
    )
    names = [a.employee.name for a in assignments if a.employee]
    return ", ".join(names) if names else "Unassigned"


# ── Public export functions ────────────────────────────────────────────────────

def export_employee_report() -> io.BytesIO:
    """XLSX with all employee records (no Phone column)."""
    headers = [
        "Emp ID", "Name", "Email", "Department",
        "Designation", "Joining Date", "Total Tasks", "Completed Tasks"
    ]
    employees = Employee.query.order_by(Employee.emp_id).all()
    rows = []
    for e in employees:
        rows.append([
            e.emp_id,
            e.name,
            e.email,
            e.department.department_name if e.department else "N/A",
            e.designation or "",
            _fmt_date(e.joining_date),
            e.total_task_count,
            e.completed_task_count,
        ])
    return _build_wb("Employees", headers, rows)


def export_task_report() -> io.BytesIO:
    """XLSX with all task records, including all assigned employees."""
    headers = [
        "Task ID", "Task Name", "Assigned Employees", "Department",
        "Priority", "Status", "Assigned Date", "Deadline", "Is Overdue"
    ]
    tasks = Task.query.order_by(Task.task_id).all()
    rows = []
    for t in tasks:
        assignees = _get_task_assignees(t.task_id)
        emp  = t.employee
        dept = emp.department.department_name if (emp and emp.department) else "N/A"
        rows.append([
            t.task_id,
            t.task_name,
            assignees,
            dept,
            t.priority,
            t.status,
            _fmt_date(t.assigned_date),
            _fmt_date(t.deadline),
            "Yes" if t.is_overdue else "No",
        ])
    return _build_wb("Tasks", headers, rows)


def export_dept_report() -> io.BytesIO:
    """XLSX with department-level productivity."""
    from services.analytics import get_dept_performance
    headers = ["Department", "Total Tasks", "Completed", "Delayed", "Completion Rate (%)"]
    data = get_dept_performance()
    rows = [
        [d["department"], d["total_tasks"], d["completed"],
         d["delayed"], d["completion_rate"]]
        for d in data
    ]
    return _build_wb("Department Productivity", headers, rows)


def export_delayed_report() -> io.BytesIO:
    """XLSX with all delayed tasks, all assigned employees, and deadline."""
    headers = [
        "Task ID", "Task Name", "Assigned Employees", "Department",
        "Priority", "Deadline", "Days Overdue"
    ]
    tasks = Task.query.filter_by(status="Delayed").order_by(Task.task_id).all()
    rows = []
    for t in tasks:
        assignees = _get_task_assignees(t.task_id)
        emp  = t.employee
        dept = emp.department.department_name if (emp and emp.department) else "N/A"
        overdue_days = (date.today() - t.deadline).days if t.deadline else "N/A"
        rows.append([
            t.task_id,
            t.task_name,
            assignees,
            dept,
            t.priority,
            _fmt_date(t.deadline),
            overdue_days,
        ])
    return _build_wb("Delayed Tasks", headers, rows)
