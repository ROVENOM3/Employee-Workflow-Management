"""
models/task.py — Task ORM Model
Represents a task assigned to an employee with lifecycle management.
"""
from datetime import date
from models import db


class Task(db.Model):
    """Represents a work task in the workflow system."""

    __tablename__ = "tasks"
    __table_args__ = (
        db.Index("ix_task_emp_id", "emp_id"),
        db.Index("ix_task_status", "status"),
        db.Index("ix_task_deadline", "deadline"),
        db.Index("ix_task_priority", "priority"),
    )

    task_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    emp_id = db.Column(
        db.Integer, db.ForeignKey("employees.emp_id", ondelete="SET NULL"),
        nullable=True
    )
    task_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    priority = db.Column(
        db.Enum("Low", "Medium", "High", name="task_priority"),
        nullable=False,
        default="Medium"
    )
    status = db.Column(
        db.Enum("Pending", "In Progress", "Completed", "Delayed", name="task_status"),
        nullable=False,
        default="Pending"
    )
    assigned_date = db.Column(db.Date, nullable=True, default=date.today)
    deadline = db.Column(db.Date, nullable=True)
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True
    )
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(
        db.DateTime, server_default=db.func.now(), onupdate=db.func.now()
    )

    # Relationships
    history = db.relationship(
        "TaskHistory", backref="task", lazy="dynamic",
        cascade="all, delete-orphan", order_by="TaskHistory.updated_at"
    )
    creator = db.relationship("User", foreign_keys=[created_by])
    # Multi-employee assignments
    assignments = db.relationship(
        "TaskAssignment", backref="task",
        cascade="all, delete-orphan", lazy="select"
    )

    def __repr__(self):
        return f"<Task {self.task_id}: {self.task_name}>"

    @property
    def is_overdue(self):
        """Return True if deadline has passed and task is not completed."""
        if self.deadline and self.status not in ("Completed",):
            return date.today() > self.deadline
        return False

    @property
    def days_remaining(self):
        """Days until deadline (negative = overdue)."""
        if self.deadline:
            return (self.deadline - date.today()).days
        return None

    @property
    def completion_percentage(self):
        """Estimate visual progress based on status."""
        mapping = {
            "Pending": 0,
            "In Progress": 50,
            "Completed": 100,
            "Delayed": 25,
        }
        return mapping.get(self.status, 0)

    def to_dict(self):
        emp = self.employee
        return {
            "task_id": self.task_id,
            "task_name": self.task_name,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "emp_id": self.emp_id,
            "employee_name": emp.name if emp else "Unassigned",
            "department": emp.department.department_name if (emp and emp.department) else "N/A",
            "assigned_date": self.assigned_date.strftime("%Y-%m-%d") if self.assigned_date else None,
            "deadline": self.deadline.strftime("%Y-%m-%d") if self.deadline else None,
            "is_overdue": self.is_overdue,
            "days_remaining": self.days_remaining,
            "completion_percentage": self.completion_percentage,
        }
