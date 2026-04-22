from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus
from app.schemas.task import TaskStatusUpdate, TaskResponse
from app.schemas.result import ProcessingRequest, ProcessingResponse
from app.utils.auth import get_current_active_user
from app.services.data_processor import DataProcessor

router = APIRouter(prefix="/processing", tags=["数据处理"])


async def process_task_background(task_id: int, user_id: int):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        task = db.query(Task).filter(
            Task.id == task_id,
            Task.user_id == user_id
        ).first()
        
        if task:
            processor = DataProcessor(db, task)
            await processor.process()
    finally:
        db.close()


@router.post("/start", response_model=ProcessingResponse)
async def start_processing(
    request: ProcessingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == request.task_id,
        Task.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    if task.status == TaskStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先上传数据文件"
        )
    
    if task.status in [TaskStatus.PROCESSING, TaskStatus.INFERRING, TaskStatus.EXPLAINING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务正在处理中，请稍候"
        )
    
    if task.status in [TaskStatus.PROCESSED, TaskStatus.INFERRED, TaskStatus.COMPLETED]:
        return ProcessingResponse(
            success=True,
            message="数据已经处理过了",
            processed_data_path=f"task_{task.id}"
        )
    
    background_tasks.add_task(process_task_background, task.id, current_user.id)
    
    return ProcessingResponse(
        success=True,
        message="数据处理已开始，请稍后查询进度",
        processed_data_path=None
    )


@router.get("/status/{task_id}", response_model=TaskResponse)
def get_processing_status(
    task_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    return task


@router.post("/retry/{task_id}", response_model=ProcessingResponse)
async def retry_processing(
    task_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    if task.status != TaskStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只有失败的任务才能重试"
        )
    
    if task.retry_count >= 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已达到最大重试次数"
        )
    
    task.status = TaskStatus.UPLOADED
    task.error_message = None
    task.retry_count += 1
    db.commit()
    
    background_tasks.add_task(process_task_background, task.id, current_user.id)
    
    return ProcessingResponse(
        success=True,
        message=f"重试已开始 (第 {task.retry_count} 次)",
        processed_data_path=None
    )
