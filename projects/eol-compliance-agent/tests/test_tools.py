import tools


def test_query_inventory_windows_10_returns_36_devices():
    assert tools.query_inventory(os_name="Windows 10")["total"] == 36


def test_windows_10_22h2_is_past_eol():
    assert tools.get_os_eol_date("Windows 10", "22H2")["is_past_eol"] is True


def test_unknown_os_returns_error_not_crash():
    result = tools.get_os_eol_date("TempleOS", "1.0")
    assert "error" in result


def test_path_traversal_stays_inside_notices_dir(tmp_path, monkeypatch):
    notices = tmp_path / "output" / "notices"
    monkeypatch.setattr(tools, "NOTICE_DIR", notices)

    result = tools.draft_owner_notice("../../evil", "../Windows 10", 3, "2025-10-14")

    saved = tools.Path(result["saved_to"]).resolve()
    assert saved.is_relative_to(notices.resolve())
    assert saved.exists()
    assert not (tmp_path / "evil.md").exists()
    assert [p.name for p in tmp_path.rglob("*.md")] == [saved.name]
