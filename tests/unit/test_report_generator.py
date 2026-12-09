import json

import pandas as pd
import pytest

from analyzer.models import (
    FunctionProfile,
    FunctionTimingStats,
    LoadTestResult,
    PerformanceIssue,
    PerformanceReport,
    QueryAnalysisResult,
    QueryPlanNode,
)
from analyzer.report_generator import generate_all_reports
from analyzer.reporter import save_performance_report


@pytest.fixture
def performance_report():
    return PerformanceReport(
        created_at="2026-12-09T12:00:00",
        base_url="http://127.0.0.1:8000",
        requests_per_endpoint=100,
        concurrency=10,
        iterations=20,
        load_results=[
            LoadTestResult(
                url="http://127.0.0.1:8000/users/",
                concurrency=10,
                total_requests=100,
                successful_requests=95,
                failed_requests=5,
                error_rate=5.0,
                min_latency=50.0,
                max_latency=800.0,
                average_latency=300.0,
                p50=250.0,
                p95=600.0,
                p99=750.0,
                duration=5.0,
                rps=20.0,
            )
        ],
        function_profiles=[
            FunctionProfile(
                filename="app/services/user.py",
                line_number=10,
                function_name="get_users",
                primitive_calls=20,
                total_calls=20,
                total_time=0.5,
                cumulative_time=1.5,
            )
        ],
        timing_stats=[
            FunctionTimingStats(
                function_name="get_users",
                total_calls=20,
                successful_calls=20,
                failed_calls=0,
                min_duration=100.0,
                max_duration=400.0,
                average_duration=250.0,
                p95=380.0,
            )
        ],
        sql_results=[
            QueryAnalysisResult(
                query_name="get_users",
                query="SELECT * FROM users",
                planning_time=1.0,
                execution_time=250.0,
                nodes=[
                    QueryPlanNode(
                        node_type="Seq Scan",
                        relation_name="users",
                        index_name=None,
                        actual_rows=100000,
                        actual_loops=1,
                        actual_total_time=200.0,
                        planned_rows=100000,
                        rows_removed_by_filter=0,
                        shared_hit_blocks=100,
                        shared_read_blocks=0,
                        sort_method=None,
                        sort_space_type=None,
                    )
                ],
                execution_plan={},
            )
        ],
        issues=[
            PerformanceIssue(
                source="HTTP",
                target="/users/",
                issue_type="high_error_rate",
                severity="high",
                description="High error rate",
                recommendation="Check endpoint errors",
            ),
            PerformanceIssue(
                source="SQL",
                target="get_users",
                issue_type="slow_query",
                severity="high",
                description="Slow SQL query",
                recommendation="Optimize query",
            ),
            PerformanceIssue(
                source="Python",
                target="get_users",
                issue_type="high_latency",
                severity="medium",
                description="High function latency",
                recommendation="Analyze function",
            ),
        ],
    )


@pytest.fixture
def generated_report(tmp_path, performance_report):
    output_dir = tmp_path / "report"

    generate_all_reports(performance_report, str(output_dir))

    return output_dir


def test_save_performance_report(tmp_path, performance_report):
    filepath = tmp_path / "performance_report.json"

    save_performance_report(performance_report, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert data["requests_per_endpoint"] == 100
    assert data["concurrency"] == 10
    assert data["iterations"] == 20

    assert len(data["load_results"]) == 1
    assert len(data["function_profiles"]) == 1
    assert len(data["timing_stats"]) == 1
    assert len(data["sql_results"]) == 1
    assert len(data["issues"]) == 3


def test_generate_report_structure(generated_report):
    assert generated_report.exists()

    assert (generated_report / "performance_report.json").is_file()

    assert (generated_report / "report.html").is_file()

    assert (generated_report / "csv").is_dir()

    assert (generated_report / "charts").is_dir()


def test_generate_json_report(generated_report):
    filepath = generated_report / "performance_report.json"

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert data["base_url"] == "http://127.0.0.1:8000"
    assert data["load_results"][0]["total_requests"] == 100
    assert data["load_results"][0]["failed_requests"] == 5
    assert data["sql_results"][0]["execution_time"] == 250.0
    assert len(data["issues"]) == 3


def test_generate_csv_reports(generated_report):
    csv_dir = generated_report / "csv"

    files = list(csv_dir.glob("*.csv"))

    assert len(files) == 5

    for filepath in files:
        assert filepath.stat().st_size > 0

        dataframe = pd.read_csv(filepath)

        assert not dataframe.empty


def test_http_metrics_csv(generated_report):
    filepath = generated_report / "csv" / "http_metrics.csv"

    assert filepath.exists()

    dataframe = pd.read_csv(filepath)

    assert len(dataframe) == 1
    assert dataframe.iloc[0]["total_requests"] == 100
    assert dataframe.iloc[0]["successful_requests"] == 95
    assert dataframe.iloc[0]["failed_requests"] == 5
    assert dataframe.iloc[0]["error_rate"] == 5.0


def test_generate_html_report(generated_report):
    filepath = generated_report / "report.html"

    html = filepath.read_text(encoding="utf-8")

    assert "<html" in html.lower()
    assert "</html>" in html.lower()
    assert "get_users" in html
    assert "High error rate" in html
    assert "Slow SQL query" in html


def test_generate_png_charts(generated_report):
    charts_dir = generated_report / "charts"

    charts = list(charts_dir.glob("*.png"))

    assert len(charts) == 6

    for filepath in charts:
        assert filepath.stat().st_size > 0

        with filepath.open("rb") as file:
            signature = file.read(8)

        assert signature == b"\x89PNG\r\n\x1a\n"


def test_html_references_existing_charts(generated_report):
    html_path = generated_report / "report.html"

    html = html_path.read_text(encoding="utf-8")

    charts = list((generated_report / "charts").glob("*.png"))

    assert len(charts) == 6

    for chart in charts:
        assert f"charts/{chart.name}" in html
