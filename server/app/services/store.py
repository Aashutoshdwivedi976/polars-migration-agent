"""Runs are folders: ``runs/<id>/run.json`` plus each round's module and outputs."""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from app.schemas import Run


class RunStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def folder(self, run_id: str) -> Path:
        return self.root / run_id


    def save(self, run: Run) -> None:
        folder = self.folder(run.id)
        folder.mkdir(parents=True, exist_ok=True)

        # Use a unique temporary file for each save operation.
        tmp = folder / f"run.{os.getpid()}.{threading.get_ident()}.tmp"
        destination = folder / "run.json"

        try:
            tmp.write_text(run.model_dump_json(indent=2), encoding="utf-8")

            # Windows can temporarily deny file replacement.
            for attempt in range(5):
                try:
                    os.replace(tmp, destination)
                    return
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.1 * (attempt + 1))
        finally:
            # Clean up only this save operation's temporary file.
            if tmp.exists():
                tmp.unlink()

    def load(self, run_id: str) -> Run | None:
        path = self.folder(run_id) / "run.json"
        if not path.exists():
            return None
        return Run.model_validate_json(path.read_text(encoding="utf-8"))

    def list(self) -> list[dict]:
        out = []
        if not self.root.exists():
            return out
        for path in sorted(self.root.glob("*/run.json"), reverse=True):
            data = json.loads(path.read_text(encoding="utf-8"))
            out.append(
                {
                    "id": data["id"],
                    "created": data["created"],
                    "provider": data["provider"],
                    "status": data["status"],
                    "phase": data.get("phase", ""),
                    "rounds": len(data.get("rounds", [])),
                    "sample_rows": data["sample_rows"],
                    "full_rows": data.get("full_rows"),
                    "impact": data.get("impact"),
                }
            )
        return out
