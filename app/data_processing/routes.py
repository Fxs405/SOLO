from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from datetime import datetime
import os
from app import db
from app.data_processing import data_processing
from app.forms import ProcessConfigForm
from app.models import ProcessTask, DataUpload, InferenceTask
from app.utils import log_error, retry_handler, rollback_handler

def get_available_data():
    return DataUpload.query.filter_by(
        user_id=current_user.id,
        status='uploaded'
    ).all()

@data_processing.route('/process', methods=['GET', 'POST'])
@login_required
def process():
    form = ProcessConfigForm()
    
    available_data = get_available_data()
    form.data_upload_id.choices = [(0, '请选择数据')] + [
        (d.id, f"{d.filename} ({d.data_type})") for d in available_data
    ]
    
    if form.validate_on_submit():
        try:
            data_upload_id = form.data_upload_id.data
            process_type = form.process_type.data
            task_name = form.task_name.data or f"{process_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            data_upload = DataUpload.query.get(data_upload_id)
            if not data_upload or data_upload.user_id != current_user.id:
                flash('无效的数据选择', 'danger')
                return redirect(url_for('data_processing.process'))
            
            process_task = ProcessTask(
                user_id=current_user.id,
                data_upload_id=data_upload_id,
                task_name=task_name,
                process_type=process_type,
                status='pending'
            )
            
            db.session.add(process_task)
            db.session.commit()
            
            log_error(
                module='data_processing',
                message=f'用户 {current_user.username} 创建了处理任务: {task_name}',
                level='INFO',
                user_id=current_user.id
            )
            
            flash(f'处理任务 "{task_name}" 已创建，正在排队...', 'success')
            return redirect(url_for('data_processing.detail', process_id=process_task.id))
        
        except Exception as e:
            log_error(
                module='data_processing',
                message=f'创建处理任务失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('创建处理任务失败，请重试', 'danger')
    
    recent_processes = ProcessTask.query.filter_by(
        user_id=current_user.id
    ).order_by(ProcessTask.created_at.desc()).limit(5).all()
    
    return render_template(
        'data_processing/process.html',
        title='数据处理',
        form=form,
        available_data=available_data,
        recent_processes=recent_processes
    )

@data_processing.route('/process/<int:process_id>')
@login_required
def detail(process_id):
    process_task = ProcessTask.query.get_or_404(process_id)
    
    if process_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此任务', 'danger')
        return redirect(url_for('data_processing.process'))
    
    inferences = InferenceTask.query.filter_by(
        process_task_id=process_task.id
    ).order_by(InferenceTask.created_at.desc()).all()
    
    return render_template(
        'data_processing/detail.html',
        title='处理任务详情',
        process_task=process_task,
        inferences=inferences
    )

@data_processing.route('/process/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    pagination = ProcessTask.query.filter_by(
        user_id=current_user.id
    ).order_by(
        ProcessTask.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    processes = pagination.items
    
    return render_template(
        'data_processing/history.html',
        title='处理历史',
        processes=processes,
        pagination=pagination
    )

@data_processing.route('/process/<int:process_id>/retry', methods=['POST'])
@login_required
def retry(process_id):
    process_task = ProcessTask.query.get_or_404(process_id)
    
    if process_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限操作此任务', 'danger')
        return redirect(url_for('data_processing.process'))
    
    try:
        if process_task.retry_count >= 3:
            flash('任务已达到最大重试次数', 'danger')
            return redirect(url_for('data_processing.detail', process_id=process_id))
        
        process_task.status = 'pending'
        process_task.retry_count += 1
        process_task.error_message = None
        
        db.session.commit()
        
        log_error(
            module='data_processing',
            message=f'用户 {current_user.username} 重试处理任务: {process_task.task_name}',
            level='INFO',
            user_id=current_user.id
        )
        
        flash('任务已重新加入队列', 'success')
    
    except Exception as e:
        log_error(
            module='data_processing',
            message=f'重试任务失败: {str(e)}',
            exception=e,
            user_id=current_user.id
        )
        db.session.rollback()
        flash('重试失败，请重试', 'danger')
    
    return redirect(url_for('data_processing.detail', process_id=process_id))
