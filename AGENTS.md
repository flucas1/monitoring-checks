# Agents Guide: Monitoring Checks

This repository contains a collection of Nagios-style monitoring plugins written in Python 3.

## Project Nature & Environment
- **Purpose**: Standalone monitoring checks for system metrics and services.
- **Target OS**: Linux Debian (scripts rely on `/proc`, `/sys`, and Linux-specific system calls).
- **Execution**: Scripts are intended to be executed as standalone binaries.

## Python Style & Conventions
See [PYTHON_RULES.md](PYTHON_RULES.md) for the full shared Python rules, including Nagios standards, imports, async/I/O, protocol selection, syntax, subprocesses, printing, script structure, standard scripts, and Nagios check wrappers/exceptions.

## Tooling & Maintenance
- **Syntax/Linting**: Use `___run_fix_syntax.py` to run `autopep8` and `flake8`.
- **Development**: `___run_aider.py` is used for automated refactoring via AI and loads `PYTHON_RULES.md` as read-only context (`--read`).
