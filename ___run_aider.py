#!/usr/bin/env -S python3 -I
# -------------------------------------------------------------------------------

import sys
import os
import asyncio
import shutil
import argparse
import typing
import aiofiles

# -------------------------------------------------------------------------------


def wait_for_input(prompt: str = "Press Enter to continue...") -> None:
    if sys.stdin.isatty():
        try:
            input(prompt)
        except EOFError:
            pass


async def process_file(file_path: str, model: str, prompt: str, rules_path: str, custom_env: typing.Dict[str, str], yes: bool, index: int, total: int) -> typing.Tuple[bool, typing.Optional[str]]:
    file_name: str = os.path.basename(file_path)
    print("\n--- Processing [" + str(index) + "/" + str(total) + "]: " + file_name + " ---")

    aider_path: typing.Optional[str] = shutil.which("aider")
    if aider_path is None:
        print("Aider executable not found in PATH")
        return False, "aider not found in PATH"

    cmdline: typing.List[str] = [aider_path, "--read", rules_path, file_path, "--message", prompt, "--model", model, "--encoding", "utf8", "--edit-format", "whole", "--no-auto-commits", "--no-stream"]
    if yes:
        cmdline.insert(1, "--yes")

    success: bool = False
    reason: typing.Optional[str] = None
    try:
        print("EXECUTING -> " + " ".join(cmdline))
        process: asyncio.subprocess.Process = await asyncio.create_subprocess_exec(*cmdline, env=custom_env)

        await process.communicate()

        if process.returncode == 0:
            print("[" + str(index) + "/" + str(total) + "] Successfully processed " + file_name)
            success = True
        else:
            reason = "exit code " + str(process.returncode)
            print("[" + str(index) + "/" + str(total) + "] Aider failed on " + file_name + " with " + reason)

    except Exception as e:
        reason = str(e)
        print("[" + str(index) + "/" + str(total) + "] Aider failed on " + file_name + " with error: " + reason)

    return success, reason


async def run_aider(target_dir: str, file_list: typing.List[str], starting_pattern: str, ending_pattern: str, model: str, prompt: str, rules_path: str, yes: bool, start_from: typing.Optional[str]) -> typing.List[typing.Tuple[str, typing.Optional[str]]]:
    failed_calls: typing.List[typing.Tuple[str, typing.Optional[str]]] = []

    exclude_files: typing.List[str] = ["___run_aider.py", "___run_fix_syntax.py"]
    shebang_filter: str = "python"

    candidates: typing.List[str]
    if file_list:
        candidates = list(file_list)
    else:
        candidates = sorted(os.listdir(target_dir))

    target_files: typing.List[str] = []
    for fname in candidates:
        full_path: str = os.path.join(target_dir, fname)
        if os.path.isfile(full_path):
            if fname not in exclude_files:
                if file_list or (fname.startswith(starting_pattern) and fname.endswith(ending_pattern)):
                    try:
                        async with aiofiles.open(full_path, "r", encoding="utf-8") as handle:
                            first_line: str = await handle.readline()
                            if shebang_filter in first_line:
                                target_files.append(full_path)
                    except Exception as e:
                        print("Issue reading " + fname + " with error: " + str(e))

    if start_from:
        start_name: str = os.path.basename(start_from)
        start_index: typing.Optional[int] = None
        for idx, path in enumerate(target_files):
            base: str = os.path.basename(path)
            if base == start_name or path == start_from:
                start_index = idx
                break
        if start_index is None:
            print("Warning: --start-from '" + start_from + "' not found in matched files; skipping nothing.")
        else:
            skipped: int = start_index
            target_files = target_files[start_index:]
            print("Starting from '" + os.path.basename(target_files[0]) + "' (skipped " + str(skipped) + " earlier file(s)).")

    if not target_files:
        print("No valid files found in " + target_dir)
    else:
        total: int = len(target_files)
        for idx, target_file in enumerate(target_files, start=1):
            print("Matching [" + str(idx) + "/" + str(total) + "] " + os.path.basename(target_file))

        custom_env: typing.Dict[str, str] = os.environ.copy()
        custom_env["OLLAMA_API_BASE"] = "http://127.0.0.1:11434"

        for idx, file_path in enumerate(target_files, start=1):
            success, reason = await process_file(file_path, model, prompt, rules_path, custom_env, yes, idx, total)
            if not success:
                failed_calls.append((file_path, reason))

    return failed_calls


async def update_aider() -> int:
    error_count: int = 0

    cmdline: typing.List[str] = [sys.executable, "-m", "pip", "install", "--upgrade", "aider-chat"]

    process: asyncio.subprocess.Process = await asyncio.create_subprocess_exec(*cmdline)
    await process.communicate()

    if process.returncode == 0:
        print("Aider updated successfully!")
        wait_for_input()
    else:
        print("Update failed (exit code " + str(process.returncode) + "):")
        error_count += 1

    return error_count


# -------------------------------------------------------------------------------


def get_directory() -> str:
    return "."


def get_rules_path() -> str:
    script_dir: str = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, "PYTHON_RULES.md")


def get_model() -> str:
    return "ollama/mgraffam/qwen3.8-coder390:27b"


def get_prompt_lines() -> typing.List[str]:
    prompt_lines: typing.List[str] = []

    prompt_lines.append("Follow all rules in PYTHON_RULES.md strictly (it is provided as read-only context).")
    prompt_lines.append("Review the attached Python file for issues and transform it to async.")
    prompt_lines.append("Preserve existing behavior, Nagios exit codes, and comments.")

    return prompt_lines


def parse_args(argv: typing.List[str]) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Run aider across matching Python files.")
    parser.add_argument("--yes", action="store_true", help="Pass --yes to aider to auto-confirm prompts.")
    parser.add_argument("--start-from", dest="start_from", default=None, help="File name (or path) to start processing from, skipping all earlier matched files.")
    return parser.parse_args(argv)

# -------------------------------------------------------------------------------


async def main() -> None:
    error_count: int = 0
    args: argparse.Namespace = parse_args(sys.argv[1:])

    target_files: typing.List[str] = []
    starting_pattern: str = "check_"
    ending_pattern: str = ""
    rules_path: str = get_rules_path()

    if not os.path.isfile(rules_path):
        print("Missing rules file: " + rules_path)
        sys.exit(1)

    failed_calls: typing.List[typing.Tuple[str, typing.Optional[str]]] = await run_aider(get_directory(), target_files, starting_pattern, ending_pattern, get_model(), " ".join(get_prompt_lines()), rules_path, args.yes, args.start_from)

    if len(failed_calls) > 0:
        error_count += 1
        print("\nFailing aider calls (" + str(len(failed_calls)) + "):")
        for file_path, reason in failed_calls:
            print("  - " + file_path + ": " + str(reason))
    else:
        print("\nAll calls to aider were successful")

    wait_for_input()

    if error_count > 0:
        sys.exit(1)


# -------------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(main())

# -------------------------------------------------------------------------------
