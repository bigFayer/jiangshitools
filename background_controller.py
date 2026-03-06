# -*- coding: utf-8 -*-
"""
后台控制器 - 使用 Win32 SendMessage 实现不占用鼠标键盘的自动化
支持多种后台点击方法，适配不同类型的游戏窗口
"""
import win32gui
import win32api
import win32con
import time
import random
import ctypes
from typing import Optional, Tuple

# Windows API 常量
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001

# 尝试导入 comtypes 用于 UI Automation
try:
    import comtypes.client
    HAS_COMTYPES = True
except ImportError:
    HAS_COMTYPES = False
    print("[后台] comtypes 未安装，UI Automation 不可用")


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
        self.click_method = "postmessage"  # postmessage, sendmessage, uiautomation

        # UI Automation 相关
        self.ui_automation = None
        self.target_element = None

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
                "僵尸",             # 部分匹配
                self.window_title,  # 配置的标题
            ]

            for title in search_titles:
                self.hwnd = win32gui.FindWindow(None, title)
                if self.hwnd:
                    print(f"[后台] 找到窗口: {title}")
                    break

            if not self.hwnd:
                # 尝试枚举窗口查找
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

            # 尝试初始化 UI Automation
            if HAS_COMTYPES:
                try:
                    self.ui_automation = comtypes.client.CreateObject(
                        "{ff48dba4-60ef-4201-aa87-54103eef594e}"  # IUIAutomation
                    )
                    # 获取窗口元素
                    self.target_element = self.ui_automation.ElementFromHandle(self.hwnd)
                    print(f"[后台] UI Automation 初始化成功")
                    self.click_method = "uiautomation"
                except Exception as e:
                    print(f"[后台] UI Automation 初始化失败: {e}")
                    self.click_method = "sendmessage"  # 回退到 SendMessage
            else:
                self.click_method = "sendmessage"
                print(f"[后台] 使用 SendMessage 模式")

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
        支持多种点击方法，自动选择最有效的方式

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

            if self.click_method == "uiautomation" and self.target_element:
                # 方法1: UI Automation（对现代应用更有效）
                return self._click_via_uiautomation(x, y)

            elif self.click_method == "sendmessage":
                # 方法2: SendMessage（同步发送，更可靠）
                # 先发送鼠标移动消息
                win32gui.SendMessage(self.hwnd, WM_MOUSEMOVE, 0, lParam)
                time.sleep(0.01)

                # 发送按下和抬起消息
                win32gui.SendMessage(self.hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lParam)
                time.sleep(0.05 + random.uniform(0, 0.02))
                win32gui.SendMessage(self.hwnd, WM_LBUTTONUP, 0, lParam)

                return True

            else:
                # 方法3: PostMessage（异步发送，原方法）
                win32gui.PostMessage(self.hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lParam)
                time.sleep(0.03 + random.uniform(0, 0.02))
                win32gui.PostMessage(self.hwnd, WM_LBUTTONUP, 0, lParam)

                return True

        except Exception as e:
            print(f"[后台] 点击失败: {e}")
            return False

    def _click_via_uiautomation(self, x: int, y: int) -> bool:
        """
        使用 UI Automation 进行点击
        对现代应用（包括 Chromium 内核）更有效

        Args:
            x: 窗口内X坐标
            y: 窗口内Y坐标

        Returns:
            是否成功
        """
        try:
            if not self.target_element:
                return False

            # 获取窗口的 bounding rectangle
            rect = self.target_element.CurrentBoundingRectangle
            if rect:
                # 计算屏幕绝对坐标
                screen_x = rect.left + x
                screen_y = rect.top + y

                # 使用 mouse_event 模拟点击（不移动光标）
                # 注意：这仍然可能会被某些应用检测为模拟输入
                import ctypes
                from ctypes import wintypes

                # 设置光标位置但不触发移动事件
                ctypes.windll.user32.SetCursorPos(screen_x, screen_y)
                time.sleep(0.01)

                # 发送鼠标事件
                MOUSEEVENTF_LEFTDOWN = 0x0002
                MOUSEEVENTF_LEFTUP = 0x0004

                ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                time.sleep(0.05)
                ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

                return True

        except Exception as e:
            print(f"[后台] UI Automation 点击失败: {e}")
            # 回退到 SendMessage
            self.click_method = "sendmessage"
            lParam = win32api.MAKELONG(x, y)
            win32gui.SendMessage(self.hwnd, WM_MOUSEMOVE, 0, lParam)
            win32gui.SendMessage(self.hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lParam)
            time.sleep(0.05)
            win32gui.SendMessage(self.hwnd, WM_LBUTTONUP, 0, lParam)
            return True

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
