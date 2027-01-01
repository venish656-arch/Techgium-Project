from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Enum as SQLEnum, Float, ForeignKey, Integer, JSON, String, Text

from db.base import Base
from schemas.pipeline import Status

class Project(Base):
    __tablename__ = "Projects"
    id = Column(String(64), primary_key=True)
    name = Column(String(200), nullable=False)
    target_mcu = Column(String(150), nullable=False)
    environment = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc),onupdate=lambda: datetime.now(timezone.utc),nullable=False)

class Artifact(Base):
    __tablename__ = "Artifacts"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id, ondelete="CASCADE"), nullable=False)
    diagram_summary = Column(Text, nullable=True)
    arxml_file = Column(String(255), nullable=True)
    arxml_content = Column(Text, nullable=True)
    firmware_file = Column(String(255), nullable=True)
    firmware_content = Column(Text, nullable=True)
    trust_boundaries = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class Component(Base):
    __tablename__ = "Components"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id, ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    source = Column(String(100), nullable=False)
    type = Column(String(100), nullable=False)
    zone = Column(String(100), nullable=False)
    bus = Column(String(150), nullable=True)
    summary = Column(Text, nullable=True)

class FirmwareFunction(Base):
    __tablename__ = "Firmware_Functions"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id, ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    file_location = Column(String(255), nullable=False)
    complexity = Column(Integer, nullable=False, default=1)
    findings = Column(JSON, nullable=False, default=list)

class HungarianMatch(Base):
    __tablename__ = "Hungarian_Matches"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64), ForeignKey(Project.id, ondelete="CASCADE"), nullable=False)
    component_id = Column(String(64), ForeignKey(Component.id, ondelete="CASCADE"), nullable=False)
    function_id = Column(String(64), ForeignKey(FirmwareFunction.id, ondelete="CASCADE"), nullable=False)
    confidence = Column(Float, nullable=False)
    signal_link = Column(String(255), nullable=False)
    method = Column(String(150), nullable=False)
    status = Column(SQLEnum(Status, values_callable=lambda e: [x.value for x in e]), nullable=False)
