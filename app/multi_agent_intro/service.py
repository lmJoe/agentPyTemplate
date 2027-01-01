# asdict() 用于将 dataclass 实例递归转换为字典
from dataclasses import asdict

# 导入运行请求数据模型
from app.multi_agent_intro.schemas import MultiAgentRunRequest

# 导入多智能体主管，负责调度整个执行流程
from app.multi_agent_intro.supervisor import MultiAgentSupervisor

# 调用方（例如 API 或演示脚本）
#     ↓ 传入 user_goal 和 enable_review
# MultiAgentIntroService.run()
#     ↓ 构造 MultiAgentRunRequest
# MultiAgentSupervisor.run()
#     ↓ 拆分、执行、汇总和可选审核
# MultiAgentRunResult
#     ↓ asdict()
# 字典结果


class MultiAgentIntroService:
    """
    多智能体入门服务。

    对外提供两个功能：
    1. explain_single_agent_problem() 返回教学说明。
    2. run() 接收用户目标并启动多智能体流程。

    API 接口或演示脚本可以通过这个服务调用主管，
    无须自行组装 MultiAgentRunRequest。
    """

    def __init__(self):
        # 创建主管实例，后续由它拆解和调度任务。
        self.supervisor = MultiAgentSupervisor()

    def explain_single_agent_problem(self) -> dict:
        """
        返回固定的教学说明，包括单智能体流程、
        可能遇到的问题和多智能体的分工方式。
        """

        return {
            # 一个单智能体可能需要完成的工作步骤。
            "single_agent_flow": [
                "接收任务",
                "理解需求",
                "调用工具",
                "分析结果",
                "生成答案",
                "自我审查",
            ],

            # 教学示例中列出的潜在问题。
            "problems": [
                "上下文容易污染",
                "工具太多容易选错",
                "复杂任务容易遗漏步骤",
                "串行执行效率低",
                "自我审查不稳定",
                "权限隔离困难",
            ],

            # 示例多智能体系统中的角色分工。
            "multi_agent_solution": [
                "Supervisor 负责拆解和调度",
                "Research Agent 负责资料整理",
                "Data Agent 负责数据分析",
                "Writer Agent 负责报告写作",
                "Reviewer Agent 负责审查",
            ],
        }

    def run(
        self,
        user_goal: str,              # 用户希望完成的目标
        enable_review: bool = True,  # 是否启用审核，默认启用
    ) -> dict:
        """
        启动一次多智能体运行，并以字典形式返回结果。

        user_goal 是原始用户需求。
        enable_review 控制主管是否调用审核智能体。
        """

        # 将普通参数封装为主管需要的请求对象。
        # 然后调用主管的 run()，获得 MultiAgentRunResult。
        result = self.supervisor.run(
            MultiAgentRunRequest(
                user_goal=user_goal,
                enable_review=enable_review,
            )
        )

        # 将结果数据类递归转换为字典。
        # 其中嵌套的任务、工作结果和审核结果也会转换。
        return asdict(result)


# 在模块加载时创建一个服务实例，供其他模块导入使用。
multi_agent_intro_service = MultiAgentIntroService()