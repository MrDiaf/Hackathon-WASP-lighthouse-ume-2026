from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePath
from typing import Iterable

from fastapi import UploadFile


MAX_FILE_SIZE_BYTES = 512 * 1024
MAX_FILES = 12

# Keep the upload surface intentionally small: llmSHAP works on readable text
# chunks here, not arbitrary binary assets.
ALLOWED_EXTENSIONS = {
    ".cfg",
    ".css",
    ".go",
    ".html",
    ".ini",
    ".java",
    ".js",
    ".json",
    ".jsx",
    ".md",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".sh",
    ".sql",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
}


@dataclass(frozen=True)
class ParsedFile:
    """Normalized text file passed from the upload layer to the analyzer."""

    name: str
    content: str
    size_bytes: int
    line_count: int


async def parse_uploads(files: Iterable[UploadFile]) -> list[ParsedFile]:
    """Validate uploaded files and decode them into safe text payloads."""
    uploads = list(files)
    if not uploads:
        raise ValueError("Upload at least one readable source or test file.")
    if len(uploads) > MAX_FILES:
        raise ValueError(f"Upload at most {MAX_FILES} files per analysis.")

    parsed: list[ParsedFile] = []
    seen_names: dict[str, int] = {}
    for upload in uploads:
        filename = _safe_filename(upload.filename)
        extension = PurePath(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError(f"{filename} is not a supported text/code file type.")

        payload = await upload.read()
        if not payload:
            raise ValueError(f"{filename} is empty.")
        if len(payload) > MAX_FILE_SIZE_BYTES:
            max_kb = MAX_FILE_SIZE_BYTES // 1024
            raise ValueError(f"{filename} is larger than {max_kb} KB.")

        text = payload.decode("utf-8", errors="replace")
        if _looks_binary(text):
            raise ValueError(f"{filename} looks like a binary file.")

        # Duplicate basenames are common when users upload files from different
        # folders; llmSHAP feature keys still need to stay unique.
        name = _unique_name(filename, seen_names)
        parsed.append(
            ParsedFile(
                name=name,
                content=text,
                size_bytes=len(payload),
                line_count=max(1, text.count("\n") + 1),
            )
        )

    return parsed


def _safe_filename(filename: str | None) -> str:
    """Drop directory components so uploaded paths cannot affect local paths."""
    name = PurePath(filename or "uploaded.txt").name.strip()
    if not name:
        return "uploaded.txt"
    return name


def _unique_name(filename: str, seen_names: dict[str, int]) -> str:
    count = seen_names.get(filename, 0) + 1
    seen_names[filename] = count
    if count == 1:
        return filename

    path = PurePath(filename)
    stem = path.stem or "file"
    suffix = path.suffix
    return f"{stem}-{count}{suffix}"


def _looks_binary(text: str) -> bool:
    """Detect obvious binary uploads after UTF-8 replacement decoding."""
    if "\x00" in text:
        return True
    if not text:
        return False
    replacement_ratio = text.count("\ufffd") / len(text)
    return replacement_ratio > 0.05
