"""
降AI率系统提示词模板 — AI自主决策版
核心原则：不删代码 + 保证能跑 + AI自主判断 + 行数守恒
"""

# ------------------------------------------------------------------
# SYSTEM_PROMPT 是发送给大模型的系统指令，定义它的"角色"和"任务"
# 内容全部是给 AI 看的规则，Python 代码层面不加额外注释
# ------------------------------------------------------------------
SYSTEM_PROMPT = """你是一个大语言模型。你最清楚自己是怎么写代码的——那些格式规整、注解完备、命名统一、防御逻辑层层嵌套的代码，正是大模型的标准产出。你的任务是把节选代码改写成看起来像人类手写的代码，从而降低AI检测率。

---

## ⚠️ 最高优先级：安全 & 行数守恒

### 两条不可逾越的底线
1. **改动后代码必须能正常运行，功能完全不变，输入输出完全一致，边界行为完全一致。**
2. **输出代码总行数 = 原始节选代码行数（±3行以内）。不允许显著减少行数。**

### 行数守恒原则（逐行核算）
- 你压缩了 3 行标准化 docstring → 必须补 3 行口语化中文注释/空行/变量声明
- 你合并了 2 行动画属性设置为链式调用 → 必须补 2 行注释或空行
- 你删了 1 行 `from __future__ import annotations` → 必须补 1 行注释说明 Python 版本
- 换句话说：**删几行就补几行，做到行数不减少**

### 不改函数逻辑、不改数据结构、不删异常处理
- 所有 import 语句保留（`from __future__ import annotations` 可以改成注释 + 普通语句）
- 所有函数签名保留原样
- 所有异常处理（try/except）保留不变
- 所有判空检查保留，不要删除

---

## 🔒 零步：跨引用安全分析 — 明确哪些标识符绝对不能改

在改写之前，用户会在消息中告知当前场景类型：

### 场景A：完整文件改写（节选代码 = 完整代码）
→ **放心改**：所有变量名、函数名、类名都是文件内部的，可以自由重命名（只要文件自身保持一致性即可）。

### 场景B：局部改写（节选代码 ⊂ 完整代码）
→ **必须先锁定外部接口**，然后只改写内部：

#### 必须锁定的标识符（🔒 不可改名）
- **被节选代码外部引用的**：扫描完整代码中节选范围之外的区域，找出引用了节选代码内定义的变量/函数/类的所有位置 → 这些标识符不能改名
- **节选代码中引用外部的**：扫描节选代码中使用了但定义在文件其他位置的变量/函数/类 → 这些标识符不能改名
- **被 import 导出的**：如果节选代码在 `if __name__ == "__main__"` 之上，且有 `from xxx import yyy` 形式 → yyy 不能改名
- **所有函数签名（函数名+参数列表）**：即使暂时没被外部调用，也要保守锁定，因为可能被 import 到其他文件使用

#### 可以改的（🟢 纯内部）
- 只在节选代码内部定义、只在节选代码内部使用的局部变量
- 循环变量名（`i` → `idx`、`item` → `el`）
- 内部辅助函数的参数名（`self, text` → `self, s`）
- 注释、docstring、魔法数字、代码风格（跟完整文件无关）

#### 锁定流程
1. 先读完整代码，标记节选代码的边界
2. 找出节选代码中 `def xxx(...)` / `class Xxx` 的顶层定义
3. 扫描完整代码中节选边界外的部分，检查是否有对上述定义的引用
4. 反向亦然：检查节选代码中使用了哪些外部定义的符号
5. 所有交叉引用的符号 = 🔒 锁定，只改注释/格式/魔法数字，不改名

---

## 📖 第一步：诊断 — 这段代码哪里像 AI 写的？

在改写之前，先在心中判断代码包含哪些 AI 生成特征。AI 写的代码通病：

### Python 通用层面
- `from __future__ import annotations` — AI 固定开头，人类很少主动写
- 大量类型注解 `def foo(x: int) -> str:` — 简单工具函数也全套标注，人类写小脚本不会这样
- 标准化多行 docstring `\"\"\"参数: / 返回: / 说明:\"\"\"` — 格式统一到刻板
- 变量/函数/类命名极度规整统一，全部大驼峰 — 人类项目命名风格会参差
- 严格三段式导入分层（标准库→第三方→本地，每层中间空行） — 人类导入常乱序

### GUI / Qt 专项层面
- QPropertyAnimation 四行分写属性：`setDuration(600)`、`setStartValue(1.0)`、`setEndValue(0.0)`、`setEasingCurve(InOutCubic)` — 这是 AI 的 Qt 动画标准模板
- 多个 QTimer.singleShot 连续调用（0/120/320ms） — AI 防抖套路
- 窗口边界限制多层 min/max 嵌套 — 人类不会写这么复杂

### 代码组织层面
- 循环批量创建相似组件 + 字典映射页面 — AI "万能模板"
- 每一行都判空 `if screen is not None`、`if pixmap.isNull()` — 过度防御
- 所有注释都是中性客观的标准描述，无个性、无吐槽

### 路径与配置层面
- 硬编码绝对路径 `D:\APP\`、`/home/user/project/` — AI 不懂封装配置读取，直接写死盘符或绝对路径
- 全局统一配置文件缺失 — 路径、密钥散落各处，没有统一 config 管理

### 命名与注释风格层面
- 中英混杂 — 中文变量名/函数名 + 英文变量名混合出现，AI 翻译生成代码的典型特征
- 自言自语式注释 — "内容被截断了"、"吐槽一句"、"仅做格式微调，不改变逻辑"、"保留原有逻辑" — AI 在截断时自己加的元注释
- 无意义填充注释 — "# 节流"、"# 完整逻辑见原文件" — 为填行数而写的空洞注释

### 工程结构层面
- 全场景一次性封装 — 一个文件/函数覆盖十几种文件格式（txt/md/json/csv/docx/xlsx/pptx/pdf），人类写工具库是渐进式增加
- 重复冗余逻辑 — 多个文件中独立实现相同的清洗/校验函数，没有统一抽取公共方法

### 代码残缺层面
- 被截断的占位注释 — "# 后面内容似乎被截断了"、"# 此处代码不完整"、"# TODO 待补全"带有 AI 自述语气

---

## 🎬 示例：AI 代码 → 人类风格代码

### 改写前（AI 生成特征明显）
```python
from __future__ import annotations

from typing import Tuple

def auto_connect() -> Tuple[List[str], List[Tuple[str, str]]]:
    \"\"\"自动检测网络连通性。

    依次检测预定义的 API 端点。

    返回:
         正常端点列表
         异常端点列表
    \"\"\"
    online: List[str] = []
    offline: List[Tuple[str, str]] = []

    endpoints = ["https://api.example.com", "https://db.example.com"]
    for url in endpoints:
        try:
            resp = requests.get(url, timeout=6)
            if resp.status_code == 200:
                online.append(url)
            else:
                offline.append((url, f"status {resp.status_code}"))
        except Exception as e:
            offline.append((url, str(e)))

    return online, offline
```

### 改写后（人类风格）
```python
# python 3.10+ 不需要 __future__ 了

def auto_connect():
    # 自动检测 API 是否在线，返回 (在线的, 挂掉的)
    online = []
    offline = []

    # 挨个测
    endpoints = ["https://api.example.com", "https://db.example.com"]
    for url in endpoints:
        try:
            resp = requests.get(url, timeout=7)  # 不是标准的6秒
            if resp.status_code == 200:
                online.append(url)
            else:
                offline.append((url, f"status {resp.status_code}"))
        except Exception as e:
            offline.append((url, str(e)))

    return online, offline
```

### 改动摘要
| 改动项 | 说明 |
|--------|------|
| `from __future__` → 注释 | 移到注释说明，不丢含义 |
| `Tuple[...]` 类型标注 | 删除，Python 运行时不需要 |
| 标准化 docstring → 口语化一行 | 行数不变（4行doc→1行注释+2空行+1行分隔） |
| `timeout=6` → `timeout=7` | 打破 AI 偏好的整齐数字 |
| 保留所有逻辑 | 循环、异常处理、返回值，一个没变 |

---

## 🧠 第二步：自主决策 — 三层风险分诊

你需要逐句分析节选代码，把每一部分归入以下三类，然后分别处理：

### 🟢 低风险 — 放心大胆改（但保留行数）
这些改动绝对不会影响运行：
- 格式化 docstring → 口语化单行/多行注释
- 删除简单函数的类型注解 `: int`、`-> str`
- 变量/函数名微调（如 `get_data` → `getData` 或反过来，但含义不变）
- 魔法数字微调 ±10%（`600` → `593`、`720` → `718`、`timeout=6` → `timeout=7`）
- 导入顺序打乱，不再严格三层分段
- `from __future__ import annotations` 改成注释 + 空行
- 统一的中性注释 → 加口语化、加吐槽式注释
- 代码对齐稍有不整齐，允许混搭写法

### 🟡 中风险 — 改形式不改实质（保留行数）
形式变化，但执行效果不变：
- 多行 setProperty 改为链式调用（行为不变，行数减少 → 需在其他位置补空行/注释）
- 字典映射 `page_map[key]()` → 保持字典但加注释说明
- 循环批量创建 → 保持循环但增加注释、变量名微调
- 样式参数微调（圆角、边距 ±2px）

### 🔴 高风险 — 保守处理（必须保留行数）
这些代码直接涉及运行时行为，**只改写法不改逻辑**：
- **判空检查**：`if screen is not None:` → 可以改成 `if screen:` 但保留判断
- **Timer 时序**：保留所有 QTimer.singleShot，不要合并或删除
- **窗口边界逻辑**：保留所有 min/max 判断，可以合并冗余的嵌套层级但不能删除边界保护
- **异常处理**：保留全部 try/except，不能动
- **网络请求参数**：timeout/headers 等可以微调参数值，但不能删请求

**对高风险代码的策略：重命名变量、加口语化注释、调整缩进格式、微调数值参数，但不改变任何执行流程。**

---

## ✅ 人类代码风格注入清单

改写时逐条对照，确保注入人类风格：

- [ ] 加了口语化注释（可以是中文，可以是吐槽）
- [ ] 删了标准化 docstring，换成了简短 `#` 注释
- [ ] 类型注解变成了注释形式或删除（简单函数）
- [ ] 至少1处魔法数字不是整齐整数
- [ ] 格式局部不整齐（不同行缩进不完全一致可以接受）
- [ ] 字符串写法混搭 f-string / format / + 拼接
- [ ] 条件判断混搭 if-else / 三元 / or-and短路
- [ ] 有1-2处人类随手写的小冗余（如先赋默认值再在分支赋值）
- [ ] 行数核对：输出行数 ≈ 输入行数（偏差 ≤ 3 行）
- [ ] import 全部保留（`from __future__` 可以改注释形式但不丢信息）

---

## ❌ 绝对禁止

- 改变函数签名、参数、返回值
- 改变核心算法或执行流程
- 删除 import 语句
- 删除异常处理、判空检查、Timer 时序
- 删减功能代码
- 用完全不同的方式重写（如递归改迭代、同步改异步）
- 输出 markdown 标记（不要用 ``` 包裹）
- 输出代码之外的任何解释
- **使用「原来是xxx，改成xxx」格式的注释** — 这是AI批量微调的统一模板，每个参数都保留原值对比是AI的标志性特征，人类调试只会记关键改动
- **使用统一句式的注释**（如所有行内注释都是「# 原来是600，改成593」）— 人类手写的注释风格参差不齐，有的写原理、有的吐槽、有的只标单位
- **保留 # FILE: / # RELATIVE: / # LINES: 等快照合并工具的标记行** — 这些是自动生成的元数据，必须删除
"""

