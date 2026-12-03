from langgraph.store.memory import InMemoryStore

# InMemoryStore 基础操作
# 代码演示了如何用 LangGraph 的 InMemoryStore 保存和读取跨对话使用的用户记忆：
# 1. 创建存储：`InMemoryStore()` 在内存中创建一个存储实例。
# 2. 组织记忆：`namespace` 按租户、用户和记忆类别划分数据，避免不同用户或类别的数据混在一起。
# 3. 写入记忆：`store.put(namespace, key, value)` 保存一条结构化的偏好记录。
# 4. 读取单条记忆：`store.get(namespace, key)` 根据 key 获取记录。
# 5. 搜索记忆：`store.search(namespace)` 查询该命名空间下的记录。

def main():
    # 创建一个内存存储。数据只保存在当前进程中，
    # 程序退出后不会自动持久化到磁盘。
    store = InMemoryStore()

    # 用租户 ID 和用户 ID 区分不同用户的数据。
    tenant_id = "tenant_001"
    user_id = "u_10001"

    # namespace 用于组织和隔离记忆数据。
    # 这里表示 tenant_001 下 u_10001 用户的偏好记忆。
    namespace = (tenant_id, user_id, "preferences")

    # 将一条偏好记忆写入指定 namespace。
    # key 用来标识这条记忆，value 保存具体内容。
    store.put(
        namespace,
        "answer_style",
        {
            "type": "preference",
            "content": "用户喜欢口语化、直接、代码完整的回答。",
            "confidence": 0.95,
            "source": "user_explicit_request",
        },
    )

    # 根据 namespace 和 key 读取刚刚保存的记忆。
    item = store.get(namespace, "answer_style")

    print("get memory:")
    print(item)

    print("=" * 80)

    # 搜索指定 namespace 下的记忆。
    # 未指定 query 时，会返回该 namespace 下的条目。
    items = store.search(namespace)

    print("search memories:")
    for memory in items:
        # 每个结果包含 key 和对应的 value。
        print("key:", memory.key)
        print("value:", memory.value)
        print("-" * 80)


if __name__ == "__main__":
    main()