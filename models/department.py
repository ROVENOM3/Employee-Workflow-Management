"""
models/department.py — Department ORM Model
"""
from models import db


class Department(db.Model):
    """Represents a company department."""

    __tablename__ = "departments"

    department_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    department_name = db.Column(db.String(100), nullable=False, unique=True)

    # Relationships
    employees = db.relationship("Employee", backref="department", lazy="dynamic")

    def __repr__(self):
        return f"<Department {self.department_name}>"

    def to_dict(self):
        return {
            "department_id": self.department_id,
            "department_name": self.department_name,
            "employee_count": self.employees.count(),
        }
