from __future__ import annotations

from dataclasses import dataclass

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinaryOpNode,
    ForNode,
    IfBranch,
    IfNode,
    LiteralNode,
    MemberAccessNode,
    PrintNode,
    ProgramNode,
    UnaryOpNode,
    VarAccessNode,
    WhileNode,
)
from src.lexer import (
    TT_ASSIGN,
    TT_BOOL,
    TT_COLON,
    TT_COMMA,
    TT_DIV,
    TT_DOT,
    TT_EOF,
    TT_EQ,
    TT_FLOAT,
    TT_GT,
    TT_GTE,
    TT_IDENT,
    TT_INT,
    TT_KEYWORD,
    TT_LPAREN,
    TT_LT,
    TT_LTE,
    TT_MINUS,
    TT_MUL,
    TT_NEQ,
    TT_NEWLINE,
    TT_PLUS,
    TT_POW,
    TT_RPAREN,
    TT_STRING,
    Error,
    Position,
    Token,
)


class ParseError(Error):
    """Syntax error carrying start/end positions compatible with lexer errors."""

    def __init__(self, pos_start: Position, pos_end: Position, details: str) -> None:
        super().__init__(pos_start, pos_end, "Syntax Error", details)


@dataclass
class _ShuntingItem:
    """Internal stack entry used while converting infix expressions into an AST."""

    kind: str  # "operand" | "op" | "unary" | "lparen"
    token: Token
    node: ASTNode | None = None
    precedence: int = 0
    right_assoc: bool = False


