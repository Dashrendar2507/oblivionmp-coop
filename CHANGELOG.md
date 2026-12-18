# Changelog

## Docs after 0.11.1

* **OblivionMP 1.3.2** works with 0.11.1 as it is (the SDK is still 1.3.0). The docs list 1.3.2 as supported, the
  INSTALL steps cover moving to any newer 1.3, and the known issues and report forms mention the Xbox Game Pass
  version that 1.3.2 lets players use (not tried with the mod yet; its UE4SS.log is under `Binaries\WinGDK`).

## 0.11.1 (test build)

* **Runs on OblivionMP 1.3.1** too (no rebuild: 1.3.1 keeps the 1.3.0 SDK). The docs now recommend 1.3.1, which
  fixes buying from NPCs, and INSTALL.md has the 1.3.0 to 1.3.1 steps.
* **Trips use OblivionMP's own teleport.** Back where you left, `/coop goto` and Alt+O, Alt+Y to a conversation,
  back to the party after dying, and a new character's trip to the sewer exit now go through OblivionMP 1.3's
  teleport instead of the game's console (`coc`, `cow`, `positioncell` run by the add-on). It reaches any building
  or world space, including interiors missing from the mod's table, and no longer risks the console crash. If a
  teleport hasn't arrived after 30 seconds, that trip falls back to the console. New setting on the page, "Travel
  with OblivionMP's teleport" (on); off goes back to the console for every trip.

## 0.11.0 (test build)

* **Built for OblivionMP 1.3.0** (SDK 1.3.0). It doesn't load on OblivionMP 1.2; 0.10.4 stays the version for 1.2.
  OblivionMP 1.3 names each area with its dimension (a copy of the world); the mod plays in the main world and keeps
  to it.
* **Back where you left, straight away.** OblivionMP 1.3 can start a character at a spawn point of the server's
  choosing. The mod keeps each player's spawn point where they last stood on the ground, so a player who joins again
  loads in right there, inside buildings too, instead of in the prison cell followed by a console trip behind the
  travel screen. The console trip stays for a first join after the upgrade, or when the spawn point didn't take. Off
  with "Put players back where they left". Not while a new character is still in the intro.
* **Shopkeepers keep their own hours again.** OblivionMP 1.3 runs NPCs' daily schedules even while nobody is near:
  shopkeepers open their door in the morning and lock it at night. So 0.10.4's "Shopkeepers at their counter", which
  moved sellers back to the counter through a part of OblivionMP that isn't meant for mods, is gone (it would fight
  1.3's own schedules). Shops are still open while their street door is unlocked, so nobody is trespassing in an
  open shop.
* **Docs**: moving a server from OblivionMP 1.2 to 1.3 (INSTALL.md), the 1.3.0 problems ReadyM's hotfix will fix
  (buying from NPCs, Market District doors that don't lock at night), and the tests that matter on 1.3.

## Docs after 0.10.4

* **The docs catch up with OblivionMP 1.2.** The known issues no longer list the 1.1 rebirth that needed a rejoin
  after dying (OblivionMP 1.2 fixed it) nor the menus that locked after a death (fixed in 0.8.0). The 1.1 notes that
  still hold on 1.2 (script replay, what scripts change in the world, random gates, hidden NPCs) are now under "How
  OblivionMP shares the game". The README lists the shared world (gates, scripted deaths, shops) and the wait and
  sleep vote, and the requirements name OblivionMP 1.2.0 and ReadyM Launcher 0.34.1. USING.md adds `/coop goto lock`,
  `/coop accept` and a note on the shared world; CONTRIBUTING.md and the issue forms ask for the tests that matter
  now (the vote, dying on 1.2, gates with two players, shopkeepers).

## 0.10.4 (test build)

* **Shopkeepers are back at their counter while the shop is open.** OblivionMP runs an NPC's daily schedule only
  while a player is near them; otherwise the server keeps them where a game last left them. In the Imperial City
  Market District, where a shop's upstairs is a room of its own, shopkeepers who went up to bed stayed up there and
  the shops had nobody to sell. Now, while a shop's street door is unlocked, a seller who is in another room is moved
  back to the spot they sell from: the same NPC, not a copy, and only while no player is in the shop or in the room
  they're in. It uses the way OblivionMP itself moves an NPC that walks through a door, which isn't a documented
  part of the SDK. New setting on the page: "Shopkeepers at their counter" (on). Shopkeepers still don't go home
  at night: that schedule isn't run by OblivionMP.

## 0.10.3 (test build)

* **Shops no longer count as trespassing while they're open.** In the game, a shop is off limits (red door,
  "Trespassing", other people telling you so) unless its owner is behind the counter on their own schedule. Under
  OblivionMP the owner's schedule isn't kept in every player's game, so a player could find every shop closed in the
  middle of the afternoon, with the door open. Now the shop's door decides, the way OblivionMP's server opens and
  locks shop doors on its own schedule (10:00 to 22:00 unless the host changed it): while a door into a shop from
  the street is unlocked, the shop is open in every player's game; once it's locked, it's closed as in the game.
  This covers the 74 places a street door leads into where someone sells or trains (shops, and a few trainers who
  work from home). Back rooms (upstairs, basements) stay private.

