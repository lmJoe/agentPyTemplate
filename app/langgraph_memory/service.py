from app.langgraph_memory.demo_09_ecommerce_memory_graph import build_graph
from app.langgraph_memory.schemas import (
    MemoryContext,
    create_initial_memory_state,
)

# 段代码在已有 LangGraph 图的基础上封装了一个服务类，方便应用代码调用：
# - chat(...) 根据租户、用户和会话生成 thread_id，运行一轮对话，并返回回答、意图、召回或新增的记忆以及日志。
# - list_memories(...) 查询指定用户某一类别下保存的长期记忆。
# - 模块加载时创建 langgraph_memory_service 实例，其他模块可直接导入使用。
# thread_id 用于区分对话线程；`tenant_id` 和 user_id 则通过 MemoryContext 传给图，用于隔离不同用户的长期记忆。当前图和存储由 build_graph() 创建，因此其具体持久化行为取决于该函数配置的存储实现。


class LangGraphMemoryService:
    """封装 LangGraph 图的调用和用户记忆查询。"""

    def __init__(self):
        # 创建图和它使用的长期记忆存储。
        self.graph, self.store = build_graph()

    def build_thread_id(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> str:
        """根据租户、用户和会话 ID 生成图检查点使用的线程 ID。"""

        # 同一组 ID 会映射到同一个线程，从而延续该会话的图状态。
        return f"{tenant_id}:{user_id}:{conversation_id}"

    def chat(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
        question: str,
    ) -> dict:
        """运行一轮对话，并整理图的结果供调用方使用。"""

        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 将用户问题、线程 ID 和运行时上下文传给图。
        # context 用于让图按租户和用户读取或写入长期记忆。
        result = self.graph.invoke(
            create_initial_memory_state(question),
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            },
            context=MemoryContext(
                tenant_id=tenant_id,
                user_id=user_id,
            ),
        )

        # 返回调用方通常需要的信息，而不是直接暴露整个图状态。
        return {
            "thread_id": thread_id,
            "answer": result["final_answer"],
            "intent": result["intent"],
            "recalled_memories": result["recalled_memories"],
            "new_memories": result["new_memories"],
            "logs": result["logs"],
        }

    def list_memories(
        self,
        tenant_id: str,
        user_id: str,
        memory_type: str = "preferences",
    ) -> list[dict]:
        """查询指定租户和用户在某个类别下保存的记忆。"""

        # namespace 必须与写入记忆时使用的命名空间一致。
        namespace = (
            tenant_id,
            user_id,
            memory_type,
        )

        items = self.store.search(namespace)

        # 将存储条目转换成普通字典，便于 API 或其他调用方使用。
        return [
            {
                "key": item.key,
                "value": item.value,
            }
            for item in items
        ]


# 创建模块级服务实例，供应用中的其他模块直接导入和使用。
langgraph_memory_service = LangGraphMemoryService()