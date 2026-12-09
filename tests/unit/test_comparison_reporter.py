import json
from dataclasses import asdict

import pandas as pd
import pytest

from analyzer.comparison_reporter import generate_comparison_report
from analyzer.comparison_visualizer import (
    create_comparison_chart,
    generate_comparison_charts,
)
from analyzer.models import MetricComparison, PerformanceIssue, PerformanceReport

CHART_NAMES = {
    "http_latency_comparison.png",
    "http_p95_comparison.png",
    "http_rps_comparison.png",
    "python_comparison.png",
    "sql_comparison.png",
}


@pytest.fixture
def comparisons():
    return [
        MetricComparison(
            source="HTTP",
            target="http://127.0.0.1:8000/users/",
            metric="average_latency",
            unit="ms",
            before=200.0,
            after=100.0,
            improvement_percent=50.0,
            status="improved",
        ),
        MetricComparison(
            source="HTTP",
            target="http://127.0.0.1:8000/users/",
            metric="p95",
            unit="ms",
            before=400.0,
            after=200.0,
            improvement_percent=50.0,
            status="improved",
        ),
        MetricComparison(
            source="HTTP",
            target="http://127.0.0.1:8000/users/",
            metric="rps",
            unit="requests/sec",
            before=50.0,
            after=100.0,
            improvement_percent=100.0,
            status="improved",
        ),
        MetricComparison(
            source="Python",
            target="AnalyticsRepository.get_users",
            metric="average_duration",
            unit="ms",
            before=200.0,
            after=150.0,
            improvement_percent=25.0,
            status="improved",
        ),
        MetricComparison(
            source="SQL",
            target="get_users",
            metric="execution_time",
            unit="ms",
            before=100.0,
            after=120.0,
            improvement_percent=-20.0,
            status="degraded",
        ),
        MetricComparison(
            source="HTTP",
            target="http://127.0.0.1:8000/users/",
            metric="error_rate",
            unit="%",
            before=0.0,
            after=0.0,
            improvement_percent=0.0,
            status="unchanged",
        ),
        MetricComparison(
            source="HTTP",
            target="http://127.0.0.1:8000/products/",
            metric="error_rate",
            unit="%",
            before=0.0,
            after=5.0,
            improvement_percent=None,
            status="degraded",
        ),
    ]


def create_report(issues_count=0, high_count=0):
    issues = [
        PerformanceIssue(
            source="SQL",
            target="get_users",
            issue_type="slow_query",
            severity="high" if index < high_count else "medium",
            description="Performance issue",
            recommendation="Optimize query",
        )
        for index in range(issues_count)
    ]

    return PerformanceReport(
        created_at="2026-12-09T12:00:00",
        base_url="http://127.0.0.1:8000",
        requests_per_endpoint=100,
        concurrency=10,
        iterations=20,
        load_results=[],
        function_profiles=[],
        timing_stats=[],
        sql_results=[],
        issues=issues,
    )


@pytest.fixture
def before_reports():
    return [
        create_report(issues_count=8, high_count=3),
        create_report(issues_count=10, high_count=4),
        create_report(issues_count=12, high_count=5),
    ]


@pytest.fixture
def after_reports():
    return [
        create_report(issues_count=4, high_count=1),
        create_report(issues_count=6, high_count=2),
        create_report(issues_count=8, high_count=3),
    ]


@pytest.fixture
def generated_comparison(tmp_path, comparisons, before_reports, after_reports):
    output_dir = tmp_path / "comparison"

    generate_comparison_report(
        comparisons=comparisons,
        before_reports=before_reports,
        after_reports=after_reports,
        output_dir=str(output_dir),
    )

    return output_dir


def test_generate_comparison_report_structure(generated_comparison):
    assert generated_comparison.is_dir()

    assert (generated_comparison / "comparison.json").is_file()

    assert (generated_comparison / "comparison.csv").is_file()

    assert (generated_comparison / "comparison.html").is_file()

    assert (generated_comparison / "charts").is_dir()


def test_comparison_json_content(generated_comparison, comparisons):
    filepath = generated_comparison / "comparison.json"

    data = json.loads(filepath.read_text(encoding="utf-8"))

    expected = [asdict(item) for item in comparisons]

    assert data == expected


def test_comparison_csv_content(generated_comparison):
    filepath = generated_comparison / "comparison.csv"

    dataframe = pd.read_csv(filepath)

    assert len(dataframe) == 7

    assert list(dataframe.columns) == [
        "source",
        "target",
        "metric",
        "unit",
        "before",
        "after",
        "improvement_percent",
        "status",
    ]

    assert dataframe.iloc[0]["before"] == 200.0
    assert dataframe.iloc[0]["after"] == 100.0
    assert dataframe.iloc[0]["improvement_percent"] == 50.0
    assert dataframe.iloc[0]["status"] == "improved"

    assert pd.isna(dataframe.iloc[6]["improvement_percent"])


