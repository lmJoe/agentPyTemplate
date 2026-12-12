# 导入高级检索模块的响应数据结构
from app.advanced_retrieval.schemas import AdvancedRetrievalResponse


# 处理流程是：
# 1. 检索模块有兜底原因，或没有检索结果：返回“根据当前资料无法确认”。
# 2. 有结果时：取排序第一的 best.content。
# 3. 根据知识片段中的关键词，匹配退款、物流、发票、年假、报销等固定回答。
# 4. 若没有命中任何规则，直接返回检索到的内容作为参考。



class SimpleGroundedAnswerGenerator:
    """
    教学版 Grounded Answer Generator（基于检索内容生成回答）。

    真实项目中通常会在这里调用 LLM，并将检索到的内容作为上下文。
    本示例为了避免依赖外部模型服务，使用固定规则生成答案。
    """

    def generate(
        self,
        query: str,
        retrieval_response: AdvancedRetrievalResponse,
    ) -> str:
        """
        根据检索结果生成回答。

        参数：
        - query：用户原始问题。目前规则中未直接使用，
          但保留该参数以便后续替换为 LLM 实现。
        - retrieval_response：高级检索模块返回的结果。

        返回：
        - 面向用户的回答文本。
        """

        # 若检索模块已明确给出兜底原因，
        # 例如低置信度、无匹配资料或权限不足，则不继续生成具体答案。
        if retrieval_response.fallback_reason:
            return "根据当前资料无法确认。"

        # 没有任何检索结果时，避免模型或规则凭空编造答案。
        if not retrieval_response.results:
            return "根据当前资料无法确认。"

        # 默认认为 results 已按相关度从高到低排序，
        # 因此只使用第一条、即最相关的检索结果。
        best = retrieval_response.results[0]
        content = best.content

        # 场景 1：订单未发货时的退款规则
        if "未发货" in content and "退款" in content:
            return (
                "根据资料，订单未发货时，用户可以申请取消订单并退款。"
                "退款通常会在审核通过后 1 到 3 个工作日原路返回。"
            )

        # 场景 2：订单已发货后的退货退款规则
        if "已发货" in content and "退货" in content:
            return (
                "根据资料，订单已发货后，用户需要收到商品后再发起退货退款申请。"
                "如果商品存在质量问题，可以提交照片或视频凭证。"
            )

        # 场景 3：物流超过 7 天未更新
        if "物流超过 7 天" in content:
            return (
                "根据资料，如果物流超过 7 天没有更新，建议联系客服协助核查。"
            )

        # 场景 4：企业发票信息填写要求
        if "企业发票" in content:
            return (
                "根据资料，企业发票需要填写公司名称和纳税人识别号。"
            )

        # 场景 5：员工年假申请条件
        if "年假" in content:
            return (
                "根据资料，员工入职满一年后，可以按照公司制度申请年假。"
            )

        # 场景 6：差旅报销所需材料
        if "差旅报销" in content:
            return (
                "根据资料，差旅报销需要提交发票、行程单和审批记录。"
            )

        # 没有匹配到预定义业务规则时，
        # 返回最佳检索片段，确保回答仍然有资料依据。
        return f"根据资料，可以参考以下内容：{content}"