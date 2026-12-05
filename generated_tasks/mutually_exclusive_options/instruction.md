# Task Instruction: Mutually Exclusive Options Group

## Overview
Introduce a declarative mechanism to enforce that a set of command options are mutually exclusive. If more than one option from a mutually exclusive group is supplied by the user on the command line, a usage error must be raised.

## Expected Public API & Requirements
1. **`click.core.Option(..., mutually_exclusive=...)`**:
   - Accept a `mutually_exclusive` parameter on `Option`, which can be a collection/iterable of other option names or flags.
2. **Error Handling**:
   - Raise a `UsageError` when multiple options from a mutually exclusive set are present in the parsed arguments.
