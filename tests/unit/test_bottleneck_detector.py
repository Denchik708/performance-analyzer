from analyzer.bottleneck_detector import detect_bottlenecks
from analyzer.models import FunctionTimingStats


def test_detect_slow_function():
    stats = [
        FunctionTimingStats(
            function_name="get_users",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=300.0,
            max_duration=500.0,
            average_duration=400.0,
            p95=480.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert any(
        item.issue_type == "slow_function"
        and item.function_name == "get_users"
        and item.severity == "high"
        for item in bottlenecks
    )


def test_detect_high_latency():
    stats = [
        FunctionTimingStats(
            function_name="get_products",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=100.0,
            max_duration=250.0,
            average_duration=150.0,
            p95=230.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert any(
        item.issue_type == "high_latency"
        and item.function_name == "get_products"
        and item.severity == "medium"
        for item in bottlenecks
    )


def test_detect_unstable_execution():
    stats = [
        FunctionTimingStats(
            function_name="get_orders",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=20.0,
            max_duration=180.0,
            average_duration=80.0,
            p95=170.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert any(
        item.issue_type == "unstable_execution"
        and item.function_name == "get_orders"
        and item.severity == "medium"
        for item in bottlenecks
    )


def test_detect_execution_errors():
    stats = [
        FunctionTimingStats(
            function_name="get_summary",
            total_calls=10,
            successful_calls=8,
            failed_calls=2,
            min_duration=50.0,
            max_duration=100.0,
            average_duration=75.0,
            p95=95.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert any(
        item.issue_type == "execution_errors"
        and item.function_name == "get_summary"
        and item.severity == "high"
        for item in bottlenecks
    )


def test_detect_no_bottlenecks():
    stats = [
        FunctionTimingStats(
            function_name="get_users",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=50.0,
            max_duration=100.0,
            average_duration=75.0,
            p95=95.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert bottlenecks == []


def test_detect_multiple_bottlenecks():
    stats = [
        FunctionTimingStats(
            function_name="get_top_users",
            total_calls=10,
            successful_calls=7,
            failed_calls=3,
            min_duration=100.0,
            max_duration=800.0,
            average_duration=450.0,
            p95=750.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    issue_types = {item.issue_type for item in bottlenecks}

    assert len(bottlenecks) == 4

    assert issue_types == {
        "slow_function",
        "high_latency",
        "unstable_execution",
        "execution_errors",
    }


def test_detect_bottlenecks_empty_stats():
    bottlenecks = detect_bottlenecks([])

    assert bottlenecks == []


def test_detect_bottlenecks_zero_min_duration():
    stats = [
        FunctionTimingStats(
            function_name="get_users",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=0.0,
            max_duration=100.0,
            average_duration=50.0,
            p95=95.0,
        )
    ]

    bottlenecks = detect_bottlenecks(stats)

    assert bottlenecks == []


def test_detect_bottlenecks_custom_thresholds():
    stats = [
        FunctionTimingStats(
            function_name="get_products",
            total_calls=10,
            successful_calls=10,
            failed_calls=0,
            min_duration=60.0,
            max_duration=120.0,
            average_duration=90.0,
            p95=115.0,
        )
    ]

    bottlenecks = detect_bottlenecks(
        stats, average_threshold=80.0, p95_threshold=100.0, instability_threshold=3.0
    )

    issue_types = {item.issue_type for item in bottlenecks}

    assert len(bottlenecks) == 2

    assert issue_types == {"slow_function", "high_latency"}
