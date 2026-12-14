import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

COUNT = 500
OLD_FRACTION = 0.20  # share of devices with last_patch_date older than 90 days
REFERENCE_DATE = date(2026, 12, 13)  # fixed so the output is repeatable

OS_CHOICES = [
    ("Windows 10", "22H2"),
    ("Windows 11", "23H2"),
    ("Windows 11", "24H2"),
    ("Windows Server", "2012 R2"),
    ("Windows Server", "2016"),
    ("Windows Server", "2019"),
    ("Windows Server", "2022"),
    ("Ubuntu", "18.04"),
    ("Ubuntu", "20.04"),
    ("Ubuntu", "22.04"),
    ("RHEL", "7"),
    ("RHEL", "8"),
]

TEAMS = [
    "Blue Heron", "Copper Fox", "Silver Otter", "Amber Finch",
    "Jade Lynx", "Iron Wren", "Coral Badger", "Onyx Crane",
]

LOCATIONS = ["Northvale", "Eastport", "Southmere", "Westbrook"]

PREFIX = {"Windows 10": "WIN10", "Windows 11": "WIN11", "Windows Server": "SRV", "Ubuntu": "UBU", "RHEL": "RHEL"}


def main() -> None:
    old_ids = set(random.sample(range(COUNT), int(COUNT * OLD_FRACTION)))
    rows = []
    for i in range(COUNT):
        os_name, os_version = random.choice(OS_CHOICES)
        days_ago = random.randint(91, 400) if i in old_ids else random.randint(0, 90)
        rows.append({
            "device_id": f"DEV-{i + 1:04d}",
            "hostname": f"{PREFIX[os_name]}-{random.choice(LOCATIONS)[:3].upper()}-{i + 1:04d}",
            "os_name": os_name,
            "os_version": os_version,
            "last_patch_date": (REFERENCE_DATE - timedelta(days=days_ago)).isoformat(),
            "owner_team": random.choice(TEAMS),
            "location": random.choice(LOCATIONS),
        })

    out = Path(__file__).parent / "data" / "inventory.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} devices to {out}")


if __name__ == "__main__":
    main()
