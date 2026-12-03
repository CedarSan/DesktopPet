import logging, os, soundcard, soundfile, numpy
from threading import Thread
from basic.run_route import route_by_use_file
logger = logging.getLogger(__name__)
class VoiceExtractor(Thread):
    def __init__(self, voice_file=route_by_use_file("VoiceFile", "Sound_1.wav"), samplerate=44100, callback=lambda: None, microphone=soundcard.get_microphone(id=str(soundcard.default_speaker().name), include_loopback=True)):
        """
        samplerate: 采样率 \n
        callback: 结束回调 \n
        microphone: 麦克风(声音源(默认系统声音))
        """
        super().__init__(daemon=True)
        self.logger = logger.getChild(self.__class__.__name__)
        self.voice_file = voice_file
        self.voice_path, self.voice_name = os.path.split(self.voice_file)
        os.makedirs(self.voice_path, exist_ok=True)
        self.samplerate = samplerate
        self.microphone = microphone
        self.data = []
        self.recording = False
        self.running = False
        self.volume = 0
        self.callback = callback
    def start(self):
        """开始监听"""
        self.running = True
        return super().start()
    def start_record(self):
        """开始录音"""
        self.recording = True
    def stop_record(self):
        """停止录音"""
        self.recording = False
    def stop(self):
        """停止监听"""
        self.running = False
        self.recording = False
    def run(self):
        with self.microphone.recorder(samplerate=self.samplerate) as mic:
            while self.running:
                chunk = mic.record(numframes=1024)
                self.volume = numpy.abs(chunk).mean() * 10 
                self.volume = min(1.0, max(0.0, float(self.volume)))
                if self.recording: self.data.append(chunk)
        self.callback()
    def save(self):
        """安全保存文件"""
        temp_voice_file = self.voice_file + ".tmp"
        audio_data = numpy.concatenate(self.data, axis=0)
        soundfile.write(temp_voice_file, audio_data, self.samplerate, format="WAV")
        os.replace(temp_voice_file, self.voice_file)
    def clear(self):
        """清理已保存内容"""
        self.data = []