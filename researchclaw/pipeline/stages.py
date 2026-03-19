"""17-stage Liberal Arts Paper Generation Pipeline.

文科论文生成系统的17阶段流程，基于原系统精简优化，专注于人文社科类学术写作。
在保持质量的前提下，移除实验相关阶段，增加文科研究特有的理论构建和论证阶段。
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Iterable


class Stage(IntEnum):
    """17-stage liberal arts paper generation pipeline."""

    # Phase A: 研究立项 (Research Scoping)
    TOPIC_INIT = 1  # 选题初始化 - 确定研究领域和初步方向
    PROBLEM_DECOMPOSE = 2  # 问题分解 - 将研究主题分解为子问题

    # Phase B: 文献调研 (Literature Discovery)
    SEARCH_STRATEGY = 3  # 检索策略 - 制定文献检索方案
    LITERATURE_COLLECT = 4  # 文献收集 - 系统性收集相关文献
    LITERATURE_SCREEN = 5  # 文献筛选 [GATE] - 质量评估与筛选
    KNOWLEDGE_EXTRACT = 6  # 知识提取 - 提取关键观点和理论

    # Phase C: 理论构建 (Knowledge Synthesis)
    SYNTHESIS = 7  # 文献综合 - 整合研究发现，识别研究空白
    HYPOTHESIS_GEN = 8  # 论点生成 - 形成核心论点与研究假设

    # Phase D: 研究决策 (Analysis & Decision) - 替代原实验设计阶段
    RESEARCH_DECISION = 9  # 研究决策 - 确定研究方法与论证路径

    # Phase E: 论文写作 (Paper Writing)
    PAPER_OUTLINE = 10  # 论文大纲 - 构建完整论文结构
    PAPER_DRAFT = 11  # 论文初稿 - 撰写完整初稿
    PEER_REVIEW = 12  # 同行评议 - 模拟评审与反馈
    PAPER_REVISION = 13  # 论文修改 - 根据反馈完善

    # Phase F: 质量把关 (Quality Assurance)
    QUALITY_GATE = 14  # 质量检查 [GATE] - 学术规范检查

    # Phase G: 成果输出 (Finalization)
    KNOWLEDGE_ARCHIVE = 15  # 知识归档 - 保存研究过程与发现
    EXPORT_PUBLISH = 16  # 导出发布 - 生成最终格式
    CITATION_VERIFY = 17  # 引文验证 - 核实引用准确性


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    BLOCKED_APPROVAL = "blocked_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAUSED = "paused"
    RETRYING = "retrying"
    FAILED = "failed"
    DONE = "done"


class TransitionEvent(str, Enum):
    START = "start"
    SUCCEED = "succeed"
    APPROVE = "approve"
    REJECT = "reject"
    TIMEOUT = "timeout"
    FAIL = "fail"
    RETRY = "retry"
    RESUME = "resume"
    PAUSE = "pause"


# ---------------------------------------------------------------------------
# Stage navigation
# ---------------------------------------------------------------------------

STAGE_SEQUENCE: tuple[Stage, ...] = tuple(Stage)

NEXT_STAGE: dict[Stage, Stage | None] = {
    stage: STAGE_SEQUENCE[idx + 1] if idx + 1 < len(STAGE_SEQUENCE) else None
    for idx, stage in enumerate(STAGE_SEQUENCE)
}

PREVIOUS_STAGE: dict[Stage, Stage | None] = {
    stage: STAGE_SEQUENCE[idx - 1] if idx > 0 else None
    for idx, stage in enumerate(STAGE_SEQUENCE)
}

# ---------------------------------------------------------------------------
# Gate stages — require approval before proceeding
# ---------------------------------------------------------------------------

GATE_STAGES: frozenset[Stage] = frozenset(
    {
        Stage.LITERATURE_SCREEN,  # 文献筛选需要人工确认
        Stage.QUALITY_GATE,  # 最终质量把关
    }
)

# Gate rollback targets: when a gate rejects, where to roll back
GATE_ROLLBACK: dict[Stage, Stage] = {
    Stage.LITERATURE_SCREEN: Stage.LITERATURE_COLLECT,  # 拒绝 → 重新收集
    Stage.QUALITY_GATE: Stage.PAPER_OUTLINE,  # 拒绝 → 重写大纲
}

# ---------------------------------------------------------------------------
# Research decision rollback targets (PIVOT/REFINE from Stage 9)
# ---------------------------------------------------------------------------

DECISION_ROLLBACK: dict[str, Stage] = {
    "pivot": Stage.HYPOTHESIS_GEN,  # 换方向 → 重新生成论点
    "refine": Stage.SYNTHESIS,  # 调整 → 重新综合文献
}

MAX_DECISION_PIVOTS: int = 2  # 防止无限循环

# ---------------------------------------------------------------------------
# Noncritical stages — can be skipped on failure without aborting pipeline
# ---------------------------------------------------------------------------

NONCRITICAL_STAGES: frozenset[Stage] = frozenset(
    {
        Stage.PEER_REVIEW,  # 同行评议失败可继续
        Stage.CITATION_VERIFY,  # 引文验证失败可继续
        Stage.KNOWLEDGE_ARCHIVE,  # 归档失败可继续
    }
)

# ---------------------------------------------------------------------------
# Phase groupings (for UI and reporting)
# ---------------------------------------------------------------------------

PHASE_MAP: dict[str, tuple[Stage, ...]] = {
    "A: 研究立项": (Stage.TOPIC_INIT, Stage.PROBLEM_DECOMPOSE),
    "B: 文献调研": (
        Stage.SEARCH_STRATEGY,
        Stage.LITERATURE_COLLECT,
        Stage.LITERATURE_SCREEN,
        Stage.KNOWLEDGE_EXTRACT,
    ),
    "C: 理论构建": (Stage.SYNTHESIS, Stage.HYPOTHESIS_GEN),
    "D: 研究决策": (Stage.RESEARCH_DECISION,),
    "E: 论文写作": (
        Stage.PAPER_OUTLINE,
        Stage.PAPER_DRAFT,
        Stage.PEER_REVIEW,
        Stage.PAPER_REVISION,
    ),
    "F: 质量把关": (Stage.QUALITY_GATE,),
    "G: 成果输出": (
        Stage.KNOWLEDGE_ARCHIVE,
        Stage.EXPORT_PUBLISH,
        Stage.CITATION_VERIFY,
    ),
}

# 阶段中文名称映射
STAGE_NAMES_CN: dict[Stage, str] = {
    Stage.TOPIC_INIT: "选题初始化",
    Stage.PROBLEM_DECOMPOSE: "问题分解",
    Stage.SEARCH_STRATEGY: "检索策略",
    Stage.LITERATURE_COLLECT: "文献收集",
    Stage.LITERATURE_SCREEN: "文献筛选",
    Stage.KNOWLEDGE_EXTRACT: "知识提取",
    Stage.SYNTHESIS: "文献综合",
    Stage.HYPOTHESIS_GEN: "论点生成",
    Stage.RESEARCH_DECISION: "研究决策",
    Stage.PAPER_OUTLINE: "论文大纲",
    Stage.PAPER_DRAFT: "论文初稿",
    Stage.PEER_REVIEW: "同行评议",
    Stage.PAPER_REVISION: "论文修改",
    Stage.QUALITY_GATE: "质量检查",
    Stage.KNOWLEDGE_ARCHIVE: "知识归档",
    Stage.EXPORT_PUBLISH: "导出发布",
    Stage.CITATION_VERIFY: "引文验证",
}

# 阶段英文名称（用于文件命名等）
STAGE_NAMES_EN: dict[Stage, str] = {
    Stage.TOPIC_INIT: "topic_init",
    Stage.PROBLEM_DECOMPOSE: "problem_decompose",
    Stage.SEARCH_STRATEGY: "search_strategy",
    Stage.LITERATURE_COLLECT: "literature_collect",
    Stage.LITERATURE_SCREEN: "literature_screen",
    Stage.KNOWLEDGE_EXTRACT: "knowledge_extract",
    Stage.SYNTHESIS: "synthesis",
    Stage.HYPOTHESIS_GEN: "hypothesis_gen",
    Stage.RESEARCH_DECISION: "research_decision",
    Stage.PAPER_OUTLINE: "paper_outline",
    Stage.PAPER_DRAFT: "paper_draft",
    Stage.PEER_REVIEW: "peer_review",
    Stage.PAPER_REVISION: "paper_revision",
    Stage.QUALITY_GATE: "quality_gate",
    Stage.KNOWLEDGE_ARCHIVE: "knowledge_archive",
    Stage.EXPORT_PUBLISH: "export_publish",
    Stage.CITATION_VERIFY: "citation_verify",
}


# ---------------------------------------------------------------------------
# Transition logic
# ---------------------------------------------------------------------------

TRANSITION_MAP: dict[StageStatus, frozenset[StageStatus]] = {
    StageStatus.PENDING: frozenset({StageStatus.RUNNING}),
    StageStatus.RUNNING: frozenset(
        {StageStatus.DONE, StageStatus.BLOCKED_APPROVAL, StageStatus.FAILED}
    ),
    StageStatus.BLOCKED_APPROVAL: frozenset(
        {StageStatus.APPROVED, StageStatus.REJECTED, StageStatus.PAUSED}
    ),
    StageStatus.APPROVED: frozenset({StageStatus.DONE}),
    StageStatus.REJECTED: frozenset({StageStatus.PENDING}),
    StageStatus.PAUSED: frozenset({StageStatus.RUNNING}),
    StageStatus.RETRYING: frozenset({StageStatus.RUNNING}),
    StageStatus.FAILED: frozenset({StageStatus.RETRYING, StageStatus.PAUSED}),
    StageStatus.DONE: frozenset(),
}


@dataclass(frozen=True)
class TransitionOutcome:
    stage: Stage
    status: StageStatus
    next_stage: Stage | None
    rollback_stage: Stage | None = None
    checkpoint_required: bool = False
    decision: str = "proceed"


def gate_required(
    stage: Stage,
    hitl_required_stages: Iterable[int] | None = None,
) -> bool:
    """Check whether a stage requires human-in-the-loop approval."""
    if stage not in GATE_STAGES:
        return False
    if hitl_required_stages is not None:
        return int(stage) in frozenset(hitl_required_stages)
    return True  # Default: all gate stages require approval


def default_rollback_stage(stage: Stage) -> Stage:
    """Return the configured rollback target, or the previous stage."""
    return GATE_ROLLBACK.get(stage) or PREVIOUS_STAGE.get(stage) or stage


def advance(
    stage: Stage,
    status: StageStatus,
    event: TransitionEvent | str,
    *,
    hitl_required_stages: Iterable[int] | None = None,
    rollback_stage: Stage | None = None,
) -> TransitionOutcome:
    """Compute the next state given current stage, status, and event.

    Raises ValueError on unsupported transitions.
    """
    event = TransitionEvent(event)
    target_rollback = rollback_stage or default_rollback_stage(stage)

    # START → RUNNING
    if event is TransitionEvent.START and status in {
        StageStatus.PENDING,
        StageStatus.RETRYING,
        StageStatus.PAUSED,
    }:
        return TransitionOutcome(
            stage=stage, status=StageStatus.RUNNING, next_stage=stage
        )

    # SUCCEED while RUNNING
    if event is TransitionEvent.SUCCEED and status is StageStatus.RUNNING:
        if gate_required(stage, hitl_required_stages):
            return TransitionOutcome(
                stage=stage,
                status=StageStatus.BLOCKED_APPROVAL,
                next_stage=stage,
                checkpoint_required=False,
                decision="block",
            )
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.DONE,
            next_stage=NEXT_STAGE[stage],
            checkpoint_required=True,
        )

    # APPROVE while BLOCKED
    if event is TransitionEvent.APPROVE and status is StageStatus.BLOCKED_APPROVAL:
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.DONE,
            next_stage=NEXT_STAGE[stage],
            checkpoint_required=True,
        )

    # REJECT while BLOCKED → rollback
    if event is TransitionEvent.REJECT and status is StageStatus.BLOCKED_APPROVAL:
        return TransitionOutcome(
            stage=target_rollback,
            status=StageStatus.PENDING,
            next_stage=target_rollback,
            rollback_stage=target_rollback,
            checkpoint_required=True,
            decision="pivot",
        )

    # TIMEOUT while BLOCKED → pause
    if event is TransitionEvent.TIMEOUT and status is StageStatus.BLOCKED_APPROVAL:
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.PAUSED,
            next_stage=stage,
            checkpoint_required=True,
            decision="block",
        )

    # FAIL while RUNNING
    if event is TransitionEvent.FAIL and status is StageStatus.RUNNING:
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.FAILED,
            next_stage=stage,
            checkpoint_required=True,
            decision="retry",
        )

    # RETRY while FAILED
    if event is TransitionEvent.RETRY and status is StageStatus.FAILED:
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.RETRYING,
            next_stage=stage,
            decision="retry",
        )

    # RESUME while PAUSED
    if event is TransitionEvent.RESUME and status is StageStatus.PAUSED:
        return TransitionOutcome(
            stage=stage, status=StageStatus.RUNNING, next_stage=stage
        )

    # PAUSE while FAILED
    if event is TransitionEvent.PAUSE and status is StageStatus.FAILED:
        return TransitionOutcome(
            stage=stage,
            status=StageStatus.PAUSED,
            next_stage=stage,
            checkpoint_required=True,
            decision="block",
        )

    raise ValueError(
        f"Unsupported transition: {status.value} + {event.value} for stage {int(stage)}"
    )
