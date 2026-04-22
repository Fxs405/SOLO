from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models import db, Task, TaskStatus, User, SystemLog
from backend.routes.auth import admin_required, log_system_action

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/system/stats', methods=['GET'])
@admin_required
def get_system_stats():
    user_id = get_jwt_identity()
    
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    admin_users = User.query.filter_by(role='admin').count()
    
    total_tasks = Task.query.count()
    completed_tasks = Task.query.filter_by(status=TaskStatus.COMPLETED.value).count()
    failed_tasks = Task.query.filter_by(status=TaskStatus.FAILED.value).count()
    running_tasks = Task.query.filter(
        Task.status.in_([TaskStatus.PROCESSING.value, TaskStatus.INFERENCING.value])
    ).count()
    pending_tasks = Task.query.filter_by(status=TaskStatus.PENDING.value).count()
    
    from sqlalchemy import func
    from datetime import datetime, timedelta
    
    last_24h = datetime.utcnow() - timedelta(hours=24)
    last_7d = datetime.utcnow() - timedelta(days=7)
    
    tasks_24h = Task.query.filter(Task.created_at >= last_24h).count()
    tasks_7d = Task.query.filter(Task.created_at >= last_7d).count()
    
    logs_24h = SystemLog.query.filter(SystemLog.created_at >= last_24h).count()
    error_logs = SystemLog.query.filter(
        SystemLog.log_level.in_(['ERROR', 'WARNING']),
        SystemLog.created_at >= last_24h
    ).count()
    
    stats = {
        'users': {
            'total': total_users,
            'active': active_users,
            'admin': admin_users,
            'inactive': total_users - active_users
        },
        'tasks': {
            'total': total_tasks,
            'completed': completed_tasks,
            'failed': failed_tasks,
            'running': running_tasks,
            'pending': pending_tasks,
            'success_rate': completed_tasks / total_tasks * 100 if total_tasks > 0 else 0
        },
        'activity': {
            'tasks_last_24h': tasks_24h,
            'tasks_last_7d': tasks_7d,
            'logs_last_24h': logs_24h,
            'error_logs_last_24h': error_logs
        }
    }
    
    log_system_action('admin', "获取系统统计信息", 'INFO', user_id)
    
    return jsonify(stats), 200

