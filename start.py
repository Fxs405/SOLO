import subprocess
import sys
import os

def check_python():
    print("=" * 50)
    print("检查 Python 环境...")
    print("=" * 50)
    
    print(f"\nPython 版本: {sys.version}")
    print(f"Python 路径: {sys.executable}")
    
    return True

def check_pip():
    print("\n" + "=" * 50)
    print("检查 pip...")
    print("=" * 50)
    
    try:
        import pip
        print(f"\npip 版本: {pip.__version__}")
        return True
    except ImportError:
        print("\n✗ pip 未安装")
        return False

def install_requirements():
    print("\n" + "=" * 50)
    print("安装依赖...")
    print("=" * 50)
    
    requirements_file = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    
    if not os.path.exists(requirements_file):
        print(f"\n✗ 找不到 requirements.txt 文件: {requirements_file}")
        return False
    
    print(f"\n正在安装依赖，文件: {requirements_file}")
    print("这可能需要几分钟时间...\n")
    
    try:
        subprocess.check_call([
            sys.executable, 
            '-m', 
            'pip', 
            'install', 
            '-r', 
            requirements_file
        ])
        print("\n✓ 依赖安装成功！")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 依赖安装失败: {e}")
        return False
    except Exception as e:
        print(f"\n✗ 安装过程中出错: {e}")
        return False

def run_app():
    print("\n" + "=" * 50)
    print("启动应用程序...")
    print("=" * 50)
    
    run_file = os.path.join(os.path.dirname(__file__), 'run.py')
    
    if not os.path.exists(run_file):
        print(f"\n✗ 找不到 run.py 文件: {run_file}")
        return False
    
    print(f"\n正在启动应用程序: {run_file}")
    print("\n" + "=" * 50)
    print("应用程序启动信息:")
    print("=" * 50)
    print("\n访问地址: http://127.0.0.1:5000")
    print("按 Ctrl+C 停止服务器")
    print("\n" + "=" * 50 + "\n")
    
    try:
        subprocess.check_call([sys.executable, run_file])
        return True
    except KeyboardInterrupt:
        print("\n\n✓ 应用程序已停止")
        return True
    except Exception as e:
        print(f"\n✗ 应用程序启动失败: {e}")
        return False

def main():
    print("=" * 50)
    print("多组学癌症辅助诊断系统 - 启动助手")
    print("=" * 50)
    
    if not check_python():
        print("\n✗ Python 环境检查失败")
        input("\n按回车键退出...")
        return
    
    if not check_pip():
        print("\n✗ pip 未安装，请先安装 pip")
        input("\n按回车键退出...")
        return
    
    print("\n是否需要安装依赖？(y/n): ", end="")
    choice = input().strip().lower()
    
    if choice == 'y' or choice == 'yes':
        if not install_requirements():
            print("\n✗ 依赖安装失败，无法继续")
            input("\n按回车键退出...")
            return
    else:
        print("\n跳过依赖安装")
    
    print("\n是否启动应用程序？(y/n): ", end="")
    choice = input().strip().lower()
    
    if choice == 'y' or choice == 'yes':
        run_app()
    else:
        print("\n应用程序未启动")
        print("\n您可以手动运行: python run.py")
    
    print("\n" + "=" * 50)
    print("程序结束")
    print("=" * 50)

if __name__ == "__main__":
    main()
