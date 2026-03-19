"""文科论文生成系统执行器

适配17阶段文科论文流程的执行器，专注于人文社科研究。
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from researchclaw.llm.client import LLMClient
from researchclaw.pipeline.stages import (
    NEXT_STAGE,
    STAGE_NAMES_CN,
    Stage,
    StageStatus,
    TransitionEvent,
    TransitionOutcome,
    advance,
    gate_required,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 数据类定义
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StageResult:
    """阶段执行结果"""
    stage: Stage
    status: StageStatus
    artifacts: tuple[str, ...]
    error: str | None = None
    decision: str = "proceed"
    evidence_refs: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _utcnow_iso() -> str:
    """返回ISO格式UTC时间"""
    return datetime.now(timezone.utc).isoformat()


def _safe_json_loads(text: str, default: Any) -> Any:
    """安全地解析JSON"""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def _read_prior_artifact(run_dir: Path, filename: str) -> str | None:
    """读取之前阶段生成的产物"""
    # 按阶段倒序查找
    for stage_num in range(17, 0, -1):
        candidate = run_dir / f"stage-{stage_num:02d}" / filename
        if candidate.exists():
            return candidate.read_text(encoding="utf-8")
    return None


def _write_stage_meta(
    stage_dir: Path, stage: Stage, run_id: str, result: StageResult
) -> None:
    """写入阶段元数据"""
    next_stage = NEXT_STAGE[stage]
    meta = {
        "stage_id": f"{int(stage):02d}-{stage.name.lower()}",
        "stage_name_cn": STAGE_NAMES_CN.get(stage, ""),
        "run_id": run_id,
        "status": result.status.value,
        "decision": result.decision,
        "output_artifacts": list(result.artifacts),
        "evidence_refs": list(result.evidence_refs),
        "error": result.error,
        "ts": _utcnow_iso(),
        "next_stage": int(next_stage) if next_stage is not None else None,
    }
    (stage_dir / "decision.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def _get_evolution_overlay(run_dir: Path, stage_name: str) -> str:
    """获取进化叠加层（用于从之前运行中学习）"""
    # 简化实现，可以扩展为从知识库读取历史经验
    return ""


def _write_checkpoint(run_dir: Path, stage: Stage, run_id: str) -> None:
    """写入检查点文件"""
    import tempfile
    import os
    
    checkpoint_path = run_dir / "checkpoint.json"
    temp_path = None
    
    try:
        # 写入临时文件
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
            dir=run_dir,
            suffix=".tmp",
        ) as f:
            temp_path = f.name
            json.dump(
                {
                    "last_completed_stage": int(stage),
                    "last_completed_name": stage.name,
                    "run_id": run_id,
                    "timestamp": _utcnow_iso(),
                },
                f,
                indent=2,
                ensure_ascii=False,
            )
        
        # 原子替换
        os.replace(temp_path, checkpoint_path)
        
    except Exception as e:
        logger.error(f"写入检查点失败: {e}")
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass


def read_checkpoint(run_dir: Path) -> Stage | None:
    """读取检查点文件，返回下一个要执行的阶段"""
    checkpoint_path = run_dir / "checkpoint.json"
    if not checkpoint_path.exists():
        return None
    
    try:
        data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        last_num = data.get("last_completed_stage")
        if last_num is None:
            return None
        
        # 查找下一个阶段
        from researchclaw.pipeline.stages import STAGE_SEQUENCE
        for i, stage in enumerate(STAGE_SEQUENCE):
            if int(stage) == last_num:
                if i + 1 < len(STAGE_SEQUENCE):
                    return STAGE_SEQUENCE[i + 1]
                return None
        return None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def resume_from_checkpoint(
    run_dir: Path, default_stage: Stage = Stage.TOPIC_INIT
) -> Stage:
    """从检查点恢复运行"""
    next_stage = read_checkpoint(run_dir)
    return next_stage if next_stage is not None else default_stage


# ---------------------------------------------------------------------------
# Phase A: 研究立项
# ---------------------------------------------------------------------------

def _execute_topic_init(
    stage_dir: Path,
    run_dir: Path,
    config: Any,  # LiberalArtsConfig
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,  # PromptManager
) -> StageResult:
    """阶段1: 选题初始化"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    topic = config.research.topic
    field = config.research.field
    domains = ", ".join(config.research.domains) if config.research.domains else "general"
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "topic_init")
        sp = _pm.for_stage(
            "topic_init",
            evolution_overlay=_overlay,
            topic=topic,
            domains=domains,
            field=field,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        analysis_md = resp.content
    else:
        analysis_md = f"""# 选题分析

## 研究主题
{topic}

## 研究领域
{field}

## 研究方向
{domains}

## 分析概要
- 研究价值：待分析
- 核心问题：待识别
- 可行性：待评估

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "topic_analysis.md").write_text(analysis_md, encoding="utf-8")
    
    # 保存研究配置摘要
    config_summary = {
        "topic": topic,
        "field": field,
        "paper_type": config.research.paper_type,
        "target_length": config.research.target_length,
        "language": config.research.language,
        "generated": _utcnow_iso(),
    }
    (stage_dir / "config_summary.json").write_text(
        json.dumps(config_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    
    return StageResult(
        stage=Stage.TOPIC_INIT,
        status=StageStatus.DONE,
        artifacts=("topic_analysis.md", "config_summary.json"),
        evidence_refs=("stage-01/topic_analysis.md",),
    )


def _execute_problem_decompose(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段2: 问题分解"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    prior_analysis = _read_prior_artifact(run_dir, "topic_analysis.md") or ""
    topic = config.research.topic
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "problem_decompose")
        sp = _pm.for_stage(
            "problem_decompose",
            evolution_overlay=_overlay,
            topic=topic,
            prior_analysis=prior_analysis,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        decomposition = resp.content
    else:
        decomposition = f"""# 研究问题分解

## 核心研究问题
基于主题"{topic}"，本研究旨在回答以下核心问题：

## 子问题分解
1. **理论基础问题**：该领域的核心理论框架是什么？
2. **现状分析问题**：当前研究的主要发现和共识有哪些？
3. **研究空白问题**：现有研究存在哪些不足和空白？
4. **方法论问题**：适合本研究的方法路径是什么？
5. **应用价值问题**：研究发现对理论和实践有何贡献？

## 问题间逻辑关系
- 问题1-2为文献综述奠定基础
- 问题3识别研究切入点
- 问题4指导研究设计
- 问题5明确研究价值

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "problem_decomposition.md").write_text(decomposition, encoding="utf-8")
    
    return StageResult(
        stage=Stage.PROBLEM_DECOMPOSE,
        status=StageStatus.DONE,
        artifacts=("problem_decomposition.md",),
        evidence_refs=("stage-02/problem_decomposition.md",),
    )


