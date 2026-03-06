# -*- coding: utf-8 -*-
"""
后台控制器 - 用于后台操作窗口
注意：微信小游戏（Chromium 内核）不支持 Win32 后台消息
"""
import win32gui
import win32api
import win32con
import time
import random
from typing import Optional, Tuple

# Windows API 常量
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001


class BackgroundController:
    """
    后台控制器 - 通过 Win32 API 向窗口发送消息

    警告：微信小游戏使用 Chromium 内核，不响应 Win32 消息！
    此控制器对微信小游戏无效，仅作为接口保留。
    """

    def __init__(self, window_title: str = "向僵尸开炮"):
        self.window_title = window_title
        self.hwnd: Optional[int] = None
        self.rect: Optional[Tuple[int, int, int, int]] = None
        self.connected = False

    def connect(self) -> bool:
        """连接到目标窗口"""
        try:
            search_titles = ["向僵尸开炮", "僵尸", self.window_title]

            for title in search_titles:
                self.hwnd = win32gui.FindWindow(None, title)
                if self.hwnd:
                    print(f"[后台] 找到窗口: {title}")
                    break

            if not self.hwnd:
                def callback(h, results):
                    t = win32gui.GetWindowText(h)
                    if '僵尸' in t:
                        results.append((h, t))
                results = []
                win32gui.EnumWindows(callback, results)
                if results:
                    self.hwnd = results[0][0]
                    print(f"[后台] 通过枚举找到窗口: {results[0][1]}")

            if not self.hwnd:
                print(f"[后台] 未找到游戏窗口")
                return False

            self.rect = win32gui.GetWindowRect(self.hwnd)
            left, top, right, bottom = self.rect
            width = right - left
            height = bottom - top

            print(f"[后台] 连接成功! 窗口: {width}x{height}")
            print(f"[后台] 警告: 微信小游戏可能不响应后台消息")

            self.connected = True
            return True

        except Exception as e:
            print(f"[后台] 连接失败: {e}")
            return False

    def get_window_rect(self) -> Optional[Tuple[int, int, int, int]]:
        """获取窗口区域 (left, top, width, height)"""
        if not self.hwnd:
            return None
        try:
            rect = win32gui.GetWindowRect(self.hwnd)
            left, top, right, bottom = rect
            return (left, top, right - left, bottom - top)
        except:
            return None

    def click(self, x: int, y: int, random_offset: int = 5) -> bool:
        """后台点击（窗口内坐标）- 对微信小游戏可能无效"""
        if not self.hwnd:
            return False

        try:
            if random_offset > 0:
                x += random.randint(-random_offset, random_offset)
                y += random.randint(-random_offset, random_offset)

            lParam = win32api.MAKELONG(x, y)

            # 使用 SendMessage 同步发送
            win32gui.SendMessage(self.hwnd, WM_MOUSEMOVE, 0, lParam)
            time.sleep(0.01)
            win32gui.SendMessage(self.hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lParam)
            time.sleep(0.05 + random.uniform(0, 0.02))
            win32gui.SendMessage(self.hwnd, WM_LBUTTONUP, 0, lParam)

            return True

        except Exception as e:
            print(f"[后台] 点击失败: {e}")
            return False

    def click_screen(self, screen_x: int, screen_y: int, random_offset: int = 5) -> bool:
        """点击屏幕绝对坐标"""
        if not self.rect:
            return False
        x = screen_x - self.rect[0]
        y = screen_y - self.rect[1]
        return self.click(x, y, random_offset)

    def click_relative(self, rel_x: float, rel_y: float) -> bool:
        """点击相对位置 (0-1)"""
        if not self.rect:
            return False
        left, top, right, bottom = self.rect
        x = int((right - left) * rel_x)
        y = int((bottom - top) * rel_y)
        return self.click(x, y)

    def send_key(self, key: str) -> bool:
        """后台发送按键"""
        if not self.hwnd:
            return False
        try:
            vk_map = {
                'ENTER': win32con.VK_RETURN, 'RETURN': win32con.VK_RETURN,
                'SPACE': win32con.VK_SPACE, 'ESC': win32con.VK_ESCAPE,
                'ESCAPE': win32con.VK_ESCAPE, 'TAB': win32con.VK_TAB,
            }
            vk = vk_map.get(key.upper(), ord(key.upper()))
            win32gui.PostMessage(self.hwnd, win32con.WM_KEYDOWN, vk, 0)
            time.sleep(0.05)
            win32gui.PostMessage(self.hwnd, win32con.WM_KEYUP, vk, 0)
            return True
        except Exception as e:
            print(f"[后台] 发送按键失败: {e}")
            return False

    def is_window_valid(self) -> bool:
        """检查窗口是否有效"""
        return self.hwnd and win32gui.IsWindow(self.hwnd)

    def bring_to_front(self) -> bool:
        """将窗口置顶"""
        if not self.hwnd:
            return False
        try:
            win32gui.SetForegroundWindow(self.hwnd)
            return True
        except:
            return False


# 全局实例
background = BackgroundController()


if __name__ == "__main__":
    ctrl = BackgroundController("向僵尸开炮")
    if ctrl.connect():
        print("\n测试后台点击...")
        ctrl.click_relative(0.5, 0.5)
        print("点击完成")
