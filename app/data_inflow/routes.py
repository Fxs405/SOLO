from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from app import db
from app.data_inflow import data_inflow
from app.forms import DataUploadForm
from app.models import DataUpload, ProcessTask
from app.utils import log_error, with_exception_handling, retry_handler

def allowed_file(filename, allowed_extensions=None):
    if allowed_extensions is None:
        allowed_extensions = current_app.config['ALLOWED_EXTENSIONS']
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

@data_inflow.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    form = DataUploadForm()
    
    if form.validate_on_submit():
        try:
            file = form.data_file.data
            data_type = form.data_type.data
            description = form.description.data or ''
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                unique_filename = f"{current_user.id}_{timestamp}_{filename}"
                
                upload_subfolder = os.path.join(
                    current_app.config['UPLOAD_FOLDER'],
                    str(current_user.id)
                )
                os.makedirs(upload_subfolder, exist_ok=True)
                
                file_path = os.path.join(upload_subfolder, unique_filename)
                
                @retry_handler.retry
                def save_file():
                    file.save(file_path)
                
                save_file()
                
                file_size = os.path.getsize(file_path)
                
                data_upload = DataUpload(
                    user_id=current_user.id,
                    data_type=data_type,
                    filename=filename,
                    file_path=file_path,
                    file_size=file_size,
                    status='uploaded',
                    description=description
                )
                
                db.session.add(data_upload)
                db.session.commit()
                
                log_error(
                    module='data_inflow',
                    message=f'用户 {current_user.username} 成功上传文件: {filename}',
                    level='INFO',
                    user_id=current_user.id
                )
                
                flash(f'文件 {filename} 上传成功！', 'success')
                return redirect(url_for('data_inflow.history'))
            else:
                flash('不支持的文件格式。支持的格式: csv, txt, tsv, vcf, bed', 'danger')
        
        except Exception as e:
            log_error(
                module='data_inflow',
                message=f'文件上传失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('文件上传失败，请重试。', 'danger')
    
    recent_uploads = DataUpload.query.filter_by(
        user_id=current_user.id
    ).order_by(DataUpload.upload_time.desc()).limit(5).all()
    
    return render_template(
        'data_inflow/upload.html',
        title='数据流入',
        form=form,
        recent_uploads=recent_uploads,
        allowed_extensions=current_app.config['ALLOWED_EXTENSIONS']
    )

@data_inflow.route('/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    pagination = DataUpload.query.filter_by(
        user_id=current_user.id
    ).order_by(
        DataUpload.upload_time.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    uploads = pagination.items
    
    return render_template(
        'data_inflow/history.html',
        title='上传历史',
        uploads=uploads,
        pagination=pagination
    )

@data_inflow.route('/upload/<int:upload_id>')
@login_required
def detail(upload_id):
    upload = DataUpload.query.get_or_404(upload_id)
    
    if upload.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此数据', 'danger')
        return redirect(url_for('data_inflow.history'))
    
    processes = ProcessTask.query.filter_by(
        data_upload_id=upload.id
    ).order_by(ProcessTask.created_at.desc()).all()
    
    return render_template(
        'data_inflow/detail.html',
        title='数据详情',
        upload=upload,
        processes=processes
    )

@data_inflow.route('/upload/<int:upload_id>/delete', methods=['POST'])
@login_required
def delete(upload_id):
    upload = DataUpload.query.get_or_404(upload_id)
    
    if upload.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限删除此数据', 'danger')
        return redirect(url_for('data_inflow.history'))
    
    try:
        if os.path.exists(upload.file_path):
            os.remove(upload.file_path)
        
        db.session.delete(upload)
        db.session.commit()
        
        log_error(
            module='data_inflow',
            message=f'用户 {current_user.username} 删除了上传数据: {upload.filename}',
            level='INFO',
            user_id=current_user.id
        )
        
        flash('数据已成功删除', 'success')
    
    except Exception as e:
        log_error(
            module='data_inflow',
            message=f'删除数据失败: {str(e)}',
            exception=e,
            user_id=current_user.id
        )
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('data_inflow.history'))
