# 微信PC小游戏辅助工具 - 技术知识库

## 技术架构

### 当前实现方案
```
Python + mss + PyAutoGUI + OpenCV + EasyOCR + Win32 API
```
- mss截图：~10ms/帧（比pyautogui快10倍）
- EasyOCR：中英文识别
- 拟人化操作：随机延时+位置偏移
- **后台模式**：Win32 SendMessage，不占用鼠标键盘

---

## 运行模式

### 前台模式（默认）
- 占用鼠标键盘
- 兼容性最好
- 使用 PyAutoGUI

### 后台模式（可选）
- **不占用鼠标键盘**，可同时使用电脑
- 使用 Win32 SendMessage/PostMessage
- 部分游戏可能不支持
- 设置自动保存到 config.json

---

## 核心代码实现

### 1. 后台控制器 (background_controller.py)
```python
import win32gui
import win32api
import win32con

class BackgroundController:
    def click(self, x, y, random_offset=5):
        """后台点击（窗口内坐标）"""
        lParam = win32api.MAKELONG(x, y)
        win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONDOWN,
                            win32con.MK_LBUTTON, lParam)
        time.sleep(0.03)
        win32gui.PostMessage(self.hwnd, win32con.WM_LBUTTONUP, 0, lParam)
```

### 2. 后台模式窗口查找（多标题尝试）
```python
def connect(self) -> bool:
    # 尝试多种窗口标题
    search_titles = [
        "向僵尸开炮",       # 游戏窗口标题
        "向僵尸开炮",       # 备选
        "僵尸",             # 部分匹配
    ]
    for title in search_titles:
        self.hwnd = win32gui.FindWindow(None, title)
        if self.hwnd:
            break
```

### 3. mss快速截图（支持多显示器）
```python
import mss
import numpy as np

def capture_screen(window_rect=None):
    """快速截图，支持多显示器"""
    with mss.mss() as sct:
        if window_rect:
            left, top, w, h = window_rect
            # mss 必须使用字典格式！
            monitor = {"left": left, "top": top, "width": w, "height": h}
        else:
            # monitors[0]=所有显示器合集, [1]=主显示器, [2]=副显示器
            monitor = sct.monitors[0]

        screenshot = np.array(sct.grab(monitor))
        return screenshot[:, :, :3]  # BGRA → BGR
```

**重要**：mss坐标格式必须是 `{"left": x, "top": y, "width": w, "height": h}`，不是元组！

### 4. 配置自动保存
```python
# config.py
@dataclass
class GameConfig:
    background_mode: bool = False  # 后台模式设置

    def save_to_file(self, filepath="config.json"):
        # 保存所有配置包括 background_mode
        ...

# main.py
def toggle_background_mode(self):
    enabled = self.bg_mode_var.get()
    config.background_mode = enabled
    config.save_to_file()  # 自动保存
```

---

## 状态检测逻辑

### 技能选择界面检测
```python
# detector.py - detect_game_state()

# 优先级1: 检测"选择技能"关键词（最可靠）
if "选择技能" in text_str:
    return GameState.SKILL_SELECT

# 优先级2: 检测升级关键词 + 已知技能名称
skill_keywords = ["升级", "强化", "连射", "爆炸", "分裂", "穿透"]
if any(keyword in text_str for keyword in skill_keywords):
    skill_count = sum(1 for skill in config.skill_priority if skill in text_str)
    if skill_count > 0:
        return GameState.SKILL_SELECT
```

**重要**: 检测逻辑优先匹配"选择技能"关键词，而非技能名称

---

## 常见问题解决

### Q1: OCR识别到技能但状态不匹配
**现象**: 识别到"热能爆炸"、"连发"等，但显示"未匹配到任何状态"
**原因**: 检测逻辑要求同时有"选择技能"关键词和技能名称
**解决**: 修改为优先检测"选择技能"关键词

### Q2: 后台模式提示"不可用"
**原因**:
1. 后台控制器未安装 (pywin32)
2. 游戏窗口未打开
3. 窗口标题不匹配

**解决**:
1. 运行 `pip install pywin32`
2. 确保游戏窗口已打开
3. 查看控制台的窗口搜索日志

### Q2: OCR识别到其他窗口内容
**原因**: window_rect为None，mss截取了错误区域
**解决**: 确保先点击"校准窗口"

### Q3: 点击位置跑到窗口外面
**原因**: OCR返回窗口内坐标，没有加窗口偏移
**解决**:
```python
offset_x, offset_y = window_rect[0], window_rect[1]
x = pos[0] + offset_x
y = pos[1] + offset_y
```

### Q4: mss坐标格式错误
**错误**: 使用元组 `(x1, y1, x2, y2)`
**正确**: 使用字典 `{"left": x, "top": y, "width": w, "height": h}`

---

## 项目文件结构

```
zombie_helper/
├── main.py                  # GUI主程序 (tkinter)
├── config.py                # 配置 (技能优先级、窗口标题、后台模式)
├── detector.py              # 屏幕检测 (mss+OCR+颜色)
├── automation.py            # 自动化操作、模式切换
├── background_controller.py # 后台控制器 (Win32 API)
├── game_state.py            # 状态管理
├── start.py                 # 启动脚本 (自动安装依赖)
├── test_background.py       # 后台模式测试脚本
└── templates/               # 模板图片目录
```

---

## 依赖说明

| 包名 | 用途 | 备注 |
|-----|------|------|
| mss | 快速截图 | ~10ms/帧 |
| pyautogui | 鼠标键盘模拟 | 前台模式 |
| pywin32 | Win32 API | 后台模式 |
| opencv-python | 图像处理 | |
| numpy | 数组处理 | |
| easyocr | OCR文字识别 | 可选 |
| pygetwindow | 窗口管理 | |

---

## 调试技巧

1. **查看窗口列表**: 查看 `[窗口] 找到 X 个有标题的窗口` 输出
2. **测试后台模式**: 运行 `python test_background.py`
3. **查看后台连接**: 查看 `[后台] 连接成功/失败` 日志

---

## 安全提示

1. 单日自动化时长建议不超过2小时
2. 使用随机延时和位置偏移降低检测风险
3. 仅用于学习和研究目的
4. 遵守游戏服务条款
