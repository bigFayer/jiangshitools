# -*- coding: utf-8 -*-
"""
模板图片截取工具
用于截取游戏中的按钮和技能图标，保存为模板图片
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pyautogui
import cv2
import numpy as np
from PIL import Image, ImageTk
import os
import time


class TemplateCapture:
    """模板截取工具"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("模板图片截取工具")
        self.root.geometry("800x600")

        self.templates_dir = "templates"
        self.capture_rect = None  # (x, y, width, height)
        self.preview_image = None

        self._create_widgets()

    def _create_widgets(self) -> None:
        """创建界面"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 说明
        info_frame = ttk.LabelFrame(main_frame, text="使用说明", padding="10")
        info_frame.pack(fill=tk.X, pady=5)

        ttk.Label(info_frame, text="1. 点击'选择区域'按钮，然后在屏幕上拖拽选择要截取的区域\n"
                                    "2. 在'模板名称'输入框中输入名称（如：button_开始）\n"
                                    "3. 点击'保存模板'保存图片").pack(anchor=tk.W)

        # 控制区域
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)

        ttk.Button(control_frame, text="选择区域", command=self.select_region).pack(side=tk.LEFT, padx=5)

        ttk.Label(control_frame, text="模板名称:").pack(side=tk.LEFT, padx=(20, 5))
        self.name_var = tk.StringVar()
        ttk.Entry(control_frame, textvariable=self.name_var, width=30).pack(side=tk.LEFT, padx=5)

        ttk.Button(control_frame, text="保存模板", command=self.save_template).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="重新截图", command=self.refresh_capture).pack(side=tk.LEFT, padx=5)

        # 区域信息
        info_frame2 = ttk.Frame(main_frame)
        info_frame2.pack(fill=tk.X, pady=5)

        self.region_label = ttk.Label(info_frame2, text="未选择区域")
        self.region_label.pack(side=tk.LEFT)

        # 预览区域
        preview_frame = ttk.LabelFrame(main_frame, text="预览", padding="10")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.preview_canvas = tk.Canvas(preview_frame, bg="gray")
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)

        # 已保存模板列表
        list_frame = ttk.LabelFrame(main_frame, text="已保存的模板", padding="10")
        list_frame.pack(fill=tk.X, pady=5)

        self.template_listbox = tk.Listbox(list_frame, height=4)
        self.template_listbox.pack(fill=tk.X)

        self._refresh_template_list()

    def select_region(self) -> None:
        """选择截取区域"""
        self.root.iconify()  # 最小化窗口
        time.sleep(0.3)

        # 创建全屏透明窗口用于选择区域
        selector = tk.Toplevel()
        selector.attributes('-fullscreen', True)
        selector.attributes('-alpha', 0.3)
        selector.attributes('-topmost', True)

        canvas = tk.Canvas(selector, bg='black')
        canvas.pack(fill=tk.BOTH, expand=True)

        start_x, start_y = 0, 0
        rect_id = None

        def on_mouse_down(event):
            nonlocal start_x, start_y, rect_id
            start_x, start_y = event.x, event.y
            rect_id = canvas.create_rectangle(start_x, start_y, start_x, start_y,
                                               outline='red', width=2)

        def on_mouse_move(event):
            nonlocal rect_id
            if rect_id:
                canvas.coords(rect_id, start_x, start_y, event.x, event.y)

        def on_mouse_up(event):
            nonlocal rect_id
            end_x, end_y = event.x, event.y

            # 计算区域
            x = min(start_x, end_x)
            y = min(start_y, end_y)
            width = abs(end_x - start_x)
            height = abs(end_y - start_y)

            self.capture_rect = (x, y, width, height)

            selector.destroy()
            self.root.deiconify()  # 恢复窗口

            # 更新预览
            self._update_preview()

        def on_escape(event):
            selector.destroy()
            self.root.deiconify()

        canvas.bind('<Button-1>', on_mouse_down)
        canvas.bind('<B1-Motion>', on_mouse_move)
        canvas.bind('<ButtonRelease-1>', on_mouse_up)
        selector.bind('<Escape>', on_escape)

        selector.mainloop()

    def _update_preview(self) -> None:
        """更新预览"""
        if not self.capture_rect:
            return

        x, y, w, h = self.capture_rect
        self.region_label.config(text=f"区域: ({x}, {y}) {w}x{h}")

        # 截取区域
        screenshot = pyautogui.screenshot(region=self.capture_rect)

        # 转换并显示
        self.preview_image = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

        # 显示在画布上
        self._display_image(self.preview_image)

    def _display_image(self, image: np.ndarray) -> None:
        """在画布上显示图片"""
        # 获取画布大小
        self.preview_canvas.update()
        canvas_w = self.preview_canvas.winfo_width()
        canvas_h = self.preview_canvas.winfo_height()

        # 调整图片大小
        h, w = image.shape[:2]
        scale = min(canvas_w / w, canvas_h / h)
        new_w, new_h = int(w * scale), int(h * scale)

        resized = cv2.resize(image, (new_w, new_h))

        # 转换为 Tkinter 图片
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)
        self.tk_image = ImageTk.PhotoImage(pil_image)

        # 显示
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(canvas_w // 2, canvas_h // 2, image=self.tk_image)

    def refresh_capture(self) -> None:
        """重新截取当前区域"""
        self._update_preview()

    def save_template(self) -> None:
        """保存模板"""
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("警告", "请输入模板名称")
            return

        if self.preview_image is None:
            messagebox.showwarning("警告", "请先选择截取区域")
            return

        # 确保目录存在
        os.makedirs(self.templates_dir, exist_ok=True)

        # 保存图片
        filepath = os.path.join(self.templates_dir, f"{name}.png")
        cv2.imwrite(filepath, self.preview_image)

        messagebox.showinfo("成功", f"模板已保存: {filepath}")

        # 刷新列表
        self._refresh_template_list()

    def _refresh_template_list(self) -> None:
        """刷新模板列表"""
        self.template_listbox.delete(0, tk.END)

        if not os.path.exists(self.templates_dir):
            return

        for filename in os.listdir(self.templates_dir):
            if filename.endswith(('.png', '.jpg', '.jpeg')):
                self.template_listbox.insert(tk.END, filename)


def main():
    root = tk.Tk()
    app = TemplateCapture(root)
    root.mainloop()


if __name__ == "__main__":
    main()
