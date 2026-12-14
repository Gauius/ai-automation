import csv
from collections import Counter
from pathlib import Path

INVENTORY_PATH = Path(__file__).parent / "data" / "inventory.csv"


def load_inventory(path: Path = INVENTORY_PATH) -> list[dict]:
    """Return the inventory as a list of dicts, one per device."""
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    devices = load_inventory()
    print(f"Total devices: {len(devices)}")
    counts = Counter(f"{d['os_name']} {d['os_version']}" for d in devices)
    for os_label, n in sorted(counts.items()):
        print(f"{os_label:<25} {n}")
