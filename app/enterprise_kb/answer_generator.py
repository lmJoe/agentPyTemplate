from app.advanced_retrieval.schemas import AdvancedRetrievalResponse
# 导入高级检索模块的返回数据模型

# 代码是一个教学版的 RAG（检索增强生成）回答生成器：它不调用真实大模型，而是根据检索到的上下文内容，用关键词匹配返回预设答案。
# 代码的执行逻辑是：
# 1. 检查检索是否失败、是否没有结果或上下文。
# 2. 从 context 中寻找业务关键词。
# 3. 命中关键词时，返回相应的固定答案。
# 4. 未命中任何规则时，直接返回最相关检索结果 best.content。
# 5. 无法确定答案时，统一返回“根据当前资料无法确认”。


class EnterpriseRAGAnswerGenerator:
    """
    企业知识库问答的回答生成器。

    教学版通过关键词匹配生成回答；
    真实项目通常会调用 LLM，并将用户问题和检索上下文一并传入模型。
    """

    def generate(
        self,
        question: str,
        retrieval_response: AdvancedRetrievalResponse,
    ) -> str:
        """
        根据用户问题和检索结果生成回答。

        参数：
        - question：用户提出的问题。
        - retrieval_response：检索模块返回的结果，通常包括结果列表、上下文和降级原因。

        返回：
        - 生成的文本答案。
        """

        # 如果检索模块已经说明无法回答，直接返回兜底回答
        if retrieval_response.fallback_reason:
            return "根据当前资料无法确认。"

        # 如果没有检索到任何相关文本块，无法基于资料回答
        if not retrieval_response.results:
            return "根据当前资料无法确认。"

        # 获取拼接后的检索上下文
        context = retrieval_response.context

        # 即使有检索结果，但没有可用上下文，也返回兜底回答
        if not context:
            return "根据当前资料无法确认。"

        # 根据上下文中的关键词匹配预设业务规则

        # 场景：订单尚未发货，用户希望退款
        if "未发货" in context and "退款" in context:
            return (
                "根据知识库资料，订单未发货时，用户可以申请取消订单并退款。"
                "退款通常会在审核通过后 1 到 3 个工作日原路返回。"
            )

        # 场景：订单已发货后的退货退款
        if "已发货" in context and "退货" in context:
            return (
                "根据知识库资料，订单已发货后，用户需要收到商品后再发起退货退款申请。"
                "如果商品存在质量问题，可以提交照片或视频凭证申请售后。"
            )

        # 场景：物流长期未更新
        if "物流超过 7 天" in context:
            return (
                "根据知识库资料，如果物流超过 7 天没有更新，建议联系客服协助核查。"
            )

        # 场景：企业发票信息
        if "企业发票" in context or "纳税人识别号" in context:
            return (
                "根据知识库资料，企业发票需要填写公司名称和纳税人识别号。"
            )

        # 场景：员工年假
        if "年假" in context:
            return (
                "根据知识库资料，员工入职满一年后，可以按照公司制度申请年假。"
            )

        # 场景：差旅报销
        if "差旅报销" in context or "审批记录" in context:
            return (
                "根据知识库资料，差旅报销需要提交发票、行程单和审批记录。"
            )

        # 若没有命中预设规则，则使用最相关的第一条检索结果作为兜底内容
        # 前面已确认 results 非空，因此这里访问 results[0] 是安全的
        best = retrieval_response.results[0]

        return (
            "根据知识库资料，可以参考以下内容："
            f"{best.content}"
        )