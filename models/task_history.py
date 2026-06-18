"""
models/task_history.py — Task History / Audit Trail Model
Records every status change on a task with timestamp.
"""
from models import db


class TaskHistory(db.Model):
    """Audit trail entry for each task status change."""

    __tablename__ = "task_history"
    __table_args__ = (
        db.Index("ix_history_task_id", "task_id"),
    )

    history_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(
        db.Integer, db.ForeignKey("tasks.task_id", ondelete="CASCADE"),
        nullable=False
    )
    old_status = db.Column(db.String(50), nullable=True)
    new_status = db.Column(db.String(50), nullable=False)
    changed_by = db.Column(db.String(100), nullable=True)  # username
    note = db.Column(db.String(500), nullable=True)
    updated_at = db.Column(db.DateTime, server_default=db.func.now())

    def __repr__(self):
        return f"<TaskHistory task={self.task_id} {self.old_status}→{self.new_status}>"

    def to_dict(self):
        return {
            "history_id": self.history_id,
            "task_id": self.task_id,
            "old_status": self.old_status,
            "new_status": self.new_status,
            "changed_by": self.changed_by,
            "note": self.note,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
        }