## 0.10.2 (test build)

* **Follows the launcher's plugin order.** ReadyM Launcher 0.34.1 changed how it loads `.esp` files, which may move
  the mod's two plugins in the players' load order. The server used to assume they sit right after
  `AltarESPMain.esp`; if they moved, items from the plugins after them (the Deluxe content) would have been shared
  under the wrong numbers. Now the server reads where the plugin really is from the first player's game and numbers
  the other plugins' items to match. Quest sync itself never depended on it.

## 0.10.1 (test build)

* **Waiting and sleeping work again, with a party vote.** OblivionMP 1.2 has one clock for the whole server and
  turns the wait menu off. The mod turns it back on. A player who waits or sleeps now asks the others: each gets a
  note ("Alice wants to sleep 8 hours") and has 30 seconds to agree with Alt+Y or `/coop yes`. When everyone has
  agreed, the time moves on for everyone; one `/coop no`, or no answer in time, and nothing happens. Alone on the
  server, the wait happens at once. New settings on the page: "Waiting and sleeping" (Vote, Anyone without a vote,
  or OblivionMP's own) and "Seconds to agree". `/coop test rest` lets one player try the vote with Ghost.

## 0.10.0 (test build)

* **Built for OblivionMP 1.2.0** (SDK 1.2.0). OblivionMP 1.2 doesn't load mods built for 1.1, so 0.9.10 and older
  don't load on a 1.2 server, and 0.10.0 doesn't load on 1.1. Nothing else in the mod changed: none of the SDK
  parts that 1.2 renamed (time, skills, poison) are used by the mod. Players have nothing to do: the ReadyM Launcher
  moves their game to 1.2 when they join a 1.2 server.
* **Getting back up after dying should work in place again.** OblivionMP 1.2 fixed its rebirth, which used to press
  the game's quick-load and did nothing without a quicksave. The mod's revive, Alt+G and R all go through that
  rebirth, so "Still on the ground? Quit and rejoin" should no longer show. Not tested in game yet.
* **Waiting and sleeping are off on OblivionMP 1.2** by default (one clock for the whole server). That is
  OblivionMP's setting, not the mod's. 0.10.1 brings them back with a vote.

## Docs after 0.9.10

* **Runs on OblivionMP 1.1.1.** OblivionMP 1.1.1 kept its SDK at 1.1.0, so the mod needs no new build: the 0.9.7 zip
  runs on 1.1.0 and 1.1.1 servers. The docs now recommend 1.1.1 and say how to move a server to it. Two 1.1.1 fixes
  help the mod: a player no longer counts as talking when two NPCs chat next to them (that could show the
  conversation overlay, freeze watchers and hold quest stages for nothing), and pressure plates and some objects
  that were never shared now behave the same for everyone.

## 0.9.10 (test build)

* **A crash after fast travel is fixed.** When the mod moved a player (back where they left on joining, to a
  teammate, into a building), the add-on waited for an open menu to close before it ran the move. If the player
  fast-travelled from that menu, the move still ran later, while the new place was loading. The game crashed, and
  without the crash the player would have been pulled back. Now the add-on waits out every load (and a few seconds
  after it) before it runs any console command. A move asked for before the player went somewhere else is called off,
  and the black travel screen lifts. This covers every console command the mod uses and every kind of load: doors,
  fast travel and the mod's own trips. The add-on update takes one restart of the game, as usual.

## 0.9.9 (test build)

* **Oblivion gates close for everyone.** When a player took a sigil stone, the gate closed only in their own game.
  It stayed open for everyone else, and a player still inside had to walk out (Kvatch, reported by a tester). Now,
  when a gate closes in anyone's game, the server tells every player's game. Anyone inside that gate's realm is sent
  out through it, the same way as the player who took the stone, and anyone near the gate sees it close. The
  gate's own quests then go on in every game as they do in single player (Kvatch: Savlian Matius moves on). This
  covers every gate a player can enter: Kvatch, the main quest gates and all 96 others. A player who joins later
  finds the gate closed too.

## 0.9.8 (test build)

* **Two crashes while listening in on a conversation are fixed.** Both came right after an NPC's voice line was played
  for a watcher. After a door, the add-on stopped the last voice using a game object that the door's load had already
  freed. It now looks the voice up again and never keeps a game object across a load. The other crash came while the
  game was still loading the world around the player. Voice lines now stay silent for 5 seconds after joining, a load
  or a step into another cell (the text still shows). The add-on update takes one restart of the game, as usual.

## 0.9.7 (test build)

* **The Emperor's death comes from the server now.** In 0.9.6 the plugin killed him in the player's own game when the
  assassin struck, and the game broke right there. Now the plugin only reports the blow, and the server kills him for
  everyone, the way it already kills Captain Renault in the first ambush (which works). The same goes for every other
  kill on a given attacker's hit.

## 0.9.6 (test build)

* **The Emperor dies to the assassin again, and the prison intro goes on.** The game kills him with his own script
  when the final assassin's blow lands, but under OblivionMP that hit never reaches his script: the blow played, he
  lived, and the intro kept you frozen waiting for his death. The same goes for every script that kills an actor when
  a given attacker hits it. The plugin generator now finds all of them (the Emperor, Captain Renault, the orcs at the
  Shivering Isles gate), and the plugin kills the actor once that attacker has fought it up close for a moment, under
  the same conditions as the game's script. The rest of the game's scripts then go on from the death.

## 0.9.5 (test build)

* **Every menu a quest opens waits like the birthsign menu now.** 0.9.4 fixed the Emperor's line only. The plugin
  generator now finds every quest stage at which a script opens a menu, and every NPC line waiting for that stage. In
  the game and its DLCs that's the birthsign menu (the Emperor) and the class menu at the sewer exit (Baurus, who had
  the same problem). Those lines wait until you've picked something: if you keep what you had or make your own class,
  a minute; in any case at most five.

