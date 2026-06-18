"""
models/task_assignment.py — Many-to-many link between tasks and employees.
Allows a single task to be assigned to multiple employees (a team/group).
"""
from models import db


class TaskAssignment(db.Model):
    """Junction table: one task can be assigned to multiple employees."""

    __tablename__ = "task_assignments"
    __table_args__ = (
        db.UniqueConstraint("task_id", "emp_id", name="uq_task_emp"),
    )

    id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(
        db.Integer,
        db.ForeignKey("tasks.task_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    emp_id  = db.Column(
        db.Integer,
        db.ForeignKey("employees.emp_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assigned_at = db.Column(db.DateTime, server_default=db.func.now())

    # Convenience back-references
    employee = db.relationship("Employee", lazy="joined")

    def __repr__(self):
        return f"<TaskAssignment task={self.task_id} emp={self.emp_id}>"
