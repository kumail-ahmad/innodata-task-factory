# Task: CliRunner Execution Metrics and Timing Capture

Extend `click.testing.CliRunner` and `click.testing.Result` to capture detailed execution timing, start/end timestamps, and execution duration during isolated CLI test runs.

## Requirements

1. Add the following public attributes to the `Result` class:
   - `start_time`: A `float` representing the wall-clock start timestamp (e.g., from `time.perf_counter()`) of command execution.
   - `end_time`: A `float` representing the wall-clock end timestamp when command execution completes.
   - `duration`: A `float` representing the total execution time in seconds (`end_time - start_time`).
2. These attributes must be populated correctly across all successful and unsuccessful command executions, including usage errors, aborts, exceptions caught during invocation, and immediate system exits.
3. Ensure type annotations and default/optional constructor parameter handling remain fully compatible with existing usage.

## Public API Expected
- `click.testing.Result.start_time`
- `click.testing.Result.end_time`
- `click.testing.Result.duration`
