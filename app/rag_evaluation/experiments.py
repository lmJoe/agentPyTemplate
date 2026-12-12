# asdict 用于将 dataclass 实例递归转换为普通字典
from dataclasses import asdict

# mean 用于计算多条测试用例指标的平均值
from statistics import mean

# 高级检索配置及检索模式枚举
from app.advanced_retrieval.schemas import (
    RetrievalConfig,
    RetrievalMode,
)

# 加载前面定义的黄金评测集
from app.rag_evaluation.dataset import load_golden_dataset

# 单条检索/生成评测的执行器
from app.rag_evaluation.evaluator import RAGEvaluator

# 汇总报告和策略比较结果的数据结构
from app.rag_evaluation.schemas import (
    EvaluationReport,
    StrategyComparisonResult,
)


# 做了一个实验 runner。
# 单个策略评估
# 多个策略对比
# 比如对比：
# vector_only
# hybrid_basic
# hybrid_rewrite_multi
# hybrid_full
# 这样你就能回答：
# 加 Query Rewrite 有没有提升？
# 加 Multi-query 有没有提升？
# 加 Rerank 有没有提升？

class RAGExperimentRunner:
    """
    RAG 实验运行器。

    负责：
    1. 加载全部黄金测试用例；
    2. 对每条用例执行检索和生成评测；
    3. 汇总所有指标；
    4. 对比多个检索策略。
    """

    def __init__(self):
        # 初始化评测器，实际的检索与指标计算由它完成
        self.evaluator = RAGEvaluator()

    def run_report(
        self,
        name: str,
        config: RetrievalConfig,
    ) -> EvaluationReport:
        """
        使用指定检索配置运行完整评测，并生成汇总报告。

        参数：
        - name：本次实验或策略的名称。
        - config：高级检索配置。

        返回：
        - EvaluationReport：包含整体指标和每条用例明细。
        """

        # 加载全部黄金测试用例
        cases = load_golden_dataset()

        # 分别保存检索评测、生成评测和完整用例明细
        retrieval_results = []
        generation_results = []
        case_results = []

        # 逐条执行测试用例
        for case in cases:
            # 评估该问题的检索质量
            retrieval_result = self.evaluator.evaluate_retrieval_case(
                case=case,
                config=config,
            )

            # 评估该问题的最终回答质量
            generation_result = self.evaluator.evaluate_generation_case(
                case=case,
                config=config,
            )

            retrieval_results.append(retrieval_result)
            generation_results.append(generation_result)

            # 保存可追溯的明细，便于定位具体失败用例
            case_results.append({
                "case": asdict(case),
                "retrieval": asdict(retrieval_result),
                "generation": asdict(generation_result),
            })

        # 对全部测试用例的检索指标取平均值
        retrieval_metrics = {
            "hit_rate": _mean([item.hit_rate for item in retrieval_results]),
            "recall_at_k": _mean([item.recall_at_k for item in retrieval_results]),
            "precision_at_k": _mean([item.precision_at_k for item in retrieval_results]),
            "mrr": _mean([item.mrr for item in retrieval_results]),
            "ndcg_at_k": _mean([item.ndcg_at_k for item in retrieval_results]),
            "source_accuracy": _mean([item.source_accuracy for item in retrieval_results]),
        }

        # 对全部测试用例的生成指标取平均值
        generation_metrics = {
            "faithfulness": _mean([item.faithfulness for item in generation_results]),
            "answer_relevance": _mean([item.answer_relevance for item in generation_results]),
            "answer_correctness": _mean([item.answer_correctness for item in generation_results]),
            "context_relevance": _mean([item.context_relevance for item in generation_results]),
            "citation_accuracy": _mean([item.citation_accuracy for item in generation_results]),
        }

        # 返回完整实验报告，同时保留本次使用的配置快照
        return EvaluationReport(
            name=name,
            total_cases=len(cases),
            retrieval_metrics=retrieval_metrics,
            generation_metrics=generation_metrics,
            case_results=case_results,
            config={
                # mode 是枚举，取 value 后便于存储和序列化
                "mode": config.mode.value,
                "top_k": config.top_k,
                "candidate_k": config.candidate_k,
                "vector_weight": config.vector_weight,
                "keyword_weight": config.keyword_weight,
                "use_query_rewrite": config.use_query_rewrite,
                "use_multi_query": config.use_multi_query,
                "use_mmr": config.use_mmr,
                "use_rerank": config.use_rerank,
                "min_score": config.min_score,
                "max_context_chars": config.max_context_chars,
                "metadata_filter": config.metadata_filter,
            },
        )

    def compare_strategies(self) -> list[StrategyComparisonResult]:
        """
        对多种检索策略执行完整评测，并返回可横向比较的结果。

        每种策略使用相同的黄金数据集、Top-K、候选数量、
        最低分数和租户过滤条件，以保证比较相对公平。
        """

        strategies = [
            (
                # 策略 1：仅使用向量检索
                "vector_only",
                RetrievalConfig(
                    mode=RetrievalMode.VECTOR,
                    top_k=3,
                    candidate_k=10,
                    use_query_rewrite=False,
                    use_multi_query=False,
                    use_mmr=False,
                    use_rerank=False,
                    min_score=0.01,
                    metadata_filter={
                        "tenant_id": "tenant_001",
                    },
                ),
            ),
            (
                # 策略 2：基础混合检索
                # 通常会结合关键词检索和向量检索。
                "hybrid_basic",
                RetrievalConfig(
                    mode=RetrievalMode.HYBRID,
                    top_k=3,
                    candidate_k=10,
                    use_query_rewrite=False,
                    use_multi_query=False,
                    use_mmr=False,
                    use_rerank=False,
                    min_score=0.01,
                    metadata_filter={
                        "tenant_id": "tenant_001",
                    },
                ),
            ),
            (
                # 策略 3：混合检索 + 查询改写 + 多查询
                "hybrid_rewrite_multi",
                RetrievalConfig(
                    mode=RetrievalMode.HYBRID,
                    top_k=3,
                    candidate_k=10,
                    use_query_rewrite=True,
                    use_multi_query=True,
                    use_mmr=False,
                    use_rerank=False,
                    min_score=0.01,
                    metadata_filter={
                        "tenant_id": "tenant_001",
                    },
                ),
            ),
            (
                # 策略 4：完整策略
                # 在策略 3 的基础上，增加 MMR 多样性筛选和重排序。
                "hybrid_full",
                RetrievalConfig(
                    mode=RetrievalMode.HYBRID,
                    top_k=3,
                    candidate_k=10,
                    use_query_rewrite=True,
                    use_multi_query=True,
                    use_mmr=True,
                    use_rerank=True,
                    min_score=0.01,
                    metadata_filter={
                        "tenant_id": "tenant_001",
                    },
                ),
            ),
        ]

        results: list[StrategyComparisonResult] = []

        # 逐个策略运行完整报告
        for strategy_name, config in strategies:
            report = self.run_report(
                name=strategy_name,
                config=config,
            )

            # 将策略名称和对应报告封装，便于之后排序或展示
            results.append(
                StrategyComparisonResult(
                    strategy_name=strategy_name,
                    report=report,
                )
            )

        return results


def _mean(values: list[float]) -> float:
    """
    计算数值列表的平均值。

    空列表时返回 0.0，避免 statistics.mean([])
    因没有数据而抛出异常。
    """
    if not values:
        return 0.0

    return mean(values)