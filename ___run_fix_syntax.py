#!/usr/bin/env -S python3 -I
# -------------------------------------------------------------------------------

import asyncio
import sys
import shutil

# -------------------------------------------------------------------------------


def wait_for_input(prompt: str = "Press Enter to continue...") -> None:
    if sys.stdin.isatty():
        try:
            input(prompt)
        except EOFError:
            pass


async def run_autopep8():
    error_count = 0

    autopep8_path = shutil.which("autopep8")
    if not autopep8_path:
        print("autopep8 not found in PATH")
        return 1

    print("Using autopep8: " + autopep8_path)
    cmdline = [
        autopep8_path,
        "--in-place",
        "--recursive",
        "--ignore=E501",
        ".",
    ]
    process = await asyncio.create_subprocess_exec(
        *cmdline,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if stdout:
        sys.stdout.buffer.write(stdout)
    if stderr:
        sys.stderr.buffer.write(stderr)

    error_count = process.returncode if process.returncode is not None else 1

    if error_count > 0:
        print("autopep8 process failing with " + str(error_count) + " error(s).")
    else:
        print("autopep8 process successful.")

    return error_count


async def run_flake8():
    error_count = 0

    python_path = shutil.which("python")
    if not python_path:
        print("python not found in PATH")
        return 1

    print("Using python: " + python_path)
    cmdline = [
        python_path,
        "-m",
        "flake8",
        "--select=E9,F821,F823,F831,F406,F407,F701,F702,F704,F706",
        ".",
    ]
    process = await asyncio.create_subprocess_exec(
        *cmdline,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if stdout:
        sys.stdout.buffer.write(stdout)
    if stderr:
        sys.stderr.buffer.write(stderr)

    error_count = process.returncode if process.returncode is not None else 1

    if error_count > 0:
        print("flake8 process failing with " + str(error_count) + " error(s).")
    else:
        print("flake8 process successful.")

    return error_count


# -------------------------------------------------------------------------------


async def main():
    error_count = 0

    error_count += await run_autopep8()
    error_count += await run_flake8()

    wait_for_input()

    if error_count > 0:
        sys.exit(1)

# -------------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(main())

# -------------------------------------------------------------------------------
