# 文科论文生成系统 (Liberal Arts Paper Generator)

<p align="center">
  <b>基于 ResearchClaw 改造的人文社科论文自动生成系统</b><br>
  <i>专注于中文学术写作，17阶段全流程覆盖</i>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#系统架构">系统架构</a> ·
  <a href="#使用指南">使用指南</a> ·
  <a href="#配置说明">配置说明</a> ·
  <a href="#常见问题">常见问题</a>
</p>

---

## 系统简介

文科论文生成系统是一个专为**人文社会科学**研究设计的自动化论文写作工具。它基于 ResearchClaw 框架改造，移除了理工科实验相关模块，专注于文献研究、理论构建和学术写作。

### 核心特点

| 特性 | 说明 |
|------|------|
| **17阶段流程** | 从选题到成稿的完整学术研究流程 |
| **中文优化** | 遵循中文学术规范，支持 GB/T 7714 引用格式 |
| **文科导向** | 支持质性、量化、混合、文献、思辨等多种研究方法 |
| **无实验依赖** | 无需代码执行环境，纯文献和理论研究 |
| **智能审核** | 关键节点人工审核，保证研究质量 |

---

## 17阶段研究流程

```
┌─────────────────────────────────────────────────────────────────┐
│  Phase A: 研究立项                                               │
│  ├─ 01 选题初始化    → 确定研究领域和初步方向                     │
│  └─ 02 问题分解      → 将主题分解为可操作的子问题                  │
├─────────────────────────────────────────────────────────────────┤
│  Phase B: 文献调研                                               │
│  ├─ 03 检索策略      → 制定文献检索方案                          │
│  ├─ 04 文献收集      → 系统性收集相关文献                        │
│  ├─ 05 文献筛选 ⭐   → 质量评估与筛选 [需审核]                    │
│  └─ 06 知识提取      → 提取关键观点和理论                        │
├─────────────────────────────────────────────────────────────────┤
│  Phase C: 理论构建                                               │
│  ├─ 07 文献综合      → 整合研究发现，识别研究空白                 │
│  └─ 08 论点生成      → 形成核心论点与研究假设                    │
├─────────────────────────────────────────────────────────────────┤
│  Phase D: 研究决策                                               │
│  └─ 09 研究决策      → 确定研究方法与论证路径                    │
├─────────────────────────────────────────────────────────────────┤
│  Phase E: 论文写作                                               │
│  ├─ 10 论文大纲      → 构建完整论文结构                          │
│  ├─ 11 论文初稿      → 撰写完整初稿                              │
│  ├─ 12 同行评议      → 模拟评审与反馈                            │
│  └─ 13 论文修改      → 根据反馈完善                              │
├─────────────────────────────────────────────────────────────────┤
│  Phase F: 质量把关                                               │
│  └─ 14 质量检查 ⭐   → 学术规范检查 [需审核]                      │
├─────────────────────────────────────────────────────────────────┤
│  Phase G: 成果输出                                               │
│  ├─ 15 知识归档      → 保存研究过程与发现                        │
│  ├─ 16 导出发布      → 生成最终格式文档                          │
│  └─ 17 引文验证      → 核实引用准确性                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 快速开始

### 环境要求

- Python 3.11+
- OpenAI 兼容的 LLM API（或本地模型）
- 8GB+ 内存

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/aiming-lab/AutoResearchClaw.git
cd AutoResearchClaw

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt
```

### 配置系统

```bash
# 复制示例配置文件
cp config.liberal_arts.example.yaml config.liberal_arts.yaml

# 编辑配置文件
# 必须设置：
#   - research.topic: 你的研究主题
#   - research.field: 研究领域（见下方列表）
#   - llm.api_key_env: API密钥环境变量名
```

### 运行系统

**方式一：干运行模式（推荐首次测试）**

不调用 LLM，生成模板内容，用于测试流程：

```bash
python run_liberal_arts.py --dry-run --topic "数字时代下的文化传承与创新"
```

**方式二：完整流程运行**

```bash
# 设置 API 密钥
export OPENAI_API_KEY="your-api-key"

# 运行系统
python run_liberal_arts.py --config config.liberal_arts.yaml
```

**方式三：分阶段运行**

```bash
# 只运行前5个阶段（研究立项+文献调研）
python run_liberal_arts.py --stage 1 --end-stage 5

# 从第10阶段开始（论文写作阶段）
python run_liberal_arts.py --stage 10
```

---

## 系统架构

### 核心模块

