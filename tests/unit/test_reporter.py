import json

from analyzer.models import (
    Bottleneck,
    FunctionProfile,
    FunctionTimingStats,
    QueryAnalysisResult,
    SQLBottleneck,
)
from analyzer.reporter import (
    save_bottleneck_report,
    save_profile_report,
    save_sql_analysis_report,
    save_sql_bottleneck_report,
    save_timing_report,
)


def test_save_profile_report(tmp_path):
    profiles = [
        FunctionProfile(
            filename="app/services/user.py",
            line_number=10,
            function_name="get_users",
            primitive_calls=5,
            total_calls=5,
            total_time=0.1,
            cumulative_time=0.2,
        )
    ]

    filepath = tmp_path / "profile.json"

    save_profile_report(profiles, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["function_name"] == "get_users"
    assert data[0]["total_calls"] == 5
    assert data[0]["cumulative_time"] == 0.2


def test_save_timing_report(tmp_path):
    stats = [
        FunctionTimingStats(
            function_name="get_users",
            total_calls=10,
            successful_calls=9,
            failed_calls=1,
            min_duration=50.0,
            max_duration=150.0,
            average_duration=100.0,
            p95=140.0,
        )
    ]

    filepath = tmp_path / "timing.json"

    save_timing_report(stats, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["total_calls"] == 10
    assert data[0]["failed_calls"] == 1
    assert data[0]["average_duration"] == 100.0


def test_save_bottleneck_report(tmp_path):
    bottlenecks = [
        Bottleneck(
            function_name="get_users",
            issue_type="slow_function",
            severity="high",
            description="Медленная функция",
            recommendation="Оптимизировать запрос",
        )
    ]

    filepath = tmp_path / "bottlenecks.json"

    save_bottleneck_report(bottlenecks, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["issue_type"] == "slow_function"
    assert data[0]["severity"] == "high"
    assert data[0]["description"] == "Медленная функция"


def test_save_sql_analysis_report(tmp_path):
    results = [
        QueryAnalysisResult(
            query_name="get_users",
            query="SELECT * FROM users",
            planning_time=1.5,
            execution_time=100.0,
            nodes=[],
            execution_plan={},
        )
    ]

    filepath = tmp_path / "sql_analysis.json"

    save_sql_analysis_report(results, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["query_name"] == "get_users"
    assert data[0]["execution_time"] == 100.0


def test_save_sql_bottleneck_report(tmp_path):
    bottlenecks = [
        SQLBottleneck(
            query_name="get_users",
            node_type="Seq Scan",
            issue_type="large_sequential_scan",
            severity="medium",
            description="Large sequential scan",
            recommendation="Check indexes",
        )
    ]

    filepath = tmp_path / "sql_bottlenecks.json"

    save_sql_bottleneck_report(bottlenecks, str(filepath))

    assert filepath.exists()

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["node_type"] == "Seq Scan"
    assert data[0]["severity"] == "medium"


def test_save_empty_report(tmp_path):
    filepath = tmp_path / "empty.json"

    save_profile_report([], str(filepath))

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert data == []


def test_save_report_creates_directories(tmp_path):
    filepath = tmp_path / "reports" / "nested" / "profile.json"

    save_profile_report([], str(filepath))

    assert filepath.parent.exists()
    assert filepath.exists()


def test_save_report_overwrites_existing_file(tmp_path):
    filepath = tmp_path / "profile.json"

    filepath.write_text("old content", encoding="utf-8")

    save_profile_report([], str(filepath))

    data = json.loads(filepath.read_text(encoding="utf-8"))

    assert data == []
