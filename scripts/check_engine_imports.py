#!/usr/bin/env python3
"""Import every engine/*.py module on this head."""

from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def module_names() -> list[str]:
    engine_dir = ROOT / "engine"
    if not engine_dir.is_dir():
        raise SystemExit("IMPORT_FAIL engine/ is missing")
    names = [f"engine.{item.name}" for item in pkgutil.iter_modules([str(engine_dir)])]
    if not names:
        raise SystemExit("IMPORT_FAIL no engine modules")
    return sorted(names)


def main() -> None:
    sys.path.insert(0, str(ROOT))
    failed = []
    names = module_names()
    for name in names:
        try:
            importlib.import_module(name)
        except Exception as err:
            failed.append(f"{name}: {type(err).__name__}: {err}")
    if failed:
        print("IMPORT_FAIL")
        print("\n".join(failed))
        raise SystemExit(1)
    print("IMPORT_OK", len(names), "engine modules")


if __name__ == "__main__":
    main()
