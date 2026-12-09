import json
import random
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import pandas as pd

from analyzer.bottleneck_detector import detect_bottlenecks
from analyzer.metrics import calculate_timing_stats
from analyzer.models import Bottleneck, FunctionTimingStats, TimingResult


def generate_data(
    users_count: int = 1000,
    orders_count: int = 50000,
) -> tuple[list[int], list[int]]:
    rng = random.Random(42)

    users = list(range(1, users_count + 1))

    orders = [rng.choice(users) for _ in range(orders_count)]

    return users, orders


def count_orders_slow(
    users: list[int],
    orders: list[int],
) -> dict[int, int]:
    result = {}

    for user_id in users:
        count = 0

        for order_user_id in orders:
            if order_user_id == user_id:
                count += 1

        result[user_id] = count

    return result


def count_orders_fast(
    users: list[int],
    orders: list[int],
) -> dict[int, int]:
    result = dict.fromkeys(users, 0)

    for user_id in orders:
        result[user_id] += 1

    return result


def benchmark_function(
    func,
    users: list[int],
    orders: list[int],
    iterations: int = 10,
) -> list[TimingResult]:
    results = []

    for _ in range(iterations):
        start = perf_counter()

        func(users, orders)

        duration = (perf_counter() - start) * 1000

        results.append(
            TimingResult(
                function_name=func.__name__,
                duration=duration,
                success=True,
            )
        )

    return results


def save_benchmark_reports(
    stats: list[FunctionTimingStats],
    bottlenecks: list[Bottleneck],
    output_dir: str = "reports/python_benchmark",
) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    stats_by_name = {stat.function_name: stat for stat in stats}

    slow = stats_by_name["count_orders_slow"]
    fast = stats_by_name["count_orders_fast"]

    before = slow.average_duration
    after = fast.average_duration

    speedup = before / after
    improvement = (before - after) / before * 100

    # JSON-отчёт
    report = {
        "metrics": [asdict(stat) for stat in stats],
        "bottlenecks": [asdict(issue) for issue in bottlenecks],
        "optimization": {
            "before_ms": before,
            "after_ms": after,
            "speedup": speedup,
            "improvement_percent": improvement,
        },
    }

    with open(
        output_path / "benchmark_report.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # CSV-отчёт с метриками
    dataframe = pd.DataFrame([asdict(stat) for stat in stats])

    dataframe.to_csv(
        output_path / "benchmark_metrics.csv",
        index=False,
    )

    # CSV-отчёт с обнаруженными проблемами
    pd.DataFrame([asdict(issue) for issue in bottlenecks]).to_csv(
        output_path / "benchmark_bottlenecks.csv",
        index=False,
    )

    print(f"\nReports saved to: {output_path}")


def plot_benchmark_comparison(
    stats: list[FunctionTimingStats],
    output_dir: str = "reports/python_benchmark",
) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    stats_by_name = {stat.function_name: stat for stat in stats}

    slow = stats_by_name["count_orders_slow"]
    fast = stats_by_name["count_orders_fast"]

    labels = ["Average", "P95", "Min", "Max"]

    before = [
        slow.average_duration,
        slow.p95,
        slow.min_duration,
        slow.max_duration,
    ]

    after = [
        fast.average_duration,
        fast.p95,
        fast.min_duration,
        fast.max_duration,
    ]

    x = list(range(len(labels)))
    width = 0.35

    fig, ax = plt.subplots(figsize=(11, 6))

    bars_before = ax.bar(
        [value - width / 2 for value in x],
        before,
        width,
        label="Before optimization",
        color="#EF4444",
    )

    bars_after = ax.bar(
        [value + width / 2 for value in x],
        after,
        width,
        label="After optimization",
        color="#22C55E",
    )

    ax.set_title(
        "Python Algorithm Performance: Before vs After",
        fontsize=15,
        fontweight="bold",
    )

    ax.set_ylabel("Execution time (ms)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)

    ax.bar_label(
        bars_before,
        fmt="%.2f",
        padding=4,
    )

    ax.bar_label(
        bars_after,
        fmt="%.2f",
        padding=4,
    )

    ax.set_ylim(0, max(before + after) * 1.15)

    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        output_path / "python_comparison.png",
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)


def main():
    users, orders = generate_data()

    # Проверка корректности и предварительный прогрев
    slow_result = count_orders_slow(users, orders)
    fast_result = count_orders_fast(users, orders)

    assert slow_result == fast_result
    assert sum(fast_result.values()) == len(orders)

    print(f"Users: {len(users)}")
    print(f"Orders: {len(orders)}")
    print("Both algorithms produce identical results")

    print("\n=== Benchmark: Before optimization ===")

    slow_timings = benchmark_function(
        count_orders_slow,
        users,
        orders,
    )

    print("\n=== Benchmark: After optimization ===")

    fast_timings = benchmark_function(
        count_orders_fast,
        users,
        orders,
    )

    # Расчёт статистических метрик
    stats = calculate_timing_stats(slow_timings + fast_timings)

    print("\n=== Performance metrics ===")

    for stat in stats:
        print(f"\nFunction: {stat.function_name}")
        print(f"Calls: {stat.total_calls}")
        print(f"Min: {stat.min_duration:.2f} ms")
        print(f"Max: {stat.max_duration:.2f} ms")
        print(f"Average: {stat.average_duration:.2f} ms")
        print(f"P95: {stat.p95:.2f} ms")

    # Автоматическое обнаружение узких мест
    bottlenecks = detect_bottlenecks(stats)

    print("\n=== Detected bottlenecks ===")

    for issue in bottlenecks:
        print(f"\nFunction: {issue.function_name}")
        print(f"Severity: {issue.severity}")
        print(f"Issue: {issue.issue_type}")
        print(f"Description: {issue.description}")
        print(f"Recommendation: {issue.recommendation}")

    # Сравнение производительности
    stats_by_name = {stat.function_name: stat for stat in stats}

    before = stats_by_name["count_orders_slow"].average_duration
    after = stats_by_name["count_orders_fast"].average_duration

    speedup = before / after
    improvement = (before - after) / before * 100

    print("\n=== Optimization results ===")
    print(f"Before: {before:.2f} ms")
    print(f"After: {after:.2f} ms")
    print(f"Speedup: {speedup:.2f}x")
    print(f"Execution time reduction: {improvement:.2f}%")
    save_benchmark_reports(stats, bottlenecks)

    plot_benchmark_comparison(stats)


if __name__ == "__main__":
    main()
