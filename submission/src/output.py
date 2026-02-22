from __future__ import annotations

from datetime import datetime, timezone
import json
from pydantic import BaseModel


class Report(BaseModel):
    generated_at: str
    tool_version: str
    total_providers_scanned: int
    total_providers_flagged: int
    signal_counts: dict
    flagged_providers: list


def build_minimal_report(signal_counts: dict, flagged_providers: list, total_scanned: int) -> dict:
    return Report(
        generated_at=datetime.now(timezone.utc).isoformat(),
        tool_version="0.1.0",
        total_providers_scanned=total_scanned,
        total_providers_flagged=len(flagged_providers),
        signal_counts=signal_counts,
        flagged_providers=flagged_providers,
    ).model_dump()


def write_report(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
