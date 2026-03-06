# -*- coding: utf-8 -*-
"""
配置文件 - 技能偏好和游戏设置
"""
from dataclasses import dataclass, field
from typing import List, Dict
import json
import os


# ==================== 技能分类定义 ====================
# 所有技能按类别分组，用于界面显示和预设方案

SKILL_CATEGORIES = {
    "T0核心": {
        "color": "#FF4444",  # 红色，最高优先级
        "skills": ["温压弹", "干冰弹", "超爆弹"],
        "desc": "核心技能，必选"
    },
    "T1强力": {
        "color": "#FF8800",  # 橙色
        "skills": ["电磁穿刺", "装甲车", "冰暴发生器", "旋风加农", "无人机", "压缩气刃"],
        "desc": "强力技能，优先选择"
    },
    "T2辅助": {
        "color": "#FFCC00",  # 黄色
        "skills": ["高能射线", "制导激光", "压缩能量球", "燃油弹", "冰雹发生器", "热能爆炸", "热能爆发"],
        "desc": "辅助技能，次优先"
    },
    "枪械强化": {
        "color": "#44AA44",  # 绿色
        "skills": ["分裂子弹", "伤害增幅", "连发", "齐射", "子弹爆炸", "子弹弹射", "分裂子弹增伤", "分裂子弹爆炸"],
        "desc": "枪械流核心技能"
    },
    "元素子弹": {
        "color": "#4488FF",  # 蓝色
        "skills": ["火焰子弹", "急冻子弹", "电磁子弹"],
        "desc": "元素附加效果"
    },
    "高级组合": {
        "color": "#AA44FF",  # 紫色
        "skills": ["硫化火焰", "死亡爆炸", "无人机气刃", "烈焰无人机", "冰霜炸裂", "极寒冰弹", "电磁雷击", "电磁裂变", "能量光波"],
        "desc": "高级合成技能"
    },
}

# ==================== 预设方案 ====================
# 快速切换不同的技能优先级配置

PRESET_CONFIGS = {
    "均衡推荐": {
        "desc": "适合大多数情况，技能和枪械均衡发展",
        "skills": [
            # T0核心
            "温压弹", "干冰弹",
            # 枪械核心
            "分裂子弹", "伤害增幅", "连发",
            # T1强力
            "电磁穿刺", "装甲车", "无人机",
            # 枪械进阶
            "齐射", "子弹爆炸",
            # T2辅助
            "高能射线", "燃油弹",
            # 元素
            "急冻子弹", "火焰子弹",
        ]
    },
    "枪械流": {
        "desc": "专注枪械强化，高爆发输出",
        "skills": [
            # 枪械核心（最高优先）
            "分裂子弹", "伤害增幅", "连发", "齐射",
            # 枪械进阶
            "子弹爆炸", "分裂子弹增伤", "分裂子弹爆炸",
            # T0核心（配合枪械）
            "温压弹",
            # 元素子弹
            "火焰子弹", "急冻子弹",
            # 辅助
            "无人机", "电磁穿刺",
        ]
    },
    "技能流": {
        "desc": "专注技能输出，控场能力强",
        "skills": [
            # T0核心
            "温压弹", "干冰弹", "超爆弹",
            # T1强力
            "电磁穿刺", "冰暴发生器", "无人机", "装甲车", "旋风加农",
            # T2辅助
            "高能射线", "制导激光", "燃油弹",
            # 高级组合
            "电磁雷击", "极寒冰弹",
            # 控制元素
            "急冻子弹",
        ]
    },
    "冰冻控制": {
        "desc": "主打冰冻控制，稳定通关",
        "skills": [
            # 冰系核心
            "干冰弹", "冰暴发生器", "冰雹发生器",
            # 冰系进阶
            "急冻子弹", "极寒冰弹", "冰霜炸裂",
            # 配合输出
            "温压弹", "电磁穿刺",
            # 枪械基础
            "连发", "齐射",
        ]
    },
    "火系爆发": {
        "desc": "火系技能为主，高伤害爆发",
        "skills": [
            # 火系核心
            "温压弹", "超爆弹", "燃油弹",
            # 火系进阶
            "热能爆炸", "火焰子弹", "硫化火焰", "死亡爆炸",
            # 配合输出
            "无人机", "装甲车",
            # 枪械配合
            "子弹爆炸", "连发",
        ]
    },
}


def get_default_skill_priority() -> List[str]:
    """获取默认技能优先级（均衡推荐）"""
    return PRESET_CONFIGS["均衡推荐"]["skills"].copy()


def get_all_skills() -> List[str]:
    """获取所有技能列表"""
    all_skills = []
    for cat_info in SKILL_CATEGORIES.values():
        all_skills.extend(cat_info["skills"])
    return all_skills


@dataclass
class GameConfig:
    """游戏配置类"""

    # 游戏窗口标题（微信小游戏窗口）
    window_title: str = "向僵尸开炮"

    # 技能偏好优先级（从高到低）
    skill_priority: List[str] = field(default_factory=get_default_skill_priority)

    # 枪械技能升级优先级（局内选择）
    gun_upgrades: List[str] = field(default_factory=lambda: [
        # 核心三件套（优先级最高）
        "分裂子弹",        # 枪械流核心，必须先点伤害增幅
        "伤害增幅",        # 分裂子弹前置
        "连发",            # 增加射击频率

        # 爆发增强
        "齐射",            # 多弹道
        "子弹爆炸",        # 爆炸效果

        # 分裂强化
        "分裂子弹增伤",    # 提升分裂伤害
        "分裂子弹爆炸",    # 分裂后爆炸

        # 元素附加
        "火焰子弹",        # 火属性
        "急冻子弹",        # 冰属性+冻结
        "电磁子弹",        # 电属性
    ])

    # 温压弹技能升级优先级
    wenya_upgrades: List[str] = field(default_factory=lambda: [
        "连射",            # 增加射击次数
        "爆炸",            # 增加爆炸范围
        "分裂",            # 分裂成多个
        "超爆弹",          # 进阶穿透
        "燃烧区域",        # 范围灼烧
    ])

    # 干冰弹技能升级优先级
    ganbing_upgrades: List[str] = field(default_factory=lambda: [
        "减速",            # 减速效果
        "冰冻",            # 冰冻效果
        "分裂",            # 分裂效果
        "极寒冰弹",        # 进阶冰冻
        "连发",            # 增加射击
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
