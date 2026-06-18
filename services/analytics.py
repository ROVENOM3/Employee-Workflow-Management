"""
services/analytics.py — Productivity Analytics Engine
Computes all report metrics using SQLAlchemy queries.
"""
from datetime import date, timedelta
from sqlalchemy import func, case

from models import db
from models.task import Task
from models.employee import Employee
from models.department import Department


def get_top_performers(limit=10):
    """
    Top employees by completion RATE (not raw count).
    Uses task_assignments so group tasks count for all members.
    Requires at least 3 assigned tasks to qualify.
    Returns list of dicts with name, dept, completed_tasks, completion_rate.
    """
    from models.task_assignment import TaskAssignment
    from sqlalchemy import cast, Float

    rows = (
        db.session.query(
            Employee.emp_id,
            Employee.name,
            Department.department_name,
            func.count(case((Task.status == "Completed", Task.task_id))).label("completed"),
            func.count(Task.task_id).label("total"),
        )
        .join(TaskAssignment, TaskAssignment.emp_id == Employee.emp_id)
        .join(Task, Task.task_id == TaskAssignment.task_id)
        .outerjoin(Department, Department.department_id == Employee.department_id)
        .group_by(Employee.emp_id, Employee.name, Department.department_name)
        .having(func.count(Task.task_id) >= 3)   # min 3 tasks to be eligible
        .order_by(
            # Primary: highest completion rate
            (func.count(case((Task.status == "Completed", Task.task_id))) * 100.0 /
             func.count(Task.task_id)).desc(),
            # Secondary: most completed tasks (tiebreaker)
            func.count(case((Task.status == "Completed", Task.task_id))).desc(),
        )
        .limit(limit)
        .all()
    )

    result = []
    for r in rows:
        rate = round((r.completed / r.total) * 100, 1) if r.total > 0 else 0
        result.append({
            "emp_id": r.emp_id,
            "name": r.name,
            "department": r.department_name or "N/A",
            "completed_tasks": r.completed,
            "total_tasks": r.total,
            "completion_rate": rate,
        })
    return result


def get_dept_performance():
    """
    Department-wise task performance metrics.
    Returns list of dicts.
    """
    rows = (
        db.session.query(
            Department.department_name,
            func.count(Task.task_id).label("total"),
            func.count(case((Task.status == "Completed", Task.task_id))).label("completed"),
            func.count(case((Task.status == "Delayed", Task.task_id))).label("delayed"),
        )
        .join(Employee, Employee.department_id == Department.department_id)
        .join(Task, Task.emp_id == Employee.emp_id)
        .group_by(Department.department_name)
        .order_by(func.count(case((Task.status == "Completed", Task.task_id))).desc())
        .all()
    )

    result = []
    for r in rows:
        rate = round((r.completed / r.total) * 100, 1) if r.total > 0 else 0
        result.append({
            "department": r.department_name,
            "total_tasks": r.total,
            "completed": r.completed,
            "delayed": r.delayed,
            "completion_rate": rate,
        })
    return result


def get_delayed_task_employees(limit=10):
    """Employees with the most delayed tasks."""
    rows = (
        db.session.query(
            Employee.emp_id,
            Employee.name,
            Department.department_name,
            func.count(Task.task_id).label("delayed_count"),
        )
        .join(Task, Task.emp_id == Employee.emp_id)
        .outerjoin(Department, Department.department_id == Employee.department_id)
        .filter(Task.status == "Delayed")
        .group_by(Employee.emp_id, Employee.name, Department.department_name)
        .order_by(func.count(Task.task_id).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "emp_id": r.emp_id,
            "name": r.name,
            "department": r.department_name or "N/A",
            "delayed_count": r.delayed_count,
        }
        for r in rows
    ]


