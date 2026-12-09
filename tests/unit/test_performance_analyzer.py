from unittest.mock import AsyncMock

import pytest

from analyzer import performance_analyzer
from analyzer.models import (
    FunctionProfile,
    FunctionTimingStats,
    LoadTestResult,
    PerformanceReport,
    QueryAnalysisResult,
)


@pytest.fixture
def analysis_components(monkeypatch):
    load_results = [
        LoadTestResult(
            url="http://127.0.0.1:8000/users/",
            concurrency=10,
            total_requests=100,
            successful_requests=100,
            failed_requests=0,
            error_rate=0.0,
            min_latency=50.0,
            max_latency=150.0,
            average_latency=100.0,
            p50=100.0,
            p95=140.0,
            p99=145.0,
            duration=5.0,
            rps=20.0,
        )
    ]

    function_profiles = [
        FunctionProfile(
            filename="app/services/user.py",
            line_number=10,
            function_name="get_users",
            primitive_calls=10,
            total_calls=10,
            total_time=0.1,
            cumulative_time=0.2,
        )
    ]

    timing_stats = [
        FunctionTimingStats(
            function_name="get_users",
            total_calls=20,
            successful_calls=20,
            failed_calls=0,
            min_duration=80.0,
            max_duration=150.0,
            average_duration=100.0,
            p95=140.0,
        )
    ]

    sql_results = [
        QueryAnalysisResult(
            query_name="get_users",
            query="SELECT * FROM users",
            planning_time=1.0,
            execution_time=100.0,
            nodes=[],
            execution_plan={},
        )
    ]

    http_mock = AsyncMock(return_value=load_results)
    profiling_mock = AsyncMock(return_value=function_profiles)
    python_mock = AsyncMock(return_value=timing_stats)
    sql_mock = AsyncMock(return_value=(sql_results, []))

    monkeypatch.setattr(performance_analyzer, "run_http_analysis", http_mock)

    monkeypatch.setattr(performance_analyzer, "run_python_profiling", profiling_mock)

    monkeypatch.setattr(performance_analyzer, "run_python_analysis", python_mock)

    monkeypatch.setattr(performance_analyzer, "run_sql_analysis", sql_mock)

    return {
        "http": http_mock,
        "profiling": profiling_mock,
        "python": python_mock,
        "sql": sql_mock,
    }


async def test_run_full_analysis(analysis_components):
    report = await performance_analyzer.run_full_analysis(
        base_url="http://127.0.0.1:8000",
        count=100,
        concurrency=10,
        timeout=5.0,
        iterations=20,
    )

    assert isinstance(report, PerformanceReport)

    assert report.base_url == "http://127.0.0.1:8000"
    assert report.requests_per_endpoint == 100
    assert report.concurrency == 10
    assert report.iterations == 20
    assert report.created_at

    assert len(report.load_results) == 1
    assert len(report.function_profiles) == 1
    assert len(report.timing_stats) == 1
    assert len(report.sql_results) == 1


async def test_run_full_analysis_calls_components(analysis_components):
    await performance_analyzer.run_full_analysis(
        base_url="http://127.0.0.1:8000",
        count=100,
        concurrency=10,
        timeout=5.0,
        iterations=20,
    )

    analysis_components["http"].assert_awaited_once()
    analysis_components["profiling"].assert_awaited_once()
    analysis_components["python"].assert_awaited_once()
    analysis_components["sql"].assert_awaited_once()


async def test_run_full_analysis_no_issues(analysis_components):
    report = await performance_analyzer.run_full_analysis()

    assert report.issues == []


async def test_run_full_analysis_detects_issues(analysis_components):
    load_result = analysis_components["http"].return_value[0]

    load_result.average_latency = 800.0
    load_result.p95 = 1500.0
    load_result.p99 = 1800.0
    load_result.max_latency = 2000.0

    report = await performance_analyzer.run_full_analysis()

    assert len(report.issues) > 0

    assert any(item.source == "HTTP" for item in report.issues)


async def test_run_full_analysis_http_exception(analysis_components):
    analysis_components["http"].side_effect = RuntimeError("HTTP analysis failed")

    with pytest.raises(RuntimeError, match="HTTP analysis failed"):
        await performance_analyzer.run_full_analysis()


@pytest.mark.parametrize(
    "parameter,value",
    [
        ("count", 0),
        ("count", -1),
        ("concurrency", 0),
        ("concurrency", -1),
        ("timeout", 0.0),
        ("timeout", -1.0),
        ("iterations", 0),
        ("iterations", -1),
    ],
)
async def test_run_full_analysis_invalid_parameters(
    analysis_components, parameter, value
):
    arguments = {parameter: value}

    with pytest.raises(ValueError):
        await performance_analyzer.run_full_analysis(**arguments)

    analysis_components["http"].assert_not_called()