@admin_bp.route('/system/logs', methods=['GET'])
@admin_required
def get_system_logs():
    user_id = get_jwt_identity()
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    log_level = request.args.get('level', None)
    module = request.args.get('module', None)
    
    query = SystemLog.query
    
    if log_level:
        query = query.filter_by(log_level=log_level)
    
    if module:
        query = query.filter_by(module=module)
    
    query = query.order_by(SystemLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    log_system_action('admin', f"查看系统日志 - 第{page}页", 'INFO', user_id)
    
    return jsonify({
        'logs': [log.to_dict() for log in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@admin_bp.route('/system/logs/<int:log_id>', methods=['GET'])
@admin_required
def get_system_log(log_id):
    user_id = get_jwt_identity()
    
    log = SystemLog.query.get(log_id)
    
    if not log:
        return jsonify({'error': '日志不存在'}), 404
    
    return jsonify(log.to_dict()), 200

@admin_bp.route('/tasks/all', methods=['GET'])
@admin_required
def get_all_tasks():
    user_id = get_jwt_identity()
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status_filter = request.args.get('status', None)
    user_filter = request.args.get('user_id', None, type=int)
    
    query = Task.query
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if user_filter:
        query = query.filter_by(user_id=user_filter)
    
    query = query.order_by(Task.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    tasks_with_users = []
    for task in pagination.items:
        task_dict = task.to_dict()
        user = User.query.get(task.user_id)
        task_dict['username'] = user.username if user else 'Unknown'
        tasks_with_users.append(task_dict)
    
    log_system_action('admin', f"查看所有任务 - 第{page}页", 'INFO', user_id)
    
    return jsonify({
        'tasks': tasks_with_users,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@admin_bp.route('/tasks/<int:task_id>/force-status', methods=['PUT'])
@admin_required
def force_task_status(task_id):
    user_id = get_jwt_identity()
    
    data = request.get_json()
    
    if not data or 'status' not in data:
        return jsonify({'error': '缺少状态参数'}), 400
    
    valid_statuses = [s.value for s in TaskStatus]
    if data['status'] not in valid_statuses:
        return jsonify({'error': f'无效状态。有效状态: {valid_statuses}'}), 400
    
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    old_status = task.status
    task.status = data['status']
    db.session.commit()
    
    from backend.models import TaskLog
    log = TaskLog(
        task_id=task_id,
        log_level='WARNING',
        message=f"管理员强制更改状态: {old_status} -> {data['status']}",
        stage='admin_override'
    )
    db.session.add(log)
    db.session.commit()
    
    log_system_action(
        'admin', 
        f"强制更改任务 {task_id} 状态: {old_status} -> {data['status']}", 
        'WARNING', 
        user_id
    )
    
    return jsonify({
        'message': '任务状态已更新',
        'task': task.to_dict()
    }), 200

@admin_bp.route('/users/<int:user_id>/tasks', methods=['GET'])
@admin_required
def get_user_tasks(user_id):
    admin_id = get_jwt_identity()
    
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status_filter = request.args.get('status', None)
    
    query = Task.query.filter_by(user_id=user_id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    query = query.order_by(Task.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    log_system_action('admin', f"查看用户 {user.username} 的任务", 'INFO', admin_id)
    
    return jsonify({
        'user': user.to_dict(),
        'tasks': [task.to_dict() for task in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@admin_bp.route('/system/health', methods=['GET'])
@admin_required
def health_check():
    user_id = get_jwt_identity()
    
    import os
    from backend.config import Config
    
    health_status = {
        'database': 'healthy',
        'storage': 'healthy',
        'torch': 'unavailable',
        'shap': 'unavailable',
        'matplotlib': 'unavailable'
    }
    
    try:
        db.session.execute('SELECT 1')
        health_status['database'] = 'healthy'
    except Exception as e:
        health_status['database'] = f'unhealthy: {e}'
    
    try:
        upload_folder = Config.UPLOAD_FOLDER
        os.makedirs(upload_folder, exist_ok=True)
        test_file = os.path.join(upload_folder, '.health_check.tmp')
        with open(test_file, 'w') as f:
            f.write('health')
        os.remove(test_file)
        health_status['storage'] = 'healthy'
    except Exception as e:
        health_status['storage'] = f'unhealthy: {e}'
    
    try:
        import torch
        health_status['torch'] = 'available'
        health_status['torch_version'] = torch.__version__
        health_status['cuda_available'] = torch.cuda.is_available()
    except ImportError:
        pass
    
    try:
        import shap
        health_status['shap'] = 'available'
    except ImportError:
        pass
    
    try:
        import matplotlib
        health_status['matplotlib'] = 'available'
    except ImportError:
        pass
    
    overall_healthy = all(
        v == 'healthy' or v == 'available' 
        for k, v in health_status.items() 
        if k in ['database', 'storage']
    )
    
    log_system_action('admin', "执行系统健康检查", 'INFO', user_id)
    
    return jsonify({
        'status': 'healthy' if overall_healthy else 'degraded',
        'components': health_status,
        'timestamp': __import__('datetime').datetime.utcnow().isoformat()
    }), 200

@admin_bp.route('/system/cleanup', methods=['POST'])
@admin_required
def cleanup_old_data():
    user_id = get_jwt_identity()
    config = current_app.config
    
    from datetime import datetime, timedelta
    
    days = request.args.get('days', 30, type=int)
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    cleaned_count = 0
    errors = []
    
    try:
        from backend.models import TaskLog, SystemLog
        
        old_task_logs = TaskLog.query.filter(TaskLog.created_at < cutoff).delete()
        old_system_logs = SystemLog.query.filter(SystemLog.created_at < cutoff).delete()
        
        db.session.commit()
        
        cleaned_count = old_task_logs + old_system_logs
        
        log_system_action(
            'admin', 
            f"清理 {days} 天前的数据，删除 {cleaned_count} 条日志", 
            'INFO', 
            user_id
        )
        
        return jsonify({
            'message': '清理完成',
            'cleaned_count': cleaned_count,
            'cutoff_days': days
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'清理失败: {str(e)}'}), 500

from flask import current_app
