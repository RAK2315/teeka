"""The helper's key stays on the server, and only our own agent can be started."""
import httpx
import pytest

from api import helper, limits
from test_api import http  # noqa: F401  (fixture)

PATH = "/api/helper/orgs/{}/workspaces/x/apps/y/url"


@pytest.fixture
def ready(http, monkeypatch):  # noqa: F811
    for k in ("KEY", "ORG", "WORKSPACE", "APP"):
        monkeypatch.setenv(f"VOICE_AGENT_{k}", f"our-{k.lower()}")
    monkeypatch.setenv("TEEKA_MOCK", "0")
    asked = []

    def answer(request):
        asked.append(request)
        return httpx.Response(200, json={"url": "wss://call", "reference_id": "r", "secret": "s"})
    monkeypatch.setattr(helper, "transport", httpx.MockTransport(answer))
    limits._used.clear()
    yield http, asked
    limits._used.clear()


def test_no_helper_without_its_values_or_in_mock_mode(http, monkeypatch):  # noqa: F811
    assert http.get(PATH.format("a")).status_code == 404 and http.get("/api/config").json()["helper"] is False


def test_only_our_agent_and_never_the_key(ready):
    http, asked = ready
    r = http.get(PATH.format("someone-else"), headers={"x-api-key": "theirs"})
    assert r.json() == {"url": "wss://call", "reference_id": "r"} and "our-key" not in r.text
    assert asked[0].url.path.endswith("/orgs/our-org/workspaces/our-workspace/apps/our-app/url") and asked[0].headers["x-api-key"] == "our-key"
    assert "our-" not in http.get("/api/config").text


def test_calls_are_limited_for_everyone(ready, monkeypatch):
    http, asked = ready
    monkeypatch.setenv("TEEKA_PUBLIC", "1")
    monkeypatch.setenv("TEEKA_JUDGE_CODE", "let-me-in")
    assert [http.get(PATH.format("a")).status_code for _ in range(3)] == [200, 200, 429]
    judge = [http.get(PATH.format("a"), headers={"x-teeka-judge": "let-me-in"}).status_code for _ in range(9)]
    assert judge == [200] * 8 + [429] and len(asked) == 10


def test_a_refusal_upstream_is_a_plain_error(ready, monkeypatch):
    http, _ = ready
    monkeypatch.setattr(helper, "transport", httpx.MockTransport(lambda r: httpx.Response(401, text="bad key our-key")))
    r = http.get(PATH.format("a"))
    assert r.status_code == 502 and "our-key" not in r.text
