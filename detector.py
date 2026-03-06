# -*- coding: utf-8 -*-
"""
屏幕检测模块 - 识别游戏状态和技能
"""
import cv2
import numpy as np
import pyautogui
from typing import Optional, Tuple, List
from enum import Enum
import os
import time

# 使用 mss 进行快速截图（比 pyautogui 快 10 倍）
try:
    import mss
    HAS_MSS = True
except ImportError:
    HAS_MSS = False
    print("提示: 安装 mss 可提升截图速度: pip install mss")

# OCR 状态标志
HAS_EASYOCR = False
HAS_TESSERACT = False
easyocr = None
pytesseract = None

def _init_easyocr():
    """延迟初始化 EasyOCR"""
    global HAS_EASYOCR, easyocr
    if easyocr is not None:
        return HAS_EASYOCR
    try:
        import easyocr as _easyocr
        easyocr = _easyocr
        HAS_EASYOCR = True
    except ImportError:
        HAS_EASYOCR = False
    return HAS_EASYOCR

def _init_tesseract():
    """延迟初始化 Tesseract"""
    global HAS_TESSERACT, pytesseract
    if pytesseract is not None:
        return HAS_TESSERACT
    try:
        import pytesseract as _pytesseract
        # 测试 Tesseract 是否真的可用
        _pytesseract.get_tesseract_version()
        pytesseract = _pytesseract
        HAS_TESSERACT = True
    except Exception:
        HAS_TESSERACT = False
    return HAS_TESSERACT

from config import config


class GameState(Enum):
    """游戏状态枚举"""
    UNKNOWN = "未知"           # 未知状态
    IN_BATTLE = "战斗中"       # 战斗进行中
    SKILL_SELECT = "技能选择"   # 技能三选一界面
    VICTORY = "胜利"           # 通关界面
    DEFEAT = "失败"            # 失败界面
    MAIN_MENU = "主菜单"       # 主界面
    GACHA = "宝箱界面"         # 宝箱/抽奖界面
    LOADING = "加载中"         # 加载界面


