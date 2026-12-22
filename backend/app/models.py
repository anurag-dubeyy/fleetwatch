from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String

from .db import Base


def utcnow():
    return datetime.now(timezone.utc)

class Metric(Base):
    __tablename__ = 'metrics'

    id = Column(Integer, primary_key=True)
    host = Column(String(100), index=True, nullable=False)
    cpu = Column(Float, nullable=False)
    ram = Column(Float, nullable=False)
    disk = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)