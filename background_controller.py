# -*- coding: utf-8 -*-
"""
后台控制器 - 使用 Win32 SendMessage 实现不占用鼠标键盘的自动化
"""
import win32gui
import win32api
import win32con
import time
import random
from typing import Optional, Tuple


class BackgroundController:
    """后台控制器 - 通过 Win32 API 向窗口发送消息"""

    def __init__(self, window_title: str = "向僵尸开炮"):
        """
        初始化后台控制器

        Args:
            window_title: 窗口标题
        """
        self.window_title = window_title
        self.hwnd: Optional[int] = None
        self.rect: Optional[Tuple[int, int, int, int]] = None
        self.connected = False

    def connect(self) -> bool:
        """
        连接到目标窗口

        Returns:
            是否连接成功
        """
        try:
            # 尝试多种窗口标题（按优先级排序）
            search_titles = [
                "向僵尸开炮",       # 游戏窗口标题
                "向僵尸开炮",       # 备选
                "僵尸",             # 部分匹配
                self.window_title,  # 配置的标题
            ]

            for title in search_titles:
                self.hwnd = win32gui.FindWindow(None, title)
                if self.hwnd:
                    print(f"[后台] 找到窗口: {title}")
                    break

            if not self.hwnd:
                print(f"[后台] 未找到游戏窗口")
                print(f"[后台] 尝试的标题: {search_titles}")
                print(f"[后台] 请确保游戏窗口已打开")
                return False

            # 获取窗口位置
            self.rect = win32gui.GetWindowRect(self.hwnd)
            left, top, right, bottom = self.rect
            width = right - left
            height = bottom - top

            print(f"[后台] 连接成功!")
            print(f"[后台] 窗口句柄: {self.hwnd}")
            print(f"[后台] 窗口位置: ({left}, {top})")
            print(f"[后台] 窗口大小: {width}x{height}")

            self.connected = True
            return True

        except Exception as e:
            print(f"[后台] 连接失败: {e}")
            return False

    def get_window_rect(self) -> Optional[Tuple[int, int, int, int]]:
        """
        获取窗口区域

        Returns:
            (left, top, width, height) 或 None
        """
        if not self.hwnd:
            return None

        try:
            rect = win32gui.GetWindowRect(self.hwnd)
            left, top, right, bottom = rect
            return (left, top, right - left, bottom - top)
        except:
            return None

    def click(self, x: int, y: int, random_offset: int = 5) -> bool:
        """
        后台点击（窗口内坐标）

        Args:
            x: 窗口内X坐标
            y: 窗口内Y坐标
            random_offset: 随机偏移范围

        Returns:
            是否成功
        """
        if not self.hwnd:
            print("[后台] 未连接窗口")
            return False

        try:
            # 添加随机偏移
            if random_offset > 0:
                x += random.randint(-random_offset, random_offset)
                y += random.randint(-random_offset, random_offset)

            # 构造 lParam (低16位是x，高16位是y)
            lParam = win32api.MAKELONG(x, y)

            # 发送鼠标消息
            # WM_LBUTTONDOWN = 0x0201
            # WM_LBUTTONUP = 0x0202
            win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONDOWN,
                                win32con.MK_LBUTTON, lParam)
            time.sleep(0.03 + random.uniform(0, 0.02))
            win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONUP, 0, lParam)

            return True

        except Exception as e:
            print(f"[后台] 点击失败: {e}")
            return False

    def click_screen(self, screen_x: int, screen_y: int, random_offset: int = 5) -> bool:
        """
        点击屏幕绝对坐标（自动转换为窗口内坐标）

        Args:
            screen_x: 屏幕X坐标
            screen_y: 屏幕Y坐标
            random_offset: 随机偏移范围

        Returns:
            是否成功
        """
        if not self.rect:
            return False

        # 转换为窗口内坐标
        x = screen_x - self.rect[0]
        y = screen_y - self.rect[1]

        return self.click(x, y, random_offset)

    def click_relative(self, rel_x: float, rel_y: float) -> bool:
        """
        点击相对位置（0-1之间）

        Args:
            rel_x: 相对X坐标 (0-1)
            rel_y: 相对Y坐标 (0-1)

        Returns:
            是否成功
        """
        if not self.rect:
            return False

        left, top, right, bottom = self.rect
        width = right - left
        height = bottom - top

        x = int(width * rel_x)
        y = int(height * rel_y)

        return self.click(x, y)

    def send_key(self, key: str) -> bool:
        """
        后台发送按键

        Args:
            key: 按键名称 (如 'ENTER', 'SPACE', 'ESC')

        Returns:
            是否成功
        """
        if not self.hwnd:
            return False

        try:
            # VK码映射
            vk_map = {
                'ENTER': win32con.VK_RETURN,
                'RETURN': win32con.VK_RETURN,
                'SPACE': win32con.VK_SPACE,
                'ESC': win32con.VK_ESCAPE,
                'ESCAPE': win32con.VK_ESCAPE,
                'TAB': win32con.VK_TAB,
                'UP': win32con.VK_UP,
                'DOWN': win32con.VK_DOWN,
                'LEFT': win32con.VK_LEFT,
                'RIGHT': win32con.VK_RIGHT,
            }

            vk = vk_map.get(key.upper())
            if not vk:
                # 单个字符
                vk = ord(key.upper())

            # 发送按键消息
            win32gui.PostMessage(self.hwnd, win32con.WM_KEYDOWN, vk, 0)
            time.sleep(0.05)
            win32gui.PostMessage(self.hwnd, win32con.WM_KEYUP, vk, 0)

            return True

        except Exception as e:
            print(f"[后台] 发送按键失败: {e}")
            return False

    def is_window_valid(self) -> bool:
        """检查窗口是否仍然有效"""
        if not self.hwnd:
            return False
        return win32gui.IsWindow(self.hwnd)

    def bring_to_front(self) -> bool:
        """将窗口置顶（可选，用于调试）"""
        if not self.hwnd:
            return False
        try:
            win32gui.SetForegroundWindow(self.hwnd)
            return True
        except:
            return False


# 全局后台控制器实例
background = BackgroundController()


# 测试代码
if __name__ == "__main__":
    ctrl = BackgroundController("向僵尸开炮")

    if ctrl.connect():
        print("\n测试后台点击...")
        # 点击窗口中央
        ctrl.click_relative(0.5, 0.5)
        print("点击完成")

        # 获取窗口信息
        rect = ctrl.get_window_rect()
        print(f"\n窗口区域: {rect}")
