from src.app.domain.models import Diagnostic, Severity
from src.app.services.diagnostics_parser import parse_diagnostics


def test_parse_error_line_with_file_and_line() -> None:
    output = "main.c:12: Error: Undefined symbol x"
    diagnostics = parse_diagnostics(output)

    assert len(diagnostics) == 1
    assert diagnostics[0].file == "main.c"
    assert diagnostics[0].line == 12
    assert diagnostics[0].severity.value == "error"


def test_parse_info_line() -> None:
    diagnostics = parse_diagnostics("Compilation complete")
    assert len(diagnostics) == 1
    assert diagnostics[0].severity.value == "info"


def test_parse_warning_with_parenthesized_location() -> None:
    diagnostics = parse_diagnostics("main.c(7): Warning: Possible loss of data")

    assert diagnostics == [
        Diagnostic(Severity.WARNING, "Warning: Possible loss of data", "main.c", 7)
    ]


def test_parse_multiline_tcc_output() -> None:
    output = (
        "Turbo C++ Version 3.00 Copyright (c) Borland International\r\n"
        "\r\n"
        "MAIN.C:\r\n"
        "Warning MAIN.C 5: 'count' is assigned a value that is never used\r\n"
        "Error MAIN.C 12: Undefined symbol 'x' in function main\r\n"
    )

    assert parse_diagnostics(output) == [
        Diagnostic(Severity.INFO, "Turbo C++ Version 3.00 Copyright (c) Borland International"),
        Diagnostic(Severity.INFO, "MAIN.C:"),
        Diagnostic(Severity.WARNING, "'count' is assigned a value that is never used", "MAIN.C", 5),
        Diagnostic(Severity.ERROR, "Undefined symbol 'x' in function main", "MAIN.C", 12),
    ]


def test_normalize_dos_paths_without_losing_the_drive_or_directory() -> None:
    output = "\n".join(
        [
            r"Error D:\LABS/MATH\MAIN.C 12: Undefined symbol 'x'",
            r'D:\LABS\UTIL.C:7: Warning: Possible loss of data',
            r'".\Week 1\helper.cpp"(9): Error: Expression syntax',
        ]
    )

    assert parse_diagnostics(output) == [
        Diagnostic(Severity.ERROR, "Undefined symbol 'x'", "D:/LABS/MATH/MAIN.C", 12),
        Diagnostic(Severity.WARNING, "Warning: Possible loss of data", "D:/LABS/UTIL.C", 7),
        Diagnostic(Severity.ERROR, "Error: Expression syntax", "./Week 1/helper.cpp", 9),
    ]


def test_warning_text_can_mention_error_without_changing_severity() -> None:
    output = "Warning MAIN.C 7: Possible rounding error"

    assert parse_diagnostics(output) == [
        Diagnostic(Severity.WARNING, "Possible rounding error", "MAIN.C", 7)
    ]
