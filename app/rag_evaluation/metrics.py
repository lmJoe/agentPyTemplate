import math  # NDCG 计算中需要使用以 2 为底的对数

from app.rag_evaluation.schemas import (
    GeneratedAnswerForEval,
    RAGEvaluationCase,
    RetrievedItemForEval,
)

# 主要分为三类能力：
# - 检索质量：hit_rate、recall、precision、MRR、NDCG、来源命中。
# - 回答质量：关键词覆盖、回答相关性、正确性、上下文相关性、引用准确性。
# - 幻觉控制：calculate_rule_based_faithfulness() 检查答案是否有上下文支撑，并对无依据的强承诺词扣分。
# 手写了所有核心指标
# Retrieval 指标包括：
# Hit Rate
# Recall@K
# Precision@K
# MRR
# NDCG@K
# Source Accuracy


# Generation 指标包括：
# Faithfulness
# Answer Relevance
# Answer Correctness
# Context Relevance
# Citation Accuracy

def calculate_hit_rate(
    expected_chunk_ids: list[str],
    retrieved_chunk_ids: list[str],
) -> float:
    """
    计算检索命中率。

    只要实际检索结果中命中任意一个期望 chunk，就返回 1.0；
    否则返回 0.0。

    对于“知识库不存在答案”的用例：
    - 期望结果为空且实际也未检索到内容：正确，返回 1.0
    - 期望结果为空但实际检索到内容：错误，返回 0.0
    """
    if not expected_chunk_ids:
        return 1.0 if not retrieved_chunk_ids else 0.0

    expected_set = set(expected_chunk_ids)
    retrieved_set = set(retrieved_chunk_ids)

    # 集合有交集，表示至少命中了一个正确知识块
    return 1.0 if expected_set & retrieved_set else 0.0


def calculate_recall_at_k(
    expected_chunk_ids: list[str],
    retrieved_chunk_ids: list[str],
) -> float:
    """
    计算召回率（Recall）。

    公式：命中的正确 chunk 数 / 全部期望 chunk 数。

    注意：函数名叫 Recall@K，但没有传入 k；
    因此调用方应提前把 retrieved_chunk_ids 截断为前 K 条。
    """
    if not expected_chunk_ids:
        return 1.0 if not retrieved_chunk_ids else 0.0

    expected_set = set(expected_chunk_ids)
    retrieved_set = set(retrieved_chunk_ids)

    # 计算实际找回了多少个期望知识块
    return len(expected_set & retrieved_set) / len(expected_set)


def calculate_precision_at_k(
    expected_chunk_ids: list[str],
    retrieved_chunk_ids: list[str],
    k: int,
) -> float:
    """
    计算 Precision@K，即前 K 个检索结果中正确结果所占的比例。

    公式：前 K 个结果中的正确结果数 / 实际参与计算的结果数。
    """
    if k <= 0:
        return 0.0

    # 没有检索结果时，只有“本来就不该检索到内容”的场景算正确
    if not retrieved_chunk_ids:
        return 1.0 if not expected_chunk_ids else 0.0

    expected_set = set(expected_chunk_ids)
    top_k = retrieved_chunk_ids[:k]

    if not top_k:
        return 0.0

    # 统计 Top-K 中命中期望 chunk 的数量
    hit_count = sum(
        1 for chunk_id in top_k
        if chunk_id in expected_set
    )

    return hit_count / len(top_k)


def calculate_mrr(
    expected_chunk_ids: list[str],
    retrieved_chunk_ids: list[str],
) -> float:
    """
    计算 MRR（Mean Reciprocal Rank，平均倒数排名）。

    单条用例中，返回第一个正确结果排名的倒数：
    - 第 1 名命中：1.0
    - 第 2 名命中：0.5
    - 第 3 名命中：约 0.333
    - 未命中：0.0
    """
    if not expected_chunk_ids:
        return 1.0 if not retrieved_chunk_ids else 0.0

    expected_set = set(expected_chunk_ids)

    # 排名从 1 开始，便于计算倒数
    for index, chunk_id in enumerate(retrieved_chunk_ids, start=1):
        if chunk_id in expected_set:
            return 1.0 / index

    return 0.0


