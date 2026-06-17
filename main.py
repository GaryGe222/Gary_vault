"""
代码AI率降低工具 - 主程序
包含闪屏启动界面、主界面GUI、设置弹窗
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import config
import api_handler
import prompt
import requests


class SplashScreen:
    """启动闪屏界面"""

    def __init__(self, on_finish):
        self.root = tk.Tk()
        self.root.title("启动中...")
        self.root.overrideredirect(True)  # 无边框窗口

        # 窗口尺寸和居中
        width, height = 400, 260
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")

        # 设置窗口图标/颜色
        self.root.configure(bg="#1e1e2e")

        # 圆角边框模拟
        frame = tk.Frame(self.root, bg="#1e1e2e", highlightthickness=1,
                         highlightbackground="#444466")
        frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        # Logo图标
        logo_label = tk.Label(frame, text="🔧", font=("Segoe UI", 48),
                              bg="#1e1e2e", fg="#cba6f7")
        logo_label.pack(pady=(35, 10))

        # 标题
        title_label = tk.Label(frame, text="代码AI率降低工具",
                               font=("Microsoft YaHei UI", 18, "bold"),
                               bg="#1e1e2e", fg="#cdd6f4")
        title_label.pack()

        # 副标题
        sub_label = tk.Label(frame, text="Rewrite code to reduce AI detection",
                             font=("Segoe UI", 9),
                             bg="#1e1e2e", fg="#6c7086")
        sub_label.pack(pady=(5, 20))

        # 进度条
        self.progress = ttk.Progressbar(frame, mode="indeterminate", length=280)
        self.progress.pack()
        self.progress.start(15)

        # 启动文字
        self.status_label = tk.Label(frame, text="正在初始化...",
                                     font=("Microsoft YaHei UI", 9),
                                     bg="#1e1e2e", fg="#a6adc8")
        self.status_label.pack(pady=(10, 0))

        self.on_finish = on_finish
        self.root.after(1800, self._close)  # 1.8秒后关闭闪屏

    def _close(self):
        self.progress.stop()
        self.root.destroy()
        self.on_finish()

    def show(self):
        self.root.mainloop()


class SettingsDialog:
    """API设置弹窗（带预设和测试连接）"""

    # 国内可用的API预设
    PRESETS = {
        "（选择预设...）": {"url": "", "model": ""},
        "DeepSeek (国内可用)": {
            "url": "https://api.deepseek.com/v1/chat/completions",
            "model": "deepseek-chat",
        },
        "通义千问 - 阿里百炼 (国内可用)": {
            "url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            "model": "qwen-plus",
        },
        "智谱 GLM (国内可用)": {
            "url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            "model": "glm-4",
        },
        "Moonshot / Kimi (国内可用)": {
            "url": "https://api.moonshot.cn/v1/chat/completions",
            "model": "moonshot-v1-8k",
        },
        "OpenAI (需代理)": {
            "url": "https://api.openai.com/v1/chat/completions",
            "model": "gpt-3.5-turbo",
        },
        "自定义": {"url": "", "model": ""},
    }

    def __init__(self, parent):
        self.result = False
        dialog = tk.Toplevel(parent)
        dialog.title("⚙ API 设置")
        dialog.transient(parent)
        dialog.grab_set()
        dialog.configure(bg="#1e1e2e")

        # 窗口居中（加高以容纳 Max Tokens 控件）
        w, h = 560, 600
        sw = dialog.winfo_screenwidth()
        sh = dialog.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        dialog.geometry(f"{w}x{h}+{x}+{y}")
        dialog.resizable(False, False)

        cfg = config.load_config()

        # 标题
        tk.Label(dialog, text="API 配置", font=("Microsoft YaHei UI", 14, "bold"),
                 bg="#1e1e2e", fg="#cdd6f4").pack(pady=(15, 10))

        # 表单区域
        form_frame = tk.Frame(dialog, bg="#1e1e2e")
        form_frame.pack(fill=tk.BOTH, padx=25, expand=True)

        # ----- API预设快速选择 -----
        tk.Label(form_frame, text="🔽 快速选择 API 提供商:",
                 font=("Microsoft YaHei UI", 10, "bold"),
                 bg="#1e1e2e", fg="#f9e2af", anchor="w").pack(fill=tk.X)

        self.preset_var = tk.StringVar(value="（选择预设...）")
        preset_menu = ttk.Combobox(
            form_frame, textvariable=self.preset_var,
            values=list(self.PRESETS.keys()), state="readonly",
            font=("Microsoft YaHei UI", 9))
        preset_menu.pack(fill=tk.X, ipady=3, pady=(2, 8))
        preset_menu.bind("<<ComboboxSelected>>", self._on_preset_select)

        # ----- API地址 -----
        tk.Label(form_frame, text="API 地址:", font=("Microsoft YaHei UI", 10),
                 bg="#1e1e2e", fg="#cdd6f4", anchor="w").pack(fill=tk.X)
        self.api_url_var = tk.StringVar(value=cfg.get("api_url", ""))
        url_entry = tk.Entry(form_frame, textvariable=self.api_url_var,
                             font=("Consolas", 10), bg="#313244", fg="#cdd6f4",
                             insertbackground="#cdd6f4", relief=tk.FLAT, bd=0)
        url_entry.pack(fill=tk.X, ipady=5, pady=(2, 12))
        self._add_entry_border(url_entry, form_frame)

        # ----- API Key -----
        tk.Label(form_frame, text="API Key:", font=("Microsoft YaHei UI", 10),
                 bg="#1e1e2e", fg="#cdd6f4", anchor="w").pack(fill=tk.X)
        key_frame = tk.Frame(form_frame, bg="#1e1e2e")
        key_frame.pack(fill=tk.X, pady=(2, 12))
        self.api_key_var = tk.StringVar(value=cfg.get("api_key", ""))
        self.show_key = tk.BooleanVar(value=False)

        key_entry = tk.Entry(key_frame, textvariable=self.api_key_var,
                             font=("Consolas", 10), bg="#313244", fg="#cdd6f4",
                             insertbackground="#cdd6f4", relief=tk.FLAT, bd=0,
                             show="*")
        key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)
        self._add_entry_border(key_entry, key_frame)
        self.key_entry = key_entry

        def toggle_key_visibility():
            show = self.show_key.get()
            key_entry.configure(show="" if show else "*")

        eye_btn = tk.Checkbutton(key_frame, text="👁", variable=self.show_key,
                                 command=toggle_key_visibility,
                                 bg="#1e1e2e", fg="#cdd6f4",
                                 selectcolor="#1e1e2e", activebackground="#1e1e2e",
                                 activeforeground="#cba6f7")
        eye_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # ----- 模型名称 -----
        tk.Label(form_frame, text="模型名称:", font=("Microsoft YaHei UI", 10),
                 bg="#1e1e2e", fg="#cdd6f4", anchor="w").pack(fill=tk.X)
        self.model_var = tk.StringVar(value=cfg.get("model", "gpt-3.5-turbo"))
        model_entry = tk.Entry(form_frame, textvariable=self.model_var,
                               font=("Consolas", 10), bg="#313244", fg="#cdd6f4",
                               insertbackground="#cdd6f4", relief=tk.FLAT, bd=0)
        model_entry.pack(fill=tk.X, ipady=5, pady=(2, 12))
        self._add_entry_border(model_entry, form_frame)

        # ----- Max Tokens -----
        tk.Label(form_frame, text="Max Tokens (最大输出长度):",
                 font=("Microsoft YaHei UI", 10), bg="#1e1e2e", fg="#cdd6f4",
                 anchor="w").pack(fill=tk.X)
        self.max_tokens_var = tk.StringVar(
            value=str(cfg.get("max_tokens", 16384)))
        max_tokens_entry = tk.Entry(form_frame,
                                     textvariable=self.max_tokens_var,
                                     font=("Consolas", 10), bg="#313244",
                                     fg="#cdd6f4",
                                     insertbackground="#cdd6f4",
                                     relief=tk.FLAT, bd=0)
        max_tokens_entry.pack(fill=tk.X, ipady=5, pady=(2, 12))
        self._add_entry_border(max_tokens_entry, form_frame)

        # ----- Temperature -----
        temp_frame = tk.Frame(form_frame, bg="#1e1e2e")
        temp_frame.pack(fill=tk.X, pady=(0, 5))

        tk.Label(temp_frame, text="Temperature (创造性):",
                 font=("Microsoft YaHei UI", 10), bg="#1e1e2e", fg="#cdd6f4").pack(
            side=tk.LEFT)

        self.temp_var = tk.DoubleVar(value=cfg.get("temperature", 0.8))
        temp_scale = tk.Scale(temp_frame, from_=0, to=2, resolution=0.1,
                              orient=tk.HORIZONTAL, variable=self.temp_var,
                              bg="#313244", fg="#cdd6f4", troughcolor="#45475a",
                              highlightthickness=0, length=200, bd=0,
                              activebackground="#313244")
        temp_scale.pack(side=tk.RIGHT)
        tk.Label(temp_frame, text=f"{self.temp_var.get():.1f}",
                 font=("Consolas", 10), bg="#1e1e2e", fg="#a6adc8").pack(
            side=tk.RIGHT, padx=(0, 8))

        # ----- 连接状态标签 -----
        self.conn_status_var = tk.StringVar(value="")
        conn_label = tk.Label(form_frame, textvariable=self.conn_status_var,
                              font=("Microsoft YaHei UI", 9),
                              bg="#1e1e2e", fg="#a6adc8")
        conn_label.pack(pady=(2, 0))

        # ----- 按钮行1: 测试连接 -----
        test_btn_frame = tk.Frame(form_frame, bg="#1e1e2e")
        test_btn_frame.pack(pady=(8, 5))

        self.test_btn = tk.Button(test_btn_frame, text="🔗 测试连接",
                                  command=lambda: self._test_connection(dialog),
                                  font=("Microsoft YaHei UI", 10),
                                  bg="#89b4fa", fg="#1e1e2e",
                                  relief=tk.FLAT, bd=0, cursor="hand2",
                                  activebackground="#74c7ec",
                                  activeforeground="#1e1e2e",
                                  padx=20, pady=6)
        self.test_btn.pack()

        # ----- 按钮行2: 保存 & 取消 -----
        btn_frame = tk.Frame(form_frame, bg="#1e1e2e")
        btn_frame.pack(pady=(8, 10))

        def save():
            try:
                max_tokens_val = int(self.max_tokens_var.get().strip())
            except (ValueError, TypeError):
                max_tokens_val = 16384
            new_config = {
                "api_url": self.api_url_var.get().strip(),
                "api_key": self.api_key_var.get().strip(),
                "model": self.model_var.get().strip(),
                "temperature": self.temp_var.get(),
                "max_tokens": max_tokens_val,
            }
            config.save_config(new_config)
            dialog.destroy()

        tk.Button(btn_frame, text=" 保 存 ", command=save,
                  font=("Microsoft YaHei UI", 10, "bold"),
                  bg="#a6e3a1", fg="#1e1e2e", relief=tk.FLAT, bd=0,
                  activebackground="#94e2d5", cursor="hand2",
                  padx=30, pady=4).pack(side=tk.LEFT, padx=(0, 15))

        tk.Button(btn_frame, text=" 取 消 ", command=dialog.destroy,
                  font=("Microsoft YaHei UI", 10),
                  bg="#45475a", fg="#cdd6f4", relief=tk.FLAT, bd=0,
                  activebackground="#585b70", cursor="hand2",
                  padx=30, pady=4).pack(side=tk.LEFT)

    def _on_preset_select(self, event=None):
        """当用户选择API预设时自动填充地址和模型"""
        selected = self.preset_var.get()
        preset = self.PRESETS.get(selected, {})
        if preset.get("url"):
            self.api_url_var.set(preset["url"])
        if preset.get("model"):
            self.model_var.set(preset["model"])

    def _test_connection(self, dialog):
        """测试API连接是否可用"""
        api_url = self.api_url_var.get().strip()
        api_key = self.api_key_var.get().strip()

        if not api_url:
            self.conn_status_var.set("⚠ 请先填写 API 地址")
            return
        if not api_key:
            self.conn_status_var.set("⚠ 请先填写 API Key")
            return

        self.test_btn.configure(text="⏳ 测试中...", state=tk.DISABLED)
        self.conn_status_var.set("正在尝试连接到 API 服务器...")
        dialog.update()

        # 在后台线程执行
        import threading
        def do_test():
            try:
                resp = requests.post(
                    api_url,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                    json={
                        "model": self.model_var.get().strip() or "gpt-3.5-turbo",
                        "messages": [{"role": "user", "content": "ping"}],
                        "max_tokens": 5,
                    },
                    timeout=15,
                )
                if resp.status_code == 200:
                    dialog.after(0, lambda: self._on_test_result(
                        True, "✅ 连接成功！API 可正常访问"))
                elif resp.status_code == 401:
                    dialog.after(0, lambda: self._on_test_result(
                        False, "⚠ API Key 无效，请检查后重试"))
                elif resp.status_code == 403:
                    dialog.after(0, lambda: self._on_test_result(
                        False, "⚠ API 拒绝访问 (403)，请检查权限"))
                else:
                    dialog.after(0, lambda: self._on_test_result(
                        False, f"⚠ 服务器返回状态码 {resp.status_code}"))
            except Exception as e:
                dialog.after(0, lambda: self._on_test_result(
                    False, f"❌ 连接失败: {str(e)[:80]}"))

        threading.Thread(target=do_test, daemon=True).start()

    def _on_test_result(self, success, msg):
        self.test_btn.configure(text="🔗 测试连接", state=tk.NORMAL)
        self.conn_status_var.set(msg)

    def _add_entry_border(self, entry, parent):
        """给Entry添加底部彩色边框"""
        border = tk.Frame(parent, height=2, bg="#cba6f7")
        border.pack(fill=tk.X, after=entry)


class MainApp:
    """主界面应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🔧 AI降码工具")
        self.root.configure(bg="#1e1e2e")

        # 窗口尺寸
        w, h = 900, 780
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.minsize(700, 600)

        self._build_ui()

    def _build_ui(self):
        """构建主界面UI"""
        # 顶部标题栏
        title_frame = tk.Frame(self.root, bg="#181825")
        title_frame.pack(fill=tk.X)

        left_area = tk.Frame(title_frame, bg="#181825")
        left_area.pack(side=tk.LEFT, padx=15, pady=(10, 10))

        tk.Label(left_area, text="🔧", font=("Segoe UI", 20),
                 bg="#181825", fg="#cba6f7").pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(left_area, text="代码AI率降低工具",
                 font=("Microsoft YaHei UI", 14, "bold"),
                 bg="#181825", fg="#cdd6f4").pack(side=tk.LEFT)

        # 设置按钮
        settings_btn = tk.Button(title_frame, text=" ⚙ 设置 ",
                                 command=self._open_settings,
                                 font=("Microsoft YaHei UI", 9),
                                 bg="#313244", fg="#cdd6f4",
                                 relief=tk.FLAT, bd=0, cursor="hand2",
                                 activebackground="#45475a",
                                 activeforeground="#cba6f7",
                                 padx=12, pady=6)
        settings_btn.pack(side=tk.RIGHT, padx=15, pady=(10, 10))

        # 主内容区域
        content = tk.Frame(self.root, bg="#1e1e2e")
        content.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 10))

        # --- 输入框1: 完整代码 ---
        self._create_section(content, "完整代码（可选，留空则仅改写片段本身）", row=0,
                             height=8, is_output=False, var_name="full_code")

        # --- 输入框2: 节选代码 ---
        self._create_section(content, "节选代码（需要降AI率的部分）", row=1,
                             height=6, is_output=False, var_name="excerpt_code")

        # --- 输入框3: 问题描述 ---
        self._create_section(content, "需要解决的问题", row=2,
                             height=3, is_output=False, var_name="problem_desc")

        # --- 输出框: 降AI率后的代码 ---
        self._create_section(content, "降AI率后的节选代码（只读）", row=3,
                             height=7, is_output=True, var_name="output")

        # --- 操作按钮栏（四个框正下方，居中大按钮） ---
        action_frame = tk.Frame(self.root, bg="#1e1e2e")
        action_frame.pack(fill=tk.X, padx=15, pady=(8, 0))

        action_inner = tk.Frame(action_frame, bg="#1e1e2e")
        action_inner.pack()

        # 开始处理按钮 — 超大醒目
        self.process_btn = tk.Button(action_inner, text="▶  开 始 处 理  ",
                                     command=self._start_processing,
                                     font=("Microsoft YaHei UI", 14, "bold"),
                                     bg="#cba6f7", fg="#1e1e2e",
                                     relief=tk.FLAT, bd=0, cursor="hand2",
                                     activebackground="#b4befe",
                                     activeforeground="#1e1e2e",
                                     padx=40, pady=10)
        self.process_btn.pack(side=tk.LEFT, padx=(0, 15))

        # 复制按钮
        copy_btn = tk.Button(action_inner, text="📋 复制结果",
                             command=self._copy_output,
                             font=("Microsoft YaHei UI", 12),
                             bg="#45475a", fg="#cdd6f4",
                             relief=tk.FLAT, bd=0, cursor="hand2",
                             activebackground="#585b70",
                             activeforeground="#cba6f7",
                             padx=25, pady=10)
        copy_btn.pack(side=tk.LEFT)

        # --- 状态栏 ---
        status_frame = tk.Frame(self.root, bg="#1e1e2e")
        status_frame.pack(fill=tk.X, padx=15, pady=(6, 10))

        self.status_var = tk.StringVar(value="就绪 — 请点击「▶ 开始处理」按钮")
        status_label = tk.Label(status_frame, textvariable=self.status_var,
                                font=("Microsoft YaHei UI", 9),
                                bg="#1e1e2e", fg="#a6adc8")
        status_label.pack(side=tk.LEFT)

    def _create_section(self, parent, title, row, height, is_output, var_name):
        """创建一个带标题的文本框区域"""
        frame = tk.Frame(parent, bg="#1e1e2e")
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        # 标题
        header = tk.Frame(frame, bg="#1e1e2e")
        header.pack(fill=tk.X, pady=(0, 3))
        tk.Label(header, text=title, font=("Microsoft YaHei UI", 10, "bold"),
                 bg="#1e1e2e", fg="#cba6f7" if is_output else "#89b4fa").pack(
            side=tk.LEFT)

        # 行数标签（右侧）
        line_count_label = tk.Label(header, text="行数：0",
                                    font=("Consolas", 9),
                                    bg="#1e1e2e", fg="#a6adc8")
        line_count_label.pack(side=tk.RIGHT)

        # 文本框 + 滚动条
        text_frame = tk.Frame(frame, bg="#313244", highlightthickness=1,
                              highlightbackground="#45475a")
        text_frame.pack(fill=tk.BOTH, expand=True)

        text_widget = tk.Text(text_frame, wrap=tk.NONE,
                              font=("Cascadia Code", 11),
                              bg="#313244", fg="#cdd6f4",
                              insertbackground="#cba6f7",
                              relief=tk.FLAT, bd=0,
                              padx=10, pady=8,
                              undo=True)
        if is_output:
            text_widget.configure(state=tk.DISABLED)

        # 滚动条
        v_scrollbar = tk.Scrollbar(text_frame, orient=tk.VERTICAL,
                                   command=text_widget.yview, bg="#45475a")
        h_scrollbar = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL,
                                   command=text_widget.xview, bg="#45475a")
        text_widget.configure(yscrollcommand=v_scrollbar.set,
                              xscrollcommand=h_scrollbar.set)

        text_widget.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)

        # 预设高度
        text_widget.configure(height=height,
                              font=("Cascadia Code", 11))

        # 存储引用
        setattr(self, f"{var_name}_widget", text_widget)
        setattr(self, f"{var_name}_line_label", line_count_label)

        # 绑定键盘事件，实时更新行数
        if not is_output:
            text_widget.bind("<KeyRelease>", self._update_all_line_counts)

    def _update_all_line_counts(self, event=None):
        """实时更新所有输入框的行数标签"""
        for var_name, label_attr in [("full_code", "full_code_line_label"),
                                      ("excerpt_code", "excerpt_code_line_label")]:
            try:
                widget = getattr(self, f"{var_name}_widget", None)
                label = getattr(self, label_attr, None)
                if widget and label:
                    text = widget.get("1.0", tk.END).rstrip("\n")
                    lines = len(text.splitlines()) if text else 0
                    label.configure(text=f"行数：{lines}")
            except Exception:
                pass  # 忽略控件未就绪的情况

    def _open_settings(self):
        """打开设置对话框"""
        SettingsDialog(self.root)
        self._update_status("设置已保存")

    def _start_processing(self):
        """开始处理代码"""
        full_code = self.full_code_widget.get("1.0", tk.END).strip()
        excerpt_code = self.excerpt_code_widget.get("1.0", tk.END).strip()
        problem_desc = self.problem_desc_widget.get("1.0", tk.END).strip()

        if not excerpt_code:
            messagebox.showwarning("输入为空", "请输入需要降AI率的节选代码")
            return

        # 场景A检测：完整文件重写时给出确认提示
        is_full_file = (excerpt_code == full_code)
        if is_full_file:
            total_lines = len(excerpt_code.splitlines())
            total_chars = len(excerpt_code)
            estimated_code_tokens = total_chars // 3  # 代码粗略估算
            sys_prompt_tokens = getattr(prompt, "SYSTEM_PROMPT_TOKEN_ESTIMATE", 3000)
            max_tokens = config.get_max_tokens()
            total_expected = estimated_code_tokens + sys_prompt_tokens + max_tokens

            # 常见模型的上下文上限（单位：tokens）
            known_limits = [
                ("DeepSeek", 65536),
                ("Qwen-Max / Qwen-Plus", 32768),
                ("GLM-4", 131072),
                ("GPT-3.5-Turbo", 16385),
                ("GPT-4o", 131072),
            ]
            current_model = config.get_model().lower()
            model_limit = None
            for name, limit in known_limits:
                if name.lower() in current_model:
                    model_limit = limit
                    break
            # 未识别模型时给一个安全上限
            if model_limit is None:
                model_limit = 32768

            # 判定风险等级
            if total_expected > model_limit:
                risk_icon = "🚫"
                risk_text = (
                    f"⚠ 预计总量 {total_expected} tokens 已超出模型上限 {model_limit} tokens！\n"
                    f"→ 建议：方式1) 将节选代码拆分成几段分别处理\n"
                    f"→ 建议：方式2) 在设置中降低 Max Tokens（当前 {max_tokens}）"
                )
            elif total_expected > model_limit * 0.85:
                risk_icon = "⚠"
                risk_text = (
                    f"⚠ 接近模型上限（预计 {total_expected} / {model_limit} tokens）\n"
                    f"→ 可继续运行，但若输出被截断请降低 Max Tokens"
                )
            else:
                risk_icon = "✅"
                risk_text = "预计总量在安全范围，可以放心运行"

            msg = (
                f"检测到「完整文件重写」模式\n\n"
                f"📄 文件大小：约 {total_lines} 行 / 估 {estimated_code_tokens} tokens\n"
                f"📐 系统提示词：约 {sys_prompt_tokens} tokens\n"
                f"📤 输出上限 (Max Tokens)：{max_tokens} tokens\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📊 合计预估：约 {total_expected} / {model_limit} tokens\n"
                f"🤖 识别模型：{current_model or '未知'}\n"
                f"{risk_icon} {risk_text}\n\n"
                f"是否继续？"
            )
            if not messagebox.askyesno("完整文件重写确认", msg):
                return

        # 禁用按钮，显示加载状态
        self.process_btn.configure(text="⏳ 处理中...", state=tk.DISABLED)
        self._update_status("正在调用AI模型处理...")
        self._show_progress_indicator()

        # 在新线程中调用API
        thread = threading.Thread(target=self._do_api_call,
                                  args=(full_code, excerpt_code, problem_desc),
                                  daemon=True)
        thread.start()

    def _do_api_call(self, full_code, excerpt_code, problem_desc):
        """在后台线程中调用API"""
        def progress_cb(msg):
            self.root.after(0, lambda: self._update_status(msg))

        success, result = api_handler.call_api(
            full_code, excerpt_code, problem_desc, progress_cb)

        # 回到主线程更新UI
        self.root.after(0, lambda: self._on_result(success, result))

    def _on_result(self, success, result):
        """处理API返回结果"""
        self.process_btn.configure(text="▶ 开始处理", state=tk.NORMAL)

        # 更新输出框
        output_widget = self.output_widget
        output_widget.configure(state=tk.NORMAL)
        output_widget.delete("1.0", tk.END)
        output_widget.insert("1.0", result)
        output_widget.configure(state=tk.DISABLED)

        if success:
            lines = len(result.splitlines())
            original_lines = len(self.excerpt_code_widget.get(
                "1.0", tk.END).strip().splitlines())
            self._update_status(
                f"✅ 处理完成 | 输出 {lines} 行 (原 {original_lines} 行)")
            # 更新输出框行数标签
            if hasattr(self, "output_line_label"):
                self.output_line_label.configure(text=f"行数：{lines}")
        else:
            self._update_status(f"❌ {result}")

    def _copy_output(self):
        """复制输出内容到剪贴板"""
        output = self.output_widget.get("1.0", tk.END).strip()
        if output and not output.startswith("❌"):
            self.root.clipboard_clear()
            self.root.clipboard_append(output)
            self._update_status("📋 已复制到剪贴板")
        else:
            self._update_status("⚠ 没有可复制的结果")

    def _update_status(self, msg):
        """更新状态栏"""
        self.status_var.set(msg)

    def _show_progress_indicator(self):
        """在状态栏显示处理中的动画"""
        pass  # 状态栏已通过 progress_cb 更新

    def run(self):
        """启动主应用"""
        self.root.mainloop()


def main():
    """程序入口：先显示闪屏，再进入主界面"""
    def start_main():
        app = MainApp()
        app.run()

    splash = SplashScreen(on_finish=start_main)
    splash.show()


if __name__ == "__main__":
    main()