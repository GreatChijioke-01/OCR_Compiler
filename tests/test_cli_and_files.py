from __future__ import annotations

from pathlib import Path
import pytest

from src import cli, file_manager


def test_validate_source_file_valid(tmp_path: Path) -> None:
    # Create a temporary .ocr file inside pytest's isolated temp directory
    ocr_file = tmp_path / "program.ocr"
    ocr_file.write_text('print("hi")\n', encoding="utf-8")

    # Confirm a valid .ocr file passes validation and returns as a Path
    validated = file_manager.validate_source_file(ocr_file)
    assert validated == ocr_file


def test_validate_source_file_missing(tmp_path: Path) -> None:
    # Point to a path that does not exist on disk
    missing = tmp_path / "does_not_exist.ocr"

    # Confirm missing source files raise FileNotFoundError
    with pytest.raises(FileNotFoundError):
        file_manager.validate_source_file(missing)


def test_validate_source_file_directory_raises(tmp_path: Path) -> None:
    # Create a directory named like a file to test non-file rejection
    folder = tmp_path / "not_a_file.ocr"
    folder.mkdir()

    # Confirm directories are rejected with ValueError
    with pytest.raises(ValueError):
        file_manager.validate_source_file(folder)


def test_validate_source_file_wrong_extension_raises(tmp_path: Path) -> None:
    # Create a file with a non-.ocr extension
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("hello", encoding="utf-8")

    # Confirm non-.ocr extensions are rejected with ValueError
    with pytest.raises(ValueError):
        file_manager.validate_source_file(txt_file)


def test_resolve_output_path_default_and_custom(tmp_path: Path) -> None:
    source = tmp_path / "sample.ocr"
    custom = tmp_path / "custom_output.py"

    # When no output path is given, default to swapping .ocr for .py
    assert file_manager.resolve_output_path(source, None) == tmp_path / "sample.py"
    # When a custom -o / --out path is given, preserve that path
    assert file_manager.resolve_output_path(source, custom) == custom


def test_init_and_read_write_helpers(tmp_path: Path) -> None:
    # Test creating a starter file inside a nested folder that doesn't exist yet
    starter = tmp_path / "nested" / "starter.ocr"
    created = file_manager.init_ocr_file(starter)

    assert created == starter
    assert starter.exists()
    # Verify the written starter text matches the expected default template
    assert file_manager.read_source_file(starter) == file_manager.DEFAULT_STARTER_OCR

    # Running --init / init_ocr_file again on an existing file should fail safely
    with pytest.raises(FileExistsError):
        file_manager.init_ocr_file(starter)

    # Test writing UTF-8 output to a new nested directory and reading it back
    out_file = tmp_path / "out" / "result.py"
    written = file_manager.write_output_file(out_file, 'print("done")\n')
    assert written == out_file
    assert out_file.read_text(encoding="utf-8") == 'print("done")\n'


def test_cli_init_and_compile_flow(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Simulate running `cli --init <path>` and capture stdout/stderr via capsys
    init_target = tmp_path / "hello.ocr"
    exit_code = cli.main(["--init", str(init_target)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert init_target.exists()
    assert "Created starter file" in captured.out

    # Simulate running the compiler CLI with a custom -o output path
    custom_out = tmp_path / "build" / "hello.py"
    compile_code = cli.main([str(init_target), "-o", str(custom_out)])
    compile_out = capsys.readouterr()

    assert compile_code == 0
    assert str(custom_out) in compile_out.out


def test_cli_missing_file_returns_error_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Simulate passing a non-existent file to the CLI
    missing = tmp_path / "missing.ocr"
    exit_code = cli.main([str(missing)])
    captured = capsys.readouterr()

    # Expect clean error exit code 1 and an error message on stderr
    assert exit_code == 1
    assert "Error:" in captured.err


def test_cli_no_args_exits_with_usage_error() -> None:
    # Calling CLI with no arguments triggers argparse's usage error (SystemExit code 2)
    with pytest.raises(SystemExit) as exc_info:
        cli.main([])

    assert exc_info.value.code == 2