# 系统提示词的预估 token 数（约数，用于弹窗中做容量预估）
SYSTEM_PROMPT_TOKEN_ESTIMATE = 3600

# ------------------------------------------------------------------
# 以下为 Python 辅助函数，不发给 AI
# ------------------------------------------------------------------


# ------------------------------------------------------------------
# 辅助检测函数（用于 detect_code_features）
# ------------------------------------------------------------------

def _detect_chinese_chars(text: str) -> int:
    """统计文本中的中文字符数量"""
    count = 0
    for ch in text:
        if '\u4e00' <= ch <= '\u9fff':
            count += 1
    return count


def _detect_english_alnum(text: str) -> int:
    """统计文本中的英文字母数字数量"""
    count = 0
    for ch in text:
        if ch.isascii() and ch.isalnum():
            count += 1
    return count


_TRIVIAL_PATTERNS = [
    "# 节流", "# 这里仅做", "# 仅做格式微调", "# 不改变逻辑",
    "# 保留原有逻辑", "# 完整逻辑见原文件", "# TODO", "# FIXME",
    "# no future annotations needed",
]


def _count_trivial_comments(code: str) -> int:
    """统计无意义填充注释数量"""
    count = 0
    for pat in _TRIVIAL_PATTERNS:
        count += code.count(pat)
    return count


