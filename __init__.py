# Copyright 2026 emkay-voice
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""YouTube channels as television channels for ovos-media-provider-tv: follow a channel, and its newest videos play one after the
other. In YouTube's own player, as YouTube offers it for other pages; nothing is taken out of it. See README.md."""
import json
import logging
import re
from pathlib import Path

from ovos_media_provider_tv.behind import about
from ovos_media_provider_tv.own import slug
from ovos_media_provider_tv.provider import PLAYER, Channel, TVProvider

LOG = logging.getLogger(__name__)
BUS = "ovos.tv.youtube."
PLAYER_PAGE = "https://www.youtube-nocookie.com/embed/"
_ID = r"[A-Za-z0-9_-]"
#: channels that send live on YouTube day and night, news and NASA: id, name, what else one may say, language, who sends it, YouTube's
#: channel id, and the country whose TV guide has its programmes, with its name there
NEWS = (
    ("france24-en", "France 24 English", "france 24", "en", "France Médias Monde, France", "UCQfwfsi5VrQ8yKZ-UWmAEFg", ("FR", "France 24 English")),
    ("france24-fr", "France 24 français", "france 24", "fr", "France Médias Monde, France", "UCCCPCZNChQdGa9EkATeye4g", ("FR", "France 24")),
    ("france24-es", "France 24 Español", "france 24", "es", "France Médias Monde, France", "UCUdOoVWuWmgo1wByzcsyKDQ", ("FR", "France 24 Spanish")),
    ("france24-ar", "France 24 Arabic", "france 24", "ar", "France Médias Monde, France", "UCdTyuXgmJkG_O8_75eqej-w", ()),
    ("aljazeera-en", "Al Jazeera English", "al jazeera", "en", "Al Jazeera Media Network, Qatar", "UCNye-wNBqNL5ZzHSJj3l8Bg",
     ("BE", "Al Jazeera English")),
    ("dw-en", "DW News", "deutsche welle", "en", "Deutsche Welle, Deutschland", "UCknLrEdhRCp1aegoMqRaCZg", ("DE", "DW English")),
    ("dw-es", "DW Español", "deutsche welle", "es", "Deutsche Welle, Deutschland", "UCT4Jg8h03dD0iN3Pb5L0PMA", ("DE", "DW Espanol")),
    ("dw-ar", "DW Arabic", "deutsche welle", "ar", "Deutsche Welle, Deutschland", "UC30ditU5JI16o5NbFsHde_Q", ()),
    ("euronews-en", "Euronews English", "euronews", "en", "Euronews", "UCSrZ3UV4jOidv8ppoVuvW9Q", ("FR", "Euronews English")),
    ("euronews-de", "Euronews Deutsch", "euronews", "de", "Euronews", "UCACdxU3VrJIJc7ujxtHWs1w", ("FR", "Euronews German")),
    ("euronews-fr", "Euronews français", "euronews", "fr", "Euronews", "UCW2QcKZiU8aUGg4yxCIditg", ("FR", "Euronews French")),
    ("euronews-es", "Euronews Español", "euronews", "es", "Euronews", "UCyoGb3SMlTlB8CLGVH4c8Rw", ("FR", "Euronews Spanish")),
    ("euronews-it", "Euronews Italiano", "euronews", "it", "Euronews", "UC1mX9vuLOYf8fhaXS_KcDRg", ("FR", "Euronews Italian")),
    ("euronews-pt", "Euronews Português", "euronews", "pt", "Euronews", "UCUmEPYxmnyQDeRUcFkslmQw", ("FR", "Euronews Portuguese")),
    ("rtve-24h", "Canal 24 Horas", "", "es", "RTVE, España", "UC7QZIf0dta-XPXsp9Hv4dTw", ("ES", "24 Horas")),
    ("nhk-world", "NHK World", "", "en", "NHK, Japan", "UCSPEjw8F2nQDtmUKPFNF7_A", ()),
    ("cna", "CNA", "channel news asia", "en", "Mediacorp, Singapore", "UC83jt4dlz1Gjl58fzQrrKZg", ()),
    ("abc-australia", "ABC News Australia", "", "en", "ABC, Australia", "UCVgO39Bk5sMo66-6o6Spn6Q", ()),
    ("cbc-news", "CBC News", "", "en", "CBC, Canada", "UCuFFtHWoLl5fauMMD5Ww2jA", ()),
    ("trt-world", "TRT World", "", "en", "TRT, Türkiye", "UC7fWeaHhqgM4Ry-RMpM2YYw", ()),
    ("nasa", "NASA", "nasa tv", "en", "NASA, USA", "UCLA_DiR1FfKNvjuUpBHmylQ", ()),
)
#: those with more than one broadcast at a time: YouTube's address for "what the channel sends now" then answers that there is no video
MANY = {"nasa"}
#: {the first part of the id: {language or "": what else it may be heard as}}: "Frankrig 24" for France 24 in Danish
NAMES = json.loads((Path(__file__).parent / "names.json").read_text(encoding="utf-8"))
#: {the first part of the id: who owns it and who pays for it, and where that is read}, as Channel has it
BEHIND = {k: {**v, "paid_by": tuple(v["paid_by"])} for k, v in json.loads((Path(__file__).parent / "behind.json").read_text(encoding="utf-8")).items()}
#: so many names a channel may have: the device has to learn each of them in every sentence
NAMES_MOST = 6
LANGUAGES = {"en": "English", "fr": "français", "es": "español", "ar": "العربية", "de": "Deutsch", "it": "italiano", "pt": "português"}


