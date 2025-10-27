from ..extensions.db import db
from datetime import datetime

class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class Stream(TimestampMixin, db.Model):
    __tablename__ = 'streams'

    id = db.Column(db.Integer, primary_key=True)
    time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    human_count = db.Column(db.Integer, default=0, nullable=False)

    def __repr__(self):
        return f"<Stream {self.id}>"
