from __future__ import annotations

import sys

import pytest

from src import cli, lexer
from src.ast_nodes import (
    AssignNode,
    BinaryOpNode,
    ForNode,
    IfNode,
    LiteralNode,
    MemberAccessNode,
    PrintNode,
    ProgramNode,
    UnaryOpNode,
    VarAccessNode,
    WhileNode,
)
from src.parser import Parser


def _parse_source(source: str):
    tokens, lex_err = lexer.run("test.ocr", source)
    assert lex_err is None, f"Unexpected lexer error: {lex_err}"
    assert tokens is not None
    return Parser(tokens).parse()


def test_assignment_and_print_ast():
    program, err = _parse_source('x = 10\nprint(x)\n')
    assert err is None
    assert isinstance(program, ProgramNode)
    assert len(program.statements) == 2

    assign = program.statements[0]
    assert isinstance(assign, AssignNode)
    assert isinstance(assign.target, VarAccessNode)
    assert assign.target.name == "x"
    assert isinstance(assign.value, LiteralNode)
    assert assign.value.value == 10

    printed = program.statements[1]
    assert isinstance(printed, PrintNode)
    assert len(printed.args) == 1
    assert isinstance(printed.args[0], VarAccessNode)


def test_arithmetic_precedence_and_div_mod():
    program, err = _parse_source("result = 5 + 10 * 2 - 8 DIV 3 + 7 MOD 4\n")
    assert err is None
    assert program is not None

    assign = program.statements[0]
    assert isinstance(assign, AssignNode)
    assert isinstance(assign.value, BinaryOpNode)

    # Confirm 10 * 2 binds tighter than 5 + ...
    expr_src = "x = 5 + 10 * 2\n"
    prog2, err2 = _parse_source(expr_src)
    assert err2 is None
    assert prog2 is not None
    root = prog2.statements[0].value
    assert isinstance(root, BinaryOpNode)
    assert root.op_token is not None and root.op_token.type == lexer.TT_PLUS
    assert isinstance(root.right, BinaryOpNode)
    assert root.right.op_token is not None and root.right.op_token.type == lexer.TT_MUL


def test_power_is_right_associative_and_unary_works():
    program, err = _parse_source("x = -2 ^ 3 ^ 2\n")
    assert err is None
    assert program is not None
    root = program.statements[0].value
    assert isinstance(root, UnaryOpNode)
    assert root.op_token is not None and root.op_token.type == lexer.TT_MINUS
    assert isinstance(root.operand, BinaryOpNode)
    assert root.operand.op_token is not None and root.operand.op_token.type == lexer.TT_POW
    assert isinstance(root.operand.right, BinaryOpNode)


def test_member_access_assignment():
    program, err = _parse_source("player.score = 42\n")
    assert err is None
    assert program is not None
    stmt = program.statements[0]
    assert isinstance(stmt, AssignNode)
    assert isinstance(stmt.target, MemberAccessNode)
    assert stmt.target.member == "score"


def test_if_elseif_else_and_loops():
    src = """
    IF score >= 80 THEN
        grade = "A"
    ELSEIF score >= 60 THEN
        grade = "B"
    ELSE
        grade = "C"
    ENDIF

    WHILE count < 3
        count = count + 1
    ENDWHILE

    FOR i = 0 TO 4 STEP 2
        total = total + i
    NEXT
    """
    program, err = _parse_source(src)
    assert err is None
    assert program is not None
    assert isinstance(program.statements[0], IfNode)
    assert len(program.statements[0].branches) == 2
    assert program.statements[0].else_body is not None
    assert isinstance(program.statements[1], WhileNode)
    assert isinstance(program.statements[2], ForNode)


def test_mismatched_and_unclosed_block_terminators():
    bad_close, err1 = _parse_source("IF x > 0\n  y = 1\nNEXT\n")
    assert bad_close is None
    assert err1 is not None
    assert "endif" in err1.details.lower()

    unclosed, err2 = _parse_source("WHILE x > 0\n  x = x - 1\n")
    assert unclosed is None
    assert err2 is not None
    assert "endwhile" in err2.details.lower()


def test_cli_returns_nonzero_on_parse_error(tmp_path, monkeypatch, capsys):
    ocr_file = tmp_path / "bad.ocr"
    ocr_file.write_text("IF x > 0\n  y = 1\n", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["ocr_compiler", str(ocr_file)])
    exit_code = cli.main()
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Syntax Error" in captured.err


def test_xor_operator():
    program, err = _parse_source("flag = a XOR b\n")
    assert err is None
    assert program is not None
    stmt = program.statements[0]
    assert isinstance(stmt, AssignNode)
    assert isinstance(stmt.value, BinaryOpNode)
    assert stmt.value.op_token is not None
    assert str(stmt.value.op_token.value).lower() == "xor"


@pytest.mark.xfail(reason="Deferred to Sprint 4: OOP CLASS blocks")
def test_class_block_deferred_to_sprint_4():
    program, err = _parse_source("CLASS Player\nENDCLASS\n")
    assert err is None
    assert program is not None
