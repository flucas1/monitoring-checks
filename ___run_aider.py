#!/usr/bin/env python3
# -------------------------------------------------------------------------------

import argparse
import asyncio
import os
import re
import sys

# -------------------------------------------------------------------------------


_candebug = False


def candebug():
    global _candebug
    return _candebug


def setcandebug(value):
    global _candebug
    _candebug = value


def infomsg(msg):
    if candebug():
        print(msg, flush=True)


def mapstatustoexitcode(status):
    if isinstance(status, int):
        if status in STATE_TEXT:
            return status
        return 4
    if status == "OK":
        exitcode = 0
    elif status == "WARNING":
        exitcode = 1
    elif status == "CRITICAL":
        exitcode = 2
    elif status == "UNKNOWN":
        exitcode = 3
    else:
        exitcode = 4
    return exitcode


def exitnagios(status, message):
    exitcode = mapstatustoexitcode(status)
    status_str = STATE_TEXT.get(status, str(status)) if isinstance(status, int) else status
    print(status_str + ": " + message, flush=True)
    sys.exit(exitcode)


# -------------------------------------------------------------------------------


DEFAULT_TIMEOUT = 11

STATE_OK = 0
STATE_WARNING = 1
STATE_CRITICAL = 2
STATE_UNKNOWN = 3
STATE_DEPENDENT = 4

STATE_TEXT = {
    STATE_OK: "OK",
    STATE_WARNING: "WARNING",
    STATE_CRITICAL: "CRITICAL",
    STATE_UNKNOWN: "UNKNOWN",
    STATE_DEPENDENT: "DEPENDENT",
}

STATE_ALIASES = {
    "OK": STATE_OK,
    "0": STATE_OK,
    "WARNING": STATE_WARNING,
    "1": STATE_WARNING,
    "CRITICAL": STATE_CRITICAL,
    "2": STATE_CRITICAL,
    "UNKNOWN": STATE_UNKNOWN,
    "3": STATE_UNKNOWN,
}


def max_state_alt(a, b):
    """Replicates Monitoring Plugins max_state_alt: CRITICAL > WARNING > UNKNOWN > DEPENDENT > OK"""
    severity = {
        STATE_OK: 0,
        STATE_DEPENDENT: 1,
        STATE_UNKNOWN: 2,
        STATE_WARNING: 3,
        STATE_CRITICAL: 4,
    }
    return a if severity.get(a, 2) >= severity.get(b, 2) else b


def translate_state(value):
    """Translate state name ("OK", "WARNING", etc.) or integer ("0"-"3") to state code."""
    return STATE_ALIASES.get(value.strip().upper())


def usage_error(message):
    exitnagios(STATE_UNKNOWN, "negate: " + message + "\n")


def validate_arguments(config):
    if not config["command_line"]:
        usage_error("Could not parse arguments")

    cmd_path = config["command_line"][0]
    if os.sep not in cmd_path:
        usage_error("Require path to command")

    return config


# -------------------------------------------------------------------------------


def parse_args(forcedargs=None):
    config = {
        "timeout_interval": DEFAULT_TIMEOUT,
        "timeout_state": STATE_CRITICAL,
        "subst_text": False,
        "state_map": {
            STATE_OK: STATE_OK,
            STATE_WARNING: STATE_WARNING,
            STATE_CRITICAL: STATE_CRITICAL,
            STATE_UNKNOWN: STATE_UNKNOWN,
            STATE_DEPENDENT: STATE_DEPENDENT,
        },
        "command_line": [],
    }
    permute = True

    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--timeout", type=str)
    parser.add_argument("-T", "--timeout-result", type=str)
    parser.add_argument("-o", "--ok", type=str)
    parser.add_argument("-w", "--warning", type=str)
    parser.add_argument("-c", "--critical", type=str)
    parser.add_argument("-u", "--unknown", type=str)
    parser.add_argument("-s", "--substitute", action="store_true")
    parser.add_argument("-d", "--debug", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)

    try:
        args = parser.parse_args(forcedargs)
    except SystemExit:
        usage_error("Failed to parse input")

    if args.timeout is not None:
        if not args.timeout.isdigit() or int(args.timeout) <= 0:
            usage_error("Timeout interval must be a positive integer: " + args.timeout)
        config["timeout_interval"] = int(args.timeout)

    if args.timeout_result is not None:
        state = translate_state(args.timeout_result)
        if state is None:
            usage_error("Timeout result must be a valid state name (OK, WARNING, CRITICAL, UNKNOWN) or integer (0-3).")
        config["timeout_state"] = state

    state_flags = [
        (args.ok, STATE_OK, "Ok"),
        (args.warning, STATE_WARNING, "Warning"),
        (args.critical, STATE_CRITICAL, "Critical"),
        (args.unknown, STATE_UNKNOWN, "Unknown"),
    ]

    for raw_val, target_state, label in state_flags:
        if raw_val is not None:
            mapped = translate_state(raw_val)
            if mapped is None:
                usage_error(label + " must be a valid state name (OK, WARNING, CRITICAL, UNKNOWN) or integer (0-3).")
            config["state_map"][target_state] = mapped
            permute = False

    if args.substitute:
        config["subst_text"] = True

    if permute:
        config["state_map"][STATE_OK] = STATE_CRITICAL
        config["state_map"][STATE_CRITICAL] = STATE_OK

    cmd_args = args.command
    if cmd_args and cmd_args[0] == "--":
        cmd_args = cmd_args[1:]

    config["command_line"] = cmd_args
    return validate_arguments(config)


async def main(forcedargs=None):
    args = parse_args(forcedargs)
    setcandebug(args["debug"])
    cmdline = args["command_line"]

    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *cmdline,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_data, stderr_data = await asyncio.wait_for(
            process.communicate(), timeout=args["timeout_interval"]
        )
        result = process.returncode
        stdout_lines = stdout_data.decode(errors="replace").splitlines()
        stderr_lines = stderr_data.decode(errors="replace").splitlines()
    except asyncio.TimeoutError:
        if process is not None and process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()
        timeout_prefix = STATE_TEXT.get(args["timeout_state"], "CRITICAL")
        exitnagios(args["timeout_state"], timeout_prefix + " - Plugin timed out after " + str(args["timeout_interval"]) + " seconds\n")
    except OSError as exc:
        exitnagios(STATE_UNKNOWN, "UNKNOWN - Could not execute command: " + str(exc) + "\n")

    if stderr_lines:
        for line in stderr_lines:
            print(line, file=sys.stderr)

    # Return UNKNOWN or worse if no output is returned
    if not stdout_lines:
        exitnagios(max_state_alt(result, STATE_UNKNOWN), "No data returned from command\n")

    output_lines = []
    for line in stdout_lines:
        if args["subst_text"] and 0 <= result <= 4 and result != args["state_map"][result]:
            old_text = STATE_TEXT[result]
            new_text = STATE_TEXT[args["state_map"][result]]
            line = re.sub(r"\b" + re.escape(old_text) + r"\b", new_text, line)
        infomsg(line)
        output_lines.append(line)

    final_output = "\n".join(output_lines)

    if 0 <= result <= 4:
        exitnagios(args["state_map"][result], final_output)
    else:
        exitnagios(result, final_output)


# -------------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(main())

# -------------------------------------------------------------------------------
