import uuid  # 用于生成唯一的偏好记忆键
from typing import Literal  # 用于声明路由函数可能返回的固定字符串类型

from langchain_core.messages import AIMessage  # LangChain 的 AI 消息类型，用于记录助手回复
from langgraph.checkpoint.memory import InMemorySaver  # 内存检查点保存器，用于保存图执行状态
from langgraph.graph import END, START, StateGraph  # LangGraph 的开始、结束标记和状态图构造器
from langgraph.runtime import Runtime  # 节点运行时对象，提供 context 和 store 等运行时资源
from langgraph.store.memory import InMemoryStore  # 基于内存的长期数据存储
from langgraph.types import interrupt  # 暂停图执行并等待人工输入的函数

from app.langgraph_ecommerce_agent.mock_services import (  # 导入模拟的电商业务服务
    extract_order_id_from_text,  # 从文本中提取订单号
    mock_execute_refund,  # 模拟执行退款
    mock_query_logistics,  # 模拟查询物流
    mock_query_order,  # 模拟查询订单
    mock_retrieve_policy,  # 模拟检索售后规则
    mock_transfer_human,  # 模拟转接人工客服
)
from app.langgraph_ecommerce_agent.schemas import (  # 导入图所使用的上下文和状态类型
    EcommerceAgentContext,  # 存放租户、用户等运行上下文
    EcommerceAgentState,  # 存放一次客服会话中的状态数据
)


def recall_memory_node(  # 定义“召回用户记忆”节点
    state: EcommerceAgentState,  # 当前图状态；本函数未直接读取其中的字段
    runtime: Runtime[EcommerceAgentContext],  # 运行时对象，提供上下文和记忆存储
) -> dict:  # 返回需要更新到图状态中的字段
    namespace = (  # 构造记忆的命名空间，隔离不同租户和用户的数据
        runtime.context.tenant_id,  # 当前租户 ID
        runtime.context.user_id,  # 当前用户 ID
        "preferences",  # 将记忆归类到“用户偏好”
    )

    items = runtime.store.search(namespace)  # 在该用户的偏好命名空间中搜索已保存记忆

    memories = []  # 初始化本轮要提供给后续节点的记忆列表

    for item in items:  # 遍历搜索到的每条记忆
        value = item.value  # 读取记忆内容
        memories.append({  # 整理记忆字段，统一后续节点使用的数据结构
            "key": item.key,  # 记忆在存储中的唯一键
            "type": value.get("type", "preference"),  # 记忆类型；未设置时默认为偏好
            "content": value.get("content", ""),  # 偏好内容；未设置时为空字符串
            "confidence": value.get("confidence", 0.8),  # 可信度；未设置时默认为 0.8
            "source": value.get("source", "store"),  # 记忆来源；未设置时标记为 store
        })

    return {  # 将本节点的结果写回图状态
        "recalled_memories": memories,  # 保存召回的偏好列表
        "logs": [f"recall_memory：召回 {len(memories)} 条用户偏好"],  # 记录召回数量
        "agent_trace": [  # 记录可追踪的节点执行信息
            {
                "node_name": "recall_memory",  # 当前节点名称
                "input_summary": "tenant_id + user_id",  # 输入摘要
                "output_summary": f"召回 {len(memories)} 条偏好",  # 输出摘要
                "route_to": "classify_intent",  # 下一步预期路由
                "reason": "回答前先获取用户长期偏好",  # 记录此步骤的目的
            }
        ],
    }


def classify_intent_node(state: EcommerceAgentState) -> dict:  # 定义“识别用户意图”节点
    question = state["user_question"]  # 读取用户当前输入

    if "记住" in question or "以后回答" in question or "以后你" in question:  # 检查是否在要求记住偏好
        intent = "remember_preference"  # 标记为记忆偏好意图
    elif "人工" in question or "客服" in question and "人工" in question:  # 检查是否要求人工服务
        intent = "human_service"  # 标记为人工客服意图
    elif "退款" in question or "退货" in question:  # 检查是否涉及退款或退货
        intent = "refund"  # 标记为退款意图
    elif "物流" in question or "快递" in question:  # 检查是否查询物流
        intent = "logistics"  # 标记为物流查询意图
    elif "售后" in question or "规则" in question:  # 检查是否咨询售后规则
        intent = "after_sales"  # 标记为售后规则意图
    elif "订单" in question:  # 检查是否查询订单
        intent = "query_order"  # 标记为订单查询意图
    elif state.get("intent") in ["refund", "query_order", "logistics"]:  # 若本轮没匹配关键词，检查上一轮意图
        # 支持多轮续聊。  # 说明此分支用于保持前一轮业务意图
        # 比如上一轮问“我要退款”，这一轮只补充“订单号是 10002”。  # 用户补充信息时沿用退款意图
        intent = state["intent"]  # 继承上一轮的退款、订单查询或物流意图
    else:  # 以上条件均不满足
        intent = "general"  # 作为普通咨询处理

    return {  # 返回意图识别结果
        "intent": intent,  # 保存识别出的意图
        "logs": [f"classify_intent：intent={intent}"],  # 记录识别结果
    }


