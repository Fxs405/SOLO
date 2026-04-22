import traceback
import logging
from datetime import datetime
from functools import wraps
from flask import current_app, flash, redirect, url_for
from app import db
from app.models import SystemLog
from threading import Timer

class RetryHandler:
    def __init__(self, max_attempts=3, delay=2):
        self.max_attempts = max_attempts
        self.delay = delay
    
    def retry(self, func, *args, **kwargs):
        last_exception = None
        for attempt in range(self.max_attempts):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                log_error(
                    module=func.__module__,
                    message=f"重试尝试 {attempt + 1}/{self.max_attempts} 失败: {str(e)}",
                    exception=e
                )
                if attempt < self.max_attempts - 1:
                    import time
                    time.sleep(self.delay)
        
        raise last_exception

class RollbackHandler:
    def __init__(self):
        self.rollback_stack = []
    
    def add_rollback_step(self, step_func, *args, **kwargs):
        self.rollback_stack.append((step_func, args, kwargs))
    
    def execute_rollback(self):
        log_error(
            module='RollbackHandler',
            message='开始执行回滚操作',
            level='WARNING'
        )
        while self.rollback_stack:
            step_func, args, kwargs = self.rollback_stack.pop()
            try:
                step_func(*args, **kwargs)
                log_error(
                    module='RollbackHandler',
                    message=f'回滚步骤执行成功: {step_func.__name__}',
                    level='INFO'
                )
            except Exception as e:
                log_error(
                    module='RollbackHandler',
                    message=f'回滚步骤执行失败: {step_func.__name__}',
                    exception=e
                )

def log_error(module, message, level='ERROR', exception=None, user_id=None, task_id=None):
    try:
        log_entry = SystemLog(
            level=level,
            module=module,
            message=message,
            user_id=user_id,
            task_id=task_id
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        print(f"日志记录失败: {str(e)}")
    
    logger = logging.getLogger(module)
    if exception:
        logger.error(f"{message}\n{traceback.format_exc()}")
    else:
        if level == 'ERROR':
            logger.error(message)
        elif level == 'WARNING':
            logger.warning(message)
        elif level == 'INFO':
            logger.info(message)

def with_exception_handling(module_name, user_id=None, task_id=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                log_error(
                    module=module_name,
                    message=f"执行 {func.__name__} 时发生错误: {str(e)}",
                    exception=e,
                    user_id=user_id,
                    task_id=task_id
                )
                raise
        return wrapper
    return decorator

def safe_execute(func, *args, default=None, module_name='unknown', **kwargs):
    try:
        return func(*args, **kwargs)
    except Exception as e:
        log_error(
            module=module_name,
            message=f"安全执行 {func.__name__} 失败: {str(e)}",
            exception=e
        )
        return default

class AsyncTaskMonitor:
    def __init__(self, check_interval=10):
        self.check_interval = check_interval
        self.active_tasks = {}
    
    def register_task(self, task_id, task_func, user_id=None):
        self.active_tasks[task_id] = {
            'func': task_func,
            'user_id': user_id,
            'status': 'running',
            'start_time': datetime.utcnow(),
            'retry_count': 0
        }
    
    def check_and_recover(self):
        current_time = datetime.utcnow()
        for task_id, task_info in list(self.active_tasks.items()):
            if task_info['status'] == 'running':
                elapsed = (current_time - task_info['start_time']).total_seconds()
                if elapsed > 300 and task_info['retry_count'] < 3:
                    log_error(
                        module='AsyncTaskMonitor',
                        message=f"任务 {task_id} 执行超时，正在重试...",
                        level='WARNING',
                        user_id=task_info['user_id'],
                        task_id=task_id
                    )
                    task_info['retry_count'] += 1
                    self._retry_task(task_id, task_info)
    
    def _retry_task(self, task_id, task_info):
        try:
            task_info['func']()
            task_info['status'] = 'completed'
        except Exception as e:
            log_error(
                module='AsyncTaskMonitor',
                message=f"任务 {task_id} 重试失败: {str(e)}",
                exception=e,
                user_id=task_info['user_id'],
                task_id=task_id
            )
            if task_info['retry_count'] >= 3:
                task_info['status'] = 'failed'
                log_error(
                    module='AsyncTaskMonitor',
                    message=f"任务 {task_id} 重试次数已达上限，标记为失败",
                    level='ERROR',
                    user_id=task_info['user_id'],
                    task_id=task_id
                )

retry_handler = RetryHandler()
rollback_handler = RollbackHandler()
task_monitor = AsyncTaskMonitor()
