#!/usr/bin/env python3
"""文科论文生成系统入口

使用示例:
    python run_liberal_arts.py --config config.liberal_arts.yaml --topic "数字时代下的文化传承"
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description="文科论文生成系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --config config.liberal_arts.yaml
  %(prog)s --topic "数字时代下的文化传承" --field sociology
  %(prog)s --stage 1 --end-stage 5  # 只运行前5个阶段
        """
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="config.liberal_arts.yaml",
        help="配置文件路径 (默认: config.liberal_arts.yaml)",
    )
    
    parser.add_argument(
        "--topic",
        type=str,
        help="研究主题（会覆盖配置文件中的主题）",
    )
    
    parser.add_argument(
        "--field",
        type=str,
        help="研究领域（会覆盖配置文件中的领域）",
    )
    
    parser.add_argument(
        "--manual-topic",
        type=str,
        help="手动指定研究选题（覆盖配置文件中的主题）",
    )
    
    parser.add_argument(
        "--paper-dir",
        type=str,
        help="手动指定本地论文目录（包含需要参考和引用的论文）",
    )
    
    parser.add_argument(
        "--stage",
        type=int,
        default=1,
        help="起始阶段 (1-12, 默认: 1)",
    )
    
    parser.add_argument(
        "--end-stage",
        type=int,
        help="结束阶段 (1-12, 默认: 运行到结束)",
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="./runs",
        help="输出目录 (默认: ./runs)",
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="干运行模式（不调用LLM，生成模板内容）",
    )
    
    parser.add_argument(
        "--resume",
        action="store_true",
        help="从上次检查点恢复运行",
    )
    
    args = parser.parse_args()
    
    # 导入系统模块
    try:
        from researchclaw.config_liberal_arts import LiberalArtsConfig
        from researchclaw.pipeline.executor_liberal_arts import run_pipeline
        from researchclaw.pipeline.stages import Stage
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        logger.error("请确保在正确的目录下运行，并已安装依赖")
        sys.exit(1)
    
    # 加载配置
    config_path = Path(args.config)
    if not config_path.exists():
        logger.error(f"配置文件不存在: {config_path}")
        logger.info(f"请复制示例配置文件: cp config.liberal_arts.example.yaml {args.config}")
        sys.exit(1)
    
    try:
        config = LiberalArtsConfig.load(config_path)
        logger.info(f"已加载配置: {config.project.name}")
    except Exception as e:
        logger.error(f"加载配置失败: {e}")
        sys.exit(1)
    
    # 覆盖配置参数
    if args.manual_topic:
        # 由于dataclass是frozen的，需要重新创建
        from dataclasses import replace
        research_config = replace(config.research, topic=args.manual_topic)
        config = replace(config, research=research_config)
        logger.info(f"使用手动指定主题: {args.manual_topic}")
    elif args.topic:
        from dataclasses import replace
        research_config = replace(config.research, topic=args.topic)
        config = replace(config, research=research_config)
        logger.info(f"使用命令行主题: {args.topic}")
    
    # 当指定本地论文目录时，使用研究主题作为论文名称
    if args.paper_dir:
        logger.info(f"使用本地论文目录: {args.paper_dir}")
        logger.info(f"论文名称: {config.research.topic}")
    
    if args.field:
        from dataclasses import replace
        research_config = replace(config.research, field=args.field)
        config = replace(config, research=research_config)
        logger.info(f"使用命令行领域: {args.field}")
    
    # 确定起始和结束阶段
    try:
        start_stage = Stage(args.stage)
    except ValueError:
        logger.error(f"无效的起始阶段: {args.stage} (必须是1-12)")
        sys.exit(1)
    
    # 当指定了本地论文目录时，根据起始阶段调整实际执行阶段
    if args.paper_dir:
        if start_stage in (Stage.TOPIC_INIT, Stage.PROBLEM_DECOMPOSE):
            # 如果选择的是1或2阶段，从第3阶段开始
            logger.info(f"检测到本地论文目录，自动从阶段 3 (文献处理) 开始执行")
            start_stage = Stage.LITERATURE_PROCESS
        else:
            # 如果选择的是3阶段或之后的阶段，从选择的阶段开始
            logger.info(f"检测到本地论文目录，从阶段 {int(start_stage)} 开始执行")
    
    end_stage = None
    if args.end_stage:
        try:
            end_stage = Stage(args.end_stage)
        except ValueError:
            logger.error(f"无效的结束阶段: {args.end_stage} (必须是1-12)")
            sys.exit(1)
    
    # 初始化LLM客户端（如果不是干运行）
    llm = None
    if not args.dry_run:
        try:
            from researchclaw.llm import create_llm_client
            llm = create_llm_client(config)
            logger.info("LLM客户端已初始化")
        except Exception as e:
            logger.error(f"初始化LLM客户端失败: {e}")
            logger.info("将使用干运行模式（生成模板内容）")
            args.dry_run = True
    else:
        logger.info("干运行模式：不调用LLM，生成模板内容")
    
    # 运行流程
    logger.info("=" * 60)
    logger.info(f"开始文科论文生成流程")
    logger.info(f"研究主题: {config.research.topic}")
    logger.info(f"研究领域: {config.research.field}")
    logger.info(f"论文类型: {config.research.paper_type}")
    logger.info(f"起始阶段: {args.stage} ({start_stage.name})")
    if end_stage:
        logger.info(f"结束阶段: {args.end_stage} ({end_stage.name})")
    logger.info(f"输出目录: {args.output}")
    logger.info("=" * 60)
    
    try:
        success = run_pipeline(
            config=config,
            run_dir=Path(args.output),
            llm=llm,
            start_stage=start_stage,
            end_stage=end_stage,
            resume=args.resume,
            paper_dir=args.paper_dir,
        )
        
        if success:
            logger.info("=" * 60)
            logger.info("文科论文生成流程成功完成！")
            logger.info(f"输出目录: {args.output}")
            logger.info("=" * 60)
            sys.exit(0)
        else:
            logger.error("=" * 60)
            logger.error("文科论文生成流程失败")
            logger.error("请查看日志了解详细信息")
            logger.error("=" * 60)
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("\n用户中断执行")
        sys.exit(130)
    except Exception as e:
        logger.exception("执行过程中发生错误")
        sys.exit(1)


if __name__ == "__main__":
    main()