def route_by_intent(  # 定义根据意图选择分支的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal[  # 限制路由结果只能是下面列出的字符串
    "remember",  # 记忆偏好分支
    "general",  # 普通问答分支
    "human",  # 人工客服分支
    "policy_only",  # 仅查询规则分支
    "need_order",  # 需要订单信息的分支
]:
    intent = state["intent"]  # 读取已识别的意图

    if intent == "remember_preference":  # 用户要求记住偏好
        return "remember"  # 路由到写入记忆节点

    if intent == "general":  # 普通咨询
        return "general"  # 路由到普通回答节点

    if intent == "human_service":  # 要求人工客服
        return "human"  # 路由到人工转接节点

    if intent == "after_sales":  # 咨询售后规则
        return "policy_only"  # 路由到规则查询节点

    return "need_order"  # 其余业务意图默认进入订单信息处理分支


def write_memory_node(  # 定义“写入用户记忆”节点
    state: EcommerceAgentState,  # 当前图状态，提供用户原始请求
    runtime: Runtime[EcommerceAgentContext],  # 运行时对象，提供用户上下文和存储
) -> dict:  # 返回更新图状态的字段
    namespace = (  # 构造用户偏好记忆的命名空间
        runtime.context.tenant_id,  # 当前租户 ID
        runtime.context.user_id,  # 当前用户 ID
        "preferences",  # 偏好记忆分类
    )

    memory = {  # 组织要保存的记忆内容
        "type": "preference",  # 将该记忆标记为用户偏好
        "content": state["user_question"],  # 保存用户提出的原始偏好描述
        "confidence": 0.85,  # 设置该记忆的可信度
        "source": "user_explicit_request",  # 标记记忆来自用户的明确请求
    }

    key = f"pref_{uuid.uuid4().hex}"  # 生成唯一键，避免覆盖其他记忆

    runtime.store.put(  # 将记忆写入长期存储
        namespace,  # 指定记忆所属命名空间
        key,  # 指定这条记忆的唯一键
        memory,  # 指定要保存的记忆数据
    )

    answer = "好的，我已经记住这个偏好。"  # 准备回复用户的确认消息

    return {  # 返回节点产生的状态更新
        "new_memories": [  # 记录本轮新写入的记忆
            {
                "key": key,  # 保存新记忆的键
                **memory,  # 合并记忆的类型、内容、可信度和来源
            }
        ],
        "final_answer": answer,  # 设置最终回复内容
        "is_finished": True,  # 标记本轮流程已完成
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手确认消息
        ],
        "logs": [f"write_memory：写入用户偏好 key={key}"],  # 记录写入操作
    }


def general_answer_node(state: EcommerceAgentState) -> dict:  # 定义普通咨询回答节点
    memory_text = "\n".join(  # 将召回的偏好内容拼成多行文本
        memory["content"]  # 取出每条记忆的内容
        for memory in state["recalled_memories"]  # 遍历召回的用户记忆
    )

    if memory_text:  # 如果找到了用户偏好
        answer = (  # 组织包含偏好信息的回答
            "您好，我可以帮您查询订单、查看物流、咨询退款和售后规则。"  # 介绍客服可以处理的事项
            f"我也会参考你的偏好：{memory_text}"  # 告知会参考已记住的偏好
        )
    else:  # 如果没有找到用户偏好
        answer = (  # 组织普通客服回答
            "您好，我可以帮您查询订单、查看物流、咨询退款和售后规则。"  # 介绍客服能力
            "如果涉及高风险退款，我会先提交人工确认。"  # 说明高风险退款需要人工确认
        )

    return {  # 返回普通问答节点的结果
        "draft_answer": answer,  # 保存待审核的草稿回答
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手的回答消息
        ],
        "logs": ["general_answer：普通回答完成"],  # 记录普通回答已生成
    }


