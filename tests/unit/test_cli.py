import sys
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from analyzer import cli
from analyzer.models import LoadTestResult, PerformanceIssue, PerformanceReport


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
        ],
        function_profiles=[],
        timing_stats=[],
        sql_results=[],
        issues=[
            PerformanceIssue(
                source="HTTP",
                target="/users/",
                issue_type="slow_endpoint",
                severity="high",
                description="Slow response",
                recommendation="Optimize endpoint",
            )
        ],
    )


def test_parse_args_defaults(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["analyzer"])

    args = cli.parse_args()

    assert args.base_url == "http://127.0.0.1:8000"
    assert args.count == 100
    assert args.concurrency == 10
    assert args.timeout == 5.0
    assert args.iterations == 20
    assert str(args.output) == "reports"


def test_parse_args_custom_values(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "analyzer",
            "--base-url",
            "http://localhost:9000",
            "--count",
            "500",
            "--concurrency",
            "25",
            "--timeout",
            "15",
            "--iterations",
            "50",
            "--output",
            "custom_reports",
        ],
    )

    args = cli.parse_args()

    assert args.base_url == "http://localhost:9000"
    assert args.count == 500
    assert args.concurrency == 25
    assert args.timeout == 15.0
    assert args.iterations == 50
    assert str(args.output) == "custom_reports"


@pytest.mark.parametrize(
    "argument", ["--count", "--concurrency", "--timeout", "--iterations"]
)
def test_parse_args_invalid_type(monkeypatch, argument):
    monkeypatch.setattr(sys, "argv", ["analyzer", argument, "invalid"])

    with pytest.raises(SystemExit) as exception:
        cli.parse_args()

    assert exception.value.code == 2


def test_parse_args_unknown_argument(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["analyzer", "--unknown-argument"])

    with pytest.raises(SystemExit) as exception:
        cli.parse_args()

    assert exception.value.code == 2


def test_print_summary(performance_report, capsys):
    cli.print_summary(performance_report)

    captured = capsys.readouterr()

    assert captured.out.strip() != ""
    assert "100" in captured.out


async def test_cli_main(monkeypatch, tmp_path, performance_report):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "analyzer",
            "--count",
            "100",
            "--concurrency",
            "10",
            "--timeout",
            "5",
            "--iterations",
            "20",
            "--output",
            str(tmp_path),
        ],
    )

    analysis_mock = AsyncMock(return_value=performance_report)

    report_mock = Mock()
    summary_mock = Mock()

    monkeypatch.setattr(cli, "run_full_analysis", analysis_mock)

    monkeypatch.setattr(cli, "generate_all_reports", report_mock)

    monkeypatch.setattr(cli, "print_summary", summary_mock)

    await cli.main()

    analysis_mock.assert_awaited_once()

    summary_mock.assert_called_once_with(performance_report)

    report_mock.assert_called_once()

    args, kwargs = report_mock.call_args

    if "output_dir" in kwargs:
        output_dir = Path(kwargs["output_dir"])
    else:
        output_dir = Path(args[1])

    assert output_dir.parent == tmp_path
    assert output_dir.name.startswith("report_")
