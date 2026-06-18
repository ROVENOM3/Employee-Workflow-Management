"""
services/workload.py — Workload Balancer Service
Recommends least-loaded employee when creating a new task.
"""
from sqlalchemy import func
from models import db
from models.employee import Employee
from models.task import Task


def get_least_loaded_employee():
    """
    Return the Employee with the fewest active (Pending / In Progress) tasks.
    Ties are broken by emp_id (first added).
    """
    subq = (
        db.session.query(
            Task.emp_id,
            func.count(Task.task_id).label("active_count"),
        )
        .filter(Task.status.in_(["Pending", "In Progress"]))
        .group_by(Task.emp_id)
        .subquery()
    )

    result = (
        db.session.query(Employee, subq.c.active_count)
        .outerjoin(subq, Employee.emp_id == subq.c.emp_id)
        .order_by(
            func.coalesce(subq.c.active_count, 0).asc(),
            Employee.emp_id.asc()
        )
        .first()
    )

    if result:
        employee, count = result
        return employee
    return None


def get_workload_summary():
    """
    Return a list of (employee, active_task_count) tuples, ordered by count ascending.
    Useful for workload balancing view.
    """
    subq = (
        db.session.query(
            Task.emp_id,
            func.count(Task.task_id).label("active_count"),
        )
        .filter(Task.status.in_(["Pending", "In Progress"]))
        .group_by(Task.emp_id)
        .subquery()
    )

    rows = (
        db.session.query(Employee, func.coalesce(subq.c.active_count, 0).label("count"))
        .outerjoin(subq, Employee.emp_id == subq.c.emp_id)
        .order_by(func.coalesce(subq.c.active_count, 0).asc())
        .all()
    )

    return [(emp, count) for emp, count in rows]
