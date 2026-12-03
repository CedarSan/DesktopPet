import json, os, requests, sounddevice, io, soundfile, subprocess, os, time, socket, logging
from threading import Thread
logger = logging.getLogger(__name__)
class TTSLauncher:
    def __init__(self, gpt_sovits_dir, port=9880):
        """
        初始化 TTS 启动器 \n
        gpt_sovits_dir: GPT-SoVITS 整合包的根目录 \n
        port: 启动的端口号
        """
        self.gpt_sovits_dir = gpt_sovits_dir
        self.port = port
        self.process = None
        self.python_exe = os.path.join(self.gpt_sovits_dir, "runtime", "python.exe")
        self.api_script = "api_v2.py"
    def start(self):
        if not os.path.exists(self.python_exe):
            logger.error(f"找不到整合包自带的 Python 环境: {self.python_exe}")
            return False
        cmd = [
            self.python_exe, 
            self.api_script, 
            "-a", "127.0.0.1", 
            "-p", str(self.port)
        ]
        logger.info(f"正在启动 TTS 后端服务，端口: {self.port}...")
        try:
            self.process = subprocess.Popen(cmd, cwd=self.gpt_sovits_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            if self._wait_for_server(timeout=30):
                logger.info("TTS 后端服务启动成功！")
                return True
            else:
                logger.error("TTS 后端服务启动超时，可能是模型加载失败。")
                return False
        except Exception as e:
            logger.error(f"启动 TTS 服务失败: {e}")
            return False
    def _wait_for_server(self, timeout=30):
        """通过尝试连接端口，来判断服务是否已经就绪"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=1): return True
            except (ConnectionRefusedError, socket.timeout): time.sleep(1)
        return False
    def stop(self):
        """关闭后台 API 服务"""
        if self.process:
            logger.info("正在关闭 TTS 后端服务...")
            self.process.terminate()
            try: self.process.wait(timeout=5)
            except subprocess.TimeoutExpired: self.process.kill()
            self.process = None
            logger.info("TTS 服务已关闭。")
class VoicePackLoader(object):
    def __init__(self, voice_path):
        """voice_path: 语音包所在路径(建议定义为 index.json)"""
        self.voice_path = voice_path
        self.base_dir = os.path.dirname(self.voice_path)
        with open(self.voice_path, "r", encoding="utf-8") as f: self.voice = json.load(f) # type: dict
    def get_prompt_file(self):
        """示例音频位置"""
        return os.path.join(self.base_dir, self.voice["Prompt"]["File"])
    def get_gpt(self):
        """GPT参考位置"""
        return os.path.join(self.base_dir, self.voice["GPT"])
    def get_sovits(self):
        """SoVITS参考位置"""
        return os.path.join(self.base_dir, self.voice["SoVITS"])
class TextToSpeech(object):
    def __init__(self, voice_pack: VoicePackLoader, base_url, timeout=15):
        """
        一个 TextToSpeech 只能绑定一个 voice_pack, base_url \n
        voice_pack: 语音包 \n
        base_url: 目标网址 \n
        timeout: 响应超时时长
        """
        self.voice_pack = voice_pack
        self.base_url = base_url
        self.timeout = timeout
        self.payload = {
            "ref_audio_path": self.voice_pack.get_prompt_file(),
            "prompt_text": self.voice_pack.voice["Prompt"]["Text"],
            "prompt_lang": self.voice_pack.voice["Prompt"]["Lang"],
            "text_split_method": "cut5",
            "gpt_path": self.voice_pack.get_gpt(),
            "sovite_path": self.voice_pack.get_sovits()
        }
    def tts(self, text, language):
        """根据语音包进行文本转语音"""
        self.payload["text"] = text
        self.payload["text_lang"] = language
        response = requests.post(self.base_url, json=self.payload, timeout=self.timeout)
        return response.content
    def speak(self, text, language, callback=lambda: None):
        """
        text: 原始文本 \n
        language: 声音的语言类型(如中文zh, 英文en) \n
        callback: 声音播放完后调用
        """
        audio_bytes = self.tts(text, language)
        if not audio_bytes: return
        Thread(target=self._sound_play_wait, args=(audio_bytes, callback,), daemon=True).start()  
    def _sound_play_wait(self, audio_bytes, callback):
        data, samplerate = soundfile.read(io.BytesIO(audio_bytes), dtype="float32")
        sounddevice.play(data, samplerate)
        sounddevice.wait()
        callback()