from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    INFERRING = "inferring"
    INFERRED = "inferred"
    EXPLAINING = "explaining"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class DataType(str, enum.Enum):
    GENE_EXPRESSION = "gene_expression"
    METHYLATION = "methylation"
    CNV = "cnv"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    task_name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    
    gene_expression_path = Column(String(500), nullable=True)
    methylation_path = Column(String(500), nullable=True)
    cnv_path = Column(String(500), nullable=True)
    
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    current_stage = Column(String(50), nullable=True)
    
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    progress = Column(Integer, default=0)
    progress_message = Column(String(500), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    user = relationship("User", backref="tasks")