## 0.9.4 (test build)

* **The birthsign menu in the prison can be closed again.** The game pauses while that menu is open, so the
  Emperor's next line waits for it. OblivionMP doesn't pause: the Emperor started talking under the open menu, which
  then couldn't be closed. The plugin's copy of that line now waits until you've picked a birthsign (if you keep the
  one you had, a minute; in any case at most five).
* **Leaving during the prison intro and coming back puts you at the sewer exit.** Every join loads the server's
  start save, the prison cell with the wall whole, but the shared Emperor, Blades and wall have moved on, and the
  intro can't be played twice. You now get the sewer-exit start instead (with the Amulet of Kings if the Emperor
  hadn't given it to you yet), without the character menus: your character is made already.

## 0.9.3 (test build)

* **Bodies placed dead can really be looted now.** 0.9.2 marked them dead once, but the game that runs them reports
  them with no health at all, which the server doesn't count as a corpse, and the loot was still refused. The server
  now marks them dead again whenever that happens, and right before every loot.

## 0.9.2 (test build)

* **Bodies placed dead can be looted (world state sync, part 3).** The game puts many actors in the world already
  dead: skeletons, bodies, the dead goblin with the lockpicks and the key in the prison's cave (787 in Oblivion.esm).
  The OblivionMP server took them as alive, so it refused to let anyone take their things ("not a container or a
  corpse"). The server now marks them dead once a player's game reports them.

## 0.9.1 (test build)

* **NPCs that quests bring in appear for everyone (world state sync, part 2).** Many quests keep NPCs and creatures
  hidden until a script shows them: an ambush, someone who turns up for a quest, the rats that break through the
  prison wall. The OblivionMP server never had these (a game only reports the actors it shows), so it refused the
  script's request to show them and they never came. The server now creates them itself, still hidden, from the
  server's own seed (868 in the base game and its DLCs) once a player is in their area, so the script's request goes
  through for everyone. They get their usual gear. Hidden leveled creatures (a random pick from a list) are left out
  for now. Setting: "NPCs that quests bring in" (on).

## 0.9.0 (test build)

* **Deaths by script are shared (world state sync, part 1).** Vanilla quests kill many NPCs with a script command
  instead of damage (106 actors in Oblivion.esm: Captain Renault, Glenroy and the Emperor in the prison, quest
  victims...). Under OblivionMP that death stayed in the game that ran the script: the server kept the NPC alive and
  brought it back for everyone. The plugin now watches those actors, and when one dies in a player's game while they
  play, the server kills it too, so it is dead for everyone, including players who join later. Actors a script also
  brings back (the Arena's combatants) are left to the game.
* **The wall in the prison crumbles after the first ambush.** Two rats push it in, but they start hidden, and the
  OblivionMP server refuses a script's request to show an NPC it doesn't have ("NoEntity"), so they never came and
  the intro was stuck. The plugin now crumbles the wall itself if the rats haven't done it 15 s after they should
  have come.
* **Captain Renault dies in the first ambush of the prison intro.** In the game she dies by script when the assassins
  strike, but under OblivionMP that death stayed in one player's game: the server kept her alive and brought her
  back, and the intro waited for her. The server now kills her at the same moments (an assassin hits her, or
  assassin 1 or 2 is hit), and in a world where the intro got stuck, once all four assassins are dead. The plugin
  then moves the intro on. The assassins' missing armor and mace (summoned by a spell OblivionMP doesn't keep) are
  still OblivionMP's to fix.

## 0.8.2

* **Back where you left after leaving the sewers.** Every join loads the server's start save, the prison, so the
  game thought a returning player's intro was under way again: the mod kept them in the prison cell instead of
  taking them back, held the party's progress, and the vanilla tutorial ran again. The plugin now knows from the
  character's own "left the sewers" quest token (MQ01 88, kept on the server) that they are out, and ends the intro
  in their game at once. Players who already left on 0.8.0 or 0.8.1 have that token, so it works for them too.
* **Rejoining before going through the sewer gate puts you back at the sewer exit** (after the skip), instead of in
  the prison cell with the intro running.
* **Choosing the prison intro opens the race menu at once** (name, race, face). The start save is past the intro's
  own race menu; the intro still shows the birthsign and class menus later.
* A new character with a nickname that was used before is never taken to the old character's last spot.

## 0.8.1

* **Giving a stage on the web page right after resetting its quest works.** It reached nobody ("pushed MQ02 10 to
  0 player(s)"): after a reset, the server kept taking every token of that quest from players in game until they
  rejoined, including the ones an admin gave again. Now only the stages their game already had stay taken; a stage
  an admin gives (page, `/qs push`) or that they reach from then on counts at once.
* **Giving a stage to everyone waits for players in the prison intro.** They get it with the rest of the party's
  progress when they leave the sewers, as with auto sync, instead of in the prison (MQ02 stages end the intro). The
  log says who got it now and who waits.
* **Resetting a quest says what happens in game.** It is out of the shared progress at once; a player whose game
  has stages of it gets a chat line that their journal keeps it until they rejoin (nothing in the game can undo a
  quest stage while it runs). The server log names them, or says nobody in game had it.

## 0.8.0 (first public release, for OblivionMP 1.1)

The 0.7.0 test builds were never released; everything in them is here.

* **Built for OblivionMP 1.1.0** (SDK 1.1.0). It doesn't load on an OblivionMP 1.0.x server, and 0.6 and older don't
  load on 1.1. Moving a server: see "Moving from an OblivionMP 1.0 server" in docs/INSTALL.md.
* **New characters are set up on their first join.** OblivionMP 1.1 starts every new character as the same preset
  (a level 1 Dunmer near Aleswell, with that character's gear and a few quests under way). A character with no save
  on the server yet gets an empty bag except the starter kit, then the race, class and birthsign menus. The quest
  stages that preset comes with are never shared or announced, and the party's progress reaches the new player once
  the setup has run. Setting "Set up new characters" (on), with "Starter kit". The setup first takes them to the
  sewer exit, just inside the gate where the game's own start ends, and opens the menus there (setting "New
  characters start at the sewer exit", on; needs the CoopQuestSyncUI add-on).
* **Friendly fire is off by default**: OblivionMP 1.1 tells the server who hit whom, so a player's hit on another
  player is refused and does no damage. Healing still works, and NPCs hurt everyone. Setting "Friendly fire".
* **Esc and the inventory work after a rejoin and after a respawn.** On OblivionMP 1.1, moving a player by
  writing their position from the server left Esc and the inventory dead until the next loading screen, so
  every rejoin outdoors ("Taking you back to where you left") and every Alt+G respawn locked them. Players are
  now moved through their own game's console (`player.positionworld` outdoors, `player.positioncell` inside),
  which needs the CoopQuestSyncUI add-on, like trips into buildings already did.
* **Dying no longer locks the menus for good.** OblivionMP 1.1's rebirth (its R key, and our revive and respawn,
  which use it) heals the player in their game, but its server ignores that heal for a dead player, so the
  character was saved dead and Esc and the inventory never opened again for it. The server now gives the health
  back itself once the player is up, and on joining for a character that was already saved dead. The rebirth's
  reload doesn't run on 1.1 either: if you're still on the ground afterwards, quit and rejoin (the game says so).
* **New characters start in the prison cell.** OblivionMP starts every new character from the server's start save
  (world.sav in its modloader folder), by default a ready-made character near Aleswell. The mod now ships a save
  made in the prison cell and puts it there each time the server starts, keeping OblivionMP's own file next to the
  state file (coop-quest-sync-original-world.sav). Setting "Start in the prison" (on by default) turns it off and
  puts OblivionMP's save back, from the next server start. Players' games get the new save on their next join.
  New characters then get the game's own window: play the prison intro, or skip to the sewer exit. The prison is offered until someone has played the intro and left the sewers, and again
  on a new server world. New characters from OblivionMP's own save still get the setup above. The stages a new
  character starts with are taken from the latest new character, so a changed start save is picked up by itself.
  "New players start" is now "Ask" by default.
* The start window stays up until it is answered: OblivionMP doesn't pause the game for it, so a timer used to show it
  a second time underneath, and it came straight back after the first click. It now comes back only if it was lost
  (by a load) and the player walks about. The remaster puts "[NL]" (no localized text) in front of a plugin's text;
  the CoopQuestSyncUI add-on takes it off the start window's question and buttons. After a sewer exit skip, the race, class and birthsign menus wait until the player has
  arrived there. The window waits until no other menu is open, and the skip waits until every menu is closed: the
  move to the sewer exit with the Esc menu still open under the window left the race menu showing only its camera.
* Our plugins go right after AltarESPMain.esp in the server's load order, where the ReadyM Launcher (0.32+) puts
  them, so DLC and Altar items keep their ids.
* Includes everything from the 0.6 test builds below.

**From the 0.6 test builds**

* **New players choose where to start**: a player who has never left the sewers gets the game's own message box on
  their first join: "Play the prison intro" or "Skip to the sewer exit". The prison is only
  offered until someone has left the sewers on the server (the Emperor and the Blades are shared, so the intro plays
  once per world). The sewer exit start sets "Deliver the Amulet" in the player's journal, gives the Amulet of Kings
  and a starter kit, puts them just inside the sewer gate, and opens the race, class and birthsign menus; the gate
  then offers to change them again, as in the game. Settings "New players start", "Offer the prison intro",
  "Starter kit" and "Take back spare amulets"; `/qs newstart`. config.json: `StarterKitItems`.
* **The party's progress no longer breaks a new player's intro**: shared stages wait until the player is out of the
  sewers. Replaying "Deliver the Amulet" on join stopped the intro and left a new player stuck in the prison cell.
  Players who haven't left the sewers aren't taken back to where their nickname last played, and can't travel to a
  teammate until they're out.
* The plugin generator's script compiler knows `MessageBox` with buttons, `GetButtonPressed`, `MoveTo` and
  `AddTopic`, checked byte for byte against the game's own scripts.
* **Revive and respawn bring you back to the party.** OblivionMP brings a dead player back with its "rebirth", which
  reloads the player's own save, so Alt+G put you wherever your save was (2026-11-12), and the server's move right
  after it was lost during the load. Now the travel screen goes up before getting back up, the client tells the
  server when the reload is over, and the server then takes you next to whoever revived you, next to the leader
  (any area now, into buildings and cities through the add-on), or back to your last safe spot. Nothing moves you
  while the reload is still running.
* **Every move through a load is behind the black screen**, not only a join's or a trip to a teammate's: the test
  join with Ghost (Alt+Y during `/coop test talk`), `/coop test back` and `/coop test goto` showed the new place and
  then the jump.
* **Travel to a teammate any time**, not only to a conversation: `/coop goto <name>` (the start of a name is
  enough) takes you next to them, into their building or world space too, behind the black travel screen. The new
  goto key, **Alt+O**, goes to the last teammate you picked, else the leader, else the only other player. Not while
  down, talking or (setting) fighting, and once per cooldown (60 s). The teammate sees "Alice is coming to you".
  `/coop goto lock` makes teammates ask first: you see "Alice wants to come to you" and let them with Alt+Y or
  `/coop accept` within 20 s. Kept in the state file. Settings "Travel to teammates any time", "Seconds between
  trips", "No trips during a fight", and the Goto key.

* **OblivionMP's own rebirth is a respawn.** OblivionMP gets a dead player up by itself after some seconds (and at
  once with R, even while typing in the chat). The mod now notices it and, once its reload is over, takes the
  player to the party or their last safe spot, as with Alt+G. While you're down, a note under OblivionMP's "You
  died" message says what to do. `/coop test heal` is `/coop test revive` without an R in it.
* **No endless load after Alt+G**: the travel screen no longer goes up while the rebirth's reload runs. After a
  revive, the trip waits for that reload to settle (6 s), and a move the game ignored falls back to `coc`.
* **A trip waits for the chat to close** ("Co-op: close the chat to travel."): a load with the chat open breaks
  OblivionMP's chat. Cancelled after 40 s.
* **Arrive inside on the spot**: travel into a building or dungeon goes straight to the spot with `positioncell`
  instead of the door first, so NPCs by the door don't greet you on the way in. config.json `ArriveInsideDirectly`.
* **Calmer join**: the add-on waits 8 s after the catch-up and 4 s after a menu before a console command, after a
  `coc` crash on join; a trip that didn't land after 45 s tries another way.
* **Lockpicking, pickpocketing and bartering shown again**: the remaster's own screens don't raise the original
  game's menu numbers, so the add-on now tells the server which screen is open. Getting caught pickpocketing isn't
  bartering, and a merchant's barter screen counts as bartering even after the remaster ends the talk.
* `/coop calm near` keeps the NPCs calm; the voice stops at once when you leave a conversation.
* **New-start fixes**: skipping the intro now finishes (kit, character menus), and a brand-new character with an old
  nickname isn't taken to that nickname's last spot from the race menu.
* A quest reset during a session can't be undone by a stage pushed for that quest in the same session.
* Web page: the keys' description gets the full width.
* **Docs** rewritten for the public release: every install step says whether it happens on the server or on a
  player's PC, with the full path.

## 0.5.4 (public test)

* **`/coop calm near` calms every NPC fighting within 15 m of you**, plus the closest one. It used to calm only the
  closest: with two attackers, the other kept fighting and the calmed one joined back in.

## 0.5.3 (public test)

* **`/coop calm` works in dungeons.** OblivionMP gives most NPCs inside dungeons no area on the server, so `/coop calm`,
  `/coop calm near` and `/coop calm <name>` skipped them and only `/coop calm all` stopped the fight. Those NPCs now
  count when they are within about 40 m of a player in that area (`near` keeps its 15 m). The log says how many were
  taken this way.
* **`/coop calm <name>` finds the player** without minding case or the dot at the end of a ReadyM name
  (`dashrendar2507` finds `dashrendar2507.`), and with just the start of a name when only one player matches.

## 0.5.2 (public test)

* **The server learns the game's text from the players' games**, so nobody makes a file by hand. Each player's
  client says which language its game runs in; for each language the server lacks, it asks one player of that
  language for the text, 200 keys at a time, in the background once they're in the world, and their add-on looks it
  up in the running game. Kept as `coop-quest-sync-strings.<language>.json` next to the state file. "X advanced ..."
  chat lines now reach each player in their own game's language. `/coop test status` shows your game's language.
  A host's own `coop-quest-sync-strings.json` still comes first. config.json: `LearnTextFromPlayers` (on). No add-on
  change, so no game restart.

* **Docs**: the README, install guide and known issues say why the server can't read the game's text from its files
  on a standard Steam install (no `oo2core_9_win64.dll`, and the mod never downloads one) and list every log line
  about it. `mod/TESTING.md` is rewritten, with a test for the server's text and the PC or server location of every
  file.

## 0.5.1 (public test)

* **The game's text survives updates**: the server keeps it as `coop-quest-sync-strings.json` in its own folder,
  next to `coop-quest-sync-state.json`, instead of `strings.json` inside the mod's folder (an update wiped it and
  quest names showed as ids). An old `strings.json` next to the DLL is copied there once.
