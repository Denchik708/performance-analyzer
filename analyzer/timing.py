from functools import wraps
from time import perf_counter

from analyzer.models import TimingResult

timing_results: list[TimingResult] = []


def measure_time(func):

    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = perf_counter()
        success = False

        try:
            result = await func(*args, **kwargs)
            success = True
            return result

        finally:
            duration = (perf_counter() - start) * 1000

            timing_results.append(
                TimingResult(
                    function_name=func.__qualname__, duration=duration, success=success
                )
            )

            print(f"{func.__qualname__}: {duration:.2f} ms")

    return wrapper


def get_timing_results() -> list[TimingResult]:
    return timing_results.copy()


def clear_timing_results() -> None:
    timing_results.clear()
