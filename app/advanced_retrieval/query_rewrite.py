import re

from app.advanced_retrieval.schemas import (
    MultiQueryResult,
    QueryRewriteResult,
)

# RuleBasedQueryRewriter：根据用户问题中的关键词识别意图，例如退款、物流、发票、请假和报销；随后补充关键词、设置文档过滤条件，并生成更适合检索系统使用的查询语句。
# RuleBasedMultiQueryExpander：基于原始问题和识别出的意图，生成多个不同表达方式的问题。例如“退款”会扩展出“取消订单退款流程”“退款审核通过后多久到账”等查询，从而提高知识库检索到相关内容的概率。
class RuleBasedQueryRewriter:
    """
    基于规则的问题改写器。

    适合教学、原型或规则明确的场景：
    - 识别用户问题所属意图；
    - 提取或补充检索关键词；
    - 为检索系统生成更完整、更适合搜索的查询语句；
    - 增加文档类型过滤条件。

    生产环境中可以替换为 LLM + Structured Output。
    """

    def rewrite(
        self,
        query: str,
    ) -> QueryRewriteResult:
        """
        改写用户原始问题，并返回结构化结果。

        Args:
            query: 用户输入的原始问题。

        Returns:
            QueryRewriteResult:
            包含原始问题、改写后的问题、识别意图、关键词和过滤条件。
        """
        normalized = query.strip()
        # 去掉用户输入前后的空白字符，便于后续关键词判断。

        intent = "general"
        # 默认意图：通用问题。

        keywords: list[str] = []
        # 用于补充检索语义的关键词列表。

        filters: dict[str, str] = {}
        # 检索时使用的元数据过滤条件，例如限制文档类型。

        # 根据问题中出现的词语判断其意图。
        if any(word in normalized for word in ["退钱", "退款", "不想要", "取消订单"]):
            intent = "refund"
            keywords.extend(["退款", "取消订单", "未发货", "售后"])
            filters["doc_type"] = "after_sales"

        elif any(word in normalized for word in ["快递", "物流", "配送", "没动"]):
            intent = "logistics"
            keywords.extend(["物流", "快递", "配送", "更新"])
            filters["doc_type"] = "logistics"

        elif any(word in normalized for word in ["发票", "抬头", "纳税人"]):
            intent = "invoice"
            keywords.extend(["发票", "企业", "个人", "纳税人识别号"])
            filters["doc_type"] = "invoice"

        elif any(word in normalized for word in ["年假", "请假", "休假"]):
            intent = "leave"
            keywords.extend(["年假", "请假", "员工手册"])
            filters["doc_type"] = "employee_handbook"

        elif any(word in normalized for word in ["报销", "差旅", "行程单"]):
            intent = "reimbursement"
            keywords.extend(["报销", "差旅", "发票", "审批记录"])
            filters["doc_type"] = "employee_handbook"

        # 根据识别出的意图，生成更适合检索的查询语句。
        rewritten_query = self._build_rewritten_query(
            original_query=normalized,
            intent=intent,
            keywords=keywords,
        )

        return QueryRewriteResult(
            original_query=query,
            rewritten_query=rewritten_query,
            intent=intent,
            keywords=keywords,
            filters=filters,
        )

    def _build_rewritten_query(
        self,
        original_query: str,
        intent: str,
        keywords: list[str],
    ) -> str:
        """
        根据意图构造用于检索的改写问题。

        对于已知意图，直接返回预先设计好的检索语句；
        对于通用问题，则保留原问题并追加提取到的关键词。
        """
        if intent == "refund":
            return "订单未发货取消订单退款规则 退款到账时间 售后规则"

        if intent == "logistics":
            return "物流配送进度 快递超过 7 天未更新 客服核查"

        if intent == "invoice":
            return "电子发票 企业发票 抬头 纳税人识别号"

        if intent == "leave":
            return "员工手册 年假制度 年假申请 条件"

        if intent == "reimbursement":
            return "差旅报销 发票 行程单 审批记录 报销制度"

        # 通用问题如果提取到了关键词，则将关键词拼接到原问题之后。
        if keywords:
            return f"{original_query} {' '.join(keywords)}"

        # 没有匹配意图和关键词时，直接使用原问题。
        return original_query


class RuleBasedMultiQueryExpander:
    """
    基于规则的多查询扩展器。

    一个用户问题可能有多种表达方式。该类会围绕原问题生成多个相近查询，
    以提升向量检索或关键词检索的召回率。
    """

    def expand(
        self,
        query: str,
        rewrite_result: QueryRewriteResult | None = None,
    ) -> MultiQueryResult:
        """
        为一个问题生成多个检索查询。

        Args:
            query: 用户的原始问题。
            rewrite_result: 可选的问题改写结果，用于获取意图和改写后的查询。

        Returns:
            MultiQueryResult: 包含原始问题和去重后的查询列表。
        """
        queries = [query]
        # 始终保留用户原始问题。

        if rewrite_result:
            # 添加改写后的检索问题。
            queries.append(rewrite_result.rewritten_query)

            # 根据不同意图扩展更具体、更可能命中文档的问法。
            if rewrite_result.intent == "refund":
                queries.extend([
                    "未发货订单可以退款吗",
                    "取消订单退款流程",
                    "退款审核通过后多久到账",
                ])

            elif rewrite_result.intent == "logistics":
                queries.extend([
                    "物流超过 7 天没有更新怎么办",
                    "如何查询快递配送进度",
                ])

            elif rewrite_result.intent == "invoice":
                queries.extend([
                    "企业发票需要填写什么",
                    "电子发票申请规则",
                ])

            elif rewrite_result.intent == "leave":
                queries.extend([
                    "员工入职多久可以申请年假",
                    "年假制度",
                ])

            elif rewrite_result.intent == "reimbursement":
                queries.extend([
                    "差旅报销需要什么材料",
                    "报销需要发票和审批记录吗",
                ])

        # 去重并保持原有顺序。
        deduped = []
        seen = set()

        for item in queries:
            # 将连续空白字符压缩为一个空格，并去除首尾空白。
            cleaned = re.sub(r"\s+", " ", item.strip())

            # 忽略空字符串，且只保留第一次出现的查询。
            if cleaned and cleaned not in seen:
                deduped.append(cleaned)
                seen.add(cleaned)

        return MultiQueryResult(
            original_query=query,
            queries=deduped,
        )