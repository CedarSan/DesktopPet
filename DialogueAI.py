import logging, os, json
from threading import Thread
from openai import OpenAI
from basic.run_route import route_by_use_file
logger = logging.getLogger(__name__)
class ChatLoader(object):
    def __init__(self, record_file=route_by_use_file("ChatRecord", "Chat_1.json")):
        """上下文保存"""
        self.logger = logger.getChild(self.__class__.__name__)
        self.record_file = record_file
        self.record_path, self.record_name = os.path.split(self.record_file)
        os.makedirs(self.record_path, exist_ok=True)
        if not os.path.exists(self.record_file):
            with open(self.record_file, "w", encoding="utf-8") as f: json.dump([], f, indent=4)
            self.file_data = []
        else:
            with open(self.record_file, "r", encoding="utf-8") as f: self.file_data = json.load(f)
    def save(self):
        """安全保存文件"""
        temp_record_file = self.record_file + ".tmp"
        with open(temp_record_file, "w", encoding="utf-8") as f: json.dump(self.file_data, f, indent=4, ensure_ascii=False)
        os.replace(temp_record_file, self.record_file)
    def set_system_personality(self, personality):
        """设置核心性格"""
        for i in self.file_data:
            if i["role"] == "system":
                i["content"] = personality
                return
        self.add_message("system", personality)
    def add_message(self, role, content):
        """添加一条消息并存档"""
        self.file_data.append({"role": role, "content": content})
        self.save()
class DialogueAI(object):
    def __init__(self, api_key, model_name, base_url, chat_record: ChatLoader, timeout=10):
        """
        一个 DialogueAI 只能绑定一个 api_key, model_name, base_url, chat_record \n
        api_key: 你的 api 密钥 \n
        model_name: 模型名称 \n
        base_url: 目标网址 \n
        chat_record: ChatLoader 类或继承类 \n
        timeout: 响应超时时长 \n
        callback: 回答完成后调用函数
        """
        self.logger = logger.getChild(self.__class__.__name__)
        self.model_name = model_name
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.chat_record = chat_record
        self.timeout = timeout
    def ask(self, text, callback):
        """询问问题，并开启新线程等待回调"""
        self.chat_record.add_message("user", text)
        Thread(target=self._request_task, args=(callback,), daemon=True).start()
    def _request_task(self, callback):
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=self.chat_record.file_data, 
            timeout=self.timeout)
        reply_text = response.choices[0].message.content
        self.chat_record.add_message("assistant", reply_text)
        callback(reply_text)