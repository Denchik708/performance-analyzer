import asyncio
import cProfile
import pstats

from app.core.database import async_session
from app.repositories.analytics import AnalyticsRepository

from analyzer.profiler import extract_profiles, get_top_functions, filter_slow_functions, filter_project_functions
from analyzer.reporter import save_profile_report


async def run_analytics() -> None:
    async with async_session() as session:
        repository = AnalyticsRepository(session)

        await repository.get_summary()
        await repository.get_top_products(limit=10)
        await repository.get_top_users(limit=10)
        await repository.get_sales_by_category()
        await repository.get_daily_sales()


def main() -> None:
    profiler = cProfile.Profile()

    profiler.enable()

    try:
        asyncio.run(run_analytics())
    finally:
        profiler.disable()

    stats = pstats.Stats(profiler)
    profiles = extract_profiles(stats)

    project_profiles = filter_project_functions(profiles)

    print("\n--- Top project functions ---")

    for profile in get_top_functions(project_profiles, 10):
        print(profile)

    save_profile_report(
        project_profiles,
        "reports/project_profile.json"
    )


if __name__ == "__main__":
    main()