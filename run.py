from app import create_app, db
from app.models import User, DataUpload, ProcessTask, InferenceTask, Explanation, SystemLog, SystemSetting

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'DataUpload': DataUpload,
        'ProcessTask': ProcessTask,
        'InferenceTask': InferenceTask,
        'Explanation': Explanation,
        'SystemLog': SystemLog,
        'SystemSetting': SystemSetting
    }

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("数据库初始化完成！")
    
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@example.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("默认管理员账户已创建: admin / admin123")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@example.com',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("默认管理员账户已创建: admin / admin123")
    
    print("=" * 50)
    print("多组学癌症辅助诊断系统")
    print("=" * 50)
    print()
    print("默认管理员账户:")
    print("  用户名: admin")
    print("  密码: admin123")
    print()
    print("访问地址: http://127.0.0.1:5000")
    print()
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
