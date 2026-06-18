"""
routes/auth.py — Authentication Blueprint
Handles login, logout, and session management.
"""
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render login form and authenticate user."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard_home"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember_me"))

        user = User.query.filter_by(username=username, is_active=True).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            # Build a proper display name — avoid showing raw usernames like "Employee_1000"
            display = user.full_name
            if not display or display == user.username or display.lower().startswith(('employee_', 'emp')):
                role_label = {"admin": "Admin", "manager": "Manager", "employee": "Employee"}.get(user.role, user.role.capitalize())
                display = f"{role_label} ({user.username})"
            flash(f"Welcome back, {display}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.dashboard_home"))

        else:
            flash("Invalid username or password. Please try again.", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("auth.login"))
