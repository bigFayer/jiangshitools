# -*- coding: utf-8 -*-
"""
自动化操作模块 - 执行点击和交互操作
支持前台模式（占用鼠标）和后台模式（不占用鼠标）
"""
import pyautogui
import time
import random
from typing import Optional, Tuple
import threading

from config import config
from detector import ScreenDetector, GameState, detector

# 后台控制器
try:
    from background_controller import BackgroundController, background
    HAS_BACKGROUND = True
except ImportError:
    HAS_BACKGROUND = False
    print("[警告] 后台控制器不可用，将使用前台模式")


class AutomationController:
    """自动化控制器 - 支持前台/后台模式"""

    def __init__(self, detector_instance: ScreenDetector = None):
        """
        初始化控制器

        Args:
            detector_instance: 屏幕检测器实例
        """
        self.detector = detector_instance or detector
        self.running = False
        self.paused = False

        # 运行模式: "foreground"（前台，占用鼠标）或 "background"（后台，不占用鼠标）
        self.mode = "foreground"

        # 后台控制器
        self.background = background if HAS_BACKGROUND else None
        self.hwnd = None  # 窗口句柄

        # 设置 pyautogui 安全选项
        pyautogui.PAUSE = 0.1
        pyautogui.FAILSAFE = True  # 移动鼠标到左上角可紧急停止

        # 游戏窗口位置（需要校准）
        self.window_rect = None  # (x, y, width, height)

    def set_mode(self, mode: str) -> bool:
        """
        设置运行模式

        Args:
            mode: "foreground"（前台）或 "background"（后台）

        Returns:
            是否成功设置
        """
        if mode == "background":
            # 检查后台控制器是否可用
            if not HAS_BACKGROUND:
                print("[警告] 后台控制器未安装")
                return False

            if not self.background:
                print("[警告] 后台控制器未初始化")
                return False

            # 尝试连接后台控制器
            if not self.background.connected:
                if not self.background.connect():
                    print("[警告] 后台控制器连接失败")
                    return False

            self.mode = "background"
            print("[模式] 已切换到后台模式 - 不占用鼠标键盘")
            return True

        else:
            self.mode = "foreground"
            print("[模式] 已切换到前台模式")
            return True

    def toggle_mode(self) -> str:
        """
        切换运行模式

        Returns:
            当前模式
        """
        new_mode = "background" if self.mode == "foreground" else "foreground"
        self.set_mode(new_mode)
        return self.mode

    def calibrate_window(self) -> bool:
        """
        校准游戏窗口位置

        Returns:
            是否成功找到窗口
        """
        try:
            # 尝试通过窗口标题查找
            import pygetwindow as gw

            # 列出所有窗口用于调试
            all_windows = gw.getAllWindows()
            titled_windows = [(i, w) for i, w in enumerate(all_windows) if w.title]
            print(f"[窗口] 找到 {len(titled_windows)} 个有标题的窗口:")
            for i, w in titled_windows[:20]:  # 只显示前20个
                print(f"  [{i}] '{w.title[:50]}' ({w.width}x{w.height})")

            # 尝试多种窗口标题匹配
            search_titles = [
                config.window_title,  # 配置中的标题
                "向僵尸开炮",         # 游戏名
                "僵尸",               # 部分匹配
            ]

            found_window = None
            for title in search_titles:
                windows = gw.getWindowsWithTitle(title)
                if windows:
                    print(f"[窗口] 标题 '{title}' 找到 {len(windows)} 个窗口")
                    # 过滤有效的游戏窗口
                    valid_windows = []
                    for w in windows:
                        # 检查窗口是否有效
                        # 1. 窗口必须在可见屏幕范围内（允许一定的负值，因为可能在副屏）
                        # 2. 窗口大小应该合理（游戏窗口通常是竖屏，宽度 < 高度，或者接近正方形）
                        # 3. 窗口不能太大（排除全屏桌面）
                        is_valid = (
                            w.width > 200 and w.height > 300 and  # 最小尺寸
                            w.width < 1200 and w.height < 1400 and  # 最大尺寸（手机模拟器/小窗口）
                            w.left > -3000 and w.left < 3000 and  # 合理的x坐标
                            w.top > -500 and w.top < 2000  # 合理的y坐标
                        )
                        print(f"    - '{w.title[:30]}' ({w.width}x{w.height}) at ({w.left},{w.top}) {'✓' if is_valid else '✗'}")
                        if is_valid:
                            valid_windows.append(w)

                    if valid_windows:
                        # 选择高度最大的（游戏窗口通常是竖屏）
                        valid_windows.sort(key=lambda w: w.height, reverse=True)
                        found_window = valid_windows[0]
                        print(f"[窗口] 选择窗口: '{found_window.title}' ({found_window.width}x{found_window.height})")
                        break

            if found_window:
                self.window_rect = (
                    found_window.left,
                    found_window.top,
                    found_window.width,
                    found_window.height
                )
                print(f"[窗口] 游戏窗口区域: {self.window_rect}")
                print(f"[窗口] 窗口位置: left={found_window.left}, top={found_window.top}")
                print(f"[窗口] 窗口大小: {found_window.width}x{found_window.height}")
            else:
                print("[窗口] 未找到有效的游戏窗口")
                print("[窗口] 请检查:")
                print("  1. 游戏是否已打开")
                print("  2. 游戏窗口是否可见（不要最小化）")
                print("  3. 窗口标题是否包含 '向僵尸开炮'")
                print("[窗口] 或在GUI中点击'校准窗口'重试")

                # 不使用全屏，而是返回False让用户知道没找到
                self.window_rect = None
                self.detector.set_window_rect(None)
                return False

            # 同步设置 detector 的窗口区域
            self.detector.set_window_rect(self.window_rect)

            # 初始化后台控制器
            if HAS_BACKGROUND and self.background:
                if self.background.connect():
                    print("[后台] 后台控制器初始化成功")
                else:
                    print("[后台] 后台控制器初始化失败，将使用前台模式")

            return True

        except Exception as e:
            print(f"[窗口] 窗口查找失败: {e}")
            import traceback
            traceback.print_exc()
            self.window_rect = None
            self.detector.set_window_rect(None)
            return False

    def click(self, x: int, y: int, random_offset: int = None) -> None:
        """
        点击指定位置（带随机偏移和延时，模拟人工操作）
        根据模式选择前台或后台点击

        Args:
            x: x坐标（屏幕绝对坐标）
            y: y坐标（屏幕绝对坐标）
            random_offset: 随机偏移范围（像素），None则使用配置值
        """
        # 使用配置的偏移值
        if random_offset is None:
            random_offset = config.click_position_offset

        # 后台模式
        if self.mode == "background" and self.background and self.background.connected:
            # 转换为窗口内坐标
            if self.window_rect:
                window_x = x - self.window_rect[0]
                window_y = y - self.window_rect[1]
                self.background.click(window_x, window_y, random_offset)
            else:
                self.background.click_screen(x, y, random_offset)

            # 随机延时
            delay = config.click_delay * config.human_like_speed
            time.sleep(delay)
            return

        # 前台模式（原有逻辑）
        # 1. 添加随机位置偏移
        if random_offset > 0:
            x += random.randint(-random_offset, random_offset)
            y += random.randint(-random_offset, random_offset)

        # 2. 执行点击
        pyautogui.click(x, y)

        # 3. 随机延时
        delay = config.click_delay * config.human_like_speed
        time.sleep(delay)

    def click_relative(self, rel_x: float, rel_y: float) -> None:
        """
        点击相对位置（0-1之间的比例）

        Args:
            rel_x: 相对x坐标 (0-1)
            rel_y: 相对y坐标 (0-1)
        """
        if self.window_rect is None:
            self.calibrate_window()

        abs_x = int(self.window_rect[0] + self.window_rect[2] * rel_x)
        abs_y = int(self.window_rect[1] + self.window_rect[3] * rel_y)
        self.click(abs_x, abs_y)

    def click_at(self, x: int, y: int, random_offset: int = 5) -> None:
        """
        点击绝对位置（带随机偏移）

        Args:
            x: 屏幕x坐标
            y: 屏幕y坐标
            random_offset: 随机偏移范围（像素）
        """
        self.click(x, y, random_offset)

    def click_skill(self, skill: dict) -> None:
        """
        点击选择技能

        Args:
            skill: 技能信息字典
        """
        position = skill.get("position")
        if position:
            print(f"选择技能: {skill.get('name')} 位置: {position}")
            self.click(position[0], position[1])
            time.sleep(config.skill_select_delay)

    def click_start_battle(self) -> bool:
        """
        点击开始战斗按钮

        Returns:
            是否成功点击
        """
        screen = self.detector.capture_screen()
        position = self.detector.find_button(screen, ["开始游戏", "开始战斗", "开始", "出击"])

        if position:
            # find_button 返回窗口内坐标，需要转换为屏幕绝对坐标
            x, y = position
            if self.window_rect:
                x += self.window_rect[0]
                y += self.window_rect[1]
            print(f"点击开始战斗: OCR位置 {position} -> 屏幕坐标 ({x}, {y})")
            self.click(x, y)
            return True

        # OCR没找到，点击右下角固定位置（开始游戏按钮通常在这里）
        # 窗口右下角：x=85%, y=88%
        print("[按钮] OCR未找到，点击右下角固定位置")
        self.click_relative(0.85, 0.88)
        return True

    def click_continue(self) -> bool:
        """
        点击继续/下一关按钮

        Returns:
            是否成功点击
        """
        screen = self.detector.capture_screen()
        position = self.detector.find_button(screen, ["继续", "下一关", "确定"])

        if position:
            # 窗口内坐标转屏幕绝对坐标
            x, y = position
            if self.window_rect:
                x += self.window_rect[0]
                y += self.window_rect[1]
            print(f"点击继续: ({x}, {y})")
            self.click(x, y)
            return True

        # 尝试点击常见位置
        self.click_relative(0.5, 0.85)
        return True

    def click_retry(self) -> bool:
        """
        点击重试按钮

        Returns:
            是否成功点击
        """
        screen = self.detector.capture_screen()
        position = self.detector.find_button(screen, ["重试", "再来一次", "重新挑战"])

        if position:
            # 窗口内坐标转屏幕绝对坐标
            x, y = position
            if self.window_rect:
                x += self.window_rect[0]
                y += self.window_rect[1]
            print(f"点击重试: ({x}, {y})")
            self.click(x, y)
            return True

        # 尝试点击常见位置
        self.click_relative(0.5, 0.8)
        return True

    def scroll_down(self, clicks: int = 3) -> None:
        """
        向下滚动

        Args:
            clicks: 滚动次数
        """
        pyautogui.scroll(-clicks * 100)
        time.sleep(0.3)

    def scroll_up(self, clicks: int = 3) -> None:
        """
        向上滚动

        Args:
            clicks: 滚动次数
        """
        pyautogui.scroll(clicks * 100)
        time.sleep(0.3)

    def wait_for_state(self, target_state: GameState, timeout: float = 30.0,
                       check_interval: float = 1.0) -> bool:
        """
        等待特定游戏状态

        Args:
            target_state: 目标状态
            timeout: 超时时间（秒）
            check_interval: 检查间隔（秒）

        Returns:
            是否在超时前达到目标状态
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            if not self.running:
                return False

            current_state = self.detector.detect_game_state()
            if current_state == target_state:
                return True

            time.sleep(check_interval)

        return False

    def stop(self) -> None:
        """停止运行"""
        self.running = False
        print("自动化已停止")

    def pause(self) -> None:
        """暂停运行"""
        self.paused = True
        print("自动化已暂停")

    def resume(self) -> None:
        """恢复运行"""
        self.paused = False
        print("自动化已恢复")

    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self.running and not self.paused


# 全局控制器实例
automation = AutomationController()
