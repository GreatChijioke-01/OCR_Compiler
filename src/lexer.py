from __future__ import annotations

# Digits and Letters
DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_"
ALNUM = LETTERS + DIGITS

# Keywords
KEYWORDS = {
    "const",
    "if",
    "then",
    "elseif",
    "else",
    "endif",
    "switch",
    "case",
    "default",
    "endswitch",
    "for",
    "to",
    "step",
    "next",
    "while",
    "endwhile",
    "do",
    "until",
    "array",
    "function",
    "endprocedure",
    "return",
    "print",
    "input",
    "true",
    "false",
    "AND",
    "OR",
    "XOR",
    "NOT",
    "DIV",
    "MOD",
    "class",
    "endclass",
    "private",
    "public",
}

UPPER_KEYWORDS = {"AND", "OR", "XOR", "NOT", "DIV", "MOD"}

# Token types
TT_INT = "INT"
TT_FLOAT = "FLOAT"
TT_STRING = "STRING"
TT_BOOL = "BOOL"
TT_IDENT = "IDENT"
TT_KEYWORD = "KEYWORD"

TT_PLUS = "PLUS"
TT_MINUS = "MINUS"
TT_MUL = "MUL"
TT_DIV = "DIV"
TT_POW = "POW"

TT_EQ = "EQ"
TT_NEQ = "NEQ"
TT_LT = "LT"
TT_LTE = "LTE"
TT_GT = "GT"
TT_GTE = "GTE"
TT_ASSIGN = "ASSIGN"
TT_DOT = "DOT"

TT_LPAREN = "LPAREN"
TT_RPAREN = "RPAREN"
TT_LBRACKET = "LBRACKET"
TT_RBRACKET = "RBRACKET"
TT_COMMA = "COMMA"
TT_COLON = "COLON"
TT_NEWLINE = "NEWLINE"
TT_EOF = "EOF"

ESCAPE_MAP = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "\\": "\\",
    '"': '"',
    "'": "'",
}

# Postions and Pointing
class Position:
    def __init__(self, idx: int, ln: int, col: int, fn: str, ftxt: str) -> None:
        self.idx = idx
        self.ln = ln
        self.col = col
        self.fn = fn
        self.ftxt = ftxt

    def advance(self, current_char: str | None = None) -> Position:
        self.idx += 1
        self.col += 1

        if current_char == "\n":
            self.ln += 1
            self.col = 1

        return self

    def copy(self) -> Position:
        return Position(self.idx, self.ln, self.col, self.fn, self.ftxt)

# Token
class Token:
    def __init__(
        self,
        type_: str,
        value: object = None,
        pos_start: Position | None = None,
        pos_end: Position | None = None,
    ) -> None:
        self.type = type_
        self.value = value

        if pos_start is not None:
                    self.pos_start = pos_start.copy()
                    self.pos_end = pos_start.copy()
                    self.pos_end.advance()

        if pos_end is not None:
                    self.pos_end = pos_end.copy()

    def matches(self, type_: str, value: object) -> bool:
                return self.type == type_ and self.value == value

    def __repr__(self) -> str:
        if self.value is not None:
            return f"{self.type}:{self.value!r}"
        return self.type

# Error
class Error(Exception):
    def __init__(
        self,
        pos_start: Position,
        pos_end: Position,
        error_name: str,
        details: str,
    ) -> None:
        super().__init__(details)
        self.pos_start = pos_start
        self.pos_end = pos_end
        self.error_name = error_name
        self.details = details

    def as_string(self) -> str:
        return (
            f"{self.error_name}: {self.details}"
            f" in {self.pos_start.fn}, line {self.pos_start.ln}, col {self.pos_start.col}"
        )

class IllegalCharError(Error):
    def __init__(self, pos_start: Position, pos_end: Position, details: str) -> None:
        super().__init__(pos_start, pos_end, "Illegal Character", details)

class UnterminatedStringError(Error):
    def __init__(self, pos_start: Position, pos_end: Position, details: str)-> None:
        super().__init__(pos_start, pos_end, "Unterminated String", details)