class Parser:
    """Recursive-descent statement parser with Shunting Yard expression building."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.tok_idx = 0
        # Fallback EOF token guards empty token lists during direct unit tests
        self.current_tok: Token = tokens[0] if tokens else Token(TT_EOF)
        # Tracks open blocks (e.g. "if", "while", "for") and their start positions
        self.block_stack: list[tuple[str, Position | None]] = []

    def advance(self) -> Token:
        """Move to the next token in the stream and return it."""
        self.tok_idx += 1
        if self.tok_idx < len(self.tokens):
            self.current_tok = self.tokens[self.tok_idx]
        return self.current_tok

    def peek(self, offset: int = 1) -> Token:
        """Look ahead by `offset` tokens without consuming input."""
        idx = self.tok_idx + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _is_keyword(self, tok: Token, name: str) -> bool:
        """Case-insensitive keyword check to match lexer casing/normalisation."""
        return (
            tok.type == TT_KEYWORD
            and isinstance(tok.value, str)
            and tok.value.lower() == name.lower()
        )

    def _skip_newlines(self) -> None:
        """Consume blank lines and statement separators between blocks."""
        while self.current_tok.type == TT_NEWLINE:
            self.advance()

    def _expect_keyword(self, name: str) -> Token:
        """Consume a required keyword or raise a positioned ParseError."""
        tok = self.current_tok
        if not self._is_keyword(tok, name):
            raise ParseError(
                tok.pos_start,
                tok.pos_end,
                f"Expected '{name}' keyword, got {tok}",
            )
        self.advance()
        return tok

    def _expect_type(self, token_type: str, label: str | None = None) -> Token:
        """Consume a required token type or raise a positioned ParseError."""
        tok = self.current_tok
        if tok.type != token_type:
            expected = label or token_type
            raise ParseError(
                tok.pos_start,
                tok.pos_end,
                f"Expected {expected}, got {tok}",
            )
        self.advance()
        return tok

    def _expect_terminator(self, expected_closer: str) -> Token:
        """Verify block closure against block_stack, catching EOF and mismatches."""
        tok = self.current_tok
        if tok.type == TT_EOF:
            opener, open_pos = self.block_stack[-1] if self.block_stack else ("block", tok.pos_start)
            raise ParseError(
                open_pos,
                tok.pos_end,
                f"Unclosed '{opener}' block; expected '{expected_closer}' before end of file",
            )
        if not self._is_keyword(tok, expected_closer):
            opener, _ = self.block_stack[-1] if self.block_stack else ("block", tok.pos_start)
            raise ParseError(
                tok.pos_start,
                tok.pos_end,
                f"Mismatched block terminator for '{opener}': expected '{expected_closer}', got {tok}",
            )
        self.block_stack.pop()
        self.advance()
        return tok

    def parse(self) -> tuple[ProgramNode | None, Error | None]:
        """Parse the full token stream into a ProgramNode, returning (node, error)."""
        try:
            start_pos = self.current_tok.pos_start
            statements = self._parse_block(stop_keywords=set())
            self._expect_type(TT_EOF, "end of file")
            end_pos = self.current_tok.pos_end
            return ProgramNode(statements=statements, pos_start=start_pos, pos_end=end_pos), None
        except ParseError as err:
            # Fail fast so invalid syntax never reaches optimisation or codegen
            return None, err

    def _parse_block(self, stop_keywords: set[str]) -> list[ASTNode]:
        """Parse statements until EOF or a keyword in `stop_keywords`."""
        statements: list[ASTNode] = []
        while True:
            self._skip_newlines()
            tok = self.current_tok
            if tok.type == TT_EOF:
                break
            if tok.type == TT_KEYWORD and isinstance(tok.value, str) and tok.value.lower() in stop_keywords:
                break
            if (
                self.block_stack
                and tok.type == TT_KEYWORD
                and isinstance(tok.value, str)
                and tok.value.lower() in {"endif", "endwhile", "next"}
                and tok.value.lower() not in stop_keywords
            ):
                break
            statements.append(self._parse_statement())
        return statements

    def _parse_statement(self) -> ASTNode:
        """Dispatch a single statement, control-flow block, or expression."""
        tok = self.current_tok

        if self._is_keyword(tok, "if"):
            return self._parse_if()
        if self._is_keyword(tok, "while"):
            return self._parse_while()
        if self._is_keyword(tok, "for"):
            return self._parse_for()
        if self._is_keyword(tok, "print"):
            return self._parse_print()

        # Fast path for plain `name = expr` assignments using 1-token lookahead
        if tok.type == TT_IDENT and self.peek().type == TT_ASSIGN:
            return self._parse_assign()

        # Fallback handles dotted targets (e.g. obj.field = expr) and bare expressions
        expr = self._parse_expression()
        if self.current_tok.type == TT_ASSIGN:
            if not isinstance(expr, (VarAccessNode, MemberAccessNode)):
                raise ParseError(
                    self.current_tok.pos_start,
                    self.current_tok.pos_end,
                    "Invalid assignment target",
                )
            self.advance()
            value = self._parse_expression()
            return AssignNode(
                target=expr,
                value=value,
                pos_start=expr.pos_start,
                pos_end=value.pos_end,
            )
        return expr

    def _parse_assign(self) -> AssignNode:
        """Parse variable or member-access assignment statements."""
        ident_tok = self._expect_type(TT_IDENT, "identifier")
        target: ASTNode = VarAccessNode(
            name=str(ident_tok.value),
            pos_start=ident_tok.pos_start,
            pos_end=ident_tok.pos_end,
        )
        # Chain any `.member` segments on the left-hand side
        while self.current_tok.type == TT_DOT:
            self.advance()
            member_tok = self._expect_type(TT_IDENT, "member name")
            target = MemberAccessNode(
                target=target,
                member=str(member_tok.value),
                pos_start=target.pos_start,
                pos_end=member_tok.pos_end,
            )
        self._expect_type(TT_ASSIGN, "'='")
        value = self._parse_expression()
        return AssignNode(
            target=target,
            value=value,
            pos_start=ident_tok.pos_start,
            pos_end=value.pos_end,
        )

    def _parse_print(self) -> PrintNode:
        """Parse both parenthesised `print(a, b)` and unparenthesised `print a`."""
        kw_tok = self._expect_keyword("print")
        args: list[ASTNode] = []
        if self.current_tok.type == TT_LPAREN:
            self.advance()
            if self.current_tok.type != TT_RPAREN:
                args.append(self._parse_expression())
                while self.current_tok.type == TT_COMMA:
                    self.advance()
                    args.append(self._parse_expression())
            end_tok = self._expect_type(TT_RPAREN, "')'")
            end_pos = end_tok.pos_end
        else:
            expr = self._parse_expression()
            args.append(expr)
            end_pos = expr.pos_end
        return PrintNode(args=args, pos_start=kw_tok.pos_start, pos_end=end_pos)

    def _parse_if(self) -> IfNode:
        """Parse IF / ELSEIF / ELSE / ENDIF blocks and validate terminator matching."""
        if_tok = self._expect_keyword("if")
        self.block_stack.append(("if", if_tok.pos_start))

        cond = self._parse_expression()
        if self._is_keyword(self.current_tok, "then"):
            self.advance()
        body = self._parse_block({"elseif", "else", "endif"})
        branches = [IfBranch(condition=cond, body=body, pos_start=if_tok.pos_start)]

        # Collect zero or more ELSEIF branches
        while self._is_keyword(self.current_tok, "elseif"):
            elif_tok = self.advance()
            elif_cond = self._parse_expression()
            if self._is_keyword(self.current_tok, "then"):
                self.advance()
            elif_body = self._parse_block({"elseif", "else", "endif"})
            branches.append(
                IfBranch(condition=elif_cond, body=elif_body, pos_start=elif_tok.pos_start)
            )

        # Optional ELSE fallback branch
        else_body: list[ASTNode] | None = None
        if self._is_keyword(self.current_tok, "else"):
            self.advance()
            else_body = self._parse_block({"endif"})

        end_tok = self._expect_terminator("endif")
        return IfNode(
            branches=branches,
            else_body=else_body,
            pos_start=if_tok.pos_start,
            pos_end=end_tok.pos_end,
        )

    def _parse_while(self) -> WhileNode:
        """Parse WHILE ... [DO] ... ENDWHILE loops."""
        while_tok = self._expect_keyword("while")
        self.block_stack.append(("while", while_tok.pos_start))

        cond = self._parse_expression()
        if self._is_keyword(self.current_tok, "do"):
            self.advance()
        body = self._parse_block({"endwhile"})
        end_tok = self._expect_terminator("endwhile")
        return WhileNode(
            condition=cond,
            body=body,
            pos_start=while_tok.pos_start,
            pos_end=end_tok.pos_end,
        )

    def _parse_for(self) -> ForNode:
        """Parse FOR var = start TO end [STEP step] ... NEXT loops."""
        for_tok = self._expect_keyword("for")
        self.block_stack.append(("for", for_tok.pos_start))

        var_tok = self._expect_type(TT_IDENT, "loop variable")
        self._expect_type(TT_ASSIGN, "'='")
        start_expr = self._parse_expression()
        self._expect_keyword("to")
        end_expr = self._parse_expression()

        step_expr: ASTNode | None = None
        if self._is_keyword(self.current_tok, "step"):
            self.advance()
            step_expr = self._parse_expression()

        body = self._parse_block({"next"})
        end_tok = self._expect_terminator("next")
        return ForNode(
            var_name=str(var_tok.value),
            start_expr=start_expr,
            end_expr=end_expr,
            step_expr=step_expr,
            body=body,
            pos_start=for_tok.pos_start,
            pos_end=end_tok.pos_end,
        )

    def _operator_spec(self, tok: Token, expect_operand: bool) -> tuple[str, int, bool] | None:
        """Return (kind, precedence, right_assoc) for unary or binary operators."""
        if expect_operand:
            # Unary minus and NOT are only valid where an operand is expected
            if tok.type == TT_MINUS or self._is_keyword(tok, "not"):
                return ("unary", 6, True)
            return None

        # Precedence table (lowest to highest): OR < AND < comparisons < +/- < */DIV/MOD < unary < ^
        if self._is_keyword(tok, "or"):
            return ("op", 1, False)
        if self._is_keyword(tok, "and"):
            return ("op", 2, False)
        if tok.type in (TT_EQ, TT_NEQ, TT_LT, TT_LTE, TT_GT, TT_GTE):
            return ("op", 3, False)
        if tok.type in (TT_PLUS, TT_MINUS):
            return ("op", 4, False)
        if (
            tok.type in (TT_MUL, TT_DIV)
            or self._is_keyword(tok, "div")
            or self._is_keyword(tok, "mod")
        ):
            return ("op", 5, False)
        if tok.type == TT_POW:
            return ("op", 7, True)
        return None

    def _parse_expression(self) -> ASTNode:
        """Convert an infix expression into an AST using Shunting Yard + node reduction."""
        output: list[ASTNode] = []
        op_stack: list[_ShuntingItem] = []
        expect_operand = True

        def reduce_top() -> None:
            """Pop the top operator and combine it with operand node(s) on `output`."""
            item = op_stack.pop()
            if item.kind == "unary":
                if not output:
                    raise ParseError(
                        item.token.pos_start,
                        item.token.pos_end,
                        f"Missing operand for {item.token}",
                    )
                operand = output.pop()
                output.append(
                    UnaryOpNode(
                        op_token=item.token,
                        operand=operand,
                        pos_start=item.token.pos_start,
                        pos_end=operand.pos_end,
                    )
                )
            elif item.kind == "op":
                if len(output) < 2:
                    raise ParseError(
                        item.token.pos_start,
                        item.token.pos_end,
                        f"Missing operands for {item.token}",
                    )
                right = output.pop()
                left = output.pop()
                output.append(
                    BinaryOpNode(
                        left=left,
                        op_token=item.token,
                        right=right,
                        pos_start=left.pos_start,
                        pos_end=right.pos_end,
                    )
                )

        while True:
            tok = self.current_tok

            if tok.type == TT_LPAREN:
                op_stack.append(_ShuntingItem(kind="lparen", token=tok))
                self.advance()
                expect_operand = True
                continue

            if tok.type == TT_RPAREN:
                # Leave statement-level closing parentheses (e.g. in `print(x)`) to caller
                if expect_operand:
                    break
                found_lparen = False
                while op_stack:
                    top = op_stack[-1]
                    if top.kind == "lparen":
                        op_stack.pop()
                        found_lparen = True
                        break
                    reduce_top()
                if not found_lparen:
                    break
                self.advance()
                expect_operand = False
                continue

            spec = self._operator_spec(tok, expect_operand)
            if spec is not None:
                kind, prec, right_assoc = spec
                while op_stack and op_stack[-1].kind != "lparen":
                    top = op_stack[-1]
                    should_pop = top.precedence > prec or (
                        top.precedence == prec and not right_assoc
                    )
                    if not should_pop:
                        break
                    reduce_top()
                op_stack.append(
                    _ShuntingItem(
                        kind=kind,
                        token=tok,
                        precedence=prec,
                        right_assoc=right_assoc,
                    )
                )
                self.advance()
                expect_operand = True
                continue

            if expect_operand and tok.type in (TT_INT, TT_FLOAT, TT_STRING, TT_BOOL):
                node: ASTNode = LiteralNode(
                    value=tok.value,
                    token_type=tok.type,
                    pos_start=tok.pos_start,
                    pos_end=tok.pos_end,
                )
                output.append(node)
                self.advance()
                expect_operand = False
                continue

            if expect_operand and tok.type == TT_IDENT:
                node = VarAccessNode(
                    name=str(tok.value),
                    pos_start=tok.pos_start,
                    pos_end=tok.pos_end,
                )
                self.advance()
                # Fold chained member access into a single left-nested MemberAccessNode
                while self.current_tok.type == TT_DOT:
                    self.advance()
                    member_tok = self._expect_type(TT_IDENT, "member name")
                    node = MemberAccessNode(
                        target=node,
                        member=str(member_tok.value),
                        pos_start=node.pos_start,
                        pos_end=member_tok.pos_end,
                    )
                output.append(node)
                expect_operand = False
                continue

            # Stop scanning expression once a statement boundary, keyword, or non-expr token appears
            break

        # Flush remaining operators on the stack to finish the expression tree
        while op_stack:
            top = op_stack[-1]
            if top.kind == "lparen":
                raise ParseError(top.token.pos_start, top.token.pos_end, "Unclosed '(' in expression")
            reduce_top()

        if len(output) != 1:
            tok = self.current_tok
            raise ParseError(tok.pos_start, tok.pos_end, f"Expected expression, got {tok}")

        return output[0]
