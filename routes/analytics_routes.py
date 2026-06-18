"""
routes/analytics_routes.py — Analytics & Reports Blueprint
Productivity reports, delayed tasks, workload distribution.
"""
from flask import Blueprint, render_template, jsonify, request, send_file, flash, redirect, url_for
from flask_login import login_required

from services.analytics import (
    get_top_performers,
    get_dept_performance,
    get_delayed_task_employees,
    get_workload_distribution,
    get_avg_completion_time,
    get_monthly_productivity,
    get_completion_rates,
)
from services.reports import (
    export_employee_report,
    export_task_report,
    export_dept_report,
    export_delayed_report,
)

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@analytics_bp.route("/")
@login_required
def analytics_home():
    """Render analytics dashboard page."""
    top_performers = get_top_performers(limit=10)
    dept_perf = get_dept_performance()
    delayed_employees = get_delayed_task_employees(limit=10)
    workload = get_workload_distribution(limit=15)
    avg_time = get_avg_completion_time()
    monthly = get_monthly_productivity()
    completion_rates = get_completion_rates()

    return render_template(
        "analytics.html",
        top_performers=top_performers,
        dept_perf=dept_perf,
        delayed_employees=delayed_employees,
        workload=workload,
        avg_time=avg_time,
        monthly=monthly,
        completion_rates=completion_rates,
    )


# ── JSON API Endpoints for charts ─────────────────────────────────────────────

@analytics_bp.route("/api/top-performers")
@login_required
def api_top_performers():
    return jsonify(get_top_performers(limit=10))


@analytics_bp.route("/api/dept-performance")
@login_required
def api_dept_performance():
    return jsonify(get_dept_performance())


@analytics_bp.route("/api/workload")
@login_required
def api_workload():
    return jsonify(get_workload_distribution(limit=15))


@analytics_bp.route("/api/monthly-productivity")
@login_required
def api_monthly_productivity():
    return jsonify(get_monthly_productivity())


# ── Reports Page ──────────────────────────────────────────────────────────────

@analytics_bp.route("/import-csv", methods=["POST"])
@login_required
def import_csv():
    """Handle CSV file upload and bulk import."""
    from services.csv_import import import_csv_from_stream
    file = request.files.get("csv_file")
    if not file or not file.filename.endswith(".csv"):
        flash("Please upload a valid .csv file.", "danger")
        return redirect(url_for("analytics.reports_home"))
    results = import_csv_from_stream(file.stream, file.filename)
    flash(
        f"Import complete: {results['imported']} tasks imported, "
        f"{results['skipped']} rows skipped.",
        "success" if results["imported"] > 0 else "warning"
    )
    return redirect(url_for("analytics.reports_home"))


@analytics_bp.route("/reports")
@login_required
def reports_home():
    """Render the reports export page."""
    return render_template("reports.html")


# ── Excel (.xlsx) Export Endpoints ────────────────────────────────────────────

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

@analytics_bp.route("/export/employees")
@login_required
def export_employees():
    buf = export_employee_report()
    return send_file(buf, mimetype=XLSX_MIME,
                     as_attachment=True, download_name="employee_report.xlsx")


@analytics_bp.route("/export/tasks")
@login_required
def export_tasks():
    buf = export_task_report()
    return send_file(buf, mimetype=XLSX_MIME,
                     as_attachment=True, download_name="task_report.xlsx")


@analytics_bp.route("/export/departments")
@login_required
def export_departments():
    buf = export_dept_report()
    return send_file(buf, mimetype=XLSX_MIME,
                     as_attachment=True, download_name="department_productivity.xlsx")


@analytics_bp.route("/export/delayed")
@login_required
def export_delayed():
    buf = export_delayed_report()
    return send_file(buf, mimetype=XLSX_MIME,
                     as_attachment=True, download_name="delayed_tasks.xlsx")


# ── Delete Dataset (Admin Only) ────────────────────────────────────────────────

@analytics_bp.route("/delete-dataset", methods=["POST"])
@login_required
def delete_dataset():
    """Admin-only: wipe all imported employee/task/assignment records."""
    from flask_login import current_user
    if not current_user.is_admin:
        flash("Access denied. Only admins can delete dataset.", "danger")
        return redirect(url_for("analytics.reports_home"))

    from models import db
    from sqlalchemy import text
    try:
        db.session.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        db.session.execute(text("TRUNCATE TABLE task_assignments"))
        db.session.execute(text("TRUNCATE TABLE task_history"))
        db.session.execute(text("TRUNCATE TABLE tasks"))
        db.session.execute(text("TRUNCATE TABLE employees"))
        db.session.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        db.session.commit()
        flash("All employee and task data has been deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting data: {str(e)}", "danger")

    return redirect(url_for("analytics.reports_home"))
