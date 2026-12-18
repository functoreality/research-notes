"""用 python3 test_check_note.py 测试 Python 命令行入口，无需笔记仓库。"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECK = Path(__file__).resolve().with_name("check_note.py")
NOTE = "* 示例\n\t> created on 2026-12-18 by test"


def configured_source(enabled):
    """在临时副本中按调用行的关键词切换规则，不依赖维护者当前启用的组合。"""
    lines = CHECK.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.rstrip().endswith("# 可选"):
            code = line.lstrip()
            indent = line[:len(line) - len(code)]
            if code.startswith("#"):
                code = code[1:].lstrip()
            active = any(key in code for key in enabled)
            lines[i] = indent + ("" if active else "# ") + code
    return "\n".join(lines) + "\n"


class CheckNoteTest(unittest.TestCase):
    def run_note(self, note, status=0, enabled=()):
        with tempfile.TemporaryDirectory(prefix="notes ") as tmp:
            script = CHECK
            if enabled is not None:
                script = Path(tmp) / CHECK.name
                script.write_text(configured_source(enabled), encoding="utf-8")
            path = Path(tmp) / "中文 草稿.md"
            if note is not None:
                path.write_bytes(note if isinstance(note, bytes) else note.encode())
            result = subprocess.run([sys.executable, "-X", "utf8", str(script), str(path)],
                                    cwd=tmp,
                                    env=dict(os.environ, LC_ALL="C"),
                                    capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_actual_script(self):
        # 直接调用维护者手中的原文件，样例在所有可选检查下都应通过。
        note = NOTE.replace("示例", "2612.12345 示例") + "\n\t> 原文"
        self.assertIn("WARN=0 FAIL=0", self.run_note(note, enabled=None))
        self.assertIn("粗体/斜体标记 L4", self.run_note(note + "\n\t* **违规**", 1, enabled=None))

    def test_options_disabled(self):
        note = NOTE + "\n\t* 本文作者认为，这本质上是描述。"
        out = self.run_note(note)
        self.assertIn("WARN=0 FAIL=0", out)
        for text in ("[PASS]", "英文半角标点", "描述句式替代"):
            self.assertNotIn(text, out)

    def test_clean(self):
        out = self.run_note(NOTE + "\n\t* — 单破折号\n\t> **引文**——作者\n")
        self.assertIn("WARN=0 FAIL=0", out)

    def test_format_errors(self):
        out = self.run_note(NOTE + "\n\t* **粗体**——\n  * 空格\n\n> 引文\n* a__b", 1)
        for label in ("粗体/斜体标记 L3", "中文破折号（——） L3", "行格式 L4",
                      "行格式 L5", "粗体/斜体标记 L7", "FAIL=5"):
            self.assertIn(label, out)

    def test_metadata(self):
        self.assertIn("created-on行", self.run_note("* 示例", 1))
        method = NOTE.replace("示例", "ABC-123")
        self.assertIn("方法全称行", self.run_note(method, 1))
        self.run_note(method + "\n\t* 方法全称：A B C")
        self.run_note(method + "\n* DEF")
        self.run_note("", 1)

    def test_warnings(self):
        out = self.run_note(NOTE + "\n\t* 摘要\n\t* 关键设计：有趣的是")
        self.assertIn("WARN=3 FAIL=0", out)

    def test_lengths_and_original_line_numbers(self):
        lines = ["* " + "汉" * 98, NOTE.split("\n")[1], "\t* " + "汉" * 98,
                 "\t> " + "文" * 117, "* " + "字" * 119, "> " + "文" * 99]
        out = self.run_note("\r\n".join(lines) + "\r\n")
        for label in ("LONG 101c L3", "LONG 120c L4", "VLONG 121c L5",
                      "LONG 101c L6", "WARN=4 FAIL=0"):
            self.assertIn(label, out)
        self.assertIn("VLONG 121c L1", self.run_note("* " + "汉" * 119 + "\n" + NOTE))

    def test_input_errors(self):
        for note in (None, b"\xff"):
            self.assertIn("无法读取", self.run_note(note, 2))

    def test_arxiv_title(self):
        for note, expected in [(NOTE, 1), ("", 1), (NOTE.replace("示例", "2612.12345 示例"), 0)]:
            out = self.run_note(note, expected, enabled=("check_arxiv_title",))
            self.assertEqual("[FAIL] 首行格式" in out, expected == 1)

    def test_prose_rules_are_independent(self):
        text = "本文作者认为，这本质上是描述。"
        note = NOTE.replace("示例", text) + "\n\t> " + text + "\n\t* " + text
        for label in ("第三人称归因", "第三人称主语", "元概括句式"):
            out = self.run_note(note, enabled=(label,))
            self.assertIn(f"[WARN] {label} L4", out)
            self.assertIn("WARN=1 FAIL=0", out)

    def test_quotes(self):
        out = self.run_note(NOTE, enabled=("check_quote_count",))
        self.assertIn("[WARN] 引文数量(0)", out)
        out = self.run_note(NOTE + "\n> 原文\n\t> 译文", enabled=("check_quote_count", "[PASS]"))
        self.assertIn("[PASS] 引文数量(2)", out)
        self.assertNotIn("应匹配", out)

    def test_hints_do_not_change_counts(self):
        for label in ("[PASS]", "描述句式替代", "英文半角标点"):
            out = self.run_note(NOTE, enabled=(label,))
            self.assertIn(label, out)
            self.assertIn("WARN=0 FAIL=0", out)


if __name__ == "__main__":
    unittest.main()
