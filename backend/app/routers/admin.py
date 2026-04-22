from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional, Dict, Any

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus
from app.models.result import Result, TaskLog
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.task import TaskResponse
from app.utils.auth import get_current_admin

router = APIRouter(prefix="/admin", tags=["管理员功能"])


@router.get("/dashboard", response_model=Dict[str, Any])
def get_dashboard_stats(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    total_users = db.query(func.count(User.id)).scalar()
    active_users = db.query(func.count(User.id)).filter(User.is_active == True).scalar()
    admin_users = db.query(func.count(User.id)).filter(User.is_admin == True).scalar()
    
    total_tasks = db.query(func.count(Task.id)).scalar()
    completed_tasks = db.query(func.count(Task.id)).filter(Task.status == TaskStatus.COMPLETED).scalar()
    failed_tasks = db.query(func.count(Task.id)).filter(Task.status == TaskStatus.FAILED).scalar()
    processing_tasks = db.query(func.count(Task.id)).filter(
        Task.status.in_([TaskStatus.PROCESSING, TaskStatus.INFERRING, TaskStatus.EXPLAINING])
    ).scalar()
    
    recent_tasks = db.query(Task).order_by(Task.created_at.desc()).limit(10).all()
    
    task_status_distribution = {
        "pending": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.PENDING).scalar(),
        "uploaded": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.UPLOADED).scalar(),
        "processing": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.PROCESSING).scalar(),
        "processed": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.PROCESSED).scalar(),
        "inferring": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.INFERRING).scalar(),
        "inferred": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.INFERRED).scalar(),
        "explaining": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.EXPLAINING).scalar(),
        "completed": completed_tasks,
        "failed": failed_tasks,
        "retrying": db.query(func.count(Task.id)).filter(Task.status == TaskStatus.RETRYING).scalar()
    }
    
    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "admin": admin_users
        },
        "tasks": {
            "total": total_tasks,
            "completed": completed_tasks,
            "failed": failed_tasks,
            "processing": processing_tasks,
            "status_distribution": task_status_distribution
        },
        "recent_tasks": [
            {
                "id": t.id,
                "name": t.task_name,
                "status": t.status.value,
                "user_id": t.user_id,
                "created_at": t.created_at
            }
            for t in recent_tasks
        ]
    }


@router.get("/users", response_model=List[UserResponse])
def list_users(
    skip: int = 0,
    limit: int = 100,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return user


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    update_data: UserUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    if update_data.email:
        existing_user = db.query(User).filter(
            User.email == update_data.email,
            User.id != user_id
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被使用"
            )
        user.email = update_data.email
    
    if update_data.full_name:
        user.full_name = update_data.full_name
    
    if update_data.password:
        from app.utils.auth import get_password_hash
        user.hashed_password = get_password_hash(update_data.password)
    
    db.commit()
    db.refresh(user)
    
    return user


@router.patch("/users/{user_id}/toggle-active", response_model=UserResponse)
def toggle_user_active(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能禁用自己的账户"
        )
    
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    
    return user


@router.patch("/users/{user_id}/toggle-admin", response_model=UserResponse)
def toggle_user_admin(
    user_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能修改自己的管理员状态"
        )
    
    user.is_admin = not user.is_admin
    db.commit()
    db.refresh(user)
    
    return user


@router.get("/tasks", response_model=List[TaskResponse])
def list_all_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    query = db.query(Task)
    
    if status:
        try:
            task_status = TaskStatus(status)
            query = query.filter(Task.status == task_status)
        except ValueError:
            pass
    
    tasks = query.order_by(Task.created_at.desc()).offset(skip).limit(limit).all()
    return tasks


@router.get("/tasks/{task_id}", response_model=dict)
def get_task_detail(
    task_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    user = db.query(User).filter(User.id == task.user_id).first()
    result = db.query(Result).filter(Result.task_id == task_id).first()
    logs = db.query(TaskLog).filter(TaskLog.task_id == task_id).order_by(TaskLog.created_at.asc()).all()
    
    return {
        "task": {
            "id": task.id,
            "name": task.task_name,
            "description": task.description,
            "status": task.status.value,
            "progress": task.progress,
            "progress_message": task.progress_message,
            "error_message": task.error_message,
            "retry_count": task.retry_count,
            "gene_expression_path": task.gene_expression_path,
            "methylation_path": task.methylation_path,
            "cnv_path": task.cnv_path,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
            "completed_at": task.completed_at
        },
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name
        } if user else None,
        "result": {
            "id": result.id,
            "diagnosis_result": result.diagnosis_result,
            "diagnosis_confidence": result.diagnosis_confidence,
            "explanation_text": result.explanation_text,
            "feature_importance": result.feature_importance
        } if result else None,
        "logs": [
            {
                "id": log.id,
                "stage": log.stage,
                "message": log.message,
                "log_level": log.log_level,
                "created_at": log.created_at
            }
            for log in logs
        ]
    }


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_as_admin(
    task_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    logs = db.query(TaskLog).filter(TaskLog.task_id == task_id).all()
    for log in logs:
        db.delete(log)
    
    result = db.query(Result).filter(Result.task_id == task_id).first()
    if result:
        db.delete(result)
    
    db.delete(task)
    db.commit()


@router.get("/errors", response_model=List[dict])
def get_system_errors(
    limit: int = 50,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    failed_tasks = db.query(Task).filter(
        Task.status == TaskStatus.FAILED
    ).order_by(Task.updated_at.desc()).limit(limit).all()
    
    error_logs = db.query(TaskLog).filter(
        TaskLog.log_level.in_(["ERROR", "CRITICAL"])
    ).order_by(TaskLog.created_at.desc()).limit(limit).all()
    
    return {
        "failed_tasks": [
            {
                "task_id": t.id,
                "task_name": t.task_name,
                "user_id": t.user_id,
                "error_message": t.error_message,
                "retry_count": t.retry_count,
                "failed_at": t.updated_at
            }
            for t in failed_tasks
        ],
        "error_logs": [
            {
                "id": log.id,
                "task_id": log.task_id,
                "stage": log.stage,
                "message": log.message,
                "log_level": log.log_level,
                "created_at": log.created_at
            }
            for log in error_logs
        ]
    }