def calculate_ndcg_at_k(
    expected_chunk_ids: list[str],
    retrieved_chunk_ids: list[str],
    k: int,
) -> float:
    """
    计算 NDCG@K（归一化折损累计增益）。

    正确结果排得越靠前，得分越高；
    排名越靠后，贡献会按 log2(rank + 1) 折减。
    """
    if k <= 0:
        return 0.0

    if not expected_chunk_ids:
        return 1.0 if not retrieved_chunk_ids else 0.0

    expected_set = set(expected_chunk_ids)
    top_k = retrieved_chunk_ids[:k]

    # DCG：当前检索排序下的累计增益
    dcg = 0.0
    for index, chunk_id in enumerate(top_k, start=1):
        relevance = 1.0 if chunk_id in expected_set else 0.0
        dcg += relevance / math.log2(index + 1)

    # IDCG：理想排序下的最大累计增益
    ideal_relevances = [1.0] * min(len(expected_set), k)
    idcg = 0.0

    for index, relevance in enumerate(ideal_relevances, start=1):
        idcg += relevance / math.log2(index + 1)

    if idcg == 0:
        return 0.0

    # 用理想结果归一化，通常分数范围为 0～1
    return dcg / idcg


def calculate_source_accuracy(
    expected_source_paths: list[str],
    retrieved_items: list[RetrievedItemForEval],
) -> float:
    """
    计算来源命中情况。

    只要检索结果中至少存在一个 source_path
    与期望来源路径一致，就返回 1.0。
    """
    if not expected_source_paths:
        return 1.0 if not retrieved_items else 0.0

    expected_set = set(expected_source_paths)

    # 提取实际检索结果中非空的来源路径
    retrieved_sources = {
        item.source_path
        for item in retrieved_items
        if item.source_path
    }

    return 1.0 if expected_set & retrieved_sources else 0.0


def calculate_keyword_coverage(
    expected_keywords: list[str],
    text: str,
) -> tuple[float, list[str]]:
    """
    计算关键词覆盖率，并返回未出现的关键词。

    返回值：
    - coverage：已覆盖关键词占全部期望关键词的比例
    - missing：回答或上下文中缺失的关键词列表
    """
    if not expected_keywords:
        return 1.0, []

    # 使用字符串包含关系进行简单匹配
    missing = [
        keyword
        for keyword in expected_keywords
        if keyword not in text
    ]

    coverage = (
        len(expected_keywords) - len(missing)
    ) / len(expected_keywords)

    return coverage, missing


def calculate_answer_relevance(
    case: RAGEvaluationCase,
    generated: GeneratedAnswerForEval,
) -> float:
    """
    计算回答相关性。

    这里采用简化方法：回答中覆盖的期望关键词越多，
    则认为回答与问题越相关。
    """
    coverage, _missing = calculate_keyword_coverage(
        expected_keywords=case.expected_answer_keywords,
        text=generated.answer,
    )

    return coverage


def calculate_answer_correctness(
    case: RAGEvaluationCase,
    generated: GeneratedAnswerForEval,
) -> float:
    """
    计算回答正确性。

    如果配置了标准答案，则比较标准答案和生成答案中的术语重合度；
    如果没有标准答案，则退化为关键词覆盖率评分。
    """
    if not case.expected_answer:
        return calculate_answer_relevance(case, generated)

    expected_terms = _extract_terms(case.expected_answer)
    answer_terms = _extract_terms(generated.answer)

    # 标准答案中没有可识别术语时，默认视为正确
    if not expected_terms:
        return 1.0

    overlap = expected_terms & answer_terms

    # 计算标准答案术语被生成答案覆盖的比例
    return len(overlap) / len(expected_terms)


