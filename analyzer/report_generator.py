from pathlib import Path

from analyzer.models import PerformanceReport
from analyzer.reporter import save_performance_report
from analyzer.csv_reporter import save_csv_reports
from analyzer.visualizer import generate_charts
from analyzer.html_reporter import generate_html_report


def generate_all_reports(
    report: PerformanceReport,
    output_dir: str
) -> None:

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    save_performance_report(
        report,
        str(directory / "performance_report.json")
    )

    save_csv_reports(
        report,
        str(directory / "csv")
    )

    generate_charts(
        report,
        str(directory / "charts")
    )

    generate_html_report(
        report,
        str(directory)
    )