#!/usr/bin/env -S python3 -I
# -------------------------------------------------------------------------------

import sys
import os
import asyncio
import shutil
import aiofiles

# -------------------------------------------------------------------------------


async def process_file(file_path: str, model: str, prompt: str, rules_path: str, custom_env: dict):
    file_name = os.path.basename(file_path)
    print("\n--- Processing: " + file_name + " ---")

    cmdline = [shutil.which("aider"), "--read", rules_path, file_path, "--message", prompt, "--model", model, "--encoding", "utf8", "--edit-format", "whole", "--no-auto-commits", "--no-stream"]

    success = False
    try:
        print("EXECUTING -> " + " ".join(cmdline))
        process = await asyncio.create_subprocess_exec(*cmdline, env=custom_env)

        await process.communicate()

        if process.returncode == 0:
            print("Successfully processed " + file_name)
            success = True
        else:
            print("Aider failed on " + file_name + " with exit code: " + str(process.returncode))

    except Exception as e:
        print("Aider failed on " + file_name + " with error: " + str(e))

    return success


async def run_aider(target_dir: str, file_list: list, starting_pattern: str, ending_pattern: str, model: str, prompt: str, rules_path: str):
    error_count = 0

    exclude_files = ["___run_aider.py", "___run_fix_syntax.py"]
    shebang_filter = "python"

    # If a specific list of files is passed, use it; otherwise scan target_dir
    if file_list:
        candidates = file_list
    else:
        candidates = os.listdir(target_dir)

    target_files = []
    for fname in candidates:
        full_path = os.path.join(target_dir, fname)
        if os.path.isfile(full_path):
            if fname not in exclude_files:
                # Apply pattern matching only when scanning the directory automatically
                if file_list or (fname.startswith(starting_pattern) and fname.endswith(ending_pattern)):
                    try:
                        async with aiofiles.open(full_path, "r", encoding="utf-8") as handle:
                            first_line = await handle.readline()
                            if shebang_filter in first_line:
                                target_files.append(full_path)
                    except Exception as e:
                        print("Issue reading " + fname + " with error: " + str(e))

    if not target_files:
        print("No valid files found in " + target_dir)
    else:
        for target_file in target_files:
            print("Matching " + os.path.basename(target_file))

        custom_env = os.environ.copy()
        custom_env["OLLAMA_API_BASE"] = "http://127.0.0.1:11434"

        # Process files sequentially in the async event loop
        failedfiles = []
        for file_path in target_files:
            success = await process_file(file_path, model, prompt, rules_path, custom_env)
            if success == False:
                failedfiles.append(file_path)
                error_count += 1
        print("failed files: " + str(failedfiles))

    return error_count


async def update_aider():
    error_count = 0

    cmdline = [sys.executable, "-m", "pip", "install", "--upgrade", "aider-chat"]

    process = await asyncio.create_subprocess_exec(*cmdline)
    await process.communicate()

    if process.returncode == 0:
        print("Aider updated successfully!")
    else:
        print("Update failed (exit code " + str(process.returncode) + "):")
        error_count += 1

    return error_count


# -------------------------------------------------------------------------------


def get_directory():
    return "."


def get_rules_path():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, "PYTHON_RULES.md")


def get_model():
    # return "ollama/qwen4:latest"
    return "ollama/mgraffam/qwen3.8-coder390:27b"
    # return "ollama/qwen3-coder-next:latest"
    # return "ollama/qwen3.8:latest"


def get_prompt_lines():
    prompt_lines = []

    prompt_lines.append("Follow all rules in PYTHON_RULES.md strictly (it is provided as read-only context).")
    prompt_lines.append("Review the attached Python file for issues and transform it to async.")
    prompt_lines.append("Preserve existing behavior, Nagios exit codes, and comments.")

    return prompt_lines

# -------------------------------------------------------------------------------


async def main():
    error_count = 0

    # error_count += await update_aider()

    # Hardcoded list of files in the target directory (leave empty [] to scan by pattern)
    target_files = []
    starting_pattern = "check_"
    ending_pattern = ""
    rules_path = get_rules_path()

    if not os.path.isfile(rules_path):
        print("Missing rules file: " + rules_path)
        sys.exit(1)

    error_count += await run_aider(get_directory(), target_files, starting_pattern, ending_pattern, get_model(), " ".join(get_prompt_lines()), rules_path)

    if sys.__stdin__.isatty():
        input("Press Enter to continue...")
    if error_count > 0:
        sys.exit(1)


# -------------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(main())

# -------------------------------------------------------------------------------
