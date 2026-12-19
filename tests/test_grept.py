import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cli"))
import grept  # noqa: E402


class FakeResponse:
    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


class FakeTTYStringIO(io.StringIO):
    def isatty(self):
        return True


class GreptCliTests(unittest.TestCase):
    def test_build_payload_caps_history_and_bytes(self):
        history = [
            {"role": "user" if i % 2 == 0 else "assistant", "content": "x" * 1500}
            for i in range(24)
        ]
        raw = grept.build_payload("hello", history)
        self.assertLessEqual(len(raw), grept.MAX_PAYLOAD_BYTES)
        parsed = json.loads(raw.decode("utf-8"))
        self.assertEqual(parsed["message"], "hello")
        self.assertLessEqual(len(parsed["history"]), grept.MAX_HISTORY_ITEMS)

    def test_send_chat_posts_expected_json(self):
        captured = {}

        def fake_opener(req, timeout=0):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["body"] = json.loads(req.data.decode("utf-8"))
            captured["timeout"] = timeout
            return FakeResponse({"success": True, "reply": "Hi there!", "model": "llama-3.3-70b-versatile"})

        reply, model = grept.send_chat(
            "https://ok-yt82.onrender.com/",
            "Hello AI",
            history=[{"role": "user", "content": "prev"}],
            timeout=45,
            opener=fake_opener,
        )

        self.assertEqual(reply, "Hi there!")
        self.assertEqual(model, "llama-3.3-70b-versatile")
        self.assertEqual(captured["url"], "https://ok-yt82.onrender.com/api/chat")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["timeout"], 45)
        self.assertEqual(captured["body"]["message"], "Hello AI")
        self.assertEqual(captured["body"]["history"], [{"role": "user", "content": "prev"}])

    def test_send_chat_parses_http_error_json(self):
        def failing_opener(req, timeout=0):
            raise urllib.error.HTTPError(
                req.full_url,
                429,
                "Too Many Requests",
                hdrs={},
                fp=io.BytesIO(json.dumps({"error": "Too many requests. Try again later."}).encode("utf-8")),
            )

        with self.assertRaises(grept.GreptError) as ctx:
            grept.send_chat("https://ok-yt82.onrender.com", "hi", opener=failing_opener)
        self.assertIn("Too many requests", str(ctx.exception))

    def test_one_shot_with_piped_stdin(self):
        captured = {}

        def fake_opener(req, timeout=0):
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return FakeResponse({"reply": "Disk looks fine."})

        stdin = io.StringIO("/dev/sda1 40% used\n")
        stdout = io.StringIO()
        stderr = io.StringIO()

        code = grept.main(
            ["check", "disk"],
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
            opener=fake_opener,
        )

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), "Disk looks fine.\n")
        self.assertEqual(captured["body"]["message"], "check disk\n\n/dev/sda1 40% used")

    def test_repl_prompts_use_ls_and_s_and_keep_history(self):
        seen_histories = []

        def fake_opener(req, timeout=0):
            body = json.loads(req.data.decode("utf-8"))
            seen_histories.append(body["history"])
            return FakeResponse({"reply": f"ans:{body['message']}"})

        inputs = iter(["first", "second", "/clear", "third", "/exit"])
        prompts_seen = []

        def fake_input(prompt):
            prompts_seen.append(prompt)
            return next(inputs)

        out = io.StringIO()
        err = io.StringIO()
        code = grept.run_repl(
            "https://ok-yt82.onrender.com",
            input_fn=fake_input,
            out=out,
            err=err,
            opener=fake_opener,
        )

        self.assertEqual(code, 0)
        self.assertTrue(all(p == "--ls> " for p in prompts_seen))
        output_text = out.getvalue()
        self.assertIn("--s>  ans:first", output_text)
        self.assertIn("[history cleared]", output_text)
        self.assertEqual(seen_histories[0], [])
        self.assertEqual(
            seen_histories[1],
            [{"role": "user", "content": "first"}, {"role": "assistant", "content": "ans:first"}],
        )
        self.assertEqual(seen_histories[2], [])

    def test_repl_enters_when_no_args_and_tty_stdin(self):
        # Just verify main routes to REPL when stdin is a TTY and prompt is empty
        stdin = FakeTTYStringIO("")
        stdout = io.StringIO()
        stderr = io.StringIO()
        # Patch input via builtins temporarily
        orig_input = __builtins__["input"] if isinstance(__builtins__, dict) else __builtins__.input
        try:
            if isinstance(__builtins__, dict):
                __builtins__["input"] = lambda _: "/exit"
            else:
                __builtins__.input = lambda _: "/exit"
            code = grept.main([], stdin=stdin, stdout=stdout, stderr=stderr)
        finally:
            if isinstance(__builtins__, dict):
                __builtins__["input"] = orig_input
            else:
                __builtins__.input = orig_input

        self.assertEqual(code, 0)
        self.assertIn("grept v1.0.0", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
