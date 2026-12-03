import sys
from DesktopPetShell import DesktopPetShell, SystemTray
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QMouseEvent, QSurfaceFormat
from PySide6.QtWidgets import QApplication
from ModelLoader import Live2dLoader, AlbumLoader
from basic.run_route import route_by_use_file
from DialogueAI import ChatLoader, DialogueAI
from TextToSpeech import TextToSpeech, VoicePackLoader, TTSLauncher


ttsl = TTSLauncher("D:\\.CedarSan\\GPT-SoVITS-v4-20250529-nvidia50")
ttsl.start()
tts = TextToSpeech(VoicePackLoader(route_by_use_file("VoicePacks", "EvernightDaily_ZH_V0-simplify", "index.json")), base_url="http://127.0.0.1:9880/tts")
record = ChatLoader()
record.set_system_personality("你是一只傲娇的猫娘, 我是你的主人，说话不要带括号等形容词！")
ai = DialogueAI(api_key="", model_name="deepseek-chat", base_url="https://api.deepseek.com", chat_record=record)
def callback(msg):
    print(msg)
    tts.speak(str(msg), "zh")






class MyCustomPet(DesktopPetShell):
    def __init__(self, model, tray):
        super().__init__(model, tray)
        self.dragging = False
        self.drag_offset = QPoint()

    # --- 玩家实现拖拽 ---
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and self.is_hovered:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
            event.accept()
            
        # 玩家实现右键互动
        elif event.button() == Qt.MouseButton.RightButton and self.is_hovered:
            self.model.play_action("Drink")
            ai.ask("你好呀小笨蛋", callback)
            

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()

    def closeEvent(self, event):
        ttsl.stop()
        return super().closeEvent(event)
        




if __name__ == "__main__":
    # OpenGL 全局配置
    fmt = QSurfaceFormat()
    fmt.setAlphaBufferSize(8)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False) # 窗口关闭不退出，由托盘控制





    # 1. 实例化托盘 (并自带退出功能)
    tray = SystemTray(title="我的可爱桌宠").add_active_quit()

    # 2. 选择要加载的模型 (先用图册测试)
    model = AlbumLoader(route_by_use_file("Models", "CatAlbum", "index.json"))
    # model = Live2dLoader(r"你的路径\DeepSeek\大肥鱼.model3.json")

    # 3. 交给玩家自定义的外壳进行组装
    shell = MyCustomPet(model, tray)
    shell.show()



    tts.speak("你好呀，我的朋友", "zh")



    sys.exit(app.exec())