from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    # Imported only for static type checkers to avoid circular imports with lexer.py
    from src.lexer import Position, Token


@dataclass
class ASTNode:
    """Base class for all AST nodes, storing source spans for error reporting."""

    pos_start: Position | None = None
    pos_end: Position | None = None


@dataclass
class ProgramNode(ASTNode):
    """Root node holding all top-level statements in an OCR program."""

    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class LiteralNode(ASTNode):
    """Represents a constant literal (int, float, string, or boolean)."""

    value: object = None
    token_type: str = ""


@dataclass
class VarAccessNode(ASTNode):
    """Represents reading a variable or identifier by name."""

    name: str = ""


@dataclass
class MemberAccessNode(ASTNode):
    """Represents dotted member access, such as obj.prop or vowels.length."""

    target: ASTNode | None = None
    member: str = ""


@dataclass
class UnaryOpNode(ASTNode):
    """Represents a prefix unary operation (e.g. -x or NOT flag)."""

    op_token: Token | None = None
    operand: ASTNode | None = None


@dataclass
class BinaryOpNode(ASTNode):
    """Represents a binary operation (arithmetic, comparison, or boolean logic)."""

    left: ASTNode | None = None
    op_token: Token | None = None
    right: ASTNode | None = None


@dataclass
class AssignNode(ASTNode):
    """Represents assigning an expression to a variable or member target."""

    target: ASTNode | None = None
    value: ASTNode | None = None


@dataclass
class PrintNode(ASTNode):
    """Represents a print statement with one or more argument expressions."""

    args: list[ASTNode] = field(default_factory=list)


@dataclass
class IfBranch:
    """Single condition/body pair inside an IF or ELSEIF chain."""

    condition: ASTNode | None = None
    body: list[ASTNode] = field(default_factory=list)
    pos_start: Position | None = None
    pos_end: Position | None = None


@dataclass
class IfNode(ASTNode):
    """Represents a full IF / ELSEIF / ELSE / ENDIF conditional construct."""

    branches: list[IfBranch] = field(default_factory=list)
    else_body: list[ASTNode] | None = None


@dataclass
class WhileNode(ASTNode):
    """Represents a WHILE ... ENDWHILE loop."""

    condition: ASTNode | None = None
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ForNode(ASTNode):
    """Represents a FOR var = start TO end [STEP step] ... NEXT loop."""

    var_name: str = ""
    start_expr: ASTNode | None = None
    end_expr: ASTNode | None = None
    step_expr: ASTNode | None = None
    body: list[ASTNode] = field(default_factory=list)
