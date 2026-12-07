import argparse

from pathlib import Path

from analyzer.models import PerformanceReport
from analyzer.comparison import compare_reports

from analyzer.comparison_reporter import (
    generate_comparison_report
)

from scripts.render_report import load_report


def load_reports(
    directory: str
) -> list[PerformanceReport]:

    path = Path(directory)

    if not path.is_dir():
        raise ValueError(
            f"Directory does not exist: {directory}"
        )

    files = sorted(
        path.glob("report_*/performance_report.json")
    )

    if not files:
        raise ValueError(
            f"No performance reports found in {directory}"
        )

    return [
        load_report(str(filepath))
        for filepath in files
    ]


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Compare performance experiments"
    )

    parser.add_argument(
        "--before",
        type=str,
        required=True
    )

    parser.add_argument(
        "--after",
        type=str,
        required=True
    )

    parser.add_argument(
        "--output",
        type=str,
        default="reports/comparison"
    )

    args = parser.parse_args()

    before_reports = load_reports(args.before)
    after_reports = load_reports(args.after)

    comparisons = compare_reports(
        before_reports,
        after_reports
    )

    generate_comparison_report(
        comparisons=comparisons,
        before_reports=before_reports,
        after_reports=after_reports,
        output_dir=args.output
    )

    print("\n--- Performance comparison ---")

    for item in comparisons:

        improvement = (
            f"{item.improvement_percent:+.2f}%"
            if item.improvement_percent is not None
            else "N/A"
        )

        print(
            f"[{item.source}] "
            f"{item.target} | "
            f"{item.metric} | "
            f"Before: {item.before:.2f} {item.unit} | "
            f"After: {item.after:.2f} {item.unit} | "
            f"Improvement: {improvement} | "
            f"{item.status.upper()}"
        )

    print(f"\nComparison saved: {args.output}")


if __name__ == "__main__":
    main()