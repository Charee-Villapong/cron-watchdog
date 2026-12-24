"""Notification payload construction (generation only, never sends).

Shadow mode is the default operating mode: detections are recorded in
the payload but ``should_notify`` stays False with an explicit
``"shadow"`` suppression reason.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from watchdog.ledger import LedgerRow, extract_overdue

# Notification texts (single definition; the wording itself is part
# of the behaviour and must not change casually).
TEXT_NO_ANOMALY = "異常なし"
TEXT_NO_ANOMALY_SHADOW = "異常なし（シャドー中につき未送信）"
TEXT_OVERDUE_HEADER = "期限超過を検出しました:"
TEXT_OVERDUE_SHADOW_PREFIX = "期限超過を検出しました（シャドー中につき未送信）: "
TEXT_OVERDUE_LINE_TEMPLATE = "- {name} (周期 {period})"
SUPPRESSED_REASON_SHADOW = "shadow mode: notifications suppressed"


@dataclass(frozen=True)
class NotificationPayload:
    should_notify: bool
    text: str
    suppressed_reason: str | None
    detections: tuple[LedgerRow, ...]


def build_notification(
    rows: Iterable[LedgerRow],
    *,
    shadow_mode: bool = False,
) -> NotificationPayload | None:
    detections = tuple(extract_overdue(rows))
    if shadow_mode:
        if detections:
            names = ", ".join(row.name for row in detections)
            text = f"{TEXT_OVERDUE_SHADOW_PREFIX}{names}"
        else:
            text = TEXT_NO_ANOMALY_SHADOW
        return NotificationPayload(
            should_notify=False,
            text=text,
            suppressed_reason=SUPPRESSED_REASON_SHADOW,
            detections=detections,
        )
    if not detections:
        return NotificationPayload(
            should_notify=False,
            text=TEXT_NO_ANOMALY,
            suppressed_reason=None,
            detections=(),
        )
    lines = [TEXT_OVERDUE_HEADER]
    for row in detections:
        lines.append(
            TEXT_OVERDUE_LINE_TEMPLATE.format(name=row.name, period=row.period)
        )
    return NotificationPayload(
        should_notify=True,
        text="\n".join(lines),
        suppressed_reason=None,
        detections=detections,
    )


def read_notify_flag(path: str | Path) -> bool:
    """Return True only if the flag file explicitly enables notify.

    Missing file or any parse problem means shadow (fail-safe: the
    default is *not* to notify), per design.md section 9.
    """
    target = Path(path)
    if not target.exists():
        return False
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return isinstance(data, dict) and data.get("notify") is True
