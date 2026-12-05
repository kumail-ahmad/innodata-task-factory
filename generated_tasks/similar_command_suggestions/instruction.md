# Did-You-Mean Suggestions for Unknown Commands and Options

## Overview
Enhance Click's error handling for unknown commands (`NoSuchCommand`) and unknown options (`NoSuchOption`) to automatically compute and display string similarity suggestions (e.g., `Did you mean ...?`) based on registered commands and option names.

## Requirements
1. **Public API & Constructor Updates**:
   - `click.exceptions.NoSuchCommand(command_name, message=None, possibilities=None, ctx=None, suggestions=None)`
   - `click.exceptions.NoSuchOption(option_name, message=None, possibilities=None, ctx=None, suggestions=None)`
   - The `suggestions` parameter should accept an explicit collection/iterable of strings to suggest. If `suggestions` is provided, use it directly or combine/prioritize it appropriately. If `suggestions` is not explicitly provided (i.e., `None`), fall back to computing close matches from `possibilities` using standard string distance/matching algorithms (such as `difflib.get_close_matches`).

2. **Exclusion Rules & Edge Cases**:
   - **Hidden Commands/Options**: Hidden subcommands or hidden options must **never** be included in automatically generated suggestions.
   - **Completely Unrelated Inputs**: When no close matches exist (empty suggestion list), no "Did you mean ...?" hint should be appended.
   - **Ambiguous Matches**: When multiple possibilities have similar or identical edit distances, format them appropriately using Click's existing suggestion formatting utilities (`_format_possibilities`).

3. **Automatic Option & Command Possibilities Gathering**:
   - When an unknown option or command is encountered, Click automatically passes visible registered possibilities so close matches trigger "Did you mean ...?".
