"""Filenames that must not be tracked. Shared with CI."""

BLOCKED_NAMES = {".sesskey", "secrets.toml", ".env"}
BLOCKED_PREFIXES = (".env.",)
BLOCKED_SUFFIXES = (".key", ".pem")
ALLOWED_NAMES = {".env.example"}


def is_blocked_filename(name: str) -> bool:
    if name in ALLOWED_NAMES:
        return False
    if name in BLOCKED_NAMES:
        return True
    if name.startswith(BLOCKED_PREFIXES):
        return True
    return name.endswith(BLOCKED_SUFFIXES)
