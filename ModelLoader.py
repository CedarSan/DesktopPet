import json, os
import live2d.v3 as live2d
import OpenGL.GL as GL
from PySide6.QtWidgets import QLabel
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from abc import abstractmethod
class AbstractModelLoader:
    def __init__(self, model_path):
        """
        基础模型加载器 \n
        model_path: 模型所在路径
        """
        self.model_path = model_path
        self.scale_factor = 1.0
    @abstractmethod
    def get_native_size(self): """返回模型在 scale_factor 下的真实高宽"""
    @abstractmethod
    def get_pixel_alpha(self, x, y): """返回指定坐标位置的透明的 Alpha(0-255)"""
    @abstractmethod
    def play_action(self, name): """播放指定动作"""
    @abstractmethod
    def get_actions(self): """获取可以播放的动作名称"""
class Live2dLoader(AbstractModelLoader, QOpenGLWidget):
    def __init__(self, model_path):
        """
        Live2d 模型加载器 \n
        model_path: 模型所在路径(常见为 name.model3.json)
        """
        AbstractModelLoader.__init__(self, model_path)
        QOpenGLWidget.__init__(self)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.model = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)
    def initializeGL(self):
        """载入模型"""
        live2d.init()
        live2d.glInit()
        self.model = live2d.LAppModel()
        self.model.LoadModelJson(self.model_path)
        self.model.SetAutoBlinkEnable(True)
        self.model.SetAutoBreathEnable(True)
        self.model.Resize(self.width(), self.height())
    def paintGL(self):
        """模型绘制"""
        if self.model:
            GL.glClearColor(0, 0, 0, 0)
            GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
            self.model.Update()
            self.model.Draw()
    def get_native_size(self):
        base_w, base_h = 500, 700
        return int(base_w * self.scale_factor), int(base_h * self.scale_factor)
    def get_pixel_alpha(self, x, y):
        image = self.grabFramebuffer()
        if image.isNull(): return 0
        ratio = image.devicePixelRatio()
        real_x = int(x * ratio)
        real_y = int(y * ratio)
        if real_x < 0 or real_y < 0 or real_x >= image.width() or real_y >= image.height(): return 0
        return (image.pixel(real_x, real_y) >> 24) & 0xFF
    def play_action(self, name):
        try: self.model.StartRandomMotion(name, live2d.MotionPriority.NORMAL)
        except: pass
    def get_actions(self):
        return []
class AlbumLoader(AbstractModelLoader, QLabel):
    def __init__(self, model_path):
        """
        Album 模型加载器 \n
        model_path: 模型所在路径(常见为 name.model3.json)
        """
        QLabel.__init__(self)
        AbstractModelLoader.__init__(self, model_path)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("border: none; background: transparent;")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.base_dir = os.path.dirname(self.model_path)
        with open(self.model_path, "r", encoding="utf-8") as f: self.model = json.load(f)
        self.action_timer = QTimer(self)
        self.action_timer.timeout.connect(self.next_frame)
        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.start_idle)
        self.action_index = -1
        self.action_frame_list = []
        self.action_pause_list = {"PauseType": "common", "Time": 1.0}
        self.action_fade_in_time = 0
        self.action_fade_out_time = 0
        self.start_idle()
    def get_native_size(self):
        pixmap = self.pixmap()
        if pixmap and not pixmap.isNull():
            return int(pixmap.width() * self.scale_factor), int(pixmap.height() * self.scale_factor)
        return 300, 300
    def get_actions(self): return list(self.model.get("Motions", {}).keys())
    def start_idle(self):
        """开始待机"""
        self.idle_timer.stop()
        self.play_action(None)
    def play_action(self, name=None):
        self.action_timer.stop()
        if name is None:
            self.action_frame_list = self.model.get("ActionImage", [])
            self.action_pause_list = self.model.get("PauseTime", {"PauseType": "common", "Time": 1.0})
            self.action_fade_in_time = 0
            self.action_fade_out_time = 0
        else:
            if name in self.get_actions():
                action_file_path = os.path.join(self.base_dir, self.model["Motions"][name]["File"])
                with open(action_file_path, "r", encoding="utf-8") as f: action_data = json.load(f)
                self.action_fade_in_time = self.model["Motions"][name].get("FadeInTime", 0)
                self.action_fade_out_time = self.model["Motions"][name].get("FadeOutTime", 0)
                self.action_frame_list = action_data.get("ActionImage", [])
                self.action_pause_list = action_data.get("PauseTime", {"PauseType": "common", "Time": 1.0})
        self.action_index = -1
        if self.action_fade_in_time > 0: self.action_timer.start(int(self.action_fade_in_time * 1000))
        else: self.next_frame()
    def next_frame(self):
        """下一张表面"""
        self.action_timer.stop()
        if self.action_frame_list is not None and self.action_pause_list is not None:
            self.action_index += 1
            if self.action_index >= len(self.action_frame_list): self.idle_timer.start(int(self.action_fade_out_time * 1000) if self.action_fade_out_time > 0 else 100) 
            else:
                img_rel_path = self.action_frame_list[self.action_index]
                img_abs_path = os.path.join(self.base_dir, img_rel_path) if not os.path.isabs(img_rel_path) else img_rel_path
                pixmap = QPixmap(img_abs_path)
                if not pixmap.isNull(): self.setPixmap(pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                if self.action_pause_list.get("PauseType") == "common": pause_sec = self.action_pause_list.get("Time", 1.0)
                else:
                    pause_list = self.action_pause_list.get("Time", [])
                    pause_sec = pause_list[self.action_index] if self.action_index < len(pause_list) else 0.1
                self.action_timer.start(max(int(pause_sec * 1000), 16))
    def get_pixel_alpha(self, x, y):
        pixmap = self.pixmap()
        if pixmap is None or pixmap.isNull(): return 0
        offset_x = (self.width() - pixmap.width()) // 2
        offset_y = (self.height() - pixmap.height()) // 2
        rel_x = x - offset_x
        rel_y = y - offset_y
        if rel_x < 0 or rel_y < 0 or rel_x >= pixmap.width() or rel_y >= pixmap.height(): return 0
        return pixmap.toImage().pixelColor(int(rel_x), int(rel_y)).alpha()