import math

# 实现相似度计算

def dot_product(
    left: list[float],
    right: list[float],
) -> float:
    """计算两个向量的点积。"""

    _validate_vector_size(left, right)  # 点积要求两个向量维度相同

    return sum(
        a * b
        for a, b in zip(left, right)
    )


def vector_norm(
    vector: list[float],
) -> float:
    """计算向量的欧几里得范数（长度）。"""

    return math.sqrt(
        sum(value * value for value in vector)
    )


def cosine_similarity(
    left: list[float],
    right: list[float],
) -> float:
    """计算两个向量的余弦相似度，结果通常在 -1 到 1 之间。"""

    _validate_vector_size(left, right)  # 确保比较的向量维度一致

    left_norm = vector_norm(left)  # 计算左侧向量的长度
    right_norm = vector_norm(right)  # 计算右侧向量的长度

    if left_norm == 0 or right_norm == 0:
        return 0.0  # 零向量没有方向，遇到零向量时返回 0

    return dot_product(left, right) / (left_norm * right_norm)


def euclidean_distance(
    left: list[float],
    right: list[float],
) -> float:
    """计算两个向量之间的欧几里得距离。"""

    _validate_vector_size(left, right)  # 确保两个向量维度相同

    return math.sqrt(
        sum(
            (a - b) * (a - b)
            for a, b in zip(left, right)
        )
    )


def normalize_vector(
    vector: list[float],
) -> list[float]:
    """将向量归一化为长度为 1 的向量。"""

    norm = vector_norm(vector)  # 计算向量长度

    if norm == 0:
        return vector  # 零向量无法归一化，直接返回

    return [
        value / norm
        for value in vector
    ]


def _validate_vector_size(
    left: list[float],
    right: list[float],
) -> None:
    """检查两个向量的维度是否相同，不一致时抛出异常。"""

    if len(left) != len(right):
        raise ValueError(
            f"向量维度不一致：left={len(left)}, right={len(right)}"
        )