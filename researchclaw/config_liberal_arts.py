"""文科论文生成系统配置加载与验证

为人文社科论文生成优化的配置系统，移除实验相关配置。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG_SEARCH_ORDER: tuple[str, ...] = ("config.liberal_arts.yaml", "config.yaml")
EXAMPLE_CONFIG = "config.liberal_arts.example.yaml"


def resolve_config_path(explicit: str | None) -> Path | None:
    """Return first existing config from search order, or explicit path if given."""
    if explicit is not None:
        return Path(explicit)
    for name in CONFIG_SEARCH_ORDER:
        candidate = Path(name)
        if candidate.exists():
            return candidate
    return None


# 必填字段
REQUIRED_FIELDS = (
    "project.name",
    "research.topic",
    "runtime.timezone",
    "llm.base_url",
)

# 知识库子目录
KB_SUBDIRS = (
    "literature",      # 文献资料
    "notes",           # 研究笔记
    "drafts",          # 论文草稿
    "references",      # 参考文献
    "archives",        # 归档材料
)

# 项目模式
PROJECT_MODES = {"docs-first", "semi-auto", "full-auto"}

# 知识库后端
KB_BACKENDS = {"markdown", "obsidian"}

# 论文类型
PAPER_TYPES = {
    "bachelor",      # 学士论文
    "master",        # 硕士论文
    "doctor",        # 博士论文
    "journal",       # 期刊论文
    "conference",    # 会议论文
}

# 研究领域
RESEARCH_FIELDS = {
    "literature",        # 文学
    "history",           # 历史学
    "philosophy",        # 哲学
    "sociology",         # 社会学
    "political_science", # 政治学
    "economics",         # 经济学
    "law",               # 法学
    "education",         # 教育学
    "psychology",        # 心理学
    "anthropology",      # 人类学
    "communication",     # 传播学
    "archaeology",       # 考古学
    "linguistics",       # 语言学
    "arts",              # 艺术学
    "interdisciplinary", # 跨学科
}


def _get_by_path(data: dict[str, Any], dotted_key: str) -> Any:
    cur: Any = data
    for part in dotted_key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProjectConfig:
    name: str
    mode: str = "docs-first"


@dataclass(frozen=True)
class ResearchConfig:
    topic: str
    field: str = "interdisciplinary"  # 研究领域
    paper_type: str = "master"        # 论文类型
    language: str = "zh"              # 主要语言: zh/en
    domains: tuple[str, ...] = ()     # 具体研究方向
    target_length: int = 30000        # 目标字数（中文）
    min_references: int = 30          # 最少参考文献数
    max_references: int = 100         # 最多参考文献数


@dataclass(frozen=True)
class RuntimeConfig:
    timezone: str
    max_parallel_tasks: int = 1
    approval_timeout_hours: int = 12
    retry_limit: int = 3
    save_intermediate: bool = True    # 是否保存中间产物


@dataclass(frozen=True)
class NotificationsConfig:
    channel: str = "console"          # console, webhook, email
    target: str = ""
    on_stage_start: bool = False
    on_stage_complete: bool = True
    on_stage_fail: bool = True
    on_gate_required: bool = True


@dataclass(frozen=True)
class KnowledgeBaseConfig:
    backend: str = "markdown"
    root: str = "./kb"
    obsidian_vault: str = ""


@dataclass(frozen=True)
class AcpConfig:
    """ACP (Agent Client Protocol) settings."""
    agent: str = "claude"
    cwd: str = "."
    acpx_command: str = ""
    session_name: str = "researchclaw"
    timeout_sec: int = 1800


@dataclass(frozen=True)
class LlmConfig:
    provider: str = "openai-compatible"
    base_url: str = ""
    api_key_env: str = ""
    api_key: str = ""
    primary_model: str = ""
    fallback_models: tuple[str, ...] = ()
    notes: str = ""
    acp: AcpConfig = field(default_factory=AcpConfig)


@dataclass(frozen=True)
class SecurityConfig:
    hitl_required_stages: tuple[int, ...] = (5, 14)  # 文献筛选和质量检查
    allow_export_without_approval: bool = False
    redact_sensitive_logs: bool = True


@dataclass(frozen=True)
class WritingConfig:
    """写作相关配置"""
    style: str = "academic"           # academic, formal, narrative
    citation_format: str = "gb7714"   # gb7714, apa, mla, chicago
    abstract_length: int = 400        # 摘要字数
    keywords_count: int = 5           # 关键词数量
    enable_auto_polish: bool = True   # 自动润色


@dataclass(frozen=True)
class ExportConfig:
    """导出配置"""
    formats: tuple[str, ...] = ("docx", "pdf")  # docx, pdf, latex
    template: str = "default"           # 模板名称
    include_cover: bool = True
    include_toc: bool = True
    include_abstract_en: bool = True    # 是否包含英文摘要


@dataclass(frozen=True)
class PromptsConfig:
    """提示词配置"""
    custom_file: str = ""              # 自定义提示词文件路径
    language: str = "zh"               # 提示词语言


@dataclass(frozen=True)
class LiberalArtsConfig:
    """文科论文系统顶层配置"""
    project: ProjectConfig
    research: ResearchConfig
    runtime: RuntimeConfig
    notifications: NotificationsConfig
    knowledge_base: KnowledgeBaseConfig
    llm: LlmConfig
    security: SecurityConfig = field(default_factory=SecurityConfig)
    writing: WritingConfig = field(default_factory=WritingConfig)
    export: ExportConfig = field(default_factory=ExportConfig)
    prompts: PromptsConfig = field(default_factory=PromptsConfig)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        project_root: Path | None = None,
        check_paths: bool = True,
    ) -> LiberalArtsConfig:
        result = validate_config(
            data, project_root=project_root, check_paths=check_paths
        )
        if not result.ok:
            raise ValueError("; ".join(result.errors))

        project = data.get("project", {})
        research = data.get("research", {})
        runtime = data.get("runtime", {})
        notifications = data.get("notifications", {})
        knowledge_base = data.get("knowledge_base", {})
        llm = data.get("llm", {})
        security = data.get("security", {})
        writing = data.get("writing", {})
        export = data.get("export", {})
        prompts = data.get("prompts", {})

        return cls(
            project=ProjectConfig(
                name=project.get("name", "untitled"),
                mode=project.get("mode", "docs-first")
            ),
            research=ResearchConfig(
                topic=research.get("topic", ""),
                field=research.get("field", "interdisciplinary"),
                paper_type=research.get("paper_type", "master"),
                language=research.get("language", "zh"),
                domains=tuple(research.get("domains") or ()),
                target_length=int(research.get("target_length", 30000)),
                min_references=int(research.get("min_references", 30)),
                max_references=int(research.get("max_references", 100)),
            ),
            runtime=RuntimeConfig(
                timezone=runtime.get("timezone", "Asia/Shanghai"),
                max_parallel_tasks=int(runtime.get("max_parallel_tasks", 1)),
                approval_timeout_hours=int(runtime.get("approval_timeout_hours", 12)),
                retry_limit=int(runtime.get("retry_limit", 3)),
                save_intermediate=bool(runtime.get("save_intermediate", True)),
            ),
            notifications=NotificationsConfig(
                channel=notifications.get("channel", "console"),
                target=notifications.get("target", ""),
                on_stage_start=bool(notifications.get("on_stage_start", False)),
                on_stage_complete=bool(notifications.get("on_stage_complete", True)),
                on_stage_fail=bool(notifications.get("on_stage_fail", True)),
                on_gate_required=bool(notifications.get("on_gate_required", True)),
            ),
            knowledge_base=KnowledgeBaseConfig(
                backend=knowledge_base.get("backend", "markdown"),
                root=knowledge_base.get("root", "./kb"),
                obsidian_vault=knowledge_base.get("obsidian_vault", ""),
            ),
            llm=_parse_llm_config(llm),
            security=SecurityConfig(
                hitl_required_stages=tuple(
                    int(s) for s in security.get("hitl_required_stages", (5, 14))
                ),
                allow_export_without_approval=bool(
                    security.get("allow_export_without_approval", False)
                ),
                redact_sensitive_logs=bool(security.get("redact_sensitive_logs", True)),
            ),
            writing=WritingConfig(
                style=writing.get("style", "academic"),
                citation_format=writing.get("citation_format", "gb7714"),
                abstract_length=int(writing.get("abstract_length", 400)),
                keywords_count=int(writing.get("keywords_count", 5)),
                enable_auto_polish=bool(writing.get("enable_auto_polish", True)),
            ),
            export=ExportConfig(
                formats=tuple(export.get("formats", ["docx", "pdf"])),
                template=export.get("template", "default"),
                include_cover=bool(export.get("include_cover", True)),
                include_toc=bool(export.get("include_toc", True)),
                include_abstract_en=bool(export.get("include_abstract_en", True)),
            ),
            prompts=PromptsConfig(
                custom_file=prompts.get("custom_file", ""),
                language=prompts.get("language", "zh"),
            ),
        )

    @classmethod
    def load(
        cls,
        path: str | Path,
        *,
        project_root: str | Path | None = None,
        check_paths: bool = True,
    ) -> LiberalArtsConfig:
        config_path = Path(path).expanduser().resolve()
        # 尝试使用utf-8编码打开文件，如果失败则使用gbk编码
        try:
            with config_path.open(encoding="utf-8") as handle:
                data = yaml.safe_load(handle) or {}
        except UnicodeDecodeError:
            with config_path.open(encoding="gbk") as handle:
                data = yaml.safe_load(handle) or {}
        resolved_root = (
            Path(project_root).expanduser().resolve()
            if project_root
            else config_path.parent
        )
        return cls.from_dict(data, project_root=resolved_root, check_paths=check_paths)


def validate_config(
    data: dict[str, Any],
    *,
    project_root: Path | None = None,
    check_paths: bool = True,
) -> ValidationResult:
    """验证配置数据"""
    errors: list[str] = []
    warnings: list[str] = []

    llm_provider = _get_by_path(data, "llm.provider")
    for key in REQUIRED_FIELDS:
        # ACP provider doesn't need base_url or api_key_env
        if llm_provider == "acp" and key in ("llm.base_url", "llm.api_key_env"):
            continue
        value = _get_by_path(data, key)
        if _is_blank(value):
            errors.append(f"缺少必填字段: {key}")

    # 验证项目模式
    project_mode = _get_by_path(data, "project.mode")
    if not _is_blank(project_mode) and project_mode not in PROJECT_MODES:
        errors.append(f"无效的项目模式: {project_mode}")

    # 验证知识库后端
    kb_backend = _get_by_path(data, "knowledge_base.backend")
    if not _is_blank(kb_backend) and kb_backend not in KB_BACKENDS:
        errors.append(f"无效的知识库后端: {kb_backend}")

    # 验证研究领域
    research_field = _get_by_path(data, "research.field")
    if not _is_blank(research_field) and research_field not in RESEARCH_FIELDS:
        errors.append(f"无效的研究领域: {research_field}")

    # 验证论文类型
    paper_type = _get_by_path(data, "research.paper_type")
    if not _is_blank(paper_type) and paper_type not in PAPER_TYPES:
        errors.append(f"无效的论文类型: {paper_type}")

    # 验证人工审核阶段
    hitl_required_stages = _get_by_path(data, "security.hitl_required_stages")
    if hitl_required_stages is not None:
        if not isinstance(hitl_required_stages, list):
            errors.append("security.hitl_required_stages 必须是列表")
        else:
            for stage in hitl_required_stages:
                if not isinstance(stage, int) or not 1 <= stage <= 17:
                    errors.append(
                        f"无效的审核阶段: {stage} (必须是1-17之间的整数)"
                    )

    # 验证知识库路径
    kb_root_raw = _get_by_path(data, "knowledge_base.root")
    if check_paths and not _is_blank(kb_root_raw) and project_root is not None:
        kb_root = project_root / str(kb_root_raw)
        if not kb_root.exists():
            warnings.append(f"知识库路径不存在，将自动创建: {kb_root}")
        else:
            for subdir in KB_SUBDIRS:
                candidate = kb_root / subdir
                if not candidate.exists():
                    warnings.append(f"推荐创建子目录: {candidate}")

    return ValidationResult(
        ok=not errors, errors=tuple(errors), warnings=tuple(warnings)
    )


def _parse_llm_config(data: dict[str, Any]) -> LlmConfig:
    acp_data = data.get("acp") or {}
    return LlmConfig(
        provider=data.get("provider", "openai-compatible"),
        base_url=data.get("base_url", ""),
        api_key_env=data.get("api_key_env", ""),
        api_key=data.get("api_key", ""),
        primary_model=data.get("primary_model", ""),
        fallback_models=tuple(data.get("fallback_models") or ()),
        notes=data.get("notes", ""),
        acp=AcpConfig(
            agent=acp_data.get("agent", "claude"),
            cwd=acp_data.get("cwd", "."),
            acpx_command=acp_data.get("acpx_command", ""),
            session_name=acp_data.get("session_name", "researchclaw"),
            timeout_sec=int(acp_data.get("timeout_sec", 600)),
        ),
    )


# 兼容旧接口的别名
RCConfig = LiberalArtsConfig
