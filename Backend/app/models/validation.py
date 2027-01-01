from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, String, Text

from db.base import Base
from models.artifact import Project
from models.threat import Threat
from schemas.validation import Verdict

class Validation(Base):
    __tablename__ = "Validations"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id), nullable=False)
    threat_id = Column(String(32), ForeignKey(Threat.id), nullable=False)
    name = Column(String(200), nullable=False)
    target = Column(String(150), nullable=False)
    command = Column(Text, nullable=True)
    expected_result = Column(Text, nullable=True)

class ValidationResult(Base):
    __tablename__ = "Validation_Results"
    id = Column(String(64), primary_key=True)
    case_id = Column(String(64), ForeignKey(Validation.id, ondelete="CASCADE"), nullable=False)
    threat_id = Column(String(32), ForeignKey(Threat.id, ondelete="CASCADE"), nullable=False)
    verdict = Column(SQLEnum(Verdict),nullable=False)
    logs = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    executed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
