"""Transparent newline-delimited ACP proxy; retain metadata only."""
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from datetime import datetime, timezone

METHODS = {"initialize", "session/new", "session/load", "session/prompt",
           "session/update", "session/cancel", "session/request_permission",
           "fs/read_text_file", "fs/write_text_file", "terminal/create",
           "terminal/output", "terminal/wait_for_exit", "terminal/kill", "terminal/release"}
UPDATES = {"agent_message_chunk", "agent_thought_chunk", "tool_call", "tool_call_update",
           "plan", "user_message_chunk", "available_commands_update", "current_mode_update",
           "config_option_update"}
def classify_error(error):
    # Never persist raw provider messages, tool arguments or credentials.
    message = str(error.get("message", "")) + " " + str(error.get("data", ""))
    patterns = {
        "rate_limit": r"rate.limit|too many requests|\b429\b",
        "authentication": r"unauthorized|invalid.api.key|\b401\b",
        "budget": r"insufficient.credit|payment.required|\b402\b",
        "context_limit": r"context.length|context.window|too many tokens",
        "timeout": r"timed.out|timeout",
        "provider": r"provider.error|upstream|\b502\b|\b503\b",
        "tool_protocol": r"tool.call|invalid.arguments|invalid.json",
        "cancelled": r"cancelled|canceled|aborted",
    }
    return next((name for name, pattern in patterns.items()
                 if re.search(pattern, message, re.I)), "unknown")

def metadata(line, direction):
    row = {"time": datetime.now(timezone.utc).isoformat(), "direction": direction, "bytes": len(line)}
    try:
        obj = json.loads(line)
        if not isinstance(obj, dict):
            return row
        method = obj.get("method")
        if isinstance(method, str):
            row["method"] = method if method in METHODS else "other"
        if isinstance(obj.get("id"), int):
            row["id"] = obj["id"]
        params = obj.get("params")
        update = params.get("update") if isinstance(params, dict) else None
        if isinstance(update, dict):
            kind = update.get("sessionUpdate")
            if isinstance(kind, str):
                row["update"] = kind if kind in UPDATES else "other"
            tool_kind = update.get("kind")
            if tool_kind in ("read", "edit", "delete", "move", "search", "execute", "think", "fetch", "switch_mode", "other"):
                row["tool_kind"] = tool_kind
            status = update.get("status")
            if status in ("pending", "in_progress", "completed", "failed"):
                row["status"] = status
        error = obj.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), int):
            row["error_code"] = error["code"]
            row["error_category"] = classify_error(error)
        result = obj.get("result")
        if isinstance(result, dict) and result.get("stopReason") in ("end_turn", "max_tokens", "max_turn_requests", "refusal", "cancelled"):
            row["stop_reason"] = result["stopReason"]
    except (ValueError, TypeError):
        row["unparsed"] = True
    return row

def main():
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    role = Path.cwd().name
    if not re.fullmatch(r"work-(coordinator|research-[12]|engineer-[1-4]|verifier-[12]|infrastructure)", role):
        role = "unknown"
    child = subprocess.Popen(["opencode", "acp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    lock = threading.Lock()
    with (dest / f"{role}-{os.getpid()}.jsonl").open("a", buffering=1) as log:
        def pump(source, target, direction):
            try:
                for line in iter(source.readline, b""):
                    with lock:
                        log.write(json.dumps(metadata(line, direction)) + "\n")
                    target.write(line)
                    target.flush()
            except (BrokenPipeError, OSError):
                pass
        def inbound():
            pump(sys.stdin.buffer, child.stdin, "to_agent")
            child.stdin.close()
        threading.Thread(target=inbound, daemon=True).start()
        pump(child.stdout, sys.stdout.buffer, "from_agent")
        return child.wait()
if __name__ == "__main__":
    sys.exit(main())