def test_comparison_html_content(generated_comparison):
    filepath = generated_comparison / "comparison.html"

    html = filepath.read_text(encoding="utf-8")

    assert "Performance Optimization Report" in html
    assert "HTTP Performance Comparison" in html
    assert "Python Performance Comparison" in html
    assert "SQL Performance Comparison" in html

    assert "Before experiments: 3" in html
    assert "After experiments: 3" in html
    assert "Aggregation method: median across experiments" in html


def test_comparison_html_statuses(generated_comparison):
    filepath = generated_comparison / "comparison.html"

    html = filepath.read_text(encoding="utf-8")

    assert "IMPROVED" in html
    assert "DEGRADED" in html
    assert "UNCHANGED" in html

    assert "+50.00%" in html
    assert "-20.00%" in html
    assert "+0.00%" in html
    assert "N/A" in html


def test_comparison_html_status_counts(generated_comparison):
    filepath = generated_comparison / "comparison.html"

    html = filepath.read_text(encoding="utf-8")
    normalized_html = " ".join(html.split())

    assert '<div class="value improved"> 4 </div>' in normalized_html

    assert '<div class="value degraded"> 2 </div>' in normalized_html

    assert '<div class="value unchanged"> 1 </div>' in normalized_html


def test_comparison_html_median_issues(generated_comparison):
    filepath = generated_comparison / "comparison.html"

    html = filepath.read_text(encoding="utf-8")
    normalized_html = " ".join(html.split())

    assert "Issues: Before / After" in html
    assert "High Severity: Before / After" in html

    assert '<div class="value"> 10 / 6 </div>' in normalized_html

    assert '<div class="value"> 4 / 2 </div>' in normalized_html


def test_comparison_charts_created(generated_comparison):
    charts_dir = generated_comparison / "charts"

    charts = {filepath.name for filepath in charts_dir.glob("*.png")}

    assert charts == CHART_NAMES


def test_comparison_charts_png_format(generated_comparison):
    charts_dir = generated_comparison / "charts"

    for filename in CHART_NAMES:
        filepath = charts_dir / filename

        assert filepath.stat().st_size > 8

        with filepath.open("rb") as file:
            signature = file.read(8)

        assert signature == b"\x89PNG\r\n\x1a\n"


def test_html_references_comparison_charts(generated_comparison):
    filepath = generated_comparison / "comparison.html"

    html = filepath.read_text(encoding="utf-8")

    for filename in CHART_NAMES:
        assert f"charts/{filename}" in html

        assert (generated_comparison / "charts" / filename).is_file()


def test_create_comparison_chart(tmp_path, comparisons):
    filepath = tmp_path / "test_chart.png"

    create_comparison_chart(
        comparisons=comparisons,
        source="HTTP",
        metric="average_latency",
        title="Test comparison",
        xlabel="Response time, ms",
        filepath=filepath,
    )

    assert filepath.is_file()
    assert filepath.stat().st_size > 8


def test_generate_comparison_charts(tmp_path, comparisons):
    output_dir = tmp_path / "nested" / "charts"

    generate_comparison_charts(comparisons=comparisons, output_dir=str(output_dir))

    assert output_dir.is_dir()

    charts = {filepath.name for filepath in output_dir.glob("*.png")}

    assert charts == CHART_NAMES


def test_comparison_chart_without_matching_metrics(tmp_path, comparisons):
    filepath = tmp_path / "empty_chart.png"

    create_comparison_chart(
        comparisons=comparisons,
        source="SQL",
        metric="nonexistent_metric",
        title="Empty comparison",
        xlabel="Execution time, ms",
        filepath=filepath,
    )

    assert filepath.is_file()
    assert filepath.stat().st_size > 8


def test_comparison_html_escapes_special_characters(
    tmp_path, comparisons, before_reports, after_reports
):
    comparisons.append(
        MetricComparison(
            source="Python",
            target="<script>alert(1)</script>",
            metric="average_duration",
            unit="ms",
            before=100.0,
            after=50.0,
            improvement_percent=50.0,
            status="improved",
        )
    )

    generate_comparison_report(
        comparisons=comparisons,
        before_reports=before_reports,
        after_reports=after_reports,
        output_dir=str(tmp_path),
    )

    html = (tmp_path / "comparison.html").read_text(encoding="utf-8")

    assert "<script>alert(1)</script>" not in html

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
