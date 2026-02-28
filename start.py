# -*- coding: utf-8 -*-
"""
向僵尸开炮辅助工具 - 启动脚本
自动检查并安装依赖，然后启动主程序
"""
import subprocess
import sys
import os
import json

# 配置文件路径
CONFIG_FILE = "start_config.json"

# 必需依赖列表（导入名 -> pip包名）
REQUIRED_PACKAGES = {
    "pyautogui": "pyautogui>=0.9.53",
    "cv2": "opencv-python>=4.8.0",
    "PIL": "Pillow>=10.0.0",
    "numpy": "numpy>=1.24.0",
    "pygetwindow": "pygetwindow>=0.0.9",
    "pyperclip": "pyperclip>=1.8.2",
    "mss": "mss>=9.0.0",            # 快速截图
    "win32gui": "pywin32>=306",     # 后台控制（Windows API）
    "tkinter": None,  # 内置模块，不需要安装
}

# 可选依赖（OCR）
OPTIONAL_PACKAGES = {
    "easyocr": "easyocr>=1.7.0",
}


def load_config() -> dict:
    """加载配置"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {}


def save_config(config: dict) -> None:
    """保存配置"""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
    except:
        pass


def check_package(package_name: str) -> bool:
    """
    检查包是否已安装

    Args:
        package_name: 包名（导入名）

    Returns:
        是否已安装
    """
    try:
        __import__(package_name)
        return True
    except ImportError:
        return False


def install_package(package_spec: str) -> bool:
    """
    安装包

    Args:
        package_spec: 包规格（如 "pyautogui>=0.9.53"）

    Returns:
        是否安装成功
    """
    try:
        print(f"  正在安装 {package_spec}...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", package_spec, "-q"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return True
    except subprocess.CalledProcessError:
        # 如果安静模式失败，尝试显示输出
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package_spec])
            return True
        except subprocess.CalledProcessError:
            return False


def check_and_install_dependencies() -> bool:
    """
    检查并安装所有依赖

    Returns:
        是否所有必需依赖都已就绪
    """
    print("=" * 50)
    print("检查依赖...")
    print("=" * 50)

    # 检查必需依赖
    missing_required = []
    for import_name, package_spec in REQUIRED_PACKAGES.items():
        if check_package(import_name):
            display_name = package_spec if package_spec else f"{import_name} (内置)"
            print(f"  [OK] {display_name}")
        else:
            display_name = package_spec if package_spec else import_name
            print(f"  [缺失] {display_name}")
            if package_spec:  # 只有非内置模块才需要安装
                missing_required.append(package_spec)

    # 检查可选依赖
    print("\n可选依赖（OCR）：")
    ocr_available = False
    for import_name, package_spec in OPTIONAL_PACKAGES.items():
        if check_package(import_name):
            print(f"  [OK] {package_spec}")
            ocr_available = True
        else:
            print(f"  [未安装] {package_spec}")

    # 安装缺失的必需依赖
    if missing_required:
        print("\n" + "=" * 50)
        print("安装缺失的必需依赖...")
        print("=" * 50)

        for package_spec in missing_required:
            if not install_package(package_spec):
                print(f"  [失败] {package_spec}")
                print("\n请手动安装依赖: pip install -r requirements.txt")
                return False
            print(f"  [成功] {package_spec}")

    # 检查可选依赖状态（只显示，不自动询问安装）
    if not ocr_available:
        print("\n可选依赖（OCR）：")
        for import_name, package_spec in OPTIONAL_PACKAGES.items():
            print(f"  [未安装] {package_spec}")
        print("  提示: OCR 未安装，将使用图像匹配模式")
        print("  如需安装 OCR，请运行: pip install easyocr")

    print("\n" + "=" * 50)
    print("依赖检查完成")
    print("=" * 50)
    return True


def main():
    """主函数"""
    print("\n向僵尸开炮 - 辅助工具启动器\n")

    # 检查并安装依赖
    if not check_and_install_dependencies():
        print("\n依赖安装失败，程序退出")
        input("按回车键退出...")
        sys.exit(1)

    # 启动主程序
    print("\n启动主程序...\n")

    # 获取主程序路径
    main_script = os.path.join(os.path.dirname(__file__), "main.py")

    # 使用 subprocess 运行主程序（避免 exec 的问题）
    try:
        subprocess.call([sys.executable, main_script])
    except KeyboardInterrupt:
        print("\n程序已退出")


if __name__ == "__main__":
    main()
