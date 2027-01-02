# Python Rules

Canonical Python coding, async, CLI, Nagios output, error-handling, and structure rules shared by `AGENTS.md` and `___run_aider.py`.

## Core Libraries & Imports
- **Imports**: Use `import module`. Do not use `from ... import ...` or `import ... as`.
- **Libraries**: Use `asyncio` and `aiofiles` for subprocesses and file I/O.
- **CLI**: Use `argparse` for all command-line argument parsing.
- **Native over Shell**: Prefer native Python libraries over shelling out (for example, `os`, `shutil`, `json`, `re`, `tempfile` instead of `rm`, `mkdir`, `jq`, `grep`, `awk`, `mktemp`, `find`).

## Async & I/O
- **Async First**: All scripts must be asynchronous, using `asyncio.run(main())` as the entry point.
- **Async I/O**: File reading and writing must always be async (using `aiofiles`).
- **Prohibited Async**: Avoid `aiofiles.os`, `asyncio.to_thread`, `asyncio.get_event_loop`, `asyncio.get_running_loop` and `asyncio.getaddrinfo`.
- **Networking & Concurrency**: Replace legacy `subprocess`, `urllib`, `requests`, and `concurrent.futures` with async alternatives.
- **Protocol Selection**: `aiohttp.ClientSession` and `asyncssh.connect` must follow the selected protocol parameter (`ipv4`, `ipv6`, or undefined).

## Syntax & Formatting
- **Comments**: Keep existing comments.
- **Line Length**: No maximum line length; avoid unnecessary line wrapping.
- **Strings**: Prefer double quotes (`"`) over single quotes (`'`).
- **Formatting**: Use string concatenation with `+` (converting non-strings with `str()`). Avoid f-strings and `.format()`.
- **Control Flow**: `if` and `for` statements must be multiline (no one-liners).
- **List Comprehensions**: Do not use list comprehensions to build arrays in a single line; use a multiline `for` loop instead.
- **Await in Parameters**: If an `await` expression is used as an argument in a function call, move it to a separate variable assignment before the call.
- **Type Hinting**: All function signatures must include type hints for all arguments and return values (for example, `def func(arg: str) -> int:`).
- **Time**: Use `time.monotonic()` for elapsed time calculations.
- **Tuples**: Tuples should not be accessed as arrays (via an indexer).

## Subprocesses & `run_cmd`
- **Execution**: Use `asyncio.create_subprocess_exec` or `asyncio.create_subprocess_shell`. They should be in a wrapper function called `run_cmd`.
- **Pattern**:
  - Use a `run_cmd` pattern that takes a `cmdline: list[str]` argument and unpacks it: `asyncio.create_subprocess_exec(*cmdline, ...)`.
  - The return of `run_cmd` is a tuple of `(int, str, str)`, representing the exitcode, stdout an stderr.
- **Variable Naming**:
  - Define the command and arguments in a variable named `cmdline`.
  - Assign the resulting process to a variable named `process`.
- **Validation**: Always evaluate `process.returncode`.
- **Paths**: Use full paths for executables.

## Printing & Logging
- **Custom Print**: Use the `def infomsg(msg: str) -> None:` function for console output (except inside `exitnagios`).

## Script Structure
Scripts must follow this layout:
1. **Shebang**: `#!/usr/bin/env -S python3 -I`
2. **Helper Functions**: Defined before `parse_args`.
3. **Argument Parsing**:
   - Function: `def parse_args(forcedargs: typing.Optional[typing.List[str]] = None) -> argparse.Namespace:`
   - All arguments must have both short and long forms.
   - `-d` / `--debug` must be the last defined argument.
4. **Main Entry**:
   - Function: `async def main(forcedargs: typing.Optional[typing.List[str]] = None) -> None:`
   - Act as a coordinator: parse arguments, dispatch work to focused subfunctions, and report final status.
   - Call `parse_args`, then immediately call `setcandebug(args.debug)`.
5. **File Order**: `parse_args` must be the penultimate function; `main` must be the final function in the file.

## Standard Scripts
- **Subfunctions**:
   - If needed, initialize a dummy `errors = 0` variable in each subfunction.
   - Increment it on non-zero return codes or failures, and propagate it back to `main()`.
   - If the subfunction returns data, returning the error variable, can be ommited if the error is expressed by a None value and it is checked in the calling function.
- **Main**: Print a final status message (success/failure) and call `sys.exit(1)` if `errors > 0`.

## Nagios Standards
All plugins must adhere to Nagios plugin specifications:
- **Classes**:
  - Do not define new classes.
- **Exit Codes**:
  - `0`: OK
  - `1`: WARNING
  - `2`: CRITICAL
  - `3`: UNKNOWN
- **Output Format**: `STATUS: Text message | performance_data`
- **Exit Function**:
  - Prefer the provided `def exitnagios(exit_status: str, exit_message: str) -> None:` helper instead of `sys.exit()`.
  - The call to `exitnagios` should be unique and from the `main` function.
  - The input variables to that function should be named `exit_status` and `exit_message`.
  - The fallback value for `exit_status` is `UNKNOWN`.

## Nagios Check Wrappers & Exceptions
- **Output**: Do not add extra success/failure output that would pollute the plugin output.
- **Exit Codes**: Return and pass through the exact exit code of the inner check (0, 1, 2, 3).
