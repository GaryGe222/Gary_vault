# 🔧 AI降码工具 — AI Code De-Detector

> 调用大模型 API，把 AI 生成的代码改写成人类书写风格，从而降低 AI 检测率。

---

## ✨ 功能特性

### 🖥 4 框简洁界面
| 输入框 | 说明 |
|--------|------|
| **完整代码** | 可选，提供上下文供跨引用分析 |
| **节选代码** | 必填，需要降 AI 率的目标代码 |
| **问题描述** | 说明代码要解决什么问题 |
| **输出框** | 只读，展示降 AI 率后的改写结果 |

### ⚙ API 配置
- **启动闪屏** + 暗色主题 GUI
- 一键选择预设 API：**DeepSeek** / **通义千问（阿里百炼）** / **智谱GLM** / **Moonshot Kimi** / **OpenAI**
- 自定义任意 OpenAI 兼容接口
- 一键测试连接
- Temperature、Max Tokens 可视化配置

### 🧠 智能改写引擎
- **17 类 AI 痕迹自动检测**（`from __future__`、标准化 docstring、魔法数字、中英混杂命名、硬编码路径……）
- **零步安全分析**：自动判断完整文件 / 局部改写 / 独立片段三种场景，锁定外部接口不可改名
- **三层风险分诊**：🟢低风险放心改 / 🟡中风险改形式 / 🔴高风险保守处理
- **行数守恒**：输出行数 ≈ 输入行数（偏差 ≤ 3 行）
- **禁止 AI 模板化注释**（如 `# 原来是600，改成593`、统一句式注释）
- **快照合并工具元数据自动剥离**（`# FILE:` / `# RELATIVE:` / `# LINES:` 等标记行）
- Token 容量预估，超出模型上限时弹窗警告

---

## 📦 安装 & 运行

### 方式一：直接运行 exe（Windows）

下载 `dist/AI降码工具.exe`，双击即开，无需安装 Python。

### 方式二：Python 源码运行

```bash
# 1. 安装依赖
pip install requests

# 2. 运行
python main.py
```

> 要求 Python 3.8+，`tkinter` 为 Python 自带，无需额外安装。

---

## 🛠 打包为 exe

```bash
pip install pyinstaller requests
pyinstaller --onefile --windowed --name "AI降码工具" main.py
```

生成的 exe 在 `dist/` 目录下。

---

## ⚙ API 配置

软件内置了以下国内可用的 API 预设（均兼容 OpenAI Chat Completions 格式）：

| 提供商 | API 地址 | 模型 |
|--------|---------|------|
| DeepSeek（推荐） | `https://api.deepseek.com/v1/chat/completions` | `deepseek-chat` |
| 通义千问·阿里百炼 | `https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions` | `qwen-plus` |
| 智谱GLM | `https://open.bigmodel.cn/api/paas/v4/chat/completions` | `glm-4` |
| Moonshot / Kimi | `https://api.moonshot.cn/v1/chat/completions` | `moonshot-v1-8k` |
| OpenAI | `https://api.openai.com/v1/chat/completions` | `gpt-3.5-turbo` |

> 也支持任何 OpenAI 兼容的自定义 API 端点。

### 获取 API Key

| 平台 | 注册地址 |
|------|---------|
| DeepSeek | https://platform.deepseek.com |
| 阿里百炼 | https://bailian.console.aliyun.com |
| 智谱AI | https://open.bigmodel.cn |
| Moonshot | https://platform.moonshot.cn |
| OpenAI | https://platform.openai.com |

注册后在对应平台创建 API Key，填入软件的「⚙ 设置」→「API Key」即可使用。

---

## 🧠 工作原理

```
用户输入代码
    │
    ├─ preprocess_code() ── 剥离快照合并工具元数据
    │
    ├─ detect_code_features() ── 自动诊断 17 类 AI 痕迹
    │
    ├─ build_user_prompt() ── 拼接系统提示词 + 代码 + 诊断 + 风险分诊指令
    │
    ├─ 发送到 LLM API ── 模型按指令改写
    │
    └─ 清洗输出 ── 去除 markdown 包裹，展示纯代码
```

### 改写策略（注入人类风格）

| 改写维度 | 方法 |
|---------|------|
| 注释 | 标准化 docstring → 口语化单行/吐槽注释 |
| 类型注解 | 简单函数删除 `: int` / `-> str` |
| 魔法数字 | 微调 ±10%（`timeout=6` → `timeout=7`） |
| 导入 | 打乱严格三段式分层 |
| 命名 | 局部变量改名，打破统一命名风格 |
| 格式 | 允许局部不对齐，混搭字符串写法 |
| 代码结构 | 合并链式调用，保留核心逻辑不变 |

---

## 🗂 项目结构

```
ai-code-tool/
├── main.py            # 主程序入口 + GUI（闪屏、主界面、设置弹窗）
├── api_handler.py     # API 调用（请求发送、错误分类、结果清洗）
├── prompt.py          # 提示词引擎（系统提示词、特征检测、用户消息拼接、输入预处理）
├── config.py          # 配置管理（JSON 读取/写入，支持 exe 和开发模式）
├── config.json        # 用户配置（自动生成）
├── AI降码工具.spec     # PyInstaller 打包规格文件
├── README.md          # 本文件
└── dist/
    └── AI降码工具.exe  # 打包好的 Windows 可执行文件
```

---

## 🔒 许可

MIT License
