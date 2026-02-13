"""
打包脚本 - 使用 PyInstaller 将程序打包成 exe
"""
import os
import subprocess
import sys


def build():
    """执行打包"""
    print("=" * 50)
    print("股票监控 - 打包工具")
    print("=" * 50)

    # 检查 PyInstaller
    try:
        import PyInstaller
        print(f"PyInstaller 版本: {PyInstaller.__version__}")
    except ImportError:
        print("错误: 未安装 PyInstaller")
        print("请运行: pip install pyinstaller")
        return False

    # 主程序文件
    main_file = "main_tkinter.py"

    if not os.path.exists(main_file):
        print(f"错误: 找不到 {main_file}")
        return False

    # PyInstaller 命令
    cmd = [
        "pyinstaller",
        "--name=股票监控",
        "--onefile",
        "--windowed",
        "--icon=assets/icon.ico" if os.path.exists("assets/icon.ico") else "",
        "--add-data=config.py;.",
        "--add-data=core;core",
        "--add-data=utils;utils",
        "--hidden-import=akshare",
        "--hidden-import=yfinance",
        "--hidden-import=PIL",
        main_file
    ]

    # 移除空参数
    cmd = [c for c in cmd if c]

    print(f"\n执行命令: {' '.join(cmd)}\n")

    try:
        result = subprocess.run(cmd, check=True)
        print("\n" + "=" * 50)
        print("打包完成!")
        print("exe 文件位置: dist/股票监控.exe")
        print("=" * 50)
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n打包失败: {e}")
        return False


if __name__ == "__main__":
    build()
