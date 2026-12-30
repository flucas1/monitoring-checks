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
- **Exit Function**: Prefer the provided `exitnagios(status, message)` helper instead of `sys.exit()`.
- **Exceptions**: Catch exceptions in Nagios checks to print `"UNKNOWN: " + str(exc)` and exit with `exitnagios`.

## Python Style & Conventions
See [PYTHON_RULES.md](PYTHON_RULES.md) for the full shared Python rules (imports, async/I/O, protocol selection, syntax, subprocesses, printing, and script structure).

## Standard Scripts
- **Subfunctions**: Initialize a dummy `errors = 0` variable in each subfunction. Increment it on non-zero return codes or failures, and propagate it back to `main()`.
- **Main**: Print a final status message (success/failure) and call `sys.exit(1)` if `errors > 0`.

## Nagios Check Wrappers
- **Output**: Do not add extra success/failure output that would pollute the plugin output.
- **Exit Codes**: Return and pass through the exact exit code of the inner check (0, 1, 2, 3).

## Tooling & Maintenance
- **Syntax/Linting**: Use `___run_fix_syntax.py` to run `autopep8` and `flake8`.
- **Development**: `___run_aider.py` is used for automated refactoring via AI and loads `PYTHON_RULES.md` as read-only context (`--read`).