# LEXER CLASS
class Lexer:
    def __init__(self, fn: str, text: str) -> None:
        self.fn = fn
        self.text = text
        self.pos = Position(0, 1, 1, fn, text)
        self.current_char: str | None = text[0] if len(text) > 0 else None

    def advance(self) -> None:
        prev_char = self.current_char
        self.pos.advance(prev_char)
        if self.pos.idx < len(self.text):
            self.current_char = self.text[self.pos.idx]
        else:
            self.current_char = None

    def peek(self, offset: int = 1) -> str | None:
        peek_idx = self.pos.idx + offset
        if peek_idx < len(self.text):
            return self.text[peek_idx]
        return None

    def make_tokens(self) -> tuple[list[Token], Error | None]:
        tokens: list[Token] = []

        while self.current_char is not None:
            if self.current_char in (" ", "\t", "\r"):
                self.advance()

            elif self.current_char == "/" and self.peek() == "/":
                while self.current_char is not None and self.current_char != "\n":
                    self.advance()

            elif self.current_char == "\n":
                pos_start = self.pos.copy()
                self.advance()
                tokens.append(Token(TT_NEWLINE, None, pos_start, self.pos))

            elif self.current_char in DIGITS:
                tokens.append(self.make_number())

            elif self.current_char in LETTERS:
                tokens.append(self.make_identifier())

            elif self.current_char in ('"', "'"):
                result = self.make_string()
                if isinstance(result, Error):
                    return [], result
                tokens.append(result)

            elif self.current_char == "+":
                tokens.append(Token(TT_PLUS, "+", self.pos))
                self.advance()

            elif self.current_char == "-":
                tokens.append(Token(TT_MINUS, "-", self.pos))
                self.advance()

            elif self.current_char == "*":
                tokens.append(Token(TT_MUL, "*", self.pos))
                self.advance()

            elif self.current_char == "/":
                tokens.append(Token(TT_DIV, "/", self.pos))
                self.advance()

            elif self.current_char == "^":
                tokens.append(Token(TT_POW, "^", self.pos))
                self.advance()

            elif self.current_char == ".":
                tokens.append(Token(TT_DOT, ".", self.pos))
                self.advance()

            elif self.current_char == "(":
                tokens.append(Token(TT_LPAREN, "(", self.pos))
                self.advance()

            elif self.current_char == ")":
                tokens.append(Token(TT_RPAREN, ")", self.pos))
                self.advance()

            elif self.current_char == "[":
                tokens.append(Token(TT_LBRACKET, "[", self.pos))
                self.advance()

            elif self.current_char == "]":
                tokens.append(Token(TT_RBRACKET, "]", self.pos))
                self.advance()

            elif self.current_char == ",":
                tokens.append(Token(TT_COMMA, ",", self.pos))
                self.advance()

            elif self.current_char == ":":
                tokens.append(Token(TT_COLON, ":", self.pos))
                self.advance()

            elif self.current_char == "=":
                token, err = self.make_equals()
                if err is not None:
                    return [], err
                assert token is not None
                tokens.append(token)

            elif self.current_char == "!":
                token, err = self.make_not_equals()
                if err is not None:
                    return [], err
                assert token is not None
                tokens.append(token)

            elif self.current_char == "<":
                tokens.append(self.make_less_than())

            elif self.current_char == ">":
                tokens.append(self.make_greater_than())

            else:
                pos_start = self.pos.copy()
                bad_char = self.current_char
                self.advance()
                return [], IllegalCharError(pos_start, self.pos.copy(), f"'{bad_char}'")

        tokens.append(Token(TT_EOF, None, self.pos, self.pos))
        return tokens, None

    def make_number(self) -> Token:
        num_str = ""
        dot_count = 0
        pos_start = self.pos.copy()

        while self.current_char is not None and (
            self.current_char in DIGITS or self.current_char == "."
        ):
            if self.current_char == ".":
                next_char = self.peek()
                if dot_count == 1 or next_char is None or next_char not in DIGITS:
                    break
                dot_count += 1
                num_str += "."
            else:
                num_str += self.current_char
            self.advance()

        if dot_count == 0:
            return Token(TT_INT, int(num_str), pos_start, self.pos)
        return Token(TT_FLOAT, float(num_str), pos_start, self.pos)

    def make_identifier(self) -> Token:
                    id_str = ""
                    pos_start = self.pos.copy()

                    while self.current_char is not None and self.current_char in ALNUM:
                        id_str += self.current_char
                        self.advance()

                    lowered = id_str.lower()
                    if lowered in ("true", "false"):
                        return Token(TT_BOOL, lowered == "true", pos_start, self.pos)

                    upper = id_str.upper()
                    if upper in UPPER_KEYWORDS:
                        return Token(TT_KEYWORD, upper, pos_start, self.pos)

                    if lowered in KEYWORDS:
                        return Token(TT_KEYWORD, lowered, pos_start, self.pos)

                    return Token(TT_IDENT, id_str, pos_start, self.pos)

    def make_string(self) -> Token | Error:
        quote_char = self.current_char
        pos_start = self.pos.copy()
        chars: list[str] = []
        self.advance()

        while self.current_char is not None and self.current_char != quote_char:
            if self.current_char == "\\":
                self.advance()
                if self.current_char is None:
                    return UnterminatedStringError(
                        pos_start, self.pos.copy(), "End of file in escape"
                    )
                chars.append(ESCAPE_MAP.get(self.current_char, self.current_char))
                self.advance()
            else:
                chars.append(self.current_char)
                self.advance()

        if self.current_char != quote_char:
            return UnterminatedStringError(
                pos_start, self.pos.copy(), f"Missing closing {quote_char}"
            )

        self.advance()
        return Token(TT_STRING, "".join(chars), pos_start, self.pos)

    def make_equals(self) -> tuple[Token | None, Error | None]:
        pos_start = self.pos.copy()
        self.advance()
        if self.current_char == "=":
            self.advance()
            return Token(TT_EQ, "==", pos_start, self.pos), None
        return Token(TT_ASSIGN, "=", pos_start, self.pos), None

    def make_not_equals(self) -> tuple[Token | None, Error | None]:
        pos_start = self.pos.copy()
        self.advance()
        if self.current_char == "=":
            self.advance()
            return Token(TT_NEQ, "!=", pos_start, self.pos), None
        return None, IllegalCharError(pos_start, self.pos.copy(), "Expected '=' after '!'")

    def make_less_than(self) -> Token:
        pos_start = self.pos.copy()
        self.advance()
        if self.current_char == "=":
            self.advance()
            return Token(TT_LTE, "<=", pos_start, self.pos)
        return Token(TT_LT, "<", pos_start, self.pos)

    def make_greater_than(self) -> Token:
        pos_start = self.pos.copy()
        self.advance()
        if self.current_char == "=":
            self.advance()
            return Token(TT_GTE, ">=", pos_start, self.pos)
        return Token(TT_GT, ">", pos_start, self.pos)


def run(fn: str, text: str) -> tuple[list[Token], Error | None]:
    lexer = Lexer(fn, text)
    return lexer.make_tokens()
