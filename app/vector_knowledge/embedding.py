import hashlib
import re
from abc import ABC, abstractmethod

from app.vector_knowledge.schemas import EmbeddingConfig
from app.vector_knowledge.similarity import normalize_vector

# EmbeddingModelFactory 根据配置创建模型；
# 模型把文本拆成 token，将 token 稳定映射到固定维度的向量，并可对特定业务关键词加权。配置启用归一化时，最后会调用 normalize_vector 处理向量。
class BaseEmbeddingModel(ABC):
    """向量化模型的抽象基类，定义统一的文本向量化接口。"""

    @abstractmethod
    def embed_text(
        self,
        text: str,
    ) -> list[float]:
        """将一段文本转换为向量，由子类具体实现。"""
        raise NotImplementedError

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """批量向量化文本，默认逐条调用 embed_text。"""
        return [
            self.embed_text(text)
            for text in texts
        ]


class DeterministicHashEmbedding(BaseEmbeddingModel):
    """
    教学版 Embedding 模型。

    特点：
    1. 不依赖外部 API Key。
    2. 同一段文本每次生成相同向量。
    3. 支持中文关键词和字符级 hash。
    4. 仅用于教学，不代表真实语义 Embedding 效果。
    """

    def __init__(
        self,
        config: EmbeddingConfig,
    ):
        """保存配置，并初始化向量维度和关键词权重。"""
        self.config = config  # 保存完整配置，供后续处理使用
        self.dimension = config.dimension  # 每个文本向量的长度

        # 对业务关键词增加权重，使包含这些词的文本更容易在检索中匹配
        self.keyword_boosts = {
            "订单": 3.0,
            "未发货": 3.0,
            "发货": 2.0,
            "退款": 3.0,
            "退货": 2.5,
            "售后": 2.5,
            "物流": 3.0,
            "快递": 2.5,
            "发票": 3.0,
            "企业": 2.0,
            "个人": 2.0,
            "年假": 3.0,
            "报销": 3.0,
            "合同": 3.0,
            "付款": 2.5,
            "客服": 2.0,
        }

    def embed_text(
        self,
        text: str,
    ) -> list[float]:
        """把文本中的 token 和关键词映射到固定长度的向量中。"""
        vector = [0.0 for _ in range(self.dimension)]  # 初始化全零向量

        tokens = self._tokenize(text)  # 提取英文单词、数字和中文字符

        # 每个 token 通过哈希映射到向量的一个位置，并增加该位置的数值
        for token in tokens:
            index = self._hash_to_index(token)
            vector[index] += 1.0

        # 对命中的业务关键词额外加权
        for keyword, weight in self.keyword_boosts.items():
            if keyword in text:
                index = self._hash_to_index(f"keyword:{keyword}")
                vector[index] += weight

        # 可选地将向量归一化，使其长度变为 1
        if self.config.normalize:
            vector = normalize_vector(vector)

        return vector

    def _tokenize(
        self,
        text: str,
    ) -> list[str]:
        """将文本拆分为英文/数字 token 和中文字符。"""
        normalized = text.lower().strip()  # 英文转小写并去除首尾空白

        # 提取连续的英文、数字或下划线序列
        english_tokens = re.findall(
            r"[a-zA-Z0-9_]+",
            normalized,
        )

        # 提取中文字符；此处按单个汉字处理，而不是按中文词语分词
        chinese_chars = [
            char for char in normalized
            if "\u4e00" <= char <= "\u9fff"
        ]

        return english_tokens + chinese_chars

    def _hash_to_index(
        self,
        token: str,
    ) -> int:
        """将 token 稳定地映射到向量下标。"""
        digest = hashlib.md5(
            token.encode("utf-8")
        ).hexdigest()  # 计算 token 的 MD5 摘要

        # 将摘要转为整数，再对向量维度取模，得到合法下标
        return int(digest, 16) % self.dimension


class EmbeddingModelFactory:
    """根据配置创建对应的向量化模型。"""

    def create(
        self,
        config: EmbeddingConfig,
    ) -> BaseEmbeddingModel:
        """创建配置指定的模型；当前教学版只实现 hash 模型。"""
        if config.provider.value == "hash":
            return DeterministicHashEmbedding(config)

        raise ValueError(
            f"当前教学版暂不支持该 Embedding Provider：{config.provider}"
        )