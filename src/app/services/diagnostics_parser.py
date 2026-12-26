from __future__ import annotations

import re

from ..domain.models import Diagnostic, Severity


FILE_PATTERN = r'(?P<file>"[^"]+"|(?:[A-Za-z]:)?[^\s:()"]+)'
TCC_PATTERN = re.compile(
    rf"(?P<severity>Error|Warning)\s+{FILE_PATTERN}\s+(?P<line>\d+):\s*(?P<msg>.+)",
    re.IGNORECASE,
)
LOCATION_PATTERN = re.compile(
    rf"{FILE_PATTERN}(?::(?P<colon_line>\d+)\b|\((?P<paren_line>\d+)\))"
    r"\s*:?\s*(?P<msg>\S.*)"
)
SEVERITY_PATTERN = re.compile(r"(?:fatal\s+)?(error|warning)\b", re.IGNORECASE)


def parse_diagnostics(output: str) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        tcc_match = TCC_PATTERN.match(line)
        location_match = None if tcc_match else LOCATION_PATTERN.search(line)
        match = tcc_match or location_match
        message = match.group("msg") if match else line
        severity = Severity(tcc_match.group("severity").lower()) if tcc_match else _parse_severity(message)

        if match is None:
            diagnostics.append(Diagnostic(severity=severity, message=message))
            continue

        line_number = (
            tcc_match.group("line")
            if tcc_match
            else match.group("colon_line") or match.group("paren_line")
        )
        diagnostics.append(
            Diagnostic(
                severity=severity,
                message=message,
                file=match.group("file").strip('"').replace("\\", "/"),
                line=int(line_number),
            )
        )

    return diagnostics


def _parse_severity(message: str) -> Severity:
    explicit = SEVERITY_PATTERN.match(message)
    if explicit:
        return Severity(explicit.group(1).lower())

    lower = message.lower()
    if "error" in lower:
        return Severity.ERROR
    if "warning" in lower:
        return Severity.WARNING
    return Severity.INFO
