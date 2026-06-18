"""
models/employee.py — Employee ORM Model
"""
from datetime import date
from models import db


class Employee(db.Model):
    """Represents a company employee."""

    __tablename__ = "employees"
    __table_args__ = (
        db.Index("ix_emp_department", "department_id"),
        db.Index("ix_emp_email", "email"),
    )

    emp_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(200), nullable=False, unique=True)
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.department_id", ondelete="SET NULL"),
        nullable=True
    )
    designation = db.Column(db.String(150), nullable=True)
    joining_date = db.Column(db.Date, nullable=True, default=date.today)
    phone = db.Column(db.String(20), nullable=True)

    # Link to auth user (optional — not every employee needs login)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True
    )

    # Relationships (lazy dynamic allows filtered queries)
    tasks = db.relationship("Task", backref="employee", lazy="dynamic",
                            foreign_keys="Task.emp_id")
    user = db.relationship("User", backref="employee_profile", uselist=False,
                           foreign_keys=[user_id])

    def __repr__(self):
        return f"<Employee {self.name}>"

    @property
    def active_task_count(self):
        """Count of tasks (via assignments) that are Pending or In Progress."""
        from models.task import Task
        from models.task_assignment import TaskAssignment
        return (
            db.session.query(Task)
            .join(TaskAssignment, TaskAssignment.task_id == Task.task_id)
            .filter(
                TaskAssignment.emp_id == self.emp_id,
                Task.status.in_(["Pending", "In Progress"])
            )
            .count()
        )

    @property
    def completed_task_count(self):
        """Count of completed tasks via assignments."""
        from models.task import Task
        from models.task_assignment import TaskAssignment
        return (
            db.session.query(Task)
            .join(TaskAssignment, TaskAssignment.task_id == Task.task_id)
            .filter(
                TaskAssignment.emp_id == self.emp_id,
                Task.status == "Completed"
            )
            .count()
        )

    @property
    def total_task_count(self):
        """Total tasks assigned via task_assignments."""
        from models.task_assignment import TaskAssignment
        return TaskAssignment.query.filter_by(emp_id=self.emp_id).count()

    def to_dict(self):
        return {
            "emp_id": self.emp_id,
            "name": self.name,
            "email": self.email,
            "department_id": self.department_id,
            "department_name": self.department.department_name if self.department else "N/A",
            "designation": self.designation,
            "joining_date": self.joining_date.strftime("%Y-%m-%d") if self.joining_date else None,
            "phone": self.phone,
            "active_tasks": self.active_task_count,
            "completed_tasks": self.completed_task_count,
            "total_tasks": self.total_task_count,
        }
