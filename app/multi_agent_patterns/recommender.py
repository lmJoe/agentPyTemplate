# 导入协作模式枚举和推荐结果数据类
from app.multi_agent_patterns.schemas import (
    CollaborationPattern,
    PatternRecommendation,
)

# 根据用户目标中的关键词，推荐一种多智能体协作模式，并返回推荐原因和提示信息
# | 匹配顺序 | 关键词示例 | 推荐模式 |
# |---|---|---|
# | 1 | 退款、售后、物流、客服、转人工 | `HANDOFF`，任务交接 |
# | 2 | 竞品、多个、多份、多文档、多地区 | `PARALLEL`，多个工作者处理 |
# | 3 | 评审、决策、风险、合规、投资、方案对比 | `DEBATE`，多角度审查 |
# | 4 | 报告、流程、固定步骤、生成 | `PIPELINE`，流水线 |
# | 5 | 长任务、中间产物、工作区、文件 | `BLACKBOARD`，共享黑板 |
# | 无匹配 | 其他输入，包括空字符串 | `SUPERVISOR`，主管模式 |

class MultiAgentPatternRecommender:
    """根据用户目标中的关键词推荐多智能体协作模式。"""

    def recommend(
        self,
        user_goal: str,  # 用户输入的任务目标
    ) -> PatternRecommendation:
        """返回推荐模式、推荐原因和需要注意的问题。"""

        # 保存默认推荐时需要返回的提示信息
        warnings: list[str] = []

        # 第一类：客服、售后、退款和物流问题
        # any() 表示只要列表中有一个关键词出现在目标里，就满足条件
        if any(word in user_goal for word in ["退款", "售后", "物流", "客服", "转人工"]):
            return PatternRecommendation(
                user_goal=user_goal,
                recommended_pattern=CollaborationPattern.HANDOFF,
                reason="用户目标属于多阶段客服流程，适合用 Handoff 在不同专业 Agent 之间转交。",
                warnings=[],
            )

        # 第二类：目标中包含多个分析对象或多个资料来源
        if any(word in user_goal for word in ["竞品", "多个", "多份", "多文档", "多地区"]):
            return PatternRecommendation(
                user_goal=user_goal,
                recommended_pattern=CollaborationPattern.PARALLEL,
                reason="任务可以拆成多个独立子任务并行执行，适合 Parallel Workers。",
                warnings=["注意并发成本和结果去重。"],
            )

        # 第三类：需要评审、分析风险或比较方案的任务
        if any(word in user_goal for word in ["评审", "决策", "风险", "合规", "投资", "方案对比"]):
            return PatternRecommendation(
                user_goal=user_goal,
                recommended_pattern=CollaborationPattern.DEBATE,
                reason="任务需要多个视角审查和裁决，适合 Debate / Critic 模式。",
                warnings=["需要设置停止条件，避免无休止争论。"],
            )

        # 第四类：生成报告或按照固定步骤完成的任务
        if any(word in user_goal for word in ["报告", "流程", "固定步骤", "生成"]):
            return PatternRecommendation(
                user_goal=user_goal,
                recommended_pattern=CollaborationPattern.PIPELINE,
                reason="任务有比较固定的顺序，适合 Pipeline。",
                warnings=[],
            )

        # 第五类：涉及长期任务、中间产物或共享文件的任务
        if any(word in user_goal for word in ["长任务", "中间产物", "工作区", "文件"]):
            return PatternRecommendation(
                user_goal=user_goal,
                recommended_pattern=CollaborationPattern.BLACKBOARD,
                reason="任务中间产物较多，适合 Blackboard 共享工作区。",
                warnings=["需要设计读写权限和版本管理。"],
            )

        # 如果没有匹配到前面的关键词，添加一条默认提示
        warnings.append("如果任务很简单，不建议使用 Multi-Agent。")

        # 默认推荐主管模式
        return PatternRecommendation(
            user_goal=user_goal,
            recommended_pattern=CollaborationPattern.SUPERVISOR,
            reason="默认推荐 Supervisor，适合企业场景下的可控调度和审计。",
            warnings=warnings,
        )