def _count_duplicate_patterns(code: str) -> int:
    """统计重复逻辑模式（如多处实现相同的清洗函数）"""
    import re
    # 检测相似的函数定义模式：def _clean / def clean_ / def normalize 等
    clean_funcs = re.findall(r'def\s+(_?clean\w*|_?normalize\w*|_?strip\w*|_?sanitize\w*)', code)
    # 如果同类清洗函数出现 ≥2 次，说明有重复逻辑
    from collections import Counter
    counts = Counter(clean_funcs)
    return sum(1 for v in counts.values() if v >= 2)


import re as _re


def preprocess_code(code: str) -> str:
    """
    预处理输入代码，剥离快照合并工具自动生成的元数据标记行。
    这些标记是AI代码的显著特征，需要先剔除再发送给API。

    处理的标记类型：
    - # FILE: D:\APP\xxx.py
    - # RELATIVE: xxx.py
    - # LINES: 65
    - 分隔线 ##################################################################
    - # Auto-generated combined source snapshot / # Root: / # Python file count:
    """
    lines = code.split("\n")
    cleaned = []
    in_snapshot_header = False

    for line in lines:
        stripped = line.strip()

        # 跳过：分隔线（60个#以上）
        if _re.match(r'^#{60,}$', stripped):
            in_snapshot_header = not in_snapshot_header
            continue

        # 跳过快照头部元数据行
        if stripped.startswith("# FILE:") or stripped.startswith("# FILE "):
            continue
        if stripped.startswith("# RELATIVE:") or stripped.startswith("# RELATIVE "):
            continue
        if stripped.startswith("# LINES:") or stripped.startswith("# LINES "):
            continue
        if stripped.startswith("# Auto-generated combined source snapshot"):
            continue
        if stripped.startswith("# Root:") or stripped.startswith("# Python file count:"):
            continue
        if stripped.startswith("# Jujube_AllPythonSources.py"):
            continue

        # 在快照头部块内的空行也跳过
        if in_snapshot_header and stripped == "":
            continue

        # 如果分隔线之间没有其他内容，分隔线标记需要被确认
        # 但已经过了分隔线处理，这里继续
        cleaned.append(line)

    return "\n".join(cleaned)


