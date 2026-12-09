import pstats
from pathlib import Path

from analyzer.models import FunctionProfile


def extract_profiles(stats: pstats.Stats) -> list[FunctionProfile]:
    profiles = []

    for (filename, line_number, function_name), (
        primitive_calls,
        total_calls,
        total_time,
        cumulative_time,
        _,
    ) in stats.stats.items():
        profiles.append(
            FunctionProfile(
                filename=filename,
                line_number=line_number,
                function_name=function_name,
                primitive_calls=primitive_calls,
                total_calls=total_calls,
                total_time=total_time,
                cumulative_time=cumulative_time,
            )
        )

    return profiles


def get_top_functions(
    profiles: list[FunctionProfile], limit: int = 10
) -> list[FunctionProfile]:
    return sorted(profiles, key=lambda f: f.cumulative_time, reverse=True)[:limit]


def filter_slow_functions(
    profiles: list[FunctionProfile], threshold: float = 0.5
) -> list[FunctionProfile]:
    return [profile for profile in profiles if profile.cumulative_time >= threshold]


def filter_project_functions(
    profiles: list[FunctionProfile], project_path: str = "app"
) -> list[FunctionProfile]:

    project_directory = Path(project_path).resolve()
    filtered_profiles = []

    for profile in profiles:
        if profile.filename.startswith("<") or profile.filename == "~":
            continue

        file_path = Path(profile.filename).resolve()

        if file_path.is_relative_to(project_directory):
            filtered_profiles.append(profile)

    return filtered_profiles
