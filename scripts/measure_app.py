import asyncio

from app.core.database import async_session
from app.repositories.analytics import AnalyticsRepository
from analyzer.bottleneck_detector import detect_bottlenecks
from analyzer.timing import get_timing_results, clear_timing_results
from analyzer.metrics import calculate_timing_stats
from analyzer.reporter import save_timing_report
from analyzer.reporter import save_bottleneck_report

async def run_measurements(iterations: int = 20) -> None:
    if iterations <= 0:
        raise ValueError("Iterations must be positive")

    async with async_session() as session:
        repository = AnalyticsRepository(session)

        # Прогрев
        await repository.get_summary()
        await repository.get_top_products(limit=10)
        await repository.get_top_users(limit=10)
        await repository.get_sales_by_category()
        await repository.get_daily_sales()

        clear_timing_results()

        # Основные измерения
        for _ in range(iterations):
            await repository.get_summary()
            await repository.get_top_products(limit=10)
            await repository.get_top_users(limit=10)
            await repository.get_sales_by_category()
            await repository.get_daily_sales()

async def main() -> None:
    await run_measurements(iterations=20)

    results = get_timing_results()
    stats = calculate_timing_stats(results)

    stats.sort(
        key=lambda item: item.average_duration,
        reverse=True
    )

    print("\n--- Function timing statistics ---")

    for item in stats:
        print(f"\nFunction: {item.function_name}")
        print(f"Total calls: {item.total_calls}")
        print(f"Successful calls: {item.successful_calls}")
        print(f"Failed calls: {item.failed_calls}")
        print(f"Min: {item.min_duration:.2f} ms")
        print(f"Max: {item.max_duration:.2f} ms")
        print(f"Average: {item.average_duration:.2f} ms")
        print(f"P95: {item.p95:.2f} ms")

    save_timing_report(stats, "reports/timing_report.json")
    bottlenecks = detect_bottlenecks(stats)

    print("\n--- Detected bottlenecks ---")
    print(f"Total issues: {len(bottlenecks)}")

    for bottleneck in bottlenecks:
        print(f"\nFunction: {bottleneck.function_name}")
        print(f"Issue: {bottleneck.issue_type}")
        print(f"Severity: {bottleneck.severity}")
        print(f"Description: {bottleneck.description}")
        print(f"Recommendation: {bottleneck.recommendation}")

    save_bottleneck_report(
        bottlenecks,
        "reports/bottleneck_report.json"
    )


if __name__ == "__main__":
    asyncio.run(main())