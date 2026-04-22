from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus
from app.models.result import Result
from app.schemas.task import TaskResponse
from app.schemas.result import InferenceRequest, InferenceResponse, ResultResponse
from app.utils.auth import get_current_active_user
from app.services.inference_service import InferenceService

router = APIRouter(prefix="/inference", tags=["模型推理"])


async def run_inference_background(task_id: int, user_id: int):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        task = db.query(Task).filter(
            Task.id == task_id,
            Task.user_id == user_id
        ).first()
        
        if task:
            inference_service = InferenceService(db, task)
            await inference_service.run_inference()
    finally:
        db.close()


@router.post("/start", response_model=InferenceResponse)
async def start_inference(
    request: InferenceRequest,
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
    
    if task.status not in [TaskStatus.PROCESSED, TaskStatus.INFERRED, TaskStatus.COMPLETED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先完成数据处理"
        )
    
    if task.status in [TaskStatus.INFERRING, TaskStatus.EXPLAINING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="模型推理正在进行中"
        )
    
    if task.status == TaskStatus.COMPLETED:
        result = db.query(Result).filter(Result.task_id == task.id).first()
        if result:
            return InferenceResponse(
                success=True,
                message="模型推理已完成",
                result=ResultResponse.from_orm(result)
            )
    
    if task.status == TaskStatus.INFERRED:
        result = db.query(Result).filter(Result.task_id == task.id).first()
        if result:
            return InferenceResponse(
                success=True,
                message="模型推理已完成，等待结果解释",
                result=ResultResponse.from_orm(result)
            )
    
    background_tasks.add_task(run_inference_background, task.id, current_user.id)
    
    return InferenceResponse(
        success=True,
        message="模型推理已开始，请稍后查询进度",
        result=None
    )


@router.get("/status/{task_id}", response_model=TaskResponse)
def get_inference_status(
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


@router.get("/result/{task_id}", response_model=Optional[ResultResponse])
def get_inference_result(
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
    
    result = db.query(Result).filter(Result.task_id == task_id).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="推理结果不存在"
        )
    
    return ResultResponse.from_orm(result)