class ScreenDetector:
    """屏幕检测器"""

    def __init__(self, templates_dir: str = "templates"):
        """
        初始化检测器

        Args:
            templates_dir: 模板图片目录
        """
        self.templates_dir = templates_dir
        self.templates = {}  # 缓存加载的模板

        # 初始化OCR
        self.reader = None
        self._init_ocr()

        # 游戏窗口区域 (left, top, width, height)
        self.window_rect = None

        # 技能选择界面的区域（需要根据实际屏幕调整）
        # 这些是相对坐标，会在运行时根据窗口位置计算
        self.skill_regions = [
            (0.2, 0.4, 0.25, 0.5),   # 左边技能区域
            (0.4, 0.4, 0.6, 0.5),    # 中间技能区域
            (0.6, 0.4, 0.8, 0.5),    # 右边技能区域
        ]

    def set_window_rect(self, rect: Tuple[int, int, int, int]) -> None:
        """
        设置游戏窗口区域

        Args:
            rect: (left, top, width, height)
        """
        self.window_rect = rect
        print(f"[Detector] 窗口区域设置为: {rect}")

    def _init_ocr(self) -> None:
        """初始化OCR引擎"""
        # 优先尝试 EasyOCR
        if _init_easyocr():
            try:
                self.reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False)
                print("EasyOCR 初始化成功")
                self.ocr_type = "easyocr"
                return
            except Exception as e:
                print(f"EasyOCR 初始化失败: {e}")
                self.reader = None

        # 备选 Tesseract
        if _init_tesseract():
            print("将使用 Tesseract OCR")
            self.ocr_type = "tesseract"
        else:
            print("警告: OCR未正确初始化，将使用图像匹配模式")
            print("建议安装 easyocr: pip install easyocr")
            self.ocr_type = "none"

    def capture_screen(self, window_only: bool = True) -> np.ndarray:
        """
        截取屏幕

        Args:
            window_only: 是否只截取游戏窗口

        Returns:
            截图的numpy数组 (BGR格式)
        """
        if HAS_MSS:
            # 使用 mss 快速截图 (~10ms)
            with mss.mss() as sct:
                if window_only and self.window_rect:
                    # mss 需要 {'left': x, 'top': y, 'width': w, 'height': h} 格式
                    left, top, w, h = self.window_rect
                    monitor = {"left": left, "top": top, "width": w, "height": h}
                    print(f"[mss] 截图窗口区域: left={left}, top={top}, {w}x{h}")
                else:
                    # 没有窗口信息时，打印所有显示器信息
                    print(f"[mss] 警告: window_rect={self.window_rect}")
                    print(f"[mss] 检测到 {len(sct.monitors)-1} 个显示器:")
                    for i, mon in enumerate(sct.monitors):
                        print(f"  显示器[{i}]: {mon}")

                    # 使用所有显示器合集（包含所有屏幕）
                    monitor = sct.monitors[0]
                    print(f"[mss] 使用所有显示器合集: {monitor}")

                screenshot = np.array(sct.grab(monitor))
                # mss 返回 BGRA，转为 BGR
                return screenshot[:, :, :3]
        else:
            # 使用 pyautogui 备用 (~100ms)
            if window_only and self.window_rect:
                left, top, w, h = self.window_rect
                print(f"[pyautogui] 截图窗口区域: left={left}, top={top}, {w}x{h}")
                screenshot = pyautogui.screenshot(region=(left, top, w, h))
            else:
                print(f"[pyautogui] 警告: window_rect={self.window_rect}, 使用全屏截图")
                screenshot = pyautogui.screenshot()
            return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

    def capture_region(self, region: Tuple[int, int, int, int]) -> np.ndarray:
        """
        截取指定区域

        Args:
            region: (x, y, width, height)

        Returns:
            区域截图的numpy数组
        """
        x, y, w, h = region
        screenshot = pyautogui.screenshot(region=(x, y, w, h))
        return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

    def load_template(self, name: str) -> Optional[np.ndarray]:
        """
        加载模板图片

        Args:
            name: 模板名称（不含扩展名）

        Returns:
            模板图片数组，如果不存在返回None
        """
        if name in self.templates:
            return self.templates[name]

        # 尝试不同的图片格式
        for ext in ['.png', '.jpg', '.jpeg']:
            path = os.path.join(self.templates_dir, name + ext)
            if os.path.exists(path):
                template = cv2.imread(path)
                if template is not None:
                    self.templates[name] = template
                    return template

        return None

    def match_template(self, screen: np.ndarray, template_name: str,
                       threshold: float = None) -> Optional[Tuple[int, int, float]]:
        """
        模板匹配

        Args:
            screen: 屏幕截图
            template_name: 模板名称
            threshold: 匹配阈值

        Returns:
            (x, y, confidence) 或 None
        """
        if threshold is None:
            threshold = config.match_threshold

        template = self.load_template(template_name)
        if template is None:
            return None

        # 转换为灰度图
        screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)

        # 模板匹配
        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        if max_val >= threshold:
            return (max_loc[0], max_loc[1], max_val)

        return None

    def find_all_matches(self, screen: np.ndarray, template_name: str,
                         threshold: float = None) -> List[Tuple[int, int, float]]:
        """
        查找所有匹配位置

        Args:
            screen: 屏幕截图
            template_name: 模板名称
            threshold: 匹配阈值

        Returns:
            匹配位置列表 [(x, y, confidence), ...]
        """
        if threshold is None:
            threshold = config.match_threshold

        template = self.load_template(template_name)
        if template is None:
            return []

        screen_gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)

        result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
        locations = np.where(result >= threshold)

        matches = []
        for pt in zip(*locations[::-1]):
            matches.append((pt[0], pt[1], result[pt[1], pt[0]]))

        # 非极大值抑制，去除重复匹配
        if matches:
            matches = self._non_max_suppression(matches, template.shape[1], template.shape[0])

        return matches

    def _non_max_suppression(self, matches: List[Tuple[int, int, float]],
                             w: int, h: int, overlap_thresh: float = 0.3) -> List[Tuple[int, int, float]]:
        """
        非极大值抑制

        Args:
            matches: 匹配列表
            w: 模板宽度
            h: 模板高度
            overlap_thresh: 重叠阈值

        Returns:
            过滤后的匹配列表
        """
        if not matches:
            return []

        boxes = np.array([[m[0], m[1], m[0] + w, m[1] + h] for m in matches])
        scores = np.array([m[2] for m in matches])

        # 按分数排序
        idxs = np.argsort(scores)

        pick = []
        while len(idxs) > 0:
            last = len(idxs) - 1
            i = idxs[last]
            pick.append(i)

            # 计算重叠
            xx1 = np.maximum(boxes[i, 0], boxes[idxs[:last], 0])
            yy1 = np.maximum(boxes[i, 1], boxes[idxs[:last], 1])
            xx2 = np.minimum(boxes[i, 2], boxes[idxs[:last], 2])
            yy2 = np.minimum(boxes[i, 3], boxes[idxs[:last], 3])

            w_overlap = np.maximum(0, xx2 - xx1)
            h_overlap = np.maximum(0, yy2 - yy1)
            overlap = (w_overlap * h_overlap) / (w * h)

            idxs = np.delete(idxs, np.concatenate(([last], np.where(overlap > overlap_thresh)[0])))

        return [matches[i] for i in pick]

    def detect_text(self, image: np.ndarray) -> List[Tuple[str, Tuple[int, int, int, int], float]]:
        """
        OCR文字识别

        Args:
            image: 图片数组

        Returns:
            [(文字, (x, y, w, h), 置信度), ...]
        """
        if self.reader is not None and self.ocr_type == "easyocr":
            # 使用 EasyOCR
            try:
                results = self.reader.readtext(image)
                parsed = []
                for (bbox, text, conf) in results:
                    if conf > 0.5:
                        # EasyOCR 返回四个角点: [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                        # bbox[0] = 左上角, bbox[2] = 右下角
                        x1, y1 = int(bbox[0][0]), int(bbox[0][1])
                        x2, y2 = int(bbox[2][0]), int(bbox[2][1])
                        w, h = x2 - x1, y2 - y1  # 计算实际宽高
                        parsed.append((text, (x1, y1, w, h), conf))
                return parsed
            except Exception as e:
                print(f"EasyOCR 识别失败: {e}")

        if self.ocr_type == "tesseract" and pytesseract is not None:
            # 使用 Tesseract
            try:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                data = pytesseract.image_to_data(gray, lang=config.ocr_language, output_type=pytesseract.Output.DICT)

                results = []
                for i, text in enumerate(data['text']):
                    if text.strip() and data['conf'][i] > 50:
                        x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                        conf = data['conf'][i] / 100.0
                        results.append((text, (x, y, w, h), conf))

                return results
            except Exception as e:
                print(f"Tesseract 识别失败: {e}")

        # OCR 不可用时返回空列表
        return []

    def detect_game_state(self, screen: np.ndarray = None) -> GameState:
        """
        检测当前游戏状态

        Args:
            screen: 屏幕截图，如果为None则自动截取

        Returns:
            游戏状态
        """
        if screen is None:
            screen = self.capture_screen()

        # 尝试 OCR 文字识别
        texts = self.detect_text(screen)
        text_str = " ".join([t[0] for t in texts])

        # 调试：打印识别到的文字
        if texts:
            print(f"[OCR] 识别到文字: {text_str[:100]}...")

        if texts:
            # OCR 可用，基于文字识别状态

            # 0. 最高优先级：如果有"开始游戏"按钮，一定是主界面（不管有没有其他文字）
            if "开始游戏" in text_str:
                # 排除宝箱界面
                if "抽1次" not in text_str and "抽10次" not in text_str:
                    print("[OCR] 检测到主界面（有开始游戏按钮）")
                    return GameState.MAIN_MENU

            # 1. 检测宝箱/抽奖界面（优先于胜利界面）
            if "抽1次" in text_str or "抽10次" in text_str or ("宝箱" in text_str and "充值" in text_str):
                print("[OCR] 检测到宝箱界面")
                return GameState.GACHA

            # 2. 检测胜利/通关结算界面
            # 只有在没有"开始游戏"按钮时才检测胜利
            victory_keywords = ["完美通关", "恭喜获得", "通关成功", "恭喜通关",
                               "战斗胜利", "奖励总览"]
            has_victory = any(keyword in text_str for keyword in victory_keywords)
            has_return = "返回" in text_str
            if has_victory and "开始游戏" not in text_str:
                print(f"[OCR] 检测到通关结算界面")
                return GameState.VICTORY
            if has_return and "奖励" in text_str and "开始游戏" not in text_str:
                print(f"[OCR] 检测到通关结算界面（有返回+奖励）")
                return GameState.VICTORY

            # 3. 检测失败界面
            defeat_keywords = ["失败", "再来一次", "重新挑战", "战斗失败"]
            if any(keyword in text_str for keyword in defeat_keywords):
                print("[OCR] 检测到失败界面")
                return GameState.DEFEAT

            # 4. 检测技能选择界面
            # 方式1: 标准技能选择界面
            if "选择技能" in text_str:
                print("[OCR] 检测到技能选择界面")
                return GameState.SKILL_SELECT

            # 方式2: 技能强化弹窗界面（有"点击空白处关闭"）
            # 特征：有技能名称 + 强化描述 + "点击空白处关闭"
            if "点击空白处关闭" in text_str or "点击空白处" in text_str:
                # 检测是否有技能强化相关文字
                enhance_keywords = ["伤害", "次数", "范围", "穿透", "连射", "分裂",
                                   "爆炸", "减速", "冰冻", "燃烧", "电磁", "增幅"]
                if any(keyword in text_str for keyword in enhance_keywords):
                    print("[OCR] 检测到技能强化弹窗界面")
                    return GameState.SKILL_SELECT

            # 方式3: 技能升级界面
            skill_keywords = ["升级", "强化", "连射", "爆炸", "分裂", "穿透",
                             "增幅", "连发", "齐射", "弹射", "燃烧", "冰冻",
                             "减速", "电磁", "激光", "射线"]
            if any(keyword in text_str for keyword in skill_keywords):
                skill_count = sum(1 for skill in config.skill_priority if skill in text_str)
                if skill_count > 0:
                    print(f"[OCR] 检测到技能选择界面 (技能数: {skill_count})")
                    return GameState.SKILL_SELECT

            # 5. 检测主界面
            # 方式1: 检测"开始"按钮关键词
            main_keywords = ["开始战斗", "出击", "关卡"]
            is_gacha = "抽1次" in text_str or "抽10次" in text_str
            if any(keyword in text_str for keyword in main_keywords) and not is_gacha:
                print("[OCR] 检测到主界面（有开始按钮）")
                return GameState.MAIN_MENU

            # 方式2: 检测主界面底部导航栏特征组合
            nav_keywords = ["角色", "基地", "商城", "背包"]
            nav_count = sum(1 for keyword in nav_keywords if keyword in text_str)
            battle_related = ["血量", "剩余血量", "波数", "怪物", "技能"]
            has_battle_features = any(keyword in text_str for keyword in battle_related)

            if nav_count >= 2 and not has_battle_features and not is_gacha:
                print(f"[OCR] 检测到主界面 (导航栏特征: {nav_count}个)")
                return GameState.MAIN_MENU

            # 方式3: 检测"战斗"按钮与导航栏组合
            if "战斗" in text_str and nav_count >= 1 and not has_battle_features and not is_gacha:
                print("[OCR] 检测到主界面 (战斗+导航栏)")
                return GameState.MAIN_MENU

            # 如果有文字但没有匹配到任何关键词，可能是战斗中
            print("[OCR] 未匹配到任何状态，默认战斗中")
        else:
            # OCR 不可用，使用图像特征检测
            # 1. 尝试模板匹配
            if self.match_template(screen, "victory"):
                return GameState.VICTORY
            if self.match_template(screen, "defeat"):
                return GameState.DEFEAT
            if self.match_template(screen, "skill_select"):
                return GameState.SKILL_SELECT

            # 2. 基于颜色特征检测技能选择界面
            if self._detect_skill_select_by_color(screen):
                return GameState.SKILL_SELECT

            # 3. 基于边缘检测技能卡片
            if self._detect_skill_cards_by_edges(screen):
                return GameState.SKILL_SELECT

            # 4. 基于颜色特征检测胜利/失败界面
            state = self._detect_result_by_color(screen)
            if state != GameState.UNKNOWN:
                return state

        # 默认认为在战斗中
        return GameState.IN_BATTLE

    def _detect_skill_select_by_color(self, screen: np.ndarray) -> bool:
        """
        基于颜色特征检测技能选择界面

        技能选择界面的特征：
        - 屏幕中央有三个卡片区域
        - 通常有金色/橙色边框或蓝色/紫色边框
        - 背景较暗
        - 屏幕上半部分有明显的矩形区域

        Args:
            screen: 屏幕截图

        Returns:
            是否是技能选择界面
        """
        h, w = screen.shape[:2]

        # 方法1: 检查三个技能区域的颜色特征
        # 左中右三个区域
        regions = [
            (w // 4, h // 2),
            (w // 2, h // 2),
            (3 * w // 4, h // 2),
        ]

        # 检测金色/橙色边框（技能卡片常见颜色）
        gold_count = 0
        for cx, cy in regions:
            region = screen[max(0, cy-80):min(h, cy+80), max(0, cx-80):min(w, cx+80)]
            if region.size == 0:
                continue

            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)

            # 金色/橙色范围
            lower_gold = np.array([10, 50, 100])
            upper_gold = np.array([40, 255, 255])
            mask = cv2.inRange(hsv, lower_gold, upper_gold)

            gold_ratio = np.sum(mask > 0) / mask.size
            if gold_ratio > 0.03:  # 降低阈值
                gold_count += 1

        if gold_count >= 2:
            return True

        # 方法2: 检测蓝色/紫色边框（另一种常见颜色）
        blue_count = 0
        for cx, cy in regions:
            region = screen[max(0, cy-80):min(h, cy+80), max(0, cx-80):min(w, cx+80)]
            if region.size == 0:
                continue

            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)

            # 蓝色/紫色范围
            lower_blue = np.array([100, 50, 100])
            upper_blue = np.array([140, 255, 255])
            mask = cv2.inRange(hsv, lower_blue, upper_blue)

            blue_ratio = np.sum(mask > 0) / mask.size
            if blue_ratio > 0.03:
                blue_count += 1

        if blue_count >= 2:
            return True

        # 方法3: 检测屏幕亮度变化（技能选择界面通常有明显的明暗分区）
        # 取屏幕上半部分和下半部分的亮度对比
        top_half = screen[:h//2, :]
        bottom_half = screen[h//2:, :]

        top_gray = cv2.cvtColor(top_half, cv2.COLOR_BGR2GRAY)
        bottom_gray = cv2.cvtColor(bottom_half, cv2.COLOR_BGR2GRAY)

        top_brightness = np.mean(top_gray)
        bottom_brightness = np.mean(bottom_gray)

        # 如果上半部分明显比下半部分亮，可能是技能选择界面
        if top_brightness > bottom_brightness * 1.3 and top_brightness > 80:
            return True

        return False

    def _detect_skill_cards_by_edges(self, screen: np.ndarray) -> bool:
        """
        通过边缘检测识别技能卡片

        Args:
            screen: 屏幕截图

        Returns:
            是否检测到技能卡片
        """
        h, w = screen.shape[:2]

        # 转换为灰度图
        gray = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)

        # 使用 Canny 边缘检测
        edges = cv2.Canny(gray, 100, 200)

        # 检查屏幕中央区域是否有足够的边缘（卡片边框）
        # 技能选择界面通常在屏幕上半部分
        center_region = edges[h//3:2*h//3, w//6:5*w//6]

        # 计算边缘密度
        edge_density = np.sum(center_region > 0) / center_region.size

        # 如果边缘密度适中（不能太高也不能太低），可能有卡片
        # 随机噪声会有很高的边缘密度，纯色背景会有很低的边缘密度
        return 0.02 < edge_density < 0.15

    def _detect_result_by_color(self, screen: np.ndarray) -> GameState:
        """
        基于颜色特征检测胜利/失败界面

        Args:
            screen: 屏幕截图

        Returns:
            游戏状态
        """
        h, w = screen.shape[:2]

        # 胜利/失败界面通常有明显的背景色覆盖
        # 取屏幕上半部分（胜利/失败文字通常在这里）
        top_region = screen[h//4:h//2, w//4:3*w//4]
        if top_region.size == 0:
            return GameState.UNKNOWN

        # 转换到HSV
        hsv = cv2.cvtColor(top_region, cv2.COLOR_BGR2HSV)

        # 检测绿色（胜利常见颜色）- 更严格的范围
        lower_green = np.array([40, 100, 100])
        upper_green = np.array([80, 255, 255])
        green_mask = cv2.inRange(hsv, lower_green, upper_green)
        green_ratio = np.sum(green_mask > 0) / green_mask.size

        # 检测红色（失败常见颜色）- 更严格的范围
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([8, 255, 255])
        lower_red2 = np.array([172, 100, 100])
        upper_red2 = np.array([180, 255, 255])
        red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(red_mask1, red_mask2)
        red_ratio = np.sum(red_mask > 0) / red_mask.size

        # 提高阈值，减少误判
        if green_ratio > 0.2:
            return GameState.VICTORY
        if red_ratio > 0.2:
            return GameState.DEFEAT

        return GameState.UNKNOWN

    def detect_skills(self, screen: np.ndarray = None) -> List[dict]:
        """
        检测技能选择界面的技能

        Args:
            screen: 屏幕截图（窗口内）

        Returns:
            技能列表 [{"name": "技能名", "position": (x, y), "priority": 优先级}, ...]
            position 是屏幕绝对坐标
        """
        if screen is None:
            screen = self.capture_screen()

        skills = []
        texts = self.detect_text(screen)

        # 窗口偏移量（用于转换坐标）
        offset_x, offset_y = 0, 0
        if self.window_rect:
            offset_x, offset_y = self.window_rect[0], self.window_rect[1]

        if texts:
            # 先检测是否是技能强化弹窗界面（有"点击空白处关闭"）
            is_enhance_popup = False
            for text, pos, conf in texts:
                if "点击空白处关闭" in text or "点击空白处" in text:
                    is_enhance_popup = True
                    break

            if is_enhance_popup:
                # 技能强化弹窗：直接点击技能文字区域
                print("[技能] 检测到技能强化弹窗，查找技能选项...")
                for text, pos, conf in texts:
                    # 查找包含技能名称的文字
                    for skill_name in config.skill_priority:
                        if skill_name in text:
                            # 直接点击文字中心
                            text_center_x = pos[0] + pos[2] // 2
                            text_center_y = pos[1] + pos[3] // 2

                            x = text_center_x + offset_x
                            y = text_center_y + offset_y
                            priority = config.skill_priority.index(skill_name)

                            print(f"[技能] 强化弹窗 - {skill_name}: 文字位置({pos[0]},{pos[1]}) -> 点击位置({x},{y})")

                            skills.append({
                                "name": skill_name,
                                "position": (x, y),
                                "priority": priority,
                                "confidence": conf
                            })
                            break
            else:
                # 标准技能选择界面：三选一卡片
                for text, pos, conf in texts:
                    for skill_name in config.skill_priority:
                        if skill_name in text:
                            # 技能名称在卡片上方，需要往下偏移到描述区域（可点击区域）
                            text_center_x = pos[0] + pos[2] // 2
                            text_bottom_y = pos[1] + pos[3]  # 文字底部

                            # 往下偏移 50-80 像素，点击描述区域（肯定可点击）
                            import random
                            click_offset_y = random.randint(50, 80)

                            x = text_center_x + offset_x
                            y = text_bottom_y + click_offset_y + offset_y
                            priority = config.skill_priority.index(skill_name)

                            print(f"[技能] 三选一 - {skill_name}: 文字位置({pos[0]},{pos[1]}) -> 点击位置({x},{y})")

                            skills.append({
                                "name": skill_name,
                                "position": (x, y),
                                "priority": priority,
                                "confidence": conf
                            })
                            break
        else:
            # OCR 不可用，使用图像模板匹配
            skills = self._detect_skills_by_template(screen)
            # 转换坐标
            for skill in skills:
                x, y = skill["position"]
                skill["position"] = (x + offset_x, y + offset_y)

        return skills

    def _detect_skills_by_template(self, screen: np.ndarray) -> List[dict]:
        """
        使用模板匹配检测技能

        Args:
            screen: 屏幕截图

        Returns:
            技能列表
        """
        skills = []

        # 遍历所有技能模板
        for skill_name in config.skill_priority:
            template_name = f"skill_{skill_name}"
            matches = self.find_all_matches(screen, template_name, threshold=0.7)

            for x, y, conf in matches:
                # 获取模板尺寸以计算中心点
                template = self.load_template(template_name)
                if template is not None:
                    center_x = x + template.shape[1] // 2
                    center_y = y + template.shape[0] // 2
                    priority = config.skill_priority.index(skill_name)

                    skills.append({
                        "name": skill_name,
                        "position": (center_x, center_y),
                        "priority": priority,
                        "confidence": conf
                    })

        return skills

    def find_best_skill(self, skills: List[dict]) -> Optional[dict]:
        """
        从技能列表中选择最优技能

        Args:
            skills: 检测到的技能列表

        Returns:
            最优技能信息
        """
        if not skills:
            return None

        # 按优先级排序（优先级数字越小越好）
        sorted_skills = sorted(skills, key=lambda s: s["priority"])
        return sorted_skills[0]

    def find_button(self, screen: np.ndarray, button_names: List[str]) -> Optional[Tuple[int, int]]:
        """
        查找按钮位置

        Args:
            screen: 屏幕截图
            button_names: 按钮名称列表

        Returns:
            按钮中心坐标（窗口内坐标）
        """
        print(f"[按钮] 查找按钮: {button_names}")

        # 首先尝试模板匹配
        for name in button_names:
            match = self.match_template(screen, f"button_{name}")
            if match:
                x, y, _ = match
                template = self.load_template(f"button_{name}")
                if template is not None:
                    print(f"[按钮] 模板匹配找到 '{name}' at ({x}, {y})")
                    return (x + template.shape[1] // 2, y + template.shape[0] // 2)

        # 如果模板匹配失败，尝试OCR查找
        texts = self.detect_text(screen)

        # 打印所有识别到的文字和位置（调试）
        print(f"[按钮] OCR识别到 {len(texts)} 个文本区域:")
        for text, pos, conf in texts:
            print(f"  - '{text}' at ({pos[0]}, {pos[1]}) size={pos[2]}x{pos[3]} conf={conf:.2f}")

        # 查找最匹配的按钮
        best_match = None
        best_score = 0

        for text, pos, conf in texts:
            # 清理文本（移除省略号等特殊字符）
            clean_text = text.replace("...", "").replace("…", "").strip()

            for name in button_names:
                # 检查按钮名称是否在文本中（双向匹配）
                if name in text or name in clean_text or text.startswith(name) or clean_text.startswith(name):
                    # 计算匹配得分：优先选择文本更短、置信度更高的
                    text_ratio = len(name) / len(clean_text) if len(clean_text) > 0 else 0
                    score = conf * text_ratio

                    # 计算点击位置（文字区域的中心）
                    center_x = pos[0] + pos[2] // 2
                    center_y = pos[1] + pos[3] // 2

                    print(f"  [候选] '{name}' 匹配 '{text}' 得分={score:.2f} 位置=({center_x}, {center_y})")

                    if score > best_score:
                        best_score = score
                        best_match = (center_x, center_y, name, text, pos, conf)

        if best_match:
            x, y, name, text, pos, conf = best_match
            print(f"[按钮] 选择 '{name}' 位置 ({x}, {y})")
            return (x, y)

        print(f"[按钮] 未找到任何匹配的按钮")
        return None

    def get_default_skill_positions(self, window_rect: Tuple[int, int, int, int] = None) -> List[Tuple[int, int]]:
        """
        获取默认的技能选择位置（当OCR和模板都不可用时使用）

        Args:
            window_rect: 窗口矩形 (left, top, width, height) 或 None

        Returns:
            三个技能的大致位置 [(x1, y1), (x2, y2), (x3, y3)]
        """
        if window_rect:
            left, top, w, h = window_rect
        else:
            # 使用屏幕尺寸
            left, top = 0, 0
            w, h = pyautogui.size()

        # 技能选择界面三个卡片的大致位置
        # 假设卡片在屏幕中央偏上的位置
        card_y = int(h * 0.45)  # 垂直位置
        positions = [
            (int(w * 0.25), card_y),   # 左边卡片
            (int(w * 0.50), card_y),   # 中间卡片
            (int(w * 0.75), card_y),   # 右边卡片
        ]

        # 转换为屏幕绝对坐标
        positions = [(left + x, top + y) for x, y in positions]

        return positions

    def has_ocr(self) -> bool:
        """检查是否有可用的 OCR"""
        return self.ocr_type != "none"


# 全局检测器实例
detector = ScreenDetector()
