## Summary

Describe the change and the problem it solves.

## Type of change

- [ ] Bug fix
- [ ] New algorithm
- [ ] Visualization change
- [ ] Benchmark change
- [ ] Documentation
- [ ] Tooling / packaging
- [ ] Refactor

## Checklist

- [ ] I read `docs/ARCHITECTURE.md` and followed the layering rules.
- [ ] Algorithms do not import Pygame.
- [ ] Every comparison and mutation goes through `SortTracer`.
- [ ] Search algorithms use `SearchRecorder` and reconstruct a valid path.
- [ ] New behavior is covered by tests.
- [ ] `python -m pytest` passes locally.
- [ ] Documentation is updated, including complexity and limitations.
- [ ] No benchmark numbers, screenshots, or coverage percentages are invented.
- [ ] If results are included, the command, seed, and environment are recorded.

## Algorithm changes

For a new algorithm, include:

- time and space complexity
- completeness and optimality (where applicable)
- data structures used
- edge cases (empty input, unreachable goal, duplicates, negative values)
- a short note on where it belongs in the learning material

## Screenshots

If the change is visual, include a before/after screenshot captured from the
real application, not a mock-up.

## Testing

Describe the tests you ran and their result.