async def transfer_human_node(state: EcommerceAgentState) -> dict:  # 定义异步人工客服转接节点
    result = await mock_transfer_human(  # 调用模拟服务创建人工客服工单
        reason=state["user_question"],  # 将用户原始问题作为转接原因
    )

    answer = f"我已经为您转接人工客服，工单号：{result['ticket_id']}。"  # 根据工单号组织回复

    return {  # 返回人工转接结果
        "action_result": result,  # 保存模拟转接服务的执行结果
        "draft_answer": answer,  # 保存待审核的回复
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加转接确认消息
        ],
        "logs": ["transfer_human：已创建人工客服工单"],  # 记录已创建工单
    }


def build_policy_query_node(state: EcommerceAgentState) -> dict:  # 定义售后规则查询语句构造节点
    if state["intent"] == "after_sales":  # 如果用户直接咨询售后规则
        query = state["user_question"]  # 使用用户原话作为检索语句
    elif state["order_info"] and state["order_info"].get("status") == "paid":  # 如果订单已付款但未发货
        query = "订单未发货退款规则"  # 查询未发货订单退款规则
    elif state["order_info"] and state["order_info"].get("status") == "shipped":  # 如果订单已发货
        query = "订单已发货退货退款规则"  # 查询已发货订单退货退款规则
    else:  # 订单状态不符合前两种情况
        query = "售后规则"  # 使用通用售后规则作为检索语句

    return {  # 返回规则查询内容
        "policy_query": query,  # 保存后续知识库检索所需的问题
        "logs": [f"build_policy_query：policy_query={query}"],  # 记录构造的检索语句
    }


async def retrieve_policy_node(state: EcommerceAgentState) -> dict:  # 定义异步售后规则检索节点
    result = await mock_retrieve_policy(  # 调用模拟知识库检索服务
        query=state["policy_query"],  # 用构造好的查询语句检索规则
    )

    return {  # 返回检索结果
        "rag_hit": result["hit"],  # 是否命中知识库
        "policy_answer": result["answer"],  # 知识库返回的规则内容
        "sources": result["sources"],  # 保存规则来源信息
        "logs": [f"retrieve_policy：rag_hit={result['hit']}"],  # 记录检索是否命中
    }


def route_after_policy(  # 定义规则检索后的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal["answer_policy", "assess_risk", "policy_fallback"]:  # 声明可能的路由结果
    if not state["rag_hit"] or not state["sources"]:  # 检查是否未命中或缺少来源
        return "policy_fallback"  # 无可靠规则时进入兜底回答

    if state["intent"] == "refund":  # 如果本次意图是退款
        return "assess_risk"  # 继续评估退款风险

    return "answer_policy"  # 其他售后咨询直接回答规则


def answer_policy_node(state: EcommerceAgentState) -> dict:  # 定义售后规则回答节点
    answer = (  # 组合知识库答案和来源提示
        f"{state['policy_answer']}"  # 插入知识库检索到的规则内容
        " 回答依据来自售后规则知识库。"  # 提醒用户答案来自规则知识库
    )

    return {  # 返回规则回答
        "draft_answer": answer,  # 保存待审核回答
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手消息
        ],
        "logs": ["answer_policy：售后规则回答完成"],  # 记录规则回答已生成
    }


def policy_fallback_node(state: EcommerceAgentState) -> dict:  # 定义知识库未命中的兜底节点
    answer = "根据当前知识库无法确认，建议联系人工客服进一步处理。"  # 生成不确定时的安全提示

    return {  # 返回兜底回答
        "draft_answer": answer,  # 保存待审核回答
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手消息
        ],
        "logs": ["policy_fallback：知识库未命中"],  # 记录知识库未命中
    }


def extract_order_id_node(state: EcommerceAgentState) -> dict:  # 定义订单号提取节点
    order_id = extract_order_id_from_text(  # 调用工具从用户文本提取订单号
        state["user_question"]  # 传入用户当前问题
    )

    if not order_id:  # 如果当前文本中没有订单号
        order_id = state.get("order_id")  # 尝试沿用状态中已有的订单号

    return {  # 返回提取结果
        "order_id": order_id,  # 保存订单号
        "logs": [f"extract_order_id：order_id={order_id}"],  # 记录订单号提取结果
    }


def route_after_extract_order_id(  # 定义订单号提取后的分支路由
    state: EcommerceAgentState,  # 当前图状态
) -> Literal["ask_order_id", "query_order"]:  # 可能追问订单号或查询订单
    if not state["order_id"]:  # 如果没有可用订单号
        return "ask_order_id"  # 路由到追问节点

    return "query_order"  # 有订单号时路由到查询节点


