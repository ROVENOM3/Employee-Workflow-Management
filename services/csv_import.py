"""
services/csv_import.py — Bulk CSV Import Service
Efficiently imports large CSV files (100k+ rows) using chunked inserts.
"""
import csv
import io
import logging
from datetime import datetime, date

from models import db
from models.employee import Employee
from models.department import Department
from models.task import Task

logger = logging.getLogger(__name__)

VALID_PRIORITIES = {"Low", "Medium", "High"}
VALID_STATUSES = {"Pending", "In Progress", "Completed", "Delayed"}
CHUNK_SIZE = 5000


def import_csv_from_path(filepath: str) -> dict:
    """
    Import workflow CSV from a file path.
    Expected CSV columns:
        emp_name, emp_email, department, designation, joining_date, phone,
        task_name, description, priority, status, assigned_date, deadline
    Returns summary dict with counts.
    """
    results = {"imported": 0, "skipped": 0, "errors": []}

    # Cache department lookup to avoid per-row queries
    dept_cache = {d.department_name: d.department_id
                  for d in Department.query.all()}

    chunk = []

    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for i, row in enumerate(reader):
            try:
                parsed = _parse_row(row, dept_cache)
                if parsed:
                    chunk.append(parsed)
                else:
                    results["skipped"] += 1

                if len(chunk) >= CHUNK_SIZE:
                    _flush_chunk(chunk, results)
                    chunk.clear()

            except Exception as e:
                results["skipped"] += 1
                if len(results["errors"]) < 20:
                    results["errors"].append(f"Row {i+2}: {str(e)}")

    # Flush remaining
    if chunk:
        _flush_chunk(chunk, results)

    return results


def import_csv_from_stream(file_stream, filename: str) -> dict:
    """Import CSV from an uploaded file object (Flask request.files)."""
    results = {"imported": 0, "skipped": 0, "errors": []}
    dept_cache = {d.department_name: d.department_id
                  for d in Department.query.all()}

    chunk = []
    content = file_stream.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))

    for i, row in enumerate(reader):
        try:
            parsed = _parse_row(row, dept_cache)
            if parsed:
                chunk.append(parsed)
            else:
                results["skipped"] += 1

            if len(chunk) >= CHUNK_SIZE:
                _flush_chunk(chunk, results)
                chunk.clear()
        except Exception as e:
            results["skipped"] += 1
            if len(results["errors"]) < 20:
                results["errors"].append(f"Row {i+2}: {str(e)}")

    if chunk:
        _flush_chunk(chunk, results)

    return results


def _parse_row(row: dict, dept_cache: dict):
    """
    Parse a single CSV row into (employee_data, task_data) or None if invalid.
    """
    emp_email = (row.get("emp_email") or "").strip()
    task_name = (row.get("task_name") or "").strip()

    if not emp_email or not task_name:
        return None

    dept_name = (row.get("department") or "General").strip()
    dept_id = dept_cache.get(dept_name)
    if not dept_id:
        # Auto-create department
        dept = Department(department_name=dept_name)
        db.session.add(dept)
        db.session.flush()
        dept_cache[dept_name] = dept.department_id
        dept_id = dept.department_id

    priority = (row.get("priority") or "Medium").strip()
    if priority not in VALID_PRIORITIES:
        priority = "Medium"

    status = (row.get("status") or "Pending").strip()
    if status not in VALID_STATUSES:
        status = "Pending"

    return {
        "emp_email": emp_email,
        "emp_name": (row.get("emp_name") or "Unknown").strip(),
        "dept_id": dept_id,
        "designation": (row.get("designation") or "").strip(),
        "phone": (row.get("phone") or "").strip(),
        "joining_date": _parse_date(row.get("joining_date")),
        "task_name": task_name,
        "description": (row.get("description") or "").strip(),
        "priority": priority,
        "status": status,
        "assigned_date": _parse_date(row.get("assigned_date")),
        "deadline": _parse_date(row.get("deadline")),
    }


def _flush_chunk(chunk: list, results: dict):
    """Bulk upsert a chunk of parsed rows into the database."""
    try:
        # Build email → emp_id cache for this chunk
        emails = [r["emp_email"] for r in chunk]
        existing = {e.email: e for e in Employee.query.filter(
            Employee.email.in_(emails)).all()}

        emp_rows = []
        task_rows = []

        for r in chunk:
            emp = existing.get(r["emp_email"])
            if not emp:
                emp = Employee(
                    name=r["emp_name"],
                    email=r["emp_email"],
                    department_id=r["dept_id"],
                    designation=r["designation"],
                    joining_date=r["joining_date"],
                    phone=r["phone"],
                )
                db.session.add(emp)
                emp_rows.append(emp)

        # Flush to get emp_ids
        db.session.flush()

        # Refresh cache
        existing = {e.email: e for e in Employee.query.filter(
            Employee.email.in_(emails)).all()}

        for r in chunk:
            emp = existing.get(r["emp_email"])
            if emp:
                task = Task(
                    emp_id=emp.emp_id,
                    task_name=r["task_name"],
                    description=r["description"],
                    priority=r["priority"],
                    status=r["status"],
                    assigned_date=r["assigned_date"],
                    deadline=r["deadline"],
                )
                db.session.add(task)
                task_rows.append(task)

        db.session.commit()
        results["imported"] += len(task_rows)
        logger.info(f"Flushed chunk: {len(task_rows)} tasks imported.")

    except Exception as e:
        db.session.rollback()
        results["errors"].append(f"Chunk flush error: {str(e)}")
        logger.error(f"Chunk import error: {e}")


def _parse_date(val):
    """Attempt to parse a date string in multiple formats."""
    if not val:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(val).strip(), fmt).date()
        except ValueError:
            continue
    return None
