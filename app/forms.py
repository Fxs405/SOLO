from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from app.models import User
from flask import current_app

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class RegistrationForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired()])
    password2 = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('注册')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('该用户名已被使用')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('该邮箱已被注册')

class DataUploadForm(FlaskForm):
    data_type = SelectField('数据类型', choices=[
        ('gene_expression', '基因表达数据'),
        ('methylation', '甲基化数据'),
        ('cnv', 'CNV数据')
    ], validators=[DataRequired()])
    data_file = FileField('选择文件', validators=[
        FileRequired(),
        FileAllowed(['csv', 'txt', 'tsv', 'vcf', 'bed'], '不支持的文件格式')
    ])
    description = TextAreaField('描述', validators=[Length(max=500)])
    submit = SubmitField('上传')

class ProcessConfigForm(FlaskForm):
    data_upload_id = SelectField('选择数据', coerce=int, validators=[DataRequired()])
    process_type = SelectField('处理类型', choices=[
        ('cleaning', '数据清洗'),
        ('normalization', '标准化'),
        ('alignment', '数据对齐'),
        ('full_pipeline', '完整流程')
    ], validators=[DataRequired()])
    task_name = StringField('任务名称', validators=[Length(max=200)])
    submit = SubmitField('开始处理')

class InferenceConfigForm(FlaskForm):
    process_task_id = SelectField('选择处理后的数据', coerce=int, validators=[DataRequired()])
    model_name = SelectField('选择模型', choices=[
        ('default_model', '默认诊断模型'),
        ('model_v1', '模型 v1.0'),
        ('model_v2', '模型 v2.0')
    ], validators=[DataRequired()])
    submit = SubmitField('开始推理')

class ExplanationConfigForm(FlaskForm):
    inference_task_id = SelectField('选择推理任务', coerce=int, validators=[DataRequired()])
    explanation_type = SelectField('解释类型', choices=[
        ('feature_importance', '特征重要性'),
        ('shap', 'SHAP分析'),
        ('lime', 'LIME解释'),
        ('all', '全部解释')
    ], validators=[DataRequired()])
    submit = SubmitField('生成解释')

class UserEditForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=2, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    role = SelectField('角色', choices=[
        ('user', '普通用户'),
        ('admin', '管理员')
    ], validators=[DataRequired()])
    submit = SubmitField('保存修改')

class SystemSettingForm(FlaskForm):
    key = StringField('设置键', validators=[DataRequired()])
    value = TextAreaField('设置值', validators=[DataRequired()])
    description = TextAreaField('描述', validators=[Length(max=255)])
    submit = SubmitField('保存设置')
