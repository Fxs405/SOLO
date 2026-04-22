from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import os
from app import db
from app.model_inference import model_inference
from app.forms import InferenceConfigForm
from app.models import InferenceTask, ProcessTask, Explanation
from app.utils import log_error, retry_handler

def get_available_processed_data():
    return ProcessTask.query.filter_by(
        user_id=current_user.id,
        status='completed'
    ).all()

@model_inference.route('/inference', methods=['GET', 'POST'])
@login_required
def inference():
    form = InferenceConfigForm()
    
    available_data = get_available_processed_data()
    form.process_task_id.choices = [(0, '请选择处理后的数据')] + [
        (d.id, f"{d.task_name}") for d in available_data
    ]
    
    selected_process_id = request.args.get('process_id', type=int)
    if selected_process_id:
        form.process_task_id.data = selected_process_id
    
    if form.validate_on_submit():
        try:
            process_task_id = form.process_task_id.data
            model_name = form.model_name.data
            
            process_task = ProcessTask.query.get(process_task_id)
            if not process_task or process_task.user_id != current_user.id:
                flash('无效的数据选择', 'danger')
                return redirect(url_for('model_inference.inference'))
            
            inference_task = InferenceTask(
                user_id=current_user.id,
                process_task_id=process_task_id,
                model_name=model_name,
                status='pending'
            )
            
            db.session.add(inference_task)
            db.session.commit()
            
            log_error(
                module='model_inference',
                message=f'用户 {current_user.username} 创建了推理任务，模型: {model_name}',
                level='INFO',
                user_id=current_user.id
            )
            
            flash(f'推理任务已创建，使用模型: {model_name}', 'success')
            return redirect(url_for('model_inference.detail', inference_id=inference_task.id))
        
        except Exception as e:
            log_error(
                module='model_inference',
                message=f'创建推理任务失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('创建推理任务失败，请重试', 'danger')
    
    recent_inferences = InferenceTask.query.filter_by(
        user_id=current_user.id
    ).order_by(InferenceTask.created_at.desc()).limit(5).all()
    
    return render_template(
        'model_inference/inference.html',
        title='模型推理',
        form=form,
        available_data=available_data,
        recent_inferences=recent_inferences
    )

@model_inference.route('/inference/<int:inference_id>')
@login_required
def detail(inference_id):
    inference_task = InferenceTask.query.get_or_404(inference_id)
    
    if inference_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此任务', 'danger')
        return redirect(url_for('model_inference.inference'))
    
    explanations = Explanation.query.filter_by(
        inference_task_id=inference_task.id
    ).order_by(Explanation.created_at.desc()).all()
    
    return render_template(
        'model_inference/detail.html',
        title='推理任务详情',
        inference_task=inference_task,
        explanations=explanations
    )

@model_inference.route('/inference/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    pagination = InferenceTask.query.filter_by(
        user_id=current_user.id
    ).order_by(
        InferenceTask.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    inferences = pagination.items
    
    return render_template(
        'model_inference/history.html',
        title='推理历史',
        inferences=inferences,
        pagination=pagination
    )

@model_inference.route('/inference/<int:inference_id>/retry', methods=['POST'])
@login_required
def retry(inference_id):
    inference_task = InferenceTask.query.get_or_404(inference_id)
    
    if inference_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限操作此任务', 'danger')
        return redirect(url_for('model_inference.inference'))
    
    try:
        if inference_task.retry_count >= 3:
            flash('任务已达到最大重试次数', 'danger')
            return redirect(url_for('model_inference.detail', inference_id=inference_id))
        
        inference_task.status = 'pending'
        inference_task.retry_count += 1
        inference_task.error_message = None
        
        db.session.commit()
        
        log_error(
            module='model_inference',
            message=f'用户 {current_user.username} 重试推理任务: {inference_task.model_name}',
            level='INFO',
            user_id=current_user.id
        )
        
        flash('任务已重新加入队列', 'success')
    
    except Exception as e:
        log_error(
            module='model_inference',
            message=f'重试任务失败: {str(e)}',
            exception=e,
            user_id=current_user.id
        )
        db.session.rollback()
        flash('重试失败，请重试', 'danger')
    
    return redirect(url_for('model_inference.detail', inference_id=inference_id))

@model_inference.route('/api/models')
@login_required
def list_models():
    models = [
        {
            'id': 'default_model',
            'name': '默认诊断模型',
            'description': '基于多组学数据的综合癌症诊断模型',
            'version': '1.0.0',
            'accuracy': '92.5%'
        },
        {
            'id': 'model_v1',
            'name': '模型 v1.0',
            'description': '专注于早期癌症检测的模型',
            'version': '1.0.0',
            'accuracy': '89.8%'
        },
        {
            'id': 'model_v2',
            'name': '模型 v2.0',
            'description': '优化的多组学整合模型',
            'version': '2.0.0',
            'accuracy': '94.2%'
        }
    ]
    return jsonify({'models': models})
