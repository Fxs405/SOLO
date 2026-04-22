from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from functools import wraps
from app import db
from app.admin import admin
from app.forms import UserEditForm, SystemSettingForm
from app.models import User, DataUpload, ProcessTask, InferenceTask, SystemLog, SystemSetting
from app.utils import log_error

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('您没有权限访问此页面', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_uploads = DataUpload.query.count()
    total_processes = ProcessTask.query.count()
    total_inferences = InferenceTask.query.count()
    
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_logs = SystemLog.query.order_by(SystemLog.timestamp.desc()).limit(20).all()
    
    admin_count = User.query.filter_by(role='admin').count()
    regular_user_count = total_users - admin_count
    
    completed_processes = ProcessTask.query.filter_by(status='completed').count()
    error_processes = ProcessTask.query.filter_by(status='error').count()
    
    completed_inferences = InferenceTask.query.filter_by(status='completed').count()
    error_inferences = InferenceTask.query.filter_by(status='error').count()
    
    return render_template(
        'admin/dashboard.html',
        title='管理员仪表盘',
        total_users=total_users,
        total_uploads=total_uploads,
        total_processes=total_processes,
        total_inferences=total_inferences,
        recent_users=recent_users,
        recent_logs=recent_logs,
        admin_count=admin_count,
        regular_user_count=regular_user_count,
        completed_processes=completed_processes,
        error_processes=error_processes,
        completed_inferences=completed_inferences,
        error_inferences=error_inferences
    )

@admin.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    pagination = User.query.order_by(
        User.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    users = pagination.items
    
    return render_template(
        'admin/users.html',
        title='用户管理',
        users=users,
        pagination=pagination
    )

@admin.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    form = UserEditForm(obj=user)
    
    if form.validate_on_submit():
        try:
            user.username = form.username.data
            user.email = form.email.data
            user.role = form.role.data
            
            db.session.commit()
            
            log_error(
                module='admin',
                message=f'管理员 {current_user.username} 修改了用户 {user.username} 的信息',
                level='INFO',
                user_id=current_user.id
            )
            
            flash('用户信息已更新', 'success')
            return redirect(url_for('admin.users'))
        
        except Exception as e:
            log_error(
                module='admin',
                message=f'修改用户信息失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('更新失败，请重试', 'danger')
    
    return render_template(
        'admin/edit_user.html',
        title='编辑用户',
        user=user,
        form=form
    )

@admin.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('您不能删除自己的账户', 'danger')
        return redirect(url_for('admin.users'))
    
    try:
        username = user.username
        
        DataUpload.query.filter_by(user_id=user.id).delete()
        ProcessTask.query.filter_by(user_id=user.id).delete()
        InferenceTask.query.filter_by(user_id=user.id).delete()
        
        db.session.delete(user)
        db.session.commit()
        
        log_error(
            module='admin',
            message=f'管理员 {current_user.username} 删除了用户 {username}',
            level='WARNING',
            user_id=current_user.id
        )
        
        flash(f'用户 {username} 已删除', 'success')
    
    except Exception as e:
        log_error(
            module='admin',
            message=f'删除用户失败: {str(e)}',
            exception=e,
            user_id=current_user.id
        )
        db.session.rollback()
        flash('删除失败，请重试', 'danger')
    
    return redirect(url_for('admin.users'))

@admin.route('/settings')
@login_required
@admin_required
def settings():
    settings = SystemSetting.query.order_by(SystemSetting.updated_at.desc()).all()
    
    return render_template(
        'admin/settings.html',
        title='系统设置',
        settings=settings
    )

@admin.route('/settings/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_setting():
    form = SystemSettingForm()
    
    if form.validate_on_submit():
        try:
            setting = SystemSetting(
                key=form.key.data,
                value=form.value.data,
                description=form.description.data,
                updated_by=current_user.id
            )
            
            db.session.add(setting)
            db.session.commit()
            
            log_error(
                module='admin',
                message=f'管理员 {current_user.username} 添加了系统设置: {form.key.data}',
                level='INFO',
                user_id=current_user.id
            )
            
            flash('系统设置已添加', 'success')
            return redirect(url_for('admin.settings'))
        
        except Exception as e:
            log_error(
                module='admin',
                message=f'添加系统设置失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('添加失败，请重试', 'danger')
    
    return render_template(
        'admin/edit_setting.html',
        title='添加系统设置',
        form=form,
        is_edit=False
    )

@admin.route('/settings/<int:setting_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_setting(setting_id):
    setting = SystemSetting.query.get_or_404(setting_id)
    form = SystemSettingForm(obj=setting)
    
    if form.validate_on_submit():
        try:
            setting.key = form.key.data
            setting.value = form.value.data
            setting.description = form.description.data
            setting.updated_by = current_user.id
            
            db.session.commit()
            
            log_error(
                module='admin',
                message=f'管理员 {current_user.username} 修改了系统设置: {form.key.data}',
                level='INFO',
                user_id=current_user.id
            )
            
            flash('系统设置已更新', 'success')
            return redirect(url_for('admin.settings'))
        
        except Exception as e:
            log_error(
                module='admin',
                message=f'修改系统设置失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('更新失败，请重试', 'danger')
    
    return render_template(
        'admin/edit_setting.html',
        title='编辑系统设置',
        form=form,
        is_edit=True
    )

@admin.route('/logs')
@login_required
@admin_required
def logs():
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    pagination = SystemLog.query.order_by(
        SystemLog.timestamp.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    logs = pagination.items
    
    return render_template(
        'admin/logs.html',
        title='系统日志',
        logs=logs,
        pagination=pagination
    )

@admin.route('/api/stats')
@login_required
@admin_required
def get_stats():
    stats = {
        'users': {
            'total': User.query.count(),
            'admin': User.query.filter_by(role='admin').count(),
            'regular': User.query.filter_by(role='user').count()
        },
        'tasks': {
            'uploads': DataUpload.query.count(),
            'processes': {
                'total': ProcessTask.query.count(),
                'completed': ProcessTask.query.filter_by(status='completed').count(),
                'error': ProcessTask.query.filter_by(status='error').count()
            },
            'inferences': {
                'total': InferenceTask.query.count(),
                'completed': InferenceTask.query.filter_by(status='completed').count(),
                'error': InferenceTask.query.filter_by(status='error').count()
            }
        }
    }
    return jsonify(stats)
