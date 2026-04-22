from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
import os
from app import db
from app.result_explanation import result_explanation
from app.forms import ExplanationConfigForm
from app.models import Explanation, InferenceTask
from app.utils import log_error

def get_available_inferences():
    return InferenceTask.query.filter_by(
        user_id=current_user.id,
        status='completed'
    ).all()

@result_explanation.route('/explain', methods=['GET', 'POST'])
@login_required
def explain():
    form = ExplanationConfigForm()
    
    available_inferences = get_available_inferences()
    form.inference_task_id.choices = [(0, '请选择推理任务')] + [
        (i.id, f"推理任务 #{i.id} - {i.model_name}") for i in available_inferences
    ]
    
    selected_inference_id = request.args.get('inference_id', type=int)
    if selected_inference_id:
        form.inference_task_id.data = selected_inference_id
    
    if form.validate_on_submit():
        try:
            inference_task_id = form.inference_task_id.data
            explanation_type = form.explanation_type.data
            
            inference_task = InferenceTask.query.get(inference_task_id)
            if not inference_task or inference_task.user_id != current_user.id:
                flash('无效的推理任务选择', 'danger')
                return redirect(url_for('result_explanation.explain'))
            
            explanation = Explanation(
                inference_task_id=inference_task_id,
                explanation_type=explanation_type,
                status='pending'
            )
            
            db.session.add(explanation)
            db.session.commit()
            
            log_error(
                module='result_explanation',
                message=f'用户 {current_user.username} 创建了解释任务，类型: {explanation_type}',
                level='INFO',
                user_id=current_user.id
            )
            
            flash(f'解释任务已创建，类型: {explanation_type}', 'success')
            return redirect(url_for('result_explanation.detail', explanation_id=explanation.id))
        
        except Exception as e:
            log_error(
                module='result_explanation',
                message=f'创建解释任务失败: {str(e)}',
                exception=e,
                user_id=current_user.id
            )
            db.session.rollback()
            flash('创建解释任务失败，请重试', 'danger')
    
    recent_explanations = Explanation.query.join(InferenceTask).filter(
        InferenceTask.user_id == current_user.id
    ).order_by(Explanation.created_at.desc()).limit(5).all()
    
    return render_template(
        'result_explanation/explain.html',
        title='结果解释',
        form=form,
        available_inferences=available_inferences,
        recent_explanations=recent_explanations
    )

@result_explanation.route('/explain/<int:explanation_id>')
@login_required
def detail(explanation_id):
    explanation = Explanation.query.get_or_404(explanation_id)
    
    if explanation.inference_task.user_id != current_user.id and not current_user.is_admin():
        flash('您没有权限查看此解释', 'danger')
        return redirect(url_for('result_explanation.explain'))
    
    return render_template(
        'result_explanation/detail.html',
        title='解释详情',
        explanation=explanation
    )

@result_explanation.route('/explain/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    pagination = Explanation.query.join(InferenceTask).filter(
        InferenceTask.user_id == current_user.id
    ).order_by(
        Explanation.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    explanations = pagination.items
    
    return render_template(
        'result_explanation/history.html',
        title='解释历史',
        explanations=explanations,
        pagination=pagination
    )

@result_explanation.route('/api/explanation-methods')
@login_required
def list_methods():
    methods = [
        {
            'id': 'feature_importance',
            'name': '特征重要性',
            'description': '分析各特征对预测结果的贡献度',
            'chart_type': 'bar_chart'
        },
        {
            'id': 'shap',
            'name': 'SHAP分析',
            'description': 'SHAP值分析各特征对预测的影响',
            'chart_type': 'summary_plot, force_plot'
        },
        {
            'id': 'lime',
            'name': 'LIME解释',
            'description': '局部可解释模型-agnostic解释',
            'chart_type': 'feature_contribution'
        },
        {
            'id': 'all',
            'name': '全部解释',
            'description': '生成所有类型的解释',
            'chart_type': 'multiple'
        }
    ]
    return jsonify({'methods': methods})
