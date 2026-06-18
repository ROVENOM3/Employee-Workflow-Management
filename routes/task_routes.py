"""
routes/task_routes.py — Task Management Blueprint
Full CRUD + filtering + workflow status updates.
"""
from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps

from models import db
from models.task import Task
from models.task_history import TaskHistory
from models.task_assignment import TaskAssignment
from models.employee import Employee
from models.department import Department

task_bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def manager_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.can_manage_tasks():
            flash("Permission denied.", "danger")
            return redirect(url_for("dashboard.dashboard_home"))
        return f(*args, **kwargs)
    return decorated


@task_bp.route("/")
@login_required
def task_list():
    """List tasks with advanced filtering and pagination."""
    page            = request.args.get("page", 1, type=int)
    search          = request.args.get("search", "").strip()
    status_filter   = request.args.get("status", "")
    priority_filter = request.args.get("priority", "")
    dept_filter     = request.args.get("dept_id", type=int)
    emp_filter      = request.args.get("emp_id", type=int)
    date_from       = request.args.get("date_from", "")
    date_to         = request.args.get("date_to", "")

    query = Task.query

    # Employee-role: only see own tasks
    if current_user.is_employee:
        emp = Employee.query.filter_by(user_id=current_user.user_id).first()
        if emp:
            query = query.filter_by(emp_id=emp.emp_id)
        else:
            query = query.filter(Task.task_id == -1)  # no tasks

    if search:
        query = query.filter(Task.task_name.ilike(f"%{search}%"))

    if status_filter and status_filter in ("Pending", "In Progress", "Completed", "Delayed"):
        query = query.filter(Task.status == status_filter)

    if priority_filter and priority_filter in ("Low", "Medium", "High"):
        query = query.filter(Task.priority == priority_filter)

    if emp_filter:
        query = query.filter_by(emp_id=emp_filter)

    if dept_filter:
        emp_ids = [e.emp_id for e in Employee.query.filter_by(department_id=dept_filter).all()]
        query = query.filter(Task.emp_id.in_(emp_ids))

    # Date filters act on deadline column —
    # date_from = show tasks whose deadline is ON or AFTER this date
    # date_to   = show tasks whose deadline is ON or BEFORE this date
    if date_from:
        query = query.filter(Task.deadline >= date_from)
    if date_to:
        query = query.filter(Task.deadline <= date_to)

    # Default: hide tasks with deadline > 2 years old (keeps list clean)
    if not date_from and not date_to:
        cutoff = date.today() - timedelta(days=730)
        query = query.filter(
            db.or_(Task.deadline.is_(None), Task.deadline >= cutoff)
        )

    pagination = query.order_by(Task.deadline.asc(), Task.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    employees   = Employee.query.order_by(Employee.name).all()
    departments = Department.query.all()

    return render_template(
        "tasks.html",
        tasks=pagination.items,
        pagination=pagination,
        employees=employees,
        departments=departments,
        filters={
            "search": search, "status": status_filter,
            "priority": priority_filter, "dept_id": dept_filter,
            "emp_id": emp_filter, "date_from": date_from, "date_to": date_to,
        },
    )



@task_bp.route("/create", methods=["GET", "POST"])
@login_required
@manager_required
def create_task():
    """Create a new task, optionally assigned to multiple employees."""
    employees = Employee.query.order_by(Employee.name).all()
    if request.method == "POST":
        try:
            # Support multiple emp_ids from a multi-select
            emp_ids = request.form.getlist("emp_id")
            emp_ids = [int(x) for x in emp_ids if x]
            primary_emp_id = emp_ids[0] if emp_ids else None

            task = Task(
                task_name=request.form["task_name"].strip(),
                description=request.form.get("description", "").strip(),
                emp_id=primary_emp_id,
                priority=request.form.get("priority", "Medium"),
                status="Pending",
                assigned_date=date.today(),
                deadline=request.form.get("deadline") or None,
                created_by=current_user.user_id,
            )
            db.session.add(task)
            db.session.flush()

            # Create assignments for all selected employees
            for eid in emp_ids:
                db.session.add(TaskAssignment(task_id=task.task_id, emp_id=eid))

            # Record creation in history
            assignee_count = len(emp_ids)
            history = TaskHistory(
                task_id=task.task_id,
                old_status=None,
                new_status="Pending",
                changed_by=current_user.username,
                note=f"Task created and assigned to {assignee_count} employee(s)",
            )
            db.session.add(history)
            db.session.commit()

            flash(f"Task '{task.task_name}' created and assigned to {assignee_count} employee(s)!", "success")
            return redirect(url_for("tasks.task_list"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error creating task: {str(e)}", "danger")

    return render_template("tasks.html", mode="create", employees=employees)


@task_bp.route("/edit/<int:task_id>", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    """Edit task details. Employees can only update status."""
    task = Task.query.get_or_404(task_id)
    employees = Employee.query.order_by(Employee.name).all()

    # Employees can only edit their own tasks
    if current_user.is_employee:
        emp = Employee.query.filter_by(user_id=current_user.user_id).first()
        if not emp or task.emp_id != emp.emp_id:
            flash("You can only update your own tasks.", "danger")
            return redirect(url_for("tasks.task_list"))

    if request.method == "POST":
        try:
            old_status = task.status
            new_status = request.form.get("status", task.status)

            if current_user.is_manager or current_user.is_admin:
                task.task_name = request.form["task_name"].strip()
                task.description = request.form.get("description", "").strip()
                task.priority = request.form.get("priority", task.priority)
                task.deadline = request.form.get("deadline") or task.deadline

                # Update multi-employee assignments
                emp_ids = request.form.getlist("emp_id")
                emp_ids = [int(x) for x in emp_ids if x]
                if emp_ids:
                    task.emp_id = emp_ids[0]
                    # Clear old assignments and re-create
                    TaskAssignment.query.filter_by(task_id=task.task_id).delete()
                    for eid in emp_ids:
                        db.session.add(TaskAssignment(task_id=task.task_id, emp_id=eid))

            task.status = new_status

            # Record history if status changed
            if old_status != new_status:
                history = TaskHistory(
                    task_id=task.task_id,
                    old_status=old_status,
                    new_status=new_status,
                    changed_by=current_user.username,
                    note=request.form.get("note", ""),
                )
                db.session.add(history)

            db.session.commit()
            flash("Task updated successfully!", "success")
            return redirect(url_for("tasks.task_list"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating task: {str(e)}", "danger")

    return render_template("tasks.html", mode="edit", task=task, employees=employees)




@task_bp.route("/delete/<int:task_id>", methods=["POST"])
@login_required
@manager_required
def delete_task(task_id):
    """Delete a task and its history."""
    task = Task.query.get_or_404(task_id)
    try:
        name = task.task_name
        db.session.delete(task)
        db.session.commit()
        flash(f"Task '{name}' deleted.", "warning")
    except Exception as e:
        db.session.rollback()
        flash(f"Could not delete task: {str(e)}", "danger")
    return redirect(url_for("tasks.task_list"))


@task_bp.route("/workflow/<int:task_id>")
@login_required
def workflow_view(task_id):
    """Show full workflow history for a task."""
    task = Task.query.get_or_404(task_id)
    history = task.history.order_by(TaskHistory.updated_at.asc()).all()
    return render_template("workflow.html", task=task, history=history)


@task_bp.route("/api/update-status/<int:task_id>", methods=["POST"])
@login_required
def api_update_status(task_id):
    """AJAX endpoint to quickly update task status."""
    task = Task.query.get_or_404(task_id)
    data = request.get_json()
    new_status = data.get("status")

    valid_statuses = ["Pending", "In Progress", "Completed", "Delayed"]
    if new_status not in valid_statuses:
        return jsonify({"error": "Invalid status"}), 400

    old_status = task.status
    task.status = new_status
    history = TaskHistory(
        task_id=task.task_id,
        old_status=old_status,
        new_status=new_status,
        changed_by=current_user.username,
    )
    db.session.add(history)
    db.session.commit()
    return jsonify({"success": True, "new_status": new_status})
