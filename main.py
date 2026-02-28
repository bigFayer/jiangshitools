# -*- coding: utf-8 -*-
"""
向僵尸开炮 - 辅助工具主程序
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import sys
import os
from typing import Optional

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config, GameConfig
from detector import ScreenDetector, GameState, detector
from automation import AutomationController, automation
from game_state import GameStateManager, GameStatus, game_state


class ZombieHelperGUI:
    """辅助工具GUI界面"""

    def __init__(self, root: tk.Tk):
        """
        初始化GUI

        Args:
            root: Tkinter根窗口
        """
        self.root = root
        self.root.title("向僵尸开炮 - 辅助工具 v1.0")
        self.root.geometry("600x700")
        self.root.resizable(True, True)

        # 工作线程
        self.worker_thread: Optional[threading.Thread] = None

        # 设置回调
        game_state.on_state_change = self.on_game_state_change
        game_state.on_progress_update = self.on_progress_update

        # 创建界面
        self._create_widgets()

        # 初始化检测器
        self._init_detector()

    def _create_widgets(self) -> None:
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ===== 状态区域 =====
        status_frame = ttk.LabelFrame(main_frame, text="运行状态", padding="10")
        status_frame.pack(fill=tk.X, pady=5)

        # 状态标签
        self.status_label = ttk.Label(status_frame, text="状态: 空闲", font=("Arial", 12))
        self.status_label.pack(anchor=tk.W)

        # 关卡信息
        level_frame = ttk.Frame(status_frame)
        level_frame.pack(fill=tk.X, pady=5)

        ttk.Label(level_frame, text="当前关卡:").pack(side=tk.LEFT)
        self.current_level_var = tk.StringVar(value="1")
        ttk.Label(level_frame, textvariable=self.current_level_var, font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=5)

        ttk.Label(level_frame, text="最高通关:").pack(side=tk.LEFT, padx=(20, 0))
        self.max_level_var = tk.StringVar(value="0")
        ttk.Label(level_frame, textvariable=self.max_level_var, font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=5)

        # 统计信息
        stats_frame = ttk.Frame(status_frame)
        stats_frame.pack(fill=tk.X, pady=5)

        ttk.Label(stats_frame, text="胜利:").pack(side=tk.LEFT)
        self.victories_var = tk.StringVar(value="0")
        ttk.Label(stats_frame, textvariable=self.victories_var).pack(side=tk.LEFT, padx=5)

        ttk.Label(stats_frame, text="失败:").pack(side=tk.LEFT, padx=(20, 0))
        self.defeats_var = tk.StringVar(value="0")
        ttk.Label(stats_frame, textvariable=self.defeats_var).pack(side=tk.LEFT, padx=5)

        ttk.Label(stats_frame, text="胜率:").pack(side=tk.LEFT, padx=(20, 0))
        self.win_rate_var = tk.StringVar(value="0%")
        ttk.Label(stats_frame, textvariable=self.win_rate_var).pack(side=tk.LEFT, padx=5)

        # ===== 控制区域 =====
        control_frame = ttk.LabelFrame(main_frame, text="控制", padding="10")
        control_frame.pack(fill=tk.X, pady=5)

        # 按钮行
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X)

        self.start_btn = ttk.Button(btn_frame, text="开始运行", command=self.start_automation, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.pause_btn = ttk.Button(btn_frame, text="暂停", command=self.pause_automation, width=15, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(btn_frame, text="停止", command=self.stop_automation, width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.calibrate_btn = ttk.Button(btn_frame, text="校准窗口", command=self.calibrate_window, width=15)
        self.calibrate_btn.pack(side=tk.LEFT, padx=5)

        # 按钮行2 - 模式切换
        btn_frame2 = ttk.Frame(control_frame)
        btn_frame2.pack(fill=tk.X, pady=5)

        # 后台模式开关（从配置读取初始值）
        self.bg_mode_var = tk.BooleanVar(value=config.background_mode)
        self.bg_mode_check = ttk.Checkbutton(
            btn_frame2, text="后台模式（不占用鼠标）",
            variable=self.bg_mode_var, command=self.toggle_background_mode
        )
        self.bg_mode_check.pack(side=tk.LEFT, padx=5)

        ttk.Label(btn_frame2, text="|", foreground="gray").pack(side=tk.LEFT, padx=5)
        ttk.Label(btn_frame2, text="提示: 后台模式可能不支持所有游戏", foreground="gray").pack(side=tk.LEFT)

        # ===== 技能偏好设置 =====
        skill_frame = ttk.LabelFrame(main_frame, text="技能偏好设置", padding="10")
        skill_frame.pack(fill=tk.X, pady=5)

        # 技能列表
        self.skill_listbox = tk.Listbox(skill_frame, height=6, selectmode=tk.SINGLE)
        self.skill_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        # 初始化技能列表
        for skill in config.skill_priority:
            self.skill_listbox.insert(tk.END, skill)

        # 调整按钮
        skill_btn_frame = ttk.Frame(skill_frame)
        skill_btn_frame.pack(side=tk.LEFT, padx=5)

        ttk.Button(skill_btn_frame, text="↑ 上移", command=self.move_skill_up, width=10).pack(pady=2)
        ttk.Button(skill_btn_frame, text="↓ 下移", command=self.move_skill_down, width=10).pack(pady=2)
        ttk.Button(skill_btn_frame, text="保存设置", command=self.save_skill_priority, width=10).pack(pady=2)
        ttk.Button(skill_btn_frame, text="恢复默认", command=self.reset_skill_priority, width=10).pack(pady=2)

        # ===== 设置区域 =====
        settings_frame = ttk.LabelFrame(main_frame, text="设置", padding="10")
        settings_frame.pack(fill=tk.X, pady=5)

        # 扫描间隔
        scan_frame = ttk.Frame(settings_frame)
        scan_frame.pack(fill=tk.X, pady=2)

        ttk.Label(scan_frame, text="扫描间隔(秒):").pack(side=tk.LEFT)
        self.scan_interval_var = tk.DoubleVar(value=config.scan_interval)
        ttk.Spinbox(scan_frame, from_=0.5, to=5.0, increment=0.5,
                    textvariable=self.scan_interval_var, width=10).pack(side=tk.LEFT, padx=5)

        # 最大重试次数
        retry_frame = ttk.Frame(settings_frame)
        retry_frame.pack(fill=tk.X, pady=2)

        ttk.Label(retry_frame, text="最大重试次数:").pack(side=tk.LEFT)
        self.max_retry_var = tk.IntVar(value=config.max_retry_count)
        ttk.Spinbox(retry_frame, from_=1, to=10, increment=1,
                    textvariable=self.max_retry_var, width=10).pack(side=tk.LEFT, padx=5)

        # ===== 日志区域 =====
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # 清除日志按钮
        ttk.Button(log_frame, text="清除日志", command=self.clear_log).pack(anchor=tk.E, pady=5)

        # ===== 底部信息 =====
        footer_frame = ttk.Frame(main_frame)
        footer_frame.pack(fill=tk.X, pady=5)

        ttk.Label(footer_frame, text="提示: 按 ESC 键可紧急停止 | 将鼠标移到左上角可触发安全停止",
                  font=("Arial", 9)).pack(anchor=tk.W)

    def _init_detector(self) -> None:
        """初始化检测器"""
        self.log("正在初始化检测器...")

        # 检查OCR状态
        if detector.has_ocr():
            self.log("OCR初始化成功")
        else:
            self.log("警告: OCR未正确初始化，文字识别功能可能受限")
            self.log("建议安装 easyocr: pip install easyocr")
            self.log("提示: 将使用图像匹配模式运行")

        # 校准窗口
        self.calibrate_window()

    def log(self, message: str) -> None:
        """
        添加日志

        Args:
            message: 日志消息
        """
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def clear_log(self) -> None:
        """清除日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def start_automation(self) -> None:
        """开始自动化"""
        self.log("启动自动化...")

        # 更新配置
        config.scan_interval = self.scan_interval_var.get()
        config.max_retry_count = self.max_retry_var.get()

        # 更新按钮状态
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.NORMAL)

        # 启动工作线程
        automation.running = True
        automation.paused = False
        game_state.start_session()

        self.worker_thread = threading.Thread(target=self._automation_worker, daemon=True)
        self.worker_thread.start()

    def pause_automation(self) -> None:
        """暂停/恢复自动化"""
        if automation.paused:
            automation.resume()
            self.pause_btn.config(text="暂停")
            self.log("自动化已恢复")
        else:
            automation.pause()
            self.pause_btn.config(text="恢复")
            self.log("自动化已暂停")

    def stop_automation(self) -> None:
        """停止自动化"""
        self.log("正在停止自动化...")
        automation.stop()
        game_state.end_session()

        # 更新按钮状态
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED, text="暂停")
        self.stop_btn.config(state=tk.DISABLED)

    def calibrate_window(self) -> None:
        """校准游戏窗口"""
        if automation.calibrate_window():
            self.log(f"窗口校准成功: {automation.window_rect}")
            # 同步设置 detector 的窗口区域
            detector.set_window_rect(automation.window_rect)
        else:
            self.log("窗口校准失败！请确保游戏窗口已打开")
            self.log("提示: 检查控制台输出的窗口列表，找到游戏窗口的准确名称")
            self.log("提示: 然后修改 config.py 中的 window_title 参数")

    def toggle_background_mode(self) -> None:
        """切换后台模式"""
        enabled = self.bg_mode_var.get()

        if enabled:
            # 尝试启用后台模式
            if automation.set_mode("background"):
                self.log("已启用后台模式 - 不占用鼠标键盘")
                self.log("注意: 部分游戏可能不支持后台操作")
            else:
                self.log("后台模式不可用，保持前台模式")
                self.bg_mode_var.set(False)
                return
        else:
            automation.set_mode("foreground")
            self.log("已切换到前台模式")

        # 保存设置到配置文件
        config.background_mode = enabled
        config.save_to_file()

    def _automation_worker(self) -> None:
        """自动化工作线程"""
        self.log("工作线程启动")
        last_state = None
        state_counter = 0

        try:
            while automation.running:
                # 检查暂停
                while automation.paused and automation.running:
                    time.sleep(0.5)

                if not automation.running:
                    break

                # 检测当前状态
                screen = detector.capture_screen()
                current_state = detector.detect_game_state(screen)

                # 状态变化时记录
                if current_state != last_state:
                    self.log(f"状态变化: {last_state.value if last_state else '无'} -> {current_state.value}")
                    last_state = current_state
                    state_counter = 0
                else:
                    state_counter += 1

                game_state.set_current_state(current_state)

                # 根据状态执行操作
                if current_state == GameState.SKILL_SELECT:
                    self._handle_skill_selection(screen)

                elif current_state == GameState.VICTORY:
                    self._handle_victory()

                elif current_state == GameState.DEFEAT:
                    self._handle_defeat()

                elif current_state == GameState.MAIN_MENU:
                    self._handle_main_menu()

                elif current_state == GameState.IN_BATTLE:
                    # 战斗中，等待
                    if state_counter == 0:
                        self.log("战斗进行中...")
                    pass

                # 等待下一次扫描
                time.sleep(config.scan_interval)

        except Exception as e:
            self.log(f"工作线程异常: {e}")
            import traceback
            self.log(traceback.format_exc())

        finally:
            self.log("工作线程结束")
            # 在主线程中更新UI
            self.root.after(0, self._on_worker_finished)

    def _handle_skill_selection(self, screen) -> None:
        """处理技能选择"""
        self.log(">>> 检测到技能选择界面，开始处理...")

        # 检测技能
        skills = detector.detect_skills(screen)

        if skills:
            self.log(f">>> 识别到技能: {[s['name'] for s in skills]}")

            # 选择最优技能
            best_skill = detector.find_best_skill(skills)

            if best_skill:
                self.log(f">>> 选择最优技能: {best_skill['name']} (优先级: {best_skill['priority']})")
                automation.click_skill(best_skill)
                game_state.record_skill_selection(best_skill['name'])
            else:
                self.log(">>> 未找到合适技能，随机选择")
                import random
                if skills:
                    chosen = random.choice(skills)
                    self.log(f">>> 随机选择: {chosen['name']}")
                    automation.click_skill(chosen)
        else:
            # OCR 和模板都不可用，使用默认位置
            self.log(">>> 未能识别具体技能，使用默认位置")

            # 获取窗口信息
            if automation.window_rect:
                left, top, w, h = automation.window_rect
                self.log(f">>> 窗口: left={left}, top={top}, w={w}, h={h}")

                # 计算三个技能卡片的大致位置
                # 技能选择界面：卡片在屏幕中央，需要点击描述区域（中下部）
                # Y 坐标在 50-55% 处是描述文字区域（可点击）
                card_y = top + int(h * 0.52)  # 垂直位置在52%处（描述区域）

                # 三个位置：左、中、右
                positions = [
                    (left + int(w * 0.25), card_y),   # 左
                    (left + int(w * 0.50), card_y),   # 中
                    (left + int(w * 0.75), card_y),   # 右
                ]

                # 选择中间位置（通常是安全选择）
                mid_pos = positions[1]
                self.log(f">>> 点击中间卡片描述区域: ({mid_pos[0]}, {mid_pos[1]})")
                automation.click_at(mid_pos[0], mid_pos[1])
                game_state.record_skill_selection("默认(中间)")
            else:
                # 最后备用方案：点击屏幕中央
                self.log(">>> 无窗口信息，点击屏幕中央")
                automation.click_relative(0.5, 0.45)

        # 等待选择生效
        time.sleep(0.5)

    def _handle_victory(self) -> None:
        """处理胜利/通关结算界面"""
        self.log("检测到通关结算界面，点击返回")
        game_state.handle_victory()

        # 点击返回按钮
        time.sleep(1.0)
        screen = detector.capture_screen()
        position = detector.find_button(screen, ["返回", "确定", "继续"])

        if position:
            # 窗口内坐标转屏幕绝对坐标
            x, y = position
            if automation.window_rect:
                x += automation.window_rect[0]
                y += automation.window_rect[1]
            self.log(f"点击返回按钮: 窗口内{position} -> 屏幕({x}, {y})")
            automation.click_at(x, y)
        else:
            # 使用默认位置（返回按钮通常在左下角）
            self.log("未找到返回按钮，点击默认位置")
            automation.click_relative(0.15, 0.9)

    def _handle_defeat(self) -> None:
        """处理失败"""
        self.log("检测到失败界面")
        game_state.handle_defeat()

        time.sleep(config.auto_retry_delay)

        if game_state.should_retry():
            self.log("点击重试")
            automation.click_retry()
        else:
            self.log("重试次数已达上限，回退关卡")
            game_state.fallback_level()
            # 返回主菜单选择关卡
            automation.click_relative(0.5, 0.9)

    def _handle_main_menu(self) -> None:
        """处理主菜单"""
        self.log("检测到主菜单，开始关卡")
        time.sleep(0.5)
        automation.click_start_battle()

    def _on_worker_finished(self) -> None:
        """工作线程结束回调"""
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED, text="暂停")
        self.stop_btn.config(state=tk.DISABLED)

    def on_game_state_change(self, status: GameStatus, state: GameState) -> None:
        """
        游戏状态变化回调

        Args:
            status: 运行状态
            state: 游戏状态
        """
        def update():
            self.status_label.config(text=f"状态: {status.value} | {state.value}")

        self.root.after(0, update)

    def on_progress_update(self, progress) -> None:
        """
        进度更新回调

        Args:
            progress: 关卡进度
        """
        def update():
            self.current_level_var.set(str(progress.current_level))
            self.max_level_var.set(str(progress.highest_cleared_level))
            self.victories_var.set(str(progress.total_victories))
            self.defeats_var.set(str(progress.total_defeats))
            self.win_rate_var.set(f"{progress.get_win_rate():.1f}%")

        self.root.after(0, update)

    def move_skill_up(self) -> None:
        """上移技能优先级"""
        selection = self.skill_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if index == 0:
            return

        # 交换
        skill = self.skill_listbox.get(index)
        self.skill_listbox.delete(index)
        self.skill_listbox.insert(index - 1, skill)
        self.skill_listbox.selection_set(index - 1)

    def move_skill_down(self) -> None:
        """下移技能优先级"""
        selection = self.skill_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if index == self.skill_listbox.size() - 1:
            return

        # 交换
        skill = self.skill_listbox.get(index)
        self.skill_listbox.delete(index)
        self.skill_listbox.insert(index + 1, skill)
        self.skill_listbox.selection_set(index + 1)

    def save_skill_priority(self) -> None:
        """保存技能优先级设置"""
        skills = [self.skill_listbox.get(i) for i in range(self.skill_listbox.size())]
        config.skill_priority = skills
        config.save_to_file()
        self.log("技能优先级已保存")

    def reset_skill_priority(self) -> None:
        """恢复默认技能优先级"""
        default_config = GameConfig()
        config.skill_priority = default_config.skill_priority

        # 更新列表
        self.skill_listbox.delete(0, tk.END)
        for skill in config.skill_priority:
            self.skill_listbox.insert(tk.END, skill)

        self.log("已恢复默认技能优先级")


def main():
    """主函数"""
    # 创建主窗口
    root = tk.Tk()

    # 设置样式
    style = ttk.Style()
    style.theme_use('clam')  # 使用现代主题

    # 创建应用
    app = ZombieHelperGUI(root)

    # 绑定ESC键停止
    def on_escape(event):
        if automation.running:
            app.stop_automation()
            app.log("通过ESC键停止")

    root.bind('<Escape>', on_escape)

    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()
