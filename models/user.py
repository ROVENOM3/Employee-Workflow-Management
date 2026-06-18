"""
models/user.py — User Authentication Model
Handles login credentials and role-based access.
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from models import db


class User(db.Model, UserMixin):
    """Authentication user with role-based access control."""

    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    email = db.Column(db.String(200), nullable=False, unique=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(
        db.Enum("admin", "manager", "employee", name="user_role"),
        nullable=False,
        default="employee"
    )
    full_name = db.Column(db.String(150), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def get_id(self):
        """Required by Flask-Login — returns string user_id."""
        return str(self.user_id)

    def set_password(self, password: str):
        """Hash and store the password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    # ── Role helpers ──────────────────────────────────────────────────────────
    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def is_manager(self):
        return self.role in ("admin", "manager")

    @property
    def is_employee(self):
        return self.role == "employee"

    def can_manage_employees(self):
        return self.role in ("admin", "manager")

    def can_manage_tasks(self):
        return self.role in ("admin", "manager")

    def __repr__(self):
        return f"<User {self.username} [{self.role}]>"

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "full_name": self.full_name,
            "is_active": self.is_active,
        }
