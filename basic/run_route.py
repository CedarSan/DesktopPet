"""获取目标文件位置"""
import os, inspect, sys
def route_by_current_file(*after) -> str:
    """代码存放文件所在的目录"""
    current_file_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(current_file_dir, *after)
def route_by_use_file(*after) -> str:
    """使用函数的文件所在的目录"""
    base_dir = os.path.dirname(os.path.abspath(inspect.stack()[1].filename))
    return os.path.join(base_dir, *after)
def route_by_main_file(*after) -> str:
    """程序入口文件所在的目录"""
    base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    return os.path.join(base_dir, *after)
def route_by_cwd(*after) -> str:
    """当前命令行的路径"""
    cwd_dir = os.getcwd()
    return os.path.join(cwd_dir, *after)