#!/usr/bin/env python3
"""grept — Linux terminal AI chatbot CLI for https://ok-yt82.onrender.com."""

import argparse
import itertools
import json
import os
import select
import stat
import sys
import threading
import urllib.error
import urllib.request

try:
    import readline  # noqa: F401
except ImportError:
    readline = None

VERSION = "1.0.0"
DEFAULT_API_URL = "https://ok-yt82.onrender.com"
DEFAULT_TIMEOUT = 90
MAX_MESSAGE_CHARS = 10000
MAX_HISTORY_ITEMS = 20
MAX_PAYLOAD_BYTES = 18 * 1024  # Stay under server.js 20kb express.json limit


class GreptError(Exception):
    """Raised when the grept backend returns an error or cannot be reached."""


def _supports_color(stream):
    return hasattr(stream, "isatty") and stream.isatty() and os.environ.get("NO_COLOR") is None


def _style(text, code, stream):
    if not _supports_color(stream):
        return text
    return f"\033[{code}m{text}\033[0m"


def build_payload(message, history, max_items=MAX_HISTORY_ITEMS, max_bytes=MAX_PAYLOAD_BYTES):
    """Validate message and trim history so request stays within backend limits."""
    clean_message = (message or "").strip()
    if not clean_message:
        raise ValueError("Message cannot be empty.")

    if len(clean_message) > MAX_MESSAGE_CHARS:
        clean_message = clean_message[:MAX_MESSAGE_CHARS]

    trimmed_history = [
        {"role": item["role"], "content": item["content"]}
        for item in (history or [])
        if isinstance(item, dict)
        and item.get("role") in ("user", "assistant")
        and isinstance(item.get("content"), str)
    ][-max_items:]

    while True:
        raw = json.dumps({"message": clean_message, "history": trimmed_history}).encode("utf-8")
        if len(raw) <= max_bytes or not trimmed_history:
            return raw
        # Drop oldest pair first to preserve conversation pairing when possible
        drop_count = 2 if len(trimmed_history) >= 2 else 1
        trimmed_history = trimmed_history[drop_count:]


def send_chat(base_url, message, history=None, timeout=DEFAULT_TIMEOUT, opener=None):
    """Send a chat prompt and history to POST /api/chat and return (reply, model)."""
    payload = build_payload(message, history or [])
    endpoint = f"{base_url.rstrip('/')}/api/chat"
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": f"grept-cli/{VERSION}",
        },
        method="POST",
    )

    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        err_msg = f"HTTP {exc.code}"
        try:
            err_body = exc.read().decode("utf-8", errors="replace")
            parsed = json.loads(err_body)
            if isinstance(parsed, dict) and parsed.get("error"):
                err_msg = parsed["error"]
        except Exception:
            pass
        raise GreptError(err_msg) from exc
    except urllib.error.URLError as exc:
        raise GreptError(f"Connection failed: {exc.reason}") from exc
    except TimeoutError as exc:
        raise GreptError("Request timed out waiting for server.") from exc

    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise GreptError("Invalid JSON response from server.") from exc

    if not isinstance(data, dict) or "reply" not in data:
        raise GreptError(data.get("error", "Unexpected server response.") if isinstance(data, dict) else "Unexpected server response.")

    return data["reply"], data.get("model", "")


