import asyncio
from typing import Optional, Callable, Any, Tuple
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.task import Task, TaskStatus
from app.utils.logger import TaskLogger, logger
from app.config import settings


class AnomalyHandler:
    def __init__(self, db: Session, task: Task):
        self.db = db
        self.task = task
        self.logger = TaskLogger(db, task.id)
        self.max_retries = settings.MAX_RETRY_TIMES
        self.retry_delay = settings.RETRY_DELAY_SECONDS
    
    async def execute_with_retry(
        self,
        func: Callable,
        stage_name: str,
        *args,
        **kwargs
    ) -> Tuple[bool, Any]:
        attempt = 0
        last_error = None
        
        while attempt < self.max_retries:
            try:
                self.logger.info(stage_name, f"执行 {stage_name} (尝试 {attempt + 1}/{self.max_retries})")
                
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                self.logger.info(stage_name, f"{stage_name} 执行成功")
                return True, result
                
            except Exception as e:
                attempt += 1
                last_error = e
                error_msg = f"{stage_name} 执行失败 (尝试 {attempt}/{self.max_retries}): {str(e)}"
                self.logger.error(stage_name, error_msg)
                
                if attempt < self.max_retries:
                    self.task.status = TaskStatus.RETRYING
                    self.task.retry_count = attempt
                    self.task.progress_message = f"{stage_name} 失败，正在重试... ({attempt}/{self.max_retries})"
                    self.db.commit()
                    
                    self.logger.warning(stage_name, f"等待 {self.retry_delay} 秒后重试...")
                    await asyncio.sleep(self.retry_delay)
                else:
                    self.logger.critical(stage_name, f"所有重试尝试都失败了，任务将标记为失败")
        
        return False, last_error
    
    def handle_failure(self, error: Exception, stage: str):
        self.task.status = TaskStatus.FAILED
        self.task.error_message = f"在 {stage} 阶段发生错误: {str(error)}"
        self.task.progress_message = f"任务失败: {stage}"
        self.db.commit()
        
        self.logger.critical(stage, f"任务失败: {str(error)}")
        self._notify_admin(error, stage)
    
    def _notify_admin(self, error: Exception, stage: str):
        logger.critical(f"[管理员通知] 任务 {self.task.id} 在 {stage} 阶段失败: {str(error)}")
    
    async def rollback(self, stage: str) -> bool:
        try:
            self.logger.warning(stage, f"开始回滚操作...")
            self.task.progress_message = f"正在回滚到上一个稳定状态..."
            self.db.commit()
            
            await asyncio.sleep(0.5)
            
            if stage == "数据处理":
                self.task.status = TaskStatus.UPLOADED
                self.logger.warning(stage, f"回滚到数据上传状态")
            elif stage == "模型推理":
                self.task.status = TaskStatus.PROCESSED
                self.logger.warning(stage, f"回滚到数据处理完成状态")
            elif stage == "结果解释":
                self.task.status = TaskStatus.INFERRED
                self.logger.warning(stage, f"回滚到模型推理完成状态")
            else:
                self.task.status = TaskStatus.PENDING
            
            self.task.error_message = None
            self.db.commit()
            
            self.logger.warning(stage, f"回滚完成")
            return True
            
        except Exception as e:
            self.logger.error(stage, f"回滚失败: {str(e)}")
            return False
    
    def update_progress(self, progress: int, message: str):
        self.task.progress = progress
        self.task.progress_message = message
        self.db.commit()


def check_task_health(db: Session, task: Task) -> dict:
    health_info = {
        "task_id": task.id,
        "status": task.status.value,
        "current_stage": task.current_stage,
        "progress": task.progress,
        "retry_count": task.retry_count,
        "error_count": 1 if task.error_message else 0,
        "is_healthy": True,
        "warnings": []
    }
    
    if task.status == TaskStatus.FAILED:
        health_info["is_healthy"] = False
        health_info["warnings"].append(f"任务失败: {task.error_message}")
    
    if task.retry_count >= 2:
        health_info["warnings"].append(f"重试次数较多: {task.retry_count} 次")
    
    if task.status in [TaskStatus.PROCESSING, TaskStatus.INFERRING, TaskStatus.EXPLAINING]:
        if task.progress == 0:
            health_info["warnings"].append("任务可能已停滞，进度为0")
    
    return health_info
