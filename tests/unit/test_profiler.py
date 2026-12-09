import cProfile
import pstats

from analyzer.models import FunctionProfile
from analyzer.profiler import (
    extract_profiles,
    filter_project_functions,
    filter_slow_functions,
    get_top_functions,
)


def create_profile(**kwargs):
    defaults = {
        "filename": "app/services/user.py",
        "line_number": 10,
        "function_name": "get_users",
        "primitive_calls": 5,
        "total_calls": 5,
        "total_time": 0.1,
        "cumulative_time": 0.2,
    }

    defaults.update(kwargs)

    return FunctionProfile(**defaults)


def test_extract_profiles():

    def example_function():
        return sum(range(1000))

    profiler = cProfile.Profile()

    profiler.enable()

    example_function()
    example_function()

    profiler.disable()

    stats = pstats.Stats(profiler)

    profiles = extract_profiles(stats)

    assert len(profiles) > 0

    assert all(isinstance(item, FunctionProfile) for item in profiles)

    example_profile = next(
        item for item in profiles if item.function_name == "example_function"
    )

    assert example_profile.total_calls == 2
    assert example_profile.primitive_calls == 2
    assert example_profile.total_time >= 0
    assert example_profile.cumulative_time >= 0


def test_get_top_functions():
    profiles = [
        create_profile(function_name="first", cumulative_time=0.1),
        create_profile(function_name="second", cumulative_time=0.8),
        create_profile(function_name="third", cumulative_time=0.5),
    ]

    result = get_top_functions(profiles, limit=2)

    assert len(result) == 2

    assert result[0].function_name == "second"
    assert result[1].function_name == "third"


def test_get_top_functions_limit_exceeds_count():
    profiles = [
        create_profile(function_name="first"),
        create_profile(function_name="second"),
    ]

    result = get_top_functions(profiles, limit=10)

    assert len(result) == 2


def test_get_top_functions_empty():
    result = get_top_functions([], limit=10)

    assert result == []


def test_filter_slow_functions():
    profiles = [
        create_profile(function_name="fast_function", cumulative_time=0.1),
        create_profile(function_name="slow_function", cumulative_time=0.8),
        create_profile(function_name="very_slow_function", cumulative_time=1.5),
    ]

    result = filter_slow_functions(profiles)

    assert len(result) == 2

    function_names = {item.function_name for item in result}

    assert function_names == {"slow_function", "very_slow_function"}


def test_filter_slow_functions_no_slow_functions():
    profiles = [
        create_profile(cumulative_time=0.1),
        create_profile(cumulative_time=0.2),
        create_profile(cumulative_time=0.3),
    ]

    result = filter_slow_functions(profiles)

    assert result == []


def test_filter_slow_functions_empty():
    result = filter_slow_functions([])

    assert result == []


def test_filter_project_functions(tmp_path):
    project_path = tmp_path / "app"

    profiles = [
        create_profile(
            filename=str(project_path / "services" / "user.py"),
            function_name="get_users",
        ),
        create_profile(
            filename=str(project_path / "repositories" / "user.py"),
            function_name="get_by_id",
        ),
        create_profile(
            filename=str(tmp_path / "external" / "library.py"),
            function_name="external_function",
        ),
    ]

    result = filter_project_functions(profiles, project_path=str(project_path))

    assert len(result) == 2

    function_names = {item.function_name for item in result}

    assert function_names == {"get_users", "get_by_id"}


def test_filter_project_functions_builtin(tmp_path):
    project_path = tmp_path / "app"

    profiles = [
        create_profile(filename="<built-in>", function_name="sum"),
        create_profile(filename="~", function_name="builtin_function"),
        create_profile(filename=str(project_path / "main.py"), function_name="main"),
    ]

    result = filter_project_functions(profiles, project_path=str(project_path))

    assert len(result) == 1
    assert result[0].function_name == "main"


def test_filter_project_functions_similar_path(tmp_path):
    project_path = tmp_path / "app"

    profiles = [
        create_profile(
            filename=str(project_path / "main.py"), function_name="project_function"
        ),
        create_profile(
            filename=str(tmp_path / "app_external" / "main.py"),
            function_name="external_function",
        ),
    ]

    result = filter_project_functions(profiles, project_path=str(project_path))

    assert len(result) == 1

    assert result[0].function_name == "project_function"


def test_filter_project_functions_empty(tmp_path):
    result = filter_project_functions([], project_path=str(tmp_path / "app"))

    assert result == []
