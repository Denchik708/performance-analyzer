from scripts.python_benchmark import (
    benchmark_function,
    count_orders_fast,
    count_orders_slow,
    generate_data,
)


def test_generate_data():
    users, orders = generate_data(
        users_count=10,
        orders_count=100,
    )

    assert len(users) == 10
    assert len(orders) == 100
    assert all(order in users for order in orders)


def test_generate_data_is_reproducible():
    first = generate_data(10, 100)
    second = generate_data(10, 100)

    assert first == second


def test_count_orders_slow():
    users = [1, 2, 3]
    orders = [1, 1, 2, 3, 3, 3]

    result = count_orders_slow(users, orders)

    assert result == {1: 2, 2: 1, 3: 3}


def test_count_orders_fast():
    users = [1, 2, 3]
    orders = [1, 1, 2, 3, 3, 3]

    result = count_orders_fast(users, orders)

    assert result == {1: 2, 2: 1, 3: 3}


def test_algorithms_produce_equal_results():
    users, orders = generate_data(100, 1000)

    assert count_orders_slow(users, orders) == count_orders_fast(users, orders)


def test_users_without_orders():
    users = [1, 2, 3]
    orders = [1, 1]

    expected = {1: 2, 2: 0, 3: 0}

    assert count_orders_slow(users, orders) == expected
    assert count_orders_fast(users, orders) == expected


def test_empty_orders():
    users = [1, 2, 3]
    orders = []

    expected = {1: 0, 2: 0, 3: 0}

    assert count_orders_slow(users, orders) == expected
    assert count_orders_fast(users, orders) == expected


def test_empty_data():
    assert count_orders_slow([], []) == {}
    assert count_orders_fast([], []) == {}


def test_benchmark_function():
    users = [1, 2]
    orders = [1, 1, 2]

    results = benchmark_function(
        count_orders_fast,
        users,
        orders,
        iterations=3,
    )

    assert len(results) == 3

    for result in results:
        assert result.success is True
        assert result.duration >= 0
        assert result.function_name == "count_orders_fast"
