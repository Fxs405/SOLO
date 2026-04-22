from flask import render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from datetime import datetime
import os
from app import db
from app.result_display import result_display
from app.models import InferenceTask, Explanation, ProcessTask, DataUpload, SystemLog
from app.utils import log_error

@result_display.route('/results')
@login_required
def results():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    completed_inferences = InferenceTask.query.filter_by(
        user_id=current_user.id,
        status='completed'
    ).order_by(
        InferenceTask.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    total_inferences = InferenceTask.query.filter_by(user_id=current_user.id).count()
    completed_count = InferenceTask.query.filter_by(user_id=current_user.id, status='completed').count()
    error_count = InferenceTask.query.filter_by(user_id=current_user.id, status='error').count()
    
    recent_logs = SystemLog.query.filter_by(
        user_id=current_user.id
    ).order_by(SystemLog.timestamp.desc()).limit(20).all()
    
    return render_template(
        'result_display/results.html',
        title='结果展示',
        inferences=completed_inferences.items,
        pagination=completed_inferences,
        total_inferences=total_inferences,
        completed_count=completed_count,
        error_count=error_count,
        recent_logs=recent_logs
    )

@result_display.route('/results/<int:inference_id>')
@login_required
def detail(inference_id):
    inference_task = InferenceTask.query.get_or_404(inference_id)
    
    if inference_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此结果', 'danger')
        return redirect(url_for('result_display.results'))
    
    explanations = Explanation.query.filter_by(
        inference_task_id=inference_task.id
    ).order_by(Explanation.created_at.desc()).all()
    
    process_task = ProcessTask.query.get(inference_task.process_task_id)
    data_upload = DataUpload.query.get(process_task.data_upload_id) if process_task else None
    
    return render_template(
        'result_display/detail.html',
        title='结果详情',
        inference_task=inference_task,
        explanations=explanations,
        process_task=process_task,
        data_upload=data_upload
    )

@result_display.route('/results/logs')
@login_required
def logs():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    logs = SystemLog.query.filter_by(
        user_id=current_user.id
    ).order_by(
        SystemLog.timestamp.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template(
        'result_display/logs.html',
        title='处理日志',
        logs=logs.items,
        pagination=logs
    )

@result_display.route('/api/dashboard/stats')
@login_required
def get_stats():
    total_inferences = InferenceTask.query.filter_by(user_id=current_user.id).count()
    completed_count = InferenceTask.query.filter_by(user_id=current_user.id, status='completed').count()
    error_count = InferenceTask.query.filter_by(user_id=current_user.id, status='error').count()
    
    total_uploads = DataUpload.query.filter_by(user_id=current_user.id).count()
    total_processes = ProcessTask.query.filter_by(user_id=current_user.id).count()
    
    return jsonify({
        'stats': {
            'total_inferences': total_inferences,
            'completed_count': completed_count,
            'error_count': error_count,
            'total_uploads': total_uploads,
            'total_processes': total_processes
        }
    })

@result_display.route('/api/results/<int:inference_id>/export')
@login_required
def export_result(inference_id):
    inference_task = InferenceTask.query.get_or_404(inference_id)
    
    if inference_task.user_id != current_user.id and not current_user.is_admin():
        return jsonify({'error': '无权访问'}), 403
    
    export_data = {
        'inference_id': inference_task.id,
        'model_name': inference_task.model_name,
        'created_at': inference_task.created_at.isoformat(),
        'status': inference_task.status
    }
    
    return jsonify(export_data)
