from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt
)
from datetime import datetime
from functools import wraps

from backend.models import db, User, UserRole, SystemLog

auth_bp = Blueprint('auth', __name__)

def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user or not user.is_admin():
            return jsonify({'error': '需要管理员权限'}), 403
        return fn(*args, **kwargs)
    return wrapper

def log_system_action(module, message, level='INFO', user_id=None, request_path=None, request_method=None):
    try:
        log = SystemLog(
            log_level=level,
            module=module,
            message=message,
            user_id=user_id,
            request_path=request_path or request.path,
            request_method=request_method or request.method,
            ip_address=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        current_app.logger.error(f"Failed to log action: {e}")

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or 'username' not in data or 'email' not in data or 'password' not in data:
        return jsonify({'error': '缺少必要字段'}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': '用户名已存在'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': '邮箱已被注册'}), 400
    
    user = User(
        username=data['username'],
        email=data['email'],
        role=UserRole.USER.value
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    log_system_action('auth', f"用户注册成功: {user.username}", 'INFO', user.id)
    
    return jsonify({
        'message': '注册成功',
        'user': user.to_dict()
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'error': '缺少用户名或密码'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if not user or not user.check_password(data['password']):
        log_system_action('auth', f"登录失败: {data['username']}", 'WARNING')
        return jsonify({'error': '用户名或密码错误'}), 401
    
    if not user.is_active:
        return jsonify({'error': '账户已被禁用'}), 403
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    log_system_action('auth', f"用户登录: {user.username}", 'INFO', user.id)
    
    return jsonify({
        'message': '登录成功',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 401
    
    new_access_token = create_access_token(identity=user.id)
    
    return jsonify({
        'access_token': new_access_token
    }), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    return jsonify(user.to_dict()), 200

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    data = request.get_json()
    
    if 'email' in data:
        if User.query.filter(User.email == data['email'], User.id != user.id).first():
            return jsonify({'error': '邮箱已被使用'}), 400
        user.email = data['email']
    
    if 'password' in data:
        user.set_password(data['password'])
    
    db.session.commit()
    
    log_system_action('auth', f"用户更新资料: {user.username}", 'INFO', user.id)
    
    return jsonify({
        'message': '资料更新成功',
        'user': user.to_dict()
    }), 200

@auth_bp.route('/users', methods=['GET'])
@admin_required
def list_users():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    role_filter = request.args.get('role', None)
    
    query = User.query
    
    if role_filter:
        query = query.filter_by(role=role_filter)
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'users': [user.to_dict() for user in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }), 200

@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user(user_id):
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    return jsonify(user.to_dict()), 200

@auth_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    data = request.get_json()
    
    if 'role' in data:
        if data['role'] not in [UserRole.ADMIN.value, UserRole.USER.value]:
            return jsonify({'error': '无效的角色'}), 400
        user.role = data['role']
    
    if 'is_active' in data:
        user.is_active = data['is_active']
    
    db.session.commit()
    
    log_system_action('auth', f"管理员更新用户: {user.username}", 'INFO', get_jwt_identity())
    
    return jsonify({
        'message': '用户更新成功',
        'user': user.to_dict()
    }), 200

@auth_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    current_user_id = get_jwt_identity()
    
    if user_id == current_user_id:
        return jsonify({'error': '不能删除自己'}), 400
    
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    log_system_action('auth', f"管理员删除用户: {username}", 'WARNING', current_user_id)
    
    return jsonify({'message': '用户删除成功'}), 200

@auth_bp.route('/admin/init', methods=['POST'])
def init_admin():
    if User.query.filter_by(role=UserRole.ADMIN.value).first():
        return jsonify({'error': '管理员已存在'}), 400
    
    admin = User(
        username='admin',
        email='admin@solo.com',
        role=UserRole.ADMIN.value,
        is_active=True
    )
    admin.set_password('admin123')
    
    db.session.add(admin)
    db.session.commit()
    
    log_system_action('auth', "初始化管理员账户", 'INFO')
    
    return jsonify({
        'message': '管理员账户初始化成功',
        'username': 'admin',
        'password': 'admin123',
        'note': '请立即修改默认密码'
    }), 201
