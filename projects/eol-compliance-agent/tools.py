"""Three tools for the agent (two read-only; one only writes local draft files), plus their Anthropic tool definitions."""

import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from eol_data import EOL_DATES
from inventory import load_inventory

MAX_SAMPLES = 10
NOTICE_DIR = Path(__file__).parent / "output" / "notices"


_MD_LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")  # [text](target) -> text
_URL_RE = re.compile(r"(?i)\b(?:[a-z][a-z0-9+.-]*://|www\.)\S+")


def _clean_text(value) -> str:
    """Make a model-supplied value safe for the notice: no markdown links, URLs or line breaks."""
    text = _MD_LINK_RE.sub(r"\1", str(value))
    text = _URL_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()  # newlines, tabs and runs of spaces become one space


def _safe_filename(*parts: str) -> str:
    """Letters, numbers and dashes only. Slashes, dots and spaces collapse into single dashes."""
    name = "-".join(re.sub(r"[^A-Za-z0-9]+", "-", str(p)).strip("-") for p in parts)
    name = re.sub(r"-{2,}", "-", name).strip("-")
    return name or "notice"


def _write_notice(owner_team: str, os_label: str, text: str) -> Path:
    """Write the notice to a new, uniquely named file inside NOTICE_DIR and return its path."""
    base = NOTICE_DIR.resolve()
    base.mkdir(parents=True, exist_ok=True)
    stem = f"{_safe_filename(owner_team, os_label)}-{datetime.now():%Y%m%d-%H%M%S}"
    for n in range(1, 100):
        path = (base / f"{stem}{'' if n == 1 else f'-{n}'}.md").resolve()
        # Defence in depth: even if sanitising were wrong, never leave the notices folder.
        if not path.is_relative_to(base):
            raise ValueError("Refusing to write outside the notices folder.")
        try:
            with path.open("x", encoding="utf-8") as f:  # "x" = never overwrite an existing draft
                f.write(text + "\n")
            return path
        except FileExistsError:
            continue
    raise OSError("Could not find an unused notice filename.")


def query_inventory(os_name=None, os_version=None, owner_team=None, patched_older_than_days=None) -> dict:
    devices = load_inventory()
    if os_name:
        devices = [d for d in devices if d["os_name"].lower() == os_name.lower()]
    if os_version:
        devices = [d for d in devices if d["os_version"].lower() == os_version.lower()]
    if owner_team:
        devices = [d for d in devices if d["owner_team"].lower() == owner_team.lower()]
    if patched_older_than_days is not None:
        cutoff = date.today() - timedelta(days=patched_older_than_days)
        devices = [d for d in devices if date.fromisoformat(d["last_patch_date"]) < cutoff]

    return {
        "total": len(devices),
        "by_owner_team": dict(Counter(d["owner_team"] for d in devices)),
        "sample_devices": devices[:MAX_SAMPLES],
    }


def get_os_eol_date(os_name: str, os_version: str) -> dict:
    for (name, version), eol in EOL_DATES.items():
        if name.lower() == os_name.lower() and version.lower() == os_version.lower():
            return {
                "os": f"{name} {version}",
                "eol_date": eol,
                "is_past_eol": date.fromisoformat(eol) < date.today(),
            }
    known = sorted(f"{n} {v}" for n, v in EOL_DATES)
    return {"error": f"Unknown OS '{os_name} {os_version}'.", "known_os": known}


