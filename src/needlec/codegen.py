from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from . import ast


@dataclass
class CodegenContext:
    declared: Dict[str, ast.Type] = field(default_factory=dict)
    used_print_types: Set[ast.Type] = field(default_factory=set)


class CodeGenerator:
    def generate(self, program: ast.Program) -> str:
        lines: List[str] = ["#include <stdbool.h>", "#include <stdint.h>", "#include <stdio.h>", ""]
        lines.extend(self._print_helpers(program))
        if lines[-1] != "":
            lines.append("")
        lines.extend(self._prototypes(program))
        lines.append("")
        for func in program.functions:
            lines.extend(self._function(func))
            lines.append("")
        return "\n".join(lines).strip() + "\n"

    def _print_helpers(self, program: ast.Program) -> List[str]:
        ctx = CodegenContext()
        for func in program.functions:
            for stmt in func.body:
                self._scan_print(stmt, ctx)
        helpers = []
        if ast.Type.INT in ctx.used_print_types:
            helpers.append("static void print_int(int64_t value) { printf(\"%lld\\n\", (long long)value); }")
        if ast.Type.FLOAT in ctx.used_print_types:
            helpers.append("static void print_float(double value) { printf(\"%g\\n\", value); }")
        if ast.Type.BOOL in ctx.used_print_types:
            helpers.append(
                "static void print_bool(bool value) { printf(\"%s\\n\", value ? \"true\" : \"false\"); }"
            )
        return helpers

    def _scan_print(self, stmt: ast.Stmt, ctx: CodegenContext) -> None:
        if isinstance(stmt, ast.ExprStmt):
            self._scan_expr(stmt.expr, ctx)
        elif isinstance(stmt, ast.Let):
            self._scan_expr(stmt.value, ctx)
        elif isinstance(stmt, ast.Assign):
            self._scan_expr(stmt.value, ctx)
        elif isinstance(stmt, ast.Return) and stmt.value:
            self._scan_expr(stmt.value, ctx)
        elif isinstance(stmt, ast.If):
            self._scan_expr(stmt.condition, ctx)
            for inner in stmt.then_body:
                self._scan_print(inner, ctx)
            if stmt.else_body:
                for inner in stmt.else_body:
                    self._scan_print(inner, ctx)
        elif isinstance(stmt, ast.While):
            self._scan_expr(stmt.condition, ctx)
            for inner in stmt.body:
                self._scan_print(inner, ctx)

    def _scan_expr(self, expr: ast.Expr, ctx: CodegenContext) -> None:
        if isinstance(expr, ast.Call) and expr.name == "print" and expr.args:
            arg_type = expr.args[0].ty or ast.Type.FLOAT
            ctx.used_print_types.add(arg_type)
        if isinstance(expr, ast.Binary):
            self._scan_expr(expr.left, ctx)
            self._scan_expr(expr.right, ctx)
        if isinstance(expr, ast.Unary):
            self._scan_expr(expr.expr, ctx)
        if isinstance(expr, ast.Call) and expr.name != "print":
            for arg in expr.args:
                self._scan_expr(arg, ctx)

    def _prototypes(self, program: ast.Program) -> List[str]:
        prototypes = []
        for func in program.functions:
            if func.name == "main":
                prototypes.append("int main(void);")
            else:
                params = ", ".join(self._c_type(p.ty) + " " + p.name for p in func.params) or "void"
                prototypes.append(f"{self._c_type(func.return_type)} {func.name}({params});")
        return prototypes

    def _function(self, func: ast.Function) -> List[str]:
        ctx = CodegenContext()
        lines: List[str] = []
        if func.name == "main":
            lines.append("int main(void) {")
        else:
            params = ", ".join(self._c_type(p.ty) + " " + p.name for p in func.params) or "void"
            lines.append(f"{self._c_type(func.return_type)} {func.name}({params}) {{")
        for param in func.params:
            ctx.declared[param.name] = param.ty
        for stmt in func.body:
            lines.extend(self._statement(stmt, ctx, indent="  "))
        if func.name == "main":
            lines.append("  return 0;")
        lines.append("}")
        return lines

    def _statement(self, stmt: ast.Stmt, ctx: CodegenContext, indent: str) -> List[str]:
        if isinstance(stmt, ast.Let):
            value = self._expr(stmt.value, ctx)
            ty = stmt.annotation or stmt.value.ty or ast.Type.FLOAT
            if stmt.name not in ctx.declared:
                ctx.declared[stmt.name] = ty
                return [f"{indent}{self._c_type(ty)} {stmt.name} = {value};"]
            return [f"{indent}{stmt.name} = {value};"]
        if isinstance(stmt, ast.Assign):
            value = self._expr(stmt.value, ctx)
            return [f"{indent}{stmt.name} = {value};"]
        if isinstance(stmt, ast.Return):
            if stmt.value is None:
                return [f"{indent}return;"]
            value = self._expr(stmt.value, ctx)
            return [f"{indent}return {value};"]
        if isinstance(stmt, ast.If):
            lines = [f"{indent}if ({self._expr(stmt.condition, ctx)}) {{"]
            for inner in stmt.then_body:
                lines.extend(self._statement(inner, ctx, indent + "  "))
            lines.append(f"{indent}}}")
            if stmt.else_body is not None:
                lines.append(f"{indent}else {{")
                for inner in stmt.else_body:
                    lines.extend(self._statement(inner, ctx, indent + "  "))
                lines.append(f"{indent}}}")
            return lines
        if isinstance(stmt, ast.While):
            lines = [f"{indent}while ({self._expr(stmt.condition, ctx)}) {{"]
            for inner in stmt.body:
                lines.extend(self._statement(inner, ctx, indent + "  "))
            lines.append(f"{indent}}}")
            return lines
        if isinstance(stmt, ast.ExprStmt):
            return [f"{indent}{self._expr(stmt.expr, ctx)};"]
        raise TypeError(f"Unknown statement: {stmt}")

    def _expr(self, expr: ast.Expr, ctx: CodegenContext) -> str:
        if isinstance(expr, ast.Number):
            if expr.is_int:
                return str(int(expr.value))
            return str(expr.value)
        if isinstance(expr, ast.Bool):
            return "true" if expr.value else "false"
        if isinstance(expr, ast.Var):
            return expr.name
        if isinstance(expr, ast.Call):
            if expr.name == "print":
                arg = expr.args[0]
                arg_type = arg.ty or ast.Type.FLOAT
                arg_value = self._expr(arg, ctx)
                if arg_type == ast.Type.INT:
                    return f"print_int({arg_value})"
                if arg_type == ast.Type.BOOL:
                    return f"print_bool({arg_value})"
                return f"print_float({arg_value})"
            args = ", ".join(self._expr(arg, ctx) for arg in expr.args)
            return f"{expr.name}({args})"
        if isinstance(expr, ast.Binary):
            left = self._expr(expr.left, ctx)
            right = self._expr(expr.right, ctx)
            return f"({left} {expr.op} {right})"
        if isinstance(expr, ast.Unary):
            value = self._expr(expr.expr, ctx)
            return f"({expr.op}{value})"
        raise TypeError(f"Unknown expression: {expr}")

    def _c_type(self, ty: ast.Type) -> str:
        if ty == ast.Type.INT:
            return "int64_t"
        if ty == ast.Type.FLOAT:
            return "double"
        if ty == ast.Type.BOOL:
            return "bool"
        if ty == ast.Type.VOID:
            return "void"
        raise TypeError(f"Unknown type {ty}")
