"""限时免费提醒：ntfy 请求格式与“出现新游戏就提醒”的判断（离线）。"""

import asyncio

import httpx
import pytest

import app


def game(appid):
    return {"appid": appid, "name": f"游戏{appid}", "price": {"original": "¥10", "pct": -100}}


@pytest.fixture
def board(monkeypatch):
    """可改写的限免榜；ttl=0 让每次检查都读到最新内容。"""
    items = []
    monkeypatch.setattr(app.steamdata, "fetch_free_to_keep", lambda: list(items))
    monkeypatch.setattr(app, "search_cache", app.TTLCache(0))
    return items


@pytest.fixture
def sent(monkeypatch):
    messages = []

    async def fake(_title, body):
        messages.append(body)
        return True

    monkeypatch.setattr(app, "notify_ntfy", fake)
    return messages


def check(notified):
    return asyncio.run(app.check_free_to_keep(notified))


def test_new_game_notifies_while_another_is_still_free(board, sent):
    board[:] = [game(1)]
    notified = check(set())
    board[:] = [game(1), game(2)]
    notified = check(notified)
    assert len(sent) == 2
    assert "游戏2" in sent[1] and "游戏1" not in sent[1]
    check(notified)
    assert len(sent) == 2  # 没有新游戏不重复提醒


def test_game_free_again_later_notifies_again(board, sent):
    board[:] = [game(1)]
    notified = check(set())
    board[:] = []
    notified = check(notified)
    board[:] = [game(1)]
    check(notified)
    assert len(sent) == 2


def test_failed_push_is_retried(board, monkeypatch):
    results = iter([False, True])
    calls = []

    async def flaky(_title, body):
        calls.append(body)
        return next(results)

    monkeypatch.setattr(app, "notify_ntfy", flaky)
    board[:] = [game(1)]
    notified = check(set())
    assert notified == set()
    assert check(notified) == {1}
    assert len(calls) == 2


def test_ntfy_json_goes_to_root_url(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs["json"]))
        return httpx.Response(200, request=httpx.Request("POST", url))

    monkeypatch.setattr(app, "NTFY_TOPIC", "my-topic")
    monkeypatch.setattr(app.httpx, "post", post)
    assert asyncio.run(app.notify_ntfy("标题", "正文")) is True
    url, payload = calls[0]
    assert url.rstrip("/") == "https://ntfy.sh"
    assert payload["topic"] == "my-topic"
    assert payload["title"] == "标题" and payload["message"] == "正文"


def test_ntfy_failure_and_disabled(monkeypatch):
    calls = []

    def post(url, **_):
        calls.append(url)
        return httpx.Response(500, request=httpx.Request("POST", url))

    monkeypatch.setattr(app.httpx, "post", post)
    monkeypatch.setattr(app, "NTFY_TOPIC", "")
    assert asyncio.run(app.notify_ntfy("t", "b")) is True
    assert calls == []
    monkeypatch.setattr(app, "NTFY_TOPIC", "my-topic")
    assert asyncio.run(app.notify_ntfy("t", "b")) is False
