# 导入 LangGraph 的 Command，用于恢复暂停的工作流
from langgraph.types import Command

# 导入电商智能体工作流构建函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入智能体上下文、追加用户消息和创建初始状态的函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    append_user_message,
    create_initial_state,
)


class LangGraphEcommerceAgentService:
    """封装电商智能体的对话、恢复、状态查询和记忆查询操作。"""

    def __init__(self):
        # 构建并保存工作流图和记忆存储
        self.graph, self.store = build_ecommerce_agent_graph()

    def build_thread_id(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> str:
        """组合租户、用户和会话标识，生成工作流线程 ID。"""
        return f"{tenant_id}:{user_id}:{conversation_id}"

    def build_context(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> EcommerceAgentContext:
        """创建本次智能体调用所需的上下文对象。"""
        return EcommerceAgentContext(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

    def build_config(self, thread_id: str) -> dict:
        """创建 LangGraph 配置，指定线程 ID 和递归执行上限。"""
        return {
            "configurable": {
                "thread_id": thread_id
            },
            "recursion_limit": 30,
        }

    async def chat(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
        question: str,
        is_new_conversation: bool = False,
    ) -> dict:
        """发送用户问题，并返回答复、意图、订单等处理结果。"""

        # 根据租户、用户和会话信息生成线程 ID
        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 为本次调用构建工作流配置和运行上下文
        config = self.build_config(thread_id)
        context = self.build_context(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 新会话创建初始状态；已有会话则将问题追加到对话中
        input_state = (
            create_initial_state(question)
            if is_new_conversation
            else append_user_message(question)
        )

        # 异步运行工作流，取得智能体处理结果
        result = await self.graph.ainvoke(
            input_state,
            config=config,
            context=context,
        )

        # 整理并返回调用方需要的字段
        return {
            "thread_id": thread_id,
            "answer": result.get("final_answer", ""),
            "intent": result.get("intent"),
            "order_id": result.get("order_id"),
            "order_info": result.get("order_info"),
            "risk_level": result.get("risk_level"),
            "need_human_confirm": result.get("need_human_confirm"),
            "pending_action": result.get("pending_action"),
            "pending_payload": result.get("pending_payload"),
            "recalled_memories": result.get("recalled_memories", []),
            "sources": result.get("sources", []),
            "logs": result.get("logs", []),
            "errors": result.get("errors", []),
        }

    async def resume(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
        decision: dict,
    ) -> dict:
        """将人工审核决定发送给暂停的工作流，并返回恢复后的结果。"""

        # 找到需要恢复的工作流线程
        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 构建恢复所需的配置和上下文
        config = self.build_config(thread_id)
        context = self.build_context(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 通过 Command(resume=...) 提交审核决定并恢复工作流
        result = await self.graph.ainvoke(
            Command(resume=decision),
            config=config,
            context=context,
        )

        # 返回恢复后的答复、审核决定、操作结果和日志
        return {
            "thread_id": thread_id,
            "answer": result.get("final_answer", ""),
            "human_decision": result.get("human_decision"),
            "action_result": result.get("action_result"),
            "logs": result.get("logs", []),
            "errors": result.get("errors", []),
        }

    async def get_state(
        self,
        tenant_id: str,
        user_id: str,
        conversation_id: str,
    ) -> dict:
        """查询指定对话线程当前保存的工作流状态。"""

        # 根据会话信息找到对应的线程
        thread_id = self.build_thread_id(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # 查询状态时需要提供对应的线程配置
        config = self.build_config(thread_id)

        # 获取工作流状态快照
        snapshot = await self.graph.aget_state(config)

        # 返回线程 ID、状态数据、后续待执行节点和配置
        return {
            "thread_id": thread_id,
            "values": snapshot.values,
            "next": snapshot.next,
            "config": snapshot.config,
        }

    def list_memories(
        self,
        tenant_id: str,
        user_id: str,
        memory_type: str = "preferences",
    ) -> list[dict]:
        """查询指定租户和用户在某类命名空间下保存的记忆。"""

        # 通过租户、用户和记忆类别确定记忆命名空间
        namespace = (
            tenant_id,
            user_id,
            memory_type,
        )

        # 搜索命名空间中的记忆，并整理成字典列表
        return [
            {
                "key": item.key,
                "value": item.value,
            }
            for item in self.store.search(namespace)
        ]


# 创建服务实例，供应用中的其他模块导入和调用
langgraph_ecommerce_agent_service = LangGraphEcommerceAgentService()