import argparse
from time import perf_counter

from scripts.python_benchmark import (
    count_orders_fast,
    count_orders_slow,
    generate_data,
)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["before", "after"],
        required=True,
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=15,
    )

    args = parser.parse_args()

    users, orders = generate_data()

    if args.mode == "before":
        func = count_orders_slow
    else:
        func = count_orders_fast

    print(f"Profiling function: {func.__name__}")
    print(f"Duration: {args.duration} seconds")

    start = perf_counter()
    iterations = 0

    while perf_counter() - start < args.duration:
        func(users, orders)
        iterations += 1

    print(f"Completed iterations: {iterations}")
    print("Profiling finished")


if __name__ == "__main__":
    main()