```
researchclaw/
├── pipeline/
│   ├── stages.py                 # 17阶段定义与状态管理
│   └── executor_liberal_arts.py  # 阶段执行器（17个执行函数）
├── prompts_liberal_arts.py       # 文科专用提示词系统
└── config_liberal_arts.py        # 配置管理与验证

项目根目录/
├── config.liberal_arts.example.yaml  # 配置示例
├── config.liberal_arts.yaml          # 用户配置文件
├── run_liberal_arts.py               # 系统入口脚本
└── runs/                             # 输出目录
    └── YYYYMMDD_HHMMSS/              # 每次运行的独立目录
        ├── stage-01/                 # 阶段1产物
        ├── stage-02/                 # 阶段2产物
        ...
        └── stage-17/                 # 阶段17产物
```

### 数据流转

```
选题初始化 → 问题分解 → 检索策略 → 文献收集 → 文献筛选
    ↓
知识提取 → 文献综合 → 论点生成 → 研究决策
    ↓
论文大纲 → 论文初稿 → 同行评议 → 论文修改
    ↓
质量检查 → 知识归档 → 导出发布 → 引文验证
```

---

## 使用指南

### 支持的15个研究领域

| 领域代码 | 中文名称 | 适用学科 |
|----------|----------|----------|
| `literature` | 文学 | 中国语言文学、外国语言文学、比较文学 |
| `history` | 历史学 | 中国史、世界史、考古学 |
| `philosophy` | 哲学 | 中国哲学、西方哲学、伦理学、逻辑学 |
| `sociology` | 社会学 | 社会学、人口学、人类学 |
| `political_science` | 政治学 | 政治学理论、国际关系、公共管理 |
| `economics` | 经济学 | 理论经济学、应用经济学 |
| `law` | 法学 | 法学理论、法律史、部门法学 |
| `education` | 教育学 | 教育学原理、教育史、比较教育学 |
| `psychology` | 心理学 | 基础心理学、应用心理学 |
| `anthropology` | 人类学 | 文化人类学、体质人类学 |
| `communication` | 传播学 | 新闻学、传播学、广告学 |
| `archaeology` | 考古学 | 考古学、文物与博物馆学 |
| `linguistics` | 语言学 | 语言学及应用语言学、汉语言文字学 |
| `arts` | 艺术学 | 艺术理论、音乐与舞蹈学、戏剧与影视学 |
| `interdisciplinary` | 跨学科 | 多学科交叉研究 |

### 5种论文类型

- `bachelor` - 学士论文（本科毕业论文）
- `master` - 硕士论文（硕士学位论文）
- `doctor` - 博士论文（博士学位论文）
- `journal` - 期刊论文（学术期刊投稿）
- `conference` - 会议论文（学术会议投稿）

---

## 配置说明

### 完整配置示例

```yaml
# ==================== 项目配置 ====================
project:
  name: "我的文科论文项目"           # 项目名称
  mode: "semi-auto"                  # 运行模式：docs-first | semi-auto | full-auto

# ==================== 研究配置 ====================
research:
  topic: "数字时代下的传统文化传承与创新研究"  # 研究主题（必填）
  field: "sociology"                 # 研究领域（必填，见上方列表）
  paper_type: "master"               # 论文类型：bachelor | master | doctor | journal | conference
  language: "zh"                     # 主要语言：zh | en
  domains:                           # 具体研究方向（可选）
    - "数字社会学"
    - "文化传承"
    - "创新研究"
  target_length: 30000               # 目标字数（中文）
  min_references: 30                 # 最少参考文献数
  max_references: 80                 # 最多参考文献数

# ==================== 运行时配置 ====================
runtime:
  timezone: "Asia/Shanghai"          # 时区
  max_parallel_tasks: 1              # 最大并行任务数
  approval_timeout_hours: 24         # 人工审核超时时间
  retry_limit: 3                     # 失败重试次数
  save_intermediate: true            # 是否保存中间产物

# ==================== 通知配置 ====================
notifications:
  channel: "console"                 # 通知渠道：console | webhook | email
  target: ""                         # 通知目标（URL或邮箱）
  on_stage_start: false              # 阶段开始时通知
  on_stage_complete: true            # 阶段完成时通知
  on_stage_fail: true                # 阶段失败时通知
  on_gate_required: true             # 需要人工审核时通知

# ==================== 知识库配置 ====================
knowledge_base:
  backend: "markdown"                # 后端类型：markdown | obsidian
  root: "./kb"                       # 知识库根目录
  obsidian_vault: ""                 # Obsidian Vault路径（如使用obsidian）

# ==================== LLM配置 ====================
llm:
  provider: "openai-compatible"      # 提供商类型
  base_url: "https://api.openai.com/v1"  # API基础URL
  api_key_env: "OPENAI_API_KEY"      # API密钥环境变量名
  api_key: ""                        # 直接填写API密钥（不推荐）
  primary_model: "gpt-4"             # 主模型
  fallback_models:                   # 备用模型列表
    - "gpt-3.5-turbo"
  notes: ""                          # 备注
  acp:                               # ACP配置（可选）
    agent: "claude"
    cwd: "."
    acpx_command: ""
    session_name: "researchclaw"
    timeout_sec: 1800

# ==================== 安全配置 ====================
security:
  hitl_required_stages:              # 需要人工审核的阶段
    - 5                              # 阶段5：文献筛选
    - 14                             # 阶段14：质量检查
  allow_export_without_approval: false  # 是否允许未经审核导出
  redact_sensitive_logs: true        # 是否脱敏敏感日志

# ==================== 写作配置 ====================
writing:
  style: "academic"                  # 写作风格：academic | formal | narrative
  citation_format: "gb7714"          # 引用格式：gb7714 | apa | mla | chicago
  abstract_length: 400               # 摘要字数
  keywords_count: 5                  # 关键词数量
  enable_auto_polish: true           # 是否启用自动润色

# ==================== 导出配置 ====================
export:
  formats:                           # 导出格式列表
    - "docx"
    - "pdf"
  template: "default"                # 模板名称
  include_cover: true                # 是否包含封面
  include_toc: true                  # 是否包含目录
  include_abstract_en: true          # 是否包含英文摘要

# ==================== 提示词配置 ====================
prompts:
  custom_file: ""                    # 自定义提示词文件路径
  language: "zh"                     # 提示词语言：zh | en
```