def ask_order_id_node(state: EcommerceAgentState) -> dict:  # 定义缺少订单号时的追问节点
    if state["intent"] == "refund":  # 当前是退款咨询
        answer = "请您提供订单号，我才能继续判断退款规则。"  # 追问退款处理所需订单号
    elif state["intent"] == "logistics":  # 当前是物流查询
        answer = "请您提供订单号，我才能继续查询物流。"  # 追问物流查询所需订单号
    else:  # 其他需要订单号的意图
        answer = "请您提供订单号，我才能继续查询订单状态。"  # 追问订单状态查询所需订单号

    return {  # 返回追问结果
        "draft_answer": answer,  # 保存待审核的追问
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手追问消息
        ],
        "logs": ["ask_order_id：缺少订单号，追问用户"],  # 记录缺少订单号
    }


async def query_order_node(state: EcommerceAgentState) -> dict:  # 定义异步订单查询节点
    result = await mock_query_order(  # 调用模拟订单查询服务
        order_id=state["order_id"],  # 传入要查询的订单号
    )

    if not result["success"]:  # 如果订单查询失败
        return {  # 返回失败状态
            "order_info": result.get("data"),  # 保存服务返回的数据（可能为空）
            "errors": [result["error"]],  # 保存错误信息
            "logs": [f"query_order：失败 {result['error']}"],  # 记录失败原因
        }

    return {  # 查询成功时返回订单信息
        "order_info": result["data"],  # 保存订单详情
        "logs": [f"query_order：成功 {result['data']['status_text']}"],  # 记录订单状态
    }


def route_after_query_order(  # 定义订单查询后的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal[  # 限定可返回的路由标签
    "order_not_found",  # 订单不存在分支
    "logistics",  # 查询物流分支
    "need_policy",  # 需要查询退款规则分支
    "answer_order",  # 直接回答订单状态分支
]:
    if state["errors"] and "order_not_found" in state["errors"]:  # 检查是否存在订单不存在错误
        return "order_not_found"  # 路由到订单未找到提示

    if state["intent"] == "logistics":  # 用户要查询物流
        return "logistics"  # 路由到物流查询

    if state["intent"] == "refund":  # 用户要申请退款
        return "need_policy"  # 先查询售后规则，再评估退款

    return "answer_order"  # 其他订单相关问题直接回答订单状态


def order_not_found_node(state: EcommerceAgentState) -> dict:  # 定义订单不存在时的回答节点
    answer = "没有查询到该订单，请您检查订单号是否正确。"  # 提示用户核对订单号

    return {  # 返回订单不存在的回复
        "draft_answer": answer,  # 保存待审核回答
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手回复
        ],
        "logs": ["order_not_found：订单不存在"],  # 记录未查到订单
    }


async def query_logistics_node(state: EcommerceAgentState) -> dict:  # 定义异步物流查询节点
    result = await mock_query_logistics(  # 调用模拟物流查询服务
        order_info=state["order_info"],  # 根据订单详情查询关联物流
    )

    if not result["success"]:  # 如果物流查询失败
        answer = result["message"]  # 使用服务返回的错误提示
    else:  # 如果物流查询成功
        data = result["data"]  # 读取物流数据
        answer = (  # 拼接物流信息回复
            f"物流公司：{data['tracking_company']}，"  # 显示物流公司
            f"物流单号：{data['tracking_no']}，"  # 显示物流单号
            f"最新节点：{data['latest_event']}"  # 显示最新物流进度
        )

    return {  # 返回物流查询结果
        "draft_answer": answer,  # 保存待审核的物流答复
        "logs": ["query_logistics：物流查询完成"],  # 记录物流查询完成
    }


def answer_order_node(state: EcommerceAgentState) -> dict:  # 定义订单状态回答节点
    order_info = state["order_info"]  # 读取订单详情

    answer = f"您的订单当前状态是：{order_info['status_text']}。"  # 先生成订单状态说明

    if order_info.get("tracking_no"):  # 如果订单已经有关联物流单号
        answer += (  # 将物流信息追加到订单答复
            f"物流公司：{order_info['tracking_company']}，"  # 添加物流公司
            f"物流单号：{order_info['tracking_no']}，"  # 添加物流单号
            f"最新节点：{order_info['latest_event']}。"  # 添加最新物流节点
        )

    return {  # 返回订单查询回答
        "draft_answer": answer,  # 保存待审核回答
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手消息
        ],
        "logs": ["answer_order：订单回答完成"],  # 记录订单回答完成
    }


