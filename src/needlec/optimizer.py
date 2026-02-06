from __future__ import annotations

from typing import List

from . import ast


class Optimizer:
    def optimize(self, program: ast.Program) -> ast.Program:
        functions = [self._function(func) for func in program.functions]
        return ast.Program(functions)

    def _function(self, func: ast.Function) -> ast.Function:
        body = self._block(func.body)
        return ast.Function(
            name=func.name,
            params=func.params,
            return_type=func.return_type,
            body=body,
        )

    def _block(self, body: List[ast.Stmt]) -> List[ast.Stmt]:
        optimized: List[ast.Stmt] = []
        for stmt in body:
            lowered = self._stmt(stmt)
            if lowered is None:
                continue
            if isinstance(lowered, list):
                optimized.extend(lowered)
            else:
                optimized.append(lowered)
        return optimized

    def _stmt(self, stmt: ast.Stmt):
        if isinstance(stmt, ast.Let):
            return ast.Let(stmt.name, stmt.annotation, self._expr(stmt.value))
        if isinstance(stmt, ast.Assign):
            return ast.Assign(stmt.name, self._expr(stmt.value))
        if isinstance(stmt, ast.Return):
            return ast.Return(self._expr(stmt.value) if stmt.value else None)
        if isinstance(stmt, ast.ExprStmt):
            return ast.ExprStmt(self._expr(stmt.expr))
        if isinstance(stmt, ast.If):
            condition = self._expr(stmt.condition)
            then_body = self._block(stmt.then_body)
            else_body = self._block(stmt.else_body) if stmt.else_body else None
            if isinstance(condition, ast.Bool):
                return then_body if condition.value else (else_body or [])
            return ast.If(condition, then_body, else_body)
        if isinstance(stmt, ast.While):
            condition = self._expr(stmt.condition)
            body = self._block(stmt.body)
            if isinstance(condition, ast.Bool) and not condition.value:
                return None
            return ast.While(condition, body)
        raise TypeError(f"Unknown statement {stmt}")

    def _expr(self, expr: ast.Expr) -> ast.Expr:
        if isinstance(expr, ast.Binary):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            if isinstance(left, ast.Number) and isinstance(right, ast.Number):
                return self._fold_number(left, expr.op, right)
            if isinstance(left, ast.Bool) and isinstance(right, ast.Bool):
                return self._fold_bool(left, expr.op, right)
            return ast.Binary(left, expr.op, right)
        if isinstance(expr, ast.Unary):
            value = self._expr(expr.expr)
            if isinstance(value, ast.Number) and expr.op == "-":
                return ast.Number(value=-value.value, is_int=value.is_int)
            if isinstance(value, ast.Bool) and expr.op == "!":
                return ast.Bool(not value.value)
            return ast.Unary(expr.op, value)
        if isinstance(expr, ast.Call):
            return ast.Call(expr.name, [self._expr(arg) for arg in expr.args])
        return expr

    def _fold_number(self, left: ast.Number, op: str, right: ast.Number) -> ast.Expr:
        if op == "+":
            return ast.Number(left.value + right.value, left.is_int and right.is_int)
        if op == "-":
            return ast.Number(left.value - right.value, left.is_int and right.is_int)
        if op == "*":
            return ast.Number(left.value * right.value, left.is_int and right.is_int)
        if op == "/":
            return ast.Number(left.value / right.value, False)
        if op == "<":
            return ast.Bool(left.value < right.value)
        if op == "<=":
            return ast.Bool(left.value <= right.value)
        if op == ">":
            return ast.Bool(left.value > right.value)
        if op == ">=":
            return ast.Bool(left.value >= right.value)
        if op == "==":
            return ast.Bool(left.value == right.value)
        if op == "!=":
            return ast.Bool(left.value != right.value)
        return ast.Binary(left, op, right)

    def _fold_bool(self, left: ast.Bool, op: str, right: ast.Bool) -> ast.Expr:
        if op == "&&":
            return ast.Bool(left.value and right.value)
        if op == "||":
            return ast.Bool(left.value or right.value)
        if op == "==":
            return ast.Bool(left.value == right.value)
        if op == "!=":
            return ast.Bool(left.value != right.value)
        return ast.Binary(left, op, right)