---

## 命令行参数

```bash
python run_liberal_arts.py [选项]

选项:
  --config PATH         配置文件路径 (默认: config.liberal_arts.yaml)
  --topic TEXT          研究主题（覆盖配置文件）
  --field TEXT          研究领域（覆盖配置文件）
  --stage INT           起始阶段 1-17 (默认: 1)
  --end-stage INT       结束阶段 1-17
  --output PATH         输出目录 (默认: ./runs)
  --dry-run             干运行模式（不调用LLM）
  -h, --help            显示帮助信息
```

---

## 常见问题

### Q1: 需要什么样的 LLM？

**A:** 推荐使用 GPT-4 或同等能力的模型。最低要求 GPT-3.5-Turbo 级别。支持任何 OpenAI 兼容 API（包括本地部署的模型）。

### Q2: 生成一篇论文需要多长时间？

**A:** 取决于 LLM 速度和研究复杂度：
- 干运行模式：几分钟
- 完整流程（API）：30分钟-2小时
- 完整流程（本地模型）：数小时

### Q3: 生成的论文可以直接使用吗？

**A:** 系统生成的是**研究框架和初稿**，需要您：
1. 补充真实的文献和引用
2. 验证论点的准确性
3. 添加实际的研究数据
4. 进行学术润色

### Q4: 如何修改提示词？

**A:** 可以创建自定义提示词文件：
```yaml
# custom_prompts.yaml
stages:
  topic_init:
    system: "你的自定义系统提示词"
    user: "你的自定义用户提示词"
```

然后在配置中引用：
```yaml
prompts:
  custom_file: "custom_prompts.yaml"
```

### Q5: 支持英文论文吗？

**A:** 支持。修改配置：
```yaml
research:
  language: "en"
writing:
  citation_format: "apa"
prompts:
  language: "en"
```

---

## 与原系统的区别

| 对比项 | ResearchClaw (原版) | 文科论文生成系统 |
|--------|---------------------|------------------|
| **目标领域** | 理工科、AI/ML | 人文社会科学 |
| **核心方法** | 实验验证、代码执行 | 文献研究、理论构建 |
| **写作语言** | 英文为主 | 中文为主 |
| **引用格式** | APA / MLA | GB/T 7714 |
| **阶段设计** | 23阶段（含实验） | 17阶段（纯研究） |
| **硬件要求** | 需要GPU（可选） | 纯CPU即可 |
| **运行环境** | 需要Docker/Sandbox | 无需容器 |

---

## 贡献与反馈

欢迎提交 Issue 和 Pull Request！

- 发现 Bug？请提交 [Issue](../../issues)
- 有新功能建议？请开启 [Discussion](../../discussions)
- 想贡献代码？请阅读 [贡献指南](../../CONTRIBUTING.md)

---

## 许可证

本项目基于 [MIT License](../../LICENSE) 开源。

---

<p align="center">
  <b>用 AI 辅助学术研究，让思考更有价值</b>
</p>