def calculate_context_relevance(
    case: RAGEvaluationCase,
    generated: GeneratedAnswerForEval,
) -> float:
    """
    计算检索上下文的相关性。

    判断提供给模型的 context 是否包含预期关键词。
    """
    coverage, _missing = calculate_keyword_coverage(
        expected_keywords=case.expected_answer_keywords,
        text=generated.context,
    )

    return coverage


def calculate_citation_accuracy(
    case: RAGEvaluationCase,
    generated: GeneratedAnswerForEval,
) -> float:
    """
    计算引用准确性。

    只要回答引用的来源中，至少有一个路径属于期望来源，
    就视为引用正确。
    """
    if not case.expected_source_paths:
        return 1.0 if not generated.sources else 0.0

    expected_set = set(case.expected_source_paths)

    # sources 中每项预期是类似 {"source_path": "..."} 的字典
    source_paths = {
        source.get("source_path")
        for source in generated.sources
        if source.get("source_path")
    }

    return 1.0 if expected_set & source_paths else 0.0


def calculate_rule_based_faithfulness(
    generated: GeneratedAnswerForEval,
) -> tuple[float, list[str]]:
    """
    使用规则估算回答忠实度（faithfulness）。

    判断逻辑：
    1. 答案为空，得 0 分。
    2. 回答“无法确认”，视为正确兜底，得 1 分。
    3. 没有检索上下文，得 0 分。
    4. 回答与上下文的术语重叠越多，得分越高。
    5. 出现上下文未支持的强承诺词时扣分。

    返回值：
    - faithfulness 分数
    - 缺乏上下文支持的风险表述
    """
    answer = generated.answer.strip()
    context = generated.context.strip()

    if not answer:
        return 0.0, ["答案为空"]

    # 用于知识库无答案时的兜底场景
    if "无法确认" in answer:
        return 1.0, []

    if not context:
        return 0.0, ["没有检索上下文"]

    # 这些词语通常代表较强承诺，需要有上下文依据
    risky_claims = [
        "保证",
        "一定",
        "立即到账",
        "百分百",
        "无需审核",
    ]

    unsupported_claims = []

    # 若答案含有风险表述、上下文却没有，则认为该表述缺乏依据
    for claim in risky_claims:
        if claim in answer and claim not in context:
            unsupported_claims.append(claim)

    answer_terms = _extract_terms(answer)
    context_terms = _extract_terms(context)

    if not answer_terms:
        return 1.0, unsupported_claims

    # 根据答案术语在上下文中的覆盖比例计算基础得分
    overlap = answer_terms & context_terms
    base_score = len(overlap) / len(answer_terms)

    # 每个缺乏依据的强承诺词扣 0.2 分
    penalty = 0.2 * len(unsupported_claims)

    # 将最终分数限制在 0～1 的范围内
    score = max(0.0, min(1.0, base_score - penalty))

    return score, unsupported_claims


def _extract_terms(text: str) -> set[str]:
    """
    从文本中提取用于规则匹配的术语。

    包含两类内容：
    1. 预先定义的业务关键词；
    2. 文本中的每一个中文字符。

    这是轻量级教学实现，适合示例或小型项目；
    生产环境通常应改为分词、关键词抽取或 LLM 语义评估。
    """
    business_terms = set()

    # 与当前黄金数据集对应的业务术语
    for term in [
        "订单",
        "未发货",
        "已发货",
        "退款",
        "退货",
        "售后",
        "物流",
        "快递",
        "7 天",
        "客服",
        "发票",
        "企业发票",
        "公司名称",
        "纳税人识别号",
        "年假",
        "入职满一年",
        "报销",
        "差旅报销",
        "行程单",
        "审批记录",
        "无法确认",
    ]:
        if term in text:
            business_terms.add(term)

    # 提取每个中文字符，用于实现简单的文本重合度比较
    chinese_chars = {
        char for char in text
        if "\u4e00" <= char <= "\u9fff"
    }

    return business_terms | chinese_chars