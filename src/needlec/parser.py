from __future__ import annotations

from typing import List, Optional

from . import ast
from .lexer import Token


class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.index = 0

    def parse(self) -> ast.Program:
        functions: List[ast.Function] = []
        while not self._check("EOF"):
            functions.append(self._function())
        return ast.Program(functions)

    def _function(self) -> ast.Function:
        self._consume("fn", "Expected 'fn' to start a function")
        name = self._consume("IDENT", "Expected function name").value
        self._consume("(", "Expected '(' after function name")
        params = []
        if not self._check(")"):
            params.append(self._param())
            while self._match(","):
                params.append(self._param())
        self._consume(")", "Expected ')' after parameters")
        return_type = ast.Type.VOID
        if self._match("->"):
            return_type = self._type_annotation()
        self._consume("{", "Expected '{' before function body")
        body = self._block()
        return ast.Function(name=name, params=params, return_type=return_type, body=body)

    def _param(self) -> ast.Param:
        name = self._consume("IDENT", "Expected parameter name").value
        self._consume(":", "Expected ':' after parameter name")
        ty = self._type_annotation()
        return ast.Param(name=name, ty=ty)

    def _block(self) -> List[ast.Stmt]:
        statements: List[ast.Stmt] = []
        while not self._check("}"):
            statements.append(self._statement())
        self._consume("}", "Expected '}' after block")
        return statements

    def _statement(self) -> ast.Stmt:
        if self._match("let"):
            name = self._consume("IDENT", "Expected variable name").value
            annotation = None
            if self._match(":"):
                annotation = self._type_annotation()
            self._consume("=", "Expected '=' after variable name")
            value = self._expression()
            self._consume(";", "Expected ';' after variable declaration")
            return ast.Let(name=name, annotation=annotation, value=value)
        if self._match("return"):
            value = None
            if not self._check(";"):
                value = self._expression()
            self._consume(";", "Expected ';' after return")
            return ast.Return(value)
        if self._match("if"):
            self._consume("(", "Expected '(' after 'if'")
            condition = self._expression()
            self._consume(")", "Expected ')' after condition")
            self._consume("{", "Expected '{' after if condition")
            then_body = self._block()
            else_body: Optional[List[ast.Stmt]] = None
            if self._match("else"):
                self._consume("{", "Expected '{' after else")
                else_body = self._block()
            return ast.If(condition, then_body, else_body)
        if self._match("while"):
            self._consume("(", "Expected '(' after 'while'")
            condition = self._expression()
            self._consume(")", "Expected ')' after condition")
            self._consume("{", "Expected '{' after while condition")
            body = self._block()
            return ast.While(condition, body)
        if self._check("IDENT") and self._check_next("="):
            name = self._advance().value
            self._consume("=", "Expected '=' after identifier")
            value = self._expression()
            self._consume(";", "Expected ';' after assignment")
            return ast.Assign(name, value)
        expr = self._expression()
        self._consume(";", "Expected ';' after expression")
        return ast.ExprStmt(expr)

    def _type_annotation(self) -> ast.Type:
        if self._match("int"):
            return ast.Type.INT
        if self._match("float"):
            return ast.Type.FLOAT
        if self._match("bool"):
            return ast.Type.BOOL
        if self._match("void"):
            return ast.Type.VOID
        token = self._peek()
        raise SyntaxError(f"Expected type name at {token.line}:{token.column}")

    def _expression(self) -> ast.Expr:
        return self._logical_or()

    def _logical_or(self) -> ast.Expr:
        expr = self._logical_and()
        while self._match("||"):
            op = self._previous().value
            right = self._logical_and()
            expr = ast.Binary(expr, op, right)
        return expr

    def _logical_and(self) -> ast.Expr:
        expr = self._equality()
        while self._match("&&"):
            op = self._previous().value
            right = self._equality()
            expr = ast.Binary(expr, op, right)
        return expr

    def _equality(self) -> ast.Expr:
        expr = self._comparison()
        while self._match("==", "!="):
            op = self._previous().value
            right = self._comparison()
            expr = ast.Binary(expr, op, right)
        return expr

    def _comparison(self) -> ast.Expr:
        expr = self._term()
        while self._match("<", "<=", ">", ">="):
            op = self._previous().value
            right = self._term()
            expr = ast.Binary(expr, op, right)
        return expr

    def _term(self) -> ast.Expr:
        expr = self._factor()
        while self._match("+", "-"):
            op = self._previous().value
            right = self._factor()
            expr = ast.Binary(expr, op, right)
        return expr

    def _factor(self) -> ast.Expr:
        expr = self._unary()
        while self._match("*", "/"):
            op = self._previous().value
            right = self._unary()
            expr = ast.Binary(expr, op, right)
        return expr

    def _unary(self) -> ast.Expr:
        if self._match("-", "!"):
            op = self._previous().value
            right = self._unary()
            return ast.Unary(op, right)
        return self._call()

    def _call(self) -> ast.Expr:
        expr = self._primary()
        while self._match("("):
            if not isinstance(expr, ast.Var):
                raise SyntaxError("Can only call functions by name")
            args: List[ast.Expr] = []
            if not self._check(")"):
                args.append(self._expression())
                while self._match(","):
                    args.append(self._expression())
            self._consume(")", "Expected ')' after arguments")
            expr = ast.Call(expr.name, args)
        return expr

    def _primary(self) -> ast.Expr:
        if self._match("NUMBER"):
            raw = self._previous().value
            is_int = "." not in raw
            value = float(raw)
            return ast.Number(value=value, is_int=is_int)
        if self._match("true"):
            return ast.Bool(True)
        if self._match("false"):
            return ast.Bool(False)
        if self._match("IDENT"):
            return ast.Var(self._previous().value)
        if self._match("("):
            expr = self._expression()
            self._consume(")", "Expected ')' after expression")
            return expr
        raise SyntaxError("Expected expression")

    def _match(self, *kinds: str) -> bool:
        for kind in kinds:
            if self._check(kind):
                self._advance()
                return True
        return False

    def _check(self, kind: str) -> bool:
        if self._is_at_end():
            return kind == "EOF"
        return self._peek().kind == kind

    def _check_next(self, kind: str) -> bool:
        if self.index + 1 >= len(self.tokens):
            return False
        return self.tokens[self.index + 1].kind == kind

    def _consume(self, kind: str, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        token = self._peek()
        raise SyntaxError(f"{message} at {token.line}:{token.column}")

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.index += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().kind == "EOF"

    def _peek(self) -> Token:
        return self.tokens[self.index]

    def _previous(self) -> Token:
        return self.tokens[self.index - 1]
