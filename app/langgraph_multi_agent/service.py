# 导入工作流工厂函数和初始状态创建函数。
from app.langgraph_multi_agent.graph_factory import create_multi_agent_graph
from app.langgraph_multi_agent.schemas import create_initial_multi_agent_state

# 代码将多个 Agent 工作流封装成一个服务接口：
# - 初始化时创建并保存电商和数据分析两种工作流。
# - 调用 chat(question, graph_type) 时，根据 graph_type 选择工作流。
# - 将用户问题转换为初始状态并执行工作流。
# - 返回最终答案、任务类型、计划、Agent 执行轨迹和日志。


class LangGraphMultiAgentService:
    """封装电商和数据分析工作流，提供统一的调用接口。"""

    def __init__(self):
        # 初始化时分别创建并保存两种工作流。
        self.ecommerce_graph = create_multi_agent_graph("ecommerce")
        self.data_analysis_graph = create_multi_agent_graph("data_analysis")

    def chat(
        self,
        question: str,
        graph_type: str = "ecommerce",
    ) -> dict:
        """运行指定类型的工作流，并返回答案及执行信息。"""

        # 根据 graph_type 选择工作流。
        # 目前只有明确指定 data_analysis 时才选择数据分析工作流，
        # 其他值都会使用电商工作流。
        graph = (
            self.data_analysis_graph
            if graph_type == "data_analysis"
            else self.ecommerce_graph
        )

        # 根据用户问题创建初始状态并运行工作流。
        # recursion_limit 限制单次调用中的图执行步数。
        result = graph.invoke(
            create_initial_multi_agent_state(question),
            config={
                "recursion_limit": 30
            },
        )

        # 只返回调用方需要的字段，而不是整个工作流状态。
        return {
            "answer": result["final_answer"],
            "task_type": result["task_type"],
            "plan": result["plan"],
            "agent_trace": result["agent_trace"],
            "logs": result["logs"],
        }


# 创建一个可供应用其他部分复用的服务实例。
langgraph_multi_agent_service = LangGraphMultiAgentService()