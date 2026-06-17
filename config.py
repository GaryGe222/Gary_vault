"""
配置文件管理模块
负责读取和写入 config.json 中的 API 配置
"""

import json  # JSON格式的序列化与反序列化
import os    # 操作系统路径操作
import sys   # 判断是否为 PyInstaller 打包的 exe

# 构造配置文件的路径
# - PyInstaller 打包后：存到用户主目录下的 .ai-code-tool/config.json（不会被临时清理）
# - 开发模式（python main.py）：存到源码目录下的 config.json
if getattr(sys, "frozen", False):
    # PyInstaller 打包的 exe，__file__ 指向临时目录，退出即被清理
    CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".ai-code-tool")
    os.makedirs(CONFIG_DIR, exist_ok=True)
    CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
else:
    # 开发模式，config.json 与源码放在同一目录方便调试
    CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# 默认配置字典，当 config.json 不存在时使用这些默认值
DEFAULT_CONFIG = {
    "api_url": "https://api.openai.com/v1/chat/completions",  # API端点地址（OpenAI兼容格式）
    "api_key": "",                                              # API密钥，用户需在设置中填写
    "model": "gpt-3.5-turbo",                                  # 默认使用的模型名称
    "max_tokens": 32768,                                        # 模型单次回复的最大token数
    "temperature": 0.8,                                         # 生成温度，0.8较高以增加随机性（降低AI痕迹）
}


def load_config():
    """加载配置文件，如果不存在则创建默认配置"""
    # 如果配置文件不存在，先保存一份默认配置再返回
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)       # 写入默认配置到文件
        return DEFAULT_CONFIG.copy()      # 返回默认配置的副本，防止外部修改影响原字典

    try:
        # 以UTF-8编码打开并读取配置文件
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)         # 将JSON字符串反序列化为Python字典
        # 补充可能缺失的默认字段（如升级后新增了配置项，旧文件可能缺字段）
        for key, value in DEFAULT_CONFIG.items():
            if key not in config:          # 如果某个默认键不在读取的配置中
                config[key] = value        # 用默认值补上
        return config                      # 返回完整的配置字典
    except (json.JSONDecodeError, FileNotFoundError):
        # JSON解析失败或文件被删除时，重建默认配置文件
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(config):
    """保存配置到文件"""
    # 以UTF-8编码写入，ensure_ascii=False使中文正常显示，indent=2美化缩进
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def get_api_url():
    """获取API地址，带默认值兜底"""
    # 读取配置，若api_url键不存在则使用默认地址
    return load_config().get("api_url", DEFAULT_CONFIG["api_url"])


def get_api_key():
    """获取API密钥，无默认值则返回空字符串"""
    return load_config().get("api_key", "")


def get_model():
    """获取模型名称，带默认值兜底"""
    return load_config().get("model", DEFAULT_CONFIG["model"])


def get_max_tokens():
    """获取最大token数，带默认值兜底"""
    return load_config().get("max_tokens", DEFAULT_CONFIG["max_tokens"])


def get_temperature():
    """获取生成温度，带默认值兜底"""
    return load_config().get("temperature", DEFAULT_CONFIG["temperature"])