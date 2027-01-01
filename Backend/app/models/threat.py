from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, JSON, String, Text

from db.base import Base
from models.artifact import Component, FirmwareFunction, Project
from schemas.threat import Severity, StrideCategory, Threat_Status

class Threat(Base):
    __tablename__ = "Threats"
    id = Column(String(32), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id, ondelete="CASCADE"), nullable=False)
    component_id = Column(String(64), ForeignKey(Component.id, ondelete="CASCADE"), nullable=False)
    function_id = Column(String(64), ForeignKey(FirmwareFunction.id, ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    stride_category = Column(SQLEnum(StrideCategory,nullable=False))
    severity = Column(SQLEnum(Severity,nullable=False))
    status = Column(SQLEnum(Threat_Status),nullable=False,)
    cwe = Column(String(32), nullable=True)
    likelihood = Column(Integer, nullable=False)
    impact = Column(Integer, nullable=False)
    risk_score = Column(Integer, nullable=False)
    description = Column(Text, nullable=False)
    mitigation = Column(Text, nullable=False)
    control_code = Column(String(150), nullable=True)
    attack_tree = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
