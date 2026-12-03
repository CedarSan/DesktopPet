"""配置加载"""
import os, json, logging
from basic.run_route import route_by_main_file
logger = logging.getLogger(__name__)
class ConfigLoader(object):
    """可用于保存或读取json数据配置"""
    def __init__(self, path=route_by_main_file("Configs"), file="Config.json", default_config={}):
        """
        path 文件所在位置 \n
        file 文件名 \n
        default_config 默认配置
        """
        self.logger = logger.getChild(self.__class__.__name__)
        self.path = path
        os.makedirs(path, exist_ok=True)
        self.file = file
        self.default_config = default_config
        self.data = self.load()
    def load(self):
        """加载配置"""
        if not os.path.exists(os.path.join(self.path, self.file)):
            self.logger.info(f"未找到文件, 正在创建新的文件: {os.path.join(self.path, self.file)}")
            with open(os.path.join(self.path, self.file), "w", encoding="utf-8") as f: json.dump(self.default_config, f)
            return self.default_config
        else:
            self.logger.info(f"正在读取配置文件: {os.path.join(self.path, self.file)}")
            with open(os.path.join(self.path, self.file), "r", encoding="utf-8") as f:
                try: data = json.load(f)
                except Exception as e:
                    self.logger.error(f"读取配置文件失败[{e}]: {os.path.join(self.path, self.file)}, 尝试使用默认配置")
                    data = self.default_config
            return data
    def save(self):
        """保存配置"""
        with open(os.path.join(self.path, self.file), "w", encoding="utf-8") as f: json.dump(self.data, f)
        self.logger.info(f"配置文件保存成功: {os.path.join(self.path, self.file)}")
    def safe_save(self):
        """安全的保存文件(优先保留到缓存写完后再替换)"""
        target_path = os.path.join(self.path, self.file)
        temp_path = target_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f: json.dump(self.data, f)
        os.replace(temp_path, target_path)
    def get_key(self, key, default=None):
        """获取配置值"""
        if key in self.data: return self.data[key]
        else: return default
    def set_key(self, key, value):
        """设置配置值"""
        self.data[key] = value