def draft_owner_notice(owner_team: str, os_label: str, device_count: int, eol_date: str) -> dict:
    """Saves a markdown draft and returns its text. Never sends anything.

    Facts come from our own data, not from the caller: the team must exist in the inventory, the OS
    must be in the EOL table, and the device count and EOL date are looked up. If the values the
    model passed disagree, they are ignored and the mismatch is reported back.
    """
    devices = load_inventory()
    teams = {d["owner_team"].lower(): d["owner_team"] for d in devices}
    team = teams.get(str(owner_team).strip().lower())
    if team is None:
        return {"error": f"Unknown owner team '{_clean_text(owner_team)}'.", "known_teams": sorted(teams.values())}

    wanted = str(os_label).strip().lower()
    match = next(((n, v, eol) for (n, v), eol in EOL_DATES.items() if f"{n} {v}".lower() == wanted), None)
    if match is None:
        known = sorted(f"{n} {v}" for n, v in EOL_DATES)
        return {"error": f"Unknown OS '{_clean_text(os_label)}'.", "known_os": known}
    os_name, os_version, real_eol = match

    real_count = sum(
        1 for d in devices
        if d["owner_team"] == team and d["os_name"] == os_name and d["os_version"] == os_version
    )
    if real_count == 0:
        return {"error": f"{team} has no devices running {os_name} {os_version}."}

    corrections = []
    try:
        claimed_count = int(device_count)
    except (TypeError, ValueError):
        claimed_count = None
    if claimed_count != real_count:
        corrections.append(f"device_count {_clean_text(device_count)} ignored; inventory says {real_count}")
    if eol_date != real_eol:
        corrections.append(f"eol_date {_clean_text(eol_date)} ignored; EOL table says {real_eol}")

    label = _clean_text(f"{os_name} {os_version}")
    days_past = (date.today() - date.fromisoformat(real_eol)).days
    if days_past > 0:
        ago = f"{days_past} day{'' if days_past == 1 else 's'} ago"
        status = (
            f"{real_count} of your devices run {label}, which reached end of support on "
            f"{_clean_text(real_eol)} ({ago}). "
            f"Please send IT Security an upgrade plan with a target date within 30 days."
        )
    else:
        status = (
            f"{real_count} of your devices run {label}, which reaches end of support on "
            f"{_clean_text(real_eol)}. "
            f"Please plan an upgrade or migration before then, or contact IT Security to discuss options."
        )
    text = f"Hello {_clean_text(team)} team,\n\n{status}\n\n- IT Security"
    path = _write_notice(team, label, text)
    result = {"notice": text, "saved_to": path.name}
    if corrections:
        result["corrections"] = corrections
    return result


TOOLS = [
    {
        "name": "query_inventory",
        "description": (
            "Search the device inventory (read-only). All filters are optional and combined with AND. "
            "Returns the total match count, counts per owner team, and up to 10 sample devices."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "os_name": {"type": "string", "description": "e.g. 'Windows 10', 'Windows 11', 'Windows Server', 'Ubuntu', 'RHEL'"},
                "os_version": {"type": "string", "description": "e.g. '22H2', '2016', '20.04', '7'"},
                "owner_team": {"type": "string", "description": "Owning team name, e.g. 'Blue Heron'"},
                "patched_older_than_days": {"type": "integer", "description": "Only devices whose last patch is older than this many days"},
            },
        },
    },
    {
        "name": "get_os_eol_date",
        "description": "Look up the end-of-support date for an OS version and whether it has already passed (read-only).",
        "input_schema": {
            "type": "object",
            "properties": {
                "os_name": {"type": "string", "description": "e.g. 'Windows Server'"},
                "os_version": {"type": "string", "description": "e.g. '2012 R2'"},
            },
            "required": ["os_name", "os_version"],
        },
    },
    {
        "name": "draft_owner_notice",
        "description": "Draft a short end-of-support notice for a team and save it as a markdown file; it never sends anything. The device count and EOL date are looked up from our data, so values you pass that disagree are ignored.",
        "input_schema": {
            "type": "object",
            "properties": {
                "owner_team": {"type": "string"},
                "os_label": {"type": "string", "description": "e.g. 'Windows 10 22H2'"},
                "device_count": {"type": "integer"},
                "eol_date": {"type": "string", "description": "ISO date, e.g. '2025-10-14'"},
            },
            "required": ["owner_team", "os_label", "device_count", "eol_date"],
        },
    },
]
