
# 提供了几项模拟业务功能，供多 Agent 工作流调用：
# - mock_query_order：根据订单号查询模拟订单，并返回成功状态、提示信息和订单数据。
# - mock_refund_policy：根据订单状态返回对应的退款规则。
# - mock_query_sales_data：返回一组固定的销售统计数据，便于演示分析流程。
# - extract_order_id：从用户问题中查找预设订单号；当前仅支持 10001 和 10002。




def mock_query_order(order_id: str | None) -> dict:
    """根据订单号查询模拟订单数据。"""
    # 用字典模拟订单数据库，键是订单号，值是订单信息。
    orders = {
        "10001": {
            "order_id": "10001",
            "status": "shipped",       # 内部状态值，供程序判断
            "status_text": "已发货",    # 面向用户展示的状态
        },
        "10002": {
            "order_id": "10002",
            "status": "paid",
            "status_text": "已付款，待发货",
        },
    }

    # 没有提供订单号时，返回失败信息。
    if not order_id:
        return {
            "success": False,
            "message": "缺少订单号",
            "data": None,
        }

    # 按订单号查找订单；找不到时会得到 None。
    order = orders.get(order_id)

    if not order:
        return {
            "success": False,
            "message": "未查询到订单",
            "data": None,
        }

    # 查到订单后，将订单信息放入 data 字段返回。
    return {
        "success": True,
        "message": "订单查询成功",
        "data": order,
    }


def mock_refund_policy(order_status: str | None) -> str:
    """根据订单状态返回模拟退款规则。"""
    # 已付款但尚未发货：可以申请取消订单并退款。
    if order_status == "paid":
        return "订单未发货时，可以申请取消订单并退款。"

    # 已发货：需要先收到商品，再申请退货退款。
    if order_status == "shipped":
        return "订单已发货后，需要用户收到商品后再申请退货退款。"

    # 状态为空或不在已处理范围内时，给出兜底提示。
    return "当前订单状态无法确认退款规则，建议转人工。"


def mock_query_sales_data() -> dict:
    """返回模拟的近期销售数据。"""
    return {
        "period": "最近 30 天",             # 数据统计周期
        "total_orders": 1200,               # 本期订单总数
        "total_amount": 368000,             # 本期销售总额
        "last_period_orders": 1500,         # 上一周期订单数，用于对比
        "last_period_amount": 450000,       # 上一周期销售额，用于对比
        "top_category": "AI 课程",          # 表现较好的商品类别
        "weak_category": "传统前端课程",     # 表现较弱的商品类别
    }


def extract_order_id(question: str) -> str | None:
    """从用户问题中识别支持的订单号。"""
    # 这里只检查两个预设订单号，属于简单的模拟提取逻辑。
    if "10001" in question:
        return "10001"

    if "10002" in question:
        return "10002"

    # 问题中没有包含已知订单号时，返回 None。
    return None