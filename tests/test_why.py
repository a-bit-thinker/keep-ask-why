"""Run from the repository root with python3 -m unittest discover -s tests."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import why

ROOT = Path(__file__).resolve().parents[1]


def empty(seed="What do ants know about the path home?"):
    return {"format": why.FORMAT, "seed": seed, "turns": []}


class NotebookTests(unittest.TestCase):
    def test_website_has_the_same_notebooks(self):
        from tools.embed_examples import embedded_page
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(embedded_page(page), page)

    def test_examples(self):
        files = list((ROOT / "questions").glob("*.json"))
        self.assertGreaterEqual(len(files), 4)
        for path in files:
            with self.subTest(path=path):
                self.assertEqual(why.read(path), json.loads(path.read_text(encoding="utf-8")))
        w = why.read(ROOT / "questions/window.json")
        self.assertEqual([r["parent"] for r in w["turns"]], [None, 1, 1])

    def test_follow_is_not_destructive(self):
        initial = why.add_turn(empty())
        two = why.add_turn(initial, 1, "support", "One ant found its way.")
        three = why.add_turn(two, 1, "surprise", "No ants came back.")
        self.assertEqual([len(b["turns"]) for b in (initial, two, three)], [1, 2, 3])
        self.assertEqual(three["turns"][2]["parent"], 1)
        self.assertIn("No ants came back", why.listing(three))
        self.assertNotIn("One ant found its way", why.listing(three, only_last=True))

    def test_unicode_and_round_trip(self):
        for seed in ("为什么海水看起来是蓝色的？", "Pourquoi la neige est-elle blanche ?", "☀"):
            with tempfile.TemporaryDirectory() as tmp:
                book = why.add_turn(empty(seed))
                dest = Path(tmp) / "curiosity.json"
                why.save(book, dest)
                self.assertEqual(why.read(dest), book)
                with self.assertRaises(FileExistsError):
                    why.save(why.add_turn(empty("Another thing")), dest)
                self.assertEqual(why.read(dest), book)

    def test_missing_parent_or_cycle(self):
        b = why.add_turn(empty())
        for parent in (0, 2, -1, True, 1.0, None):
            with self.subTest(parent=parent), self.assertRaises(ValueError):
                why.add_turn(b, parent, "compare", "an observation")
        branch = why.add_turn(b, 1, "unclear", "Two possible routes.")
        branch["turns"][1]["parent"] = 2
        with self.assertRaises(ValueError):
            why.validate(branch)

    def test_rejects_bad_notebooks(self):
        for invalid in (None, [], 42, {"turns": []}, empty(), {**empty(), "format": 2}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                why.validate(invalid)
        for bad in ("", " ", "\n", "x" * 1201, "hello\0world"):
            with self.subTest(bad=bad[:10]), self.assertRaises(ValueError):
                why.add_turn(empty(bad))
        with tempfile.TemporaryDirectory() as tmp:
            filename = Path(tmp) / "big.json"
            filename.write_bytes(b"x" * (why.MAX_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "over"):
                why.read(filename)

    def test_response_has_all_seven_directions(self):
        qs = why.offline(why.context_for(empty()))
        self.assertEqual(list(why.questions_only(qs)), list(why.LENSES))
        for bad in (None, "a statement.", "?", "a" * 421 + "?", qs["rival"], []):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                why.questions_only({**qs, "compare": bad})
        for invalid in ({}, {**qs, "solution": "an answer"}):
            with self.assertRaises(ValueError):
                why.questions_only(invalid)

    @patch("why.subprocess.run")
    def test_no_process_by_default(self, run):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(why.main(["ask", "How does a kite stay up?"]), 0)
        run.assert_not_called()
        self.assertEqual(out.getvalue().count("\n"), 7)
        self.assertTrue(all(q.endswith("?") for q in out.getvalue().splitlines()))

    def test_cli_stdin_and_branch(self):
        def cli(*args, data=None):
            return subprocess.run([sys.executable, str(ROOT / "why.py"), *args],
                                  text=True, capture_output=True, input=data)
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (str(Path(tmp) / f"{name}.json") for name in "ab")
            self.assertEqual(cli("ask", "-", "-o", a, data="What is a tune?").returncode, 0)
            follow = cli("follow", a, "open", "--note", "-", "-o", b, data="A rhythm.")
            self.assertEqual(follow.returncode, 0, follow.stderr)
            self.assertIn("A rhythm.", cli("read", b).stdout)
            self.assertEqual(cli("check", a, b).returncode, 0)
            self.assertEqual(cli("ask", "Replace?", "-o", a).returncode, 2)
            self.assertEqual(cli("ask", "Replace?", "--model", "example").returncode, 2)

    def test_model_context_and_no_unrelated_branches(self):
        b = why.add_turn(empty())
        b = why.add_turn(b, 1, "rival", "DO_NOT_INCLUDE_SIBLING")
        context = why.context_for(b, "clarify", 1, "New clue")
        def fake(args, *, cwd, input, **opts):
            self.assertIn("--ephemeral", args)
            self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
            self.assertEqual(args[args.index("--model") + 1], "example")
            self.assertIn('model_reasoning_effort="high"', args)
            self.assertNotIn(b"DO_NOT_INCLUDE_SIBLING", input)
            self.assertIn(b"New clue", input)
            self.assertNotIn("New clue", str(args))
            schema = json.loads(Path(args[args.index("--output-schema") + 1]).read_text())
            self.assertEqual(list(why.LENSES), schema["required"])
            reply = Path(args[args.index("--output-last-message") + 1])
            self.assertEqual(Path(cwd), reply.parent)
            reply.write_text(json.dumps(why.offline(context)))
            return subprocess.CompletedProcess(args, 0)
        with patch("why.subprocess.run", side_effect=fake) as run:
            self.assertEqual(why.codex(context, "example", "high"), why.offline(context))
            run.assert_called_once()

    def test_codex_failure_is_not_reported_as_offline_success(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired(["codex"], 300)):
            with patch("why.subprocess.run", side_effect=error), self.assertRaises(ValueError):
                why.codex(why.context_for(empty()))
        with patch("why.subprocess.run", return_value=subprocess.CompletedProcess([], 2)), self.assertRaises(ValueError):
            why.codex(why.context_for(empty()))


if __name__ == "__main__":
    unittest.main()
