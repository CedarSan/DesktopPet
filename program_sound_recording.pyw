import sys, os
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QSizePolicy, QMessageBox
from PySide6.QtCore import Qt, QRect, QTimer, QEvent
from PySide6.QtGui import QPainter, QColor, QPalette
from VoiceExtractor import VoiceExtractor
from basic.configloader import ConfigLoader
from basic.run_route import route_by_use_file
# 初始化
general_config = ConfigLoader(route_by_use_file(".program_sound_recording", "Configs"), default_config={
    "last_samplerate": 44100,
    "last_file": route_by_use_file(".program_sound_recording", "VoiceFile", "Sound_1.wav")
})
# 组件: 声音条显示
class VolumeIndicator(QWidget):
    def __init__(self):
        super().__init__()
        self.volume = 0.0
        self.setFixedHeight(50)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    def set_volume(self, volume):
        """更新音量"""
        self.volume = max(0.0, min(1.0, volume))
        self.update()
    def paintEvent(self, event):
        """绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(30, 30, 30))
        painter.drawRect(rect)
        color = QColor(46, 204, 113) if self.volume < 0.6 else QColor(231, 76, 60)
        painter.setBrush(color)
        width = int(rect.width() * self.volume)
        fill_rect = QRect(rect.left(), rect.top(), width, rect.height())
        painter.drawRect(fill_rect)
        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"环境音量: {int(self.volume * 100)}%")
# 重写文本输入组件
class InputBox(QLineEdit):
    def __init__(self, *args, **kwargs):
        """非选中自动失焦输入框"""
        super().__init__(*args, **kwargs)
        QApplication.instance().installEventFilter(self)
        self.deselect()
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.MouseButtonPress and isinstance(obj, QWidget):
            if obj is not self and not self.isAncestorOf(obj):
                self.deselect()
                self.clearFocus()
        return super().eventFilter(obj, event)
    def set_paint_color(self, color):
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Text, color)
        self.setPalette(pal)
# 重写按钮组件
class NoFocusButton(QPushButton):
    def __init__(self, *args, **kwargs):
        """无焦点按钮"""
        super().__init__(*args, **kwargs)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoDefault(False)
# 静态文本颜色修改
def set_label_color(label: QLabel, color):
    """静态文本颜色修改"""
    pal = label.palette()
    pal.setColor(QPalette.ColorRole.WindowText, QColor(color))
    label.setPalette(pal)
# 主屏幕
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("...")
        self.resize(700, 400)
        # 录音线程
        self.voice_extractor = VoiceExtractor(general_config.get_key("last_file", route_by_use_file(".program_sound_recording", "VoiceFile", "Sound_1.wav")))
        # 线程滞后启动计时器
        self.late_start_thread_timer = QTimer(self)
        self.late_start_thread_timer.timeout.connect(self._start_thread)
        self.late_start_thread_timer.start(10)
        # 录音计时器
        self.record_seconds = 0.0
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._record_tick)
        # 声音显示同步计时器
        self.volume_set_timer = QTimer(self)
        self.volume_set_timer.timeout.connect(self._updata_volume)
        self.volume_set_timer.start(50)
        # 录音数据同步计时器
        self.data_reflash_timer = QTimer(self)
        self.data_reflash_timer.timeout.connect(self._load_record_data)
        self.data_reflash_timer.start(50)
        # 文件存在状态同步计时器
        self.file_exist_timer = QTimer(self)
        self.file_exist_timer.timeout.connect(self._check_file_status)
        self.file_exist_timer.start(100)
        # 布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(8)
        # 文件位置, 内容, 文件状态
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("文件位置:"))
        self.input_path = InputBox(self.voice_extractor.voice_file)
        self.input_path.setMinimumWidth(500)
        row1.addWidget(self.input_path, 1)
        self.label_file_state = QLabel("(加载中)")
        self.label_file_state.setMinimumWidth(80)
        row1.addWidget(self.label_file_state)
        layout.addLayout(row1)
        # 文件保存状态, 保存按钮
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("文件保存:"))
        self.label_save_state = QLabel("无数据")
        set_label_color(self.label_save_state, Qt.GlobalColor.red)
        row2.addWidget(self.label_save_state)
        row2.addStretch()
        self.btn_save = NoFocusButton("保存")
        self.btn_save.setEnabled(False)
        self.btn_save.setFixedSize(70, 25)
        self.btn_save.clicked.connect(self._save_file)
        row2.addWidget(self.btn_save)
        layout.addLayout(row2)
        # 采样率
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("采样率:"))
        self.input_samplerate = InputBox(str(general_config.get_key("last_samplerate", 44100)))
        self.input_samplerate.textChanged.connect(self._change_config_samplerate)
        self.input_samplerate.setFixedWidth(120)
        row3.addWidget(self.input_samplerate)
        row3.addStretch()
        layout.addLayout(row3)
        # 录音时长
        row4 = QHBoxLayout()
        row4.addWidget(QLabel("录音时长:"))
        self.label_duration = QLabel("0.0 s")
        row4.addWidget(self.label_duration)
        row4.addStretch()
        self.btn_claer = NoFocusButton("清空")
        self.btn_claer.setFixedSize(70, 25)
        self.btn_claer.clicked.connect(self._data_clear)
        row4.addWidget(self.btn_claer)
        layout.addLayout(row4)
        # 录音数据
        row5 = QHBoxLayout()
        row5.addWidget(QLabel("录音数据:"))
        self.record_data = QLabel("加载中...")
        row5.addWidget(self.record_data)
        row5.addStretch()
        layout.addLayout(row5)
        # 分割
        layout.addStretch()
        # 录音按钮
        bottom = QHBoxLayout()
        bottom.setSpacing(0)
        self.btn_record = NoFocusButton("开始录音")
        self.btn_record_start = False
        self.btn_record.setFixedSize(160, 50)
        self.btn_record.clicked.connect(self._record_button)
        bottom.addWidget(self.btn_record)
        bottom.addSpacing(20)
        # 音量显示
        self.volume_indicator = VolumeIndicator()
        bottom.addWidget(self.volume_indicator, 1)
        bottom.addSpacing(15)
        layout.addLayout(bottom)
    def _start_thread(self):
        """滞后启动线程不占用主资源"""
        self.late_start_thread_timer.stop()
        self.voice_extractor.start()
    def _updata_volume(self):
        """更新音量"""
        self.volume_indicator.set_volume(self.voice_extractor.volume)
    def _check_file_status(self):
        """更新文件状态显示"""
        if os.path.exists(self.input_path.text()):
            self.label_file_state.setText("(已存在)")
            set_label_color(self.label_file_state, Qt.GlobalColor.red)
        else:
            self.label_file_state.setText("(未存在)")
            set_label_color(self.label_file_state, Qt.GlobalColor.green)
    def _record_tick(self):
        self.record_seconds += 0.1
        self.label_duration.setText(f"{self.record_seconds:.1f} s")
    def _save_file(self):
        """保存录音文件"""
        if os.path.exists(self.input_path.text()):
            reply = QMessageBox.question(self, "文件已存在", "是否覆盖已有文件",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.voice_extractor.voice_file = self.input_path.text()
                general_config.set_key("last_file", self.input_path.text())
                path = os.path.split(self.voice_extractor.voice_file)[0]
                os.makedirs(path, exist_ok=True)
                self.label_save_state.setText("已保存")
                set_label_color(self.label_save_state, Qt.GlobalColor.green)
                self.voice_extractor.save()
                self._data_clear()
                self.btn_save.setEnabled(False)
            else: return
        else:
            self.voice_extractor.voice_file = self.input_path.text()
            general_config.set_key("last_file", self.input_path.text())
            path = os.path.split(self.voice_extractor.voice_file)[0]
            os.makedirs(path, exist_ok=True)
            self.label_save_state.setText("已保存")
            set_label_color(self.label_save_state, Qt.GlobalColor.green)
            self.voice_extractor.save()
            self._data_clear()
            self.btn_save.setEnabled(False)
    def _record_button(self):
        """按钮信息切换"""
        self.voice_extractor.samplerate = int(self.input_samplerate.text())
        if not self.btn_record_start:
            self.voice_extractor.start_record()
            self.btn_record.setText("停止录音")
            self.timer.start()
            self.input_path.setEnabled(False)
            self.input_samplerate.setEnabled(False)
            self.btn_save.setEnabled(False)
            self.btn_record_start = True
            self.label_save_state.setText("录制中")
            set_label_color(self.label_save_state, Qt.GlobalColor.yellow)
            self.btn_claer.setEnabled(False)
        else:
            self.voice_extractor.stop_record()
            self.btn_record.setText("开始录音")
            self.timer.stop()
            self.input_path.setEnabled(True)
            self.input_samplerate.setEnabled(True)
            self.btn_save.setEnabled(True)
            self.btn_record_start = False
            self.btn_claer.setEnabled(True)
            self.label_save_state.setText("未保存")
            set_label_color(self.label_save_state, Qt.GlobalColor.yellow)
    def _change_config_samplerate(self):
        """修改采样率"""
        text = self.input_samplerate.text()
        try: text = int(text)
        except Exception:
            self.input_samplerate.set_paint_color(Qt.GlobalColor.red)
            self.btn_record.setEnabled(False)
        else:
            self.btn_record.setEnabled(True)
            self.input_samplerate.set_paint_color(Qt.GlobalColor.black)
            general_config.set_key("last_samplerate", text)
    def _data_clear(self):
        """清空缓存"""
        if self.voice_extractor.data != [] and self.label_save_state.text() != "已保存":
            reply = QMessageBox.question(self, "确认清空数据", "清空后无法找回",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.voice_extractor.clear()
                self.label_duration.setText("0.0 s")
                self.record_seconds = 0.0
                self.label_save_state.setText("无数据")
                set_label_color(self.label_save_state, Qt.GlobalColor.red)
                self.btn_save.setEnabled(False)
            else: return
        else:
            self.voice_extractor.clear()
            self.label_duration.setText("0.0 s")
            self.record_seconds = 0.0
            self.label_save_state.setText("无数据")
            set_label_color(self.label_save_state, Qt.GlobalColor.red)
            self.btn_save.setEnabled(False)
    def _load_record_data(self):
        """刷新录音数据"""
        self.record_data.setText(str(len(self.voice_extractor.data)))
    def closeEvent(self, event):
        if self.voice_extractor.data != [] and self.label_save_state.text() != "已保存":
            reply = QMessageBox.question(self, "确认退出", "文件尚未保存，退出可能丢失数据，是否保存并退出？",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save)
            if reply == QMessageBox.StandardButton.Save:
                if os.path.exists(self.input_path.text()):
                    reply2 = QMessageBox.question(self, "文件已存在", "是否覆盖已有文件",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                        QMessageBox.StandardButton.No)
                    if reply2 == QMessageBox.StandardButton.Yes:
                        self.voice_extractor.voice_file = self.input_path.text()
                        general_config.set_key("last_file", self.input_path.text())
                        path = os.path.split(self.voice_extractor.voice_file)[0]
                        os.makedirs(path, exist_ok=True)
                        self.voice_extractor.save()
                        general_config.safe_save()
                        self.voice_extractor.stop()
                        self.voice_extractor.join()
                        event.accept()
                    else: event.ignore()
            elif reply == QMessageBox.StandardButton.Discard:
                general_config.set_key("last_file", self.input_path.text())
                general_config.safe_save()
                self.voice_extractor.stop()
                self.voice_extractor.join()
                event.accept()
            else: event.ignore()
        else:
            general_config.set_key("last_file", self.input_path.text())
            general_config.safe_save()
            self.voice_extractor.stop()
            self.voice_extractor.join()
            event.accept()
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())