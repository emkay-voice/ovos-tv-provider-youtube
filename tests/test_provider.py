"""Links, the player's addresses, following and leaving channels."""
import json
import re
from pathlib import Path

import pytest
from ovos_bus_client.message import Message
from ovos_skill_tv.provider import fits
from ovos_utils.fakebus import FakeBus

from ovos_tv_provider_youtube import YouTubeProvider, address, link_of

ROOT = Path(__file__).resolve().parents[1]
NASA = "UCLA_DiR1FfKNvjuUpBHmylQ"


@pytest.fixture
def tv():
    p = YouTubeProvider(bus=FakeBus(), settings={})
    p.asked = []
    p._look_up = lambda page: p.asked.append(page) or NASA
    yield p
    p.shutdown()


def ask(tv, name, /, **data):
    answers = []
    tv.bus.on(f"ovos.tv.youtube.{name}.response", lambda m: answers.append(m.data))
    tv.bus.emit(Message(f"ovos.tv.youtube.{name}", data))
    return answers[0]


@pytest.mark.parametrize("text, found", [
    (NASA, ("channel", NASA)), (f"https://www.youtube.com/channel/{NASA}/videos", ("channel", NASA)),
    ("https://www.youtube.com/@NASA", ("page", "https://www.youtube.com/@NASA")), ("@NASA", ("page", "https://www.youtube.com/@NASA")),
    ("youtube.com/@NASA/videos?x=1", ("page", "https://www.youtube.com/@NASA")), ("https://www.youtube.com/c/Name", ("page", "https://www.youtube.com/c/Name")),
    ("https://www.youtube.com/playlist?list=PL2aBZuCeDwlQhnnhiPLrFBFKYNmWMHOTg", ("list", "PL2aBZuCeDwlQhnnhiPLrFBFKYNmWMHOTg")),
    ("https://youtu.be/21X5lGlDOfg?si=abc", ("video", "21X5lGlDOfg")), ("https://m.youtube.com/watch?v=21X5lGlDOfg&t=3", ("video", "21X5lGlDOfg")),
    ("https://www.youtube.com/live/21X5lGlDOfg", ("video", "21X5lGlDOfg")), ("https://youtube.com.example.org/@NASA", None),
    ("https://example.org/watch?v=21X5lGlDOfg", None), ("https://www.youtube.com/", None), ('https://youtu.be/"onload', None), ("", None), (None, None)])
def test_links(text, found):
    assert link_of(text) == found


def test_the_players_addresses():
    assert "list=UULFLA_DiR1FfKNvjuUpBHmylQ&" in address("channel", NASA) and "list=UULA_DiR1FfKNvjuUpBHmylQ&" in address("channel", NASA, True)
    assert "/21X5lGlDOfg?" in address("video", "21X5lGlDOfg")
    assert all(address(*x).startswith("https://www.youtube-nocookie.com/embed/") for x in (("channel", NASA), ("list", "PLx"), ("video", "x")))


def test_followed_and_left(tv):
    assert tv.channels("en-US", "US") == []
    assert ask(tv, "add", link="https://www.youtube.com/@NASA", name=" NASA's  space ") == {"added": "NASA's space"}
    channel = tv.channels("en-US", "US")[0]
    assert not fits(channel) and channel.says == ["nasas space"] and tv.asked == ["https://www.youtube.com/@NASA"]
    assert ask(tv, "add", link=NASA, name="Again") == {"error": "tv_youtube.there"}
    ask(tv, "save", short=True)
    assert ask(tv, "settings") == {"short": True} and "list=UULA_" in tv.channels("en-US", "US")[0].url
    assert ask(tv, "remove", id=channel.id) == {"removed": True} and tv.channels("en-US", "US") == []


def test_what_goes_wrong_is_said(tv):
    assert ask(tv, "add", link="https://example.org", name="x") == {"error": "tv_youtube.bad"}
    assert tv._add({"link": NASA, "name": " "}) == {"error": "tv_youtube.no_name"}
    tv._look_up = lambda page: None
    assert tv._add({"link": "@NASA", "name": "NASA"}) == {"error": "tv_youtube.handle"}


def test_local_only_asks_nobody(tv):
    tv.bus.emit(Message("ovos.local_only.changed", {"enabled": True}))
    assert tv._add({"link": "@NASA", "name": "NASA"}) == {"error": "tv_youtube.handle"} and tv.asked == []


@pytest.mark.parametrize("lang", sorted(p.name for p in (ROOT / "locale").iterdir()))
def test_texts(lang):
    page = (ROOT / "controlpanel.json").read_text(encoding="utf-8") + (ROOT / "__init__.py").read_text(encoding="utf-8")
    wanted = set(re.findall(r'"(tv_youtube\.\w+)"', page))
    assert wanted == set(json.loads((ROOT / "locale" / lang / "controlpanel.json").read_text(encoding="utf-8")))
