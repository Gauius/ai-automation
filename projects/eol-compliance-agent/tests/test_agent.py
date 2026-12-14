import json
from types import SimpleNamespace

import pytest

import agent


def text(s):
    return SimpleNamespace(type="text", text=s)


def tool_use(name, **inputs):
    return SimpleNamespace(type="tool_use", id="tu_1", name=name, input=inputs)


def reply(stop_reason, *blocks, inp=100, out=50):
    return SimpleNamespace(
        stop_reason=stop_reason, content=list(blocks),
        usage=SimpleNamespace(input_tokens=inp, output_tokens=out),
    )


class FakeClient:
    """Stands in for Anthropic(): returns the queued replies, raises any queued exception."""

    def __init__(self, *queue):
        self.queue = list(queue)
        self.messages = self

    def create(self, **kwargs):
        item = self.queue.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def last_log_line(log_dir):
    return json.loads((log_dir / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def test_end_turn_prints_answer_and_logs(tmp_path, capsys):
    client = FakeClient(reply("end_turn", text("All done.")))
    agent.run("hello?", client, log_dir=tmp_path)

    out = capsys.readouterr().out
    assert "All done." in out and "--- Summary ---" in out
    line = last_log_line(tmp_path)
    assert line["status"] == "end_turn" and line["question"] == "hello?"
    assert (line["steps"], line["input_tokens"], line["output_tokens"]) == (1, 100, 50)
    assert line["cost_usd"] == pytest.approx((100 * 0.10 + 50 * 0.50) / 1_000_000)


def test_tool_call_is_logged_then_answer(tmp_path):
    client = FakeClient(
        reply("tool_use", tool_use("get_os_eol_date", os_name="Windows 10", os_version="22H2")),
        reply("end_turn", text("Past EOL.")),
    )
    agent.run("q", client, log_dir=tmp_path)
    line = last_log_line(tmp_path)
    assert line["steps"] == 2 and len(line["tool_calls"]) == 1
    call = line["tool_calls"][0]
    assert call["name"] == "get_os_eol_date" and call["error"] is False and call["ms"] >= 0


def test_unexpected_stop_reason_prints_partial_and_warns(tmp_path, capsys):
    client = FakeClient(reply("max_tokens", text("Partial answer: 8 teams")))
    agent.run("q", client, log_dir=tmp_path)

    out = capsys.readouterr().out
    assert "Partial answer: 8 teams" in out and "WARNING" in out and "max_tokens" in out
    assert last_log_line(tmp_path)["status"] == "max_tokens"
    assert client.queue == []  # stopped after one call, no empty message sent


def test_api_error_still_writes_summary_and_log_line(tmp_path, capsys):
    client = FakeClient(RuntimeError("network down"))
    agent.run("q", client, log_dir=tmp_path)  # must not raise

    assert "--- Summary ---" in capsys.readouterr().out
    line = last_log_line(tmp_path)
    assert line["status"] == "error" and "network down" in line["error"]
    assert line["steps"] == 0


def test_interrupt_still_writes_log_line_and_propagates(tmp_path):
    client = FakeClient(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        agent.run("q", client, log_dir=tmp_path)
    assert last_log_line(tmp_path)["status"] == "interrupted"


def test_run_returns_answer_and_notice_filenames_but_logs_no_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(agent.tools, "NOTICE_DIR", tmp_path / "notices")
    team = agent.tools.query_inventory(os_name="Windows 10", os_version="22H2")["by_owner_team"]
    name = next(iter(team))
    client = FakeClient(
        reply("tool_use", tool_use("draft_owner_notice", owner_team=name, os_label="Windows 10 22H2",
                                   device_count=team[name], eol_date="2025-10-14")),
        reply("end_turn", text("Drafted one.")),
    )
    result = agent.run("q", client, log_dir=tmp_path)
    assert result["answer"] == "Drafted one."
    assert len(result["notices"]) == 1 and result["notices"][0].endswith(".md")
    line = last_log_line(tmp_path)
    assert line["notices"] == result["notices"] and "answer" not in line
