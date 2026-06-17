"""
API调用处理模块
负责与大模型API通信，包含错误处理和重试逻辑
"""

import requests  # HTTP请求库，用于调用大模型API
import config    # 本地配置模块，读取用户的API设置
import prompt    # 提示词模块，获取系统提示词和构建用户消息


def call_api(full_code, excerpt_code, problem_description, progress_callback=None):
    """
    调用大模型API进行代码降AI率处理

    参数:
        full_code: 完整代码（用于提供上下文）
        excerpt_code: 节选代码（需要降AI率的部分）
        problem_description: 问题描述（用户说明代码需要解决什么问题）
        progress_callback: 进度回调函数，接收状态字符串（用于更新GUI状态栏）

    返回:
        (success: bool, result: str) 成功标志和结果内容
    """
    # 从配置文件中读取各项API设置
    api_url = config.get_api_url()        # API端点URL
    api_key = config.get_api_key()        # API密钥
    model = config.get_model()            # 模型名称
    max_tokens = config.get_max_tokens()  # 最大返回token数
    temperature = config.get_temperature()  # 生成温度

    # --- 验证配置 ---
    # 如果API Key为空，直接返回错误
    if not api_key.strip():
        return False, "❌ 请先在设置中配置 API Key"

    # 如果节选代码为空，直接返回错误（没有代码可处理）
    if not excerpt_code.strip():
        return False, "❌ 请输入需要降AI率的节选代码"

    # 构建HTTP请求头
    headers = {
        "Content-Type": "application/json",               # 请求体为JSON格式
        "Authorization": f"Bearer {api_key}",             # Bearer Token认证方式
    }

    # 构建API请求体（OpenAI Chat Completions 格式）
    payload = {
        "model": model,                                    # 指定使用的模型
        "messages": [                                      # 消息数组，包含系统消息和用户消息
            {"role": "system", "content": prompt.SYSTEM_PROMPT},  # 系统提示词，定义AI行为
            {
                "role": "user",                                    # 用户消息
                "content": prompt.build_user_prompt(               # 调用build_user_prompt构建完整用户消息
                    full_code or "（无完整代码上下文）",            # 完整代码，若为空则用占位文本
                    excerpt_code,                                   # 需要降AI率的节选代码
                    problem_description or "降低这段代码的AI检测率",  # 问题描述，若为空则用默认值
                ),
            },
        ],
        "max_tokens": max_tokens,    # 限制模型最大输出token数
        "temperature": temperature,  # 控制生成随机性，越高越随机
    }

    # 如果提供了进度回调，通知用户正在连接API
    if progress_callback:
        progress_callback("正在连接API...")

    try:
        # 发起POST请求，超时时间设为120秒（处理长段代码可能需要较长时间）
        response = requests.post(api_url, headers=headers, json=payload, timeout=120)

        # 请求成功（HTTP 200）
        if response.status_code == 200:
            result = response.json()                                 # 解析JSON响应
            choices = result.get("choices", [])                       # 获取choices数组
            if choices:                                               # choices不为空
                content = choices[0].get("message", {}).get("content", "")  # 提取message.content
                # 清理AI可能返回的markdown代码块标记（如 ```python ... ``` ）
                content = _clean_response(content)
                if progress_callback:
                    progress_callback("✅ 处理完成！")                # 通知UI处理完成
                return True, content                                   # 返回成功和清理后的代码
            else:
                # choices为空，API返回了异常数据
                return False, "❌ API返回数据异常：未找到choices字段"

        # API Key无效或未授权
        elif response.status_code == 401:
            return False, "❌ API Key无效或未授权，请检查设置中的API Key"

        # 请求频率过高被限流
        elif response.status_code == 429:
            return False, "❌ API请求过于频繁，请稍后重试"

        # API服务器内部错误
        elif response.status_code == 500:
            return False, "❌ API服务器内部错误，请稍后重试"

        # 其他非200状态码
        else:
            # 尝试从响应中提取错误信息，取不到就用原始响应文本
            error_msg = response.json().get("error", {}).get("message", response.text)
            return False, f"❌ API请求失败 (状态码 {response.status_code}): {error_msg}"

    # --- 异常处理 ---
    # 请求超时（120秒内未收到响应）
    except requests.exceptions.Timeout:
        return False, (
            "❌ 请求超时（120秒）\n\n"
            "可能原因：\n"
            "  1. 网络不稳定，API服务器响应过慢\n"
            "  2. 模型处理时间过长\n"
            "建议：检查网络状况，或换用更快的模型"
        )

    # 网络连接错误（DNS失败、连接拒绝、连接超时等）
    except requests.exceptions.ConnectionError as e:
        error_str = str(e).lower()  # 将错误信息转为小写便于匹配

        # DNS解析失败：域名拼错或该域名在国内被屏蔽
        if "getaddrinfo failed" in error_str or "name resolution" in error_str:
            return False, (
                "❌ DNS解析失败，无法找到API服务器\n\n"
                "可能原因：\n"
                "  1. API地址填写错误（如拼写错误）\n"
                "  2. 该域名在中国大陆被屏蔽（如 api.openai.com）\n"
                "  3. 网络DNS配置问题\n\n"
                "建议：\n"
                "  · 检查API地址是否正确\n"
                "  · 如果在国内，请使用国内可访问的API（如DeepSeek、通义千问等）\n"
                "  · 或使用代理/VPN后重试"
            )

        # 服务器主动拒绝连接：端口不对或服务未启动
        elif "connection refused" in error_str:
            return False, (
                "❌ 服务器拒绝连接\n\n"
                "可能原因：\n"
                "  1. API地址端口号有误\n"
                "  2. 服务器暂时不可用\n"
                "建议：检查API地址中的端口号是否正确"
            )

        # 连接建立超时：可能是GFW阻断或网络不通
        elif "timeout" in error_str or "timed out" in error_str:
            return False, (
                "❌ 连接超时，无法触达API服务器\n\n"
                "可能原因：\n"
                "  1. 该API地址在中国大陆不可用（GFW阻断）\n"
                "  2. 需要代理才能访问\n\n"
                "建议：\n"
                "  · 使用国内API（如 deepseek.com、dashscope.aliyuncs.com）\n"
                "  · 或配置代理后重试"
            )

        # 其他未知连接错误，显示详细信息
        else:
            return False, (
                f"❌ 无法连接到API服务器\n\n"
                f"尝试连接的地址：{api_url}\n"
                f"错误详情：{str(e)}\n\n"
                f"常见原因：\n"
                f"  1. 网络不通或被防火墙屏蔽\n"
                f"  2. API地址填写错误\n"
                f"  3. 需要配置代理\n\n"
                f"建议：先点击设置中的「测试连接」按钮验证API可达性"
            )

    # 其他requests库异常（如SSL证书错误）
    except requests.exceptions.RequestException as e:
        return False, f"❌ 网络请求异常\n\n错误详情：{str(e)}\n\n请检查网络连接和API设置"

    # 程序内部未知错误（兜底）
    except Exception as e:
        return False, f"❌ 程序内部错误：{str(e)}\n\n请截图此错误并联系开发者"


def _clean_response(content):
    """清理API返回内容中的markdown代码块标记"""
    content = content.strip()                      # 去除首尾空白字符

    # 如果内容以 ``` 开头（AI有时会用markdown代码块包裹返回的代码）
    if content.startswith("```"):
        lines = content.split("\n")                 # 按换行分割
        if len(lines) > 1:
            # 如果最后一行也是 ```（标准markdown格式）
            if lines[-1].strip() == "```":
                lines = lines[1:-1]                 # 去掉第一行和最后一行 ```
            else:
                lines = lines[1:]                   # 只去掉第一行 ```
        content = "\n".join(lines)                  # 重新拼接

    return content.strip()                          # 再次去除可能的首尾空白