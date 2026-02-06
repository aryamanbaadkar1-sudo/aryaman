# NeedleC

NeedleC is a compact yet **full compiler pipeline** for a C-adjacent systems language aimed at 2026-era needs: auditable toolchains, deterministic builds, and easy embedding into security-sensitive stacks. It is not a toy prototype: the compiler includes parsing, static typing, semantic checks, and optimization before emitting portable C.

## Quick start

```bash
python -m needlec examples/hello.nc -o build/hello.c
cc build/hello.c -o build/hello
./build/hello
```

## Language overview

```needlec
fn main() -> void {
  let x: int = 2 + 3 * 4;
  if (x > 10) {
    print(x);
  } else {
    print(0);
  }
}
```

### Highlights

- Static types: `int`, `float`, `bool`, `void`
- Typed functions and parameters
- Assignments, conditionals, and loops
- Built-in `print` for integers, floats, and booleans
- Compiler pipeline: **lexer → parser → type checker → optimizer → C codegen**

## Project layout

- `src/needlec/` – compiler implementation
- `docs/research.md` – rationale and requirements notes
- `examples/` – sample programs

## Roadmap ideas

- Modules and package imports
- More optimization passes
- LLVM backend
- Verified/checked builds for deterministic output

## License

MIT
