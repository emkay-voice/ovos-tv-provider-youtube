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

"""YouTube channels as television channels for ovos-skill-tv: follow a channel, and its newest videos play one after the
other. In YouTube's own player, as YouTube offers it for other pages; nothing is taken out of it. See README.md."""
import logging
import re

from ovos_skill_tv.own import slug
from ovos_skill_tv.provider import PLAYER, Channel, TVProvider

LOG = logging.getLogger(__name__)
BUS = "ovos.tv.youtube."
PLAYER_PAGE = "https://www.youtube-nocookie.com/embed/"
_ID = r"[A-Za-z0-9_-]"


def link_of(text):
    """What a link is: ("channel", "UC…"), ("list", "PL…"), ("video", "…"), ("page", address) for one that has to be looked
    up, or None."""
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
        return "channel", channel[1]
    if re.fullmatch(rf"{_ID}{{12,64}}", asked.get("list", "")):
        return "list", asked["list"]
    video = asked.get("v") if path == "watch" else path if m[1] == "youtu.be" else path[5:] if path.startswith("live/") else ""
    if re.fullmatch(rf"{_ID}{{11}}", video or ""):
        return "video", video
    name = re.match(r"(@[\w.%-]{3,120}|(?:c|user)/[\w.%-]{1,120})(?:/|$)", path)
    return ("page", f"https://www.youtube.com/{name[1]}") if name else None


def address(kind, id_, short=False):
    """The player's address. A channel's list has the newest first: "UU" is all of it, "UULF" the ordinary videos."""
    if kind == "video":                           # one that is sent day and night, or again and again
        return f"{PLAYER_PAGE}{id_}?autoplay=1&loop=1&playlist={id_}"
    if kind == "channel":
        id_ = ("UU" if short else "UULF") + id_[2:]
    return f"{PLAYER_PAGE}videoseries?list={id_}&autoplay=1&loop=1"


class YouTubeProvider(TVProvider):
    """Settings: "channels" ({"id", "name", "kind", "yt"}, the user's own) and "short" (also Shorts)."""

    name = "youtube"
    title = "YouTube"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._heard, self._local_only = [], False
        for name, handler in (("list", self.panel_list), ("add", self.panel_add), ("remove", self.panel_remove),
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

    def channels(self, lang, country):
        return [Channel(id=c["id"], name=c["name"], kind=PLAYER, sender="YouTube",
                        why="Shown in the player YouTube offers for other pages; the user chose the channel",
                        says=[" ".join(re.findall(r"\w+", c["name"].lower().replace("'", "").replace("’", "")))],
                        url=address(c["kind"], c["yt"], bool(self.settings.get("short"))),
                        site="https://www.youtube.com") for c in self._mine()]

    # -- its page in the control panel --------------------------------------------------

    def _new(self):
        self.save()
        self.changed()

    def panel_list(self, message):
        self.bus.emit(message.response({"items": [{"id": c["id"], "name": c["name"]} for c in self._mine()]}))

    def panel_add(self, message):
        self.bus.emit(message.response(self._add(message.data or {})))

    def _add(self, data):
        found, name = link_of(data.get("link")), " ".join((data.get("name") or "").split())[:80]
        if not found:
            return {"error": "tv_youtube.bad"}
        if not re.search(r"\w", name):
            return {"error": "tv_youtube.no_name"}
        kind, id_ = found
        if kind == "page":                        # "@NASA": YouTube's own page says which channel it is
            id_ = None if self._local_only else self._look_up(id_)
            if not id_:
                return {"error": "tv_youtube.handle"}
            kind = "channel"
        if any(c["yt"] == id_ for c in self._mine()):
            return {"error": "tv_youtube.there"}
        self.settings["channels"] = self._mine() + [{"id": slug(name, {c["id"] for c in self._mine()}), "name": name, "kind": kind, "yt": id_}]
        self._new()
        return {"added": name}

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

    def panel_settings(self, message):
        self.bus.emit(message.response({"short": bool(self.settings.get("short"))}))

    def panel_save(self, message):
        self.settings["short"] = (message.data or {}).get("short") is True
        self._new()
        self.bus.emit(message.response({"saved": True}))
