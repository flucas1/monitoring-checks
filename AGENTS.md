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

## Strict Coding Conventions
When creating or updating plugins, follow these specific constraints:

### Async & I/O
- **Async First**: All scripts must be asynchronous. Use `asyncio.run(main())` as the entry point.
- **Async I/O**: File reading/writing must always be async (e.g., using `aiofiles`).
- **Prohibited Async**: Avoid `asyncio.to_thread`, `asyncio.get_event_loop`, and `asyncio.get_running_loop`.
- **Networking**: Replace legacy `urllib`, `requests`, or `concurrent.futures` with async alternatives.

### Syntax & Style
- **Imports**: Do not use `from ... import ...` or `import ... as`. Use `import module`.
- **Strings**: Prefer double quotes (`"`) over single quotes (`'`).
- **Formatting**: Avoid f-strings and `.format()`. Use string concatenation instead.
- **Control Flow**: `if` and `for` statements must be multiline.
- **Time**: Use `time.monotonic()` for elapsed time calculations.

### Subprocesses
- **Execution**: Use `asyncio.create_subprocess_exec` or `asyncio.create_subprocess_shell`.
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
   - Sequence: Call `parse_args`, then immediately call `setcandebug(args.debug)`.
5. **File Order**: `parse_args` must be the penultimate function; `main` must be the final function in the file.

## Tooling & Maintenance
- **Syntax/Linting**: Use `___run_fix_syntax.py` to run `autopep8` and `flake8`.
- **Note**: Syntax tools currently contain hardcoded Windows paths to Python 3.14 (`C:\Program Files\Python314\`).
- **Development**: `___run_aider.py` is used for automated refactoring via AI.
