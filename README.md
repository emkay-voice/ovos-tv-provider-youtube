# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-tv-provider-youtube/main/icon.png' card_color='#5E35B1' width='50' height='50' style='vertical-align:bottom'/> YouTube on TV

Follow a YouTube channel as a television channel: its newest videos play one after the other, and you change channel by
voice. A provider for [ovos-media-provider-tv](https://github.com/emkay-voice/ovos-media-provider-tv). Made for [Emkay](https://emkay.ai), works on any
OpenVoiceOS with a screen that shows web pages.

"Play …" works with that alone. [ovos-skill-tv](https://github.com/emkay-voice/ovos-skill-tv) adds the rest of a television: "show …", "next channel", what is on, and other rooms.

This is an alpha.

## Follow a channel

There are no channels to begin with. You choose them in the control panel (YouTube on TV).

**News and space, live.** These send day and night on YouTube, and one press follows them:

| Language | Channels |
|---|---|
| English | France 24, Al Jazeera, DW News, Euronews, NHK World, CNA, ABC News Australia, CBC News, TRT World, NASA |
| French | France 24, Euronews |
| Spanish | France 24, DW, Euronews, Canal 24 Horas (RTVE) |
| German, Italian, Portuguese | Euronews |
| Arabic | France 24, DW |

**Who is behind them** stands at each one in the control panel, who owns it and who pays for it, and you can ask: "who is behind Al
Jazeera?" It is told the same way for all, and says nothing of who is good or bad. The facts are in
[behind.json](behind.json), with the page each is from, most of them [State Media Monitor](https://statemediamonitor.com).
Al Jazeera's network says that it isn't owned by the state of Qatar, and State Media Monitor says that it is, so there the owner is the network.
Euronews: the owner and the EU's share, about 16 percent of the income in 2025, can be found. Where the rest comes from we haven't found, and it says so.

**NASA** has no single programme round the clock. Two of its broadcasts from the space station go on for weeks at a time, and launches,
spacewalks and news conferences come besides. You see the newest one first, and when it isn't live any more, the recording of it.
The space station's cameras can show a blue screen while it changes satellites. For NASA's newest videos instead, add the channel with
its link, as below.

**"This video is unavailable"** can come up although the channel is on the air: YouTube's own address for what a channel sends now
sometimes finds nothing, above all when there is more than one broadcast. It happened to Euronews English and Canal 24 Horas on 28 December
2026, the day after both had worked. A browser may not look the broadcast up on YouTube, so all one can do is to try again later.

Many of the channels are paid for by a state, so who sends it is written at each. Then say "show Al Jazeera", or "what is on France 24
English?" when a TV guide knows its programmes. If a station stops sending, the player says so.

**Names in your language.** "France 24" is not always written so by a speech recognition that listens for Danish or Spanish. So the
news channels also answer to what they may be heard as: "Frankrig 24", "Francia 24", "Euro nyheder", "Al Yazira" (`names.json`;
better ones are welcome). In the control panel you can change what else a channel can be called, for every channel you follow: write it
as Emkay heard it.

**Any other channel.** Add it with a link and the name you want to say:

| Link | You get |
|---|---|
| a channel: `youtube.com/@name`, or its ID (`UC…`) | its newest videos, one after the other |
| a channel's live page: `youtube.com/@name/live`, or `youtube.com/channel/UC…/live` | what it sends live right now |
| a playlist | the playlist |
| a video | that one, for a broadcast that goes on day and night |

Some to begin with, if you like. Copy the ID into the link:

| Channel | ID |
|---|---|
| TED (talks) | `UCAuUUnT6oDeKwE6v1NGQxug` |
| TED-Ed (short lessons) | `UCsooa4yRKGN_zEE8iknghZA` |
| NASA (its videos) | `UCLA_DiR1FfKNvjuUpBHmylQ` |
| European Space Agency | `UCIBaDdAbGlFDeS33shmlD0A` |
| The Royal Institution (science lectures) | `UCYeF244yNGuFefuFKqxIAXw` |
| Kurzgesagt – In a Nutshell | `UCsXVk37bltHxD1rDPwtNM8Q` |
| StarTalk (Neil deGrasse Tyson) | `UCqoAEDirJPjEUFcF2FklnBA` |
| DW Documentary | `UCW39zufHfsuGgpLviKh297Q` |
| Numberphile | `UCoxcjq-8xIDTYp3uz647V5A` |

We have no agreement with any of them. They play in YouTube's own player, like every other channel here.

Then say "show *name*", "next channel" or "stop".

**In a browser, as Emkay on a phone,** the `@name` can't be looked up, since YouTube doesn't let other pages read it. Use the channel's
ID: open the channel's description on YouTube, choose *Share channel*, then *Copy channel ID*. On Emkay Home and other devices the
`@name` is enough.

Short videos (Shorts) are left out, unless you ask for them on the same page.

## Without the control panel

This provider's settings are in the television's file, `~/.config/mycroft/media_providers/tv.json`,
under `providers` → `youtube`:

| Setting | Default | What it does |
|---|---|---|
| `channels` | `[]` | The channels you follow: `{"id": …, "name": …, "kind": …, "yt": …}`. `id` is a short name of your own, different for each, and `name` is what you say. `kind` is `"channel"`, `"live"` (what the channel sends right now), `"lives"` (its live broadcasts, the newest first), `"list"` or `"video"`, and `yt` is YouTube's ID for it: `UC…` for the first three. `says` is a list of what else it may be called, and can be left out |
| `short` | `false` | Also show short videos (Shorts) |

For example, to follow NASA:

```json
{
  "providers": {
    "youtube": {
      "channels": [
        {
          "id": "nasa",
          "name": "NASA",
          "kind": "channel",
          "yt": "UCLA_DiR1FfKNvjuUpBHmylQ"
        }
      ]
    }
  }
}
```

Make the file if it isn't there. If it is, add your lines inside its `{ }` and keep the rest. If there already is
a `providers` part, put this provider's part inside it. Restart OpenVoiceOS afterwards.

More IDs are in the table above. To turn the provider off, write its name in `off` in the same file:
[ovos-media-provider-tv](https://github.com/emkay-voice/ovos-media-provider-tv#without-the-control-panel).

## Why it is made like this

YouTube offers its player for other pages, and that is what you see, with nothing on top of it and nothing taken out: YouTube's
terms don't allow its videos to be shown in other ways. So

- **YouTube decides about adverts**, and about which videos may be shown on other pages. One that may not says so in the player.
- **You change channel by voice**, since the television's own buttons can't be on top of the player.
- **It stays on this screen.** The player is a web page, so it can't be sent to a television in another room as an ordinary stream can.
- **Only the live news channels have programmes** to ask for, from the TV guide of [ovos-skill-tv](https://github.com/emkay-voice/ovos-skill-tv).
  Any other channel begins with the newest video each time.

**Children:** Emkay doesn't check whether the videos suit children, and the player can suggest others. For something chosen by
hand, there is [Archive TV](https://github.com/emkay-voice/ovos-tv-provider-archive).

## Privacy

The player is YouTube's own page without cookies until something plays (`youtube-nocookie.com`). YouTube sees the device's
internet address and what is played. Nothing is asked before you turn on a channel, except when you add an `@name`. When Emkay keeps to
the device ("local only"), the television stays off.

## Languages

The control panel's page is in the same 14 languages as the television. Everything except English and Danish is machine translated and
not checked by native speakers – corrections are very welcome.

## Tags

#television #youtube #video #emkay

## Questions and ideas

Ask or share an idea in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-tv-provider-youtube/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen. That is the provider; the videos
belong to those who made them. It is not made by or connected with YouTube, whose name is only used to say what it works with.
