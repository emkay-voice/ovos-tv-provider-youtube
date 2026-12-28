"""Links, the player's addresses, following and leaving channels."""
import json
import re
from pathlib import Path

import pytest
from ovos_bus_client.message import Message
from ovos_media_provider_tv.provider import fits
from ovos_utils.fakebus import FakeBus

from ovos_tv_provider_youtube import BEHIND, LANGUAGES, NAMES, NAMES_MOST, NEWS, YouTubeProvider, address, link_of, said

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
    ("https://example.org/watch?v=21X5lGlDOfg", None), ("https://www.youtube.com/", None), ('https://youtu.be/"onload', None), ("", None), (None, None),
    (f"https://www.youtube.com/channel/{NASA}/live", ("live", NASA)), ("https://www.youtube.com/@NASA/live", ("live page", "https://www.youtube.com/@NASA"))])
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


def test_a_news_channel_is_followed_with_one_press(tv):
    assert tv.channels("fr-FR", "FR") == []
    rows = ask(tv, "news")["items"]
    assert len(rows) == len(NEWS) and rows[0]["about"].startswith("français")
    assert ask(tv, "follow", id="france24-fr") == {"added": "France 24 français"} and ask(tv, "follow", id="nobody") == {"error": "tv_youtube.bad"}
    assert ask(tv, "follow", id="france24-fr") == {"error": "tv_youtube.there"} and ask(tv, "follow", id="france24-es")["added"]
    assert "france24-fr" not in [r["id"] for r in ask(tv, "news")["items"]]
    first, second = tv.channels("fr-FR", "FR")
    assert ask(tv, "follow", id="nasa") == {"added": "NASA"} and "nasa" not in [r["id"] for r in ask(tv, "news")["items"]]
    assert "videoseries?list=UULVLA_DiR1FfKNvjuUpBHmylQ&" in tv.channels("fr-FR", "FR")[2].url           # more than one at a time
    assert "live_stream?channel=UCCCPCZNChQdGa9EkATeye4g&" in first.url and first.listing == ("FR", "France 24") and not fits(first)
    assert first.says == ["france 24 français", "france 24", "france vingt quatre"] and second.says == ["france 24 español"]      # one is "france 24"


def test_what_a_channel_sends_now(tv):
    assert ask(tv, "add", link="@NASA", name="NASA") == {"added": "NASA"}          # its videos …
    assert ask(tv, "add", link="https://www.youtube.com/@NASA/live", name="NASA live") == {"added": "NASA live"}        # … and live
    assert [("live_stream" in c.url) for c in tv.channels("en-US", "US")] == [False, True]


def test_names_in_the_users_language(tv):
    """A speech recognition for Danish may write "Frankrig 24"."""
    ask(tv, "follow", id="france24-en"), ask(tv, "follow", id="euronews-en")
    f24, euro = tv.channels("da-DK", "DK")
    assert {"france 24", "frankrig 24"} <= set(f24.says) and {"euronews", "euro news", "euro nyheder"} <= set(euro.says)
    assert "francia 24" in tv.channels("es-ES", "ES")[0].says and "frankrig 24" not in tv.channels("es-ES", "ES")[0].says


def test_the_users_own_words(tv):
    ask(tv, "add", link=NASA, name="NASA"), ask(tv, "follow", id="france24-en")
    tv.channels("da-DK", "DK")
    assert "frankrig 24" in ask(tv, "list")["items"][1]["says"]
    assert ask(tv, "says", id="nasa", says="Nassa, rumfart,, NASA ") == {"saved": True} and ask(tv, "list")["items"][0]["says"] == "nassa, rumfart"
    assert tv.channels("da-DK", "DK")[0].says == ["nasa", "nassa", "rumfart"]
    ask(tv, "says", id="france-24-english", says="frans") and ask(tv, "says", id="france-24-english", says=" ")      # none: ours again
    assert "frankrig 24" in tv.channels("da-DK", "DK")[1].says and "error" in ask(tv, "says", id="nobody", says="x")


def test_names_are_few_and_plain():
    assert set(NAMES) <= {n[0].partition("-")[0] for n in NEWS}
    for by_lang in NAMES.values():
        assert all(n == said(n) for names in by_lang.values() for n in names)
        assert all(len(names) + len(by_lang.get("", [])) <= NAMES_MOST - 2 for lang, names in by_lang.items() if lang)


def test_who_is_behind_them(tv):
    """Every one of them, with the page it is read at."""
    assert {n[0].partition("-")[0] for n in NEWS} == set(BEHIND) and all(b["behind_source"].startswith("https://") and b["paid_by"] for b in BEHIND.values())
    ask(tv, "follow", id="aljazeera-en"), ask(tv, "add", link=NASA, name="Mine")
    known, mine = tv.channels("en-US", "US")
    assert not fits(known) and known.paid_from == "QA" and known.paid_by[0] == "state" and not mine.owner
    assert "Funding: the state (Singapore)" not in next(r["about"] for r in ask(tv, "news")["items"] if r["id"] == "cna")
    assert "Owner: the state (Singapore)" in next(r["about"] for r in ask(tv, "news")["items"] if r["id"] == "cna")


def test_what_we_do_not_know_is_said(tv):
    about = next(r["about"] for r in ask(tv, "news")["items"] if r["id"] == "euronews-en")
    assert "European Union" in about and "We lack information" in about and "Funding: advertising" not in about


def test_the_news_channels():
    assert len({n[0] for n in NEWS}) == len({n[5] for n in NEWS}) == len(NEWS)
    assert all(re.fullmatch(r"UC[\w-]{22}", n[5]) and n[3] in LANGUAGES and n[4] and len(n[6]) in (0, 2) for n in NEWS)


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