def link_of(text):
    """What a link is: ("channel", "UC…"), ("live", "UC…") for what the channel sends right now, ("list", "PL…"), ("video", "…"),
    ("page", address) or ("live page", address) for one that has to be looked up, or None."""
    text = (text or "").strip()
    if re.fullmatch(rf"UC{_ID}{{22}}", text):
        return "channel", text
    if re.fullmatch(rf"@[\w.-]{{3,60}}", text):
        return "page", f"https://www.youtube.com/{text}"
    m = re.match(r"^(?:https?://)?(?:(?:www|m|music)\.)?(youtube\.com|youtu\.be)/([^\s#]*)", text)
    if not m:
        return None
    path, _, query = m[2].partition("?")
    asked = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
    channel = re.match(rf"channel/(UC{_ID}{{22}})(?:/|$)", path)
    if channel:
        return "live" if re.search(r"/live/?$", path) else "channel", channel[1]
    if re.fullmatch(rf"{_ID}{{12,64}}", asked.get("list", "")):
        return "list", asked["list"]
    video = asked.get("v") if path == "watch" else path if m[1] == "youtu.be" else path[5:] if path.startswith("live/") else ""
    if re.fullmatch(rf"{_ID}{{11}}", video or ""):
        return "video", video
    name = re.match(r"(@[\w.%-]{3,120}|(?:c|user)/[\w.%-]{1,120})(?:/|$)", path)
    return ("live page" if re.search(r"/live/?$", path) else "page", f"https://www.youtube.com/{name[1]}") if name else None


def address(kind, id_, short=False):
    """The player's address. A channel's list has the newest first: "UU" is all of it, "UULF" the ordinary videos."""
    if kind == "video":                           # one that is sent day and night, or again and again
        return f"{PLAYER_PAGE}{id_}?autoplay=1&loop=1&playlist={id_}"
    if kind == "live":                            # YouTube finds what the channel sends now; the video's own id changes
        return f"{PLAYER_PAGE}live_stream?channel={id_}&autoplay=1"
    if kind == "lives":                           # its live broadcasts, the newest first
        id_ = "UULV" + id_[2:]
    if kind == "channel":
        id_ = ("UU" if short else "UULF") + id_[2:]
    return f"{PLAYER_PAGE}videoseries?list={id_}&autoplay=1&loop=1"


def said(name):
    return " ".join(re.findall(r"\w+", name.lower().replace("'", "").replace("’", "")))


