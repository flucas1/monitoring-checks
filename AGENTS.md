# Agents Guide: Monitoring Checks

This repository contains a collection of Nagios-style monitoring plugins written in Python 3.

## Project Nature & Environment
- **Purpose**: Standalone monitoring checks for system metrics and services.
- **Target OS**: Linux Debian (scripts rely on `/proc`, `/sys`, and Linux-specific system calls).
- **Execution**: Scripts are intended to be executed as standalone binaries.

## Nagios Standards
All plugins must adhere to Nagios plugin specifications:
- **Exit Codes**:
  - `0`: OK
  - `1`: WARNING
  - `2`: CRITICAL
  - `3`: UNKNOWN
- **Output Format**: `STATUS: Text message | performance_data`
- **Exit Function**: Use the provided `exitnagios(status, message)` helper instead of `sys.exit()`.
- **Exceptions**: Catch exceptions in Nagios checks to print `"UNKNOWN: " + str(exc)` and exit with `exitnagios`.

## Python Style & Conventions

### Core Libraries & Imports
- **Imports**: Use `import module`. Do not use `from ... import ...` or `import ... as`.
- **Libraries**: Use `asyncio` and `aiofiles` for subprocesses and file I/O.
- **CLI**: Use `argparse` for all command-line argument parsing.
- **Native over Shell**: Prefer native Python libraries over shelling out (e.g., use `os`, `shutil`, `json`, `re`, `tempfile` instead of `rm`, `mkdir`, `jq`, `grep`, `awk`, `mktemp`).

### Async & I/O
- **Async First**: All scripts must be asynchronous. Use `asyncio.run(main())` as the entry point.
- **Async I/O**: File reading/writing must always be async (e.g., using `aiofiles`).
- **Prohibited Async**: Avoid `aiofiles.os`, `asyncio.to_thread`, `asyncio.get_event_loop`, and `asyncio.get_running_loop`.
- **Networking**: Replace legacy `urllib`, `requests`, or `concurrent.futures` with async alternatives.

### Syntax & Formatting
- **Line Length**: No maximum line length; avoid unnecessary line wrapping.
- **Strings**: Prefer double quotes (`"`) over single quotes (`'`).
- **Formatting**: Use string concatenation with `+` (converting non-strings with `str()`). Avoid f-strings and `.format()`.
- **Control Flow**: `if` and `for` statements must be multiline (no one-liners).
- **Await in Parameters**: If an `await` expression is used as an argument in a function call, it must be moved to a separate variable assignment before the call.
- **Type Hinting**: All function signatures must include type hints for all arguments and return values (e.g., `def func(arg: str) -> int:`).
- **Time**: Use `time.monotonic()` for elapsed time calculations.

### Subprocesses & `run_cmd`
- **Execution**: Use `asyncio.create_subprocess_exec` or `asyncio.create_subprocess_shell`.
- **Pattern**: Use a `run_cmd` pattern that takes a `cmdline: list[str]` argument and unpacks it: `asyncio.create_subprocess_exec(*cmdline, ...)`.
- **Variable Naming**: 
  - Define the command and arguments in a variable named `cmdline`.
  - Assign the resulting process to a variable named `process`.
- **Validation**: Always evaluate `process.returncode`.
- **Paths**: Use full paths for executables.

### Printing & Logging
- **Custom Print**: Use the `infomsg()` function for console output (except within `exitnagios`).

## Script Structure
Scripts must follow a strict layout:
1. **Shebang**: `#!/usr/bin/env -S python3 -I`
2. **Helper Functions**: Defined before `parse_args`.
3. **Argument Parsing**: 
   - Function: `def parse_args(forcedargs=None):`
   - Requirement: All arguments must have both short and long forms.
   - Requirement: `-d` / `--debug` must be the last defined argument.
4. **Main Entry**: 
   - Function: `async def main(forcedargs=None):`
   - **Focus**: `main()` should be a coordinator: parse arguments, dispatch work to focused subfunctions, and report final status.
   - **Sequence**: Call `parse_args`, then immediately call `setcandebug(args.debug)`.
5. **File Order**: `parse_args` must be the penultimate function; `main` must be the final function in the file.

### Standard Scripts
- **Subfunctions**: Initialize a dummy `errors = 0` variable in each subfunction. Increment it on non-zero return codes or failures, and propagate it back to `main()`.
- **Main**: Print a final status message (success/failure) and call `sys.exit(1)` if `errors > 0`.

### Nagios Check Wrappers
- **Output**: Do not add extra success/failure output that would pollute the plugin output.
- **Exit Codes**: Return and pass through the exact exit code of the inner check (0, 1, 2, 3).

## Tooling & Maintenance
- **Syntax/Linting**: Use `___run_fix_syntax.py` to run `autopep8` and `flake8`.
- **Development**: `___run_aider.py` is used for automated refactoring via AI.
