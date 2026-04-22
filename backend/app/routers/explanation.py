from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus
from app.models.result import Result
from app.schemas.task import TaskResponse
from app.schemas.result import ExplanationRequest, ExplanationResponse, ResultResponse
from app.utils.auth import get_current_active_user
from app.services.explanation_service import ExplanationService

router = APIRouter(prefix="/explanation", tags=["结果解释"])


async def run_explanation_background(task_id: int, user_id: int):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        task = db.query(Task).filter(
            Task.id == task_id,
            Task.user_id == user_id
        ).first()
        
        if task:
            explanation_service = ExplanationService(db, task)
            await explanation_service.explain()
    finally:
        db.close()


@router.post("/start", response_model=ExplanationResponse)
async def start_explanation(
    request: ExplanationRequest,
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
    
    if task.status not in [TaskStatus.INFERRED, TaskStatus.EXPLAINING, TaskStatus.COMPLETED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先完成模型推理"
        )
    
    if task.status == TaskStatus.EXPLAINING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="结果解释正在进行中"
        )
    
    if task.status == TaskStatus.COMPLETED:
        result = db.query(Result).filter(Result.task_id == task.id).first()
        if result:
            return ExplanationResponse(
                success=True,
                message="结果解释已完成",
                explanation_text=result.explanation_text,
                feature_importance=result.feature_importance,
                chart_url=result.explanation_chart_path
            )
    
    background_tasks.add_task(run_explanation_background, task.id, current_user.id)
    
    return ExplanationResponse(
        success=True,
        message="结果解释已开始，请稍后查询进度",
        explanation_text=None,
        feature_importance=None,
        chart_url=None
    )


@router.get("/status/{task_id}", response_model=TaskResponse)
def get_explanation_status(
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


@router.get("/result/{task_id}", response_model=ExplanationResponse)
def get_explanation_result(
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
            detail="解释结果不存在"
        )
    
    if not result.explanation_text:
        return ExplanationResponse(
            success=False,
            message="解释结果尚未生成",
            explanation_text=None,
            feature_importance=None,
            chart_url=None
        )
    
    return ExplanationResponse(
        success=True,
        message="获取解释结果成功",
        explanation_text=result.explanation_text,
        feature_importance=result.feature_importance,
        chart_url=result.explanation_chart_path
    )
