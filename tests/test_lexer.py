from __future__ import annotations

from src import lexer

import pytest

import os
import subprocess
import sys
from pathlib import Path


def _token_pairs(text: str) -> list[tuple[str, object]]: # main function that tokenises the input code.
    """Run the lexer and return (type, value) pairs, failing fast on lexer errors."""
    tokens, error = lexer.run("test.ocr", text)
    assert error is None, f"Unexpected lexer error: {error.as_string()}"
    return[(t.type, t.value) for t in tokens]


def test_empty_input_emits_eof() -> None: #test running an empty file
    assert _token_pairs("") == [(lexer.TT_EOF, None)]


def test_numbers_and_member_access_dot() -> None: # test running numbers like int and float and other token types.
    assert _token_pairs("42 3.14 vowels.length") == [
        (lexer.TT_INT, 42),
        (lexer.TT_FLOAT, 3.14),
        (lexer.TT_IDENT, "vowels"),
        (lexer.TT_DOT, "."),
        (lexer.TT_IDENT, "length"),
        (lexer.TT_EOF, None),
    ]

def test_strings_escapes_and_booleans() -> None: # testing string escapes and assign token.
    assert _token_pairs('a = "hi\\nthere" b = \'ok\' flag = true') == [
        (lexer.TT_IDENT, "a"),
        (lexer.TT_ASSIGN, "="),
        (lexer.TT_STRING, "hi\nthere"),
        (lexer.TT_IDENT, "b"),
        (lexer.TT_ASSIGN, "="),
        (lexer.TT_STRING, "ok"),
        (lexer.TT_IDENT, "flag"),
        (lexer.TT_ASSIGN, "="),
        (lexer.TT_BOOL, True),
        (lexer.TT_EOF, None),
    ]


def test_keywords_and_case_normalised_operators() -> None: # testing keywords.
    code = "if x AND NOT y DIV 2 MOD 3 then\nendif"
    pairs = _token_pairs(code)
    assert (lexer.TT_KEYWORD, "if") in pairs
    assert (lexer.TT_KEYWORD, "AND") in pairs
    assert (lexer.TT_KEYWORD, "NOT") in pairs
    assert (lexer.TT_KEYWORD, "DIV") in pairs
    assert (lexer.TT_KEYWORD, "MOD") in pairs
    assert (lexer.TT_KEYWORD, "then") in pairs
    assert (lexer.TT_KEYWORD, "endif") in pairs
    assert pairs[-1] == (lexer.TT_EOF, None)


def test_comparison_and_arithmetic_operators() -> None:
    assert _token_pairs("== != <= >= < > + - * / ^") == [
        (lexer.TT_EQ, "=="),
        (lexer.TT_NEQ, "!="),
        (lexer.TT_LTE, "<="),
        (lexer.TT_GTE, ">="),
        (lexer.TT_LT, "<"),
        (lexer.TT_GT, ">"),
        (lexer.TT_PLUS, "+"),
        (lexer.TT_MINUS, "-"),
        (lexer.TT_MUL, "*"),
        (lexer.TT_DIV, "/"),
        (lexer.TT_POW, "^"),
        (lexer.TT_EOF, None),
    ]


def test_comments_and_newlines() -> None:
    code = "// comment line\nx = 1 // inline\ny = 2\n"
    assert _token_pairs(code) == [
        (lexer.TT_NEWLINE, None),
        (lexer.TT_IDENT, "x"),
        (lexer.TT_ASSIGN, "="),
        (lexer.TT_INT, 1),
        (lexer.TT_NEWLINE, None),
        (lexer.TT_IDENT, "y"),
        (lexer.TT_ASSIGN, "="),
        (lexer.TT_INT, 2),
        (lexer.TT_NEWLINE, None),
        (lexer.TT_EOF, None),
    ]


def test_line_and_column_tracking() -> None:
    tokens, error = lexer.run("prog.ocr", "x = 1\ny = 2")
    assert error is None
    y_tok = tokens[4]
    assert y_tok.type == lexer.TT_IDENT
    assert y_tok.value == "y"
    assert y_tok.pos_start.ln == 2
    assert y_tok.pos_start.col == 1


@pytest.mark.parametrize(
    ("source", "expected_type"),
    [
        ("@", lexer.IllegalCharError),
        ("!x", lexer.IllegalCharError),
        ('"unterminated', lexer.UnterminatedStringError),
        ('"bad escape\\', lexer.UnterminatedStringError),
    ],
)
def test_lexer_errors(source: str, expected_type: type[lexer.Error]) -> None: # testing the errors and corresponding error type
    tokens, error = lexer.run("bad.ocr", source)
    assert tokens == []
    assert isinstance(error, expected_type)


# testing binding of lexer.py into cli.py

def _run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cwd)
    return subprocess.run(
        [sys.executable, "-m", "src.cli", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_lexer_recognizes_oop_keywords() -> None:
    """Ensure class and visibility syntax is tokenized as OCR keywords."""
    tokens, error = lexer.run(
        "oop.ocr",
        "class Counter\n"
        "    private value = 0\n"
        "    public function getValue()\n"
        "        return value\n"
        "    endfunction\n"
        "endclass\n",
    )

    assert error is None
    keyword_values = [token.value for token in tokens if token.type == lexer.TT_KEYWORD]
    assert {"class", "private", "public", "function", "return", "endclass"} <= set(
        keyword_values
    )


def test_cli_reports_parse_error_to_stderr(tmp_path: Path) -> None:
    """Ensure syntax errors are reported cleanly instead of raising a traceback."""
    repo_root = Path(__file__).resolve().parent.parent
    invalid = tmp_path / "invalid.ocr"
    invalid.write_text("value =\n", encoding="utf-8")

    result = _run_cli([str(invalid)], repo_root)
    assert result.returncode == 1
    assert "Syntax Error:" in result.stderr
    assert "Traceback" not in result.stderr


def test_cli_reports_lexer_error_to_stderr(tmp_path: Path) -> None:
    """Ensure CLI exits non-zero and prints lexer errors to stderr."""
    repo_root = Path(__file__).resolve().parent.parent
    bad = tmp_path / "bad.ocr"
    bad.write_text('msg = "unterminated\n', encoding="utf-8")

    result = _run_cli([str(bad)], repo_root)
    assert result.returncode != 0
    assert "Unterminated String" in result.stderr
