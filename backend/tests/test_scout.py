"""What the scam-watch agent brings back is checked by code before anyone sees it."""
import json

import scout
from mock.rest import MockREST

GOOD = {"name": "Fake police call", "how": "They say you are under arrest.", "giveaway": "Police never arrest by phone.", "url": "https://www.pib.gov.in/x", "title": "T", "date": "2026-12-01", "drill": "digital_arrest"}


def test_only_official_pages_and_plain_text_get_through():
    bad = [{"url": "https://pib.gov.in.evil.com/x"}, {"url": "http://pib.gov.in/x"}, {"url": "javascript:alert(1)//pib.gov.in"}, {"how": "Call 9876543210 now."}, {"giveaway": "See https://a.b"}, {"name": ""}]
    assert scout.clean([GOOD | b for b in bad]) == []
    assert scout.clean([GOOD])[0]["drill"] == "digital_arrest"
    assert scout.clean([GOOD | {"drill": "none", "date": "2999-01-01"}])[0] | {"drill": None, "date": ""} == GOOD | {"drill": None, "date": ""}


def test_the_saved_list_passes_its_own_checks():
    saved = json.loads(scout.SAVED.read_text(encoding="utf-8"))["scams"]
    assert len(saved) >= 2 and scout.clean(saved) == saved


async def test_nothing_is_searched_in_mock_mode(monkeypatch):
    monkeypatch.setattr(scout, "_now", {**scout._now, "checked": 0})
    monkeypatch.setattr(scout, "search", None)
    assert len((await scout.latest("hi-IN", MockREST()))["scams"]) == len(scout._now["scams"]) and scout._running is None


async def test_a_failed_search_keeps_the_last_list_and_does_not_retry_at_once(monkeypatch):
    async def fail(agent):
        raise RuntimeError("down")
    monkeypatch.setattr(scout, "_now", {**scout._now, "checked": 0})
    monkeypatch.setattr(scout, "search", fail)
    before = scout._now["scams"]
    await scout._refresh()
    assert scout._now["scams"] == before and scout._now["tried"] > 0
