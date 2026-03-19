#!/usr/bin/env python3
"""文科论文生成系统 - 图形界面

使用 tkinter 构建的简单 GUI，方便配置和运行文科论文生成流程。
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import yaml
import os
import sys
from pathlib import Path
from datetime import datetime
import threading


class LiberalArtsGUI:
    """文科论文生成系统图形界面"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("文科论文生成系统")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.configure('Title.TLabel', font=('微软雅黑', 16, 'bold'))
        self.style.configure('Subtitle.TLabel', font=('微软雅黑', 12))
        self.style.configure('Status.TLabel', font=('微软雅黑', 10))
        
        # 配置文件路径
        self.config_path = Path("config.liberal_arts.yaml")
        
        # 创建主布局
        self.create_main_layout()
        
        # 加载默认配置
        self.load_default_config()
        
        # 运行状态
        self.is_running = False
        
    def create_main_layout(self):
        """创建主界面布局"""
        # 标题
        title_frame = ttk.Frame(self.root, padding="10")
        title_frame.pack(fill=tk.X)
        
        ttk.Label(
            title_frame, 
            text="文科论文生成系统", 
            style='Title.TLabel'
        ).pack()
        
        ttk.Label(
            title_frame, 
            text="基于 ResearchClaw 改造的人文社科论文自动生成工具",
            style='Subtitle.TLabel'
        ).pack()
        
        # 创建标签页
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 基本信息页
        self.basic_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.basic_frame, text="基本信息")
        
        # LLM配置页
        self.llm_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.llm_frame, text="LLM配置")
        
        # 高级配置页
        self.advanced_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.advanced_frame, text="高级配置")
        
        # 运行页
        self.run_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.run_frame, text="运行")
        
        # 初始化各页面
        self.init_basic_frame()
        self.init_llm_frame()
        self.init_advanced_frame()
        self.init_run_frame()
        
        # 底部按钮栏
        button_frame = ttk.Frame(self.root, padding="10")
        button_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        ttk.Button(
            button_frame, 
            text="加载配置", 
            command=self.load_config
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame, 
            text="保存配置", 
            command=self.save_config
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame, 
            text="重置默认", 
            command=self.reset_default
        ).pack(side=tk.LEFT, padx=5)
        
        self.status_label = ttk.Label(
            button_frame, 
            text="就绪",
            style='Status.TLabel'
        )
        self.status_label.pack(side=tk.RIGHT, padx=5)
        
    def init_basic_frame(self):
        """初始化基本信息页面"""
        # 项目信息
        project_frame = ttk.LabelFrame(
            self.basic_frame, 
            text="项目信息", 
            padding="10"
        )
        project_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 项目名称
        ttk.Label(project_frame, text="项目名称:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.project_name = ttk.Entry(project_frame, width=50)
        self.project_name.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.project_name.insert(0, "我的文科论文")
        
        # 项目模式
        ttk.Label(project_frame, text="项目模式:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.project_mode = ttk.Combobox(
            project_frame, 
            values=["docs-first", "semi-auto", "full-auto"],
            width=20,
            state="readonly"
        )
        self.project_mode.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.project_mode.set("semi-auto")
        
        # 研究信息
        research_frame = ttk.LabelFrame(
            self.basic_frame, 
            text="研究信息", 
            padding="10"
        )
        research_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 研究主题
        ttk.Label(research_frame, text="研究主题:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.research_topic = ttk.Entry(research_frame, width=70)
        self.research_topic.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.research_topic.insert(0, "数字时代下的传统文化传承与创新研究")
        
        # 研究领域
        ttk.Label(research_frame, text="研究领域:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.research_field = ttk.Combobox(
            research_frame,
            values=[
                "literature - 文学",
                "history - 历史学",
                "philosophy - 哲学",
                "sociology - 社会学",
                "political_science - 政治学",
                "economics - 经济学",
                "law - 法学",
                "education - 教育学",
                "psychology - 心理学",
                "anthropology - 人类学",
                "communication - 传播学",
                "archaeology - 考古学",
                "linguistics - 语言学",
                "arts - 艺术学",
                "interdisciplinary - 跨学科"
            ],
            width=30,
            state="readonly"
        )
        self.research_field.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.research_field.set("sociology - 社会学")
        
        # 论文类型
        ttk.Label(research_frame, text="论文类型:").grid(
            row=2, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.paper_type = ttk.Combobox(
            research_frame,
            values=[
                "bachelor - 学士论文",
                "master - 硕士论文",
                "doctor - 博士论文",
                "journal - 期刊论文",
                "conference - 会议论文"
            ],
            width=20,
            state="readonly"
        )
        self.paper_type.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        self.paper_type.set("master - 硕士论文")
        
        # 研究方向
        ttk.Label(research_frame, text="研究方向:").grid(
            row=3, column=0, sticky=tk.NW, padx=5, pady=5
        )
        self.research_domains = tk.Text(research_frame, width=50, height=3)
        self.research_domains.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        self.research_domains.insert("1.0", "数字社会学\n文化传承\n创新研究")
        
        # 论文设置
        paper_frame = ttk.LabelFrame(
            self.basic_frame, 
            text="论文设置", 
            padding="10"
        )
        paper_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 目标字数
        ttk.Label(paper_frame, text="目标字数:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.target_length = ttk.Spinbox(
            paper_frame, 
            from_=5000, 
            to=100000, 
            increment=1000,
            width=10
        )
        self.target_length.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.target_length.set(30000)
        
        # 参考文献数量
        ttk.Label(paper_frame, text="参考文献:").grid(
            row=0, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.min_refs = ttk.Spinbox(
            paper_frame, 
            from_=10, 
            to=200, 
            increment=5,
            width=8
        )
        self.min_refs.grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        self.min_refs.set(30)
        
        ttk.Label(paper_frame, text="-").grid(row=0, column=4, sticky=tk.W)
        
        self.max_refs = ttk.Spinbox(
            paper_frame, 
            from_=10, 
            to=200, 
            increment=5,
            width=8
        )
        self.max_refs.grid(row=0, column=5, sticky=tk.W, padx=5, pady=5)
        self.max_refs.set(80)
        
    def init_llm_frame(self):
        """初始化LLM配置页面"""
        # LLM基本配置
        llm_basic_frame = ttk.LabelFrame(
            self.llm_frame, 
            text="LLM基本配置", 
            padding="10"
        )
        llm_basic_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 提供商
        ttk.Label(llm_basic_frame, text="提供商:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.llm_provider = ttk.Combobox(
            llm_basic_frame,
            values=[
                "openai-compatible",
                "openai",
                "openrouter",
                "deepseek",
                "acp"
            ],
            width=20,
            state="readonly"
        )
        self.llm_provider.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_provider.set("openai-compatible")
        
        # 基础URL
        ttk.Label(llm_basic_frame, text="基础 URL:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.llm_base_url = ttk.Entry(llm_basic_frame, width=60)
        self.llm_base_url.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_base_url.insert(0, "https://api.openai.com/v1")
        
        # API密钥
        ttk.Label(llm_basic_frame, text="API密钥:").grid(
            row=2, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.llm_api_key = ttk.Entry(llm_basic_frame, width=60, show="*")
        self.llm_api_key.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 显示/隐藏密码按钮
        self.show_key_var = tk.BooleanVar()
        ttk.Checkbutton(
            llm_basic_frame, 
            text="显示密钥",
            variable=self.show_key_var,
            command=self.toggle_key_visibility
        ).grid(row=2, column=2, sticky=tk.W, padx=5)
        
        # 模型配置
        model_frame = ttk.LabelFrame(
            self.llm_frame, 
            text="模型配置", 
            padding="10"
        )
        model_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 主模型
        ttk.Label(model_frame, text="主模型:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.llm_primary_model = ttk.Entry(model_frame, width=40)
        self.llm_primary_model.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_primary_model.insert(0, "gpt-4")
        
        # 备用模型
        ttk.Label(model_frame, text="备用模型:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.llm_fallback_models = ttk.Entry(model_frame, width=60)
        self.llm_fallback_models.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_fallback_models.insert(0, "gpt-3.5-turbo")
        
        # 测试连接按钮
        ttk.Button(
            self.llm_frame,
            text="测试LLM连接",
            command=self.test_llm_connection
        ).pack(pady=10)
        
    def init_advanced_frame(self):
        """初始化高级配置页面"""
        # 写作配置
        writing_frame = ttk.LabelFrame(
            self.advanced_frame, 
            text="写作配置", 
            padding="10"
        )
        writing_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 写作风格
        ttk.Label(writing_frame, text="写作风格:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.writing_style = ttk.Combobox(
            writing_frame,
            values=["academic", "formal", "narrative"],
            width=15,
            state="readonly"
        )
        self.writing_style.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.writing_style.set("academic")
        
        # 引用格式
        ttk.Label(writing_frame, text="引用格式:").grid(
            row=0, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.citation_format = ttk.Combobox(
            writing_frame,
            values=["gb7714", "apa", "mla", "chicago"],
            width=15,
            state="readonly"
        )
        self.citation_format.grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        self.citation_format.set("gb7714")
        
        # 摘要字数
        ttk.Label(writing_frame, text="摘要字数:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.abstract_length = ttk.Spinbox(
            writing_frame, 
            from_=200, 
            to=1000, 
            increment=50,
            width=10
        )
        self.abstract_length.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.abstract_length.set(400)
        
        # 关键词数量
        ttk.Label(writing_frame, text="关键词数量:").grid(
            row=1, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.keywords_count = ttk.Spinbox(
            writing_frame, 
            from_=3, 
            to=10, 
            increment=1,
            width=10
        )
        self.keywords_count.grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)
        self.keywords_count.set(5)
        
        # 导出配置
        export_frame = ttk.LabelFrame(
            self.advanced_frame, 
            text="导出配置", 
            padding="10"
        )
        export_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 导出格式
        ttk.Label(export_frame, text="导出格式:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.export_docx = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            export_frame, 
            text="Word (.docx)",
            variable=self.export_docx
        ).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        self.export_pdf = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            export_frame, 
            text="PDF",
            variable=self.export_pdf
        ).grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        
        # 包含内容
        self.include_cover = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            export_frame, 
            text="包含封面",
            variable=self.include_cover
        ).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        
        self.include_toc = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            export_frame, 
            text="包含目录",
            variable=self.include_toc
        ).grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        
        self.include_abstract_en = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            export_frame, 
            text="包含英文摘要",
            variable=self.include_abstract_en
        ).grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)
        
        # 运行时配置
        runtime_frame = ttk.LabelFrame(
            self.advanced_frame, 
            text="运行时配置", 
            padding="10"
        )
        runtime_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 重试次数
        ttk.Label(runtime_frame, text="失败重试次数:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.retry_limit = ttk.Spinbox(
            runtime_frame, 
            from_=0, 
            to=10, 
            increment=1,
            width=10
        )
        self.retry_limit.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.retry_limit.set(3)
        
        # 审核超时
        ttk.Label(runtime_frame, text="审核超时(小时):").grid(
            row=0, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.approval_timeout = ttk.Spinbox(
            runtime_frame, 
            from_=1, 
            to=72, 
            increment=1,
            width=10
        )
        self.approval_timeout.grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        self.approval_timeout.set(24)
        
        # 最小年份
        ttk.Label(runtime_frame, text="文献最小年份:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.min_year = ttk.Spinbox(
            runtime_frame, 
            from_=1900, 
            to=2026, 
            increment=1,
            width=10
        )
        self.min_year.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.min_year.set(2019)
        
        # 回滚次数
        ttk.Label(runtime_frame, text="研究决策回滚次数:").grid(
            row=1, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.max_pivots = ttk.Spinbox(
            runtime_frame, 
            from_=0, 
            to=5, 
            increment=1,
            width=10
        )
        self.max_pivots.grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)
        self.max_pivots.set(2)
        
    def init_run_frame(self):
        """初始化运行页面"""
        # 运行配置
        run_config_frame = ttk.LabelFrame(
            self.run_frame, 
            text="运行配置", 
            padding="10"
        )
        run_config_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 起始阶段
        ttk.Label(run_config_frame, text="起始阶段:").grid(
            row=0, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.start_stage = ttk.Combobox(
            run_config_frame,
            values=[f"{i} - {self.get_stage_name(i)}" for i in range(1, 13)],
            width=30,
            state="readonly"
        )
        self.start_stage.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.start_stage.set("1 - 选题初始化")
        
        # 结束阶段
        ttk.Label(run_config_frame, text="结束阶段:").grid(
            row=0, column=2, sticky=tk.W, padx=5, pady=5
        )
        self.end_stage = ttk.Combobox(
            run_config_frame,
            values=["运行到结束"] + [f"{i} - {self.get_stage_name(i)}" for i in range(1, 13)],
            width=30,
            state="readonly"
        )
        self.end_stage.grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        self.end_stage.set("运行到结束")
        
        # 输出目录
        ttk.Label(run_config_frame, text="输出目录:").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.output_dir = ttk.Entry(run_config_frame, width=50)
        self.output_dir.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=5, pady=5)
        self.output_dir.insert(0, "./runs")
        
        ttk.Button(
            run_config_frame,
            text="浏览",
            command=self.browse_output_dir
        ).grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)
        
        # 本地论文目录
        ttk.Label(run_config_frame, text="本地论文目录:").grid(
            row=2, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.paper_dir = ttk.Entry(run_config_frame, width=50)
        self.paper_dir.grid(row=2, column=1, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        ttk.Button(
            run_config_frame,
            text="浏览",
            command=self.browse_paper_dir
        ).grid(row=2, column=3, sticky=tk.W, padx=5, pady=5)
        
        ttk.Button(
            run_config_frame,
            text="导出",
            command=self.export_paper
        ).grid(row=1, column=4, sticky=tk.W, padx=5, pady=5)
        
        # 运行选项
        options_frame = ttk.LabelFrame(
            self.run_frame, 
            text="运行选项", 
            padding="10"
        )
        options_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.dry_run = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="干运行模式（不调用LLM，生成模板内容）",
            variable=self.dry_run
        ).pack(anchor=tk.W, padx=5, pady=2)
        
        self.auto_approve = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="自动批准审核阶段",
            variable=self.auto_approve
        ).pack(anchor=tk.W, padx=5, pady=2)
        
        self.resume = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="从上次检查点恢复",
            variable=self.resume
        ).pack(anchor=tk.W, padx=5, pady=2)
        
        # 运行按钮
        button_frame = ttk.Frame(self.run_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.run_button = ttk.Button(
            button_frame,
            text="开始运行",
            command=self.start_run,
            width=20
        )
        self.run_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="停止",
            command=self.stop_run,
            width=15
        ).pack(side=tk.LEFT, padx=5)
        
        # 日志输出
        log_frame = ttk.LabelFrame(
            self.run_frame, 
            text="运行日志", 
            padding="10"
        )
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=('Consolas', 10)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
    def get_stage_name(self, stage_num):
        """获取阶段名称"""
        stage_names = {
            1: "选题初始化",
            2: "问题分解",
            3: "文献处理",
            4: "文献综合",
            5: "论点生成",
            6: "研究决策",
            7: "论文大纲",
            8: "论文初稿",
            9: "同行评议",
            10: "论文修改",
            11: "质量检查",
            12: "成果输出"
        }
        return stage_names.get(stage_num, f"阶段{stage_num}")
        
    def toggle_key_visibility(self):
        """切换API密钥显示/隐藏"""
        if self.show_key_var.get():
            self.llm_api_key.config(show="")
        else:
            self.llm_api_key.config(show="*")
            
    def browse_output_dir(self):
        """浏览输出目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.output_dir.delete(0, tk.END)
            self.output_dir.insert(0, directory)
            
    def browse_paper_dir(self):
        """浏览本地论文目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.paper_dir.delete(0, tk.END)
            self.paper_dir.insert(0, directory)
            
    def test_llm_connection(self):
        """测试LLM连接"""
        messagebox.showinfo("测试", "LLM连接测试功能待实现\n请确保API配置正确")
        
    def load_default_config(self):
        """加载默认配置"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                # 加载项目配置
                if 'project' in config:
                    self.project_name.delete(0, tk.END)
                    self.project_name.insert(0, config['project'].get('name', ''))
                    self.project_mode.set(config['project'].get('mode', 'semi-auto'))
                
                # 加载研究配置
                if 'research' in config:
                    research = config['research']
                    self.research_topic.delete(0, tk.END)
                    self.research_topic.insert(0, research.get('topic', ''))
                    
                    field = research.get('field', 'sociology')
                    self.research_field.set(f"{field} - {self.get_field_name(field)}")
                    
                    paper_type = research.get('paper_type', 'master')
                    self.paper_type.set(f"{paper_type} - {self.get_paper_type_name(paper_type)}")
                    
                    domains = research.get('domains', [])
                    self.research_domains.delete("1.0", tk.END)
                    self.research_domains.insert("1.0", "\n".join(domains))
                    
                    self.target_length.set(research.get('target_length', 30000))
                    self.min_refs.set(research.get('min_references', 30))
                    self.max_refs.set(research.get('max_references', 80))
                
                # 加载运行时配置
                if 'runtime' in config:
                    runtime = config['runtime']
                    self.retry_limit.set(runtime.get('retry_limit', 3))
                    self.approval_timeout.set(runtime.get('approval_timeout_hours', 24))
                    self.max_pivots.set(runtime.get('max_pivots', 2))
                    self.min_year.set(runtime.get('min_year', 2019))
                
                # 加载LLM配置
                if 'llm' in config:
                    llm = config['llm']
                    self.llm_provider.set(llm.get('provider', 'openai-compatible'))
                    self.llm_base_url.delete(0, tk.END)
                    self.llm_base_url.insert(0, llm.get('base_url', ''))
                    self.llm_api_key.delete(0, tk.END)
                    self.llm_api_key.insert(0, llm.get('api_key', ''))
                    self.llm_primary_model.delete(0, tk.END)
                    self.llm_primary_model.insert(0, llm.get('primary_model', ''))
                
                self.status_label.config(text=f"已加载默认配置: {self.config_path}")
            except Exception as e:
                self.status_label.config(text=f"加载默认配置失败: {e}")
            
    def load_config(self):
        """从文件加载配置"""
        file_path = filedialog.askopenfilename(
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")]
        )
        if not file_path:
            return
            
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                
            # 加载项目配置
            if 'project' in config:
                self.project_name.delete(0, tk.END)
                self.project_name.insert(0, config['project'].get('name', ''))
                self.project_mode.set(config['project'].get('mode', 'semi-auto'))
                
            # 加载研究配置
            if 'research' in config:
                research = config['research']
                self.research_topic.delete(0, tk.END)
                self.research_topic.insert(0, research.get('topic', ''))
                
                field = research.get('field', 'sociology')
                self.research_field.set(f"{field} - {self.get_field_name(field)}")
                
                paper_type = research.get('paper_type', 'master')
                self.paper_type.set(f"{paper_type} - {self.get_paper_type_name(paper_type)}")
                
                domains = research.get('domains', [])
                self.research_domains.delete("1.0", tk.END)
                self.research_domains.insert("1.0", "\n".join(domains))
                
                self.target_length.set(research.get('target_length', 30000))
                self.min_refs.set(research.get('min_references', 30))
                self.max_refs.set(research.get('max_references', 80))
            
            # 加载运行时配置
            if 'runtime' in config:
                runtime = config['runtime']
                self.retry_limit.set(runtime.get('retry_limit', 3))
                self.approval_timeout.set(runtime.get('approval_timeout_hours', 24))
                self.max_pivots.set(runtime.get('max_pivots', 2))
                self.min_year.set(runtime.get('min_year', 2019))
                
            # 加载LLM配置
            if 'llm' in config:
                llm = config['llm']
                self.llm_provider.set(llm.get('provider', 'openai-compatible'))
                self.llm_base_url.delete(0, tk.END)
                self.llm_base_url.insert(0, llm.get('base_url', ''))
                self.llm_api_key.delete(0, tk.END)
                self.llm_api_key.insert(0, llm.get('api_key', ''))
                self.llm_primary_model.delete(0, tk.END)
                self.llm_primary_model.insert(0, llm.get('primary_model', ''))
                
            self.status_label.config(text=f"已加载配置: {file_path}")
            messagebox.showinfo("成功", "配置加载成功！")
            
        except Exception as e:
            messagebox.showerror("错误", f"加载配置失败: {e}")
            
    def save_config(self):
        """保存配置到文件"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")],
            initialfile="config.liberal_arts.yaml"
        )
        if not file_path:
            return
            
        try:
            config = self.build_config()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
                
            self.status_label.config(text=f"已保存配置: {file_path}")
            messagebox.showinfo("成功", "配置保存成功！")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {e}")
            
    def build_config(self):
        """构建配置字典"""
        # 提取字段值
        field_value = self.research_field.get().split(" - ")[0]
        paper_type_value = self.paper_type.get().split(" - ")[0]
        
        # 提取研究方向
        domains_text = self.research_domains.get("1.0", tk.END).strip()
        domains = [d.strip() for d in domains_text.split("\n") if d.strip()]
        
        # 构建导出格式列表
        formats = []
        if self.export_docx.get():
            formats.append("docx")
        if self.export_pdf.get():
            formats.append("pdf")
            
        config = {
            "project": {
                "name": self.project_name.get(),
                "mode": self.project_mode.get()
            },
            "research": {
                "topic": self.research_topic.get(),
                "field": field_value,
                "paper_type": paper_type_value,
                "language": "zh",
                "domains": domains,
                "target_length": int(self.target_length.get()),
                "min_references": int(self.min_refs.get()),
                "max_references": int(self.max_refs.get())
            },
            "runtime": {
                "timezone": "Asia/Shanghai",
                "retry_limit": int(self.retry_limit.get()),
                "approval_timeout_hours": int(self.approval_timeout.get()),
                "max_pivots": int(self.max_pivots.get()),
                "min_year": int(self.min_year.get()),
                "save_intermediate": True
            },
            "notifications": {
                "channel": "console",
                "on_stage_complete": True,
                "on_stage_fail": True,
                "on_gate_required": True
            },
            "knowledge_base": {
                "backend": "markdown",
                "root": "./kb"
            },
            "llm": {
                "provider": self.llm_provider.get(),
                "base_url": self.llm_base_url.get(),
                "api_key": self.llm_api_key.get(),
                "primary_model": self.llm_primary_model.get(),
                "fallback_models": [m.strip() for m in self.llm_fallback_models.get().split(",") if m.strip()]
            },
            "security": {
                "hitl_required_stages": [3, 11],
                "allow_export_without_approval": False,
                "redact_sensitive_logs": True
            },
            "writing": {
                "style": self.writing_style.get(),
                "citation_format": self.citation_format.get(),
                "abstract_length": int(self.abstract_length.get()),
                "keywords_count": int(self.keywords_count.get()),
                "enable_auto_polish": True
            },
            "export": {
                "formats": formats,
                "template": "default",
                "include_cover": self.include_cover.get(),
                "include_toc": self.include_toc.get(),
                "include_abstract_en": self.include_abstract_en.get()
            },
            "prompts": {
                "custom_file": "",
                "language": "zh"
            }
        }
        
        return config
        
    def reset_default(self):
        """重置为默认配置"""
        if messagebox.askyesno("确认", "确定要重置为默认配置吗？"):
            self.project_name.delete(0, tk.END)
            self.project_name.insert(0, "我的文科论文")
            self.project_mode.set("semi-auto")
            
            self.research_topic.delete(0, tk.END)
            self.research_topic.insert(0, "数字时代下的传统文化传承与创新研究")
            self.research_field.set("sociology - 社会学")
            self.paper_type.set("master - 硕士论文")
            
            self.target_length.set(30000)
            self.min_refs.set(30)
            self.max_refs.set(80)
            
            self.retry_limit.set(3)
            self.approval_timeout.set(24)
            self.max_pivots.set(2)
            self.min_year.set(2019)
            
            self.llm_provider.set("openai-compatible")
            self.llm_base_url.delete(0, tk.END)
            self.llm_base_url.insert(0, "https://api.openai.com/v1")
            
            self.status_label.config(text="已重置为默认配置")
            
    def get_field_name(self, field_code):
        """获取领域中文名"""
        field_names = {
            "literature": "文学",
            "history": "历史学",
            "philosophy": "哲学",
            "sociology": "社会学",
            "political_science": "政治学",
            "economics": "经济学",
            "law": "法学",
            "education": "教育学",
            "psychology": "心理学",
            "anthropology": "人类学",
            "communication": "传播学",
            "archaeology": "考古学",
            "linguistics": "语言学",
            "arts": "艺术学",
            "interdisciplinary": "跨学科"
        }
        return field_names.get(field_code, field_code)
        
    def get_paper_type_name(self, paper_type_code):
        """获取论文类型中文名"""
        type_names = {
            "bachelor": "学士论文",
            "master": "硕士论文",
            "doctor": "博士论文",
            "journal": "期刊论文",
            "conference": "会议论文"
        }
        return type_names.get(paper_type_code, paper_type_code)
        
    def start_run(self):
        """开始运行"""
        if self.is_running:
            messagebox.showwarning("警告", "任务正在运行中！")
            return
            
        # 验证必填项
        if not self.research_topic.get().strip():
            messagebox.showerror("错误", "请填写研究主题！")
            return
            
        if not self.dry_run.get() and not self.llm_api_key.get().strip():
            messagebox.showerror("错误", "请输入API密钥，或选择干运行模式！")
            return
            
        # 检查是否指定了本地论文目录
        paper_dir = self.paper_dir.get().strip()
        run_mode = "手动执行" if paper_dir else "自动执行"
        
        # 清空日志
        self.log_text.delete("1.0", tk.END)
        self.log("=" * 60)
        self.log("文科论文生成系统")
        self.log("=" * 60)
        self.log(f"研究主题: {self.research_topic.get()}")
        self.log(f"研究领域: {self.research_field.get()}")
        self.log(f"论文类型: {self.paper_type.get()}")
        self.log(f"运行模式: {run_mode}")
        self.log(f"本地论文目录: {paper_dir if paper_dir else '未指定'}")
        self.log(f"干运行模式: {self.dry_run.get()}")
        self.log("=" * 60)
        
        # 在后台线程中运行
        self.is_running = True
        self.run_button.config(state=tk.DISABLED)
        self.status_label.config(text="运行中...")
        
        thread = threading.Thread(target=self.run_pipeline)
        thread.daemon = True
        thread.start()
        
    def stop_run(self):
        """停止运行"""
        if self.is_running:
            self.is_running = False
            self.log("\n[用户请求停止]")
            self.status_label.config(text="已停止")
            self.run_button.config(state=tk.NORMAL)
            
    def run_pipeline(self):
        """运行论文生成流程"""
        try:
            # 保存临时配置
            temp_config_path = Path("temp_config.yaml")
            config = self.build_config()
            with open(temp_config_path, 'w', encoding='utf-8', errors='ignore') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
                
            # 构建命令
            cmd = [sys.executable, "run_liberal_arts.py", "--config", str(temp_config_path)]
            
            if self.dry_run.get():
                cmd.append("--dry-run")
            
            if self.resume.get():
                cmd.append("--resume")
                
            # 解析起始阶段
            paper_dir = self.paper_dir.get().strip()
            user_selected_stage = self.start_stage.get().split(" - ")[0]
            if paper_dir:
                # 如果指定了本地论文目录，根据用户选择的起始阶段调整
                if user_selected_stage in ("1", "2"):
                    # 如果选择的是1或2阶段，从第3阶段开始
                    start_stage = "3"
                    self.log("\n检测到本地论文目录，自动从文献处理阶段开始\n")
                else:
                    # 如果选择的是3阶段或之后的阶段，从选择的阶段开始
                    start_stage = user_selected_stage
                    self.log(f"\n检测到本地论文目录，从阶段 {start_stage} 开始执行\n")
            else:
                # 否则使用用户选择的起始阶段
                start_stage = user_selected_stage
            cmd.extend(["--stage", start_stage])
            
            # 解析结束阶段
            end_stage_text = self.end_stage.get()
            if end_stage_text != "运行到结束":
                end_stage = end_stage_text.split(" - ")[0]
                cmd.extend(["--end-stage", end_stage])
                
            cmd.extend(["--output", self.output_dir.get()])
            
            # 添加本地论文目录参数
            paper_dir = self.paper_dir.get().strip()
            if paper_dir:
                cmd.extend(["--paper-dir", paper_dir])
            
            self.log(f"\n执行命令: {' '.join(cmd)}\n")
            
            # 执行命令
            import subprocess
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT
            )
            
            # 实时读取输出
            for line in process.stdout:
                if not self.is_running:
                    process.terminate()
                    break
                try:
                    # 尝试使用utf-8解码
                    line_str = line.decode('utf-8')
                except UnicodeDecodeError:
                    # 如果失败，使用gbk解码
                    line_str = line.decode('gbk', errors='ignore')
                self.log(line_str.rstrip())
                
            process.wait()
            
            if process.returncode == 0:
                self.log("\n" + "=" * 60)
                self.log("运行成功完成！")
                self.log("=" * 60)
                messagebox.showinfo("成功", "论文生成流程已完成！")
            else:
                self.log(f"\n进程退出码: {process.returncode}")
                messagebox.showerror("错误", "运行过程中出现错误！")
                
            # 清理临时文件
            if temp_config_path.exists():
                temp_config_path.unlink()
                
        except Exception as e:
            self.log(f"\n错误: {e}")
            messagebox.showerror("错误", f"运行失败: {e}")
            
        finally:
            self.is_running = False
            self.run_button.config(state=tk.NORMAL)
            self.status_label.config(text="就绪")
            
    def log(self, message):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def export_paper(self):
        """导出论文为Word和PDF格式"""
        import os
        import subprocess
        
        output_dir = self.output_dir.get().strip()
        if not output_dir:
            messagebox.showerror("错误", "请选择输出目录！")
            return
        
        # 检查输出目录是否存在
        output_path = Path(output_dir)
        if not output_path.exists():
            messagebox.showerror("错误", f"输出目录不存在: {output_dir}")
            return
        
        # 检查是否有生成好的论文
        final_paper_path = output_path / "stage-12" / "paper_final.md"
        if not final_paper_path.exists():
            messagebox.showerror("错误", "未找到生成好的论文，请先运行论文生成流程！")
            return
        
        # 清空日志
        self.log_text.delete("1.0", tk.END)
        self.log("=" * 60)
        self.log("论文导出")
        self.log("=" * 60)
        self.log(f"输出目录: {output_dir}")
        
        try:
            # 读取最终论文内容
            with open(final_paper_path, 'r', encoding='utf-8') as f:
                paper_content = f.read()
            
            # 构建导出配置
            export_config = {
                "formats": [],
                "include_cover": self.include_cover.get(),
                "include_toc": self.include_toc.get(),
                "include_abstract_en": self.include_abstract_en.get()
            }
            
            if self.export_docx.get():
                export_config["formats"].append("docx")
            if self.export_pdf.get():
                export_config["formats"].append("pdf")
            
            # 保存导出配置
            export_config_path = output_path / "export_config.yaml"
            with open(export_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(export_config, f, allow_unicode=True, default_flow_style=False)
            
            # 构建导出命令
            cmd = [
                sys.executable, 
                "-c",
                f"""
import os
import yaml
from pathlib import Path

# 读取配置
export_config_path = Path('{export_config_path}')
with open(export_config_path, 'r', encoding='utf-8') as f:
    export_config = yaml.safe_load(f)

# 读取论文内容
final_paper_path = Path('{final_paper_path}')
with open(final_paper_path, 'r', encoding='utf-8') as f:
    paper_content = f.read()

# 导出目录
export_dir = Path('{output_dir}')

# 保存临时Markdown文件
temp_md = export_dir / 'paper_final_export.md'
with open(temp_md, 'w', encoding='utf-8') as f:
    f.write(paper_content)

# 尝试导出为Word和PDF
print('开始导出论文...')

# 导出为Word
if 'docx' in export_config.get('formats', []):
    try:
        from docx import Document
        from docx.shared import Inches
        
        doc = Document()
        
        # 添加标题
        lines = paper_content.split('\n')
        for line in lines:
            if line.startswith('# '):
                doc.add_heading(line[2:], level=1)
            elif line.startswith('## '):
                doc.add_heading(line[3:], level=2)
            elif line.startswith('### '):
                doc.add_heading(line[4:], level=3)
            elif line.startswith('#### '):
                doc.add_heading(line[5:], level=4)
            elif line.strip():
                doc.add_paragraph(line)
            else:
                doc.add_paragraph()
        
        docx_path = export_dir / 'paper_final.docx'
        doc.save(docx_path)
        print(f'成功导出为Word: {docx_path}')
    except ImportError:
        print('警告: python-docx库未安装，无法导出为Word')
    except Exception as e:
        print(f'导出Word失败: {e}')

# 导出为PDF
if 'pdf' in export_config.get('formats', []):
    try:
        import weasyprint
        
        pdf_path = export_dir / 'paper_final.pdf'
        weasyprint.HTML(str(temp_md)).write_pdf(str(pdf_path))
        print(f'成功导出为PDF: {pdf_path}')
    except ImportError:
        print('警告: weasyprint库未安装，无法导出为PDF')
    except Exception as e:
        print(f'导出PDF失败: {e}')

# 清理临时文件
if temp_md.exists():
    temp_md.unlink()

print('导出完成！')
"""
            ]
            
            # 替换命令中的变量
            cmd[2] = cmd[2].format(
                export_config_path=export_config_path,
                final_paper_path=final_paper_path,
                output_dir=output_dir
            )
            
            self.log(f"执行导出命令...")
            
            # 执行导出命令
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT
            )
            
            # 实时读取输出
            for line in process.stdout:
                try:
                    line_str = line.decode('utf-8')
                except UnicodeDecodeError:
                    line_str = line.decode('gbk', errors='ignore')
                self.log(line_str.rstrip())
            
            process.wait()
            
            if process.returncode == 0:
                self.log("=" * 60)
                self.log("导出成功完成！")
                self.log("=" * 60)
                messagebox.showinfo("成功", "论文导出成功！")
            else:
                self.log(f"导出失败，退出码: {process.returncode}")
                messagebox.showerror("错误", "论文导出失败，请查看日志了解详情")
                
        except Exception as e:
            self.log(f"导出过程中出现错误: {e}")
            messagebox.showerror("错误", f"导出失败: {e}")


def main():
    """主函数"""
    root = tk.Tk()
    app = LiberalArtsGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
