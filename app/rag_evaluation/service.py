# asdict 用于将 dataclass 结果转换成普通字典
from dataclasses import asdict

# 检索配置及检索模式
from app.advanced_retrieval.schemas import (
    RetrievalConfig,
    RetrievalMode,
)

# 黄金测试集
from app.rag_evaluation.dataset import load_golden_dataset

# 单条检索/生成评测执行器
from app.rag_evaluation.evaluator import RAGEvaluator

# 批量运行报告和策略对比执行器
from app.rag_evaluation.experiments import RAGExperimentRunner


class RAGEvaluationService:
    """
    RAG 评测服务层。

    对外提供：
    - 获取黄金测试用例；
    - 批量评估检索效果；
    - 批量评估生成回答效果；
    - 生成完整评测报告；
    - 对比多种检索策略。
    """

    def __init__(self):
        # 用于执行单条检索或生成评测
        self.evaluator = RAGEvaluator()

        # 用于运行完整评测报告和策略对比
        self.runner = RAGExperimentRunner()

    def list_cases(self) -> list[dict]:
        """
        返回全部黄金评测用例。

        使用 asdict 转换后，返回值更适合 API 响应或前端展示。
        """
        return [
            asdict(case)
            for case in load_golden_dataset()
        ]

    def evaluate_retrieval(
        self,
        mode: RetrievalMode = RetrievalMode.HYBRID,
        top_k: int = 3,
        use_query_rewrite: bool = True,
        use_multi_query: bool = True,
        use_mmr: bool = True,
        use_rerank: bool = True,
    ) -> dict:
        """
        批量评估所有黄金用例的检索质量。

        可按需控制检索模式、Top-K、查询改写、多查询、
        MMR 多样性筛选和重排序等能力。
        """

        # 根据调用参数创建检索配置
        config = RetrievalConfig(
            mode=mode,
            top_k=top_k,
            candidate_k=10,  # 初步候选结果数
            use_query_rewrite=use_query_rewrite,
            use_multi_query=use_multi_query,
            use_mmr=use_mmr,
            use_rerank=use_rerank,
            min_score=0.01,  # 最低相关性阈值
            metadata_filter={
                # 限制只检索指定租户的数据
                "tenant_id": "tenant_001",
            },
        )

        # 读取全部黄金测试用例
        cases = load_golden_dataset()

        # 逐条评估每个问题的检索结果
        results = [
            self.evaluator.evaluate_retrieval_case(
                case=case,
                config=config,
            )
            for case in cases
        ]

        # 转为普通字典，便于作为 API 响应返回
        return {
            "total_cases": len(cases),
            "results": [
                asdict(result)
                for result in results
            ],
        }

    def evaluate_generation(
        self,
        mode: RetrievalMode = RetrievalMode.HYBRID,
        top_k: int = 3,
        use_query_rewrite: bool = True,
        use_multi_query: bool = True,
        use_mmr: bool = True,
        use_rerank: bool = True,
    ) -> dict:
        """
        批量评估所有黄金用例的回答生成质量。

        每条用例会先执行检索，再根据检索结果生成答案，
        最后计算忠实度、正确性、相关性、引用准确性等指标。
        """

        # 根据调用参数创建检索配置
        config = RetrievalConfig(
            mode=mode,
            top_k=top_k,
            candidate_k=10,
            use_query_rewrite=use_query_rewrite,
            use_multi_query=use_multi_query,
            use_mmr=use_mmr,
            use_rerank=use_rerank,
            min_score=0.01,
            metadata_filter={
                "tenant_id": "tenant_001",
            },
        )

        cases = load_golden_dataset()

        # 逐条生成回答并评估回答质量
        results = [
            self.evaluator.evaluate_generation_case(
                case=case,
                config=config,
            )
            for case in cases
        ]

        return {
            "total_cases": len(cases),
            "results": [
                asdict(result)
                for result in results
            ],
        }

    def run_full_report(self) -> dict:
        """
        使用默认的完整混合检索策略，生成一份完整评测报告。

        默认启用：
        - 混合检索；
        - 查询改写；
        - 多查询；
        - MMR；
        - 重排序。
        """

        config = RetrievalConfig(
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
        )

        # 运行全部用例，并汇总检索及生成指标
        report = self.runner.run_report(
            name="default_hybrid_full",
            config=config,
        )

        return asdict(report)

    def compare_strategies(self) -> list[dict]:
        """
        比较预设的多种检索策略。

        返回每种策略的名称及其完整评测报告，
        便于前端展示、排序或进行效果分析。
        """
        results = self.runner.compare_strategies()

        return [
            {
                "strategy_name": item.strategy_name,
                "report": asdict(item.report),
            }
            for item in results
        ]


# 创建全局单例服务对象。
# 其他模块可直接导入 rag_evaluation_service 并调用其方法。
rag_evaluation_service = RAGEvaluationService()