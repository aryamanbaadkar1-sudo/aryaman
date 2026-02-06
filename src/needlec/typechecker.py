from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from . import ast


@dataclass
class FunctionSig:
    params: List[ast.Type]
    return_type: ast.Type


class TypeChecker:
    def __init__(self, program: ast.Program) -> None:
        self.program = program
        self.functions: Dict[str, FunctionSig] = {}

    def check(self) -> None:
        self._collect_functions()
        for func in self.program.functions:
            self._check_function(func)

    def _collect_functions(self) -> None:
        for func in self.program.functions:
            if func.name in self.functions:
                raise TypeError(f"Function {func.name} is already defined")
            self.functions[func.name] = FunctionSig(
                params=[param.ty for param in func.params],
                return_type=func.return_type,
            )

    def _check_function(self, func: ast.Function) -> None:
        env: Dict[str, ast.Type] = {param.name: param.ty for param in func.params}
        always_returns = False
        for stmt in func.body:
            always_returns = self._check_stmt(stmt, env, func.return_type)
            if always_returns:
                break
        if func.return_type != ast.Type.VOID and not always_returns:
            raise TypeError(f"Function {func.name} must return a value of type {func.return_type}")

    def _check_stmt(
        self, stmt: ast.Stmt, env: Dict[str, ast.Type], return_type: ast.Type
    ) -> bool:
        if isinstance(stmt, ast.Let):
            value_type = self._check_expr(stmt.value, env)
            if stmt.annotation:
                if not self._can_assign(stmt.annotation, value_type):
                    raise TypeError(
                        f"Cannot assign {value_type} to variable '{stmt.name}' of type {stmt.annotation}"
                    )
                env[stmt.name] = stmt.annotation
            else:
                env[stmt.name] = value_type
            return False
        if isinstance(stmt, ast.Assign):
            if stmt.name not in env:
                raise TypeError(f"Variable '{stmt.name}' is not defined")
            value_type = self._check_expr(stmt.value, env)
            target_type = env[stmt.name]
            if not self._can_assign(target_type, value_type):
                raise TypeError(
                    f"Cannot assign {value_type} to variable '{stmt.name}' of type {target_type}"
                )
            return False
        if isinstance(stmt, ast.Return):
            if return_type == ast.Type.VOID:
                if stmt.value is not None:
                    raise TypeError("Void function should not return a value")
                return True
            if stmt.value is None:
                raise TypeError(f"Return statement must return {return_type}")
            value_type = self._check_expr(stmt.value, env)
            if not self._can_assign(return_type, value_type):
                raise TypeError(f"Return type mismatch: expected {return_type}, got {value_type}")
            return True
        if isinstance(stmt, ast.If):
            cond_type = self._check_expr(stmt.condition, env)
            if cond_type != ast.Type.BOOL:
                raise TypeError("If condition must be boolean")
            then_env = env.copy()
            then_returns = self._check_block(stmt.then_body, then_env, return_type)
            else_returns = False
            if stmt.else_body is not None:
                else_env = env.copy()
                else_returns = self._check_block(stmt.else_body, else_env, return_type)
            return then_returns and else_returns
        if isinstance(stmt, ast.While):
            cond_type = self._check_expr(stmt.condition, env)
            if cond_type != ast.Type.BOOL:
                raise TypeError("While condition must be boolean")
            loop_env = env.copy()
            self._check_block(stmt.body, loop_env, return_type)
            return False
        if isinstance(stmt, ast.ExprStmt):
            self._check_expr(stmt.expr, env)
            return False
        raise TypeError(f"Unknown statement {stmt}")

    def _check_block(
        self, body: List[ast.Stmt], env: Dict[str, ast.Type], return_type: ast.Type
    ) -> bool:
        always_returns = False
        for stmt in body:
            always_returns = self._check_stmt(stmt, env, return_type)
            if always_returns:
                break
        return always_returns

    def _check_expr(self, expr: ast.Expr, env: Dict[str, ast.Type]) -> ast.Type:
        if isinstance(expr, ast.Number):
            expr.ty = ast.Type.INT if expr.is_int else ast.Type.FLOAT
            return expr.ty
        if isinstance(expr, ast.Bool):
            expr.ty = ast.Type.BOOL
            return expr.ty
        if isinstance(expr, ast.Var):
            if expr.name not in env:
                raise TypeError(f"Variable '{expr.name}' is not defined")
            expr.ty = env[expr.name]
            return expr.ty
        if isinstance(expr, ast.Call):
            if expr.name == "print":
                if len(expr.args) != 1:
                    raise TypeError("print expects exactly one argument")
                arg_type = self._check_expr(expr.args[0], env)
                if arg_type == ast.Type.VOID:
                    raise TypeError("print cannot accept void")
                expr.ty = ast.Type.VOID
                return expr.ty
            if expr.name not in self.functions:
                raise TypeError(f"Function '{expr.name}' is not defined")
            signature = self.functions[expr.name]
            if len(expr.args) != len(signature.params):
                raise TypeError(
                    f"Function '{expr.name}' expects {len(signature.params)} arguments"
                )
            for arg, param_type in zip(expr.args, signature.params):
                arg_type = self._check_expr(arg, env)
                if not self._can_assign(param_type, arg_type):
                    raise TypeError(
                        f"Cannot pass {arg_type} to parameter of type {param_type} in '{expr.name}'"
                    )
            expr.ty = signature.return_type
            return expr.ty
        if isinstance(expr, ast.Binary):
            left = self._check_expr(expr.left, env)
            right = self._check_expr(expr.right, env)
            if expr.op in {"+", "-", "*", "/"}:
                if left not in {ast.Type.INT, ast.Type.FLOAT} or right not in {
                    ast.Type.INT,
                    ast.Type.FLOAT,
                }:
                    raise TypeError("Arithmetic operands must be int or float")
                expr.ty = ast.Type.FLOAT if ast.Type.FLOAT in {left, right} else ast.Type.INT
                return expr.ty
            if expr.op in {"<", "<=", ">", ">=", "==", "!="}:
                if left not in {ast.Type.INT, ast.Type.FLOAT} or right not in {
                    ast.Type.INT,
                    ast.Type.FLOAT,
                }:
                    raise TypeError("Comparison operands must be int or float")
                expr.ty = ast.Type.BOOL
                return expr.ty
            if expr.op in {"&&", "||"}:
                if left != ast.Type.BOOL or right != ast.Type.BOOL:
                    raise TypeError("Logical operands must be bool")
                expr.ty = ast.Type.BOOL
                return expr.ty
            raise TypeError(f"Unknown binary operator {expr.op}")
        if isinstance(expr, ast.Unary):
            value = self._check_expr(expr.expr, env)
            if expr.op == "-":
                if value not in {ast.Type.INT, ast.Type.FLOAT}:
                    raise TypeError("Unary - expects int or float")
                expr.ty = value
                return expr.ty
            if expr.op == "!":
                if value != ast.Type.BOOL:
                    raise TypeError("Unary ! expects bool")
                expr.ty = ast.Type.BOOL
                return expr.ty
            raise TypeError(f"Unknown unary operator {expr.op}")
        raise TypeError(f"Unknown expression {expr}")

    def _can_assign(self, target: ast.Type, value: ast.Type) -> bool:
        if target == value:
            return True
        return target == ast.Type.FLOAT and value == ast.Type.INT
