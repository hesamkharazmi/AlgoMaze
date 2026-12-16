"""Tests for the sorting algorithms and their counting rules."""

from __future__ import annotations

import random

import pytest

from algomaze.algorithms.sorting import (
    SORT_ALGORITHMS,
    SORT_LABELS,
    bubble_sort,
    generate_values,
    insertion_sort,
    merge_sort,
    quick_sort,
    run_sort,
    selection_sort,
)
from algomaze.core.events import SortEventKind
from algomaze.visualization.trace import SortReplay

ALGORITHMS = ("bubble", "insertion", "selection", "merge", "quick")
DISTRIBUTIONS = ("random", "sorted", "reverse", "nearly_sorted", "duplicates")


@pytest.mark.parametrize("algorithm", ALGORITHMS)
@pytest.mark.parametrize("distribution", DISTRIBUTIONS)
def test_every_sort_sorts_every_distribution(
    algorithm: str, distribution: str
) -> None:
    values = generate_values(48, distribution, seed=17)
    result = run_sort(algorithm, values)
    assert result.values == sorted(values)
    assert result.is_sorted
    assert result.initial_values == values
    assert result.comparisons >= 0
    assert result.swaps >= 0
    assert result.writes >= 0


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_sorts_are_reproducible(algorithm: str) -> None:
    values = [5, 1, 4, 2, 8, 0, -3, 5]
    first = run_sort(algorithm, values, record_events=False)
    second = run_sort(algorithm, values, record_events=False)
    assert first.values == second.values
    assert first.comparisons == second.comparisons
    assert first.swaps == second.swaps
    assert first.writes == second.writes


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_empty_and_single_element_arrays(algorithm: str) -> None:
    empty = run_sort(algorithm, [])
    assert empty.values == []
    assert empty.is_sorted
    assert empty.comparisons == 0
    assert empty.swaps == 0

    single = run_sort(algorithm, [42])
    assert single.values == [42]
    assert single.is_sorted
    assert single.swaps == 0


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_duplicates_and_negatives(algorithm: str) -> None:
    values = [3, -1, 3, 0, -1, 3, 2, -1, 0]
    assert run_sort(algorithm, values).values == sorted(values)


def test_input_lists_are_not_mutated() -> None:
    values = [4, 1, 3, 2]
    original = list(values)
    for algorithm in ALGORITHMS:
        run_sort(algorithm, values)
        assert values == original


def test_bubble_sort_early_exit_on_sorted_input() -> None:
    values = [1, 2, 3, 4, 5]
    result = bubble_sort(values)
    assert result.comparisons == len(values) - 1
    assert result.swaps == 0
    assert result.writes == 0


def test_selection_sort_comparison_formula() -> None:
    n = 8
    values = list(range(n, 0, -1))
    result = selection_sort(values)
    assert result.comparisons == n * (n - 1) // 2
    assert result.swaps <= n - 1


def test_insertion_sort_writes_at_least_once_per_element() -> None:
    values = [4, 3, 2, 1]
    result = insertion_sort(values)
    assert result.values == [1, 2, 3, 4]
    assert result.writes >= len(values) - 1
    assert result.comparisons >= len(values) - 1


def test_merge_sort_does_not_report_swaps() -> None:
    values = generate_values(64, "reverse", seed=3)
    result = merge_sort(values)
    assert result.values == sorted(values)
    assert result.swaps == 0
    assert result.writes >= len(values)


def test_quick_sort_has_quadratic_worst_case_on_sorted_input() -> None:
    n = 24
    values = list(range(n))
    result = quick_sort(values)
    assert result.values == values
    assert result.comparisons == n * (n - 1) // 2


def test_swap_is_two_writes() -> None:
    from algomaze.algorithms.sorting.base import SortTracer

    tracer = SortTracer([1, 2, 3])
    tracer.swap(0, 2)
    assert tracer.values == [3, 2, 1]
    assert tracer.swaps == 1
    assert tracer.writes == 2


def test_comparisons_are_counted_consistently() -> None:
    from algomaze.algorithms.sorting.base import SortTracer

    tracer = SortTracer([1, 2])
    assert tracer.compare(0, 1) is False
    assert tracer.compare(1, 0) is True
    assert tracer.comparisons == 2


def test_event_traces_are_optional() -> None:
    values = [3, 1, 2]
    recorded = bubble_sort(values, record_events=True)
    silent = bubble_sort(values, record_events=False)
    assert recorded.events
    assert silent.events == []
    assert recorded.values == silent.values


def test_sort_events_cover_all_five_kinds() -> None:
    values = generate_values(32, "random", seed=8)
    kinds: set[SortEventKind] = set()
    for algorithm in ALGORITHMS:
        for event in run_sort(algorithm, values).events:
            kinds.add(event.kind)
    assert SortEventKind.COMPARE in kinds
    assert SortEventKind.SWAP in kinds
    assert SortEventKind.WRITE in kinds
    assert SortEventKind.MARK_SORTED in kinds
    assert SortEventKind.DONE in kinds


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_replay_reaches_the_sorted_array(algorithm: str) -> None:
    values = generate_values(40, "random", seed=21)
    result = run_sort(algorithm, values)
    replay = SortReplay(result.events, result.initial_values)

    first = replay.frame_at(-1)
    assert first.values == result.initial_values
    assert first.comparisons == 0
    assert first.writes == 0
    assert not first.done

    last = replay.frame_at(replay.total - 1)
    assert last.values == result.values
    assert last.comparisons == result.comparisons
    assert last.swaps == result.swaps
    assert last.writes == result.writes
    assert last.done


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_replay_seeking_is_deterministic(algorithm: str) -> None:
    values = generate_values(300, "random", seed=5)
    result = run_sort(algorithm, values)
    replay = SortReplay(result.events, result.initial_values)
    for index in (0, 50, 199, replay.total - 1):
        assert replay.frame_at(index) == replay.frame_at(index)


def test_replay_clamps_out_of_range_indices() -> None:
    values = [2, 1]
    result = bubble_sort(values)
    replay = SortReplay(result.events, result.initial_values)
    assert replay.frame_at(-100).values == values
    assert replay.frame_at(10_000).values == sorted(values)


def test_distribution_generation_rules() -> None:
    assert generate_values(10, "sorted", seed=1) == sorted(
        generate_values(10, "sorted", seed=1)
    )
    reverse = generate_values(10, "reverse", seed=1)
    assert reverse == sorted(reverse, reverse=True)
    duplicates = generate_values(30, "duplicates", seed=2)
    assert len(set(duplicates)) <= 6
    nearly = generate_values(40, "nearly_sorted", seed=3)
    assert nearly != sorted(nearly)

    with pytest.raises(ValueError):
        generate_values(-1, "random")
    with pytest.raises(ValueError):
        generate_values(4, "unknown")
    with pytest.raises(ValueError):
        generate_values(4, "random", low=5, high=1)


def test_registry_labels_match_algorithms() -> None:
    assert set(SORT_ALGORITHMS) == set(ALGORITHMS)
    assert set(SORT_LABELS) == set(ALGORITHMS)
    with pytest.raises(ValueError):
        run_sort("unknown", [1, 2])


def test_all_algorithms_handle_large_random_arrays() -> None:
    rng = random.Random(11)
    values = [rng.randint(-1000, 1000) for _ in range(500)]
    expected = sorted(values)
    for algorithm in ALGORITHMS:
        assert run_sort(algorithm, values).values == expected
