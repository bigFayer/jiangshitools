# -*- coding: utf-8 -*-
"""
游戏状态管理模块 - 管理关卡进度和游戏状态
"""
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import json
import os
import time

from detector import GameState
from config import config


class GameStatus(Enum):
    """游戏运行状态"""
    IDLE = "空闲"
    RUNNING = "运行中"
    PAUSED = "已暂停"
    STOPPED = "已停止"


@dataclass
class LevelProgress:
    """关卡进度"""
    current_level: int = 1          # 当前关卡
    max_unlocked_level: int = 1     # 最高解锁关卡
    highest_cleared_level: int = 0  # 最高通关关卡
    total_victories: int = 0        # 总胜利次数
    total_defeats: int = 0          # 总失败次数
    retry_count: int = 0            # 当前重试次数
    session_start_time: float = 0   # 会话开始时间
    last_update_time: float = 0     # 最后更新时间

    def get_win_rate(self) -> float:
        """获取胜率"""
        total = self.total_victories + self.total_defeats
        if total == 0:
            return 0.0
        return self.total_victories / total * 100

    def get_session_duration(self) -> float:
        """获取会话时长（秒）"""
        if self.session_start_time == 0:
            return 0.0
        return time.time() - self.session_start_time


class GameStateManager:
    """游戏状态管理器"""

    def __init__(self, save_file: str = "progress.json"):
        """
        初始化状态管理器

        Args:
            save_file: 进度保存文件
        """
        self.save_file = save_file
        self.progress = self._load_progress()
        self.status = GameStatus.IDLE
        self.current_state = GameState.UNKNOWN
        self.last_skill_selected: Optional[str] = None

        # 回调函数
        self.on_state_change = None
        self.on_progress_update = None

    def _load_progress(self) -> LevelProgress:
        """加载进度"""
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return LevelProgress(
                    current_level=data.get("current_level", 1),
                    max_unlocked_level=data.get("max_unlocked_level", 1),
                    highest_cleared_level=data.get("highest_cleared_level", 0),
                    total_victories=data.get("total_victories", 0),
                    total_defeats=data.get("total_defeats", 0),
                )
            except Exception as e:
                print(f"加载进度失败: {e}")

        return LevelProgress()

    def save_progress(self) -> None:
        """保存进度"""
        try:
            data = {
                "current_level": self.progress.current_level,
                "max_unlocked_level": self.progress.max_unlocked_level,
                "highest_cleared_level": self.progress.highest_cleared_level,
                "total_victories": self.progress.total_victories,
                "total_defeats": self.progress.total_defeats,
                "last_update_time": time.time(),
            }
            with open(self.save_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存进度失败: {e}")

    def start_session(self) -> None:
        """开始会话"""
        self.progress.session_start_time = time.time()
        self.status = GameStatus.RUNNING
        self._notify_state_change()

    def end_session(self) -> None:
        """结束会话"""
        self.status = GameStatus.STOPPED
        self.save_progress()
        self._notify_state_change()

    def set_current_state(self, state: GameState) -> None:
        """
        设置当前游戏状态

        Args:
            state: 游戏状态
        """
        if state != self.current_state:
            self.current_state = state
            self._notify_state_change()

    def handle_victory(self) -> None:
        """处理胜利"""
        self.progress.total_victories += 1
        self.progress.retry_count = 0

        # 更新最高通关记录
        if self.progress.current_level > self.progress.highest_cleared_level:
            self.progress.highest_cleared_level = self.progress.current_level

        # 解锁下一关
        self.progress.current_level += 1
        if self.progress.current_level > self.progress.max_unlocked_level:
            self.progress.max_unlocked_level = self.progress.current_level

        self.save_progress()
        self._notify_progress_update()
        print(f"胜利! 当前关卡: {self.progress.current_level}, 胜率: {self.progress.get_win_rate():.1f}%")

    def handle_defeat(self) -> None:
        """处理失败"""
        self.progress.total_defeats += 1
        self.progress.retry_count += 1

        self.save_progress()
        self._notify_progress_update()
        print(f"失败! 重试次数: {self.progress.retry_count}, 胜率: {self.progress.get_win_rate():.1f}%")

    def should_retry(self) -> bool:
        """
        判断是否应该重试

        Returns:
            是否继续重试
        """
        return self.progress.retry_count < config.max_retry_count

    def fallback_level(self) -> None:
        """
        回退到可打关卡
        当连续失败时，回退到已通关的最高关卡
        """
        self.progress.retry_count = 0
        if self.progress.highest_cleared_level > 0:
            self.progress.current_level = self.progress.highest_cleared_level + 1
        else:
            self.progress.current_level = max(1, self.progress.current_level - 1)

        print(f"回退到关卡: {self.progress.current_level}")
        self._notify_progress_update()

    def get_next_level(self) -> int:
        """
        获取下一个要打的关卡

        Returns:
            关卡编号
        """
        return self.progress.current_level

    def record_skill_selection(self, skill_name: str) -> None:
        """
        记录技能选择

        Args:
            skill_name: 选择的技能名
        """
        self.last_skill_selected = skill_name

    def _notify_state_change(self) -> None:
        """通知状态变化"""
        if self.on_state_change:
            try:
                self.on_state_change(self.status, self.current_state)
            except Exception as e:
                print(f"状态变化回调失败: {e}")

    def _notify_progress_update(self) -> None:
        """通知进度更新"""
        if self.on_progress_update:
            try:
                self.on_progress_update(self.progress)
            except Exception as e:
                print(f"进度更新回调失败: {e}")

    def get_status_text(self) -> str:
        """获取状态文本"""
        return f"状态: {self.status.value} | 关卡: {self.progress.current_level} | 胜率: {self.progress.get_win_rate():.1f}%"


# 全局状态管理器实例
game_state = GameStateManager()
