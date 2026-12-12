from app.rag_evaluation.service import rag_evaluation_service

# 对比不同检索策略
# 只用 vector
# hybrid basic
# hybrid + rewrite + multi-query
# hybrid + rewrite + multi-query + mmr + rerank

# 查看

# Recall@K 有没有提升
# MRR 有没有提升
# Faithfulness 有没有提升
# Citation Accuracy 有没有提升

def main():
    results = rag_evaluation_service.compare_strategies()

    for item in results:
        strategy_name = item["strategy_name"]
        report = item["report"]

        print("strategy:", strategy_name)
        print("total_cases:", report["total_cases"])

        print("retrieval_metrics:")
        for key, value in report["retrieval_metrics"].items():
            print(f"  {key}: {round(value, 4)}")

        print("generation_metrics:")
        for key, value in report["generation_metrics"].items():
            print(f"  {key}: {round(value, 4)}")

        print("=" * 120)


if __name__ == "__main__":
    main()