from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False, unique=True)
    
    diagnosis_result = Column(String(100), nullable=True)
    diagnosis_confidence = Column(Float, nullable=True)
    detailed_result = Column(JSON, nullable=True)
    
    explanation_text = Column(Text, nullable=True)
    explanation_chart_path = Column(String(500), nullable=True)
    feature_importance = Column(JSON, nullable=True)
    
    processing_log_path = Column(String(500), nullable=True)
    inference_log_path = Column(String(500), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    task = relationship("Task", backref="result")


class TaskLog(Base):
    __tablename__ = "task_logs"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    
    stage = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    log_level = Column(String(20), default="INFO")
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    task = relationship("Task", backref="logs")
