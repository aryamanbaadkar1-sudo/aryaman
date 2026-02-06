from __future__ import annotations

from pathlib import Path

from .codegen import CodeGenerator
from .lexer import Lexer
from .optimizer import Optimizer
from .parser import Parser
from .typechecker import TypeChecker


def compile_source(source: str) -> str:
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()
    program = Optimizer().optimize(program)
    TypeChecker(program).check()
    return CodeGenerator().generate(program)


def compile_file(input_path: Path, output_path: Path) -> None:
    source = input_path.read_text(encoding="utf-8")
    output = compile_source(source)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
