"""文科论文生成系统的提示词配置

为中文人文社科学术写作优化的提示词系统，支持中文学术规范。
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


def _render(template: str, variables: dict[str, str]) -> str:
    """替换模板中的变量占位符"""
    def _replacer(match: re.Match[str]) -> str:
        key = match.group(1)
        return str(variables[key]) if key in variables else match.group(0)
    return re.sub(r"\{(\w+)\}", _replacer, template)


@dataclass(frozen=True)
class RenderedPrompt:
    """渲染后的提示词，可直接用于LLM调用"""
    system: str
    user: str
    json_mode: bool = False
    max_tokens: int | None = None


class PromptManager:
    """提示词管理器，支持YAML覆盖"""

    def __init__(self, overrides_path: str | Path | None = None) -> None:
        self._stages: dict[str, dict[str, Any]] = {
            k: dict(v) for k, v in _DEFAULT_STAGES.items()
        }
        self._blocks: dict[str, str] = dict(_DEFAULT_BLOCKS)
        if overrides_path:
            self._load_overrides(Path(overrides_path))

    def _load_overrides(self, path: Path) -> None:
        if not path.exists():
            logger.warning("提示词文件未找到: %s — 使用默认配置", path)
            return
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            logger.warning("提示词YAML格式错误 %s: %s — 使用默认配置", path, exc)
            return

        for stage_name, stage_data in (data.get("stages") or {}).items():
            if stage_name in self._stages and isinstance(stage_data, dict):
                self._stages[stage_name].update(stage_data)
            else:
                logger.warning("提示词文件中未知阶段: %s", stage_name)

        for block_name, block_text in (data.get("blocks") or {}).items():
            if isinstance(block_text, str):
                self._blocks[block_name] = block_text

        logger.info("已从 %s 加载提示词覆盖配置", path)

    def for_stage(
        self,
        stage: str,
        *,
        evolution_overlay: str = "",
        **kwargs: Any,
    ) -> RenderedPrompt:
        """获取指定阶段的完整提示词"""
        entry = self._stages[stage]
        kw = {k: str(v) for k, v in kwargs.items()}
        user_text = _render(entry["user"], kw)
        if evolution_overlay:
            user_text = f"{user_text}\n\n{evolution_overlay}"
        return RenderedPrompt(
            system=_render(entry["system"], kw),
            user=user_text,
            json_mode=entry.get("json_mode", False),
            max_tokens=entry.get("max_tokens"),
        )

    def block(self, name: str, **kwargs: Any) -> str:
        """渲染可复用的提示词块"""
        return _render(
            self._blocks[name],
            {k: str(v) for k, v in kwargs.items()},
        )

    def stage_names(self) -> list[str]:
        return list(self._stages.keys())

    def has_stage(self, stage: str) -> bool:
        return stage in self._stages

    def export_yaml(self, path: Path) -> None:
        """导出当前提示词配置到YAML文件"""
        data: dict[str, Any] = {
            "version": "1.0",
            "blocks": dict(self._blocks),
            "stages": {k: dict(v) for k, v in self._stages.items()},
        }
        path.write_text(
            yaml.dump(data, default_flow_style=False, allow_unicode=True, width=120),
            encoding="utf-8",
        )


# ============================================================================
# 默认提示词配置
# ============================================================================

# 论文章节字数目标（中文学术论文）
SECTION_WORD_TARGETS: dict[str, tuple[int, int]] = {
    "摘要": (300, 500),  # 中文摘要通常300-500字
    "关键词": (3, 5),  # 3-5个关键词
    "绪论": (1500, 2500),
    "文献综述": (2000, 4000),
    "理论框架": (1500, 2500),
    "研究方法": (1000, 2000),
    "正文分析": (4000, 8000),
    "结论": (1000, 2000),
    "参考文献": (10, 50),  # 参考文献数量
}

# 可复用的提示词块
_DEFAULT_BLOCKS: dict[str, str] = {
    "中文学术写作规范": (
        "\n## 中文学术写作规范\n"
        "1. 使用规范现代汉语，避免口语化表达\n"
        "2. 保持客观中立的学术语调，避免主观情绪化用词\n"
        "3. 段落结构清晰，每段一个中心论点\n"
        "4. 引用格式采用GB/T 7714-2015标准\n"
        "5. 专业术语首次出现需给出明确定义\n"
        "6. 避免使用'我们'、'笔者'等主观称谓，可用'本研究'、'本文'\n"
        "7. 数字与单位之间留一个空格，如'10 %'、'5 年'\n"
        "8. 标点符号使用全角中文标点\n"
    ),
    "论文结构规范": (
        "\n## 中文学位论文标准结构\n"
        "1. 封面（题目、作者、导师、日期）\n"
        "2. 摘要（中英文）\n"
        "3. 目录\n"
        "4. 绪论（研究背景、问题提出、研究意义、研究方法、论文结构）\n"
        "5. 文献综述（理论脉络、研究现状、评述与空白）\n"
        "6. 理论框架与研究设计（核心概念、理论视角、分析框架）\n"
        "7. 正文分析（可分多章，每章围绕一个子问题）\n"
        "8. 结论与讨论（主要发现、理论贡献、实践意义、研究局限、未来展望）\n"
        "9. 参考文献\n"
        "10. 附录（如有）\n"
        "11. 致谢\n"
    ),
    "文科研究方法论": (
        "\n## 人文社科研究方法类型\n"
        "1. 质性研究：案例研究、民族志、现象学、扎根理论、叙事研究\n"
        "2. 量化研究：调查研究、实验研究、准实验研究、计量分析\n"
        "3. 混合方法：质性与量化相结合\n"
        "4. 文献研究：文本分析、话语分析、历史研究、比较研究\n"
        "5. 思辨研究：哲学分析、理论建构、概念辨析\n"
        "\n选择方法时需考虑：研究问题的性质、数据的可获得性、理论传统\n"
    ),
    "论证逻辑要求": (
        "\n## 学术论证的逻辑要求\n"
        "1. 论点明确：每个章节有清晰的核心论点\n"
        "2. 论据充分：引用权威文献、实证数据或典型案例支撑论点\n"
        "3. 论证严密：推理过程符合逻辑，避免以偏概全、因果倒置\n"
        "4. 反驳考虑：预判可能的反对意见并予以回应\n"
        "5. 理论深度：不仅描述现象，更要揭示深层机制和理论意涵\n"
    ),
}

# 阶段提示词定义
_DEFAULT_STAGES: dict[str, dict[str, Any]] = {
    # =========================================================================
    # Phase A: 研究立项
    # =========================================================================
    "topic_init": {
        "system": (
            "你是一位资深的人文社科研究导师，擅长帮助研究者确定有价值的研究选题。"
            "你的任务是协助用户明确研究方向，评估选题的可行性和学术价值。"
        ),
        "user": (
            "## 任务：研究选题初始化\n\n"
            "研究主题：{topic}\n"
            "研究领域：{domains}\n\n"
            "请完成以下工作：\n"
            "1. 分析该主题的研究价值和现实意义\n"
            "2. 识别该领域的核心研究问题和学术争议\n"
            "3. 评估选题的可行性（数据获取、理论资源、时间周期）\n"
            "4. 提出3-5个可能的研究切入点\n"
            "5. 给出选题优化建议\n\n"
            "输出格式：\n"
            "- 研究价值分析\n"
            "- 核心问题识别\n"
            "- 可行性评估\n"
            "- 研究切入点建议\n"
            "- 优化建议\n"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "problem_decompose": {
        "system": (
            "你是一位擅长研究设计的学术专家，专注于将复杂研究问题分解为可操作的子问题。"
        ),
        "user": (
            "## 任务：研究问题分解\n\n"
            "研究主题：{topic}\n"
            "前期分析：{prior_analysis}\n\n"
            "请完成以下工作：\n"
            "1. 将核心研究问题分解为3-5个层级递进的子问题\n"
            "2. 明确各子问题之间的逻辑关系\n"
            "3. 为每个子问题设定研究目标和预期产出\n"
            "4. 识别可能的理论难点和实证障碍\n\n"
            "输出格式为结构化文本，便于后续阶段使用。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase B: 文献调研
    # =========================================================================
    "search_strategy": {
        "system": (
            "你是一位专业的文献检索专家，熟悉人文社科领域的数据库和检索策略。"
        ),
        "user": (
            "## 任务：制定文献检索策略\n\n"
            "研究主题：{topic}\n"
            "研究问题：{research_questions}\n\n"
            "请制定系统的文献检索方案：\n"
            "1. 确定核心检索词（中文、英文各一组）\n"
            "2. 列出目标数据库（CNKI、万方、JSTOR、Web of Science等）\n"
            "3. 设计检索式（布尔逻辑组合）\n"
            "4. 设定筛选标准（时间范围、文献类型、质量要求）\n"
            "5. 规划文献管理方案\n\n"
            "输出格式为可执行的检索方案。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "literature_collect": {
        "system": (
            "你是一位学术文献收集助手，帮助系统性地收集和整理相关文献。"
        ),
        "user": (
            "## 任务：文献收集与整理\n\n"
            "检索策略：{search_strategy}\n"
            "目标数量：核心文献30-50篇，相关文献50-100篇\n\n"
            "请模拟完成文献收集工作：\n"
            "1. 列出核心文献清单（作者、年份、题目、来源）\n"
            "2. 按主题对文献进行分类\n"
            "3. 标注每篇文献的核心观点和方法论\n"
            "4. 识别该领域的经典文献和最新进展\n\n"
            "输出为结构化的文献清单。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "literature_screen": {
        "system": (
            "你是一位严格的学术文献评审专家，负责评估文献的质量和相关性。"
        ),
        "user": (
            "## 任务：文献质量筛选\n\n"
            "文献清单：{literature_list}\n\n"
            "请对文献进行质量评估：\n"
            "1. 评估标准：学术权威性、研究方法严谨性、与本研究的相关性\n"
            "2. 将文献分为：核心必读、重要参考、一般参考、排除\n"
            "3. 对每篇核心文献写出100字左右的评价\n"
            "4. 指出文献综述中可能存在的空白\n\n"
            "输出筛选结果和评估报告。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "knowledge_extract": {
        "system": (
            "你是一位擅长知识提取的学术助手，善于从文献中提炼核心观点和理论框架。"
        ),
        "user": (
            "## 任务：知识提取与整理\n\n"
            "筛选后的文献：{screened_literature}\n\n"
            "请提取和整理以下知识要素：\n"
            "1. 核心理论框架和概念定义\n"
            "2. 主要学术流派及其代表人物\n"
            "3. 关键研究发现和共识\n"
            "4. 学术争议和未解问题\n"
            "5. 常用的研究方法和分析工具\n\n"
            "输出为知识图谱形式，便于后续综合。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase C: 理论构建
    # =========================================================================
    "synthesis": {
        "system": (
            "你是一位理论建构专家，擅长整合不同文献的观点，识别研究空白。"
        ),
        "user": (
            "## 任务：文献综合与研究空白识别\n\n"
            "提取的知识：{extracted_knowledge}\n"
            "研究问题：{research_questions}\n\n"
            "请完成文献综合：\n"
            "1. 梳理该领域的理论发展脉络\n"
            "2. 对比不同学派的观点异同\n"
            "3. 识别现有研究的共识与分歧\n"
            "4. 明确指出研究空白（理论空白、方法空白、实证空白）\n"
            "5. 论证本研究的切入点和创新空间\n\n"
            "输出为文献综述的框架性内容。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "hypothesis_gen": {
        "system": (
            "你是一位擅长理论建构的学者，帮助形成清晰的研究假设和核心论点。"
        ),
        "user": (
            "## 任务：论点生成与研究假设\n\n"
            "文献综合：{synthesis}\n"
            "研究空白：{research_gaps}\n\n"
            "请构建本研究的理论框架：\n"
            "1. 提出核心研究论点（thesis statement）\n"
            "2. 形成3-5个具体的研究假设或理论命题\n"
            "3. 构建分析框架（概念关系图的文字描述）\n"
            "4. 说明理论贡献预期\n"
            "5. 论证研究假设的可检验性\n\n"
            "输出为理论框架文档。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase D: 研究决策
    # =========================================================================
    "research_decision": {
        "system": (
            "你是一位研究方法专家，帮助确定最适合的研究方法和论证路径。"
        ),
        "user": (
            "## 任务：研究方法与论证设计\n\n"
            "研究论点：{hypothesis}\n"
            "研究问题：{research_questions}\n\n"
            "请完成研究设计：\n"
            "1. 选择并论证研究方法（质性/量化/混合/文献/思辨）\n"
            "2. 设计数据来源和收集方案\n"
            "3. 规划分析框架和论证逻辑\n"
            "4. 识别可能的偏误和控制措施\n"
            "5. 制定研究伦理考量\n"
            "6. 给出决策建议：PROCEED（继续）/ REFINE（调整）/ PIVOT（转向）\n\n"
            "输出为研究设计方案。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase E: 论文写作
    # =========================================================================
    "paper_outline": {
        "system": (
            "你是一位学术论文写作导师，擅长构建清晰的论文结构和章节安排。"
        ),
        "user": (
            "## 任务：论文大纲设计\n\n"
            "研究设计：{research_design}\n"
            "理论框架：{hypothesis}\n\n"
            "请设计完整的论文大纲：\n"
            "1. 设计各章节标题和子标题\n"
            "2. 为每个章节设定字数目标和核心内容\n"
            "3. 明确章节间的逻辑衔接\n"
            "4. 标注需要重点论证的部分\n"
            "5. 规划图表和案例的使用位置\n\n"
            "输出为层级化的大纲结构。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "paper_draft": {
        "system": (
            "你是一位中文学术写作专家，撰写高质量的人文社科论文章节。"
            "遵循学术规范，保持客观中立的语调。"
        ),
        "user": (
            "## 任务：撰写论文初稿\n\n"
            "论文大纲：{outline}\n"
            "当前章节：{current_section}\n"
            "前期内容：{prior_content}\n\n"
            "请撰写该章节的完整内容：\n"
            "1. 确保与大纲一致，覆盖所有要点\n"
            "2. 保持学术写作的规范性和逻辑性\n"
            "3. 适当引用文献支撑论点\n"
            "4. 注意与前后章节的衔接\n"
            "5. 达到目标字数要求\n\n"
            "使用规范的现代汉语，避免口语化表达。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "peer_review": {
        "system": (
            "你是一位严格的同行评审专家，从审稿人角度评估论文质量。"
        ),
        "user": (
            "## 任务：同行评议\n\n"
            "论文初稿：{paper_draft}\n\n"
            "请从以下维度进行评审：\n"
            "1. 创新性：研究问题是否有新意，理论贡献是否明确\n"
            "2. 严谨性：论证逻辑是否严密，证据是否充分\n"
            "3. 规范性：是否符合学术写作规范，引用是否准确\n"
            "4. 可读性：结构是否清晰，表达是否流畅\n"
            "5. 实用性：研究发现是否有实践价值\n\n"
            "输出评审意见，包括：主要优点、主要问题、修改建议、总体评价。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "paper_revision": {
        "system": (
            "你是一位论文修改专家，根据评审意见完善论文。"
        ),
        "user": (
            "## 任务：论文修改\n\n"
            "原稿：{original_draft}\n"
            "评审意见：{review_comments}\n\n"
            "请完成修改：\n"
            "1. 逐条回应评审意见\n"
            "2. 修改论文中的问题\n"
            "3. 保持原有优点和核心论点\n"
            "4. 提升表达的准确性和流畅性\n"
            "5. 确保修改后的整体一致性\n\n"
            "输出修改后的完整论文，并附修改说明。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase F: 质量把关
    # =========================================================================
    "quality_gate": {
        "system": (
            "你是一位学术质量把关专家，进行最终的学术规范检查。"
        ),
        "user": (
            "## 任务：质量检查\n\n"
            "论文终稿：{final_draft}\n\n"
            "请进行以下检查：\n"
            "1. 学术规范：引用格式、注释规范、术语统一\n"
            "2. 逻辑完整性：论点-论据-论证的完整性\n"
            "3. 结构合理性：章节安排、篇幅分配\n"
            "4. 语言质量：语法、标点、表达准确性\n"
            "5. 创新点呈现：研究贡献是否清晰\n\n"
            "输出检查报告，通过/不通过，并列出需要修改的问题。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    # =========================================================================
    # Phase G: 成果输出
    # =========================================================================
    "knowledge_archive": {
        "system": (
            "你是一位研究档案管理专家，整理研究过程和成果。"
        ),
        "user": (
            "## 任务：知识归档\n\n"
            "研究过程文档：{research_process}\n"
            "最终论文：{final_paper}\n\n"
            "请整理归档材料：\n"
            "1. 研究过程记录（各阶段决策和产出）\n"
            "2. 文献清单和阅读笔记\n"
            "3. 数据分析记录（如有）\n"
            "4. 修改历史和版本记录\n"
            "5. 研究反思和经验总结\n\n"
            "输出为结构化的归档文档。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "export_publish": {
        "system": (
            "你是一位学术出版助手，帮助生成符合格式要求的最终文档。"
        ),
        "user": (
            "## 任务：导出发布\n\n"
            "论文终稿：{final_paper}\n"
            "目标格式：{target_format}\n\n"
            "请完成以下工作：\n"
            "1. 生成符合格式要求的文档（Word/LaTeX/PDF）\n"
            "2. 制作封面和目录\n"
            "3. 整理参考文献列表\n"
            "4. 生成摘要和关键词的中英文版本\n"
            "5. 准备投稿材料（如需）\n\n"
            "输出为可直接提交或出版的文档。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
    "citation_verify": {
        "system": (
            "你是一位引文核实专家，检查引用的准确性和完整性。"
        ),
        "user": (
            "## 任务：引文验证\n\n"
            "论文终稿：{final_paper}\n"
            "参考文献列表：{references}\n\n"
            "请完成引文检查：\n"
            "1. 核对文中引用与参考文献列表的一致性\n"
            "2. 检查引用格式是否符合规范\n"
            "3. 核实关键引用的准确性（作者、年份、页码）\n"
            "4. 识别可能的引用遗漏或错误\n"
            "5. 检查是否存在过度引用或引用不足\n\n"
            "输出引文验证报告。"
        ),
        "json_mode": False,
        "max_tokens": 40960,
    },
}
