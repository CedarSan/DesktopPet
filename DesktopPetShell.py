import ctypes, os
from PySide6.QtWidgets import QWidget, QVBoxLayout, QMenu, QSystemTrayIcon, QApplication
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor, QAction, QIcon
from ModelLoader import AbstractModelLoader
from basic.run_route import route_by_use_file
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
class SystemTray(QSystemTrayIcon):
    def __init__(self, title="DesktopPetTray", icon_route=route_by_use_file("Icon.png")):
        """
        系统托盘 \n
        title: 鼠标悬停时显示 \n
        icon_route: 显示图标(缺失时设为 Window 自带) \n
        务必加入 add_active_quit 用以退出程序
        """
        super().__init__()
        if icon_route is None or not os.path.exists(icon_route): self.setIcon(QApplication.windowIcon())
        else: self.setIcon(QIcon(icon_route))
        self.setToolTip(title)
        self.menu = QMenu()
        self._pet_window = None
    def _set_pet_window(self, window: QWidget): self._pet_window = window
    def update_tray(self):
        """更新系统托盘信息"""
        self.setContextMenu(self.menu)
        self.show()
    def add_action(self, title="Title", connect=lambda: None):
        """加入一个右键事件"""
        action = QAction(title, self)
        action.triggered.connect(connect)
        self.menu.addAction(action)
        return action
    def remove_action(self, action: QAction):
        """移除一个右键事件"""
        self.menu.removeAction(action)
    def add_active_quit(self):
        """务必加入这个 Tray(...).add_active_quit()"""
        self.add_action("Quit", self._quit_app)
        return self
    def _quit_app(self): 
        if self._pet_window is None:
            self.hide()
            self.deleteLater()
            QTimer.singleShot(100, QApplication.quit)
        else: self._pet_window.close()
class DesktopPetShell(QWidget):
    def __init__(self, model: AbstractModelLoader, tray: SystemTray):
        """
        桌宠基础框架 \n
        model: 模型 必须是继承了 AbstractModelLoader 的组件(比如 Live2dLoader 或 AlbumLoader) \n
        tray: 系统托盘 必须是或继承 SystemTray 的组件
        """
        super().__init__()
        self.model = model
        self.tray = tray
        self.tray._set_pet_window(self)
        self.tray.update_tray()
        # 透明界面
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # 首次更新尺寸
        self.update_size()
        # 布局控件
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.model)
        self.hwnd = int(self.winId())
        # 碰撞检测(精灵碰撞)
        self.is_hovered = False 
        self._is_click_through = False 
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self._check_hit)
        self.update_timer.start(30)
    def update_size(self):
        target_w, target_h = self.model.get_native_size()
        self.setFixedSize(target_w, target_h)
    def _set_click_through(self, enable: bool):
        if self._is_click_through == enable: return
        self._is_click_through = enable
        ex_style = ctypes.windll.user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        if enable: ctypes.windll.user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT)
        else: ctypes.windll.user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, ex_style & ~WS_EX_TRANSPARENT)
    def _check_hit(self):
        left_button_down = ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000
        global_pos = QCursor.pos()
        local_pos = self.mapFromGlobal(global_pos)
        if not self.rect().contains(local_pos): self.is_hovered = False
        else:
            alpha = self.model.get_pixel_alpha(local_pos.x(), local_pos.y())
            self.is_hovered = (alpha > 10)
        if left_button_down: self._set_click_through(False)
        else: self._set_click_through(not self.is_hovered)
    def closeEvent(self, event):
        self.update_timer.stop() 
        if self.tray is not None:
            self.tray.hide()
            self.tray.deleteLater()
        QApplication.quit() 
        event.accept()