from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.models.task import TaskStatus, DataType


class TaskBase(BaseModel):
    task_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None


class TaskCreate(TaskBase):
    pass


class TaskResponse(TaskBase):
    id: int
    user_id: int
    status: TaskStatus
    current_stage: Optional[str] = None
    
    gene_expression_path: Optional[str] = None
    methylation_path: Optional[str] = None
    cnv_path: Optional[str] = None
    
    error_message: Optional[str] = None
    retry_count: int
    
    progress: int
    progress_message: Optional[str] = None
    
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskUpdate(BaseModel):
    task_name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus
    progress: Optional[int] = None
    progress_message: Optional[str] = None
    error_message: Optional[str] = None


class TaskLogBase(BaseModel):
    stage: str
    message: str
    log_level: str = "INFO"


class TaskLogResponse(TaskLogBase):
    id: int
    task_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class FileUploadResponse(BaseModel):
    success: bool
    message: str
    file_path: Optional[str] = None
    file_type: Optional[DataType] = None