class YouTubeProvider(TVProvider):
    """Settings: "channels" ({"id", "name", "kind", "yt"}, the user's own) and "short" (also Shorts)."""

    name = "youtube"
    title = "YouTube"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._heard, self._local_only, self._lang = [], False, ""
        for name, handler in (("list", self.panel_list), ("add", self.panel_add), ("remove", self.panel_remove),
                              ("news", self.panel_news), ("follow", self.panel_follow), ("says", self.panel_says),
                              ("settings", self.panel_settings), ("save", self.panel_save)):
            self._hear(BUS + name, handler)
        for name in ("ovos.local_only.changed", "ovos.local_only.status.response"):
            self._hear(name, self.handle_local_only)

    def _hear(self, name, handler):
        if self.bus:
            self.bus.on(name, handler)
            self._heard.append((name, handler))

    def shutdown(self):
        for name, handler in self._heard:
            self.bus.remove(name, handler)
        self._heard = []

    def handle_local_only(self, message):
        """Emkay's "local only": nothing may leave the device."""
        self._local_only = bool(message.data.get("enabled"))

    def _mine(self):
        return self.settings.get("channels") or []

    def _heard_as(self, c, lang):
        """What else a channel can be called: the user's own words, or for the news channels what they are heard as."""
        if c.get("says"):
            return c["says"]
        known = next((n for n in NEWS if n[0] == c.get("news")), None)
        if not known:
            return []
        names = NAMES.get(known[0].partition("-")[0]) or {}
        return list(dict.fromkeys(filter(None, [known[2], *names.get(lang[:2].lower(), []), *names.get("", [])])))

    def channels(self, lang, country):
        self._lang = lang
        out, news, taken = [], {n[0]: n for n in NEWS}, {said(c["name"]) for c in self._mine()}
        for c in self._mine():
            known = news.get(c.get("news"))
            more = [n for n in self._heard_as(c, lang) if n not in taken][:NAMES_MOST - 1]     # one channel each, the first followed
            taken.update(more)
            out.append(Channel(id=c["id"], name=c["name"], kind=PLAYER, sender=known[4] if known else "YouTube",
                               why="Shown in the player YouTube offers for other pages; the user chose the channel",
                               says=[said(c["name"]), *more], url=address(c["kind"], c["yt"], bool(self.settings.get("short"))),
                               site="https://www.youtube.com", listing=known[6] if known else (), **(BEHIND[known[0].partition("-")[0]] if known else {})))
        return out

    # -- its page in the control panel --------------------------------------------------

    def _new(self):
        self.save()
        self.changed()

    def panel_list(self, message):
        self.bus.emit(message.response({"items": [{"id": c["id"], "name": c["name"], "says": ", ".join(self._heard_as(c, self._lang))} for c in self._mine()]}))

    def panel_add(self, message):
        self.bus.emit(message.response(self._add(message.data or {})))

    def _add(self, data):
        found, name = link_of(data.get("link")), " ".join((data.get("name") or "").split())[:80]
        if not found:
            return {"error": "tv_youtube.bad"}
        if not re.search(r"\w", name):
            return {"error": "tv_youtube.no_name"}
        kind, id_ = found
        live = kind.startswith("live")
        if kind.endswith("page"):                 # "@NASA": YouTube's own page says which channel it is
            id_ = None if self._local_only else self._look_up(id_)
            if not id_:
                return {"error": "tv_youtube.handle"}
            kind = "live" if live else "channel"
        return self._follow(name, kind, id_)

    def _follow(self, name, kind, id_, **more):
        if any((c["yt"], c["kind"]) == (id_, kind) for c in self._mine()):
            return {"error": "tv_youtube.there"}
        self.settings["channels"] = self._mine() + [{"id": slug(name, {c["id"] for c in self._mine()}), "name": name, "kind": kind,
                                                     "yt": id_, **more}]
        self._new()
        return {"added": name}

    def panel_news(self, message):
        """The live channels one can follow, those in the user's language first."""
        mine = {(c["yt"], c["kind"]) for c in self._mine()}
        rows = [n for n in NEWS if not {(n[5], "live"), (n[5], "lives")} & mine]
        rows.sort(key=lambda n: n[3] != self._lang[:2])
        self.bus.emit(message.response({"items": [{"id": n[0], "name": n[1], "about": f"{LANGUAGES[n[3]]} · {about(self._news(n), self._lang)}"} for n in rows]}))

    @staticmethod
    def _news(n):
        return Channel(id=n[0], name=n[1], kind=PLAYER, sender=n[4], why="", **BEHIND[n[0].partition("-")[0]])

    def panel_follow(self, message):
        found = next((n for n in NEWS if n[0] == (message.data or {}).get("id")), None)
        self.bus.emit(message.response(self._follow(found[1], "lives" if found[0] in MANY else "live", found[5], news=found[0]) if found else {"error": "tv_youtube.bad"}))

    @staticmethod
    def _look_up(page):
        """The channel's id. A browser may not read YouTube's pages, so in Emkay on a phone there is no answer."""
        try:
            import requests
            answer = requests.get(page, timeout=15, headers={"Accept-Language": "en"})
            answer.raise_for_status()
        except Exception as e:  # noqa: BLE001 - offline, or not allowed
            LOG.info(f"can't look up the channel: {type(e).__name__}")
            return None
        found = re.search(rf"feeds/videos\.xml\?channel_id=(UC{_ID}{{22}})", answer.text) or \
            re.search(rf'"externalId":"(UC{_ID}{{22}})"', answer.text)
        return found[1] if found else None

    def panel_remove(self, message):
        gone = (message.data or {}).get("id")
        left = [c for c in self._mine() if c["id"] != gone]
        self.bus.emit(message.response({"removed": len(left) < len(self._mine())}))
        self.settings["channels"] = left
        self._new()

    def panel_says(self, message):
        """The user's own words for a channel, with commas between them; none: ours again."""
        data = message.data or {}
        words = list(dict.fromkeys(filter(None, (said(w) for w in str(data.get("says") or "").split(",")))))
        mine = [dict(c) for c in self._mine()]
        found = next((c for c in mine if c["id"] == data.get("id")), None)
        if not found:
            self.bus.emit(message.response({"error": "tv_youtube.bad"}))
            return
        found["says"] = [w for w in words if w != said(found["name"])][:NAMES_MOST - 1]
        self.settings["channels"] = mine
        self._new()
        self.bus.emit(message.response({"saved": True}))

    def panel_settings(self, message):
        self.bus.emit(message.response({"short": bool(self.settings.get("short"))}))

    def panel_save(self, message):
        self.settings["short"] = (message.data or {}).get("short") is True
        self._new()
        self.bus.emit(message.response({"saved": True}))