# ---------------------------------------------------------------------------
# Phase B: 文献调研
# ---------------------------------------------------------------------------

def _execute_search_strategy(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段3: 检索策略"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    topic = config.research.topic
    research_questions = _read_prior_artifact(run_dir, "problem_decomposition.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "search_strategy")
        sp = _pm.for_stage(
            "search_strategy",
            evolution_overlay=_overlay,
            topic=topic,
            research_questions=research_questions,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        strategy = resp.content
    else:
        strategy = f"""# 文献检索策略

## 研究主题
{topic}

## 核心检索词
- 中文：{topic}、研究、分析、理论
- 英文：{topic.replace(' ', '_')}、research、analysis、theory

## 目标数据库
1. **中文数据库**：CNKI、万方、维普
2. **英文数据库**：JSTOR、Web of Science、Google Scholar
3. **专业数据库**：根据具体领域选择

## 检索式示例
- ({topic}) AND (研究 OR 分析)
- ({topic}) AND (理论 OR 框架)

## 筛选标准
- 时间范围：近10年优先，经典文献不限
- 文献类型：核心期刊论文、权威专著
- 质量要求：CSSCI/SSCI/北大核心

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "search_strategy.md").write_text(strategy, encoding="utf-8")
    
    return StageResult(
        stage=Stage.SEARCH_STRATEGY,
        status=StageStatus.DONE,
        artifacts=("search_strategy.md",),
        evidence_refs=("stage-03/search_strategy.md",),
    )


def _execute_literature_collect(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段4: 文献收集"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    search_strategy = _read_prior_artifact(run_dir, "search_strategy.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "literature_collect")
        sp = _pm.for_stage(
            "literature_collect",
            evolution_overlay=_overlay,
            search_strategy=search_strategy,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        collection = resp.content
    else:
        # 生成示例文献清单
        collection = f"""# 文献收集清单

## 核心文献（30-50篇目标）

### 理论奠基类
1. 作者A（年份）. 经典理论著作. 出版社.
   - 核心观点：奠定本研究理论基础
   - 方法论：理论建构

### 实证研究类
2. 作者B（年份）. 实证研究论文. 期刊名.
   - 核心发现：提供实证支撑
   - 研究方法：质性/量化方法

### 最新进展类
3. 作者C（年份）. 最新研究论文. 期刊名.
   - 研究创新：反映前沿动态
   - 与本研究关系：提供切入点

## 文献分类
- 理论框架类：约10篇
- 方法论类：约8篇
- 实证研究类：约15篇
- 综述评论类：约5篇

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "literature_collection.md").write_text(collection, encoding="utf-8")
    
    # 同时保存JSON格式的文献列表
    literature_list = {
        "core_literature": [],
        "important_references": [],
        "general_references": [],
        "total_count": 0,
        "generated": _utcnow_iso(),
    }
    (stage_dir / "literature_list.json").write_text(
        json.dumps(literature_list, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    
    return StageResult(
        stage=Stage.LITERATURE_COLLECT,
        status=StageStatus.DONE,
        artifacts=("literature_collection.md", "literature_list.json"),
        evidence_refs=("stage-04/literature_collection.md",),
    )


def _execute_literature_screen(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段5: 文献筛选 [GATE]"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    literature_list = _read_prior_artifact(run_dir, "literature_collection.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "literature_screen")
        sp = _pm.for_stage(
            "literature_screen",
            evolution_overlay=_overlay,
            literature_list=literature_list,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        screening_result = resp.content
    else:
        screening_result = f"""# 文献筛选结果

## 筛选标准
- 学术权威性：核心期刊、知名作者
- 方法严谨性：研究设计合理、论证充分
- 相关性：与本研究主题直接相关

## 筛选结果

### 核心必读（约20篇）
- 高影响力、高相关性的经典和前沿文献

### 重要参考（约30篇）
- 提供重要理论支撑或方法借鉴

### 一般参考（约20篇）
- 提供背景信息或补充视角

### 排除文献
- 相关性不足或质量不达标

## 文献空白识别
- [ ] 需要补充的特定理论视角
- [ ] 需要补充的特定时期研究
- [ ] 需要补充的特定地区/群体研究

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "literature_screening.md").write_text(screening_result, encoding="utf-8")
    
    return StageResult(
        stage=Stage.LITERATURE_SCREEN,
        status=StageStatus.DONE,
        artifacts=("literature_screening.md",),
        evidence_refs=("stage-05/literature_screening.md",),
    )


def _execute_knowledge_extract(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段6: 知识提取"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    screened_literature = _read_prior_artifact(run_dir, "literature_screening.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "knowledge_extract")
        sp = _pm.for_stage(
            "knowledge_extract",
            evolution_overlay=_overlay,
            screened_literature=screened_literature,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        knowledge = resp.content
    else:
        knowledge = f"""# 知识提取整理

## 核心理论框架
1. **理论A**：主要观点、核心概念、适用范围
2. **理论B**：主要观点、核心概念、适用范围

## 主要学术流派
- **流派1**：代表人物、核心主张、方法论特色
- **流派2**：代表人物、核心主张、方法论特色

## 关键研究发现
- 发现1：来源、内容、意义
- 发现2：来源、内容、意义

## 学术争议与未解问题
- 争议1：不同观点及其论据
- 空白1：尚未充分研究的领域

## 常用研究方法
- 质性方法：案例研究、民族志、话语分析
- 量化方法：调查研究、计量分析
- 混合方法：三角验证

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "knowledge_extraction.md").write_text(knowledge, encoding="utf-8")
    
    return StageResult(
        stage=Stage.KNOWLEDGE_EXTRACT,
        status=StageStatus.DONE,
        artifacts=("knowledge_extraction.md",),
        evidence_refs=("stage-06/knowledge_extraction.md",),
    )


# ---------------------------------------------------------------------------
# Phase C: 理论构建
# ---------------------------------------------------------------------------

def _execute_synthesis(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段7: 文献综合"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    extracted_knowledge = _read_prior_artifact(run_dir, "knowledge_extraction.md") or ""
    research_questions = _read_prior_artifact(run_dir, "problem_decomposition.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "synthesis")
        sp = _pm.for_stage(
            "synthesis",
            evolution_overlay=_overlay,
            extracted_knowledge=extracted_knowledge,
            research_questions=research_questions,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        synthesis = resp.content
    else:
        synthesis = f"""# 文献综合与研究空白

## 理论发展脉络
1. **早期阶段**：理论奠基，主要贡献
2. **发展阶段**：理论扩展，实证积累
3. **当前阶段**：前沿动态，新兴趋势

## 学派观点对比
| 学派 | 核心观点 | 方法论 | 主要局限 |
|------|----------|--------|----------|
| A学派 | ... | ... | ... |
| B学派 | ... | ... | ... |

## 研究共识
- 共识1：多数学者认同的观点
- 共识2：经过反复验证的发现

## 研究空白识别
1. **理论空白**：尚未充分发展的理论视角
2. **方法空白**：缺乏特定方法的应用
3. **实证空白**：特定群体/情境研究不足

## 本研究切入点
- 基于空白X，采用方法Y，研究问题Z

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "literature_synthesis.md").write_text(synthesis, encoding="utf-8")
    
    return StageResult(
        stage=Stage.SYNTHESIS,
        status=StageStatus.DONE,
        artifacts=("literature_synthesis.md",),
        evidence_refs=("stage-07/literature_synthesis.md",),
    )


def _execute_hypothesis_gen(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段8: 论点生成"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    synthesis = _read_prior_artifact(run_dir, "literature_synthesis.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "hypothesis_gen")
        sp = _pm.for_stage(
            "hypothesis_gen",
            evolution_overlay=_overlay,
            synthesis=synthesis,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        hypothesis = resp.content
    else:
        hypothesis = f"""# 研究论点与理论框架

## 核心论点（Thesis Statement）
本研究的核心论点是：...

## 研究假设/理论命题
1. **假设1**：...（预期关系）
2. **假设2**：...（预期关系）
3. **假设3**：...（预期关系）

## 分析框架
```
自变量X → 中介变量M → 因变量Y
    ↓
调节变量W的调节作用
```

## 核心概念界定
- **概念A**：定义、操作化、测量
- **概念B**：定义、操作化、测量

## 理论贡献预期
1. 对理论A的扩展/修正
2. 对理论B的整合/对话
3. 新理论视角的引入

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "hypothesis.md").write_text(hypothesis, encoding="utf-8")
    
    return StageResult(
        stage=Stage.HYPOTHESIS_GEN,
        status=StageStatus.DONE,
        artifacts=("hypothesis.md",),
        evidence_refs=("stage-08/hypothesis.md",),
    )


# ---------------------------------------------------------------------------
# Phase D: 研究决策
# ---------------------------------------------------------------------------

def _execute_research_decision(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段9: 研究决策"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    hypothesis = _read_prior_artifact(run_dir, "hypothesis.md") or ""
    research_questions = _read_prior_artifact(run_dir, "problem_decomposition.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "research_decision")
        sp = _pm.for_stage(
            "research_decision",
            evolution_overlay=_overlay,
            hypothesis=hypothesis,
            research_questions=research_questions,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        decision = resp.content
    else:
        decision = f"""# 研究设计与决策

## 研究方法选择
- **主要方法**：质性/量化/混合/文献/思辨
- **选择理由**：与研究问题的匹配性

## 数据来源与收集
- **数据来源**：文献/档案/田野/问卷/访谈
- **收集方案**：具体步骤和时间安排

## 分析框架
- **分析单位**：个体/组织/文本/事件
- **分析策略**：归纳/演绎/溯因

## 论证逻辑
1. 从理论到假设的推导
2. 从证据到结论的论证
3. 可能的反驳与回应

## 研究伦理
- 知情同意
- 隐私保护
- 数据安全

## 决策建议
**PROCEED** - 研究设计可行，可以继续

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "research_decision.md").write_text(decision, encoding="utf-8")
    
    # 解析决策结果
    decision_text = "proceed"  # 默认继续
    if "PIVOT" in decision.upper():
        decision_text = "pivot"
    elif "REFINE" in decision.upper():
        decision_text = "refine"
    
    return StageResult(
        stage=Stage.RESEARCH_DECISION,
        status=StageStatus.DONE,
        artifacts=("research_decision.md",),
        decision=decision_text,
        evidence_refs=("stage-09/research_decision.md",),
    )


# ---------------------------------------------------------------------------
# Phase E: 论文写作
# ---------------------------------------------------------------------------

def _execute_paper_outline(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段10: 论文大纲"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    research_design = _read_prior_artifact(run_dir, "research_decision.md") or ""
    hypothesis = _read_prior_artifact(run_dir, "hypothesis.md") or ""
    
    target_length = config.research.target_length
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "paper_outline")
        sp = _pm.for_stage(
            "paper_outline",
            evolution_overlay=_overlay,
            research_design=research_design,
            hypothesis=hypothesis,
            target_length=target_length,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        outline = resp.content
    else:
        outline = f"""# 论文大纲

## 摘要（{config.writing.abstract_length}字）
- 研究背景与问题
- 研究方法
- 主要发现
- 研究意义

## 关键词
{config.writing.keywords_count}个关键词

## 第一章 绪论（约2500字）
1.1 研究背景
1.2 问题提出
1.3 研究意义（理论意义、实践意义）
1.4 研究方法
1.5 论文结构

## 第二章 文献综述（约3500字）
2.1 理论基础
2.2 研究现状
2.3 研究评述与空白

## 第三章 理论框架与研究设计（约2500字）
3.1 核心概念界定
3.2 理论框架
3.3 研究假设
3.4 研究方法

## 第四章 正文分析（约6000字）
4.1 分析主题1
4.2 分析主题2
4.3 分析主题3

## 第五章 结论与讨论（约1500字）
5.1 主要发现
5.2 理论贡献
5.3 实践意义
5.4 研究局限
5.5 未来展望

## 参考文献（{config.research.min_references}-{config.research.max_references}篇）

## 总字数规划：约{target_length}字

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "paper_outline.md").write_text(outline, encoding="utf-8")
    
    return StageResult(
        stage=Stage.PAPER_OUTLINE,
        status=StageStatus.DONE,
        artifacts=("paper_outline.md",),
        evidence_refs=("stage-10/paper_outline.md",),
    )


def _execute_paper_draft(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段11: 论文初稿"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    outline = _read_prior_artifact(run_dir, "paper_outline.md") or ""
    
    # 读取前期所有相关材料
    synthesis = _read_prior_artifact(run_dir, "literature_synthesis.md") or ""
    hypothesis = _read_prior_artifact(run_dir, "hypothesis.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "paper_draft")
        
        # 生成完整论文初稿
        sp = _pm.for_stage(
            "paper_draft",
            evolution_overlay=_overlay,
            outline=outline,
            synthesis=synthesis,
            hypothesis=hypothesis,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        draft = resp.content
    else:
        draft = f"""# {config.research.topic}

## 摘要

[待生成摘要，约{config.writing.abstract_length}字]

**关键词**：关键词1；关键词2；关键词3；关键词4；关键词5

---

## 第一章 绪论

### 1.1 研究背景
[研究背景内容]

### 1.2 问题提出
[问题提出内容]

### 1.3 研究意义
#### 1.3.1 理论意义
[理论意义]

#### 1.3.2 实践意义
[实践意义]

### 1.4 研究方法
[研究方法]

### 1.5 论文结构
[论文结构说明]

---

## 第二章 文献综述

### 2.1 理论基础
[理论基础]

### 2.2 研究现状
[研究现状]

### 2.3 研究评述与空白
[研究评述]

---

## 第三章 理论框架与研究设计

### 3.1 核心概念界定
[概念界定]

### 3.2 理论框架
[理论框架]

### 3.3 研究假设
[研究假设]

### 3.4 研究方法
[研究方法详细说明]

---

## 第四章 正文分析

### 4.1 [分析主题1]
[分析内容]

### 4.2 [分析主题2]
[分析内容]

### 4.3 [分析主题3]
[分析内容]

---

## 第五章 结论与讨论

### 5.1 主要发现
[主要发现]

### 5.2 理论贡献
[理论贡献]

### 5.3 实践意义
[实践意义]

### 5.4 研究局限
[研究局限]

### 5.5 未来展望
[未来展望]

---

## 参考文献

[参考文献列表]

---

## 致谢

[致谢内容]

---

*生成时间：{_utcnow_iso()}*
"""
    
    (stage_dir / "paper_draft.md").write_text(draft, encoding="utf-8")
    
    return StageResult(
        stage=Stage.PAPER_DRAFT,
        status=StageStatus.DONE,
        artifacts=("paper_draft.md",),
        evidence_refs=("stage-11/paper_draft.md",),
    )


def _execute_peer_review(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段12: 同行评议"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    paper_draft = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "peer_review")
        sp = _pm.for_stage(
            "peer_review",
            evolution_overlay=_overlay,
            paper_draft=paper_draft,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        review = resp.content
    else:
        review = f"""# 同行评议意见

## 论文信息
- 题目：{config.research.topic}
- 类型：{config.research.paper_type}
- 领域：{config.research.field}

## 评审维度

### 1. 创新性
**评分**：X/10
**评价**：...

### 2. 严谨性
**评分**：X/10
**评价**：...

### 3. 规范性
**评分**：X/10
**评价**：...

### 4. 可读性
**评分**：X/10
**评价**：...

### 5. 实用性
**评分**：X/10
**评价**：...

## 主要优点
1. ...
2. ...
3. ...

## 主要问题
1. ...
2. ...
3. ...

## 修改建议
### 必须修改（Major）
- [ ] ...
- [ ] ...

### 建议修改（Minor）
- [ ] ...
- [ ] ...

## 总体评价
**建议**：Accept / Minor Revision / Major Revision / Reject

## 评审人
AI Reviewer

## 评审日期
{_utcnow_iso()}
"""
    
    (stage_dir / "peer_review.md").write_text(review, encoding="utf-8")
    
    return StageResult(
        stage=Stage.PEER_REVIEW,
        status=StageStatus.DONE,
        artifacts=("peer_review.md",),
        evidence_refs=("stage-12/peer_review.md",),
    )


def _execute_paper_revision(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段13: 论文修改"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    original_draft = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    review_comments = _read_prior_artifact(run_dir, "peer_review.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "paper_revision")
        sp = _pm.for_stage(
            "paper_revision",
            evolution_overlay=_overlay,
            original_draft=original_draft,
            review_comments=review_comments,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        revised = resp.content
    else:
        revised = f"""# 修改后的论文

## 修改说明

### 逐条回应评审意见

**意见1**：...
**回应**：已修改，具体见第X页第Y段。

**意见2**：...
**回应**：...

### 主要修改内容
1. ...
2. ...
3. ...

---

[修改后的完整论文内容]

---

*修改完成时间：{_utcnow_iso()}*
"""
    
    (stage_dir / "paper_revised.md").write_text(revised, encoding="utf-8")
    
    return StageResult(
        stage=Stage.PAPER_REVISION,
        status=StageStatus.DONE,
        artifacts=("paper_revised.md",),
        evidence_refs=("stage-13/paper_revised.md",),
    )


# ---------------------------------------------------------------------------
# Phase F: 质量把关
# ---------------------------------------------------------------------------

def _execute_quality_gate(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段14: 质量检查 [GATE]"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    # 优先读取修改后的版本，如果没有则读取初稿
    final_draft = _read_prior_artifact(run_dir, "paper_revised.md") or ""
    if not final_draft:
        final_draft = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "quality_gate")
        sp = _pm.for_stage(
            "quality_gate",
            evolution_overlay=_overlay,
            final_draft=final_draft,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        quality_report = resp.content
    else:
        quality_report = f"""# 质量检查报告

## 检查项目

### 1. 学术规范
- [ ] 引用格式符合{config.writing.citation_format}标准
- [ ] 注释规范统一
- [ ] 术语使用一致

### 2. 逻辑完整性
- [ ] 论点-论据-论证完整
- [ ] 各章节逻辑连贯
- [ ] 结论与论证一致

### 3. 结构合理性
- [ ] 章节安排合理
- [ ] 篇幅分配恰当
- [ ] 标题层级清晰

### 4. 语言质量
- [ ] 语法正确
- [ ] 标点规范
- [ ] 表达准确流畅

### 5. 创新点呈现
- [ ] 研究贡献清晰
- [ ] 创新点突出
- [ ] 意义明确

## 检查结果

**总体评价**：通过 / 不通过

**发现的问题**：
1. ...
2. ...

**修改建议**：
...

## 检查人
AI Quality Inspector

## 检查时间
{_utcnow_iso()}
"""
    
    (stage_dir / "quality_report.md").write_text(quality_report, encoding="utf-8")
    
    return StageResult(
        stage=Stage.QUALITY_GATE,
        status=StageStatus.DONE,
        artifacts=("quality_report.md",),
        evidence_refs=("stage-14/quality_report.md",),
    )


# ---------------------------------------------------------------------------
# Phase G: 成果输出
# ---------------------------------------------------------------------------

def _execute_knowledge_archive(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段15: 知识归档"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    # 收集所有阶段的产物信息
    final_paper = _read_prior_artifact(run_dir, "paper_revised.md") or ""
    if not final_paper:
        final_paper = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "knowledge_archive")
        sp = _pm.for_stage(
            "knowledge_archive",
            evolution_overlay=_overlay,
            final_paper=final_paper,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        archive = resp.content
    else:
        archive = f"""# 研究归档材料

## 项目信息
- 项目名称：{config.project.name}
- 研究主题：{config.research.topic}
- 研究领域：{config.research.field}
- 论文类型：{config.research.paper_type}

## 研究过程记录

### 阶段1-2：研究立项
- 选题分析：stage-01/topic_analysis.md
- 问题分解：stage-02/problem_decomposition.md

### 阶段3-6：文献调研
- 检索策略：stage-03/search_strategy.md
- 文献收集：stage-04/literature_collection.md
- 文献筛选：stage-05/literature_screening.md
- 知识提取：stage-06/knowledge_extraction.md

### 阶段7-8：理论构建
- 文献综合：stage-07/literature_synthesis.md
- 论点生成：stage-08/hypothesis.md

### 阶段9：研究决策
- 研究设计：stage-09/research_decision.md

### 阶段10-13：论文写作
- 论文大纲：stage-10/paper_outline.md
- 论文初稿：stage-11/paper_draft.md
- 同行评议：stage-12/peer_review.md
- 论文修改：stage-13/paper_revised.md

### 阶段14：质量检查
- 质量报告：stage-14/quality_report.md

## 最终产出
- 论文终稿：stage-13/paper_revised.md

## 研究反思
[研究过程中的经验教训]

## 归档时间
{_utcnow_iso()}
"""
    
    (stage_dir / "archive.md").write_text(archive, encoding="utf-8")
    
    # 创建归档索引
    archive_index = {
        "project": config.project.name,
        "topic": config.research.topic,
        "field": config.research.field,
        "stages": list(range(1, 18)),
        "final_artifacts": [
            "stage-13/paper_revised.md",
            "stage-14/quality_report.md",
        ],
        "generated": _utcnow_iso(),
    }
    (stage_dir / "archive_index.json").write_text(
        json.dumps(archive_index, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    
    return StageResult(
        stage=Stage.KNOWLEDGE_ARCHIVE,
        status=StageStatus.DONE,
        artifacts=("archive.md", "archive_index.json"),
        evidence_refs=("stage-15/archive.md",),
    )


def _execute_export_publish(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段16: 导出发布"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    final_paper = _read_prior_artifact(run_dir, "paper_revised.md") or ""
    if not final_paper:
        final_paper = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    
    target_formats = ", ".join(config.export.formats)
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "export_publish")
        sp = _pm.for_stage(
            "export_publish",
            evolution_overlay=_overlay,
            final_paper=final_paper,
            target_format=target_formats,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        export_plan = resp.content
    else:
        export_plan = f"""# 导出发布方案

## 导出格式
- 目标格式：{target_formats}

## 文档结构
1. **封面**
   - 题目：{config.research.topic}
   - 作者信息
   - 学校/机构
   - 日期

2. **摘要页**
   - 中文摘要（{config.writing.abstract_length}字）
   - 中文关键词（{config.writing.keywords_count}个）
   {"- 英文摘要" if config.export.include_abstract_en else ""}
   {"- 英文关键词" if config.export.include_abstract_en else ""}

3. **目录**
   {"- 包含目录页" if config.export.include_toc else "- 不包含目录"}

4. **正文**
   - 完整论文内容

5. **参考文献**
   - 格式：{config.writing.citation_format}

6. **致谢**

## 生成文件清单
- paper_final.md（Markdown源码）
- paper_final.docx（Word文档）
- paper_final.pdf（PDF文档，如支持）

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "export_plan.md").write_text(export_plan, encoding="utf-8")
    
    # 复制最终论文到导出目录
    if final_paper:
        (stage_dir / "paper_final.md").write_text(final_paper, encoding="utf-8")
    
    return StageResult(
        stage=Stage.EXPORT_PUBLISH,
        status=StageStatus.DONE,
        artifacts=("export_plan.md", "paper_final.md"),
        evidence_refs=("stage-16/paper_final.md",),
    )


def _execute_citation_verify(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """阶段17: 引文验证"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    final_paper = _read_prior_artifact(run_dir, "paper_final.md") or ""
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "citation_verify")
        sp = _pm.for_stage(
            "citation_verify",
            evolution_overlay=_overlay,
            final_paper=final_paper,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        verification = resp.content
    else:
        verification = f"""# 引文验证报告

## 验证项目

### 1. 引用一致性检查
- [ ] 文中引用与参考文献列表一致
- [ ] 无遗漏引用
- [ ] 无多余条目

### 2. 格式规范性检查
- [ ] 符合{config.writing.citation_format}格式要求
- [ ] 作者姓名格式统一
- [ ] 年份、页码信息完整

### 3. 准确性检查
- [ ] 作者信息准确
- [ ] 出版年份准确
- [ ] 期刊/出版社信息准确

### 4. 完整性检查
- [ ] DOI/URL（如适用）
- [ ] 卷期页码完整

## 验证结果

**总体状态**：通过 / 需修正

**发现的问题**：
1. ...
2. ...

**修正建议**：
...

## 验证人
AI Citation Verifier

## 验证时间
{_utcnow_iso()}
"""
    
    (stage_dir / "citation_verification.md").write_text(verification, encoding="utf-8")
    
    return StageResult(
        stage=Stage.CITATION_VERIFY,
        status=StageStatus.DONE,
        artifacts=("citation_verification.md",),
        evidence_refs=("stage-17/citation_verification.md",),
    )


# ---------------------------------------------------------------------------
# 主执行函数
# ---------------------------------------------------------------------------

def execute_stage(
    stage: Stage,
    config: Any,
    run_dir: Path,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
) -> StageResult:
    """执行单个阶段"""
    stage_dir = run_dir / f"stage-{int(stage):02d}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取对应的执行函数
    stage_name = stage.name.lower()
    func_name = f"_execute_{stage_name}"
    func = globals().get(func_name)
    
    if func is None:
        logger.error(f"未找到阶段执行函数: {func_name}")
        return StageResult(
            stage=stage,
            status=StageStatus.FAILED,
            artifacts=(),
            error=f"未找到执行函数: {func_name}",
        )
    
    try:
        result = func(
            stage_dir=stage_dir,
            run_dir=run_dir,
            config=config,
            llm=llm,
            prompts=prompts,
        )
        
        # 写入阶段元数据
        project_name = getattr(config, 'project', None)
        if project_name and hasattr(project_name, 'name'):
            project_name = project_name.name
        else:
            project_name = 'default'
        _write_stage_meta(stage_dir, stage, project_name, result)
        
        return result
        
    except Exception as e:
        logger.exception(f"阶段 {stage_name} 执行失败")
        return StageResult(
            stage=stage,
            status=StageStatus.FAILED,
            artifacts=(),
            error=str(e),
        )


def run_pipeline(
    config: Any,
    run_dir: Path | None = None,
    *,
    llm: LLMClient | None = None,
    start_stage: Stage = Stage.TOPIC_INIT,
    end_stage: Stage | None = None,
    resume: bool = False,
) -> bool:
    """运行完整的论文生成流程"""
    from researchclaw.config_liberal_arts import LiberalArtsConfig
    
    if run_dir is None:
        run_dir = Path("./runs") / datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # 生成运行ID
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # 检查是否需要从检查点恢复
    if resume:
        resumed_stage = resume_from_checkpoint(run_dir)
        if resumed_stage is not None:
            logger.info(f"从检查点恢复: 从阶段 {int(resumed_stage)} 开始")
            start_stage = resumed_stage
    
    logger.info(f"开始文科论文生成流程: {config.research.topic}")
    logger.info(f"运行目录: {run_dir}")
    
    current_stage = start_stage
    
    while current_stage is not None:
        stage_name = STAGE_NAMES_CN.get(current_stage, current_stage.name)
        logger.info(f"执行阶段 {int(current_stage)}: {stage_name}")
        
        result = execute_stage(
            stage=current_stage,
            config=config,
            run_dir=run_dir,
            llm=llm,
        )
        
        if result.status == StageStatus.FAILED:
            logger.error(f"阶段 {stage_name} 失败: {result.error}")
            return False
        
        if result.status == StageStatus.DONE:
            logger.info(f"阶段 {stage_name} 完成")
            # 写入检查点
            _write_checkpoint(run_dir, current_stage, run_id)
        
        # 检查是否需要人工审核
        if result.status == StageStatus.BLOCKED_APPROVAL:
            logger.info(f"阶段 {stage_name} 等待人工审核")
            # 写入检查点，以便后续恢复
            _write_checkpoint(run_dir, current_stage, run_id)
            # 这里可以添加等待审核的逻辑
            break
        
        # 处理决策
        if result.decision == "pivot":
            logger.info("决策: 转向新方向")
            # 回到早期阶段
            current_stage = Stage.HYPOTHESIS_GEN
            continue
        elif result.decision == "refine":
            logger.info("决策: 调整研究设计")
            # 回到研究设计阶段
            current_stage = Stage.SYNTHESIS
            continue
        
        # 进入下一阶段
        current_stage = NEXT_STAGE.get(current_stage)
        
        # 检查是否到达结束阶段
        if end_stage is not None and current_stage == end_stage:
            break
    
    logger.info("文科论文生成流程完成")
    return True
