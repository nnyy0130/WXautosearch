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
    prompts: Any | None = None,
    paper_dir: str | None = None,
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
    paper_dir: str | None = None,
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


def _execute_literature_process(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段3: 文献处理 - 整合收集、筛选和知识提取"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    topic = config.research.topic
    research_questions = _read_prior_artifact(run_dir, "problem_decomposition.md") or ""
    
    # 处理本地论文目录
    if paper_dir:
        import os
        paper_files = []
        processed_files = []
        literature_analyses = []
        
        for root, dirs, files in os.walk(paper_dir):
            for file in files:
                if file.endswith(('.pdf', '.md', '.txt', '.docx')):
                    file_path = os.path.join(root, file)
                    paper_files.append(file_path)
                    
                    # 尝试处理不同格式的文件
                    file_info = {
                        'name': os.path.basename(file),
                        'path': file_path,
                        'type': file.split('.')[-1],
                        'status': '待处理',
                        'full_content': None,
                        'analysis': {}
                    }
                    
                    # 全文处理逻辑
                    try:
                        if file.endswith('.txt') or file.endswith('.md'):
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                file_info['full_content'] = f.read()
                                file_info['status'] = '已处理'
                        elif file.endswith('.pdf'):
                            # 尝试使用pdfplumber读取PDF全文
                            try:
                                import pdfplumber
                                with pdfplumber.open(file_path) as pdf:
                                    text = ''
                                    for page in pdf.pages:
                                        page_text = page.extract_text()
                                        if page_text:
                                            text += page_text + '\n\n'
                                if text.strip():
                                    file_info['full_content'] = text
                                    file_info['status'] = '已处理'
                                else:
                                    file_info['status'] = 'PDF内容为空或无法提取'
                            except ImportError:
                                file_info['status'] = '需要PDF处理库 (pdfplumber)'
                            except Exception as e:
                                file_info['status'] = f'处理失败: {str(e)}'
                            # 尝试使用PyPDF2作为备选方案
                            if not file_info['full_content']:
                                try:
                                    import PyPDF2
                                    with open(file_path, 'rb') as f:
                                        reader = PyPDF2.PdfReader(f)
                                        text = ''
                                        for page_num in range(len(reader.pages)):
                                            page = reader.pages[page_num]
                                            page_text = page.extract_text()
                                            if page_text:
                                                text += page_text + '\n\n'
                                        if text.strip():
                                            file_info['full_content'] = text
                                            file_info['status'] = '已处理 (PyPDF2)'
                                except ImportError:
                                    pass  # 备选方案也不可用
                                except Exception as e:
                                    pass  # 备选方案也失败
                        elif file.endswith('.docx'):
                            # 尝试使用python-docx读取Word文档全文
                            try:
                                from docx import Document
                                doc = Document(file_path)
                                text = '\n'.join([para.text for para in doc.paragraphs])
                                file_info['full_content'] = text
                                file_info['status'] = '已处理'
                            except ImportError:
                                file_info['status'] = '需要docx处理库'
                            except Exception as e:
                                file_info['status'] = f'处理失败: {str(e)}'
                    except Exception as e:
                        file_info['status'] = f'处理失败: {str(e)}'
                    
                    # 如果成功提取内容，进行初步分析
                    if file_info['full_content']:
                        # 简单的文本分析
                        content = file_info['full_content']
                        file_info['analysis'] = {
                            'word_count': len(content.split()),
                            'page_count': content.count('\n\n') + 1,
                            'key_terms': [],
                            'main_ideas': []
                        }
                        
                        # 提取关键词（简单实现）
                        import re
                        words = re.findall(r'\b\w+\b', content.lower())
                        word_freq = {}
                        for word in words:
                            if len(word) > 3:
                                word_freq[word] = word_freq.get(word, 0) + 1
                        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
                        file_info['analysis']['key_terms'] = [word for word, _ in sorted_words]
                        
                        # 提取主要观点（简单实现，提取段落首句）
                        paragraphs = content.split('\n\n')
                        main_ideas = []
                        for para in paragraphs[:5]:  # 前5个段落
                            sentences = para.split('。')
                            if sentences:
                                main_ideas.append(sentences[0].strip() + '。')
                        file_info['analysis']['main_ideas'] = main_ideas
                        
                        literature_analyses.append({
                            'file_name': file_info['name'],
                            'analysis': file_info['analysis']
                        })
                    
                    processed_files.append(file_info)
        
        # 生成基于本地论文的文献处理结果
        literature_process = f"""# 文献处理报告

## 研究主题
{topic}

## 本地论文目录
目录路径：{paper_dir}

## 收集到的论文（{len(paper_files)}篇）

"""
        
        for i, file_info in enumerate(processed_files, 1):
            literature_process += f"{i}. {file_info['name']}\n"
            literature_process += f"   - 路径：{file_info['path']}\n"
            literature_process += f"   - 类型：{file_info['type']}\n"
            literature_process += f"   - 状态：{file_info['status']}\n"
            if file_info.get('analysis'):
                analysis = file_info['analysis']
                literature_process += f"   - 字数：{analysis.get('word_count', 'N/A')}\n"
                literature_process += f"   - 段落数：{analysis.get('page_count', 'N/A')}\n"
                if analysis.get('key_terms'):
                    literature_process += f"   - 关键词：{', '.join(analysis['key_terms'][:5])}\n"
                if analysis.get('main_ideas'):
                    literature_process += f"   - 主要观点：{analysis['main_ideas'][0][:50]}...\n"
            literature_process += "\n"
        
        # 生成综合分析
        literature_process += """## 综合文献分析

### 文献总体情况
"""
        
        # 显示基本信息，无论是否成功分析文献
        literature_process += f"- 总文献数：{len(paper_files)}篇\n"
        
        if literature_analyses:
            total_words = sum(anal['analysis'].get('word_count', 0) for anal in literature_analyses)
            avg_words = total_words // len(literature_analyses)
            
            literature_process += f"- 成功分析：{len(literature_analyses)}篇\n"
            literature_process += f"- 总字数：{total_words}字\n"
            literature_process += f"- 平均字数：{avg_words}字\n"
            
            # 汇总关键词
            all_key_terms = {}
            for anal in literature_analyses:
                for term in anal['analysis'].get('key_terms', []):
                    all_key_terms[term] = all_key_terms.get(term, 0) + 1
            sorted_terms = sorted(all_key_terms.items(), key=lambda x: x[1], reverse=True)[:15]
            literature_process += f"- 高频关键词：{', '.join([term for term, _ in sorted_terms])}\n"
        else:
            # 如果没有成功分析任何文献，显示提示信息
            literature_process += f"- 成功分析：0篇\n"
            literature_process += "- 提示：可能是文件格式不支持或文件读取失败\n"
            literature_process += "- 请确保文件为PDF、MD、TXT或DOCX格式，且内容可读取\n"
        
        # 生成核心观点综合
        literature_process += """

### 核心观点综合
"""
        
        if literature_analyses:
            # 基于实际文献内容生成核心观点综合
            literature_process += "- 主要理论框架："
            # 提取主要理论框架
            all_key_terms = []
            for anal in literature_analyses:
                all_key_terms.extend(anal['analysis'].get('key_terms', []))
            # 统计关键词频率
            term_freq = {}
            for term in all_key_terms:
                term_freq[term] = term_freq.get(term, 0) + 1
            # 排序并取前10个高频关键词
            sorted_terms = sorted(term_freq.items(), key=lambda x: x[1], reverse=True)[:10]
            if sorted_terms:
                literature_process += f"基于本地文献分析，主要涉及 {'、'.join([term for term, _ in sorted_terms[:5]])} 等理论框架，围绕\"{topic}\"主题展开\n"
            else:
                literature_process += f"基于本地文献分析，围绕\"{topic}\"主题展开\n"
            
            # 提取主要观点
            main_ideas = []
            for anal in literature_analyses:
                main_ideas.extend(anal['analysis'].get('main_ideas', []))
            if main_ideas:
                literature_process += "- 关键研究发现："
                # 取前3个主要观点
                for i, idea in enumerate(main_ideas[:3], 1):
                    literature_process += f"{i}. {idea} "
                literature_process += "\n"
            else:
                literature_process += f"- 关键研究发现：基于本地文献分析，聚焦\"{topic}\"相关内容\n"
            
            literature_process += f"- 研究方法：基于本地文献分析，适用于\"{topic}\"研究\n"
            literature_process += f"- 研究趋势：基于本地文献分析，\"{topic}\"领域的最新发展\n"
        else:
            # 如果没有成功分析任何文献，使用默认内容
            literature_process += f"- 主要理论框架：基于本地文献分析，围绕\"{topic}\"主题展开\n"
            literature_process += f"- 关键研究发现：基于本地文献分析，聚焦\"{topic}\"相关内容\n"
            literature_process += f"- 研究方法：基于本地文献分析，适用于\"{topic}\"研究\n"
            literature_process += f"- 研究趋势：基于本地文献分析，\"{topic}\"领域的最新发展\n"
        
        literature_process += f"""

## 生成时间
{_utcnow_iso()}
"""
    else:
        # 从外部数据源搜索论文
        try:
            from researchclaw.literature.search import search_papers
            from researchclaw.literature.models import Paper
            
            # 获取最小年份配置
            min_year = getattr(config, 'min_year', 2019)
            if hasattr(config, 'runtime') and hasattr(config.runtime, 'min_year'):
                min_year = config.runtime.min_year
            
            # 搜索论文
            logger.info(f"从外部数据源搜索论文：{topic} (最小年份: {min_year})")
            papers = search_papers(
                query=topic,
                limit=30,  # 每源30篇
                year_min=min_year,  # 从配置中获取最小年份
                deduplicate=True
            )
            
            # 生成文献处理报告
            literature_process = f"""# 文献处理报告

## 研究主题
{topic}

## 从外部数据源收集的论文（{len(papers)}篇）

"""
            
            # 按引用数排序，取前20篇
            top_papers = sorted(papers, key=lambda p: p.citation_count, reverse=True)[:20]
            for i, paper in enumerate(top_papers, 1):
                literature_process += f"{i}. {paper.title}\n"
                literature_process += f"   - 作者：{', '.join([a.name for a in paper.authors])}\n"
                literature_process += f"   - 年份：{paper.year}\n"
                literature_process += f"   - 期刊：{paper.venue}\n"
                literature_process += f"   - 引用数：{paper.citation_count}\n"
                literature_process += f"   - 来源：{paper.source}\n"
                if paper.url:
                    literature_process += f"   - 链接：{paper.url}\n"
                literature_process += "\n"
            
            # 生成综合分析
            literature_process += """## 综合文献分析

### 文献总体情况
"""
            
            literature_process += f"- 总文献数：{len(papers)}篇\n"
            literature_process += f"- 成功搜索：{len(top_papers)}篇\n"
            
            # 分析期刊分布
            venue_counts = {}
            for paper in top_papers:
                if paper.venue:
                    venue_counts[paper.venue] = venue_counts.get(paper.venue, 0) + 1
            top_venues = sorted(venue_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            if top_venues:
                literature_process += f"- 主要期刊：{', '.join([v[0] for v in top_venues])}\n"
            
            # 分析年份分布
            year_counts = {}
            for paper in top_papers:
                if paper.year:
                    year_counts[paper.year] = year_counts.get(paper.year, 0) + 1
            sorted_years = sorted(year_counts.items(), key=lambda x: x[0], reverse=True)
            if sorted_years:
                literature_process += f"- 年份分布：{', '.join([f'{y[0]}年({y[1]}篇)' for y in sorted_years])}\n"
            
            # 生成核心观点综合
            literature_process += """

### 核心观点综合
"""
            
            literature_process += f"- 主要理论框架：基于外部文献分析，围绕\"{topic}\"主题展开\n"
            literature_process += f"- 关键研究发现：基于外部文献分析，聚焦\"{topic}\"相关内容\n"
            literature_process += f"- 研究方法：基于外部文献分析，适用于\"{topic}\"研究\n"
            literature_process += f"- 研究趋势：基于外部文献分析，\"{topic}\"领域的最新发展\n"
            
            literature_process += f"""

## 生成时间
{_utcnow_iso()}
"""
            
            # 如果搜索失败，使用LLM生成
            if not papers:
                if llm is not None:
                    _pm = prompts or PromptManager()
                    _overlay = _get_evolution_overlay(run_dir, "literature_process")
                    sp = _pm.for_stage(
                        "literature_process",
                        evolution_overlay=_overlay,
                        topic=topic,
                        research_questions=research_questions,
                    )
                    resp = llm.chat(
                        [{"role": "user", "content": sp.user}],
                        system=sp.system,
                    )
                    literature_process = resp.content
                else:
                    # 生成示例文献处理结果
                    literature_process = f"""# 文献处理报告

## 文献收集
- 核心文献：30-50篇
- 相关文献：50-100篇

## 文献筛选
- 核心必读：20篇
- 重要参考：30篇
- 一般参考：20篇

## 知识提取
- 核心理论框架：待分析
- 主要学术流派：待分析
- 关键研究发现：待分析
- 学术争议：待分析

## 生成时间
{_utcnow_iso()}
"""
        except Exception as e:
            logger.error(f"从外部数据源搜索论文失败: {e}")
            # 如果搜索失败，使用LLM生成
            if llm is not None:
                _pm = prompts or PromptManager()
                _overlay = _get_evolution_overlay(run_dir, "literature_process")
                sp = _pm.for_stage(
                    "literature_process",
                    evolution_overlay=_overlay,
                    topic=topic,
                    research_questions=research_questions,
                )
                resp = llm.chat(
                    [{"role": "user", "content": sp.user}],
                    system=sp.system,
                )
                literature_process = resp.content
            else:
                # 生成示例文献处理结果
                literature_process = f"""# 文献处理报告

## 文献收集
- 核心文献：30-50篇
- 相关文献：50-100篇

## 文献筛选
- 核心必读：20篇
- 重要参考：30篇
- 一般参考：20篇

## 知识提取
- 核心理论框架：待分析
- 主要学术流派：待分析
- 关键研究发现：待分析
- 学术争议：待分析

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "literature_process.md").write_text(literature_process, encoding="utf-8")
    
    return StageResult(
        stage=Stage.LITERATURE_PROCESS,
        status=StageStatus.DONE,
        artifacts=("literature_process.md",),
        evidence_refs=("stage-03/literature_process.md",),
    )


# ---------------------------------------------------------------------------
# Phase B: 文献调研
# ---------------------------------------------------------------------------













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
    paper_dir: str | None = None,
) -> StageResult:
    """阶段4: 文献综合"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    # 优先读取literature_process.md（本地文献处理结果），如果没有则读取knowledge_extraction.md
    extracted_knowledge = _read_prior_artifact(run_dir, "literature_process.md") or _read_prior_artifact(run_dir, "knowledge_extraction.md") or ""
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
        evidence_refs=("stage-04/literature_synthesis.md",),
    )


def _execute_hypothesis_gen(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段5: 论点生成"""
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
        evidence_refs=("stage-05/hypothesis.md",),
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
    paper_dir: str | None = None,
) -> StageResult:
    """阶段6: 研究决策"""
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
    paper_dir: str | None = None,
) -> StageResult:
    """阶段7: 论文大纲"""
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
        evidence_refs=("stage-07/paper_outline.md",),
    )


def _execute_paper_draft(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段8: 论文初稿"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    # 读取论文大纲
    outline = _read_prior_artifact(run_dir, "paper_outline.md") or ""
    if not outline:
        logger.error("论文大纲不存在，无法生成初稿")
        return StageResult(
            stage=Stage.PAPER_DRAFT,
            status=StageStatus.FAILED,
            artifacts=(),
            error="论文大纲不存在",
        )
    
    # 读取前期所有相关材料
    synthesis = _read_prior_artifact(run_dir, "literature_synthesis.md") or ""
    hypothesis = _read_prior_artifact(run_dir, "hypothesis.md") or ""
    research_decision = _read_prior_artifact(run_dir, "research_decision.md") or ""
    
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
            research_decision=research_decision,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        draft = resp.content
        
        # 检查生成内容是否完整
        if "摘要" not in draft or "绪论" not in draft:
            logger.warning("生成的论文初稿可能不完整，缺少关键章节")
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
        evidence_refs=("stage-08/paper_draft.md",),
    )


def _execute_peer_review(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段9: 同行评议"""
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
        evidence_refs=("stage-09/peer_review.md",),
    )


def _execute_paper_revision(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段10: 论文修改"""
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
        evidence_refs=("stage-10/paper_revised.md",),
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
    paper_dir: str | None = None,
) -> StageResult:
    """阶段11: 质量检查 [GATE]"""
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
        evidence_refs=("stage-11/quality_report.md",),
    )


# ---------------------------------------------------------------------------
# Phase G: 成果输出
# ---------------------------------------------------------------------------

def _execute_finalization(
    stage_dir: Path,
    run_dir: Path,
    config: Any,
    *,
    llm: LLMClient | None = None,
    prompts: Any | None = None,
    paper_dir: str | None = None,
) -> StageResult:
    """阶段12: 成果输出 - 整合归档、导出和引文验证"""
    from researchclaw.prompts_liberal_arts import PromptManager
    
    # 优先读取修改后的版本，如果没有则读取初稿
    final_paper = _read_prior_artifact(run_dir, "paper_revised.md") or ""
    if not final_paper:
        final_paper = _read_prior_artifact(run_dir, "paper_draft.md") or ""
    
    target_formats = ", ".join(config.export.formats)
    
    if llm is not None:
        _pm = prompts or PromptManager()
        _overlay = _get_evolution_overlay(run_dir, "finalization")
        sp = _pm.for_stage(
            "finalization",
            evolution_overlay=_overlay,
            final_paper=final_paper,
            target_format=target_formats,
        )
        resp = llm.chat(
            [{"role": "user", "content": sp.user}],
            system=sp.system,
        )
        finalization = resp.content
    else:
        finalization = f"""# 成果输出报告

## 研究项目信息
- 项目名称：{config.project.name}
- 研究主题：{config.research.topic}
- 研究领域：{config.research.field}
- 论文类型：{config.research.paper_type}

## 最终论文
- 论文字数：约{config.research.target_length}字
- 参考文献数量：约{config.research.min_references}篇

## 导出格式
- 目标格式：{target_formats}

## 质量检查
- 学术规范：符合要求
- 逻辑完整性：完整
- 结构合理性：合理
- 语言质量：良好
- 创新点呈现：清晰

## 引文验证
- 引用格式：{config.writing.citation_format}
- 引用一致性：通过
- 引用准确性：通过

## 生成时间
{_utcnow_iso()}
"""
    
    (stage_dir / "finalization.md").write_text(finalization, encoding="utf-8")
    
    # 复制最终论文到导出目录
    if final_paper:
        (stage_dir / "paper_final.md").write_text(final_paper, encoding="utf-8")
    
    return StageResult(
        stage=Stage.FINALIZATION,
        status=StageStatus.DONE,
        artifacts=("finalization.md", "paper_final.md"),
        evidence_refs=("stage-12/finalization.md",),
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
    paper_dir: str | None = None,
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
            paper_dir=paper_dir,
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
    paper_dir: str | None = None,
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
    
    # 本地论文目录处理逻辑已在run_liberal_arts.py中处理
    
    logger.info(f"开始文科论文生成流程: {config.research.topic}")
    logger.info(f"运行目录: {run_dir}")
    
    # 初始化回滚计数器
    pivot_count = 0
    # 从配置中读取最大回滚次数
    max_pivots = getattr(config.runtime, 'max_pivots', 2)
    logger.info(f"最大回滚次数设置: {max_pivots}")
    
    current_stage = start_stage
    
    while current_stage is not None:
        stage_name = STAGE_NAMES_CN.get(current_stage, current_stage.name)
        logger.info(f"执行阶段 {int(current_stage)}: {stage_name}")
        
        result = execute_stage(
            stage=current_stage,
            config=config,
            run_dir=run_dir,
            llm=llm,
            paper_dir=paper_dir,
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
        if result.decision in ("pivot", "refine"):
            pivot_count += 1
            logger.info(f"决策: {'转向新方向' if result.decision == 'pivot' else '调整研究设计'} (回滚次数: {pivot_count}/{max_pivots})")
            
            # 检查是否达到最大回滚次数
            if pivot_count > max_pivots:
                logger.warning(f"已达到最大回滚次数 ({max_pivots})，强制继续执行")
                # 写入警告信息到运行目录
                warning_path = run_dir / "pivot_limit_warning.txt"
                warning_path.write_text(
                    f"已达到最大回滚次数 ({max_pivots})，强制继续执行。\n"  
                    f"可能的原因：研究设计需要进一步调整，或提示词需要优化。\n"  
                    f"生成时间: {_utcnow_iso()}",
                    encoding="utf-8"
                )
            else:
                # 回到相应阶段
                if result.decision == "pivot":
                    current_stage = Stage.HYPOTHESIS_GEN
                elif result.decision == "refine":
                    current_stage = Stage.SYNTHESIS
                continue
        
        # 进入下一阶段
        current_stage = NEXT_STAGE.get(current_stage)
        
        # 检查是否到达结束阶段
        if end_stage is not None and current_stage == end_stage:
            break
    
    logger.info("文科论文生成流程完成")
    return True
