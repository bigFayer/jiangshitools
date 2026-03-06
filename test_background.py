# -*- coding: utf-8 -*-
"""
后台模式测试脚本
测试 Win32 SendMessage 是否能向微信小游戏发送点击消息
"""
import time
import sys
import io

# 修复控制台编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("=" * 50)
print("后台模式测试")
print("=" * 50)

# 1. 测试 pywin32 是否安装
print("\n[1] 检查 pywin32...")
try:
    import win32gui
    import win32api
    import win32con
    print("    ✓ pywin32 已安装")
except ImportError as e:
    print(f"    ✗ pywin32 未安装: {e}")
    print("    请运行: pip install pywin32")
    sys.exit(1)

# 2. 测试查找窗口
print("\n[2] 查找游戏窗口...")
from background_controller import BackgroundController

ctrl = BackgroundController("向僵尸开炮")
if ctrl.connect():
    print("    ✓ 窗口连接成功")
else:
    print("    ✗ 未找到窗口，请确保游戏已打开")
    sys.exit(1)

# 3. 获取窗口信息
print("\n[3] 窗口信息:")
rect = ctrl.get_window_rect()
if rect:
    print(f"    位置: ({rect[0]}, {rect[1]})")
    print(f"    大小: {rect[2]}x{rect[3]}")

# 4. 测试后台点击
print("\n[4] 测试后台点击...")
print("    将在 3 秒后点击窗口中央...")
print("    期间你可以切换到其他窗口测试是否不影响操作")

for i in range(3, 0, -1):
    print(f"    {i}...")
    time.sleep(1)

# 点击窗口中央
if ctrl.click_relative(0.5, 0.5):
    print("    ✓ 后台点击已发送")
else:
    print("    ✗ 点击失败")

# 5. 等待观察
print("\n[5] 测试完成!")
print("    如果游戏有反应（比如点击了某个按钮），说明后台模式可用")
print("    如果没有反应，可能是游戏不支持后台消息")
print("\n    你现在可以尝试:")
print("    - 切换到其他窗口，再次运行此脚本")
print("    - 观察游戏是否在不活动状态下响应点击")

# 6. 额外测试：连续点击
print("\n" + "=" * 50)
print("是否进行连续点击测试？(y/n)")
choice = input("> ").strip().lower()

if choice == 'y':
    print("\n连续点击测试开始 (10次，间隔1秒)")
    print("切换到其他窗口，观察游戏是否响应...")

    for i in range(10):
        # 随机位置点击
        import random
        rel_x = 0.3 + random.random() * 0.4  # 0.3-0.7
        rel_y = 0.3 + random.random() * 0.4  # 0.3-0.7
        ctrl.click_relative(rel_x, rel_y)
        print(f"    点击 {i+1}/10: ({rel_x:.2f}, {rel_y:.2f})")
        time.sleep(1)

    print("\n连续点击测试完成!")
