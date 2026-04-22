from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
import pandas as pd

from backend.models import db, Task, TaskLog, TaskStatus, DataType
from backend.routes.auth import admin_required, log_system_action
from backend.services import DataProcessor, AIAgent, ModelInferenceService, ResultExplainer

task_bp = Blueprint('task', __name__)

def allowed_file(filename, config):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS

def create_task_log(task_id, message, level='INFO', stage=None):
    log = TaskLog(
        task_id=task_id,
        log_level=level,
        message=message,
        stage=stage
    )
    db.session.add(log)
    db.session.commit()

@task_bp.route('/tasks', methods=['POST'])
@jwt_required()
def create_task():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'task_name' not in data:
        return jsonify({'error': '缺少任务名称'}), 400
    
    task = Task(
        task_name=data['task_name'],
        description=data.get('description', ''),
        user_id=user_id,
        status=TaskStatus.PENDING.value
    )
    
    db.session.add(task)
    db.session.commit()
    
    create_task_log(task.id, "任务创建成功", 'INFO', 'initialization')
    log_system_action('task', f"创建任务: {task.task_name}", 'INFO', user_id)
    
    return jsonify({
        'message': '任务创建成功',
        'task': task.to_dict()
    }), 201

@task_bp.route('/tasks', methods=['GET'])
@jwt_required()
def list_tasks():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status_filter = request.args.get('status', None)
    
    from backend.models import User
    user = User.query.get(user_id)
    
    query = Task.query
    if not user.is_admin():
        query = query.filter_by(user_id=user_id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    query = query.order_by(Task.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'tasks': [task.to_dict() for task in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@task_bp.route('/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    user_id = get_jwt_identity()
    
    from backend.models import User
    user = User.query.get(user_id)
    
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权访问此任务'}), 403
    
    return jsonify(task.to_dict()), 200

@task_bp.route('/tasks/<int:task_id>/upload', methods=['POST'])
@jwt_required()
def upload_data(task_id):
    user_id = get_jwt_identity()
    config = current_app.config
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    if 'file' not in request.files:
        return jsonify({'error': '没有选择文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if not allowed_file(file.filename, config):
        return jsonify({'error': f'不支持的文件格式。支持: {config.ALLOWED_EXTENSIONS}'}), 400
    
    os.makedirs(config['UPLOAD_FOLDER'], exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    secure_name = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4().hex}_{timestamp}_{secure_name}"
    file_path = os.path.join(config['UPLOAD_FOLDER'], unique_filename)
    
    file.save(file_path)
    
    task.raw_data_path = file_path
    task.status = TaskStatus.UPLOADED.value
    
    data_type = request.form.get('data_type', DataType.GENE_EXPRESSION.value)
    task.data_type = data_type
    
    try:
        df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_csv(file_path, sep='\t')
        task.sample_count = len(df)
        task.feature_count = len(df.columns)
    except Exception as e:
        current_app.logger.warning(f"Failed to read file for stats: {e}")
    
    db.session.commit()
    
    create_task_log(task_id, f"文件上传成功: {secure_name}", 'INFO', 'upload')
    log_system_action('task', f"任务 {task_id} 上传文件: {secure_name}", 'INFO', user_id)
    
    return jsonify({
        'message': '文件上传成功',
        'file_path': file_path,
        'task': task.to_dict()
    }), 200

@task_bp.route('/tasks/<int:task_id>/process', methods=['POST'])
@jwt_required()
def process_task(task_id):
    user_id = get_jwt_identity()
    config = current_app.config
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    if not task.raw_data_path or not os.path.exists(task.raw_data_path):
        return jsonify({'error': '未找到原始数据文件'}), 400
    
    task.status = TaskStatus.PROCESSING.value
    db.session.commit()
    create_task_log(task_id, "开始数据预处理", 'INFO', 'preprocessing')
    
    try:
        processor = DataProcessor(config)
        
        is_valid, issues = processor.validate_file(task.raw_data_path)
        
        if issues:
            for issue in issues[:5]:
                if isinstance(issue, dict):
                    create_task_log(task_id, issue.get('message', str(issue)), 'WARNING', 'validation')
                else:
                    create_task_log(task_id, str(issue), 'WARNING', 'validation')
        
        agent = AIAgent(config)
        
        try:
            df = pd.read_csv(task.raw_data_path)
        except:
            df = pd.read_csv(task.raw_data_path, sep='\t')
        
        data_summary = processor.get_data_summary(df)
        
        strategy = agent.select_processing_strategy(data_summary, [task.data_type])
        
        for reason in strategy['reasoning']:
            create_task_log(task_id, f"AI决策: {reason}", 'INFO', 'agent_decision')
        
        cleaned_df = processor.load_and_clean(task.raw_data_path, strategy['imputation'])
        
        normalized_df = processor.normalize(cleaned_df, strategy['normalization'])
        
        os.makedirs(config['RESULT_FOLDER'], exist_ok=True)
        processed_path = os.path.join(config['RESULT_FOLDER'], f'processed_{task_id}.csv')
        processor.save_processed_data(normalized_df, processed_path)
        
        task.processed_data_path = processed_path
        task.status = TaskStatus.PREPROCESSED.value
        db.session.commit()
        
        create_task_log(task_id, "数据预处理完成", 'INFO', 'preprocessing')
        log_system_action('task', f"任务 {task_id} 数据预处理完成", 'INFO', user_id)
        
        return jsonify({
            'message': '数据预处理完成',
            'task': task.to_dict(),
            'data_summary': data_summary,
            'strategy': strategy
        }), 200
        
    except Exception as e:
        task.status = TaskStatus.FAILED.value
        task.error_message = str(e)
        db.session.commit()
        create_task_log(task_id, f"预处理失败: {str(e)}", 'ERROR', 'preprocessing')
        
        return jsonify({'error': f'预处理失败: {str(e)}'}), 500

@task_bp.route('/tasks/<int:task_id>/infer', methods=['POST'])
@jwt_required()
def infer_task(task_id):
    user_id = get_jwt_identity()
    config = current_app.config
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    if not task.processed_data_path or not os.path.exists(task.processed_data_path):
        return jsonify({'error': '未找到处理后的数据文件'}), 400
    
    task.status = TaskStatus.INFERENCING.value
    db.session.commit()
    create_task_log(task_id, "开始模型推理", 'INFO', 'inference')
    
    try:
        df = pd.read_csv(task.processed_data_path)
        
        input_dims = {task.data_type or 'gene_expression': len(df.columns)}
        
        inference_service = ModelInferenceService(config)
        inference_service.create_dummy_model(input_dims)
        
        modalities = {task.data_type or 'gene_expression': df}
        
        batch_mode = request.args.get('batch_mode', 'false').lower() == 'true'
        results = inference_service.infer(modalities, batch_mode=batch_mode)
        
        result_path = inference_service.save_results(results, task_id)
        
        task.result_path = result_path
        task.status = TaskStatus.COMPLETED.value
        task.completed_at = datetime.utcnow()
        task.confidence = results['confidence'][0] if results.get('confidence') else None
        task.prediction_result = str(results['prediction_labels'][0] if results.get('prediction_labels') else None)
        
        db.session.commit()
        
        create_task_log(task_id, f"推理完成: {results.get('prediction_labels', ['N/A'])}", 'INFO', 'inference')
        log_system_action('task', f"任务 {task_id} 推理完成", 'INFO', user_id)
        
        return jsonify({
            'message': '模型推理完成',
            'task': task.to_dict(),
            'results': results
        }), 200
        
    except Exception as e:
        task.status = TaskStatus.FAILED.value
        task.error_message = str(e)
        db.session.commit()
        create_task_log(task_id, f"推理失败: {str(e)}", 'ERROR', 'inference')
        
        return jsonify({'error': f'推理失败: {str(e)}'}), 500

@task_bp.route('/tasks/<int:task_id>/explain', methods=['POST'])
@jwt_required()
def explain_task(task_id):
    user_id = get_jwt_identity()
    config = current_app.config
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    if not task.processed_data_path or not os.path.exists(task.processed_data_path):
        return jsonify({'error': '未找到处理后的数据文件'}), 400
    
    create_task_log(task_id, "开始结果解释分析", 'INFO', 'explanation')
    
    try:
        df = pd.read_csv(task.processed_data_path)
        
        inference_service = ModelInferenceService(config)
        input_dims = {task.data_type or 'gene_expression': len(df.columns)}
        model = inference_service.create_dummy_model(input_dims)
        
        modalities = {task.data_type or 'gene_expression': df}
        
        results = inference_service.infer(modalities)
        
        explainer = ResultExplainer(config)
        explanation = explainer.explain(model, modalities, results)
        
        explanation_path = explainer.save_explanation(explanation, task_id)
        
        task.explanation_path = explanation_path
        db.session.commit()
        
        create_task_log(task_id, "结果解释分析完成", 'INFO', 'explanation')
        log_system_action('task', f"任务 {task_id} 解释分析完成", 'INFO', user_id)
        
        return jsonify({
            'message': '结果解释分析完成',
            'task': task.to_dict(),
            'explanation': {
                'method': explanation.get('method'),
                'top_features': explanation.get('top_features', [])[:10],
                'summary': explanation.get('summary', {}),
                'has_visualization': explanation.get('visualization') is not None
            }
        }), 200
        
    except Exception as e:
        create_task_log(task_id, f"解释分析失败: {str(e)}", 'ERROR', 'explanation')
        return jsonify({'error': f'解释分析失败: {str(e)}'}), 500

@task_bp.route('/tasks/<int:task_id>/logs', methods=['GET'])
@jwt_required()
def get_task_logs(task_id):
    user_id = get_jwt_identity()
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权访问此任务'}), 403
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    log_level = request.args.get('level', None)
    
    query = TaskLog.query.filter_by(task_id=task_id)
    
    if log_level:
        query = query.filter_by(log_level=log_level)
    
    query = query.order_by(TaskLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'logs': [log.to_dict() for log in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@task_bp.route('/tasks/<int:task_id>/retry', methods=['POST'])
@jwt_required()
def retry_task(task_id):
    user_id = get_jwt_identity()
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    if task.status != TaskStatus.FAILED.value:
        return jsonify({'error': '只有失败的任务才能重试'}), 400
    
    if task.retry_count >= task.max_retries:
        return jsonify({'error': '已达到最大重试次数'}), 400
    
    agent = AIAgent(current_app.config)
    error_context = {
        'type': 'processing_error',
        'message': task.error_message
    }
    
    decision = agent.handle_error(error_context, task.retry_count, task.max_retries)
    
    task.retry_count += 1
    task.status = TaskStatus.RETRYING.value
    task.error_message = None
    db.session.commit()
    
    create_task_log(task_id, f"任务重试 ({task.retry_count}/{task.max_retries}): {decision.reasoning}", 'INFO', 'retry')
    log_system_action('task', f"任务 {task_id} 开始重试", 'INFO', user_id)
    
    return jsonify({
        'message': '任务已开始重试',
        'task': task.to_dict(),
        'agent_decision': {
            'action': decision.action.value,
            'reasoning': decision.reasoning
        }
    }), 200

@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    user_id = get_jwt_identity()
    
    from backend.models import User
    user = User.query.get(user_id)
    task = Task.query.get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    if not user.is_admin() and task.user_id != user_id:
        return jsonify({'error': '无权操作此任务'}), 403
    
    task_name = task.task_name
    db.session.delete(task)
    db.session.commit()
    
    log_system_action('task', f"删除任务: {task_name}", 'INFO', user_id)
    
    return jsonify({'message': '任务删除成功'}), 200

@task_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    user_id = get_jwt_identity()
    
    from backend.models import User
    user = User.query.get(user_id)
    
    query = Task.query
    if not user.is_admin():
        query = query.filter_by(user_id=user_id)
    
    total_tasks = query.count()
    completed_tasks = query.filter_by(status=TaskStatus.COMPLETED.value).count()
    failed_tasks = query.filter_by(status=TaskStatus.FAILED.value).count()
    running_tasks = query.filter(
        Task.status.in_([TaskStatus.PROCESSING.value, TaskStatus.INFERENCING.value])
    ).count()
    
    stats = {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'failed_tasks': failed_tasks,
        'running_tasks': running_tasks,
        'success_rate': completed_tasks / total_tasks * 100 if total_tasks > 0 else 0
    }
    
    return jsonify(stats), 200
