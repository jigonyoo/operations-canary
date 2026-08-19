from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path


@dataclass(frozen=True)
class CollectedRun:
    run_id: str
    source_type: str
    metadata: dict[str, str]
    fields: list[str]
    rows: list[dict[str, object]]


class ReplayAdapter:
    """Read a saved snapshot. A live adapter would keep this one-method contract."""

    SUFFIXES = {"html": ".html", "csv": ".csv", "json": ".json"}

    def __init__(self, snapshot_root: Path, source_type: str):
        if source_type not in self.SUFFIXES:
            raise ValueError(f"unsupported source type: {source_type}")
        self.snapshot_root = Path(snapshot_root)
        self.source_type = source_type

    def fetch(self, run_id: str) -> bytes:
        path = self.snapshot_root / f"{run_id}{self.SUFFIXES[self.source_type]}"
        return path.read_bytes()


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.metadata: dict[str, str] = {}
        self.headers: list[str] = []
        self.rows: list[list[str]] = []
        self._in_cell = False
        self._cell_parts: list[str] = []
        self._current: list[str] = []
        self._header_row = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        if tag == "meta" and data.get("name", "").startswith("canary-"):
            self.metadata[data["name"].removeprefix("canary-")] = data.get("content") or ""
        if tag == "tr":
            self._current = []
            self._header_row = False
        if tag in {"th", "td"}:
            self._in_cell = True
            self._header_row = self._header_row or tag == "th"
            self._cell_parts = []

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"th", "td"} and self._in_cell:
            self._current.append("".join(self._cell_parts).strip())
            self._in_cell = False
        if tag == "tr" and self._current:
            if self._header_row and not self.headers:
                self.headers = self._current
            else:
                self.rows.append(self._current)


def _parse_html(payload: bytes) -> tuple[dict[str, str], list[str], list[dict[str, object]]]:
    parser = _TableParser()
    parser.feed(payload.decode("utf-8"))
    rows = [dict(zip(parser.headers, row, strict=True)) for row in parser.rows]
    return parser.metadata, parser.headers, rows


def _parse_csv(payload: bytes) -> tuple[dict[str, str], list[str], list[dict[str, object]]]:
    text = payload.decode("utf-8-sig")
    metadata: dict[str, str] = {}
    data_lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("# ") and "=" in line:
            key, value = line[2:].split("=", 1)
            metadata[key] = value
        else:
            data_lines.append(line)
    reader = csv.DictReader(io.StringIO("\n".join(data_lines)))
    return metadata, list(reader.fieldnames or []), [dict(row) for row in reader]


def _parse_json(payload: bytes) -> tuple[dict[str, str], list[str], list[dict[str, object]]]:
    doc = json.loads(payload.decode("utf-8"))
    rows = doc["records"]
    fields = list(rows[0]) if rows else list(doc.get("fields", []))
    return dict(doc["metadata"]), fields, rows


def collect_run(snapshot_root: Path, run_id: str, source_type: str) -> CollectedRun:
    payload = ReplayAdapter(snapshot_root, source_type).fetch(run_id)
    parsers = {"html": _parse_html, "csv": _parse_csv, "json": _parse_json}
    metadata, fields, rows = parsers[source_type](payload)
    return CollectedRun(run_id, source_type, metadata, fields, rows)

