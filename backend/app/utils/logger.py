import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.models.task import Task
from app.models.result import TaskLog


def setup_logger(name: str = "multiomics_system", log_file: Optional[str] = None) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    if log_file:
        log_path = Path(settings.LOGS_DIR) / log_file
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


class TaskLogger:
    def __init__(self, db: Session, task_id: int):
        self.db = db
        self.task_id = task_id
        self.logger = setup_logger(
            name=f"task_{task_id}",
            log_file=f"task_{task_id}.log"
        )
    
    def log(self, stage: str, message: str, log_level: str = "INFO"):
        task_log = TaskLog(
            task_id=self.task_id,
            stage=stage,
            message=message,
            log_level=log_level
        )
        self.db.add(task_log)
        self.db.commit()
        
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        level = level_map.get(log_level, logging.INFO)
        self.logger.log(level, f"[{stage}] {message}")
    
    def info(self, stage: str, message: str):
        self.log(stage, message, "INFO")
    
    def debug(self, stage: str, message: str):
        self.log(stage, message, "DEBUG")
    
    def warning(self, stage: str, message: str):
        self.log(stage, message, "WARNING")
    
    def error(self, stage: str, message: str):
        self.log(stage, message, "ERROR")
    
    def critical(self, stage: str, message: str):
        self.log(stage, message, "CRITICAL")


def get_task_logger(db: Session, task_id: int) -> TaskLogger:
    return TaskLogger(db, task_id)


logger = setup_logger()
