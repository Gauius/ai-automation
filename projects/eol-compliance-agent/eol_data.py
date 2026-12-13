"""Local end-of-support table, based on public dates from endoflife.date.

Keys are (os_name, os_version) exactly as they appear in data/inventory.csv.
Dates are ISO strings. Re-check against endoflife.date before relying on them.
"""

EOL_DATES = {
    # Windows client: Enterprise/Education servicing dates
    ("Windows 10", "22H2"): "2025-10-14",
    ("Windows 11", "23H2"): "2026-11-10",
    ("Windows 11", "24H2"): "2027-10-12",
    # Windows Server: end of extended support
    ("Windows Server", "2012 R2"): "2023-10-10",
    ("Windows Server", "2016"): "2027-01-12",
    ("Windows Server", "2019"): "2029-01-09",
    ("Windows Server", "2022"): "2031-10-14",
    # Ubuntu LTS: end of standard support (paid ESM extends further)
    ("Ubuntu", "18.04"): "2023-05-31",
    ("Ubuntu", "20.04"): "2025-05-31",
    ("Ubuntu", "22.04"): "2027-04-01",
    # RHEL: end of maintenance support
    ("RHEL", "7"): "2024-06-30",
    ("RHEL", "8"): "2029-05-31",
}