def get_workload_distribution(limit=15):
    """Active task count per employee (for workload balancing view)."""
    rows = (
        db.session.query(
            Employee.emp_id,
            Employee.name,
            Department.department_name,
            func.count(Task.task_id).label("active_tasks"),
        )
        .join(Task, Task.emp_id == Employee.emp_id)
        .outerjoin(Department, Department.department_id == Employee.department_id)
        .filter(Task.status.in_(["Pending", "In Progress"]))
        .group_by(Employee.emp_id, Employee.name, Department.department_name)
        .order_by(func.count(Task.task_id).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "emp_id": r.emp_id,
            "name": r.name,
            "department": r.department_name or "N/A",
            "active_tasks": r.active_tasks,
        }
        for r in rows
    ]


def get_avg_completion_time():
    """
    Average days from assigned_date to completion per department.
    (Approximated using updated_at for completed tasks)
    """
    rows = (
        db.session.query(
            Department.department_name,
            func.avg(
                func.datediff(Task.updated_at, Task.assigned_date)
            ).label("avg_days"),
        )
        .join(Employee, Employee.department_id == Department.department_id)
        .join(Task, Task.emp_id == Employee.emp_id)
        .filter(Task.status == "Completed")
        .filter(Task.assigned_date.isnot(None))
        .group_by(Department.department_name)
        .all()
    )
    return [
        {
            "department": r.department_name,
            "avg_days": round(float(r.avg_days), 1) if r.avg_days else 0,
        }
        for r in rows
    ]


def get_monthly_productivity():
    """
    Completed and assigned tasks per month for last 12 months.
    Always returns 12 entries (fills zeros for missing months).
    """
    from datetime import date, timedelta
    today = date.today()

    # Build a 12-month label list (newest last)
    months = []
    for i in range(11, -1, -1):
        # First day of each past month
        month_date = (today.replace(day=1) - timedelta(days=i * 28)).replace(day=1)
        months.append(month_date.strftime("%Y-%m"))
    # De-duplicate and keep order
    seen = set()
    ordered_months = []
    for m in months:
        if m not in seen:
            seen.add(m)
            ordered_months.append(m)
    ordered_months = sorted(set(ordered_months))[-12:]

    # Completed tasks per month
    from sqlalchemy import func
    completed_rows = (
        db.session.query(
            func.date_format(Task.assigned_date, "%Y-%m").label("month"),
            func.count(Task.task_id).label("cnt"),
        )
        .filter(Task.status == "Completed")
        .filter(Task.assigned_date.isnot(None))
        .group_by("month")
        .all()
    )
    completed_map = {r.month: r.cnt for r in completed_rows}

    # Total assigned per month
    assigned_rows = (
        db.session.query(
            func.date_format(Task.assigned_date, "%Y-%m").label("month"),
            func.count(Task.task_id).label("cnt"),
        )
        .filter(Task.assigned_date.isnot(None))
        .group_by("month")
        .all()
    )
    assigned_map = {r.month: r.cnt for r in assigned_rows}

    return [
        {
            "month": m,
            "completed": completed_map.get(m, 0),
            "assigned": assigned_map.get(m, 0),
        }
        for m in ordered_months
    ]


def get_completion_rates():
    """Overall task completion rates per employee (for analytics table)."""
    rows = (
        db.session.query(
            Employee.emp_id,
            Employee.name,
            Department.department_name,
            func.count(Task.task_id).label("total"),
            func.count(case((Task.status == "Completed", Task.task_id))).label("completed"),
        )
        .join(Task, Task.emp_id == Employee.emp_id)
        .outerjoin(Department, Department.department_id == Employee.department_id)
        .group_by(Employee.emp_id, Employee.name, Department.department_name)
        .order_by(Employee.name)
        .limit(50)
        .all()
    )
    result = []
    for r in rows:
        rate = round((r.completed / r.total) * 100, 1) if r.total > 0 else 0
        result.append({
            "emp_id": r.emp_id,
            "name": r.name,
            "department": r.department_name or "N/A",
            "total": r.total,
            "completed": r.completed,
            "rate": rate,
        })
    return result
