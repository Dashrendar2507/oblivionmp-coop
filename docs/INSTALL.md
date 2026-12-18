# Installing Co-op Quest Sync

This guide assumes you've never modded Oblivion before. There are two parts:

* **[The server](#part-1-the-server)**: the person who runs the OblivionMP server installs the mod once.
* **[Every player's PC](#part-2-every-players-pc)** (the host's too, if they play): nothing to install. Join, then
  restart the game once on the first join.

Every step says where it happens: **Server** (the computer that runs the OblivionMP server) or **PC** (the computer
a player plays on). If you host and play on the same computer, they're still different folders.

If anything goes differently from what's written here, that's worth a [bug report](../CONTRIBUTING.md).

## What you need

* **Oblivion Remastered**, with all its official plugins. Every copy of the remaster has them; see
  [the Deluxe note](KNOWN-ISSUES.md#everyone-needs-the-deluxe-plugins) if you're not sure.
* The **ReadyM Launcher** (0.34.1 or later), which you use to join OblivionMP servers.
* For the host: an **OblivionMP 1.3 server** (see "Server > Installation" in the
  [OblivionMP docs](https://docs.ready.mp)) with the mods it ships with, and the .NET 10 runtime it asks for.
  Co-op Quest Sync needs the **Chat** mod (`OblivionMP.Chat`), which comes with the server.

Each OblivionMP version only loads mods built for it, so pick the mod for your server:

| OblivionMP server | Co-op Quest Sync |
| --- | --- |
| 1.3.0, 1.3.1 or 1.3.2 | 0.11.0 and later |
| 1.2.0 | 0.10.0 to 0.10.4 |
| 1.1.0 or 1.1.1 | 0.8.0 to 0.9.10 |
| 1.0.x | 0.6 and older |

## Where things are

`<server folder>` is the folder you unzipped the OblivionMP server into, the one with `server.exe` in it. `<game
folder>` is where Oblivion Remastered is installed: on Steam, by default,
`C:\Program Files (x86)\Steam\steamapps\common\Oblivion Remastered\` (in Steam: right-click **Oblivion
Remastered**, **Manage**, **Browse local files**). On Xbox Game Pass it's usually
`C:\XboxGames\The Elder Scrolls IV- Oblivion Remastered\Content\` (in the Xbox app: the game's **...** menu,
**Manage**, **Files**, **Browse**), and the game's `Binaries\Win64` folder below is `Binaries\WinGDK` instead.

| What | Where |
| --- | --- |
| The mod | **Server:** `<server folder>\mods\CoopQuestSync\` (`manifest.json`, `client\`, `server\`). Replaced on every update. |
| Shared progress and settings | **Server:** `<server folder>\coop-quest-sync-state.json`. Keep it across updates. |
| The game's text the server learned | **Server:** `<server folder>\coop-quest-sync-strings.<language>.json`, and `<server folder>\coop-quest-sync-strings.json` if you made one by hand. Never share them. |
| New characters' start save | **Server:** `world.sav` inside `<server folder>\modloader\`. With "Start in the prison" on (the default), the mod writes its prison-cell save there each time the server starts. |
| OblivionMP's own start save | **Server:** `<server folder>\coop-quest-sync-original-world.sav`, kept by the mod. Turning "Start in the prison" off puts it back. |
| Optional settings file | **Server:** `<server folder>\mods\CoopQuestSync\server\config.json` |
| Server log | **Server:** the server console window, or the **Terminal** tab of the ReadyM admin panel (http://localhost:9050). The mod's lines start with `[QuestSync]`. |
| Co-op web page | **Server:** http://localhost:9060/ |
| Plugins.txt | **PC:** `<game folder>\OblivionRemastered\Content\Dev\ObvData\Data\Plugins.txt`. The launcher edits it while you play; don't add the mod's plugins yourself. |
| The add-on | **PC:** `%APPDATA%\ReadyM.Launcher\Oblivion\Mods\CoopQuestSyncUI\` (paste it into the File Explorer address bar). Installed by the mod on the first join. |
| UE4SS.log | **PC:** `<game folder>\OblivionRemastered\Binaries\Win64\UE4SS.log`. A new one each time the game starts. |

## Part 1: the server

### Install

1. **Server:** download the newest `CoopQuestSync-x.y.z.zip` from the
   [Releases page](https://github.com/Dashrendar2507/oblivionmp-coop/releases).
2. **Server:** stop the OblivionMP server if it's running.
3. **Server:** open the zip and copy its `CoopQuestSync` folder into `<server folder>\mods\`. It should end up like
   this:

   ```text
   <server folder>\
   ├── server.exe
   └── mods\
       ├── OblivionMp.Sdk\
       ├── OblivionMP.Chat\
       ├── ...
       └── CoopQuestSync\
           ├── manifest.json
           ├── client\
           └── server\
   ```

   Make sure it's `mods\CoopQuestSync\manifest.json`, not `mods\CoopQuestSync\CoopQuestSync\manifest.json`. Unzipping
   tools sometimes add an extra folder.
4. **Server:** start the server. In its log you should see `CoopQuestSync v0.11.1` (or whichever version you
   installed) in the list of mods it loads, and
   lines starting with `[QuestSync]`, including:
   * `Loaded 287 quests / ... stages from the token map`
   * `Quest admin page: http://localhost:9060/`
   * `Start save: now the prison cell (...)` on the first start, then `Start save: the prison cell (...)`
5. **Server:** open http://localhost:9060/ in a browser on the server computer. You should see the **Co-op Quest
   Sync** page.

That's it for the server. It hands the mod to every player when they join.

### Moving to a newer OblivionMP 1.3 (1.3.1, 1.3.2)

OblivionMP 1.3.1 (a hotfix) and 1.3.2 (Xbox Game Pass support) each come as a new server folder; the mod doesn't
change (the same 0.11 build works on all of 1.3). Set it up as ReadyM describes (stop the old server, then copy `saves`, `data`, `branding` and `config.json`
from the old server folder into the new one), then:

1. **Server:** copy `coop-quest-sync-state.json`, every `coop-quest-sync-strings*.json` and
   `coop-quest-sync-original-world.sav` (if there is one) from the old server folder into the new one, next to
   `server.exe`.
2. **Server:** copy `<old server folder>\mods\CoopQuestSync` into the new `<server folder>\mods\`.
3. **Every player's PC:** nothing to do. The ReadyM Launcher updates OblivionMP to the server's version before it connects you.

### Moving from OblivionMP 1.2 to 1.3

OblivionMP 1.3 comes as a new server folder, and it needs Co-op Quest Sync **0.11.0** or later: the 0.10 builds
don't load on it. Use OblivionMP **1.3.1**: on 1.3.0, buying from NPCs doesn't work (see
[known issues](KNOWN-ISSUES.md#oblivionmp-13)). Set the new server up as ReadyM describes (stop the old server, then copy `saves`, `data`, `branding` and the
server's own `config.json` from the old server folder into the new one), then:

1. **Server:** copy `coop-quest-sync-state.json` and every `coop-quest-sync-strings*.json` from the old server
   folder into the new one, next to `server.exe`. They hold the shared progress, the settings and the game's text.
2. **Server:** copy the `CoopQuestSync` folder from the newest **0.11** zip into the new `<server folder>\mods\`. If you
   made `<old server folder>\mods\CoopQuestSync\server\config.json`, copy it into the new
   `<server folder>\mods\CoopQuestSync\server\` too.
3. **Server:** don't copy `coop-quest-sync-original-world.sav`. On its first start in the new folder, the mod keeps
   the 1.3 package's own start save there again, and the log says `Start save: now the prison cell (...)`.
4. **Server:** don't copy `<old server folder>\mods\OblivionMp.SeedLoader\server\config.json`. OblivionMP 1.3 has
   no door schedule any more: the shopkeepers lock and unlock their own doors, and the mod follows the doors as before.
5. **Every player's PC:** nothing to do. The ReadyM Launcher updates OblivionMP to 1.3 before it connects you.

The first time each player joins the 1.3 server, the mod still takes them back where they left through the game's
console. From then on the server keeps that spot for them (a spawn point) and starts them there directly.

### Moving from OblivionMP 1.1 to 1.2

OblivionMP 1.2 comes as a new server folder, and it needs Co-op Quest Sync **0.10.0** or later: the 1.1 build
doesn't load on it. Set the new server up as ReadyM describes (copy `saves`, `data`, `branding` and `config.json`
from the old server folder into the new one), then:

1. **Server:** copy `coop-quest-sync-state.json` and every `coop-quest-sync-strings*.json` from the old server
   folder into the new one, next to `server.exe`. They hold the shared progress, the settings and the game's text.
2. **Server:** copy the `CoopQuestSync` folder from the newest **0.10** zip into the new `<server folder>\mods\`. If you
   made `<old server folder>\mods\CoopQuestSync\server\config.json`, copy it into the new
   `<server folder>\mods\CoopQuestSync\server\` too.
3. **Server:** don't copy `coop-quest-sync-original-world.sav`. On its first start in the new folder, the mod keeps
   the 1.2 package's own start save there again, and the log says `Start save: now the prison cell (...)`.
4. **Server:** leave OblivionMP's own `AllowTimeSkip` and `HideWaitMenu` settings as they are. OblivionMP 1.2 turns
   waiting and sleeping off, and the mod brings them back with a vote (setting "Waiting and sleeping" on the page).
5. **Every player's PC:** nothing to do. The ReadyM Launcher updates OblivionMP to 1.2 before it connects you.

### Moving from OblivionMP 1.1.0 to 1.1.1

OblivionMP 1.1.1 also comes as a new server folder, and the mod doesn't change. Set it up as ReadyM describes (copy
`saves`, `data`, `branding` and `config.json` from the old server folder into the new one), then:

1. **Server:** copy `coop-quest-sync-state.json` and every `coop-quest-sync-strings*.json` from the old server
   folder into the new one, next to `server.exe`. They hold the shared progress, the settings and the game's text.
2. **Server:** copy the whole `<old server folder>\mods\CoopQuestSync\` folder into the new `<server folder>\mods\`
   (with your `server\config.json` in it, if you made one).
3. **Server:** don't copy `coop-quest-sync-original-world.sav`. On its first start in the new folder, the mod keeps
   the 1.1.1 package's own start save there again, and the log says `Start save: now the prison cell (...)`.
4. **Every player's PC:** nothing to do. The ReadyM Launcher updates OblivionMP to 1.1.1 before it connects you.

### Moving from an OblivionMP 1.0 server

OblivionMP 1.1 comes as a new server folder. Set it up as ReadyM describes (copy `saves`, `data`, `branding` and
`config.json` from the old server folder into the new one), then:

1. **Server:** copy `coop-quest-sync-state.json` and every `coop-quest-sync-strings*.json` from the old server
   folder into the new one, next to `server.exe`. They hold the shared progress, the settings and the game's text.
2. **Server:** copy the **0.8.0** `CoopQuestSync` folder from the zip into the new `<server folder>\mods\`. Don't
   copy the old 0.6 one: it doesn't load on 1.1.
3. **Server:** if you made `<old server folder>\mods\CoopQuestSync\server\config.json`, copy it to the same place in
   the new folder.

### The game's text (nothing to do)

The remaster keeps its text (NPC names, dialogue, journal entries) outside the plugins. That text belongs to
Bethesda, so the mod never ships it, and it never downloads anything onto anyone's computer. It reads the text from
each player's own copy of the game instead:

* **Players** (the conversation overlay): the add-on looks each line's text up in the running game, in the
  language the game is set to. With several languages in one party, everyone reads in their own.
* **The server** (the web page and chat lines) learns the text from the players' games. For each language it
  doesn't have yet, it asks one player of that language for the text, a batch at a time, in the background, once
  they're in the world (a few minutes for the whole game). It keeps it in
  `<server folder>\coop-quest-sync-strings.<language>.json` (for example `coop-quest-sync-strings.fr.json`), where
  updates of the mod don't touch it, so each language is learned once. Chat lines then reach each player in their
  own language. The web page uses the language set in `config.json` (`"Language"`, English by default), or whichever
  one it learned. A dedicated host without the game installed works the same way.

Until the first player has been in for a few minutes, the page shows names worked out from the game's ids ("Ysabel
Andronicus" from `LOC_FN_YsabelAndronicus`); everything else works.

The server's log says what happened (lines starting with `[QuestSync]`):

* `The game's text in fr (from the players' games): ...coop-quest-sync-strings.fr.json, 24730 of 24730.`: learned
  before. Done.
* `Couldn't read the game's text from OblivionRemastered-Windows.pak: ...no oo2core_9_win64.dll on this computer`,
  then `The server will learn the game's text from the players' games instead`: the usual case. The server also tries
  the game installed on its own computer, but the remaster's text is compressed with Oodle, whose library the Steam
  version doesn't include. Nothing to do.
* When a player joins: `Alice's game runs in fr.`, `Learning the game's text in fr from Alice's game ...`, progress
  lines, then `The game's text in fr is complete ...`.
* `Alice's game didn't send the text asked for in 45 s (is the CoopQuestSyncUI add-on running?)`: that player's
  add-on isn't running. The server asks another player of that language, or that player again next time they join.

To stop the server learning (if you only want a file you made yourself), set `"LearnTextFromPlayers": false` in
`config.json`. For the web page in another language, set `"Language"` (`de`, `fr`, `es`, `it`...).

<details>
<summary><b>Making the text file by hand</b> (optional, for hosts who'd rather not rely on the players)</summary>

1. **Server:** install [FModel](https://fmodel.app) and point it at the game (`<game folder>\OblivionRemastered\Content\Paks`).
2. **Server:** find `Localization/Game/en/Game.locres` (or your language instead of `en`), right-click it and choose
   **Export Raw Data**.
3. **Server:** with Python 3 installed, from a copy of this repository:
   ```sh
   python3 -I plugin/tools/locres.py path/to/Game.locres strings.json --keys mod/Content
   ```
4. **Server:** put `strings.json` in `<server folder>\mods\CoopQuestSync\server\` (next to
   `CoopQuestSync.Server.dll`) and restart the server. The server copies it to
   `<server folder>\coop-quest-sync-strings.json`, where it stays across updates, and logs
   `Copied the game's text to ...`. You can then delete the `strings.json` in `mods\CoopQuestSync\server\`.

A hand-made file always comes first; the log then says `The game's text: <server folder>\coop-quest-sync-strings.json`.
Never share that file or put it in a zip: it's Bethesda's text.

</details>

### Letting other people open the web page

By default only the server computer can open the page. To open it to your network, create
`<server folder>\mods\CoopQuestSync\server\config.json` on the **server** with:

```json
{ "WebBind": "0.0.0.0", "WebPassword": "pick-a-password" }
```

The page refuses to start on the network without a password. Don't open port 9060 to the internet.

### Updating to a new version

1. **Server:** stop the server.
2. **Server:** delete `<server folder>\mods\CoopQuestSync\` and copy in the new `CoopQuestSync` folder from the zip.
   If you had a `config.json` in its `server\` folder, keep a copy and put it back.
3. **Server:** keep `<server folder>\coop-quest-sync-state.json` and `coop-quest-sync-strings*.json`: they hold the
   shared progress, every setting from the web page and the game's text, and they're outside the mod's folder.
4. **Server:** start the server. Players get the update automatically the next time they join. If the update
   changes the add-on, a note on their screen asks them to restart the game once.

### Starting over

To wipe the shared progress, click **Reset all shared progress** on the web page. It clears the server's progress
and takes the hidden quest tokens back from everyone, so the quests don't come back on the next join. To reset a
single quest, open it on the page and use its reset button.

**A whole new world** (new characters for everyone, a fresh map): ReadyM's docs say to delete the server's `saves`
folder. Our own file lives next to it, not inside it, so delete it too:

1. **Server:** stop the server.
2. **Server:** move `<server folder>\saves\` and `<server folder>\coop-quest-sync-state.json` somewhere else (or
   delete them). The state file holds the shared progress, each nickname's last spot and every web page setting, so
   note any settings you changed first.
3. **Server:** start the server. Everyone joins as a new character, and the prison intro is offered again. Keep
   `coop-quest-sync-strings*.json` (the game's text) and `coop-quest-sync-original-world.sav` (OblivionMP's own start
   save): neither depends on the world.

### Uninstalling

1. **Server:** on the web page, turn **Start in the prison** off, then restart the server once. That puts
   OblivionMP's own start save back in `<server folder>\modloader\`. (Skipped it? With the server stopped, copy
   `<server folder>\coop-quest-sync-original-world.sav` over the `world.sav` inside `<server folder>\modloader\`.)
2. **Server:** stop the server and delete `<server folder>\mods\CoopQuestSync\`. You can also delete
   `coop-quest-sync-state.json`, `coop-quest-sync-strings*.json` and `coop-quest-sync-original-world.sav` from
   `<server folder>`.

Players have nothing to remove: the launcher only adds the mod's plugins while they play on the server.

## Part 2: every player's PC

### Nothing to set up for the plugins

The mod comes with two game plugins, `CoopQuestSync.esp` and `CoopQuestSyncDialogue.esp`. When you join, the ReadyM
Launcher copies them into the game and adds them to the game's plugin list (`Plugins.txt`); when you close the game,
it removes them and puts your `Plugins.txt` back as it was, so they never affect your single-player game.

**Don't add them to `Plugins.txt` yourself.** The launcher adds them anyway, so they end up listed twice and the
quest sync stops working (the server log says the plugin never answered the handshake). If you added them for an
older version of the mod, remove the two lines from **PC:**
`<game folder>\OblivionRemastered\Content\Dev\ObvData\Data\Plugins.txt`.

### First join

1. **PC:** join the server through the ReadyM Launcher, as usual. The launcher downloads the mod. The game starts
   straight in the multiplayer world, without the main menu.
2. **PC:** on your first join, the mod installs its add-on into
   `%APPDATA%\ReadyM.Launcher\Oblivion\Mods\CoopQuestSyncUI\`. It hides pop-ups while you catch up, moves you
   (back where you left, to a teammate, after a respawn), plays the voices and reads the game's text. A note in the top left corner tells you to restart
   the game; it stays until you do.
3. **PC:** quit the game and join again from the launcher.

From then on, joining is all there is to it. Within a few seconds of joining you should catch up on the party's
quests, without pop-ups. A brand-new character starts in the prison cell and makes their character
the game's own way, or starts at the sewer exit once someone on the server has played the intro (see
[USING.md](USING.md#how-it-plays)).

**Tip:** if the launcher says your join ticket expired, click **Join** in the launcher again. Each ticket is only
good for a short time. If you host and play on the same computer, join `127.0.0.1` rather than `localhost`.

### Checking it works

* Open your journal: quests the party has done should be there.
* Type `/qs mine` in chat: it lists the quests the server sees in your game.
* **PC:** `<game folder>\OblivionRemastered\Binaries\Win64\UE4SS.log` should contain lines starting with
  `[CoopQuestSyncUI]` after the restart.

If any of these don't happen, see [CONTRIBUTING.md](../CONTRIBUTING.md) for what to send.

### If the game crashes on load

**PC:** put an empty file named `off` (`off.txt` works too) in
`%APPDATA%\ReadyM.Launcher\Oblivion\Mods\CoopQuestSyncUI\` and restart the game. That switches the add-on off;
quest sync still works, but quest pop-ups show while you catch up, and voices, moves (back where you left, respawns,
trips to a teammate) and calm don't. Tell us whether the crashes stopped (see [KNOWN-ISSUES.md](KNOWN-ISSUES.md#the-ue4ss-add-on)). Delete `off`
to turn the add-on back on.

### Removing it

**PC (optional):** delete the add-on folder `%APPDATA%\ReadyM.Launcher\Oblivion\Mods\CoopQuestSyncUI\`. The
plugins need nothing: the launcher removes them whenever the game closes.
