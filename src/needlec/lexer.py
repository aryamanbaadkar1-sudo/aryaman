from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


KEYWORDS = {
    "fn",
    "let",
    "return",
    "if",
    "else",
    "while",
    "true",
    "false",
    "int",
    "float",
    "bool",
    "void",
}
SINGLE_CHAR = {"(", ")", "{", "}", ",", ";", "+", "*", "/", ":"}
COMPOUND = {"==", "!=", "<=", ">=", "->", "&&", "||"}


@dataclass
class Token:
    kind: str
    value: str
    line: int
    column: int


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while not self._eof():
            char = self._peek()
            if char.isspace():
                self._consume_whitespace()
                continue
            if char == "/" and self._peek_next() == "/":
                self._consume_comment()
                continue
            if char.isdigit():
                tokens.append(self._number())
                continue
            if char.isalpha() or char == "_":
                tokens.append(self._identifier())
                continue
            if char in SINGLE_CHAR:
                tokens.append(self._simple(char))
                self._advance()
                continue
            if char in {"<", ">", "=", "!", "-", "&", "|"}:
                tokens.append(self._operator())
                continue
            raise SyntaxError(f"Unexpected character {char!r} at {self.line}:{self.column}")
        tokens.append(Token("EOF", "", self.line, self.column))
        return tokens

    def _simple(self, char: str) -> Token:
        return Token(char, char, self.line, self.column)

    def _operator(self) -> Token:
        start_line, start_col = self.line, self.column
        first = self._advance()
        if self._eof():
            return Token(first, first, start_line, start_col)
        second = self._peek()
        pair = first + second
        if pair in COMPOUND:
            self._advance()
            return Token(pair, pair, start_line, start_col)
        return Token(first, first, start_line, start_col)

    def _number(self) -> Token:
        start_line, start_col = self.line, self.column
        value = self._advance()
        has_dot = False
        while not self._eof() and (self._peek().isdigit() or (self._peek() == "." and not has_dot)):
            if self._peek() == ".":
                has_dot = True
            value += self._advance()
        return Token("NUMBER", value, start_line, start_col)

    def _identifier(self) -> Token:
        start_line, start_col = self.line, self.column
        value = self._advance()
        while not self._eof() and (self._peek().isalnum() or self._peek() == "_"):
            value += self._advance()
        kind = value if value in KEYWORDS else "IDENT"
        return Token(kind, value, start_line, start_col)

    def _consume_whitespace(self) -> None:
        while not self._eof() and self._peek().isspace():
            self._advance()

    def _consume_comment(self) -> None:
        while not self._eof() and self._peek() != "\n":
            self._advance()

    def _peek(self) -> str:
        return self.source[self.index]

    def _peek_next(self) -> Optional[str]:
        if self.index + 1 >= len(self.source):
            return None
        return self.source[self.index + 1]

    def _advance(self) -> str:
        char = self.source[self.index]
        self.index += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _eof(self) -> bool:
        return self.index >= len(self.source)