def assess_risk_node(state: EcommerceAgentState) -> dict:  # 定义退款风险评估节点
    order_info = state["order_info"] or {}  # 取订单详情；为空时使用空字典防止取字段报错
    amount = float(order_info.get("amount", 0))  # 将退款金额转换为浮点数，缺省为 0
    status = order_info.get("status")  # 读取订单状态

    pending_payload = {  # 整理待执行退款操作所需参数
        "order_id": order_info.get("order_id"),  # 退款对应的订单号
        "amount": amount,  # 退款金额
        "currency": order_info.get("currency", "CNY"),  # 货币类型，默认人民币
        "reason": "用户申请退款",  # 退款原因
    }

    if status != "paid":  # 如果订单不是已付款状态
        return {  # 将其标记为高风险并要求人工审核
            "risk_level": "high",  # 风险等级为高
            "need_human_confirm": True,  # 需要人工确认
            "pending_action": "refund_order",  # 待执行动作是退款
            "pending_payload": pending_payload,  # 保存退款参数
            "logs": ["assess_risk：非待发货订单退款，高风险"],  # 记录风险判断原因
        }

    if amount >= 500:  # 如果退款金额达到或超过 500
        return {  # 将大额退款标记为高风险
            "risk_level": "high",  # 风险等级为高
            "need_human_confirm": True,  # 需要人工确认
            "pending_action": "refund_order",  # 待执行动作是退款
            "pending_payload": pending_payload,  # 保存退款参数
            "logs": ["assess_risk：大额退款，高风险"],  # 记录金额触发审核
        }

    return {  # 其他情况视为低风险
        "risk_level": "low",  # 风险等级为低
        "need_human_confirm": False,  # 不要求人工确认
        "pending_action": "refund_order",  # 待执行动作仍然是退款
        "pending_payload": pending_payload,  # 保存退款参数
        "logs": ["assess_risk：低风险，可自动给出退款建议"],  # 记录低风险判断
    }


