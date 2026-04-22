from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.user import User
from app.models.task import Task
from app.models.result import Result, TaskLog
from app.schemas.task import TaskLogResponse
from app.schemas.result import ResultResponse
from app.utils.auth import get_current_active_user

router = APIRouter(prefix="/results", tags=["结果展示"])


@router.get("/tasks", response_model=List[dict])
def list_completed_tasks(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    tasks = db.query(Task).filter(
        Task.user_id == current_user.id
    ).order_by(Task.created_at.desc()).offset(skip).limit(limit).all()
    
    results = []
    for task in tasks:
        result = db.query(Result).filter(Result.task_id == task.id).first()
        task_dict = {
            "task_id": task.id,
            "task_name": task.task_name,
            "status": task.status.value,
            "created_at": task.created_at,
            "completed_at": task.completed_at,
            "has_result": result is not None,
            "diagnosis_result": result.diagnosis_result if result else None,
            "confidence": result.diagnosis_confidence if result else None
        }
        results.append(task_dict)
    
    return results


@router.get("/task/{task_id}/overview", response_model=dict)
def get_task_overview(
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
    
    data_types = []
    if task.gene_expression_path:
        data_types.append("基因表达")
    if task.methylation_path:
        data_types.append("甲基化")
    if task.cnv_path:
        data_types.append("CNV")
    
    overview = {
        "task": {
            "id": task.id,
            "name": task.task_name,
            "description": task.description,
            "status": task.status.value,
            "progress": task.progress,
            "progress_message": task.progress_message,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
            "completed_at": task.completed_at
        },
        "data_info": {
            "data_types": data_types,
            "gene_expression_loaded": task.gene_expression_path is not None,
            "methylation_loaded": task.methylation_path is not None,
            "cnv_loaded": task.cnv_path is not None
        },
        "result": None
    }
    
    if result:
        overview["result"] = {
            "diagnosis_result": result.diagnosis_result,
            "diagnosis_confidence": result.diagnosis_confidence,
            "detailed_result": result.detailed_result,
            "explanation_text": result.explanation_text,
            "feature_importance": result.feature_importance,
            "created_at": result.created_at
        }
    
    return overview


@router.get("/task/{task_id}/logs", response_model=List[TaskLogResponse])
def get_task_logs(
    task_id: int,
    skip: int = 0,
    limit: int = 100,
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
    
    logs = db.query(TaskLog).filter(
        TaskLog.task_id == task_id
    ).order_by(TaskLog.created_at.asc()).offset(skip).limit(limit).all()
    
    return logs


@router.get("/task/{task_id}/result", response_model=Optional[ResultResponse])
def get_task_result(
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
            detail="任务结果不存在"
        )
    
    return result
