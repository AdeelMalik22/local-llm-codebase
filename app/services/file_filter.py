from pathlib import Path

from app.config import ALLOWED_EXTENSIONS, EXCLUDED_DIRS, MAX_FILE_SIZE_BYTES


def should_skip_dir(dir_name: str) -> bool:
    return dir_name in EXCLUDED_DIRS


def is_supported_file(file_path: Path) -> bool:
    return file_path.suffix.lower() in ALLOWED_EXTENSIONS


def is_reasonable_size(file_path: Path) -> bool:
    try:
        return file_path.stat().st_size <= MAX_FILE_SIZE_BYTES
    except OSError:
        return False


def should_include_file(file_path: Path) -> tuple[bool, str]:
    if not is_supported_file(file_path):
        return False, "unsupported_extension"
    if not is_reasonable_size(file_path):
        return False, "file_too_large_or_unreadable"
    return True, "ok"

