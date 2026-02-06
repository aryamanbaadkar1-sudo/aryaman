# Research notes: why NeedleC

This document summarizes why a **serious, auditable compiler** is needed for 2026-era systems work and how NeedleC targets those requirements.

## Observed needs (2026 framing)

1. **Auditable, secure toolchains**
   - Regulated and safety-critical teams need small, reviewable compilers.
2. **Deterministic builds**
   - Output should be stable across machines and CI environments.
3. **C interoperability without C fragility**
   - Keep the portability of C while improving semantic safety.
4. **Fast integration**
   - Compilers must be scriptable and easy to embed in build systems.
5. **Pragmatic optimization**
   - Real-world systems code needs basic optimization passes, not just parsing.

## NeedleC requirements derived from the above

- **Multi-stage pipeline**: lexer → parser → type checker → optimizer → C codegen.
- **Static typing**: `int`, `float`, `bool`, `void` with clear rules and errors.
- **Portable output**: plain C with explicit types (`int64_t`, `double`, `bool`).
- **Deterministic output**: stable formatting and minimal dependencies.
- **Built-in tooling**: consistent printing for numeric and boolean data.

## Non-goals (for now)

- Advanced auto-vectorization
- Full C compatibility
- Garbage collection

## Next steps

- Modules/imports and packaging
- Verified builds (hashable output)
- LLVM backend for more targets
