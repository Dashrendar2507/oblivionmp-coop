# Known issues and limits

Co-op Quest Sync is young, and these are the things we already know about. If you hit one of them, there's
no need to report it again, unless you have something new to add (a quest where it happens, a log, a way around
it). OblivionMP itself also has [known issues](https://docs.ready.mp) that aren't caused by this mod.

## Before you install

### Everyone needs the Deluxe plugins

Our plugins are built on top of every official plugin of the game, including `AltarDeluxe.esp`. A player whose
game is missing one of them can't load our plugins, and nothing gets synced for them. If that's you, please
[open an issue](https://github.com/Dashrendar2507/oblivionmp-coop/issues/new/choose) with your `Plugins.txt`: a
version without the Deluxe dependency can be built.

### Who counts as an admin comes from the panel's own database

The SDK doesn't tell mods who the server's admins are, so the mod reads the ReadyM admin panel's database
(`data/web.db`) to find them. That file's layout isn't documented and could change with a server update. If it can't
be read, the server log says why, and only the admins added on the co-op page (**Make admin**) can use the admin
commands.

### The game's text comes from the players' own games

Each player's add-on looks the overlay's text up in the running game, so the overlay always has words. The server
can't read the game's files on a standard install (the remaster's text is Oodle-compressed and the game ships no
`oo2core_9_win64.dll`; the mod never downloads anything), so it learns the text from the players' games instead:
a few minutes in the background, the first time a player of each language joins. Until then the web page shows
names worked out from the game's ids.

* Any player of a language can teach the server that language's text, so a player with a modded or tampered game
  could put odd names on the page and in chat. Only keys the server asked for are taken, the first answer wins, and a
  host's own file always comes first. Delete `coop-quest-sync-strings.<language>.json` to learn it again, or set
  `"LearnTextFromPlayers": false`.
* The web page shows one language (`"Language"` in config.json, English by default, or the first one learned).
* Only English has been tried so far.

## OblivionMP 1.3

Versions 0.11.0 and later are built for OblivionMP SDK 1.3.0 and run on OblivionMP 1.3.0, 1.3.1 and 1.3.2 (the SDK
didn't change in 1.3.1 or 1.3.2); they don't load on 1.2. They haven't been played in game yet. What's to know about 1.3:

* **Use OblivionMP 1.3.1.** On 1.3.0, buying from NPCs doesn't work (the item never reaches your inventory, and the
  others still see it in the merchant's stock); 1.3.1 fixes it, along with NPCs that wouldn't follow you through a
  door and three crashes.
* **Xbox Game Pass hasn't been tried with the mod.** OblivionMP 1.3.2 lets players join from the Game Pass version of
  the game (the server must be on 1.3.2, and players need ReadyM Launcher 0.36.0). Nothing in the mod is tied to
  Steam, but its UE4SS add-on and the way the game's text is read from the game's files have only run on Steam so
  far. If a Game Pass player gets no quest pop-up closing or no overlay text, please report it with their
  `UE4SS.log` (in the game's `OblivionRemastered\Binaries\WinGDK\` folder).
* **Some shop doors don't lock at night** (OblivionMP, still listed on 1.3.2), in the Market District for example.
  The mod treats a shop as open while its street door is unlocked, so those shops stay open at night too: no
  trespassing there.
* **Shops follow their shopkeepers again.** OblivionMP 1.3 runs NPCs' daily schedules even while no player is near:
  shopkeepers unlock their door in the morning and lock it at night, the way the single-player game does. The mod
  still follows the door (open door, no trespassing; locked door, the shop is closed), so you can't be caught
  trespassing in a shop that closes while you're inside, and a few trainers who work from home have their house open
  while its door is unlocked. The 0.10.4 setting that moved shopkeepers back to their counter is gone: 1.3 does it.
* **Back where you left uses spawn points.** OblivionMP 1.3 doesn't keep where a character stood: without help, every
  join starts at the world save's spot, which is the prison cell with the mod's start save. The mod gives each
  player a spawn point where they last stood on the ground, so OblivionMP starts them there, and only teleports them
  (behind the travel screen) when that didn't happen, as on a first join after the upgrade. A spawn point also
  applies after a rebirth: you get up where you last stood, and the mod then takes you to the party as before.
* **Trips use OblivionMP's own teleport** (since 0.11.1): back where you left, `/coop goto` and Alt+O, Alt+Y to a
  conversation, back to the party after dying, and a new character's trip to the sewer exit. It works for any
  building or world space, with no console command and no add-on, so the occasional crash when the add-on ran `coc`
  is gone with it. Every teleport goes through a loading screen, even a short hop in the same place. If a teleport
  hasn't arrived after 30 seconds, the mod tries the console way for that trip. Untested in game so far: if trips
  misbehave, the host can untick **Travel with OblivionMP's teleport** on the web page to go back to the console.
* **Waiting and sleeping go through a vote** (since 0.10.1). OblivionMP keeps one clock for the whole server and
  turns waiting off out of the box. The mod turns the wait menu back on and asks the other players before the clock
  moves ([how it plays](USING.md#how-it-plays)). Under OblivionMP your character never really sleeps: the clock jumps
  forward instead. So quests that start *while* you sleep, like the Dark Brotherhood's invitation after your first
  murder, may not start. Untested so far; please report what happens. To show the wait menu the mod uses a part of
  OblivionMP that isn't meant for mods (it's still there in 1.3). If a later OblivionMP changes it, the menu stays
  hidden and the player's log says "Could not show the wait menu": the host then sets `"HideWaitMenu": false` in
  `<server folder>\mods\OblivionMp.Sdk\client\config.json`, and the vote works again.
* **OblivionMP 1.3 loads cells only while a player is in them.** The mod's world sync (scripted deaths, quest NPCs,
  gates, dead bodies) was written when the server kept every cell it had seen. It should work the same, as each of
  them happens where a player is, but it hasn't been tried on 1.3: please report an NPC who comes back to life, or a
  quest NPC missing for one player.

## How OblivionMP shares the game

OblivionMP 1.1 changed how the game runs, and 1.2 and 1.3 work the same way:

* **The game's own scripts are shared by OblivionMP.** By default, OblivionMP replays conversation result scripts,
  scripted activations (levers, buttons), triggers and message-box buttons on nearby players' games. With the mod's
  quest sync on top, a quest stage, a journal entry, gold or an item may arrive **twice**, once from OblivionMP and
  once from the mod, or reach a player who wasn't in the conversation. If you see it, please report the quest and
  stage, and whether the other player was nearby.
* **Other changes scripts make to the world stay in one player's game.** OblivionMP shares NPC health, positions
  and containers, but not what a script changes otherwise. The mod shares NPCs killed by a script (since 0.9.0),
  bodies the game places dead (0.9.2), closed Oblivion gates (0.9.9) and whether a shop is open (0.10.3). Still not
  shared: which random gates are open (each game picks its own), and things a script shows, hides, locks or unlocks.
* **Random Oblivion gates lead to a realm each game picks.** Two players going through the same random gate can end
  up in different realms. When the gate is closed, everyone who came in through it is sent out, whichever realm
  they are in. A player who got into a random gate's realm another way (teleporting to a friend) isn't sent out:
  walk out through the realm's own gate. The gates of Kvatch, Bruma, Cheydinhal and the Great Gate have one realm
  each, so everyone inside is sent out. Closing a gate with two players in game hasn't been tested yet.
* **Some NPCs a script brings into the world may still never appear.** Many quests keep an NPC hidden until a script
  shows it. Since 0.9.1 the server makes these NPCs itself so the script can show them, but not the hidden leveled
  creatures (a random pick from a list, about 400), nor anything that appears because a hidden marker is switched
  on. Please report the quest if someone who should show up never does.
* **The game starts straight in the multiplayer world**, without the main menu, and there are no local saves: your
  character is kept on the server.
* **"Your plugin load order differs from the server's, DLC areas will not sync"** showed briefly on every join with
  older ReadyM Launchers. They added the mod's two plugins after `AltarESPMain.esp` and before `AltarDeluxe.esp`,
  and OblivionMP then found `AltarDeluxe.esp` in a different place than the server has it. The mod's quest sync
  isn't affected, but content from the Deluxe plugin may not sync between players. ReadyM Launcher 0.34.1 changed
  how it loads `.esp` files, which should end this message; tell us if you still see it. Adding the plugins to
  `Plugins.txt` by hand doesn't help (it lists them twice and breaks the sync). Since 0.10.2 the server follows
  wherever the launcher puts the mod's plugins (the server log says `Our plugin is in load order slot ...` when it
  isn't where the mod expected).

## Quests

* **Quest scripts run in each player's game.** When a stage is shared, the game runs that stage's script for every
  player who gets it. Most stages are fine. The effect switches on the web page decide whether teleports, fights,
  items, statuses, faction ranks and cut scenes happen for the players who didn't reach the stage themselves. Some
  quests may still behave oddly, especially ones that depend on where you are or on an NPC being alive. Please
  report the quest and stage.
* **Your own quests are set again every time you join.** OblivionMP doesn't keep the game's quest progress between
  sessions, so the mod sets it again. Rewards you get again from this are taken back (`UndoReplayRewards`).
* **The tutorial (MQ01) isn't shared.** It's the game's help pop-ups, not a real quest.
* **"Leader only"** shares only the leader's stages. Stages others reached before you switched stay shared.

## New players

* **The mod changes the server's start save.** OblivionMP (since 1.1) starts every new character from `world.sav` in the
  server's `modloader` folder. With "Start in the prison" on, the server mod writes its prison-cell save over that
  file each time the server starts, and keeps OblivionMP's own as `<server folder>\coop-quest-sync-original-world.sav`.
  An OblivionMP update that brings back its own file is replaced again on the next start. If you swapped
  `world.sav` by hand before, there's no OblivionMP original to put back when you turn the setting off.
* **The prison intro plays once per world.** The Emperor, the Blades and the prison doors are shared world state.
  Once someone has played the intro and left the sewers, later new characters start at the sewer exit. A new server
  world offers the prison again. A player who leaves the game during the intro and comes back is put at the sewer
  exit: the prison can't be played twice.
* **The Mythic Dawn assassins in the prison and the sewers look naked and fight bare-handed.** Their armor and mace
  come from a spell, and OblivionMP dresses NPCs only with the items the server has for them, so the summoned gear
  is dropped. This is OblivionMP's to fix. Captain Renault still dies in the first ambush (the server mod sees to
  it since 0.9.0).
* **"[NL]" in the start window without the add-on.** The remaster puts "[NL]" in front of plugin text its own
  string tables don't have. The CoopQuestSyncUI add-on takes it off the start window; with the add-on off, the
  question and both buttons show it.
* **Characters already saved on the server don't change.** Only new characters start from the prison save.
* **With OblivionMP's own start save** ("Start in the prison" off), every new character is the same ready-made one.
  The mod's "Set up new characters" clears its bag and opens the character menus, but its quest stages (Deliver the
  Amulet started, the Knights of the Nine prophet, MS47...) stay in the new player's own journal: the game can't
  un-set a quest stage. They're kept out of the party's progress.
* **A character only counts as new** when the server has no player save for them when they join. To set someone
  up again, stop the server and move their `<server folder>\saves\players\<ReadyM id>.sav` aside.

## Conversations

* **The overlay runs a few seconds behind.** The game reports a line when it ends, so watchers read it after the
  talker heard it. The voice plays with the text, from nowhere (not from the NPC). It
  should stop when you leave the conversation (Alt+U); tell us if a line keeps playing.
* **Some lines have no voice.** For 5 seconds after you join, go through a door or walk into another part of the
  world, lines show without their voice: playing one while the game loads the world around you crashed the game.
  If the game still crashes while listening in, the host can untick "Watchers hear the voices" on the settings page.
* **You can still turn the camera while frozen.** The freeze stops walking and fighting, not looking around.
* **Menus might not be recognised.** Persuasion, training, repair and the spell screens are detected by the
  original game's menu numbers. Lockpicking, pickpocketing and bartering come from the add-on, which sees which of
  the remaster's screens is open, and the server tells a merchant's barter from a chest by whether a conversation
  was going on. If a tag or the overlay says the wrong thing (or nothing), tell us what you were doing.
* **The NPC's name** on the overlay sometimes falls back to the NPC closest to the talker, which can be wrong in a
  crowd.
* **Letting watchers walk around** during someone's conversation ("Freeze watchers: Nobody") hasn't been tested
  much. NPCs near the walker may stand still or jump into place. Reports welcome.
* **The compass may disappear** while a co-op banner or overlay is on screen.
* **Travelling to a conversation (Alt+Y) or to a teammate (`/coop goto`, Alt+O)** uses OblivionMP's teleport (with
  "Travel with OblivionMP's teleport" off: the add-on's `coc` or `cow`). You arrive on a spot the talker walked
  through a moment ago, or a step beside them, which in a tight room can be against a wall.

## Party

* **Friendly fire off covers player hits only.** With "Friendly fire" off, the server refuses a player's hit on
  another player, so it does no damage. Healing still works, and NPCs still hurt everyone.
* **Fights aren't shared yet.** When one player starts a fight, the others' games don't join it on purpose. NPCs run
  in one player's game (the area's master), and the server can't order an NPC to attack a given player. The server
  log now says who fights where (`Combat:` lines), to find out what OblivionMP already shares.
* **`/coop calm` stops fights, not grudges.** An NPC that is still hostile (an enemy faction, a low disposition) can
  start again. Guards also come back while you still have a bounty: calm that player by name to clear it. Inside
  dungeons the server doesn't know which area an NPC is in, so calm takes the fighting NPCs within about 40 m of the
  players there instead: a fight further away needs `/coop calm all`.
* **Followers and companions** aren't shared or synced (OblivionMP's SDK doesn't give mods a way to yet).
* **Getting back up reloads your character.** OblivionMP brings a dead player back with its "rebirth", which
  reloads you. The mod then teleports you back to the party, so it takes a load or two, behind a black screen. On OblivionMP 1.1 that reload often didn't
  run and you needed a rejoin; 1.2 fixed it. If "Still on the ground? Quit and rejoin" still shows, rejoin
  and please report it.
* **OblivionMP brings you back by itself.** After some seconds down (about 10 to 25 in our tests on 1.0 and 1.1), OblivionMP's
  own rebirth gets you up whether or not a teammate is coming, and **R** does it at once. The mod treats both as a
  respawn and takes you to the party, so the 60 seconds to wait for a revive are often cut short.
* **The co-op keys also reach the game.** Alt+U also presses U in the game, and so on. If that's a problem, pick
  other letters on the web page.

## Back where you left

* On OblivionMP 1.3 the server usually starts you on your spot already (a spawn point, see
  [OblivionMP 1.3](#oblivionmp-13)); when it doesn't, OblivionMP's teleport takes you there. The notes below are
  about the console way, which the mod only uses when "Travel with OblivionMP's teleport" is off or a teleport
  didn't arrive.
* Going back **inside a building** relies on the `CoopQuestSyncUI` add-on running the console's `positioncell` or
  `coc` command. If that fails, you come back outside, by the door.
* **The game occasionally crashes when the add-on runs `coc`**, mostly right after a join. The crash is inside
  OblivionMP's console code and happens at random; the add-on waits for a quiet moment before every console
  command to make it rarer. If it happens to you often, the host can untick **Put players back where they left** on
  the web page: you then come back wherever OblivionMP puts you.
* Going back **outside** in another world space (a city, the Shivering Isles) relies on the add-on running the
  console's `cow` command; the server then puts you on your spot. Without the add-on, it only works when your local
  save starts you in the same world space as your last outdoor spot.
* OblivionMP has no way for mods to save your character, so your spot is only as fresh as the last time the server
  saw you.
* The game's own loading screen for the building still shows; the black travel screen hides the jumps around it.
* **A trip waits for the chat to close.** A load with the chat open breaks OblivionMP's chat (below), so a move
  through a load says "Co-op: close the chat to travel." and waits. If the chat stays open for 40 seconds, the trip
  is cancelled.

## OblivionMP issues seen while testing

These come from OblivionMP itself, not the mod; they're listed so you don't chase them:

* **A crash when quitting to desktop**, while OblivionMP shuts its browser down.
* **R is OblivionMP's "rebirth", even while you type in the chat.** Pressed while down, it gets you up at once,
  which skips a teammate's revive (the mod still takes you to the party). Typing a word with an R in the chat while
  you're down does the same.
* **OblivionMP gets a dead player up by itself** after some seconds (see Party, above).
* **Paying a fine to a guard can move you** somewhere else. The mod doesn't move you there (its logs show nothing at
  that moment); it comes from OblivionMP.
* **A console command (`coc`) occasionally crashes the game** (see Back where you left, above). Since 0.11.1 the
  mod's trips use OblivionMP's teleport instead, unless the host switched it off.
* **A reload with the chat (K) open** can leave the chat stuck until you restart the game. The mod's own trips wait
  until the chat is closed.
* **After a rebirth**, ReadyM lists for 1.3 that a player may become invisible to the others, custom spells are
  lost, and a bound weapon or armour conjured before it stays on for good. The mod's revive and respawn go through
  that rebirth. See [OblivionMP's known issues](https://docs.ready.mp/oblivion-mp/docs/known-issues).
* **"Multiple entities mapped to the same game object"** errors flooding UE4SS.log: the server ended up with two
  copies of one NPC (seen with an NPC who walked through a load door by himself). It repeats every time someone
  enters that area.

## The UE4SS add-on

* After the mod installs or updates the add-on, you have to **restart the game once** for it to start. A note in the
  top left corner says so until you do.
* If `UE4SS.log` has no `[CoopQuestSyncUI]` lines after that restart, the add-on isn't running: quest pop-ups may
  show while you catch up, and "back inside" won't work. Please report it with the log.
* The add-on runs console commands (coc, cow, positioncell, calm) only when the game is quiet: not during the join's
  catch-up nor in the 8 seconds after it, and not within 4 seconds of a menu opening or closing (a command run then
  crashed the game). After 30 seconds it runs anyway.
* If a "Quest Added" window during the catch-up can't be closed (UE4SS.log says `could not close`), close it by
  hand; the black travel screen steps aside for it after 2.5 seconds.
* **If the game crashes on load**, put an empty file named `off` (`off.txt` works too) in
  `%APPDATA%\ReadyM.Launcher\Oblivion\Mods\CoopQuestSyncUI\` and restart the game. That switches the add-on off
  (UE4SS.log says "switched off"); quest sync still works, but pop-ups show during catch-up and travel, back and calm
  don't. If the crashes stop, the add-on is the cause: tell us, with UE4SS.log from a crash with it on. Delete `off`
  to turn it back on.
