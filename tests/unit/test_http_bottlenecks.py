from analyzer.bottleneck_detector import combine_bottlenecks, detect_http_bottlenecks
from analyzer.models import Bottleneck, LoadTestResult, PerformanceIssue, SQLBottleneck


def create_load_result(**kwargs):
    defaults = {
        "url": "http://127.0.0.1:8000/users/",
        "concurrency": 10,
        "total_requests": 100,
        "successful_requests": 100,
        "failed_requests": 0,
        "error_rate": 0.0,
        "min_latency": 50.0,
        "max_latency": 200.0,
        "average_latency": 100.0,
        "p50": 100.0,
        "p95": 180.0,
        "p99": 195.0,
        "duration": 10.0,
        "rps": 10.0,
    }

    defaults.update(kwargs)

    return LoadTestResult(**defaults)


def test_detect_slow_endpoint():
    result = create_load_result(
        average_latency=700.0, max_latency=950.0, p50=700.0, p95=900.0, p99=940.0
    )

    issues = detect_http_bottlenecks([result])

    assert any(
        item.issue_type == "slow_endpoint" and item.severity == "high"
        for item in issues
    )


def test_detect_high_p95_latency():
    result = create_load_result(
        average_latency=400.0, max_latency=1500.0, p95=1200.0, p99=1400.0
    )

    issues = detect_http_bottlenecks([result])

    assert any(
        item.issue_type == "high_p95_latency" and item.severity == "medium"
        for item in issues
    )


def test_detect_high_error_rate():
    result = create_load_result(
        successful_requests=90, failed_requests=10, error_rate=10.0
    )

    issues = detect_http_bottlenecks([result])

    assert any(
        item.issue_type == "high_error_rate" and item.severity == "high"
        for item in issues
    )


def test_detect_no_http_bottlenecks():
    result = create_load_result()

    issues = detect_http_bottlenecks([result])

    assert issues == []


def test_detect_multiple_http_bottlenecks():
    result = create_load_result(
        average_latency=800.0,
        max_latency=2000.0,
        p50=800.0,
        p95=1500.0,
        p99=1900.0,
        successful_requests=80,
        failed_requests=20,
        error_rate=20.0,
    )

    issues = detect_http_bottlenecks([result])

    issue_types = {item.issue_type for item in issues}

    assert len(issues) == 3

    assert issue_types == {"slow_endpoint", "high_p95_latency", "high_error_rate"}


def test_detect_http_bottlenecks_empty_results():
    issues = detect_http_bottlenecks([])

    assert issues == []


def test_detect_http_bottlenecks_custom_thresholds():
    result = create_load_result(average_latency=150.0, p95=180.0)

    issues = detect_http_bottlenecks(
        [result], average_threshold=100.0, p95_threshold=150.0, error_rate_threshold=1.0
    )

    issue_types = {item.issue_type for item in issues}

    assert len(issues) == 2

    assert issue_types == {"slow_endpoint", "high_p95_latency"}


def test_detect_http_bottlenecks_multiple_endpoints():
    first_result = create_load_result(url="http://127.0.0.1:8000/users/")

    second_result = create_load_result(
        url="http://127.0.0.1:8000/products/",
        average_latency=700.0,
        max_latency=950.0,
        p50=700.0,
        p95=900.0,
        p99=940.0,
    )

    issues = detect_http_bottlenecks([first_result, second_result])

    assert len(issues) == 1
    assert issues[0].issue_type == "slow_endpoint"
    assert issues[0].source == "HTTP"
    assert issues[0].target.endswith("/products/")


def test_combine_bottlenecks():
    http_issues = [
        PerformanceIssue(
            source="HTTP",
            target="/users/",
            issue_type="slow_endpoint",
            severity="high",
            description="Slow HTTP response",
            recommendation="Optimize endpoint",
        )
    ]

    python_issues = [
        Bottleneck(
            function_name="get_users",
            issue_type="slow_function",
            severity="high",
            description="Slow function",
            recommendation="Optimize function",
        )
    ]

    sql_issues = [
        SQLBottleneck(
            query_name="get_users",
            node_type="Seq Scan",
            issue_type="large_sequential_scan",
            severity="medium",
            description="Large sequential scan",
            recommendation="Check indexes",
        )
    ]

    issues = combine_bottlenecks(http_issues, python_issues, sql_issues)

    assert len(issues) == 3

    assert all(isinstance(item, PerformanceIssue) for item in issues)

    assert {item.source for item in issues} == {"HTTP", "Python", "SQL"}

    issues_by_source = {item.source: item for item in issues}

    assert issues_by_source["HTTP"].target == "/users/"
    assert issues_by_source["Python"].target == "get_users"
    assert issues_by_source["SQL"].target == "get_users"

    assert "Seq Scan" in issues_by_source["SQL"].description


def test_combine_bottlenecks_severity_sorting():
    http_issues = [
        PerformanceIssue(
            source="HTTP",
            target="/users/",
            issue_type="test_low",
            severity="low",
            description="Low severity issue",
            recommendation="Check endpoint",
        ),
        PerformanceIssue(
            source="HTTP",
            target="/products/",
            issue_type="test_medium",
            severity="medium",
            description="Medium severity issue",
            recommendation="Check endpoint",
        ),
        PerformanceIssue(
            source="HTTP",
            target="/orders/",
            issue_type="test_high",
            severity="high",
            description="High severity issue",
            recommendation="Check endpoint",
        ),
    ]

    issues = combine_bottlenecks(http_issues, [], [])

    assert [item.severity for item in issues] == ["high", "medium", "low"]


def test_combine_bottlenecks_empty_results():
    issues = combine_bottlenecks([], [], [])

    assert issues == []
