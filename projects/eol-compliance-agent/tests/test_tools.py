import pytest

import tools


def test_query_inventory_windows_10_returns_36_devices():
    assert tools.query_inventory(os_name="Windows 10")["total"] == 36


def test_windows_10_22h2_is_past_eol():
    assert tools.get_os_eol_date("Windows 10", "22H2")["is_past_eol"] is True


def test_unknown_os_returns_error_not_crash():
    result = tools.get_os_eol_date("TempleOS", "1.0")
    assert "error" in result


@pytest.fixture
def notices(tmp_path, monkeypatch):
    folder = tmp_path / "output" / "notices"
    monkeypatch.setattr(tools, "NOTICE_DIR", folder)
    return folder


def real_team_and_count():
    counts = tools.query_inventory(os_name="Windows 10", os_version="22H2")["by_owner_team"]
    team = next(iter(counts))
    return team, counts[team]


def test_notice_uses_real_count_and_eol_date(notices):
    team, count = real_team_and_count()
    result = tools.draft_owner_notice(team, "Windows 10 22H2", 999, "2099-01-01")
    assert f"{count} of your devices" in result["notice"]
    assert "2025-10-14" in result["notice"] and "2099" not in result["notice"]
    assert len(result["corrections"]) == 2


def test_notice_with_matching_values_has_no_corrections(notices):
    team, count = real_team_and_count()
    result = tools.draft_owner_notice(team, "Windows 10 22H2", count, "2025-10-14")
    assert "corrections" not in result


def test_unknown_team_or_os_is_rejected_and_writes_nothing(notices):
    assert "error" in tools.draft_owner_notice("../../evil", "Windows 10 22H2", 1, "2025-10-14")
    team, _ = real_team_and_count()
    assert "error" in tools.draft_owner_notice(team, "TempleOS 1.0", 1, "2025-10-14")
    assert not notices.exists() or not list(notices.iterdir())


def test_path_traversal_stays_inside_notices_dir(notices, monkeypatch, tmp_path):
    # Even if a hostile team name were in the inventory, the file must stay in the notices folder.
    evil = {"owner_team": "../../evil", "os_name": "Windows 10", "os_version": "22H2"}
    monkeypatch.setattr(tools, "load_inventory", lambda: [evil])

    result = tools.draft_owner_notice("../../evil", "Windows 10 22H2", 1, "2025-10-14")

    saved = result["saved_to"]
    assert saved == tools.Path(saved).name  # a bare filename, no directories
    assert (notices / saved).exists()
    assert [p.name for p in tmp_path.rglob("*.md")] == [saved]  # the only file written anywhere under tmp


def test_text_fields_are_stripped_of_newlines_urls_and_links(notices, monkeypatch):
    evil = {
        "owner_team": "Red\nTeam [click](http://bad.example/x) see https://evil.example/p www.evil.example",
        "os_name": "Windows 10", "os_version": "22H2",
    }
    monkeypatch.setattr(tools, "load_inventory", lambda: [evil])
    result = tools.draft_owner_notice(evil["owner_team"], "Windows 10 22H2", 1, "2025-10-14")
    first_line = result["notice"].splitlines()[0]
    assert first_line == "Hello Red Team click see team,"
    for bad in ("http", "evil.example", "]("):
        assert bad not in result["notice"]


def test_notice_filenames_are_unique(notices):
    team, count = real_team_and_count()
    a = tools.draft_owner_notice(team, "Windows 10 22H2", count, "2025-10-14")["saved_to"]
    b = tools.draft_owner_notice(team, "Windows 10 22H2", count, "2025-10-14")["saved_to"]
    assert a != b
    assert len(list(notices.iterdir())) == 2


def _fake_world(monkeypatch, eol):
    monkeypatch.setattr(tools, "EOL_DATES", {("Windows 10", "22H2"): eol.isoformat()})
    device = {"owner_team": "Blue Heron", "os_name": "Windows 10", "os_version": "22H2"}
    monkeypatch.setattr(tools, "load_inventory", lambda: [device])


def test_notice_for_past_eol_says_reached_with_days_and_30_day_plan(notices, monkeypatch):
    eol = tools.date.today() - tools.timedelta(days=45)
    _fake_world(monkeypatch, eol)
    text = tools.draft_owner_notice("Blue Heron", "Windows 10 22H2", 1, eol.isoformat())["notice"]
    assert f"reached end of support on {eol.isoformat()} (45 days ago)" in text
    assert "upgrade plan with a target date within 30 days" in text
    assert "reaches" not in text


def test_notice_for_future_eol_says_reaches(notices, monkeypatch):
    eol = tools.date.today() + tools.timedelta(days=90)
    _fake_world(monkeypatch, eol)
    text = tools.draft_owner_notice("Blue Heron", "Windows 10 22H2", 1, eol.isoformat())["notice"]
    assert f"reaches end of support on {eol.isoformat()}." in text
    assert "days ago" not in text and "reached" not in text


def test_string_device_count_is_compared_as_int(notices):
    team, count = real_team_and_count()
    result = tools.draft_owner_notice(team, "Windows 10 22H2", str(count), "2025-10-14")
    assert "corrections" not in result
    bad = tools.draft_owner_notice(team, "Windows 10 22H2", "many", "2025-10-14")
    assert any("device_count" in c for c in bad["corrections"])


def test_saved_to_is_only_the_filename(notices):
    team, count = real_team_and_count()
    saved = tools.draft_owner_notice(team, "Windows 10 22H2", count, "2025-10-14")["saved_to"]
    assert saved == tools.Path(saved).name
    assert (notices / saved).exists()
