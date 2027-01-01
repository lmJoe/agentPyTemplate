from app.data_analysis_multi_agent.service import (
    data_analysis_multi_agent_service,
)


def main():
    result = data_analysis_multi_agent_service.get_sample_csv()

    print("file_path:", result["file_path"])
    print(result["csv_text"])


if __name__ == "__main__":
    main()