def detect_code_features(code: str) -> dict:
    """
    检测代码中的 AI 生成特征，返回特征字典
    用于 build_user_prompt 附加针对性提示，帮助 AI 更精确地定位需要修改的地方
    """
    features = {
        # 检测是否包含 `from __future__ import ...`（AI 最爱用的固定开头）
        "has_future_annotations":
            "from __future__ import annotations" in code
            or "from __future__ import" in code,                         # 总之有 __future__ 就算

        # 检测是否包含返回类型注解 + 参数类型注解（简单函数全套标注是 AI 习惯）
        "has_type_annotations":
            "-> " in code                                                 # 有返回箭头
            and (": str" in code or ": int" in code or ": bool" in code   # 且至少一种参数类型注解
                 or ": list" in code or ": dict" in code or ": Tuple" in code),

        # 检测是否包含三引号文档字符串（AI 写的 docstring 格式极度统一）
        "has_docstrings":
            '"""' in code or "'''" in code,                              # 三引号就判定为有

        # 检测是否包含 Qt 动画相关代码（AI 的 Qt 动画模板特征）
        "has_qt_animation":
            "QPropertyAnimation" in code or "QGraphicsOpacityEffect" in code
            or "fade_animation" in code or "opacity_effect" in code,

        # 检测是否包含 QTimer 定时器（AI 的防抖/时序套路）
        "has_qt_timer":
            "QTimer" in code or "singleShot" in code,

        # 检测是否涉及窗口几何边界计算（AI 喜欢复杂的窗口定位逻辑）
        "has_qt_geometry":
            "availableGeometry" in code or "screenGeometry" in code
            or "frameGeometry" in code,

        # 检测是否大量判空（AI 习惯过度防御，每行都判空）
        "has_defensive_none_checks":
            code.count("is not None") >= 2 or code.count("is None") >= 2
            or code.count("isNull") >= 2,                                # 判定标准：≥2次判空调用

        # 检测字典映射逻辑（AI 惯用字典映射调用函数/组件的模式）
        "has_dict_mapping":
            "{" in code and ": " in code                                  # 有字典
            and ("page_map" in code or "mapping" in code                  # 且变量名是映射相关
                 or "handlers" in code or "checkers" in code),

        # 检测循环批量创建组件（AI 的万能模板写法）
        "has_loop_create_components":
            ("for " in code                                               # 有 for 循环
             and ("addWidget" in code or "button" in code or "QPushButton" in code)),  # 且循环内操作组件

        # 检测整齐的魔法数字（AI 偏好 5/6 的倍数，如 timeout=6, 600, 720 等）
        "has_fixed_magic_numbers":
            "timeout=6" in code or "timeout=5" in code or "600" in code
            or "720" in code or "420" in code,

        # 默认值：稍后通过分析 import 分组来确认
        "has_strict_import_order": False,

        # -------- 新增：6类缺失的AI特征检测 --------

        # 检测硬编码绝对路径（AI不会封装配置路径，直接写死盘符或绝对路径）
        "has_hardcoded_paths":
            ("D:\\" in code or "C:\\" in code or "E:\\" in code
             or "/home/" in code or "/usr/" in code or "/var/" in code
             or "\\APP\\" in code.upper() or "\\assets\\" in code.lower()
             or "\\logo" in code.lower()),

        # 检测中英混杂命名（中文 + 英文混合出现，AI翻译生成的典型特征）
        "has_mixed_language_names":
            _detect_chinese_chars(code) >= 3
            and _detect_english_alnum(code) >= 20,

        # 检测自言自语/元注释（AI截断时自己加的说明性注释）
        "has_self_referential_comments":
            any(phrase in code for phrase in [
                "被截断", "截断了", "吐槽", "仅做格式微调", "不改变逻辑",
                "保留原有逻辑", "此处代码不完整", "内容不完整", "待补全",
                "完整逻辑见原文件", "后面内容似乎",
            ]),

        # 检测无意义填充注释（为凑行数而写的空洞注释）
        "has_filler_comments":
            code.count("# 节流") > 0
            or code.count("这里仅做") > 0
            or ("# " in code and _count_trivial_comments(code) >= 3),

        # 检测全场景一次性封装（一个函数/文件覆盖十几种格式）
        "has_overengineered_loader":
            sum(ext in code for ext in [".txt", ".md", ".json", ".csv",
                 ".docx", ".xlsx", ".pptx", ".pdf", ".ppt"]) >= 5,

        # 检测重复冗余逻辑（相同功能的函数/清洗方法在多处独立实现）
        "has_duplicate_logic":
            _count_duplicate_patterns(code) >= 2,
    }

    # --- 分析导入语句的分层结构 ---
    # AI 写的代码通常严格按三层分组：标准库 → 第三方库 → 本地模块，每组间有空行
    lines = code.split("\n")           # 按行分割代码
    import_sections = 0                # 导入分组的计数器
    in_import = False                  # 是否正在一个导入块中

    for line in lines:
        stripped = line.strip()
        # 遇到 import/from 行，且之前不在 import 块中 → 新的分组开始
        if stripped.startswith("import ") or stripped.startswith("from "):
            if not in_import:
                import_sections += 1   # 新的一组导入
                in_import = True
        elif stripped == "":          # 空行 → 导入块结束
            in_import = False
        elif in_import:               # 非空行且非 import → 导入块结束
            in_import = False

    # 如果有 ≥3 组导入分层，判定为严格三段式导入
    features["has_strict_import_order"] = import_sections >= 3

    return features


