import asyncio


# 代码提供了一组用于开发和演示的模拟服务函数，让电商客服智能体在不连接真实订单系统、物流平台、知识库或工单系统的情况下，也能走通基本流程。
# - MOCK_ORDERS：保存几条模拟订单数据，包含订单状态、金额和物流信息。
# - extract_order_id_from_text()：从用户输入中提取已知订单号，或提取用于模拟“查无此单”的 99999。
# - mock_query_order()：模拟订单查询，处理缺少订单号、订单不存在和查询成功三种情况。
# - mock_query_logistics()：检查订单是否有物流单号，并返回模拟物流信息。
# - mock_retrieve_policy()：根据关键词模拟售后知识库检索，同时返回答案、命中状态和来源。
# - mock_execute_refund()：模拟退款操作并生成退款编号。
# - mock_transfer_human()：模拟创建人工客服工单。



# 模拟订单数据库，使用订单号作为键。
# 真实项目中，这些数据通常来自订单服务或数据库。
MOCK_ORDERS = {
    "10001": {
        "order_id": "10001",
        "status": "shipped",
        "status_text": "已发货",
        "amount": 399.0,
        "currency": "CNY",
        "tracking_company": "顺丰",
        "tracking_no": "SF10001",
        "latest_event": "包裹已到达成都高新区中转站。",
    },
    "10002": {
        "order_id": "10002",
        "status": "paid",
        "status_text": "已付款，待发货",
        "amount": 199.0,
        "currency": "CNY",
        "tracking_company": None,
        "tracking_no": None,
        "latest_event": None,
    },
    "10003": {
        "order_id": "10003",
        "status": "paid",
        "status_text": "已付款，待发货",
        "amount": 1299.0,
        "currency": "CNY",
        "tracking_company": None,
        "tracking_no": None,
        "latest_event": None,
    },
}


def extract_order_id_from_text(text: str) -> str | None:
    """从用户文本中查找订单号。

    先检查模拟数据库中已知的订单号；
    如果文本中包含 99999，也将其作为订单号返回，
    用于模拟“订单不存在”的情况。
    """
    for order_id in MOCK_ORDERS:
        if order_id in text:
            return order_id

    if "99999" in text:
        return "99999"

    # 没有找到订单号。
    return None


async def mock_query_order(order_id: str | None) -> dict:
    """模拟异步查询订单。

    返回值包含：
    - success：查询是否成功
    - error：错误类型
    - data：订单数据
    """
    # 模拟网络或数据库查询耗时。
    await asyncio.sleep(0.05)

    # 未提供订单号。
    if not order_id:
        return {
            "success": False,
            "error": "missing_order_id",
            "data": None,
        }

    # 根据订单号查询模拟订单数据。
    order = MOCK_ORDERS.get(order_id)

    # 有订单号，但数据库中没有对应订单。
    if not order:
        return {
            "success": False,
            "error": "order_not_found",
            "data": {
                "order_id": order_id,
                "status": "not_found",
                "status_text": "未查询到订单",
                "amount": 0.0,
                "currency": "CNY",
                "tracking_company": None,
                "tracking_no": None,
                "latest_event": None,
            },
        }

    # 找到订单，返回订单信息。
    return {
        "success": True,
        "error": None,
        "data": order,
    }


async def mock_query_logistics(order_info: dict | None) -> dict:
    """根据订单信息模拟查询物流状态。"""
    # 模拟物流服务的响应延迟。
    await asyncio.sleep(0.05)

    # 调用时没有提供订单信息。
    if not order_info:
        return {
            "success": False,
            "message": "缺少订单信息",
            "data": None,
        }

    # 订单还没有物流单号，无法查询物流。
    if not order_info.get("tracking_no"):
        return {
            "success": False,
            "message": "当前订单暂无物流单号",
            "data": None,
        }

    # 有物流单号，返回物流信息。
    return {
        "success": True,
        "message": "物流查询成功",
        "data": {
            "tracking_company": order_info.get("tracking_company"),
            "tracking_no": order_info.get("tracking_no"),
            "latest_event": order_info.get("latest_event"),
        },
    }


async def mock_retrieve_policy(query: str | None) -> dict:
    """根据查询文本模拟检索售后政策。

    通过关键词判断用户的问题，并返回模拟的答案和来源。
    """
    # 模拟知识库检索耗时。
    await asyncio.sleep(0.05)

    # 没有查询内容时，返回未命中结果。
    if not query:
        return {
            "hit": False,
            "answer": "根据当前知识库无法确认。",
            "sources": [],
        }

    # 查询涉及未发货或待发货订单。
    if "未发货" in query or "待发货" in query:
        return {
            "hit": True,
            "answer": "根据售后规则，订单未发货时，用户可以申请取消订单并退款。",
            "sources": [
                {
                    "document_id": "ecommerce_after_sales",
                    "chunk_id": "refund_paid_order",
                    "source": "data/knowledge_base/ecommerce_after_sales.md",
                    "content_preview": "订单未发货时，用户可以申请取消订单并退款。",
                    "score": 0.93,
                }
            ],
        }

    # 查询涉及已发货或已签收订单。
    if "已发货" in query or "已签收" in query:
        return {
            "hit": True,
            "answer": "根据售后规则，订单已发货后，需要用户收到商品后再发起退货退款申请。",
            "sources": [
                {
                    "document_id": "ecommerce_after_sales",
                    "chunk_id": "refund_shipped_order",
                    "source": "data/knowledge_base/ecommerce_after_sales.md",
                    "content_preview": "订单已发货后，需要用户收到商品后再发起退货退款申请。",
                    "score": 0.9,
                }
            ],
        }

    # 查询中包含“售后”，但没有匹配前面的具体订单状态规则。
    if "售后" in query:
        return {
            "hit": True,
            "answer": "售后问题需要结合订单状态、商品状态和平台规则综合判断。",
            "sources": [
                {
                    "document_id": "ecommerce_after_sales",
                    "chunk_id": "after_sales_general",
                    "source": "data/knowledge_base/ecommerce_after_sales.md",
                    "content_preview": "售后问题需要结合订单状态、商品状态和平台规则综合判断。",
                    "score": 0.82,
                }
            ],
        }

    # 查询未匹配任何已定义的规则。
    return {
        "hit": False,
        "answer": "根据当前知识库无法确认。",
        "sources": [],
    }


async def mock_execute_refund(payload: dict) -> dict:
    """模拟执行退款操作。

    payload 通常包含订单号、退款金额等操作参数。
    """
    # 模拟退款服务处理耗时。
    await asyncio.sleep(0.05)

    # 返回模拟退款成功结果。
    return {
        "success": True,
        "refund_id": f"rf_{payload.get('order_id', 'unknown')}",
        "executed_payload": payload,
    }


async def mock_transfer_human(reason: str) -> dict:
    """模拟将用户问题转交人工客服。"""
    # 模拟工单系统创建工单的耗时。
    await asyncio.sleep(0.05)

    return {
        "success": True,
        "ticket_id": "ticket_10001",
        "reason": reason,
    }