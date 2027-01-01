# 导入黑板信息的数据结构和 Agent 角色枚举
from app.multi_agent_patterns.schemas import (
    BlackboardItem,
    PatternAgentRole,
)

# 实现了一个共享黑板 SharedBlackboard。多个 Agent 可以把各自的结果写入黑板，其他 Agent 再读取这些内容，或把所有内容整理成文本作为上下文。


class SharedBlackboard:
    """共享黑板，用于在多个 Agent 之间保存和传递信息。"""

    def __init__(self):
        # 使用字典保存黑板内容
        # 键是信息标识 key，值是 BlackboardItem 对象
        # 每次创建 SharedBlackboard 实例时都会创建一个新的空字典
        self.items: dict[str, BlackboardItem] = {}

    def write(
        self,
        key: str,                     # 信息的唯一标识
        author: PatternAgentRole,      # 写入信息的 Agent 角色
        content: str,                  # 信息的具体内容
        metadata: dict | None = None,  # 可选的附加信息
    ) -> BlackboardItem:
        """创建一条黑板信息并保存，然后返回该信息。"""

        # 根据传入参数创建黑板信息对象
        item = BlackboardItem(
            key=key,
            author=author,
            content=content,
            # metadata 为 None 或空字典时，使用新建的空字典
            metadata=metadata or {},
        )

        # 以 key 为键保存信息
        # 如果 key 已经存在，新信息会覆盖原信息
        self.items[key] = item

        # 返回刚创建的黑板信息
        return item

    def read(
        self,
        key: str,  # 要读取的信息标识
    ) -> BlackboardItem | None:
        """根据 key 读取一条信息。"""

        # 找到时返回 BlackboardItem，找不到时返回 None
        return self.items.get(key)

    def list_items(self) -> list[BlackboardItem]:
        """返回当前黑板中的所有信息。"""

        # 取出字典中所有的值，并转换为列表
        return list(self.items.values())

    def export_context(self) -> str:
        """将黑板中的内容整理成 Markdown 格式的上下文文本。"""

        # 初始化输出内容，包含标题和一个空行
        lines = ["# Shared Blackboard", ""]

        # 依次遍历黑板中的每条信息
        for item in self.items.values():
            # 将信息标识、作者和内容加入输出列表
            lines.extend([
                f"## {item.key}",
                f"- author：{item.author.value}",
                "",
                item.content,
                "",
            ])

        # 使用换行符将列表中的字符串拼接起来
        return "\n".join(lines)