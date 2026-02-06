from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Type(Enum):
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    VOID = "void"

    def __str__(self) -> str:
        return self.value


@dataclass
class Program:
    functions: List[Function]


@dataclass
class Param:
    name: str
    ty: Type


@dataclass
class Function:
    name: str
    params: List[Param]
    return_type: Type
    body: List[Stmt]


class Stmt:
    pass


@dataclass
class Let(Stmt):
    name: str
    annotation: Optional[Type]
    value: Expr


@dataclass
class Assign(Stmt):
    name: str
    value: Expr


@dataclass
class Return(Stmt):
    value: Optional[Expr]


@dataclass
class If(Stmt):
    condition: Expr
    then_body: List[Stmt]
    else_body: Optional[List[Stmt]]


@dataclass
class While(Stmt):
    condition: Expr
    body: List[Stmt]


@dataclass
class ExprStmt(Stmt):
    expr: Expr


class Expr:
    ty: Optional[Type] = None


@dataclass
class Number(Expr):
    value: float
    is_int: bool
    ty: Optional[Type] = None


@dataclass
class Bool(Expr):
    value: bool
    ty: Optional[Type] = None


@dataclass
class Var(Expr):
    name: str
    ty: Optional[Type] = None


@dataclass
class Call(Expr):
    name: str
    args: List[Expr]
    ty: Optional[Type] = None


@dataclass
class Binary(Expr):
    left: Expr
    op: str
    right: Expr
    ty: Optional[Type] = None


@dataclass
class Unary(Expr):
    op: str
    expr: Expr
    ty: Optional[Type] = None
