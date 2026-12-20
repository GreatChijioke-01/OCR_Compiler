from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src import file_manager, lexer

def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the OCR compiler CLI."""
    parser = argparse.ArgumentParser(
        prog="ocr-compiler",
        description="Compile OCR Reference Language (.ocr) files into Python (.py).",
    )
    parser.add_argument(
        "source_file",
        nargs="?",
        help="Path to the .ocr source file to compile",
    )
    parser.add_argument(
        "-o",
        "--out",
        dest="output_file",
        help="Custom output path for the generated .py file",
    )
    parser.add_argument(
        "--init",
        metavar="TARGET",
        help="Create a starter .ocr file at TARGET and exit",
    )

    return parser

def main(argv: list[str] | None = None) -> int:
    """Main entry point for the OCR compiler CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.init:
            created_path = file_manager.init_ocr_file(args.init)
            print(f"Created starter file: {created_path}")
            return 0

        if not args.source_file:
            parser.error("provide a source_file or use --init TARGET")

        source_path = file_manager.validate_source_file(args.source_file)
        output_path = file_manager.resolve_output_path(source_path, args.output_file)
        source_code = file_manager.read_source_file(source_path)

        # Lexer
        tokens, error = lexer.Lexer(str(source_path), source_code).make_tokens()
        if error is not None:
            print(error.as_string(), file=sys.stderr)
            return 1

        # Sprint 2 Placeholder for parser/codegen.....
        print(f"Validated {source_path} ({len(source_code)} chars) -> {output_path}")
        return 0

    except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
