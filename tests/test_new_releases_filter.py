"""新品榜的 Demo / 测试版过滤：只去掉试玩和测试版，不误删正式游戏。"""

import pytest

import steamdata


@pytest.mark.parametrize("name", [
    "Demon Slayer", "Democracy 5", "Demonic Mahjong", "Demolition Crew",
    "压力测试模拟器", "图灵测试", "测试员的一天", "试玩员模拟器",
])
def test_real_games_are_kept(name):
    assert not steamdata.is_trial_name(name)


@pytest.mark.parametrize("name", [
    "Find The Needle Demo", "SOME GAME (DEMO)", "Some Game Demo版", "某游戏Demo",
    "Some Game Playtest", "我带过的最差一届 试玩版", "某游戏 试玩", "某游戏 测试版",
    "某游戏 封闭测试", "某游戏（技术测试）", "某游戏 - 测试", "Some Game Beta 测试",
])
def test_trial_versions_are_filtered(name):
    assert steamdata.is_trial_name(name)


def test_fetch_new_releases_applies_filter(monkeypatch):
    rows = [{"name": n, "price": {"final": "¥10"}}
            for n in ("Demon Slayer", "Find The Needle Demo", "压力测试模拟器")]
    monkeypatch.setattr(steamdata, "fetch_search", lambda **_: rows)
    assert [it["name"] for it in steamdata.fetch_new_releases()] == ["Demon Slayer", "压力测试模拟器"]