class Spinner:
    """Lightweight non-blocking terminal spinner shown while waiting on Render."""

    def __init__(self, label="Thinking...", stream=None):
        self.label = label
        self.stream = stream or sys.stderr
        self._stop = threading.Event()
        self._thread = None

    def __enter__(self):
        if _supports_color(self.stream):
            self._thread = threading.Thread(target=self._spin, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self.stream.write("\r\033[K")
            self.stream.flush()

    def _spin(self):
        frames = itertools.cycle(["|", "/", "-", "\\"])
        for frame in frames:
            if self._stop.is_set():
                break
            self.stream.write(f"\r{self.label} {frame}")
            self.stream.flush()
            self._stop.wait(0.12)


def print_help(out=None):
    out = out or sys.stdout
    out.write(
        "Built-in commands:\n"
        "  /help     Show this help message\n"
        "  /clear    Clear conversation history\n"
        "  /history  Show number of messages in current session history\n"
        "  /exit     Quit grept (also /quit or Ctrl+D)\n"
    )


def run_repl(base_url, timeout=DEFAULT_TIMEOUT, input_fn=None, out=None, err=None, opener=None):
    """Run interactive terminal chat loop using --ls> (user) and --s> (AI) prompts."""
    out = out or sys.stdout
    err = err or sys.stderr
    read_input = input_fn or input
    history = []

    out.write(f"{_style(f'grept v{VERSION}', '1;36', out)} — connected to {base_url}\n")
    out.write("Type /help for commands, /clear to reset chat, or /exit to quit.\n\n")
    out.flush()

    user_prefix = _style("--ls>", "1;34", out) + " "
    ai_prefix = _style("--s>", "1;32", out) + "  "

    while True:
        try:
            raw_line = read_input(user_prefix)
        except EOFError:
            out.write("\n")
            break
        except KeyboardInterrupt:
            out.write("\n")
            continue

        prompt = raw_line.strip()
        if not prompt:
            continue

        lowered = prompt.lower()
        if lowered in ("/exit", "/quit"):
            break
        if lowered == "/help":
            print_help(out)
            out.write("\n")
            continue
        if lowered == "/clear":
            history.clear()
            out.write("[history cleared]\n\n")
            continue
        if lowered == "/history":
            out.write(f"[{len(history)} messages in history (max {MAX_HISTORY_ITEMS})]\n\n")
            continue

        if len(prompt) > MAX_MESSAGE_CHARS:
            err.write(f"Warning: prompt truncated to {MAX_MESSAGE_CHARS} characters.\n")

        try:
            with Spinner(f"{ai_prefix}Thinking...", stream=err):
                reply, _ = send_chat(base_url, prompt, history=history, timeout=timeout, opener=opener)
        except GreptError as exc:
            err.write(f"{_style('Error:', '1;31', err)} {exc}\n\n")
            continue

        out.write(f"{ai_prefix}{reply}\n\n")
        out.flush()

        history.extend([
            {"role": "user", "content": prompt[:MAX_MESSAGE_CHARS]},
            {"role": "assistant", "content": reply},
        ])
        if len(history) > MAX_HISTORY_ITEMS:
            history = history[-MAX_HISTORY_ITEMS:]

    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="grept",
        description="Linux terminal AI chatbot powered by your Render Groq backend.",
        epilog=(
            "Examples:\n"
            '  grept                                  Start interactive chat (--ls> / --s>)\n'
            '  grept "explain linux yum"              Ask a one-shot question\n'
            '  cat error.log | grept "summarize"      Pipe terminal output as context'
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("prompt", nargs="*", help="Optional one-shot prompt (opens interactive chat if omitted)")
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read additional context from stdin even when a prompt argument is provided",
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("GREPT_API_URL", DEFAULT_API_URL),
        help=f"Backend base URL (default: {DEFAULT_API_URL} or $GREPT_API_URL)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=int(os.environ.get("GREPT_TIMEOUT", DEFAULT_TIMEOUT)),
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT} or $GREPT_TIMEOUT)",
    )
    parser.add_argument("--version", action="version", version=f"grept {VERSION}")
    return parser


def _read_piped_stdin(stdin, has_prompt, force_stdin=False):
    """Read stdin for piped input without hanging on idle non-TTY runners."""
    if not hasattr(stdin, "isatty") or stdin.isatty():
        return ""

    if not has_prompt or force_stdin:
        return stdin.read().strip()

    # When a prompt argument is already provided, only read stdin if it is
    # a regular redirected file or a POSIX pipe that already has data/EOF ready.
    try:
        fd = stdin.fileno()
        mode = os.fstat(fd).st_mode
        if stat.S_ISREG(mode):
            return stdin.read().strip()
        if os.name == "posix":
            ready, _, _ = select.select([fd], [], [], 0.05)
            if ready:
                return stdin.read().strip()
            return ""
    except (AttributeError, OSError, ValueError):
        # Fallback for in-memory StringIO / test streams
        return stdin.read().strip()

    return ""


def main(argv=None, stdin=None, stdout=None, stderr=None, opener=None):
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr

    parser = build_parser()
    args = parser.parse_args(argv)

    arg_prompt = " ".join(args.prompt).strip()
    piped_text = _read_piped_stdin(stdin, has_prompt=bool(arg_prompt), force_stdin=args.stdin)

    if arg_prompt or piped_text:
        if arg_prompt and piped_text:
            combined = f"{arg_prompt}\n\n{piped_text}"
        else:
            combined = arg_prompt or piped_text

        if len(combined) > MAX_MESSAGE_CHARS:
            stderr.write(f"Warning: input exceeded {MAX_MESSAGE_CHARS} characters and was truncated.\n")

        try:
            with Spinner("Thinking...", stream=stderr):
                reply, _ = send_chat(args.url, combined, history=[], timeout=args.timeout, opener=opener)
        except GreptError as exc:
            stderr.write(f"Error: {exc}\n")
            return 1

        stdout.write(f"{reply}\n")
        stdout.flush()
        return 0

    return run_repl(args.url, timeout=args.timeout, out=stdout, err=stderr, opener=opener)


if __name__ == "__main__":
    sys.exit(main())
