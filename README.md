# OCR Compiler

OCR Compiler is a Python command-line project that will compile OCR Reference Language
(`.ocr`) source files into Python (`.py`) files.

## Current status

The repository currently contains the Sprint 1 CLI and file-management implementation:

- `src/cli.py` parses commands and the `--init`, `--out`, and source-file arguments.
- `src/file_manager.py` validates `.ocr` files, resolves output paths, and reads/writes files.
- `src/lexer.py` is reserved for the lexer but is currently empty.
- `tests/test_cli_and_files.py` covers file validation, helpers, and CLI behavior.

The compiler workflow is still a placeholder. Lexing, parsing, code generation, and
written generated output have not been implemented yet.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Usage

Create a starter OCR file:

```bash
python -m src.cli --init example.ocr
```

Compile it:

```bash
python -m src.cli example.ocr
python -m src.cli example.ocr -o build/example.py
```

The compile command currently validates and reads the source and reports the resolved
output path. It does not generate output code yet.

## Tests

```bash
pytest -q
```