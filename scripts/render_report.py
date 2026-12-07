import argparse
import json

from pathlib import Path

from analyzer.models import (
    PerformanceReport,
    LoadTestResult,
    FunctionProfile,
    FunctionTimingStats,
    QueryAnalysisResult,
    QueryPlanNode,
    PerformanceIssue
)

from analyzer.report_generator import generate_all_reports


def load_report(filepath: str) -> PerformanceReport:

    path = Path(filepath)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    sql_results = []

    for item in data["sql_results"]:

        query_data = dict(item)

        query_data["nodes"] = [
            QueryPlanNode(**node)
            for node in item["nodes"]
        ]

        sql_results.append(
            QueryAnalysisResult(**query_data)
        )

    return PerformanceReport(
        created_at=data["created_at"],
        base_url=data["base_url"],
        requests_per_endpoint=data["requests_per_endpoint"],
        concurrency=data["concurrency"],
        iterations=data["iterations"],

        load_results=[
            LoadTestResult(**item)
            for item in data["load_results"]
        ],

        function_profiles=[
            FunctionProfile(**item)
            for item in data["function_profiles"]
        ],

        timing_stats=[
            FunctionTimingStats(**item)
            for item in data["timing_stats"]
        ],

        sql_results=sql_results,

        issues=[
            PerformanceIssue(**item)
            for item in data["issues"]
        ]
    )


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Generate visual reports from existing JSON"
    )

    parser.add_argument(
        "--input",
        type=str,
        required=True
    )

    parser.add_argument(
        "--output",
        type=str,
        required=True
    )

    args = parser.parse_args()

    report = load_report(args.input)

    generate_all_reports(
        report,
        args.output
    )

    print(f"Reports generated: {args.output}")


if __name__ == "__main__":
    main()