import argparse
import asyncio

from pathlib import Path
from datetime import datetime, timezone

from analyzer.models import PerformanceReport

from analyzer.performance_analyzer import run_full_analysis
from analyzer.report_generator import generate_all_reports


def parse_args() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description="Web Application Performance Analyzer"
    )

    parser.add_argument(
        "--base-url",
        type=str,
        default="http://127.0.0.1:8000"
    )

    parser.add_argument(
        "--count",
        type=int,
        default=100
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=20
    )

    parser.add_argument(
        "--output",
        type=str,
        default="reports"
    )

    return parser.parse_args()


def print_summary(report: PerformanceReport) -> None:

    print("\n" + "=" * 50)
    print("PERFORMANCE ANALYSIS SUMMARY")
    print("=" * 50)

    print(f"Created at: {report.created_at}")
    print(f"Base URL: {report.base_url}")

    print("\n--- HTTP results ---")

    for result in report.load_results:
        print(
            f"{result.url} | "
            f"Avg: {result.average_latency:.2f} ms | "
            f"P95: {result.p95:.2f} ms | "
            f"RPS: {result.rps:.2f} | "
            f"Errors: {result.error_rate:.2f}%"
        )

    print("\n--- Python profiling ---")

    for item in report.function_profiles:
        print(
            f"{item.function_name} | "
            f"Cumulative: "
            f"{item.cumulative_time * 1000:.2f} ms"
        )

    print("\n--- Python timing results ---")

    for item in report.timing_stats:
        print(
            f"{item.function_name} | "
            f"Avg: {item.average_duration:.2f} ms | "
            f"P95: {item.p95:.2f} ms"
        )

    print("\n--- SQL results ---")

    for result in report.sql_results:
        print(
            f"{result.query_name} | "
            f"Execution: {result.execution_time:.2f} ms"
        )

    print("\n--- Detected bottlenecks ---")

    print(f"Total issues: {len(report.issues)}")

    for severity in ("high", "medium", "low"):
        count = sum(
            1 for issue in report.issues
            if issue.severity == severity
        )
        print(f"{severity.upper()}: {count}")

    for issue in report.issues:
        print(
            f"\n[{issue.severity.upper()}] "
            f"[{issue.source}] {issue.target}"
        )

        print(f"Issue: {issue.issue_type}")
        print(f"Description: {issue.description}")
        print(f"Recommendation: {issue.recommendation}")


async def main() -> None:

    args = parse_args()

    report = await run_full_analysis(
        base_url=args.base_url,
        count=args.count,
        concurrency=args.concurrency,
        timeout=args.timeout,
        iterations=args.iterations
    )

    print_summary(report)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_directory = Path(args.output) / (
        f"report_{timestamp}"
    )

    generate_all_reports(
        report,
        str(output_directory)
    )

    print("\n--- Generated reports ---")

    print(
        f"JSON: "
        f"{output_directory / 'performance_report.json'}"
    )

    print(f"CSV: {output_directory / 'csv'}")
    print(f"Charts: {output_directory / 'charts'}")
    print(f"HTML: {output_directory / 'report.html'}")


if __name__ == "__main__":
    asyncio.run(main())
