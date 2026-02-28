# -*- coding: utf-8 -*-
"""
配置文件 - 技能偏好和游戏设置
"""
from dataclasses import dataclass, field
from typing import List, Dict
import json
import os


@dataclass
class GameConfig:
    """游戏配置类"""

    # 游戏窗口标题（微信小游戏窗口）
    window_title: str = "向僵尸开炮"

    # 技能偏好优先级（从高到低）
    # T0级核心技能
    skill_priority: List[str] = field(default_factory=lambda: [
        "温压弹",      # T0核心
        "干冰弹",      # T0核心
        "热能爆炸",    # 热门技能
        "电磁穿刺",    # T1
        "装甲车",      # T1
        "冰暴发生器",  # T1
        "旋风加农",    # T1
        "无人机",      # T1
        "高能射线",    # T2
        "制导激光",    # T2
        "压缩能量球",  # T2
        "燃油弹",      # 其他技能
        "冰雹发生器",
        "激光",        # 简化匹配
        "射线",
    ])

    # 温压弹技能升级优先级
    wenya_upgrades: List[str] = field(default_factory=lambda: [
        "连射",        # 增加射击次数
        "爆炸",        # 增加爆炸范围
        "分裂",        # 分裂成多个
    ])

    # 干冰弹技能升级优先级
    ganbing_upgrades: List[str] = field(default_factory=lambda: [
        "减速",        # 减速效果
        "冰冻",        # 冰冻效果
        "分裂",        # 分裂效果
    ])

    # 操作延迟设置（秒）
    click_delay_base: float = 0.3     # 基础点击延迟
    click_delay_random: float = 0.2   # 随机延迟范围 (实际 = base + random(0, random))
    scan_interval: float = 1.0        # 屏幕扫描间隔
    skill_select_delay: float = 0.3   # 技能选择延迟

    # 拟人化设置
    click_position_offset: int = 8    # 点击位置随机偏移范围 (±像素)
    human_like_speed: float = 1.0     # 操作速度倍率 (1.0 = 正常)

    # 运行模式设置
    background_mode: bool = False     # 后台模式（不占用鼠标键盘）

    @property
    def click_delay(self) -> float:
        """获取随机化后的点击延迟"""
        import random
        return self.click_delay_base + random.uniform(0, self.click_delay_random)

    # 图像匹配阈值
    match_threshold: float = 0.8      # 模板匹配阈值

    # OCR设置
    ocr_language: str = "ch_sim"      # OCR语言

    # 关卡设置
    max_retry_count: int = 3          # 失败后最大重试次数
    auto_retry_delay: float = 2.0     # 自动重试延迟

    def save_to_file(self, filepath: str = "config.json") -> None:
        """保存配置到文件"""
        config_dict = {
            "window_title": self.window_title,
            "skill_priority": self.skill_priority,
            "wenya_upgrades": self.wenya_upgrades,
            "ganbing_upgrades": self.ganbing_upgrades,
            "click_delay_base": self.click_delay_base,
            "click_delay_random": self.click_delay_random,
            "scan_interval": self.scan_interval,
            "skill_select_delay": self.skill_select_delay,
            "match_threshold": self.match_threshold,
            "ocr_language": self.ocr_language,
            "max_retry_count": self.max_retry_count,
            "auto_retry_delay": self.auto_retry_delay,
            "click_position_offset": self.click_position_offset,
            "human_like_speed": self.human_like_speed,
            "background_mode": self.background_mode,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(config_dict, f, ensure_ascii=False, indent=2)

    @classmethod
    def load_from_file(cls, filepath: str = "config.json") -> "GameConfig":
        """从文件加载配置"""
        if not os.path.exists(filepath):
            return cls()

        with open(filepath, "r", encoding="utf-8") as f:
            config_dict = json.load(f)

        return cls(
            window_title=config_dict.get("window_title", "向僵尸开炮"),
            skill_priority=config_dict.get("skill_priority", cls().skill_priority),
            wenya_upgrades=config_dict.get("wenya_upgrades", cls().wenya_upgrades),
            ganbing_upgrades=config_dict.get("ganbing_upgrades", cls().ganbing_upgrades),
            click_delay_base=config_dict.get("click_delay_base", 0.3),
            click_delay_random=config_dict.get("click_delay_random", 0.2),
            scan_interval=config_dict.get("scan_interval", 1.0),
            skill_select_delay=config_dict.get("skill_select_delay", 0.3),
            match_threshold=config_dict.get("match_threshold", 0.8),
            ocr_language=config_dict.get("ocr_language", "ch_sim"),
            max_retry_count=config_dict.get("max_retry_count", 3),
            auto_retry_delay=config_dict.get("auto_retry_delay", 2.0),
            click_position_offset=config_dict.get("click_position_offset", 8),
            human_like_speed=config_dict.get("human_like_speed", 1.0),
            background_mode=config_dict.get("background_mode", False),
        )


# 全局配置实例
config = GameConfig.load_from_file()
