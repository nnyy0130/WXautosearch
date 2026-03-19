import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import yaml
import os
from pathlib import Path
from researchclaw.config import RCConfig, load_config
from researchclaw.cli import cmd_run
import argparse
import sys

class AutoResearchClawGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoResearchClaw GUI")
        self.root.geometry("1000x700")
        
        # 创建标签页
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 配置页面
        self.config_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.config_frame, text="配置")
        
        # 运行页面
        self.run_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.run_frame, text="运行")
        
        # 结果页面
        self.result_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.result_frame, text="结果")
        
        # 说明页面
        self.help_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.help_frame, text="说明")
        
        # 初始化配置页面
        self.init_config_frame()
        
        # 初始化运行页面
        self.init_run_frame()
        
        # 初始化结果页面
        self.init_result_frame()
        
        # 初始化说明页面
        self.init_help_frame()
        
        # 配置文件路径
        self.config_path = "config.arc.yaml"
        
        # 加载默认配置
        self.load_config()
    
    def init_config_frame(self):
        # 创建配置页面的布局
        config_notebook = ttk.Notebook(self.config_frame)
        config_notebook.pack(fill=tk.BOTH, expand=True)
        
        # LLM 配置标签页
        llm_frame = ttk.Frame(config_notebook)
        config_notebook.add(llm_frame, text="LLM 配置")
        
        # 项目配置标签页
        project_frame = ttk.Frame(config_notebook)
        config_notebook.add(project_frame, text="项目配置")
        
        # 实验配置标签页
        experiment_frame = ttk.Frame(config_notebook)
        config_notebook.add(experiment_frame, text="实验配置")
        
        # 初始化 LLM 配置页面
        self.init_llm_config(llm_frame)
        
        # 初始化项目配置页面
        self.init_project_config(project_frame)
        
        # 初始化实验配置页面
        self.init_experiment_config(experiment_frame)
        
        # 保存配置按钮
        save_button = ttk.Button(self.config_frame, text="保存配置", command=self.save_config)
        save_button.pack(side=tk.BOTTOM, pady=10)
    
    def init_llm_config(self, frame):
        # LLM 配置
        llm_frame = ttk.LabelFrame(frame, text="LLM 配置")
        llm_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 提供商
        ttk.Label(llm_frame, text="提供商:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_provider = ttk.Combobox(llm_frame, values=["openai-compatible", "openai", "openrouter", "deepseek", "acp"])
        self.llm_provider.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_provider.set("openai-compatible")
        
        # 基础 URL
        ttk.Label(llm_frame, text="基础 URL:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_base_url = ttk.Entry(llm_frame, width=50)
        self.llm_base_url.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_base_url.insert(0, "http://127.0.0.1:1234")
        
        # API 密钥环境变量
        ttk.Label(llm_frame, text="API 密钥环境变量:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_api_key_env = ttk.Entry(llm_frame, width=50)
        self.llm_api_key_env.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_api_key_env.insert(0, "OPENAI_API_KEY")
        
        # API 密钥
        ttk.Label(llm_frame, text="API 密钥:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_api_key = ttk.Entry(llm_frame, width=50, show="*")
        self.llm_api_key.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_api_key.insert(0, "sk-lm-h6qVPurX:Sr6suwR5ve1ftHxkiaxz")
        
        # 主要模型
        ttk.Label(llm_frame, text="主要模型:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_primary_model = ttk.Entry(llm_frame, width=50)
        self.llm_primary_model.grid(row=4, column=1, sticky=tk.W, padx=5, pady=5)
        self.llm_primary_model.insert(0, "qwen3.5-35b-a3b-uncensored-hauhaucs-aggressive")
        
        # 备用模型
        ttk.Label(llm_frame, text="备用模型 (用逗号分隔):").grid(row=5, column=0, sticky=tk.W, padx=5, pady=5)
        self.llm_fallback_models = ttk.Entry(llm_frame, width=50)
        self.llm_fallback_models.grid(row=5, column=1, sticky=tk.W, padx=5, pady=5)
    
    def init_project_config(self, frame):
        # 项目配置
        project_frame = ttk.LabelFrame(frame, text="项目配置")
        project_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 项目名称
        ttk.Label(project_frame, text="项目名称:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.project_name = ttk.Entry(project_frame, width=50)
        self.project_name.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.project_name.insert(0, "my-research")
        
        # 项目模式
        ttk.Label(project_frame, text="项目模式:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.project_mode = ttk.Combobox(project_frame, values=["docs-first", "semi-auto", "full-auto"])
        self.project_mode.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.project_mode.set("full-auto")
        
        # 研究主题
        ttk.Label(project_frame, text="研究主题:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.research_topic = ttk.Entry(project_frame, width=50)
        self.research_topic.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        self.research_topic.insert(0, "Your research topic here")
        
        # 研究领域
        ttk.Label(project_frame, text="研究领域 (用逗号分隔):").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        self.research_domains = ttk.Entry(project_frame, width=50)
        self.research_domains.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        self.research_domains.insert(0, "machine-learning")
    
    def init_experiment_config(self, frame):
        # 实验配置
        experiment_frame = ttk.LabelFrame(frame, text="实验配置")
        experiment_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 实验模式
        ttk.Label(experiment_frame, text="实验模式:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.experiment_mode = ttk.Combobox(experiment_frame, values=["simulated", "sandbox", "docker", "ssh_remote", "colab_drive"])
        self.experiment_mode.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        self.experiment_mode.set("sandbox")
        
        # Python 路径
        ttk.Label(experiment_frame, text="Python 路径:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.sandbox_python_path = ttk.Entry(experiment_frame, width=50)
        self.sandbox_python_path.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        self.sandbox_python_path.insert(0, ".venv\bin\python3")
        
        # 最大内存
        ttk.Label(experiment_frame, text="最大内存 (MB):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.sandbox_max_memory = ttk.Entry(experiment_frame, width=10)
        self.sandbox_max_memory.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        self.sandbox_max_memory.insert(0, "4096")
    
    def init_run_frame(self):
        # 运行配置
        run_frame = ttk.LabelFrame(self.run_frame, text="运行配置")
        run_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 研究主题
        ttk.Label(run_frame, text="研究主题:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.run_topic = ttk.Entry(run_frame, width=70)
        self.run_topic.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 输出目录
        ttk.Label(run_frame, text="输出目录:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.run_output = ttk.Entry(run_frame, width=70)
        self.run_output.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        browse_button = ttk.Button(run_frame, text="浏览", command=self.browse_output_dir)
        browse_button.grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        
        # 选择之前的运行目录
        def select_previous_run():
            artifacts_dir = Path("artifacts")
            if artifacts_dir.exists():
                runs = sorted(artifacts_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)
                if runs:
                    # 创建一个选择对话框
                    dialog = tk.Toplevel(self.root)
                    dialog.title("选择运行目录")
                    dialog.geometry("400x300")
                    
                    listbox = tk.Listbox(dialog, width=50)
                    listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                    
                    for run in runs:
                        listbox.insert(tk.END, run.name)
                    
                    def on_select():
                        if listbox.curselection():
                            selected = listbox.get(listbox.curselection()[0])
                            self.run_output.delete(0, tk.END)
                            self.run_output.insert(0, str(artifacts_dir / selected))
                            dialog.destroy()
                    
                    select_button = ttk.Button(dialog, text="选择", command=on_select)
                    select_button.pack(side=tk.RIGHT, padx=10, pady=10)
                    
                    cancel_button = ttk.Button(dialog, text="取消", command=dialog.destroy)
                    cancel_button.pack(side=tk.RIGHT, padx=10, pady=10)
                else:
                    messagebox.showinfo("信息", "没有找到之前的运行目录")
            else:
                messagebox.showinfo("信息", "没有找到 artifacts 目录")
        
        previous_run_button = ttk.Button(run_frame, text="选择之前的运行", command=select_previous_run)
        previous_run_button.grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)
        
        # 从哪个阶段开始
        ttk.Label(run_frame, text="从哪个阶段开始:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.run_from_stage = ttk.Entry(run_frame, width=30)
        self.run_from_stage.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 自动批准
        self.run_auto_approve = tk.BooleanVar()
        auto_approve_checkbox = ttk.Checkbutton(run_frame, text="自动批准门控阶段", variable=self.run_auto_approve)
        auto_approve_checkbox.grid(row=3, column=0, columnspan=2, sticky=tk.W, padx=5, pady=5)
        self.run_auto_approve.set(True)
        
        # 跳过预检
        self.run_skip_preflight = tk.BooleanVar()
        skip_preflight_checkbox = ttk.Checkbutton(run_frame, text="跳过 LLM 预检", variable=self.run_skip_preflight)
        skip_preflight_checkbox.grid(row=4, column=0, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        # 恢复运行
        self.run_resume = tk.BooleanVar()
        resume_checkbox = ttk.Checkbutton(run_frame, text="从上次检查点恢复", variable=self.run_resume)
        resume_checkbox.grid(row=5, column=0, columnspan=2, sticky=tk.W, padx=5, pady=5)
        
        # 运行按钮
        run_button = ttk.Button(self.run_frame, text="运行研究管道", command=self.run_pipeline)
        run_button.pack(side=tk.BOTTOM, pady=10)
        
        # 运行日志
        log_frame = ttk.LabelFrame(self.run_frame, text="运行日志")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.log_text = tk.Text(log_frame, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def init_result_frame(self):
        # 结果显示
        result_frame = ttk.LabelFrame(self.result_frame, text="运行结果")
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.result_text = tk.Text(result_frame, wrap=tk.WORD)
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(self.result_text, command=self.result_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.result_text.config(yscrollcommand=scrollbar.set)
        
        # 打开结果目录按钮
        open_dir_button = ttk.Button(self.result_frame, text="打开结果目录", command=self.open_result_dir)
        open_dir_button.pack(side=tk.BOTTOM, pady=10)
    
    def browse_output_dir(self):
        directory = filedialog.askdirectory()
        if directory:
            self.run_output.delete(0, tk.END)
            self.run_output.insert(0, directory)
    
    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
                
                # 加载 LLM 配置
                if 'llm' in config_data:
                    llm_data = config_data['llm']
                    if 'provider' in llm_data:
                        self.llm_provider.set(llm_data['provider'])
                    if 'base_url' in llm_data:
                        self.llm_base_url.delete(0, tk.END)
                        self.llm_base_url.insert(0, llm_data['base_url'])
                    if 'api_key_env' in llm_data:
                        self.llm_api_key_env.delete(0, tk.END)
                        self.llm_api_key_env.insert(0, llm_data['api_key_env'])
                    if 'api_key' in llm_data:
                        self.llm_api_key.delete(0, tk.END)
                        self.llm_api_key.insert(0, llm_data['api_key'])
                    if 'primary_model' in llm_data:
                        self.llm_primary_model.delete(0, tk.END)
                        self.llm_primary_model.insert(0, llm_data['primary_model'])
                    if 'fallback_models' in llm_data:
                        self.llm_fallback_models.delete(0, tk.END)
                        self.llm_fallback_models.insert(0, ', '.join(llm_data['fallback_models']))
                
                # 加载项目配置
                if 'project' in config_data:
                    project_data = config_data['project']
                    if 'name' in project_data:
                        self.project_name.delete(0, tk.END)
                        self.project_name.insert(0, project_data['name'])
                    if 'mode' in project_data:
                        self.project_mode.set(project_data['mode'])
                
                if 'research' in config_data:
                    research_data = config_data['research']
                    if 'topic' in research_data:
                        self.research_topic.delete(0, tk.END)
                        self.research_topic.insert(0, research_data['topic'])
                        self.run_topic.delete(0, tk.END)
                        self.run_topic.insert(0, research_data['topic'])
                    if 'domains' in research_data:
                        self.research_domains.delete(0, tk.END)
                        self.research_domains.insert(0, ', '.join(research_data['domains']))
                
                # 加载实验配置
                if 'experiment' in config_data:
                    experiment_data = config_data['experiment']
                    if 'mode' in experiment_data:
                        self.experiment_mode.set(experiment_data['mode'])
                    if 'sandbox' in experiment_data:
                        sandbox_data = experiment_data['sandbox']
                        if 'python_path' in sandbox_data:
                            self.sandbox_python_path.delete(0, tk.END)
                            self.sandbox_python_path.insert(0, sandbox_data['python_path'])
                        if 'max_memory_mb' in sandbox_data:
                            self.sandbox_max_memory.delete(0, tk.END)
                            self.sandbox_max_memory.insert(0, str(sandbox_data['max_memory_mb']))
            except Exception as e:
                messagebox.showerror("错误", f"加载配置文件失败: {str(e)}")
    
    def save_config(self):
        config_data = {
            'project': {
                'name': self.project_name.get(),
                'mode': self.project_mode.get()
            },
            'research': {
                'topic': self.research_topic.get(),
                'domains': [domain.strip() for domain in self.research_domains.get().split(',') if domain.strip()]
            },
            'runtime': {
                'timezone': 'America/New_York',
                'max_parallel_tasks': 3,
                'approval_timeout_hours': 12,
                'retry_limit': 2
            },
            'notifications': {
                'channel': 'console',
                'target': '',
                'on_stage_start': True,
                'on_stage_fail': True,
                'on_gate_required': True
            },
            'knowledge_base': {
                'backend': 'markdown',
                'root': 'docs/kb'
            },
            'openclaw_bridge': {
                'use_cron': False,
                'use_message': False,
                'use_memory': False,
                'use_sessions_spawn': False,
                'use_web_fetch': False,
                'use_browser': False
            },
            'llm': {
                'provider': self.llm_provider.get(),
                'base_url': self.llm_base_url.get(),
                'api_key_env': self.llm_api_key_env.get(),
                'api_key': self.llm_api_key.get(),
                'primary_model': self.llm_primary_model.get(),
                'fallback_models': [model.strip() for model in self.llm_fallback_models.get().split(',') if model.strip()]
            },
            'security': {
                'hitl_required_stages': [5, 9, 20],
                'allow_publish_without_approval': False,
                'redact_sensitive_logs': True
            },
            'experiment': {
                'mode': self.experiment_mode.get(),
                'time_budget_sec': 300,
                'max_iterations': 10,
                'metric_key': 'primary_metric',
                'metric_direction': 'minimize',
                'sandbox': {
                    'python_path': self.sandbox_python_path.get(),
                    'gpu_required': False,
                    'max_memory_mb': int(self.sandbox_max_memory.get())
                }
            }
        }
        
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            messagebox.showinfo("成功", f"配置已保存到 {self.config_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存配置文件失败: {str(e)}")
    
    def run_pipeline(self):
        # 保存当前配置
        self.save_config()
        
        # 准备命令行参数
        args = argparse.Namespace()
        args.topic = self.run_topic.get() if self.run_topic.get() else None
        args.config = self.config_path
        args.output = self.run_output.get() if self.run_output.get() else None
        
        # 处理从哪个阶段开始
        from_stage = self.run_from_stage.get() if self.run_from_stage.get() else None
        # 如果输入的是数字，映射到对应的阶段名称
        stage_map = {
            "1": "TOPIC_INIT",
            "2": "PROBLEM_DECOMPOSE",
            "3": "LITERATURE_PROCESS",
            "4": "SYNTHESIS",
            "5": "HYPOTHESIS_GEN",
            "6": "RESEARCH_DECISION",
            "7": "PAPER_OUTLINE",
            "8": "PAPER_DRAFT",
            "9": "PEER_REVIEW",
            "10": "PAPER_REVISION",
            "11": "QUALITY_GATE",
            "12": "FINALIZATION"
        }
        if from_stage and from_stage.isdigit() and from_stage in stage_map:
            from_stage = stage_map[from_stage]
        args.from_stage = from_stage
        
        args.auto_approve = self.run_auto_approve.get()
        args.skip_preflight = self.run_skip_preflight.get()
        args.resume = self.run_resume.get()
        args.skip_noncritical_stage = False
        
        # 清空日志
        self.log_text.delete(1.0, tk.END)
        
        # 重定向标准输出到日志文本框
        class StdoutRedirector:
            def __init__(self, text_widget):
                self.text_widget = text_widget
            
            def write(self, string):
                self.text_widget.insert(tk.END, string)
                self.text_widget.see(tk.END)
            
            def flush(self):
                pass
        
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = StdoutRedirector(self.log_text)
        sys.stderr = StdoutRedirector(self.log_text)
        
        try:
            # 运行研究管道
            self.log_text.insert(tk.END, "开始运行研究管道...\n")
            self.log_text.see(tk.END)
            self.root.update()
            
            exit_code = cmd_run(args)
            
            if exit_code == 0:
                self.log_text.insert(tk.END, "\n研究管道运行成功!\n")
                messagebox.showinfo("成功", "研究管道运行成功!")
            else:
                self.log_text.insert(tk.END, f"\n研究管道运行失败，退出代码: {exit_code}\n")
                messagebox.showerror("错误", f"研究管道运行失败，退出代码: {exit_code}")
        except Exception as e:
            self.log_text.insert(tk.END, f"\n运行过程中出现错误: {str(e)}\n")
            messagebox.showerror("错误", f"运行过程中出现错误: {str(e)}")
        finally:
            # 恢复标准输出
            sys.stdout = old_stdout
            sys.stderr = old_stderr
    
    def open_result_dir(self):
        if self.run_output.get():
            output_dir = self.run_output.get()
        else:
            # 尝试找到最新的运行结果目录
            artifacts_dir = Path("artifacts")
            if artifacts_dir.exists():
                runs = sorted(artifacts_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)
                if runs:
                    output_dir = runs[0]
                else:
                    messagebox.showinfo("信息", "没有找到运行结果目录")
                    return
            else:
                messagebox.showinfo("信息", "没有找到运行结果目录")
                return
        
        # 打开目录
        import subprocess
        if os.name == 'nt':  # Windows
            subprocess.run(['explorer', str(output_dir)])
        else:  # macOS or Linux
            subprocess.run(['open' if os.name == 'posix' else 'xdg-open', str(output_dir)])
    
    def init_help_frame(self):
        # 说明页面
        help_frame = ttk.LabelFrame(self.help_frame, text="研究管道阶段说明")
        help_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建滚动条
        canvas = tk.Canvas(help_frame)
        scrollbar = ttk.Scrollbar(help_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 阶段说明
        stages = [
            {"name": "TOPIC_INIT", "description": "研究主题初始化 - 分析输入的研究主题，确定研究范围和目标"},
            {"name": "LITERATURE_REVIEW", "description": "文献综述 - 搜索和分析相关文献，了解当前研究现状"},
            {"name": "HYPOTHESIS_GENERATION", "description": "假设生成 - 基于文献综述提出研究假设"},
            {"name": "METHODOLOGY_DESIGN", "description": "方法设计 - 设计研究方法和实验方案"},
            {"name": "EXPERIMENT_PLANNING", "description": "实验规划 - 详细规划实验步骤和数据收集方法"},
            {"name": "CODE_GENERATION", "description": "代码生成 - 生成实验所需的代码"},
            {"name": "EXPERIMENT_EXECUTION", "description": "实验执行 - 运行实验并收集数据"},
            {"name": "RESULTS_ANALYSIS", "description": "结果分析 - 分析实验结果并提取关键发现"},
            {"name": "DISCUSSION", "description": "讨论 - 讨论实验结果的意义和影响"},
            {"name": "CONCLUSION", "description": "结论 - 总结研究发现和贡献"},
            {"name": "PAPER_OUTLINE", "description": "论文大纲 - 创建论文的结构和大纲"},
            {"name": "PAPER_DRAFT", "description": "论文草稿 - 生成完整的论文草稿"},
            {"name": "PEER_REVIEW", "description": "同行评审 - 模拟同行评审过程，提供反馈"},
            {"name": "REVISION", "description": "修订 - 根据评审反馈修订论文"},
            {"name": "PAPER_FINALIZATION", "description": "论文定稿 - 完成最终版本的论文"},
            {"name": "REFERENCE_COLLECTION", "description": "参考文献收集 - 收集和整理参考文献"},
            {"name": "CITATION_VERIFICATION", "description": "引用验证 - 验证引用的准确性和相关性"},
            {"name": "FIGURE_GENERATION", "description": "图表生成 - 生成论文所需的图表"},
            {"name": "LATEX_COMPILATION", "description": "LaTeX 编译 - 将论文编译为 LaTeX 格式"},
            {"name": "QUALITY_ASSURANCE", "description": "质量保证 - 检查论文质量和完整性"},
            {"name": "DELIVERABLES_PREPARATION", "description": "交付物准备 - 准备最终的研究交付物"},
            {"name": "KNOWLEDGE_BASE_UPDATE", "description": "知识库更新 - 更新项目知识库"},
            {"name": "FINAL_REPORT", "description": "最终报告 - 生成最终的研究报告"}
        ]
        
        # 添加阶段说明
        for i, stage in enumerate(stages, 1):
            stage_frame = ttk.LabelFrame(scrollable_frame, text=f"{i}. {stage['name']}")
            stage_frame.pack(fill=tk.X, padx=10, pady=5)
            
            ttk.Label(stage_frame, text=stage['description'], wraplength=800).pack(padx=10, pady=5)
        
        # 添加使用说明
        usage_frame = ttk.LabelFrame(self.help_frame, text="使用说明")
        usage_frame.pack(fill=tk.X, padx=10, pady=10)
        
        usage_text = """使用步骤：
1. 在 "配置" 页面设置 LLM 配置、项目配置和实验配置
2. 在 "运行" 页面设置研究主题和运行参数
3. 点击 "运行研究管道" 按钮启动研究过程
4. 在日志窗口中查看运行状态
5. 运行完成后，在 "结果" 页面查看结果并打开结果目录

注意事项：
- 确保本地模型 (LM Studio) 已经启动并运行在 http://127.0.0.1:1234
- 首次运行时，系统会自动创建必要的目录结构
- 运行过程可能会比较长，具体取决于模型性能和研究主题的复杂性
- 生成的论文和实验结果会保存在 artifacts 目录中"""
        
        ttk.Label(usage_frame, text=usage_text, wraplength=800).pack(padx=10, pady=5)

if __name__ == "__main__":
    print("Starting AutoResearchClaw GUI...")
    root = tk.Tk()
    print("Tk root created successfully")
    app = AutoResearchClawGUI(root)
    print("AutoResearchClawGUI initialized successfully")
    print("Starting main loop...")
    root.mainloop()
    print("Main loop exited")
