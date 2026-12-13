"""Three READ-ONLY tools for the agent, plus their Anthropic tool definitions."""

from collections import Counter
from datetime import date, timedelta

from eol_data import EOL_DATES
from inventory import load_inventory

MAX_SAMPLES = 10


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
    """Returns notice text only. Never sends anything."""
    text = (
        f"Hello {owner_team} team,\n\n"
        f"{device_count} of your devices run {os_label}, which reaches end of support on {eol_date}. "
        f"Please plan an upgrade or migration before then, or contact IT Security to discuss options.\n\n"
        f"- IT Security"
    )
    return {"notice": text}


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
        "description": "Draft a short end-of-support notice for a team. Returns text only; it never sends anything.",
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
