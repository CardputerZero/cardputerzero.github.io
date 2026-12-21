#!/usr/bin/env python3
"""Generate CardputerZero AppStore registry files from Debian Packages metadata."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import quote

from publication_history import HISTORY_FILENAME, load_history, record_publications

NAMESPACE_CZ = uuid.UUID("c4d70000-a770-4000-8000-000000000000")
RAW_PACKAGE_BASE = "https://raw.githubusercontent.com/CardputerZero/packages/main/pool/main"
SUPPORTED_LOCALES = ["zh-CN", "en", "ja"]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def make_uuid(pkg_name: str) -> str:
    """Fallback for a package whose meta.json carries no pinned uuid.

    Derived from the package name only — the old formula mixed in the deb's
    sha256, so an app's identity changed on every release. All published
    packages now pin their uuid in meta.json; this covers future gaps.
    """
    return str(uuid.uuid5(NAMESPACE_CZ, pkg_name))


def compare_versions(left: str, right: str) -> int:
    for relation, value in (("gt", 1), ("lt", -1)):
        result = subprocess.run(["dpkg", "--compare-versions", left, relation, right])
        if result.returncode == 0:
            return value
        if result.returncode != 1:
            raise ValueError(f"invalid Debian versions: {left!r}, {right!r}")
    return 0


def parse_packages(path: Path) -> dict[str, dict[str, str]]:
    packages: dict[str, dict[str, str]] = {}
    current: dict[str, str] = {}
    current_key = ""

    def commit() -> None:
        if "Package" not in current:
            return
        pkg = current["Package"]
        version = current.get("Version")
        if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]+", pkg) or not version:
            raise ValueError(f"invalid Packages entry: {pkg!r}")
        if pkg not in packages or compare_versions(version, packages[pkg]["Version"]) > 0:
            packages[pkg] = dict(current)

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if not raw_line:
            commit()
            current = {}
            current_key = ""
            continue
        if raw_line.startswith(" ") and current_key:
            current[current_key] = current[current_key] + "\n" + raw_line[1:]
            continue
        if ": " in raw_line:
            current_key, value = raw_line.split(": ", 1)
            current[current_key] = value
    commit()
    return packages


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def list_value(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value if str(item)]
    if isinstance(value, str) and value:
        return [value]
    return []


def resolve_asset_ref(pkg_name: str, ref: str, kind: str) -> str:
    """Map a meta.json asset reference onto the pool directory layout.

    czdev copies store assets into pool/main/<pkg>/ with a flat, normalized
    layout — the icon at <pkg-dir>/<basename> and screenshots under
    <pkg-dir>/screenshots/<basename> — but meta.json keeps the *source repo*
    relative paths (e.g. "share/images/foo.png", "packaging/icon.png",
    "store/screenshots/a.png"), which do not exist under pool/. Resolving by
    basename against the pool layout is therefore the reliable rule.
    Absolute URLs and site-local "assets/" refs (used by overrides) pass
    through untouched.
    """
    if not ref:
        return ""
    if ref.startswith(("http://", "https://")):
        return ref
    # Site-local refs (used by registry-overrides.json) pass through, but only
    # when the file actually exists in this repo — meta.json source paths can
    # coincidentally start with "assets/" too (e.g. "assets/images/foo.png").
    if ref.startswith("assets/") and Path(ref).exists():
        return ref
    basename = quote(ref.rstrip("/").rsplit("/", 1)[-1])
    if kind == "icon":
        return f"{RAW_PACKAGE_BASE}/{pkg_name}/{basename}"
    return f"{RAW_PACKAGE_BASE}/{pkg_name}/screenshots/{basename}"


def normalize_assets(pkg_name: str, meta: dict[str, Any]) -> dict[str, Any]:
    assets = meta.get("assets") if isinstance(meta.get("assets"), dict) else {}
    icon = str(assets.get("icon") or meta.get("icon") or "")
    screenshots = list_value(assets.get("screenshots") or meta.get("screenshots"))
    return {
        "icon": resolve_asset_ref(pkg_name, icon, "icon"),
        "screenshots": [resolve_asset_ref(pkg_name, item, "screenshot") for item in screenshots],
    }


MAINTAINER_RE = re.compile(r"^\s*(.*?)\s*<([^>]+)>\s*$")
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([a-z0-9](?:[a-z0-9-]*[a-z0-9])?)@users\.noreply\.github\.com$", re.IGNORECASE)


def author_from_maintainer(maintainer: str) -> dict[str, str]:
    """Derive an author object from the APT Maintainer field.

    czdev-generated meta.json has no author section, but the package's
    Maintainer field ("Name <email>") is validated against the submitter's
    GitHub identity, so it is a trustworthy source. GitHub noreply addresses
    also yield the login.
    """
    match = MAINTAINER_RE.match(maintainer or "")
    if not match:
        return {}
    display_name, email = match.group(1).strip(), match.group(2).strip()
    author: dict[str, str] = {}
    noreply = NOREPLY_RE.match(email)
    if noreply:
        author["github"] = noreply.group(1)
    if display_name:
        author["display_name"] = display_name
    elif noreply:
        author["display_name"] = noreply.group(1)
    return author


def build_app(pkg_name: str, pkg_info: dict[str, str], meta: dict[str, Any]) -> dict[str, Any]:
    sha256 = pkg_info.get("SHA256", "")
    filename = pkg_info.get("Filename", "")
    # Filename may be an absolute URL (the .deb is served from a GitHub Release)
    # or a legacy in-repo path. Use absolute URLs verbatim; otherwise resolve
    # against the packages repo's raw content.
    if filename.startswith(("http://", "https://")):
        download_url = filename
    else:
        download_url = f"https://github.com/CardputerZero/packages/raw/main/{filename}"
    assets = normalize_assets(pkg_name, meta)
    locales = meta.get("locales") if isinstance(meta.get("locales"), dict) else {}
    i18n = meta.get("i18n") if isinstance(meta.get("i18n"), dict) else {}
    if not locales and i18n:
        locales = i18n
    if not i18n and locales:
        i18n = locales
    review = meta.get("review") if isinstance(meta.get("review"), dict) else {}
    review_status = str(meta.get("review_status") or review.get("status") or "approved")
    review = {**review, "status": review_status}

    app = {
        "uuid": str(meta.get("uuid") or make_uuid(pkg_name)),
        # No fallback: an invented code (the old pkg_name[:4]) collided five
        # ways and could shadow a real one. Submission CI requires the field;
        # an app without one simply is not reachable by code.
        "share_code": str(meta.get("share_code") or ""),
        "title": str(meta.get("title") or pkg_name),
        "summary": str(meta.get("summary") or ""),
        "description": str(meta.get("description") or pkg_info.get("Description") or ""),
        "locales": locales,
        "i18n": i18n,
        "categories": list_value(meta.get("categories")),
        "author": (meta.get("author") if isinstance(meta.get("author"), dict) and meta.get("author") else None)
                  or author_from_maintainer(pkg_info.get("Maintainer", "")),
        "version": pkg_info.get("Version", ""),
        "published_at": "",
        "updated_at": "",
        "review": review,
        "license": str(meta.get("license") or ""),
        "source_repo": str(meta.get("source_repo") or ""),
        "download": {
            "type": "deb",
            "package": pkg_name,
            "url": download_url,
            "md5": pkg_info.get("MD5sum", ""),
            "sha256": sha256,
            "size": int(pkg_info.get("Size", 0) or 0),
        },
        "depends": pkg_info.get("Depends", ""),
        "permissions": meta.get("permissions") if isinstance(meta.get("permissions"), dict) else {},
        "risk_flags": list_value(meta.get("risk_flags")),
        "assets": assets,
        "icon": assets["icon"],
        "screenshots": assets["screenshots"],
    }
    return app


def preserve_install_stats(registry: dict[str, Any], apps: list[dict[str, Any]], previous: dict[str, Any]) -> None:
    """Reuse only the stats written by refresh-install-stats, keyed by package across releases."""
    if (previous.get("registry_id") != registry["registry_id"]
            or previous.get("schema_version") != registry["schema_version"]
            or "install_stats" not in previous):
        return  # No statistics snapshot yet.

    stats = previous["install_stats"]
    if (not isinstance(stats, dict) or stats.get("schema_version") != 1
            or not isinstance(stats.get("as_of"), str) or not stats["as_of"]):
        raise ValueError("invalid install_stats in previous registry")
    counts = {}
    for app in previous["apps"]:
        package = app["download"]["package"]
        count = app.get("install_count")
        if type(count) is not int or count < 0 or package in counts:
            raise ValueError(f"invalid or duplicate install count for {package}")
        counts[package] = count

    registry["install_stats"] = stats
    for app in apps:
        app["install_count"] = counts.get(app["download"]["package"], 0)


def build_registry(packages_path: Path, meta_dir: Path, overrides_path: Path, publication_history: dict[str, Any],
                   *, previous: dict[str, Any] | None = None) -> dict[str, Any]:
    packages = parse_packages(packages_path)
    overrides = read_json(overrides_path, {})
    generated_at = now_iso()
    apps = []
    for pkg_name, pkg_info in sorted(packages.items()):
        meta_path = meta_dir / f"{pkg_name}.json"
        if not meta_path.is_file():
            raise ValueError(f"missing meta.json for {pkg_name}; refusing to publish a partial registry")
        meta = read_json(meta_path, {})
        if not isinstance(meta, dict) or not meta:
            raise ValueError(f"invalid meta.json for {pkg_name}; refusing to publish a partial registry")
        override = overrides.get(pkg_name, {}) if isinstance(overrides, dict) else {}
        if isinstance(override, dict):
            meta = deep_merge(meta, override)
        apps.append(build_app(pkg_name, pkg_info, meta))

    # Share codes and titles are user-facing lookup keys; submission CI
    # enforces their uniqueness, and the registry refuses to publish a
    # conflicting state rather than silently shipping ambiguous lookups.
    seen_codes: dict[str, str] = {}
    seen_titles: dict[str, str] = {}
    conflicts = []
    for app in apps:
        pkg = app["download"]["package"]
        code = app["share_code"].strip().upper()
        if code:
            if code in seen_codes:
                conflicts.append(f"share_code {app['share_code']!r}: {seen_codes[code]} vs {pkg}")
            seen_codes[code] = pkg
        title = re.sub(r"\s+", " ", app["title"]).strip().casefold()
        if title:
            if title in seen_titles:
                conflicts.append(f"title {app['title']!r}: {seen_titles[title]} vs {pkg}")
            seen_titles[title] = pkg
    if conflicts:
        raise SystemExit("registry uniqueness violated:\n  " + "\n  ".join(conflicts))

    registry = {
        "schema_version": 2,
        "generated_at": generated_at,
        "registry_id": "cardputerzero-appstore",
        "device_targets": ["CardputerZero"],
        "i18n": {
            "default_locale": "en",
            "fallback_locale": "en",
            "supported_locales": SUPPORTED_LOCALES,
        },
    }
    if previous is not None:
        preserve_install_stats(registry, apps, previous)
    registry["apps"] = apps
    record_publications(registry, publication_history, generated_at)
    return registry


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packages", type=Path, required=True)
    parser.add_argument("--meta-dir", type=Path, required=True)
    parser.add_argument("--overrides", type=Path, default=Path("registry-overrides.json"))
    parser.add_argument("--out", type=Path, default=Path("generated"))
    args = parser.parse_args()

    history_path = args.out / HISTORY_FILENAME
    history = load_history(history_path, Path(__file__).resolve().parents[1])
    previous = read_json(args.out / "registry.json", None)
    registry = build_registry(args.packages, args.meta_dir, args.overrides, history, previous=previous)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in ("registry.json", "registry-index.json"):
        (args.out / name).write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    history_path.write_text(json.dumps({"schema_version": 1, "packages": history}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Generated registry with {len(registry['apps'])} app(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
