"""
app.py — Flask Application Factory
Initializes extensions and registers all blueprints.
"""
from flask import Flask, redirect, url_for
from flask_login import LoginManager

from config import get_config
from models import db
from models.user import User


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(get_config())

    # ── Initialize extensions ────────────────────────────────────────────────
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ── Import all models so SQLAlchemy sees them before create_all ──────────
    from models.department import Department       # noqa: F401
    from models.employee import Employee           # noqa: F401
    from models.task import Task                   # noqa: F401
    from models.task_assignment import TaskAssignment  # noqa: F401
    from models.task_history import TaskHistory    # noqa: F401

    # ── Register Blueprints ──────────────────────────────────────────────────
    from routes.auth import auth_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.employee_routes import employee_bp
    from routes.task_routes import task_bp
    from routes.analytics_routes import analytics_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(employee_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(analytics_bp)

    # ── Root redirect ────────────────────────────────────────────────────────
    @app.route("/")
    def index():
        return redirect(url_for("dashboard.dashboard_home"))

    # ── Create tables if they don't exist ───────────────────────────────────
    with app.app_context():
        db.create_all()
        _seed_default_admin()

    return app


def _seed_default_admin():
    """Create a default admin user if none exists."""
    from models.user import User
    from models.department import Department

    # Seed departments
    if Department.query.count() == 0:
        departments = [
            "Engineering", "Human Resources", "Finance",
            "Marketing", "Operations", "Sales",
            "Customer Support", "Legal", "Product", "Design"
        ]
        for dept_name in departments:
            db.session.add(Department(department_name=dept_name))
        db.session.commit()

    # Seed admin user
    if User.query.filter_by(role="admin").count() == 0:
        admin = User(
            username="admin",
            email="admin@company.com",
            role="admin",
            full_name="System Administrator"
        )
        admin.set_password("Admin@123")
        db.session.add(admin)

        # Seed a demo manager
        manager = User(
            username="manager1",
            email="manager@company.com",
            role="manager",
            full_name="Demo Manager"
        )
        manager.set_password("Manager@123")
        db.session.add(manager)

        # Seed a demo employee user
        emp_user = User(
            username="employee1",
            email="employee@company.com",
            role="employee",
            full_name="Demo Employee"
        )
        emp_user.set_password("Employee@123")
        db.session.add(emp_user)

        db.session.commit()


# ── Entry point ──────────────────────────────────────────────────────────────
app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
