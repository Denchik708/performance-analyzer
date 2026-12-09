import asyncio

import pytest

from analyzer.timing import clear_timing_results, get_timing_results, measure_time


@pytest.fixture(autouse=True)
def reset_timing_results():
    clear_timing_results()

    yield

    clear_timing_results()


async def test_measure_time_success():

    @measure_time
    async def example():
        return "success"

    result = await example()

    assert result == "success"

    timings = get_timing_results()

    assert len(timings) == 1
    assert timings[0].success is True
    assert timings[0].duration >= 0
    assert timings[0].function_name.endswith("example")


async def test_measure_time_exception():

    @measure_time
    async def failing_function():
        raise ValueError("Test error")

    with pytest.raises(ValueError, match="Test error"):
        await failing_function()

    timings = get_timing_results()

    assert len(timings) == 1
    assert timings[0].success is False
    assert timings[0].duration >= 0
    assert timings[0].function_name.endswith("failing_function")


async def test_measure_time_multiple_calls():

    @measure_time
    async def example():
        return 100

    await example()
    await example()
    await example()

    timings = get_timing_results()

    assert len(timings) == 3

    assert all(item.success is True for item in timings)


async def test_measure_time_multiple_functions():

    @measure_time
    async def first_function():
        return 1

    @measure_time
    async def second_function():
        return 2

    await first_function()
    await second_function()

    timings = get_timing_results()

    assert len(timings) == 2

    assert timings[0].function_name.endswith("first_function")
    assert timings[1].function_name.endswith("second_function")


async def test_measure_time_duration():

    @measure_time
    async def slow_function():
        await asyncio.sleep(0.05)

    await slow_function()

    timings = get_timing_results()

    assert len(timings) == 1
    assert timings[0].duration >= 45.0


async def test_measure_time_preserves_arguments():

    @measure_time
    async def calculate(a, b, multiplier=1):
        return (a + b) * multiplier

    result = await calculate(10, 20, multiplier=2)

    assert result == 60
    assert len(get_timing_results()) == 1


def test_measure_time_preserves_function_name():

    @measure_time
    async def original_function():
        return None

    assert original_function.__name__ == "original_function"


async def test_clear_timing_results():

    @measure_time
    async def example():
        return None

    await example()

    assert len(get_timing_results()) == 1

    clear_timing_results()

    assert get_timing_results() == []


def test_get_empty_timing_results():
    assert get_timing_results() == []


async def test_get_timing_results_returns_copy():

    @measure_time
    async def example():
        return None

    await example()

    timings = get_timing_results()

    timings.clear()

    assert len(get_timing_results()) == 1


async def test_measure_time_concurrent_calls():

    @measure_time
    async def example():
        await asyncio.sleep(0.01)

        return True

    results = await asyncio.gather(example(), example(), example())

    timings = get_timing_results()

    assert results == [True, True, True]
    assert len(timings) == 3

    assert all(item.success is True for item in timings)
