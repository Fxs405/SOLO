import os
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime

from app.config import settings
from app.models.task import DataType


ALLOWED_EXTENSIONS = {
    DataType.GENE_EXPRESSION: [".csv", ".tsv", ".txt", ".xlsx"],
    DataType.METHYLATION: [".csv", ".tsv", ".txt", ".xlsx"],
    DataType.CNV: [".csv", ".tsv", ".txt", ".xlsx"]
}


def ensure_directories():
    directories = [settings.UPLOAD_DIR, settings.RESULTS_DIR, settings.LOGS_DIR]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


def get_user_upload_dir(user_id: int) -> Path:
    user_dir = Path(settings.UPLOAD_DIR) / f"user_{user_id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def get_task_dir(user_id: int, task_id: int) -> Path:
    task_dir = get_user_upload_dir(user_id) / f"task_{task_id}"
    task_dir.mkdir(parents=True, exist_ok=True)
    return task_dir


def get_results_dir(task_id: int) -> Path:
    results_dir = Path(settings.RESULTS_DIR) / f"task_{task_id}"
    results_dir.mkdir(parents=True, exist_ok=True)
    return results_dir


def get_logs_dir(task_id: int) -> Path:
    logs_dir = Path(settings.LOGS_DIR) / f"task_{task_id}"
    logs_dir.mkdir(parents=True, exist_ok=True)
    return logs_dir


def sanitize_filename(filename: str) -> str:
    filename = os.path.basename(filename)
    filename = filename.replace(" ", "_")
    filename = "".join(c for c in filename if c.isalnum() or c in "._-")
    return filename


def generate_unique_filename(original_filename: str, data_type: DataType) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    original_filename = sanitize_filename(original_filename)
    name, ext = os.path.splitext(original_filename)
    
    new_filename = f"{data_type.value}_{timestamp}_{unique_id}{ext}"
    return new_filename


def validate_file_extension(filename: str, data_type: DataType) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    allowed_exts = ALLOWED_EXTENSIONS.get(data_type, [])
    return ext in allowed_exts


def get_file_size(file_path: Path) -> int:
    if file_path.exists():
        return file_path.stat().st_size
    return 0


def format_file_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"