* **Esc works after the catch-up**: the add-on closes each Quest Added pop-up only with the game's own Continue. Its
  fallback, CommonUI's DeactivateWidget, hid the pop-up but left the game thinking a menu was open.
* The world fades to black around a move only with a client that brings it back (it writes `fade-ok` in the add-on
  folder); an older client left it black for 40 s. At most 20 s now.
* **Admin-only commands**: `/qs push`, `/qs auto`, `/qs source`, `/qs reset`, `/coop calm`, `/qsprobe` and
  `/coop test` are for admins: the ReadyM admin panel's admins (read from its `data/web.db`), plus players added
  with **Make admin** on the co-op page. **Co-op settings > Commands** can open them to everyone. `/qs whoami` shows
  your ReadyM id and status; `/coop test asghost on|off` tests the refusals alone. config.json: `PanelDatabase`.
* **Black screen while travelling**: when the server puts a player back where they left on join, or takes them to a
  teammate (Alt+Y) through another load, their screen fades to black with one line ("Taking you back to where you
  left...") and lifts once they stand in the right spot, so the save's spot, the door and the jumps stay hidden. It
  steps aside while a menu stays open for more than 2.5 s (a quest pop-up the add-on couldn't close), until the
  add-on has run the move; the add-on's own quick close of the catch-up's pop-ups no longer flashes the game. A coc or cow tears
  down OblivionMP's pages as its load starts, so the add-on first fades the world to black with the game's camera
  fade and brings it back once the client sees the player in the new place (20 s at most): no second of the game
  before the load. Setting "Black screen while travelling" (on).
* **Console commands wait for a quiet moment**: the add-on runs them one at a time, not during the join's quest
  catch-up, and not while a menu is open or within 2 seconds of one opening or closing. A `coc` run just as the game
  closed the quest pop-up crashed the game (2026-11-07). After 30 seconds a command runs anyway.
* Back where you left: the server checks 2, 5 and 10 seconds after the move whether the game put the player back at
  the door, and moves them again if so.
* **Travel to a conversation**: while a teammate talks to an NPC, Alt+Y takes you next to them, whether you're
  listening in or not, into their building or another world space too (through the add-on). Setting "Travel to a
  conversation"; `/coop join` does the same.
* **Calm fights**: `/coop calm` (your area), `/coop calm <name>` (their area, and their bounty), `/coop calm all`
  and `/coop calm near`, and **Calm** buttons on the web page, for fights that went wrong. Through the add-on.
* **The follow key is now Alt+U** (it was Alt+L; L also hides the game's interface, compass included). A server
  that had L moves to U.
* The add-on's console commands (pin/back, travel, calm) use the call other Oblivion Remastered mods use.
* Console commands try the shapes OblivionMP's UE4SS accepts (it wants four arguments where other mods pass three).
* Voices play at the player's spot without a callback (the callback version crashed the game).
* The game's text lookup reads the list of string tables the way OblivionMP's UE4SS returns it.
* `/coop calm` leaves alone fighting NPCs the server can't place in an area: StopCombat on those crashed the game.
* **The "Quest Added" pop-up closes itself during the join's catch-up**: the add-on presses its Continue
  (OnQuitButtonPressed on WBP_ModernMenu_QuestSkillPopup_C, found with a diagnostic on 2026-11-07), so joining stays
  silent. A quest that arrives later, live, still shows its pop-up.
* The restart note waits until you're in the world (one made during the join's loading screen was lost).
* The "you are down" message warns that R is OblivionMP's own rebirth, which reloads the save.
* **Fewer crashes on load**: the add-on no longer watches every new object the game makes (thousands during a load),
  no longer keeps the player controller, and does all its game work in one job at a time on the game thread. The
  crashes on loading a save and after the join pop-up came from UE4SS's background thread. The HUD hook is
  registered when the add-on starts, Lua's garbage collector only runs on the game thread, and the add-on no longer
  reloads itself while the game runs.
* An empty file named `off` (or `off.txt`) in the add-on folder switches the add-on off (restart the game), to tell
  whether a crash comes from it; one named `lite` stops only its regular menu checks.
* Voices are looked up in the game's own folders (one per race and sex).
* A revive or respawn waits until the chat or menu is closed (getting up with the chat open left it stuck).
* The server log says who fights where and in whose game (`Combat:` lines), to see what is shared already.

* **Voices for watchers (experimental)**: while listening in, you hear the NPC's voice with each line, from nowhere,
  using the game's own sounds. Setting "Watchers hear the voices". `/coop test voice` plays one.
* **No game text to set up**: each player's add-on looks the overlay's text up in the running game, in the language the game is set
  to. The server reads it too when the game is installed on the server computer (`GameFolder` and `Language` in
  `config.json`), for the web page. The FModel route still works as a backup. Nothing is ever downloaded.
* The dialogue plugin no longer carries the voice actors' direction notes.
* **Restart note**: when the co-op mod updates the add-on, a note stays in the top left corner until you restart the
  game (the add-on loads once, when the game starts).
* The conversation overlay steps aside while the map or another menu is open.
* Fixes: silent catch-up on join (the HUD's text has a hidden prefix), the add-on's console commands, and a join
  that skipped the restore after a long loading screen.

## 0.5.0 (public test)

* **Stage effects for everyone, with switches.** Quest stage scripts that act on the player are tagged Teleport,
  Combat, Items, Status, Faction ranks or Cut scene (446 stages in 181 quests). Each tag has a switch for live,
  on join and on rejoin.
* **Knights of the Nine, the DLCs and the remaster's own plugins** are covered (287 quests).
* **Shared conversations**: an overlay shows teammates' conversations, players in the same area are frozen until
  they end, and menus (barter, persuasion, training, lockpicking...) are announced. Alt+L leaves or follows a
  conversation, and following can be made opt-in.
* **Revive and respawn**: you go down instead of dying. Alt+H revives a teammate, Alt+G respawns next to the party.
* **Back where you left**: on join you come back where you left, inside buildings too.
* "Leader only" progress, chat announcements, shared dialogue rewards, optional quest-item sharing, tags over
  heads, level scaling and difficulty.
* Every setting is on the web page and kept across restarts. Keys can be changed there.
* The `CoopQuestSyncUI` UE4SS add-on now installs itself on the first join (restart the game once).
* Players no longer copy plugins by hand: the launcher installs them on join.
* `/coop test` commands to try everything alone with a pretend teammate.

## 0.4.0

* Web admin page on port 9060: every quest, its stages and who has them; give a stage to everyone, reset a quest.
* Source player: share only one player's progress.
* The tutorial (MQ01) is no longer shared: it caused pop-ups on rejoin.

## 0.3.0

* All vanilla quests.
* Silent catch-up on join (no quest pop-ups), through the `CoopQuestSyncUI` add-on.
* Join handshake, and rewards from replayed stages are taken back.

## 0.2.0

* First working sync, for two quests: a stage finished in one game reaches the server and the other players, and
  comes back after a rejoin.
