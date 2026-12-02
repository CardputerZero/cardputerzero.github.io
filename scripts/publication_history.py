"""Track when approved packages actually enter a published store registry."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
from pathlib import Path
from typing import Any


REGISTRY_ID = "cardputerzero-appstore"
HISTORY_FILENAME = "publication-history.json"


def utc_timestamp(value: str) -> str:
    date = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError(f"publication timestamp lacks timezone: {value!r}")
    return date.astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def record_publications(registry: dict[str, Any], history: dict[str, Any], timestamp: str) -> None:
    """Record first appearance and binary updates, ignoring submitter dates.

    The history lives alongside the registry and is committed atomically with
    it, including records for previously withdrawn apps. A repeat sync, a
    listing-only edit, or a temporary withdrawal cannot reset the first date.
    """
    if registry.get("registry_id") != REGISTRY_ID:
        return  # The prototype registry contained unapproved/mock apps.
    timestamp = utc_timestamp(timestamp)
    for app in registry["apps"]:
        download = app.get("download") or {}
        package = download.get("package")
        review = app.get("review") or {}
        approved = review.get("status") == "approved"
        if not approved or download.get("type") != "deb" or not package:
            app["published_at"] = app["updated_at"] = ""
            continue

        version = str(app.get("version") or "")
        checksum = str(download.get("sha256") or "")
        previous = history.get(package)
        if previous is None:
            previous = {"published_at": timestamp, "updated_at": timestamp}
        elif (version != previous["version"] or
              (checksum and previous["sha256"] and checksum != previous["sha256"])):
            previous["updated_at"] = timestamp
        previous.update(version=version, sha256=checksum)
        history[package] = previous
        app["published_at"] = previous["published_at"]
        app["updated_at"] = previous["updated_at"]


def bootstrap_history(repo: Path) -> dict[str, Any]:
    """Reconstruct historical publication dates from committed main snapshots.

    First-parent traversal excludes unpublished PR branches. Commit timestamps
    are used for migration, rather than the historically unreliable date fields
    inside each snapshot. Do not silently bootstrap from a shallow checkout.
    """
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True)

    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise ValueError("full registry history is required for publication date migration")
    commits = git("log", "--first-parent", "--reverse", "--format=%H%x09%cI", "--", "generated/registry.json")
    history: dict[str, Any] = {}
    for entry in commits.splitlines():
        sha, timestamp = entry.split("\t", 1)
        snapshot = json.loads(git("show", f"{sha}:generated/registry.json"))
        record_publications(snapshot, history, timestamp)
    return history


def load_history(path: Path, repo: Path) -> dict[str, Any]:
    if not path.exists():
        return bootstrap_history(repo)
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("packages"), dict):
        raise ValueError("invalid publication history; refusing to reset publication dates")
    for package, record in data["packages"].items():
        if not isinstance(record, dict) or not all(
            isinstance(record.get(key), str) for key in ("published_at", "updated_at", "version", "sha256")
        ):
            raise ValueError(f"invalid publication history for {package}")
        utc_timestamp(record["published_at"])
        utc_timestamp(record["updated_at"])
    return data["packages"]
