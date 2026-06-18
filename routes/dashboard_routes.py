"""
routes/dashboard_routes.py — Dashboard Blueprint
Returns KPI stats and chart data for the main dashboard.
"""
from datetime import date, timedelta
from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from sqlalchemy import func

from models import db
from models.task import Task
from models.employee import Employee
from models.department import Department

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard_home():
    """Render the main dashboard with KPI summary."""
    stats = _get_kpi_stats()
    return render_template("dashboard.html", stats=stats)


@dashboard_bp.route("/api/dashboard/kpi")
@login_required
def api_kpi():
    """JSON endpoint for KPI stats (AJAX refresh)."""
    return jsonify(_get_kpi_stats())


@dashboard_bp.route("/api/dashboard/tasks-by-status")
@login_required
def api_tasks_by_status():
    """Chart data: task counts grouped by status."""
    rows = (
        db.session.query(Task.status, func.count(Task.task_id))
        .group_by(Task.status)
        .all()
    )
    labels = [r[0] for r in rows]
    data = [r[1] for r in rows]
    colors = {
        "Pending": "#6c757d",
        "In Progress": "#0d6efd",
        "Completed": "#198754",
        "Delayed": "#dc3545",
    }
    bg_colors = [colors.get(l, "#adb5bd") for l in labels]
    return jsonify({"labels": labels, "data": data, "colors": bg_colors})


@dashboard_bp.route("/api/dashboard/dept-tasks")
@login_required
def api_dept_tasks():
    """Chart data: task counts per department (bar chart)."""
    rows = (
        db.session.query(Department.department_name, func.count(Task.task_id))
        .join(Employee, Employee.department_id == Department.department_id)
        .join(Task, Task.emp_id == Employee.emp_id)
        .group_by(Department.department_name)
        .order_by(func.count(Task.task_id).desc())
        .limit(10)
        .all()
    )
    return jsonify({
        "labels": [r[0] for r in rows],
        "data": [r[1] for r in rows],
    })


@dashboard_bp.route("/api/dashboard/monthly-trend")
@login_required
def api_monthly_trend():
    """Chart data: tasks per month for last 18 months, grouped by status."""
    cutoff = date.today() - timedelta(days=548)  # ~18 months

    # Completed tasks by month (using assigned_date spread across months)
    completed = (
        db.session.query(
            func.date_format(Task.assigned_date, "%Y-%m").label("month"),
            func.count(Task.task_id)
        )
        .filter(Task.status == "Completed")
        .filter(Task.assigned_date >= cutoff)
        .group_by("month")
        .order_by("month")
        .all()
    )

    # All tasks by month (to show total workload trend)
    total_by_month = (
        db.session.query(
            func.date_format(Task.assigned_date, "%Y-%m").label("month"),
            func.count(Task.task_id)
        )
        .filter(Task.assigned_date >= cutoff)
        .group_by("month")
        .order_by("month")
        .all()
    )

    # Build a unified month list
    all_months = sorted(set(r[0] for r in completed) | set(r[0] for r in total_by_month))
    comp_map  = {r[0]: r[1] for r in completed}
    total_map = {r[0]: r[1] for r in total_by_month}

    return jsonify({
        "labels":    all_months,
        "data":      [comp_map.get(m, 0)  for m in all_months],
        "totalData": [total_map.get(m, 0) for m in all_months],
    })


# ── Internal helper ────────────────────────────────────────────────────────────
def _get_kpi_stats():
    """Aggregate KPI metrics for the dashboard cards."""
    total_employees = Employee.query.count()
    total_tasks = Task.query.count()
    active_tasks = Task.query.filter(
        Task.status.in_(["Pending", "In Progress"])
    ).count()
    completed_tasks = Task.query.filter_by(status="Completed").count()

    # Auto-mark overdue tasks as Delayed
    overdue = (
        Task.query
        .filter(Task.deadline < date.today())
        .filter(Task.status.notin_(["Completed", "Delayed"]))
        .all()
    )
    for t in overdue:
        t.status = "Delayed"
    if overdue:
        db.session.commit()

    delayed_tasks = Task.query.filter_by(status="Delayed").count()

    productivity = (
        round((completed_tasks / total_tasks) * 100, 1)
        if total_tasks > 0 else 0
    )

    return {
        "total_employees": total_employees,
        "total_tasks": total_tasks,
        "active_tasks": active_tasks,
        "completed_tasks": completed_tasks,
        "delayed_tasks": delayed_tasks,
        "productivity": productivity,
    }
