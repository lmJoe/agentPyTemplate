# Command 用于向已暂停的 LangGraph 流程提交人工决定并恢复执行。
from langgraph.types import Command

# 构建带内存检查点的人工审核图，并创建图运行所需的初始状态。
from app.langgraph_hitl.graph_factory import build_memory_hitl_graph
from app.langgraph_hitl.schemas import create_initial_state


# LangGraphHITLService 是退款人工审核图的服务封装，提供三个主要操作：
# - start()：根据用户问题启动流程，并返回线程 ID 和执行结果。遇到需要人工审核的请求时，图可以暂停并保存状态。
# - resume()：根据租户、用户和会话信息找到原流程，提交 decision 并恢复执行。
# - get_state()：查询当前流程状态，包括已保存的数据和接下来要执行的节点。

class LangGraphHITLService:
    """封装人工审核图的启动、恢复和状态查询操作。"""

    def __init__(self):
        # 教学示例使用内存 checkpointer 保存流程状态。
        # 服务重启后内存状态会丢失；生产环境可换成持久化的 AsyncPostgresSaver。
        self.graph = build_memory_hitl_graph()

    def build_thread_id(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> str:
        """组合租户、用户和会话标识，生成流程线程 ID。"""

        # 同一组标识会得到同一个 thread_id，
        # 用于在启动、恢复和查询时找到同一条流程。
        return f"{tenant_id}:{user_id}:{conversation_id}"

    def build_config(
        self,
        thread_id: str,
    ) -> dict:
        """构造 LangGraph 所需的运行配置。"""

        return {
            "configurable": {
                "thread_id": thread_id
            }
        }

    def start(
        self,
        user_question: str,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> dict:
        """根据用户问题启动一条新的图流程。"""

        # 生成线程 ID 和图运行配置，以便保存本次流程的状态。
        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        config = self.build_config(thread_id)

        # 将用户问题转换为图的初始状态并运行。
        # 如果流程需要人工审核，图可能暂停并保存当前状态。
        result = self.graph.invoke(
            create_initial_state(user_question),
            config=config,
        )

        return {
            "thread_id": thread_id,
            "result": result,
        }

    def resume(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
        decision: dict,
    ) -> dict:
        """提交人工审核决定，并恢复对应的暂停流程。"""

        # 恢复时重新生成同一个 thread_id，确保找到原流程状态。
        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        config = self.build_config(thread_id)

        # Command(resume=decision) 把人工决定传给 interrupt，
        # 让图从暂停位置继续执行。
        result = self.graph.invoke(
            Command(resume=decision),
            config=config,
        )

        return {
            "thread_id": thread_id,
            "result": result,
        }

    def get_state(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> dict:
        """查询指定会话对应的图状态。"""

        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        config = self.build_config(thread_id)

        # 获取该线程最近保存的状态快照。
        snapshot = self.graph.get_state(config)

        return {
            "thread_id": thread_id,
            "values": snapshot.values,  # 当前图状态中的数据
            "next": snapshot.next,      # 接下来要执行的节点
            "config": snapshot.config,  # 与检查点关联的运行配置
        }


# 创建服务实例，供应用的其他模块导入和调用。
langgraph_hitl_service = LangGraphHITLService()