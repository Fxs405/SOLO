import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import app

if __name__ == '__main__':
    print('=' * 60)
    print('  SOLO - 多组学智能诊断系统')
    print('=' * 60)
    print()
    print('服务地址: http://localhost:5000')
    print('API 地址: http://localhost:5000/api')
    print()
    print('默认管理员账户:')
    print('  用户名: admin')
    print('  密码: admin123')
    print()
    print('前端地址: http://localhost:3000')
    print('=' * 60)
    print()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
