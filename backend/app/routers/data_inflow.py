from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Form
from sqlalchemy.orm import Session
from typing import Optional, List
from pathlib import Path
import aiofiles

from app.database import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus, DataType
from app.schemas.task import (
    TaskCreate, TaskResponse, TaskUpdate, FileUploadResponse
)
from app.utils.auth import get_current_active_user
from app.utils.file_handler import (
    get_task_dir, generate_unique_filename, validate_file_extension,
    ensure_directories
)

router = APIRouter(prefix="/data-inflow", tags=["数据流入"])
ensure_directories()


@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    new_task = Task(
        user_id=current_user.id,
        task_name=task_data.task_name,
        description=task_data.description,
        status=TaskStatus.PENDING
    )
    
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    
    return new_task


@router.get("/tasks", response_model=List[TaskResponse])
def list_tasks(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    tasks = db.query(Task).filter(
        Task.user_id == current_user.id
    ).offset(skip).limit(limit).all()
    return tasks


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(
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


@router.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    update_data: TaskUpdate,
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
    
    if task.status not in [TaskStatus.PENDING, TaskStatus.UPLOADED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务已开始处理，无法修改"
        )
    
    if update_data.task_name:
        task.task_name = update_data.task_name
    if update_data.description is not None:
        task.description = update_data.description
    
    db.commit()
    db.refresh(task)
    
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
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
    
    db.delete(task)
    db.commit()


@router.post("/tasks/{task_id}/upload/gene-expression", response_model=FileUploadResponse)
async def upload_gene_expression(
    task_id: int,
    file: UploadFile = File(...),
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
    
    if task.status not in [TaskStatus.PENDING, TaskStatus.UPLOADED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务已开始处理，无法上传文件"
        )
    
    data_type = DataType.GENE_EXPRESSION
    if not validate_file_extension(file.filename, data_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件格式。支持的格式: {', '.join(['.csv', '.tsv', '.txt', '.xlsx'])}"
        )
    
    task_dir = get_task_dir(current_user.id, task_id)
    new_filename = generate_unique_filename(file.filename, data_type)
    file_path = task_dir / new_filename
    
    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)
    
    task.gene_expression_path = str(file_path)
    task.status = TaskStatus.UPLOADED
    db.commit()
    
    return FileUploadResponse(
        success=True,
        message="基因表达数据上传成功",
        file_path=str(file_path),
        file_type=data_type
    )


@router.post("/tasks/{task_id}/upload/methylation", response_model=FileUploadResponse)
async def upload_methylation(
    task_id: int,
    file: UploadFile = File(...),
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
    
    if task.status not in [TaskStatus.PENDING, TaskStatus.UPLOADED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务已开始处理，无法上传文件"
        )
    
    data_type = DataType.METHYLATION
    if not validate_file_extension(file.filename, data_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件格式。支持的格式: {', '.join(['.csv', '.tsv', '.txt', '.xlsx'])}"
        )
    
    task_dir = get_task_dir(current_user.id, task_id)
    new_filename = generate_unique_filename(file.filename, data_type)
    file_path = task_dir / new_filename
    
    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)
    
    task.methylation_path = str(file_path)
    task.status = TaskStatus.UPLOADED
    db.commit()
    
    return FileUploadResponse(
        success=True,
        message="甲基化数据上传成功",
        file_path=str(file_path),
        file_type=data_type
    )


@router.post("/tasks/{task_id}/upload/cnv", response_model=FileUploadResponse)
async def upload_cnv(
    task_id: int,
    file: UploadFile = File(...),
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
    
    if task.status not in [TaskStatus.PENDING, TaskStatus.UPLOADED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务已开始处理，无法上传文件"
        )
    
    data_type = DataType.CNV
    if not validate_file_extension(file.filename, data_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件格式。支持的格式: {', '.join(['.csv', '.tsv', '.txt', '.xlsx'])}"
        )
    
    task_dir = get_task_dir(current_user.id, task_id)
    new_filename = generate_unique_filename(file.filename, data_type)
    file_path = task_dir / new_filename
    
    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)
    
    task.cnv_path = str(file_path)
    task.status = TaskStatus.UPLOADED
    db.commit()
    
    return FileUploadResponse(
        success=True,
        message="CNV数据上传成功",
        file_path=str(file_path),
        file_type=data_type
    )
