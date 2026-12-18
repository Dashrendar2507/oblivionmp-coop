# Reporting issues and giving feedback

Thanks for playing Co-op Quest Sync! The mod is young, so every report helps, including "it just worked".

## Please test these

Some things we couldn't test ourselves yet, mostly because they need two or more players. If you try one, a
**Test report** saying what happened helps a lot, even when it simply worked.

* **Things happening twice.** OblivionMP replays conversation results, levers and message boxes on nearby players'
  games, on top of the mod's quest sync. Talk to a quest giver with a teammate nearby: does a journal entry, a quest
  pop-up, gold or an item arrive twice, or for the player who wasn't talking?
* **Waiting and sleeping** (the party vote). One player waits or sleeps, the others agree with **Alt+Y**: does
  everyone's clock move? Does the **level-up** screen appear after sleeping with enough skill increases? And the
  Dark Brotherhood's invitation, which comes while you sleep after your first murder: does Lucien Lachance show up?
* **Dying and getting back up on OblivionMP 1.3**: after R, Alt+G or a teammate's revive, are you back on your feet
  without a rejoin? Did "Still on the ground? Quit and rejoin" show?
* **Closing an Oblivion gate with two players.** One takes the sigil stone: is the other, inside the realm or
  outside near the gate, sent out or shown the gate closing too?
* **Shops by day and night.** Go into a shop in the day, especially in the Imperial City Market District: is the
  seller behind the counter, and does nobody call it trespassing? Does the door lock at night (on OblivionMP 1.3,
  some Market District doors don't; that's OblivionMP's)? And can you buy something (on 1.3.1)?
* **Back where you left on 1.3.** Leave the server somewhere, inside a building too, and join again: do you load in
  right there, without the travel screen? (The first join after the upgrade still uses the travel screen.)
* **Travel on 1.3** (OblivionMP's teleport): `/coop goto`, Alt+O and Alt+Y into another building and another city,
  and Alt+G after dying. Do you arrive next to your teammate? Does the server log say "trying the console"?
* **The load-order message.** With ReadyM Launcher 0.34.1 or later, do you still see "Your plugin load order differs
  from the server's" when you join?
* **Travel to a teammate** (`/coop goto <name>`, **Alt+O**), and to a conversation (**Alt+Y**): into a building,
  into a city, into the Shivering Isles. Did you arrive next to them, or somewhere odd (in a wall, at the door)?
* **Followers.** Recruit a follower (a quest companion or a hired one). Does it follow the player who recruited it,
  or another player?
* **Fights.** When one player starts a fight, do the NPCs attack the other players too? Does a teammate who walks in
  see the fight the same way?

## Before you report

1. Check [docs/KNOWN-ISSUES.md](docs/KNOWN-ISSUES.md). If your problem is there, only report it if you have
   something new (a quest where it happens, a log, a workaround).
2. Search the [open issues](https://github.com/Dashrendar2507/oblivionmp-coop/issues). If someone already reported
   it, add a comment with your details, or a 👍 reaction if you have nothing to add.
3. Make sure you're on the newest version (see "Mod version" below). The
   [Releases page](https://github.com/Dashrendar2507/oblivionmp-coop/releases) lists the latest.

## Opening an issue

Go to [New issue](https://github.com/Dashrendar2507/oblivionmp-coop/issues/new/choose) and pick a form:

* **Bug report**: something broke, or didn't do what the docs say.
* **Test report**: you played a session and want to say how it went, good or bad.
* **Feature request**: an idea or a missing co-op feature.

One problem per issue, please. Two unrelated bugs in one issue tend to get only one fix.

## What makes a good bug report

The fastest bugs to fix come with:

* **What you did**, step by step, from joining the server.
* **What you expected, and what happened instead.**
* **The quest** involved, if any. The web page and `/qs mine` show quest ids such as `MS93`.
* **The logs** (see below), from the session where it happened.
* **A screenshot or short video**, for anything you can see on screen.
* **How many players** were online, and whether you were the host.

## Where to find the logs

Attach logs as files (drag them into the issue box). Please don't paste long logs straight into the text. Logs
can contain player names and your computer's folder paths; look them over and blank out anything you'd rather
not share.

### Server log (on the server)

The `[QuestSync]` lines tell us what the mod saw. Either:

* copy the whole server console window, from start-up to the moment the problem happened, into a text file, or
* attach the newest log file from the server folder (the one with `server.exe`), if your server writes one, or
* copy the log from the **Terminal** tab of the OblivionMP admin panel (http://localhost:9050 on the server).

The console doesn't always show every line, so a log file is better when you can find one.

### UE4SS.log (on each player's PC)

This is the game-side log, including our add-on's `[CoopQuestSyncUI]` lines.

* Steam: right-click **Oblivion Remastered**, **Manage**, **Browse local files**, then open
  `OblivionRemastered\Binaries\Win64\UE4SS.log`. With the default Steam folder that's
  `C:\Program Files (x86)\Steam\steamapps\common\Oblivion Remastered\OblivionRemastered\Binaries\Win64\UE4SS.log`.
* Xbox Game Pass: in the Xbox app, the game's **...** menu, **Manage**, **Files**, **Browse**, then open
  `OblivionRemastered\Binaries\WinGDK\UE4SS.log`. Please also say in the report that you play from Game Pass.
* It's overwritten every time the game starts, so **copy it before you start the game again**.

### Versions and load order

* **Mod version** (on the server): the `"version"` line in `<server folder>\mods\CoopQuestSync\manifest.json`
  (open it in Notepad), or the name of the zip you downloaded, such as `CoopQuestSync-0.11.1.zip`.
* **OblivionMP version** (on the server): the name of the server package, such as `oblivion-server-win64-1.3.2`, or
  the SDK version in the server log's list of mods.
* **Load order** (on each player's PC): attach your `Plugins.txt` from
  `<game folder>\OblivionRemastered\Content\Dev\ObvData\Data\`.
* List any **other mods** you use, in the game (UE4SS mods, `.esp` plugins, graphics or performance mods) and on
  the server.

### The state file (on the server, when quests are involved)

`<server folder>\coop-quest-sync-state.json` (next to `server.exe`) holds the shared progress. Attach it when
quests sync wrongly. Never attach `coop-quest-sync-strings*.json` or a `strings.json`: those are the game's own text.

## Security issues

If you find a way for players to harm someone else's server or computer through this mod, please don't post the
details in a public issue. Open an issue that only says you found a security problem, and we'll arrange a
private way to share it.

## Contributing code

Pull requests are welcome. The [README](README.md#for-developers) explains how the mod works, how to generate the
plugins and how to build. Please open an issue first for anything bigger than a small fix, so we can agree on the
approach. Never commit or ship any of the game's own files (`Oblivion.esm`, the DLC plugins, `Game.locres`,
`strings.json`...). The **No game files** check fails a pull request that adds one. Before uploading a release
zip, run `python3 -I tools/check_no_game_files.py CoopQuestSync-x.y.z.zip`.
