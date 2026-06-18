"""
routes/employee_routes.py — Employee Management Blueprint
Full CRUD + search for employee records.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from functools import wraps

from models import db
from models.employee import Employee
from models.department import Department
from models.user import User

employee_bp = Blueprint("employees", __name__, url_prefix="/employees")


def manager_required(f):
    """Decorator: only allow admin or manager roles."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.can_manage_employees():
            flash("You do not have permission to perform this action.", "danger")
            return redirect(url_for("dashboard.dashboard_home"))
        return f(*args, **kwargs)
    return decorated


@employee_bp.route("/")
@login_required
def employee_list():
    """List all employees with search and pagination."""
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    dept_id = request.args.get("dept_id", type=int)

    query = Employee.query

    if search:
        like = f"%{search}%"
        query = query.filter(
            db.or_(
                Employee.name.ilike(like),
                Employee.email.ilike(like),
                Employee.designation.ilike(like),
            )
        )
    if dept_id:
        query = query.filter_by(department_id=dept_id)

    pagination = query.order_by(Employee.emp_id.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    departments = Department.query.all()
    return render_template(
        "employees.html",
        employees=pagination.items,
        pagination=pagination,
        departments=departments,
        search=search,
        dept_id=dept_id,
    )


@employee_bp.route("/detail/<int:emp_id>")
@login_required
def employee_detail(emp_id):
    """Show employee profile with task history."""
    emp = Employee.query.get_or_404(emp_id)
    from models.task import Task
    tasks = Task.query.filter_by(emp_id=emp_id).order_by(Task.created_at.desc()).limit(20).all()
    return render_template("employee_detail.html", emp=emp, tasks=tasks)


@employee_bp.route("/add", methods=["GET", "POST"])
@login_required
@manager_required
def add_employee():
    """Add a new employee."""
    departments = Department.query.all()
    if request.method == "POST":
        try:
            emp = Employee(
                name=request.form["name"].strip(),
                email=request.form["email"].strip(),
                department_id=request.form.get("department_id", type=int),
                designation=request.form.get("designation", "").strip(),
                joining_date=request.form.get("joining_date") or None,
                phone=request.form.get("phone", "").strip(),
            )
            db.session.add(emp)
            db.session.flush()  # get emp_id before commit

            # Optionally create a login user for this employee
            create_login = request.form.get("create_login") == "on"
            if create_login:
                uname = request.form.get("username", "").strip()
                upass = request.form.get("password", "")
                if uname and upass:
                    user = User(
                        username=uname,
                        email=emp.email,
                        role="employee",
                        full_name=emp.name,
                    )
                    user.set_password(upass)
                    db.session.add(user)
                    db.session.flush()
                    emp.user_id = user.user_id

            db.session.commit()
            flash(f"Employee '{emp.name}' added successfully!", "success")
            return redirect(url_for("employees.employee_list"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error adding employee: {str(e)}", "danger")

    return render_template("employees.html", departments=departments, mode="add")


@employee_bp.route("/edit/<int:emp_id>", methods=["GET", "POST"])
@login_required
@manager_required
def edit_employee(emp_id):
    """Edit an existing employee's details."""
    emp = Employee.query.get_or_404(emp_id)
    departments = Department.query.all()

    if request.method == "POST":
        try:
            emp.name = request.form["name"].strip()
            emp.email = request.form["email"].strip()
            emp.department_id = request.form.get("department_id", type=int)
            emp.designation = request.form.get("designation", "").strip()
            emp.joining_date = request.form.get("joining_date") or None
            emp.phone = request.form.get("phone", "").strip()
            db.session.commit()
            flash(f"Employee '{emp.name}' updated successfully!", "success")
            return redirect(url_for("employees.employee_list"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating employee: {str(e)}", "danger")

    return render_template("employees.html", departments=departments, mode="edit", emp=emp)


@employee_bp.route("/delete/<int:emp_id>", methods=["POST"])
@login_required
@manager_required
def delete_employee(emp_id):
    """Delete an employee record."""
    emp = Employee.query.get_or_404(emp_id)
    try:
        name = emp.name
        db.session.delete(emp)
        db.session.commit()
        flash(f"Employee '{name}' deleted.", "warning")
    except Exception as e:
        db.session.rollback()
        flash(f"Could not delete employee: {str(e)}", "danger")
    return redirect(url_for("employees.employee_list"))


@employee_bp.route("/api/workload-suggestion")
@login_required
def workload_suggestion():
    """Return the employee with the lowest current active task workload."""
    from services.workload import get_least_loaded_employee
    emp = get_least_loaded_employee()
    if emp:
        return jsonify({"emp_id": emp.emp_id, "name": emp.name,
                        "active_tasks": emp.active_task_count})
    return jsonify({"emp_id": None, "name": "No employees found", "active_tasks": 0})


@employee_bp.route("/api/list")
@login_required
def api_employee_list():
    """JSON list of all employees (used in task form dropdowns)."""
    emps = Employee.query.order_by(Employee.name).all()
    return jsonify([{"id": e.emp_id, "name": e.name,
                     "dept": e.department.department_name if e.department else "N/A"}
                    for e in emps])
