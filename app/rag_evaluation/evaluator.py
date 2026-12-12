# asdict 可将 dataclass 实例递归转换为普通字典
from dataclasses import asdict

# 用于根据检索内容生成教学版回答
from app.rag_evaluation.answer_generator import SimpleGroundedAnswerGenerator

# 导入各类检索与生成评测指标
from app.rag_evaluation.metrics import (
    calculate_answer_correctness,
    calculate_answer_relevance,
    calculate_citation_accuracy,
    calculate_context_relevance,
    calculate_hit_rate,
    calculate_mrr,
    calculate_ndcg_at_k,
    calculate_precision_at_k,
    calculate_recall_at_k,
    calculate_rule_based_faithfulness,
    calculate_source_accuracy,
)

# 导入 RAG 评测过程中使用的数据模型
from app.rag_evaluation.schemas import (
    GeneratedAnswerForEval,
    GenerationEvaluationResult,
    RAGEvaluationCase,
    RetrievalEvaluationResult,
    RetrievedItemForEval,
)

# 导入高级检索请求和检索配置
from app.advanced_retrieval.schemas import (
    AdvancedRetrievalRequest,
    RetrievalConfig,
)

# 高级检索服务实例
from app.advanced_retrieval.service import advanced_retrieval_service


class RAGEvaluator:
    """
    RAG 评测器。

    负责两类评测：
    1. 检索评测：判断是否找到了正确的知识块、文档和来源。
    2. 生成评测：判断回答是否相关、正确、有依据并引用正确资料。
    """

    def __init__(self):
        # 初始化规则版回答生成器。
        # 真实项目中可替换为调用 LLM 的生成器。
        self.answer_generator = SimpleGroundedAnswerGenerator()

    def evaluate_retrieval_case(
        self,
        case: RAGEvaluationCase,
        config: RetrievalConfig,
    ) -> RetrievalEvaluationResult:
        """
        执行单条检索评测用例，并返回检索指标结果。

        参数：
        - case：当前黄金测试用例。
        - config：基础检索配置，例如 Top-K、重排序、过滤条件等。
        """

        # 合并全局检索过滤条件和当前用例专属过滤条件
        effective_config = self._merge_case_filter(
            config=config,
            case=case,
        )

        # 使用用例问题执行高级检索
        response = advanced_retrieval_service.retrieve(
            AdvancedRetrievalRequest(
                query=case.question,
                config=effective_config,
            )
        )

        # 提取实际检索到的 chunk ID，保留原始排序
        retrieved_chunk_ids = [
            item.chunk_id
            for item in response.results
        ]

        # 将高级检索结果转换为评测层使用的数据结构
        retrieved_items = [
            RetrievedItemForEval(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                content=item.content,
                score=item.final_score,  # 使用检索服务计算的最终分数
                source_path=item.metadata.get("source_path"),
                metadata=item.metadata,
            )
            for item in response.results
        ]

        # 当前配置中的 Top-K，用于 Precision@K、Recall@K 和 NDCG@K
        k = config.top_k

        # 计算并返回该用例的检索评测结果
        return RetrievalEvaluationResult(
            case_id=case.case_id,
            question=case.question,
            retrieved_chunk_ids=retrieved_chunk_ids,
            expected_chunk_ids=case.expected_chunk_ids,

            # 是否至少命中一个正确知识块
            hit_rate=calculate_hit_rate(
                case.expected_chunk_ids,
                retrieved_chunk_ids,
            ),

            # 前 K 个结果对正确知识块的覆盖比例
            recall_at_k=calculate_recall_at_k(
                case.expected_chunk_ids,
                retrieved_chunk_ids[:k],
            ),

            # 前 K 个结果中正确知识块的比例
            precision_at_k=calculate_precision_at_k(
                case.expected_chunk_ids,
                retrieved_chunk_ids,
                k=k,
            ),

            # 第一个正确结果出现得越靠前，分数越高
            mrr=calculate_mrr(
                case.expected_chunk_ids,
                retrieved_chunk_ids,
            ),

            # 考虑正确结果排序位置的检索质量
            ndcg_at_k=calculate_ndcg_at_k(
                case.expected_chunk_ids,
                retrieved_chunk_ids,
                k=k,
            ),

            # 是否检索到了期望的来源文件
            source_accuracy=calculate_source_accuracy(
                case.expected_source_paths,
                retrieved_items,
            ),
        )

    def evaluate_generation_case(
        self,
        case: RAGEvaluationCase,
        config: RetrievalConfig,
    ) -> GenerationEvaluationResult:
        """
        执行单条生成评测用例。

        流程：
        1. 执行检索；
        2. 根据检索结果生成回答；
        3. 将回答、引用和上下文封装为评测对象；
        4. 计算生成质量指标。
        """

        # 为当前用例生成带元数据过滤条件的检索配置
        effective_config = self._merge_case_filter(
            config=config,
            case=case,
        )

        # 先执行检索，取得结果、上下文和引用来源
        retrieval_response = advanced_retrieval_service.retrieve(
            AdvancedRetrievalRequest(
                query=case.question,
                config=effective_config,
            )
        )

        # 根据检索响应生成最终回答
        answer = self.answer_generator.generate(
            query=case.question,
            retrieval_response=retrieval_response,
        )

        # 封装为统一的生成评测输入对象
        generated = GeneratedAnswerForEval(
            answer=answer,
            sources=retrieval_response.sources,
            context=retrieval_response.context,
        )

        # 评估回答是否有检索上下文依据，并收集无依据表述
        faithfulness, unsupported_claims = calculate_rule_based_faithfulness(
            generated
        )

        # 评估回答是否覆盖用例期望关键词
        answer_relevance = calculate_answer_relevance(
            case,
            generated,
        )

        # 评估回答与标准答案的术语重合情况
        answer_correctness = calculate_answer_correctness(
            case,
            generated,
        )

        # 评估检索上下文是否覆盖问题需要的关键信息
        context_relevance = calculate_context_relevance(
            case,
            generated,
        )

        # 评估回答引用是否包含期望来源
        citation_accuracy = calculate_citation_accuracy(
            case,
            generated,
        )

        # 再次计算关键词覆盖率，以获得缺失关键词列表
        _coverage, missing_keywords = calculate_answer_relevance_with_missing(
            case,
            generated,
        )

        # 返回单条生成评测结果
        return GenerationEvaluationResult(
            case_id=case.case_id,
            question=case.question,
            answer=answer,
            faithfulness=faithfulness,
            answer_relevance=answer_relevance,
            answer_correctness=answer_correctness,
            context_relevance=context_relevance,
            citation_accuracy=citation_accuracy,
            missing_keywords=missing_keywords,
            unsupported_claims=unsupported_claims,
        )

    def _merge_case_filter(
        self,
        config: RetrievalConfig,
        case: RAGEvaluationCase,
    ) -> RetrievalConfig:
        """
        合并全局检索配置和当前测试用例的元数据过滤条件。

        若两者含有同名字段，以当前用例的 metadata_filter 为准。
        例如用例可固定指定 tenant_id，避免跨租户检索。
        """

        # 创建副本，避免直接修改原始 config 中的字典
        merged_filter = dict(config.metadata_filter or {})

        # 用例过滤条件覆盖全局同名条件
        for key, value in case.metadata_filter.items():
            merged_filter[key] = value

        # 基于原配置创建一个新的 RetrievalConfig
        return RetrievalConfig(
            mode=config.mode,
            top_k=config.top_k,
            candidate_k=config.candidate_k,
            vector_weight=config.vector_weight,
            keyword_weight=config.keyword_weight,
            use_query_rewrite=config.use_query_rewrite,
            use_multi_query=config.use_multi_query,
            use_mmr=config.use_mmr,
            use_rerank=config.use_rerank,
            min_score=config.min_score,
            max_context_chars=config.max_context_chars,
            metadata_filter=merged_filter or None,
        )


def calculate_answer_relevance_with_missing(
    case: RAGEvaluationCase,
    generated: GeneratedAnswerForEval,
) -> tuple[float, list[str]]:
    """
    计算回答关键词覆盖率，并返回未覆盖的关键词。

    该函数是对 calculate_keyword_coverage 的轻量封装，
    方便在生成评测结果中填充 missing_keywords。
    """
    from app.rag_evaluation.metrics import calculate_keyword_coverage

    return calculate_keyword_coverage(
        expected_keywords=case.expected_answer_keywords,
        text=generated.answer,
    )


def to_dict(obj):
    """
    将 dataclass 对象递归转换为普通字典。

    常用于将评测结果输出为 JSON、写入日志或生成报告。
    """
    return asdict(obj)