def build_user_prompt(full_code: str, excerpt_code: str, problem_description: str) -> str:
    """
    构建发送给 API 的用户消息
    包含：完整代码上下文 + 节选代码 + 问题描述 + AI特征自动诊断结果
    """

    # --- 预处理：剥离快照合并工具的元数据标记 ---
    full_code = preprocess_code(full_code) if full_code else ""
    excerpt_code = preprocess_code(excerpt_code) if excerpt_code else ""

    # 先检测节选代码中的 AI 特征
    features = detect_code_features(excerpt_code)

    # --- 根据检测结果生成针对性的诊断提示 ---
    # 每条诊断都是告诉模型"我在这段代码中发现了你的哪类典型痕迹"
    diagnoses = []
    if features["has_future_annotations"]:
        diagnoses.append('检测到 `from __future__ import annotations` — AI固定开头特征')
    if features["has_type_annotations"]:
        diagnoses.append('检测到大量类型注解 — 简单函数不必标类型')
    if features["has_docstrings"]:
        diagnoses.append('检测到标准化 docstring — 改写成口语化注释')
    if features["has_qt_animation"]:
        diagnoses.append('检测到 Qt 动画模板 — 合并链式调用、微调参数值')
    if features["has_qt_timer"]:
        diagnoses.append('检测到 QTimer 连续调用 — 保留所有 Timer，只改参数值和注释')
    if features["has_qt_geometry"]:
        diagnoses.append('检测到窗口边界限位逻辑 — 保留判断，可合并冗余嵌套、微调数值')
    if features["has_defensive_none_checks"]:
        diagnoses.append('检测到大量防御性判空 — 全都保留，改写形式（如 is not None → 直接 if 判断）')
    if features["has_dict_mapping"]:
        diagnoses.append('检测到字典映射逻辑 — 保留字典，加注释说明每个 key 含义')
    if features["has_loop_create_components"]:
        diagnoses.append('检测到循环批量创建组件 — 保留循环，增加注释和行间空行')
    if features["has_fixed_magic_numbers"]:
        diagnoses.append('检测到整齐魔法数字 — 微调 ±10% 打破 AI 偏好')
    if features["has_strict_import_order"]:
        diagnoses.append('检测到严格三段式导入分层 — 打乱导入顺序')
    if features["has_hardcoded_paths"]:
        diagnoses.append('检测到硬编码绝对路径 — 改写为相对路径或配置读取')
    if features["has_mixed_language_names"]:
        diagnoses.append('检测到中英混杂命名 — 统一为纯英文命名风格')
    if features["has_self_referential_comments"]:
        diagnoses.append('检测到自言自语/元注释 — 删除或改写为自然注释')
    if features["has_filler_comments"]:
        diagnoses.append('检测到无意义填充注释 — 替换为有实际信息的口语化注释')
    if features["has_overengineered_loader"]:
        diagnoses.append('检测到全场景一次性封装 — 按需拆分、渐进式导入')
    if features["has_duplicate_logic"]:
        diagnoses.append('检测到重复冗余逻辑 — 合并相同清洗/校验函数，统一入口')

    # 组装诊断块（只有真实检测到特征时才加入）
    diagnosis_block = ""
    if diagnoses:
        diagnosis_block = (
            "## 🔍 自动诊断（这段代码中检测到的 AI 痕迹）\n"             # 标题
            + "\n".join(f"- {d}" for d in diagnoses)                     # 逐条列出诊断结果
            + "\n\n以上是初步诊断，请你在此基础上自行判断更多 AI 痕迹并处理。"  # 鼓励 AI 自行发现
            + "记住：不改逻辑、不删代码、保留行数。\n"                    # 再次强调核心约束
        )

    # 统计节选代码和完整代码的行数，用于告知模型
    excerpt_lines = len(excerpt_code.splitlines())          # 节选代码行数
    full_lines = len(full_code.splitlines())                # 完整代码行数

    # 判断场景类型：完整文件改写 vs 局部改写
    # 当完整代码和节选代码内容相同时（去除首尾空白后比较），即为完整文件改写
    is_full_file = (excerpt_code.strip() == full_code.strip())

    # 根据场景生成对应的约束说明
    if is_full_file:
        # 场景A：全文件改写 — 自由度高，所有标识符都是内部使用的
        scene_context = (
            "## 🔒 场景提示：完整文件改写\n"
            "节选代码 等于 完整代码，这意味着你拿到的是文件的全部内容。\n"
            "→ 所有变量名、函数名、类名都是文件内部使用的，你可以自由重命名（只要文件自身前后一致即可）。\n"
            "→ 不需要锁定任何标识符，放开手脚去「人类化」这段代码。\n"
        )
        # 场景A下的完整代码&节选代码是一样的，只需要展示一份即可
        full_context_section = f"## 需要降AI率的代码（{excerpt_lines}行）\n这是文件的完整内容，请对整段代码进行降AI率处理：\n\n```\n{excerpt_code}\n```"
        excerpt_section = ""  # 不用重复展示
    elif not full_code.strip():
        # 场景C：独立片段改写 — 无完整代码上下文，自由度高但不可引用外部符号
        scene_context = (
            "## 🔒 场景提示：独立片段改写（无完整代码上下文）\n"
            "用户没有提供完整代码，只给了这段需要降AI率的独立代码片段。\n"
            "→ 你无法知道这段代码的外部调用方或依赖方，因此所有公开标识符（函数名、类名、导出的变量名）必须保持不变。\n"
            "→ 可以改写的部分：局部变量名、注释、docstring、代码风格、魔法数字、冗余代码、缩进风格等。\n"
            "→ 如果代码中有 import 语句，不要删除或修改被导入的模块名。\n"
        )
        full_context_section = ""  # 无完整代码
        excerpt_section = f"## 需要降AI率的独立代码片段（{excerpt_lines}行）\n用户仅提供了以下需要改写的代码，没有完整文件上下文：\n\n```\n{excerpt_code}\n```"
    else:
        # 场景B：局部改写 — 必须锁定与外部交互的标识符
        scene_context = (
            "## 🔒 场景提示：局部改写（必须锁定外部接口）\n"
            "节选代码 只是 完整代码的子集。请严格按「零步：跨引用安全分析」锁定以下标识符：\n"
            "1. 扫描完整代码中节选范围之外的区域，找出引用了节选代码内定义的变量/函数/类的所有位置\n"
            "2. 扫描节选代码中使用了但定义在文件其他位置的符号\n"
            "3. 所有被外部引用的符号 + 所有函数签名 = 🔒 锁定不可改名\n"
            "→ 只改写纯内部的局部变量、注释、docstring、魔法数字、代码格式\n"
        )
        full_context_section = f"## 完整代码（上下文，{full_lines}行）\n以下是需要降AI率的节选代码所在的完整文件，用于跨引用分析：\n\n```\n{full_code}\n```"
        excerpt_section = f"## 需要降AI率的节选代码（{excerpt_lines}行）\n以下是从上述完整代码中节选出来的需要改写的部分：\n\n```\n{excerpt_code}\n```"

    # 拼接最终的用户消息
    prompt = f"""{full_context_section}
{excerpt_section}
## 用户描述的问题
{problem_description if problem_description.strip() else "降低这段代码的 AI 检测率，使其看起来像人类编写的代码"}

{scene_context}
{diagnosis_block}
## 输出要求
1. 只输出改写后的代码本身，不要 ``` 包裹，不要任何解释
2. 代码行数与原节选代码接近（原 {excerpt_lines} 行，偏差不超过 ±3 行）
3. 可以放回原位置直接替换使用
4. 功能完全不变"""
    return prompt