def route_after_risk(  # 定义风险评估后的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal["human_review", "generate_refund_answer"]:  # 可能进入人工审核或生成退款答复
    if state["need_human_confirm"]:  # 如果风险评估要求人工确认
        return "human_review"  # 路由到人工审核节点

    return "generate_refund_answer"  # 低风险时直接生成退款答复


def human_review_node(state: EcommerceAgentState) -> dict:  # 定义人工退款审核节点
    decision = interrupt({  # 暂停图执行并向人工审核端提交待确认信息
        "type": "refund_review",  # 标记审核任务类型为退款审核
        "risk_level": state["risk_level"],  # 提供风险等级
        "pending_action": state["pending_action"],  # 提供待执行动作
        "pending_payload": state["pending_payload"],  # 提供退款参数
        "order_info": state["order_info"],  # 提供订单详情供审核
        "policy_answer": state["policy_answer"],  # 提供售后规则检索结果
        "options": ["approve", "reject", "edit"],  # 人工可批准、拒绝或修改
        "message": "该退款请求需要人工审核，请确认是否继续处理。",  # 展示给审核人员的提示
    })

    return {  # 收到人工恢复执行时传回的审核决定
        "human_decision": decision,  # 保存人工决定
        "logs": [f"human_review：收到人工决策 {decision}"],  # 记录人工审核结果
    }


def route_after_human_review(  # 定义人工审核后的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal["execute_refund", "reject_refund", "apply_edit"]:  # 声明可能的处理路径
    decision = state["human_decision"] or {}  # 读取人工决定；没有决定时使用空字典
    decision_type = decision.get("type")  # 读取决定类型

    if decision_type == "approve":  # 人工批准退款
        return "execute_refund"  # 路由到退款执行节点

    if decision_type == "edit":  # 人工选择修改退款参数
        return "apply_edit"  # 路由到参数修改节点

    return "reject_refund"  # 其他情况按拒绝退款处理


def apply_edit_node(state: EcommerceAgentState) -> dict:  # 定义应用人工修改参数的节点
    decision = state["human_decision"] or {}  # 读取人工审核决定
    edited_payload = decision.get("edited_payload") or {}  # 读取修改后的参数；缺省为空字典

    return {  # 返回修改后的退款参数
        "pending_payload": edited_payload,  # 用人工修改内容覆盖原待执行参数
        "logs": [f"apply_edit：人工修改退款参数 {edited_payload}"],  # 记录修改后的参数
    }


async def execute_refund_node(state: EcommerceAgentState) -> dict:  # 定义异步退款执行节点
    payload = state["pending_payload"] or {}  # 读取待执行退款参数；为空时使用空字典

    result = await mock_execute_refund(payload)  # 调用模拟退款服务执行退款

    return {  # 返回退款执行结果
        "action_result": result,  # 保存服务返回的成功或失败信息
        "logs": [f"execute_refund：退款执行结果 {result}"],  # 记录执行结果
    }


def reject_refund_node(state: EcommerceAgentState) -> dict:  # 定义人工拒绝退款节点
    decision = state["human_decision"] or {}  # 读取人工审核决定

    result = {  # 组织退款拒绝结果
        "success": False,  # 标记退款未成功执行
        "reason": decision.get("reason", "人工拒绝退款"),  # 使用审核理由；缺省给出默认原因
    }

    return {  # 返回拒绝结果
        "action_result": result,  # 保存拒绝结果供后续生成答复
        "logs": [f"reject_refund：人工拒绝 {result}"],  # 记录人工拒绝及原因
    }


def generate_refund_answer_node(state: EcommerceAgentState) -> dict:  # 定义退款结果回答节点
    order_info = state["order_info"] or {}  # 读取订单详情；为空时用空字典
    policy_answer = state["policy_answer"] or ""  # 读取售后规则答案；为空时用空字符串
    action_result = state["action_result"]  # 读取退款执行或人工审核结果

    if action_result:  # 如果已经有退款操作结果
        if action_result.get("success"):  # 如果退款服务返回成功
            payload = action_result.get("executed_payload") or {}  # 获取实际执行的退款参数
            answer = (  # 组织退款提交成功的答复
                f"退款已提交处理。订单号：{payload.get('order_id')}，"  # 提示订单号
                f"退款金额：{payload.get('amount')} {payload.get('currency')}。"  # 提示退款金额和币种
            )
        else:  # 如果退款执行失败或被拒绝
            answer = (  # 组织退款未执行的答复
                "本次退款暂未执行。"  # 说明退款未执行
                f"原因：{action_result.get('reason', '未说明')}。"  # 补充失败或拒绝原因
            )
    else:  # 没有执行退款操作，仅给出规则判断
        answer = (  # 组织退款规则建议
            f"结论：您的订单当前可以按规则申请退款。\n\n"  # 说明可以按规则申请退款
            f"订单状态：{order_info.get('status_text')}。"  # 展示订单当前状态
            f"{policy_answer}"  # 附上售后规则答案
        )

    return {  # 返回退款答复
        "draft_answer": answer,  # 保存待审核草稿
        "messages": [  # 更新会话消息列表
            AIMessage(content=answer)  # 添加助手答复
        ],
        "logs": ["generate_refund_answer：退款回答生成完成"],  # 记录退款答复生成完成
    }


def review_answer_node(state: EcommerceAgentState) -> dict:  # 定义最终答复内容审核节点
    answer = state["draft_answer"]  # 读取待审核回答

    risky_words = [  # 设置需要检查的过度承诺表达
        "保证退款",  # 可能构成无条件退款承诺
        "一定退款",  # 可能构成确定性退款承诺
        "立即到账",  # 可能对到账时间作出无法保证的承诺
        "百分百成功",  # 可能作出不恰当的成功率承诺
    ]

    has_risky_word = any(word in answer for word in risky_words)  # 检查回答是否包含任意风险词

    if has_risky_word and state["retry_count"] < state["max_retry"]:  # 有风险词且尚未达到重试上限
        return {  # 返回审核失败信息
            "errors": ["answer_has_risky_promise"],  # 标记为包含过度承诺
            "logs": ["review_answer：回答包含过度承诺，需要改写"],  # 记录需要重写
        }

    return {  # 风险词不存在或达到重试上限时放行
        "logs": ["review_answer：回答审核通过"],  # 记录审核通过
    }


def route_after_review(  # 定义回答审核后的路由函数
    state: EcommerceAgentState,  # 当前图状态
) -> Literal["rewrite", "finish"]:  # 可能改写回答或结束流程
    if state["errors"] and "answer_has_risky_promise" in state["errors"]:  # 检查是否存在过度承诺错误
        if state["retry_count"] < state["max_retry"]:  # 如果仍有剩余重试次数
            return "rewrite"  # 路由到回答改写节点

    return "finish"  # 没有错误或达到上限时结束


def rewrite_answer_node(state: EcommerceAgentState) -> dict:  # 定义回答改写节点
    rewritten = (  # 依次替换草稿中的风险表达
        state["draft_answer"]  # 从当前草稿开始
        .replace("保证退款", "可按规则申请退款")  # 将无条件保证改为规则性表述
        .replace("一定退款", "通常可按规则处理")  # 将确定承诺改为较审慎的说明
        .replace("立即到账", "以实际到账时间为准")  # 将到账承诺改为实际情况说明
        .replace("百分百成功", "以平台审核结果为准")  # 将绝对成功承诺改为审核结果说明
    )

    return {  # 返回改写结果
        "draft_answer": rewritten,  # 用改写后的文本更新草稿
        "retry_count": state["retry_count"] + 1,  # 重试次数加一
        "logs": ["rewrite_answer：已移除过度承诺表达"],  # 记录完成改写
    }


def finish_node(state: EcommerceAgentState) -> dict:  # 定义最终输出节点
    answer = state["draft_answer"]  # 读取最终审核后的答复

    return {  # 返回最终状态
        "final_answer": answer,  # 保存给用户的最终回答
        "is_finished": True,  # 标记整个客服流程已完成
        "messages": [  # 更新对话消息
            AIMessage(content=answer)  # 添加最终助手消息
        ],
        "agent_trace": [  # 记录工作流结束信息
            {
                "node_name": "finish",  # 当前节点名称
                "input_summary": "draft_answer",  # 输入摘要
                "output_summary": answer[:100],  # 记录最终回答前 100 个字符
                "route_to": None,  # 没有后续路由
                "reason": "客服回答最终输出",  # 记录结束原因
            }
        ],
        "logs": ["finish：流程结束"],  # 记录流程完成
    }


def build_ecommerce_agent_graph(  # 定义构建电商客服状态图的工厂函数
    checkpointer=None,  # 可选的检查点保存器；未传入时使用默认内存实现
    store=None,  # 可选的长期存储；未传入时使用默认内存存储
):
    graph = StateGraph(  # 创建 LangGraph 状态图
        EcommerceAgentState,  # 指定图状态的数据结构
        context_schema=EcommerceAgentContext,  # 指定运行时上下文的数据结构
    )

    graph.add_node("recall_memory", recall_memory_node)  # 注册偏好记忆召回节点
    graph.add_node("classify_intent", classify_intent_node)  # 注册意图识别节点
    graph.add_node("write_memory", write_memory_node)  # 注册偏好记忆写入节点
    graph.add_node("general_answer", general_answer_node)  # 注册普通回答节点
    graph.add_node("transfer_human", transfer_human_node)  # 注册人工客服转接节点

    graph.add_node("build_policy_query", build_policy_query_node)  # 注册规则检索语句构造节点
    graph.add_node("retrieve_policy", retrieve_policy_node)  # 注册售后规则检索节点
    graph.add_node("answer_policy", answer_policy_node)  # 注册售后规则回答节点
    graph.add_node("policy_fallback", policy_fallback_node)  # 注册规则未命中的兜底节点

    graph.add_node("extract_order_id", extract_order_id_node)  # 注册订单号提取节点
    graph.add_node("ask_order_id", ask_order_id_node)  # 注册订单号追问节点
    graph.add_node("query_order", query_order_node)  # 注册订单查询节点
    graph.add_node("order_not_found", order_not_found_node)  # 注册订单不存在处理节点
    graph.add_node("query_logistics", query_logistics_node)  # 注册物流查询节点
    graph.add_node("answer_order", answer_order_node)  # 注册订单状态回答节点

    graph.add_node("assess_risk", assess_risk_node)  # 注册退款风险评估节点
    graph.add_node("human_review", human_review_node)  # 注册人工审核节点
    graph.add_node("apply_edit", apply_edit_node)  # 注册人工修改参数节点
    graph.add_node("execute_refund", execute_refund_node)  # 注册退款执行节点
    graph.add_node("reject_refund", reject_refund_node)  # 注册退款拒绝节点
    graph.add_node("generate_refund_answer", generate_refund_answer_node)  # 注册退款答复生成节点

    graph.add_node("review_answer", review_answer_node)  # 注册回答审核节点
    graph.add_node("rewrite_answer", rewrite_answer_node)  # 注册回答改写节点
    graph.add_node("finish", finish_node)  # 注册最终输出节点

    graph.add_edge(START, "recall_memory")  # 设置流程从记忆召回节点开始
    graph.add_edge("recall_memory", "classify_intent")  # 记忆召回后进行意图识别

    graph.add_conditional_edges(  # 根据意图识别结果选择后续节点
        "classify_intent",  # 条件路由的起点
        route_by_intent,  # 调用该函数决定分支
        {
            "remember": "write_memory",  # 记忆偏好意图转到写入记忆
            "general": "general_answer",  # 普通咨询转到普通回答
            "human": "transfer_human",  # 人工服务意图转到客服转接
            "policy_only": "build_policy_query",  # 售后咨询转到规则查询
            "need_order": "extract_order_id",  # 订单相关意图先提取订单号
        },
    )

    graph.add_edge("build_policy_query", "retrieve_policy")  # 构造检索语句后查询规则知识库

    graph.add_conditional_edges(  # 根据规则检索结果决定下一步
        "retrieve_policy",  # 条件路由的起点
        route_after_policy,  # 根据命中情况和意图选择分支
        {
            "answer_policy": "answer_policy",  # 有规则且非退款时直接回答
            "assess_risk": "assess_risk",  # 退款时进入风险评估
            "policy_fallback": "policy_fallback",  # 未命中或缺少来源时使用兜底答复
        },
    )

    graph.add_conditional_edges(  # 根据订单号是否存在选择后续步骤
        "extract_order_id",  # 条件路由的起点
        route_after_extract_order_id,  # 检查是否成功提取订单号
        {
            "ask_order_id": "ask_order_id",  # 缺少订单号时追问
            "query_order": "query_order",  # 有订单号时查询订单
        },
    )

    graph.add_conditional_edges(  # 根据订单查询结果和用户意图决定下一步
        "query_order",  # 条件路由的起点
        route_after_query_order,  # 检查错误、物流意图或退款意图
        {
            "order_not_found": "order_not_found",  # 订单不存在时提示用户
            "logistics": "query_logistics",  # 物流意图转到物流查询
            "need_policy": "build_policy_query",  # 退款意图先查询规则
            "answer_order": "answer_order",  # 其他订单问题回答订单状态
        },
    )

    graph.add_conditional_edges(  # 根据风险等级选择是否人工审核
        "assess_risk",  # 条件路由的起点
        route_after_risk,  # 查看是否要求人工确认
        {
            "human_review": "human_review",  # 高风险请求进入人工审核
            "generate_refund_answer": "generate_refund_answer",  # 低风险请求生成退款建议
        },
    )

    graph.add_conditional_edges(  # 根据人工决定选择后续操作
        "human_review",  # 条件路由的起点
        route_after_human_review,  # 读取批准、拒绝或修改决定
        {
            "execute_refund": "execute_refund",  # 批准后执行退款
            "reject_refund": "reject_refund",  # 拒绝后记录拒绝结果
            "apply_edit": "apply_edit",  # 修改后应用新退款参数
        },
    )

    graph.add_edge("apply_edit", "execute_refund")  # 应用人工修改后执行退款
    graph.add_edge("execute_refund", "generate_refund_answer")  # 退款执行后生成答复
    graph.add_edge("reject_refund", "generate_refund_answer")  # 拒绝退款后也生成答复

    graph.add_edge("general_answer", "review_answer")  # 普通回答生成后进入回答审核
    graph.add_edge("transfer_human", "review_answer")  # 人工转接答复后进入回答审核
    graph.add_edge("answer_policy", "review_answer")  # 售后规则回答后进入回答审核
    graph.add_edge("policy_fallback", "review_answer")  # 兜底回答后进入回答审核
    graph.add_edge("ask_order_id", "review_answer")  # 订单号追问后进入回答审核
    graph.add_edge("order_not_found", "review_answer")  # 订单不存在答复后进入回答审核
    graph.add_edge("query_logistics", "review_answer")  # 物流答复后进入回答审核
    graph.add_edge("answer_order", "review_answer")  # 订单状态答复后进入回答审核
    graph.add_edge("generate_refund_answer", "review_answer")  # 退款答复后进入回答审核

    graph.add_conditional_edges(  # 根据回答审核结果决定是否改写
        "review_answer",  # 条件路由的起点
        route_after_review,  # 检查风险表达和重试次数
        {
            "rewrite": "rewrite_answer",  # 有风险表达且可重试时改写
            "finish": "finish",  # 通过审核或达到重试上限时结束
        },
    )

    graph.add_edge("rewrite_answer", "review_answer")  # 改写后再次审核，形成审核循环
    graph.add_edge("write_memory", END)  # 写入偏好后直接结束，不再走普通回答审核
    graph.add_edge("finish", END)  # 最终答复输出后结束流程

    if checkpointer is None:  # 如果调用者没有提供检查点保存器
        checkpointer = InMemorySaver()  # 创建默认的内存检查点保存器

    if store is None:  # 如果调用者没有提供长期存储
        store = InMemoryStore()  # 创建默认的内存存储

    app = graph.compile(  # 编译状态图，生成可运行的 LangGraph 应用
        checkpointer=checkpointer,  # 配置流程状态检查点保存器
        store=store,  # 配置长期记忆存储
    )

    return app, store  # 返回编译后的应用和存储对象