"""Generate CoopQuestSync.esp, CoopQuestSyncDialogue.esp and the tables the server embeds.

    python3 -I plugin/tools/gen_plugin.py <Oblivion.esm> <output dir> [--plugins Knights.esp,DLCx.esp,...] [--only MQ01,MQ02]

--plugins lists more game plugins in load order (paths, or names next to Oblivion.esm). Quests and dialogue are read
from every one of them, and where two edit the same record the later one wins, the way the game loads them.

CoopQuestSync.esp
  For every vanilla quest that has stages (minus SKIP_QUESTS):
  * one hidden token item per stage (unplayable ring, weight 0, value 0)
  * a small start-game-enabled quest whose script mirrors the stages both ways:
      - a stage that is done in the game but has no token gets its token (game -> server)
      - a token with no done stage gets SetStage, one stage per run (server -> game)
  * an override of the quest itself where a stage's result script does something to the player. Each such
    statement (a teleport, combat, items, a status change, a faction rank, a cut scene) is wrapped in
        if CQSReplay == 0 || player.GetItemCount CQSAllow<Category> > 0
    CQSReplay is only above 0 while our scripts set stages, so the player who reached the stage in their own game
    always gets every effect. When the stage arrives from someone else, the server decides per category, by giving
    or taking the CQSAllow items (the switches on the web page).

  Control items and globals:
  * CQSBeacon: always in the inventory, so the server can find the plugin's load order slot.
  * CQSSeq: the server bumps its count whenever it pushes tokens; the quest scripts rescan when it changes.
  * CQSGo (global): 0 when a game session starts. Nothing is replayed until the server bumps CQSSeq,
    which tells the plugin the server has seen the inventory as it was before any replay.
  * CQSAck: the plugin adds one when it gets that go signal, so the server knows it arrived.
  * CQSBusy: held while stages are being replayed. The server uses it to undo rewards that a
    replay after reconnecting would hand out a second time.
  * CQSReplay (global): counts down after the last SetStage; the batch ends when it reaches 0.
  * CQSAllow*: one per effect category (see scriptpatch.CATEGORIES).
  * CQSFreeze: while the server gives it, the player's controls are off (watching someone's conversation).
  * New-player start (CQSNewStart quest, see NEW_START_SCRIPT): CQSIntro is held while the player hasn't left the
    sewers (count 1 in the prison intro, 2 when no intro runs), so the server holds the quest catch-up. MQ01 88's own
    token says the character left them before: then the intro the start save runs again on each join is ended. CQSStartOffer
    from the server opens the start window (count 1: prison or sewer exit, 2: sewer exit only); the answer comes back
    as CQSStartPrison, or CQSStartDone once the player stands at the sewer exit. CQSStartKit marks that the server
    handed out the amulet and the starter kit.
  * Two Message lines frame each batch. The CoopQuestSyncUI Lua add-on hides every HUD
    notification between them, so a catch-up on join is silent.

CoopQuestSyncDialogue.esp (optional, separate so it can be left out if it clashes with another dialogue mod)
  Overrides every line of player dialogue (topics) to add `player.AddItem <its own token> 1` to its result script.
  The server takes the token back at once and shows the line to the other players.
  While the player has a menu from DLG_MENUS open (barter, persuasion, training... or lockpicking), its CQSMenu*
  token is in the inventory, so the server can tell the others what the talker is doing.
"""
import json, os, re, struct, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tes4, tes4write, obscript, scriptpatch

PLUGIN = "CoopQuestSync.esp"
DIALOGUE_PLUGIN = "CoopQuestSyncDialogue.esp"
BASE = 0xC05000           # unusual local ids so the server can spot our forms
BEACON, SEQ, BUSY, ACK, GLOB_GO, GLOB_REPLAY = (BASE + i for i in range(6))
ALLOW = {c: BASE + 0x100 + i for i, c in enumerate(scriptpatch.CATEGORIES)}
FREEZE = BASE + 0x110
# New-player start (see NEW_START_SCRIPT): the server's offer, the player's answers, and the intro flag.
START_OFFER, START_PRISON, START_DONE, START_INTRO, START_KIT = (BASE + 0x120 + i for i in range(5))
FIRST_FREE = BASE + 0x1000   # 0.2 test builds used ids below this; never reuse them
LEGACY = range(BASE + 0x10, BASE + 0x30)  # token ids the 0.2 test build handed out; kept as inert items
DLG_BEACON = 0xC08000        # the dialogue plugin's own beacon
DLG_FIRST = 0xC10000         # dialogue line tokens
HERE = os.path.dirname(os.path.abspath(__file__))
IDS_FILE = os.path.join(HERE, "..", "token-ids.json")
DLG_IDS_FILE = os.path.join(HERE, "..", "dialogue-ids.json")
TOKEN_NAME = "Co-op quest token"
MSG_START = "Co-op: syncing quest progress..."
MSG_END = "Co-op: quest progress synced"
REPLAY_TICKS = 6          # control script runs every 0.5 s, so a batch ends 3 s after its last SetStage
STAGES_PER_SCRIPT = 20    # keeps each compiled script well under the size of the largest vanilla ones

# Quests never synced: character creation and the E3 demo quest.
SKIP_QUESTS = {"charactergen", "e3"}
# Quests that stay local: mirrored so the server can show them, but never shared or replayed.
# MQ01 ("Tutorial") is the help pop-up system, not a real quest: each stage is a modal tip.
LOCAL_ONLY = {"mq01"}
RESCAN_EVERY = 30         # quest scripts do a full check every 30 runs (about 30 s) even if nothing changed
WARMUP_RUNS = 8           # the control script waits 8 runs (4 s of gameplay) after loading before replaying
TOPIC = 0                 # DIAL type: a topic the player picks (greetings included)
GET_IS_ID = 72            # condition function: the speaker is this NPC


def clean(name):
    return "".join(ch for ch in name if ch.isalnum() or ch == "_")


# ---------------------------------------------------------------------------------------------------------------
# Reading the game's plugins

class Source:
    """One game plugin, with its masters, so its form ids can be put into our own numbering."""

    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.buf = tes4.load(path)
        hdr = next(tes4.iter_records(self.buf, want={"TES4"}, end=self._header_end()))
        self.masters = [v.rstrip(b"\0").decode("cp1252") for k, v in hdr.subs if k == "MAST"]

    def _header_end(self):
        return 20 + struct.unpack_from("<I", self.buf, 4)[0]

    def owner(self, formid):
        """The plugin a form id of this file belongs to."""
        i = formid >> 24
        return self.masters[i] if i < len(self.masters) else self.name


class LoadOrder:
    """The game's plugins in load order. Our plugins list all of them as masters, in the same order."""

    def __init__(self, paths):
        self.sources = [Source(p) for p in paths]
        self.masters = [s.name for s in self.sources]
        self.mod = len(self.masters) << 24          # our own forms

    def remap(self, src, formid):
        """A form id as written in src -> the same form in our numbering."""
        owner = src.owner(formid)
        if owner not in self.masters:
            return None
        return (self.masters.index(owner) << 24) | (formid & 0x00FFFFFF)

    def winning(self, types):
        """Every record of these types, the last plugin's version winning, in first-seen order."""
        out = {}
        for src in self.sources:
            for r in tes4.iter_records(src.buf, want=set(types)):
                if r.type not in types:
                    continue
                key = self.remap(src, r.formid)
                if key is None:
                    continue
                out[key] = (src, r)
        return out

    def dialogue(self):
        """{topic id: (src, DIAL record, {info id: (src, INFO record)})} with winners resolved."""
        topics = {}
        for src in self.sources:
            current = None
            for r in tes4.iter_records(src.buf, want={"DIAL", "INFO"}):
                if r.type == "DIAL":
                    key = self.remap(src, r.formid)
                    prev = topics.get(key)
                    topics[key] = (src, r, prev[2] if prev else {})
                    current = key
                elif r.type == "INFO" and current is not None:
                    topics[current][2][self.remap(src, r.formid)] = (src, r)
        return topics


def remap_record(lo, src, rec, form_subs, script_groups=True):
    """
    Rewrites the form ids inside a record copied from src into our numbering. form_subs: subrecords that are
    a single form id. Condition parameters are remapped when they point into a plugin (a value whose top byte
    names a plugin other than the first), which leaves plain numbers alone.
    """
    if src is lo.sources[0] and len(src.masters) == 0:
        return list(rec.subs)            # Oblivion.esm: its numbering is already ours
    out = []
    for k, v in rec.subs:
        if k in form_subs and len(v) >= 4:
            fid = lo.remap(src, struct.unpack_from("<I", v)[0])
            v = struct.pack("<I", fid if fid is not None else 0) + v[4:]
        elif k == "CTDA" and len(v) >= 20:
            b = bytearray(v)
            for off in (12, 16):
                val = struct.unpack_from("<I", b, off)[0]
                if val >> 24 and val >> 24 <= len(src.masters):
                    fid = lo.remap(src, val)
                    if fid is not None:
                        struct.pack_into("<I", b, off, fid)
            v = bytes(b)
        out.append((k, v))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Script text

def quest_script(q, part, tokens):
    """tokens: list of (stage, token editor id)."""
    qe = q["edid"]
    lines = [f"scn CQSs{clean(qe)}{part}", "float fQuestDelayTime", "short init", "short last",
             "short seq", "short cur", "short c", "short tick", "short go", "begin GameMode",
             "if CQSReplay > 0", "set fQuestDelayTime to 0.1", "else", "set fQuestDelayTime to 1", "endif",
             f"set cur to GetStage {qe}",
             "set c to player.GetItemCount CQSSeq",
             "set tick to tick + 1",
             # CQSGo turning on must trigger a scan too: the seq bump that leads to it can arrive first.
             f"if init == 0 || cur != last || c != seq || go != CQSGo || tick >= {RESCAN_EVERY}",
             "set init to 1", "set last to cur", "set seq to c", "set go to CQSGo", "set tick to 0"]
    for stage, tok in tokens:
        lines += [f"if GetStageDone {qe} {stage} == 1",
                  f"if player.GetItemCount {tok} == 0",
                  f"player.AddItem {tok} 1",
                  "endif"]
        if q["sync"]:
            # CQSReplay goes up before SetStage, so the stage's patched result script knows the stage came from
            # the server and checks the CQSAllow switches.
            lines += [f"elseif CQSGo == 1 && player.GetItemCount {tok} > 0",
                      "if CQSReplay == 0",
                      f'Message "{MSG_START}"',
                      "player.AddItem CQSBusy 1",
                      "endif",
                      f"set CQSReplay to {REPLAY_TICKS}",
                      f"SetStage {qe} {stage}",
                      "set init to 0",
                      "return"]
        lines += ["endif"]
    lines += ["endif", "end"]
    return "\r\n".join(lines) + "\r\n"


CONTROL_SCRIPT = "\r\n".join([
    "scn CQSControlScript", "float fQuestDelayTime", "short init", "short seq0", "short runs", "short frozen",
    "begin GameMode",
    "set fQuestDelayTime to 0.5",
    "if init == 0",
    "set init to 1", "set CQSGo to 0", "set CQSReplay to 0",
    "set seq0 to player.GetItemCount CQSSeq",
    "endif",
    "if player.GetItemCount CQSBeacon == 0", "player.AddItem CQSBeacon 1", "endif",
    f"if runs < {WARMUP_RUNS}",
    "set runs to runs + 1",
    "endif",
    f"if CQSGo == 0 && runs >= {WARMUP_RUNS}",
    "if player.GetItemCount CQSSeq != seq0",
    "set CQSGo to 1", "player.AddItem CQSAck 1",
    "endif",
    "endif",
    "if CQSReplay > 0",
    "set CQSReplay to CQSReplay - 1",
    "if CQSReplay == 0",
    "player.RemoveItem CQSBusy 1",
    f'Message "{MSG_END}"',
    "endif",
    "endif",
    # Watching someone else's conversation: the server holds CQSFreeze while the player should stand still.
    "if player.GetItemCount CQSFreeze > 0",
    "if frozen == 0",
    "set frozen to 1",
    "DisablePlayerControls",
    "endif",
    "elseif frozen == 1",
    "set frozen to 0",
    "EnablePlayerControls",
    "endif",
    "end"]) + "\r\n"

# The vanilla intro (Charactergen) puts a new character in the prison, MQ01 88 is "has left the sewers". The skip does
# what Charactergen's last stage does for the player's own game (MQ02 10 and 20, the topics), stops the intro, and puts
# the player just inside the sewer gate, whose own script then offers to revise the character before going out. It
# never runs Charactergen's stage scripts: those kill and move the Emperor and the Blades, who are shared NPCs.
START_TOPICS = ["AmuletofKingsTopic", "WeynonPrioryTopic", "OrderofTalosTopic", "JauffreTopic", "UrielSeptimTopic"]
START_ASK = "Welcome to the co-op server! Where do you want to start?"
# Short, plain button labels: the remaster showed "[NL]" in the longer ones with a colon (2026-11-14).
START_PRISON_BUTTON = "Play the prison intro"
START_SKIP_BUTTON = "Skip to the sewer exit"
START_INFO = ("Welcome to the co-op server! You start at the sewer exit with the Amulet of Kings, "
              "and make your character there.")
NEW_START_SCRIPT = "\r\n".join([
    "scn CQSNewStartScript", "float fQuestDelayTime", "short state", "short button", "short offer", "short want",
    "short have", "short waited", "float px", "float py", "float lastx", "float lasty", "short wallwait",
    "begin GameMode",
    "set fQuestDelayTime to 0.5",
    # CQSIntro: 1 in the prison intro, 2 when the player never left the sewers but no intro runs, 0 once out.
    "set want to 0",
    "if GetStageDone MQ01 88 == 0",
    # MQ01 88's token stays in the inventory, which the server keeps: this character has left the sewers before. Every
    # join loads the server's start save (the prison), so the game thinks the intro is under way again, and the player
    # was kept there instead of going back to where they left (2026-11-17). End the intro in this game too (what MQ01 88
    # and 100 do, without the tutorial and the achievement).
    "if player.GetItemCount CQStMQ01_88 > 0",
    "if GetQuestRunning Charactergen == 1 || GetQuestRunning MQ01 == 1",
    "SetInCharGen 0",
    "StopQuest Charactergen",
    "StopQuest MQ01",
    "endif",
    "else",
    "set want to 2",
    "if GetStage Charactergen >= 5",
    "set want to 1",
    "endif",
    "endif",
    "endif",
    "set have to player.GetItemCount CQSIntro",
    "if have < want",
    "player.AddItem CQSIntro 1",
    "elseif have > want",
    "player.RemoveItem CQSIntro 1",
    "endif",
    # Took the skip but never went through the gate, and this join loaded the start save (the prison) again: skip again.
    "if state != 3 && want == 1 && player.GetItemCount CQSStartDone > 0 && GetQuestRunning Charactergen == 1",
    "set state to 3",
    "endif",
    # Captain Renault died in the first ambush on the server (IntroDeaths), not by the hit whose script moves the intro
    # on: move it on here (OblivionMP 2026-11-17: she didn't die, and the intro waited).
    # The rats that push the prison wall in (Charactergen 29 enables them) aren't on the OblivionMP server, which refuses
    # their Enable ("NoEntity", 2026-11-17): the wall never crumbled and the intro was stuck. 15 s after they should
    # have come, crumble it here (its script takes any activator but the player).
    "if GetStage Charactergen >= 29 && GetStageDone MQ01 88 == 0 && wallwait < 1000",
    "if CQSCrumbleWall.GetDestroyed == 0",
    "set wallwait to wallwait + 1",
    "if wallwait >= 30",
    "CQSCrumbleWall.Activate CGCrumbleDust01REF 1",
    "set wallwait to 1000",
    "endif",
    "else",
    "set wallwait to 1000",
    "endif",
    "endif",
    # Rejoined during the prison intro: this join loaded the start save (the prison, the wall whole), but the server's
    # Emperor, Blades and wall have moved on, and the intro can't be played twice (2026-11-17: back in the cell with
    # the wall closed). Take the skip to the sewer exit instead (state 0: the first run of this load).
    "if state == 0 && want == 1 && player.GetItemCount CQSStartPrison > 0 && player.GetItemCount CQSStartDone == 0 && GetQuestRunning Charactergen == 1",
    "set state to 3",
    "endif",
    "if GetStage Charactergen >= 22 && GetStage Charactergen < 24",
    "if RenoteRef.GetDead == 1",
    "SetStage Charactergen 24",
    "endif",
    "endif",
    "if state == 0",
    "set offer to player.GetItemCount CQSStartOffer",
    # Not over another menu: the 2026-11-14 window came up over the Esc menu, which then stayed open under it. (Under
    # OblivionMP, MenuMode stays 0 while a message box is open; whether it sees the Esc menu is untested.)
    "if offer > 0 && want > 0 && player.GetItemCount CQSStartDone == 0 && player.GetItemCount CQSStartPrison == 0 && MenuMode == 0",
    "if offer == 1",
    f'MessageBox "{START_ASK}", "{START_PRISON_BUTTON}", "{START_SKIP_BUTTON}"',
    "else",
    f'MessageBox "{START_INFO}", "Continue"',
    "endif",
    "set state to 1",
    "set waited to 0",
    "set lastx to player.GetPos X",
    "set lasty to player.GetPos Y",
    "endif",
    "elseif state == 1",
    # OblivionMP doesn't pause the game for a message box, so this runs while the box is open, and MenuMode stays 0
    # (2026-11-14: a timer showed the box again under the open one, so it came straight back after the first click).
    # The player can't walk while the box is up, so the box counts as lost (a load) only once the player has walked
    # for about 3 s (6 runs with a move of more than 20 units; a teleport is one run) without answering.
    "set button to GetButtonPressed",
    "if button >= 0",
    "if offer == 1 && button == 0",
    "player.AddItem CQSStartPrison 1",
    "set state to 2",
    "else",
    "set state to 3",
    "endif",
    "else",
    "set px to player.GetPos X",
    "set py to player.GetPos Y",
    "if px - lastx > 20 || lastx - px > 20 || py - lasty > 20 || lasty - py > 20",
    "set waited to waited + 1",
    "endif",
    "set lastx to px",
    "set lasty to py",
    "if waited >= 6",
    "set state to 0",
    "endif",
    "endif",
    "elseif state == 3",
    # Only once every menu is closed: the move's load with the Esc menu still open under the window left the game's
    # menus half shut, and the race menu then came up as its camera alone (2026-11-14). (See above: untested whether
    # MenuMode sees the Esc menu under OblivionMP.)
    "if MenuMode == 0",
    "set state to 2",
    # A save from before the fix below can still be at state 3 after going out: no skip then.
    "if GetStageDone MQ01 88 == 0",
    "if GetStageDone MQ02 10 == 0",
    "SetStage MQ02 10",
    "endif",
    "if GetStageDone MQ02 20 == 0",
    "SetStage MQ02 20",
    "endif"]
    + [f"AddTopic {t}" for t in START_TOPICS]
    + ["StopQuest Charactergen",
       # MoveTo on the player ends the script there (2026-11-13: CQSStartDone never came and state stayed 3, so the
       # player was moved back to the sewer exit every half second, even after going out): everything else first.
       "if player.GetItemCount CQSStartDone == 0",
       "player.AddItem CQSStartDone 1",
       "endif",
       "player.MoveTo CGSewerExitMarker",
       "endif",
       "endif",
       # Chose already (an answer item is there) or out of the sewers: nothing to do. Back to 0 if the answer item is
       # gone (an admin offered the start again).
       "elseif player.GetItemCount CQSStartDone == 0 && player.GetItemCount CQSStartPrison == 0",
       "set state to 0",
       "endif",
       "end"]) + "\r\n"

# ---------------------------------------------------------------------------------------------------------------
# Scripted deaths (world state sync, part 1)
#
# Vanilla scripts kill many NPCs with the Kill command (Captain Renault in the prison, Glenroy, quest victims). Under
# OblivionMP that death stays in the game that ran the script: the server keeps the NPC alive and brings it back
# (2026-11-17). Every persistent actor a vanilla script kills gets a CQSDead token: the plugin gives it when that
# actor dies in the player's game while they play (not dead already when the game loaded), the server kills the actor
# on its side (DeathSync) and takes the token back.
KILL_LINE = re.compile(r"(?:(\w+)\.)?(?:kill|killactor)\b", re.I)
RESURRECT_LINE = re.compile(r"(?:(\w+)\.)?resurrect\b", re.I)
DEATHS_PER_SCRIPT = 25


def find_scripted_deaths(lo):
    """Persistent actor refs (ACHR/ACRE) that a vanilla script kills: [(ref form id, editor id or None)]. Actors a script
    also brings back (Resurrect: the Arena's combatants...) are left to the game."""
    buf = lo.sources[0].buf
    by_edid, by_base, persistent, base_script, self_kill, named = {}, {}, set(), {}, set(), set()
    self_back, named_back = set(), set()
    for r in tes4.iter_records(buf, want={"SCPT", "QUST", "DIAL", "INFO", "CELL", "WRLD", "ACHR", "ACRE", "NPC_", "CREA"}):
        if r.type in ("ACHR", "ACRE"):
            by_base.setdefault(struct.unpack("<I", r.get("NAME")[:4])[0], []).append(r.formid)
            if r.flags & 0x400:
                persistent.add(r.formid)
            if r.edid:
                by_edid[r.edid.lower()] = r.formid
            continue
        if r.type in ("NPC_", "CREA"):
            if r.get("SCRI"):
                base_script[r.formid] = struct.unpack("<I", r.get("SCRI"))[0]
            continue
        for k, v in r.subs:
            if k != "SCTX":
                continue
            for line in v.decode("cp1252", "replace").split("\n"):
                code = line.split(";")[0].strip()
                b = RESURRECT_LINE.match(code)
                if b:
                    if b.group(1):
                        named_back.add(b.group(1).lower())
                    elif r.type == "SCPT":
                        self_back.add(r.formid)
                m = KILL_LINE.match(code)
                if not m:
                    continue
                if m.group(1):
                    named.add(m.group(1).lower())
                elif r.type == "SCPT":
                    self_kill.add(r.formid)
    refs = {by_edid[n] for n in named if n in by_edid}
    back = {by_edid[n] for n in named_back if n in by_edid}
    for base, script in base_script.items():
        if script in self_kill:
            refs.update(by_base.get(base, []))
        if script in self_back:
            back.update(by_base.get(base, []))
    refs -= back
    edid_of = {v: k for k, v in by_edid.items()}
    return sorted((f, edid_of.get(f)) for f in refs if f in persistent)


# Kills on a hit by a given actor ("begin OnHit CGAssassinFinal / kill"): the Emperor in the prison, Renault, the
# orcs at the Shivering Isles gate. Under OblivionMP that hit never reaches the victim's script: the assassin's blow
# played, the Emperor lived, and the intro kept the player frozen waiting for his death (2026-11-17). Once that attacker
# has fought the victim at melee range for a moment (under the block's own conditions on the victim's script
# variables), the plugin reports the death with the victim's CQSDead token, and the server kills it (DeathSync), as it
# killed Renault (IntroDeaths). A Kill in the player's own game ended in a broken game at the Emperor (0.9.6,
# 2026-11-18). The game's scripts then go on from the death as they would.
HIT_RANGE, HIT_TICKS = 220, 3          # units; half-second runs in a row (the swing lands within that)
HITS_PER_SCRIPT = 20


def find_hit_kills(lo):
    """[{victim, attacker, conditions}] for each persistent actor whose script kills it on a hit by a given actor.
    victim/attacker: (form id, editor id or None); conditions: ifs around the kill, on the victim's own variables, as
    [(variable, operator, number)]."""
    buf = lo.sources[0].buf
    by_edid, by_base, persistent, base_script, scripts = {}, {}, set(), {}, {}
    for r in tes4.iter_records(buf, want={"SCPT", "CELL", "WRLD", "ACHR", "ACRE", "NPC_", "CREA"}):
        if r.type in ("ACHR", "ACRE"):
            by_base.setdefault(struct.unpack("<I", r.get("NAME")[:4])[0], []).append(r.formid)
            if r.flags & 0x400:
                persistent.add(r.formid)
            if r.edid:
                by_edid[r.edid.lower()] = r.formid
        elif r.type in ("NPC_", "CREA") and r.get("SCRI"):
            base_script[r.formid] = struct.unpack("<I", r.get("SCRI"))[0]
        elif r.type == "SCPT" and r.get("SCTX"):
            scripts[r.formid] = r
    out = []
    for sid, r in scripts.items():
        text = r.get("SCTX").decode("cp1252", "replace")
        variables = {}
        for k, v in r.subs:
            if k == "SLSD":
                idx, flags = struct.unpack_from("<I", v)[0], v[16]
            elif k == "SCVR":
                variables[v.rstrip(b"\0").decode("cp1252").lower()] = (idx, bool(flags & 1))
        for m in re.finditer(r"^\s*begin\s+onhit\s+(\w+)\s*$(.*?)^\s*end\b", text, re.I | re.M | re.S):
            attacker = by_edid.get(m.group(1).lower())
            if attacker is None:        # the player (their hits do reach the scripts), or not a reference
                continue
            ifs, found = [], None
            for line in m.group(2).split("\n"):
                code = line.split(";")[0].strip()
                low = code.lower()
                if low.startswith("if "):
                    c = re.fullmatch(r"if\s*\(?\s*(\w+)\s*(==|!=|>=|<=|>|<)\s*(-?\d+)\s*\)?", code, re.I)
                    ifs.append((c.group(1).lower(), c.group(2), int(c.group(3)))
                               if c and c.group(1).lower() in variables else None)
                elif low == "endif":
                    ifs.pop()
                elif re.fullmatch(r"(kill|killactor)", low) and found is None:
                    found = list(ifs)
            if found is None or None in found:      # no self kill, or under a condition we can't read
                continue
            for base, script in base_script.items():
                if script != sid:
                    continue
                for ref in by_base.get(base, []):
                    if ref in persistent:
                        out.append(dict(victim=ref, attacker=attacker, conditions=found,
                                        variables={v: variables[v] for v, _, _ in found}))
    edid_of = {v: k for k, v in by_edid.items()}
    for h in out:
        h["victim_edid"], h["attacker_edid"] = edid_of.get(h["victim"]), edid_of.get(h["attacker"])
    return sorted(out, key=lambda h: (h["victim"], h["attacker"]))


def hit_kill_script(edid, hits):
    """hits: find_hit_kills entries, each with its death token ("token"). The death is reported once the attacker has
    fought the victim up close for HIT_TICKS runs."""
    lines = [f"scn {edid}", "float fQuestDelayTime"] + [f"short h{i}" for i in range(len(hits))]
    lines += ["begin GameMode", "set fQuestDelayTime to 0.5"]
    for i, h in enumerate(hits):
        v, a = f"CQSRef{h['victim']:08X}", f"CQSRef{h['attacker']:08X}"
        cond = "".join(f" && {v}.{var} {op} {num}" for var, op, num in h["conditions"])
        lines += [f"if {v}.GetDead == 0 && {a}.GetDead == 0{cond}",
                  f"if {a}.GetCombatTarget == {v} && {a}.GetDistance {v} < {HIT_RANGE}",
                  f"set h{i} to h{i} + 1",
                  f"if h{i} >= {HIT_TICKS}",
                  f"if player.GetItemCount {h['token']} == 0",
                  f"player.AddItem {h['token']} 1",
                  "endif",
                  f"set h{i} to 0",
                  "endif",
                  "else",
                  f"set h{i} to 0",
                  "endif",
                  "endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


# Oblivion gates. A gate closes in the game of the player who takes its sigil stone (CloseCurrentOblivionGate, which
# also sends that player back to Tamriel), and nowhere else: under OblivionMP the gate stayed open for the others, a
# player still inside had to walk out, and the quests that wait on the gate went on only for the closer (Kvatch,
# 2026-11-16). Every gate a player can go through is watched: once it is closed (destroyed) in a player's game, the
# plugin gives its CQSGate token, the server gives that token to everyone, and in each other game the plugin closes
# the gate too: from inside its realm with CloseCurrentOblivionGate (out to Tamriel, as the closer went), from
# outside with ForceCloseOblivionGate. The gate's own scripts then go on as they would (Kvatch: MS48 stage 50).
GATE_MODELS = ("oblivionarchgate01", "obliviongate_simple", "obliviongate_forming", "oblivionwargateani")
GATE_NEAR = 1500        # units: the gate the player stands at in Tamriel is the one they go through
GATE_CLOSE_RANGE = 8000 # units: closed from outside only near the player (its cell is loaded)
GATE_WAIT = 20          # runs (10 s) between two closings from inside: the trip out is a load
GATES_PER_SCRIPT = 20
GATE_IN_LINE = 8        # places tested on one line
RANDOM_REALM = 9        # CQSRealm for any of the random gates' realms (OblivionRD001-007 and their shared citadels)
GATE_GLOBALS = ("CQSRealm", "CQSGateLast", "CQSGateWait")


def world_index(buf):
    """(records by form id, cell of each placed reference, worldspace of each cell or None for an interior)."""
    recs, ref_cell, cell_ws = {}, {}, {}

    def walk(i, end, ws, cell):
        while i < end:
            t = buf[i:i + 4].decode("ascii", "replace")
            if t == "GRUP":
                gsize, label, gtype = struct.unpack_from("<IIi", buf, i + 4)
                w, c = ws, cell
                if gtype == 1:
                    w = label
                elif gtype in (6, 8, 9, 10):
                    c = label
                elif gtype == 0:
                    w, c = None, None
                walk(i + 20, i + gsize, w, c)
                i += gsize
                continue
            dsize, flags, formid = struct.unpack_from("<III", buf, i + 4)
            if t in ("REFR", "CELL", "WRLD", "DOOR"):
                data = buf[i + 20:i + 20 + dsize]
                if flags & 0x00040000:
                    data = zlib.decompress(data[4:])
                recs[formid] = tes4.Record(t, flags, formid, tes4.parse_subs(data), i)
                if t == "CELL":
                    cell_ws[formid] = ws
                elif t == "REFR":
                    ref_cell[formid] = cell
            i += 20 + dsize

    walk(0, len(buf), None, None)
    return recs, ref_cell, cell_ws


def find_oblivion_gates(lo):
    """Every Oblivion gate a player can go through, and the places of its realm.
    gates: [{ref, editorId, realm}]: realm is the gate's own realm number (1...) when the gate leads to one realm (Kvatch,
    Bruma, Cheydinhal, the Great Gate), RANDOM_REALM for the gates that send the player to one of the random realms.
    realms: {number: (worldspaces, interior cells)}, everything a player in that realm can stand in."""
    recs, ref_cell, cell_ws = world_index(lo.sources[0].buf)

    def base(r):
        n = r.get("NAME")
        return recs.get(struct.unpack("<I", n[:4])[0]) if n else None

    def xtel(r):
        x = r.get("XTEL")
        return struct.unpack("<I", x[:4])[0] if x else None

    def tnam(b):
        return [struct.unpack("<I", v)[0] for k, v in b.subs if k == "TNAM"]

    found = []
    for f, r in recs.items():
        b = base(r) if r.type == "REFR" else None
        if b is None or b.type != "DOOR" or not r.flags & 0x400:
            continue
        model = (b.get("MODL") or b"").decode("cp1252", "replace").lower()
        if not any(m in model for m in GATE_MODELS):
            continue
        here = cell_ws.get(ref_cell.get(f))
        to = xtel(r)
        there = cell_ws.get(ref_cell.get(to)) if to is not None else None
        if there is not None and there != here:
            found.append((f, r.edid, here, [there]))
        elif to is None:
            worlds = [w for w in tnam(b) if recs.get(w) is not None and recs[w].type == "WRLD" and w != here]
            if worlds:
                found.append((f, r.edid, here, worlds))
    # Tamriel's side: a worldspace with more gates out of it than into it. A realm has one or two ways back out, and
    # one gate or many into it.
    out_of, into = {}, {}
    for _, _, here, ws in found:
        out_of[here] = out_of.get(here, 0) + 1
        for w in ws:
            into[w] = into.get(w, 0) + 1
    found = [g for g in found if out_of[g[2]] > into.get(g[2], 0)]
    doors = {}
    for f, c in ref_cell.items():
        r = recs[f]
        b = base(r)
        if b is not None and b.type == "DOOR":
            doors.setdefault(c, []).append(r)
    cells = {}
    for c, w in cell_ws.items():
        cells.setdefault(w, []).append(c)

    def interiors(worlds):
        todo, seen = [c for w in worlds for c in cells.get(w, [])], set()
        out = set()
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            for d in doors.get(c, []):
                targets = [ref_cell.get(xtel(d))] if xtel(d) is not None else tnam(base(d))
                for t in targets:
                    if t in cell_ws and cell_ws[t] is None and t not in out:
                        out.add(t)
                        todo.append(t)
        return out

    realms, number, gates = {}, {}, []
    pool = sorted({w for _, _, _, ws in found if len(ws) > 1 for w in ws})
    for f, edid, here, ws in sorted(found):
        if len(ws) == 1 and ws[0] not in pool:
            if ws[0] not in number:
                number[ws[0]] = len(number) + 1
                realms[number[ws[0]]] = ([ws[0]], sorted(interiors(ws)))
            realm = number[ws[0]]
        else:
            realm = RANDOM_REALM
        gates.append(dict(ref=f, editorId=edid, realm=realm, world=here))
    if pool:
        realms[RANDOM_REALM] = (pool, sorted(interiors(pool)))
    return gates, realms


def gate_realm_script(gates, realms, worlds):
    """Sets CQSRealm (the realm the player stands in, 0: not in Oblivion), CQSGateLast (the gate the player stands at in
    Tamriel, 1-based in `gates`) and counts CQSGateWait down."""
    lines = ["scn CQSGateRealmScript", "float fQuestDelayTime", "begin GameMode", "set fQuestDelayTime to 0.5",
             "if CQSGateWait > 0", "set CQSGateWait to CQSGateWait - 1", "endif"]
    first = True
    for number, (ws, cells) in sorted(realms.items()):
        places = [f"player.GetInWorldspace CQSPlace{w:08X}" for w in ws] + [f"player.GetInCell CQSPlace{c:08X}" for c in cells]
        for i in range(0, len(places), GATE_IN_LINE):
            lines += [("if " if first else "elseif ") + " || ".join(places[i:i + GATE_IN_LINE]), f"set CQSRealm to {number}"]
            first = False
    lines += ["else", "set CQSRealm to 0", "endif"]
    lines += ["if CQSRealm == 0"]
    for w in worlds:
        lines += [f"if player.GetInWorldspace CQSPlace{w:08X}"]
        near = [(i, g) for i, g in enumerate(gates, 1) if g["world"] == w]
        for k, (i, g) in enumerate(near):
            lines += [("if " if k == 0 else "elseif ") + f"CQSRef{g['ref']:08X}.GetDistance player < {GATE_NEAR}",
                      f"set CQSGateLast to {i}"]
        lines += ["endif"] if near else []
        lines += ["endif"]
    lines += ["endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


def gate_script(edid, chunk):
    """chunk: [(1-based gate number, gate)], each gate with its token's editor id ("token")."""
    lines = [f"scn {edid}", "float fQuestDelayTime", "begin GameMode", "set fQuestDelayTime to 0.5"]
    for i, g in chunk:
        ref, tok = f"CQSRef{g['ref']:08X}", g["token"]
        came = f"CQSGateLast == {i}" + (f" || CQSRealm == {g['realm']}" if g["realm"] != RANDOM_REALM else "")
        lines += [f"if {ref}.GetDestroyed == 1",
                  f"if player.GetItemCount {tok} == 0",
                  f"player.AddItem {tok} 1",
                  "endif",
                  f"elseif player.GetItemCount {tok} > 0",
                  "if CQSRealm != 0",
                  # inside a realm: out through the gate this player came in by, if it is this one
                  "if CQSGateWait == 0",
                  f"if {came}",
                  f"set CQSGateWait to {GATE_WAIT}",
                  "set CQSGateLast to 0",
                  "CloseCurrentOblivionGate",
                  "endif",
                  "endif",
                  f"elseif {ref}.GetDisabled == 0",
                  f"if player.GetInWorldspace CQSPlace{g['world']:08X}",
                  f"if {ref}.GetDistance player < {GATE_CLOSE_RANGE}",
                  f"{ref}.ForceCloseOblivionGate",
                  # the gate's own script keeps the storm on while it is open, and lets go of it only then
                  f"if MQ00.nearOblivionGate == {ref}",
                  "set MQ00.nearOblivionGate to 0",
                  "ReleaseWeatherOverride",
                  "endif",
                  "endif",
                  "endif",
                  "endif",
                  "endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


def script_variable(lo, script_edid, name):
    """(index, is_int) of a vanilla script's variable, as another script reads it (quest.variable)."""
    for _, r in lo.winning({"SCPT"}).values():
        if r.edid and r.edid.lower() == script_edid.lower():
            index = None
            for k, v in r.subs:
                if k == "SLSD":
                    index, is_int = struct.unpack_from("<I", v)[0], v[16] == 1
                elif k == "SCVR" and index is not None and v.rstrip(b"\0").decode("cp1252").lower() == name.lower():
                    return index, is_int
    return None


def find_placed_corpses(lo):
    """Actor refs (ACHR/ACRE) placed dead in Oblivion.esm: their base NPC or creature has 0 health, so the game has
    them dead from the start (the dead goblin with the lockpicks in the prison's cave, skeletons, bodies). The OblivionMP
    server has them alive, so it refuses to let anyone loot them. (A saved ragdoll pose, XRGD, is no sign: living NPCs
    such as Earana have one too.) Refs a script brings back (Resurrect) are left out. [(ref form id, editor id or None)]"""
    buf = lo.sources[0].buf
    refs, by_edid, by_base, base_script, named_back, self_back, lifeless = {}, {}, {}, {}, set(), set(), set()
    for r in tes4.iter_records(buf, want={"SCPT", "QUST", "DIAL", "INFO", "CELL", "WRLD", "ACHR", "ACRE", "NPC_", "CREA"}):
        if r.type in ("ACHR", "ACRE"):
            if r.edid:
                by_edid[r.edid.lower()] = r.formid
            base = struct.unpack("<I", r.get("NAME")[:4])[0]
            refs[r.formid] = (base, r.edid)
            by_base.setdefault(base, []).append(r.formid)
            continue
        if r.type in ("NPC_", "CREA"):
            if r.get("SCRI"):
                base_script[r.formid] = struct.unpack("<I", r.get("SCRI"))[0]
            data = r.get("DATA")
            # Health: a u32 after the 21 skills (NPC_), a u16 after type, combat, magic, stealth, soul and a pad (CREA).
            if data is not None and (struct.unpack_from("<I", data, 21)[0] if r.type == "NPC_" else struct.unpack_from("<H", data, 6)[0]) == 0:
                lifeless.add(r.formid)
            continue
        for k, v in r.subs:
            if k != "SCTX":
                continue
            for line in v.decode("cp1252", "replace").split("\n"):
                b = RESURRECT_LINE.match(line.split(";")[0].strip())
                if b and b.group(1):
                    named_back.add(b.group(1).lower())
                elif b and r.type == "SCPT":
                    self_back.add(r.formid)
    back = {by_edid[n] for n in named_back if n in by_edid}
    for base, script in base_script.items():
        if script in self_back:
            back.update(by_base.get(base, []))
    return sorted((f, e) for f, (base, e) in refs.items() if base in lifeless and f not in back)


def death_script(edid, refs):
    """refs: [(ref form id, token editor id, local variable)]. A death counts once the game has run a few seconds."""
    lines = [f"scn {edid}", "float fQuestDelayTime", "short warm"] + [f"short {var}" for _, _, var in refs]
    lines += ["begin GameMode", "set fQuestDelayTime to 0.25", "if warm < 8", "set warm to warm + 1", "endif"]
    for ref, tok, var in refs:
        name = f"CQSRef{ref:08X}"
        lines += [f"if {name}.GetDead == 1",
                  f"if {var} == 0",
                  f"set {var} to 1",
                  # Dead already while the game loaded (the save's own state): not a death in play.
                  "if warm >= 8",
                  f"if player.GetItemCount {tok} == 0",
                  f"player.AddItem {tok} 1",
                  "endif", "endif", "endif",
                  "else",
                  f"set {var} to 0",
                  "endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


# Vanilla forms the new-start script names, looked up in Oblivion.esm by editor id.
START_FORMS = ["MQ01", "MQ02", "Charactergen", "CGSewerExitMarker", "RenoteRef", "CGCrumbleDust01REF", *START_TOPICS]
# The prison wall the rats push in (CGCrumbleWall01SCRIPT); the reference has no editor id.
CRUMBLE_WALL = 0x0003E31C


def vanilla_forms(lo, edids):
    """Editor id (lower case) -> form id, for these editor ids in Oblivion.esm (the first plugin)."""
    want = {e.lower() for e in edids}
    out = {}
    for r in tes4.iter_records(lo.sources[0].buf, want={"QUST", "DIAL", "CELL", "REFR", "ACHR"}):
        if r.edid and r.edid.lower() in want and r.edid.lower() not in out:
            out[r.edid.lower()] = r.formid
    missing = want - out.keys()
    if missing:
        raise SystemExit(f"not found in {lo.sources[0].name}: {sorted(missing)}")
    return out


# Menus the talker can open from a conversation (and lockpicking), by the game's menu codes. While one is open, the
# dialogue plugin keeps its token in the inventory, so the server can tell the witnesses "Alice is bartering".
# Barter is the container menu: the server only calls it bartering during a conversation.
DLG_MENUS = [("barter", 1008), ("persuade", 1034), ("training", 1028), ("repair", 1035), ("spells", 1037),
             ("recharge", 1049), ("spellmaking", 1041), ("enchanting", 1042), ("lockpick", 1014)]


def dlg_menu_edid(name):
    return "CQSMenu" + name.capitalize()


def _menu_sync():
    out = []
    for i, (name, _) in enumerate(DLG_MENUS, 1):
        e = dlg_menu_edid(name)
        out += [f"if seen == {i}", f"if player.GetItemCount {e} == 0", f"player.AddItem {e} 1", "endif",
                f"elseif player.GetItemCount {e} > 0", f"player.RemoveItem {e} 1", "endif"]
    return out


DLG_CONTROL_SCRIPT = "\r\n".join(
    ["scn CQSDialogueControlScript", "float fQuestDelayTime", "short seen",
     "begin GameMode",
     "set fQuestDelayTime to 0.5",
     "if player.GetItemCount CQSDlgBeacon == 0", "player.AddItem CQSDlgBeacon 1", "endif",
     "set seen to 0"] + _menu_sync() + ["end"]
    # The game runs the blocks in order: the ones for a given menu note it, the last one (any menu) reports it.
    + sum(([f"begin MenuMode {code}", f"set seen to {i}", "end"] for i, (_, code) in enumerate(DLG_MENUS, 1)), [])
    + ["begin MenuMode", "set fQuestDelayTime to 0.5"] + _menu_sync() + ["set seen to 0", "end"]) + "\r\n"

GLOBALS = {"CQSGo": GLOB_GO, "CQSReplay": GLOB_REPLAY}


# ---------------------------------------------------------------------------------------------------------------
# Menus a quest opens (world state sync: the game's pause)
#
# The game pauses while a menu is open, and quests rely on it: Charactergen opens the birthsign menu at 43 and moves to
# 44 at once, and the Emperor's force greet (CGEmperorToPlayerB) waits for 44; at 87 the class menu opens and Baurus's
# force greet waits for 87. OblivionMP doesn't pause: the conversation started under the open menu, which then
# couldn't be closed (2026-11-17). Every quest stage at which a script opens a menu gets a gate global; every package
# that waits for that stage (GetStage quest == stage) also wants the gate at 1. CQSMenuGateScript opens it once the
# player has picked something (the birthsign or class changed), after a minute if they keep what they had (or make
# their own class, or for a menu it can't read), and in any case after five, or once the quest is past that stage.
MENU_COMMANDS = {"showbirthsignmenu": "birthsign", "showclassmenu": "class", "showracemenu": "race",
                 "showspellmaking": "spellmaking", "showenchantment": "enchanting"}
GET_STAGE, GET_GLOBAL_VALUE = 58, 74     # condition function indexes
MENU_KEPT_TICKS, MENU_MAX_TICKS = 120, 600  # half-second runs: a minute, five minutes


def _code_lines(text):
    return [l.split(";")[0].strip() for l in text.replace("\r", "").split("\n")]


def find_menu_gates(lo):
    """[{quest, stage, kind, packages: [(src, PACK record)]}] for each quest stage at which a script opens a menu and
    some package waits for that stage."""
    quests = {r.edid.lower(): (key, r.edid) for key, (src, r) in lo.winning({"QUST"}).items() if r.edid}
    found = {}                             # (quest form id, stage) -> kind
    menu = re.compile(r"^(?:\w+\.)?(" + "|".join(MENU_COMMANDS) + r")\b", re.I)
    for key, (src, r) in lo.winning({"QUST", "SCPT"}).items():
        if r.type == "QUST":
            # Stage result scripts: the menu is open at that stage, or at the one the script moves to.
            stage = None
            for k, v in r.subs:
                if k == "INDX":
                    stage = struct.unpack("<H", v[:2])[0]
                elif k == "SCTX" and stage is not None:
                    lines = _code_lines(v.decode("cp1252", "replace"))
                    kinds = [MENU_COMMANDS[m.group(1).lower()] for l in lines for m in [menu.match(l)] if m]
                    if kinds:
                        moved = [int(m.group(1)) for l in lines
                                 for m in [re.match(rf"setstage\s+{re.escape(r.edid)}\s+(\d+)$", l, re.I)] if m]
                        found[(key, moved[-1] if moved else stage)] = kinds[0]
            continue
        # Quest and object scripts: a menu inside "if GetStage <quest> == <stage>", maybe moved on in the same block.
        lines = _code_lines((r.get("SCTX") or b"").decode("cp1252", "replace"))
        stack = []
        for i, l in enumerate(lines):
            low = l.lower()
            if low.startswith("if ") or low.startswith("if("):
                stack.append(re.match(r"if\s*\(?\s*getstage\s+(\w+)\s*==\s*(\d+)\s*\)?$", l, re.I))
            elif low == "endif":
                if stack:
                    stack.pop()
            elif (m := menu.match(l)) and stack and stack[-1] and stack[-1].group(1).lower() in quests:
                qkey, qedid = quests[stack[-1].group(1).lower()]
                stage, depth = int(stack[-1].group(2)), 0
                for l2 in lines[i + 1:]:
                    l2low = l2.lower()
                    if l2low.startswith("if ") or l2low.startswith("if("):
                        depth += 1
                    elif l2low == "endif":
                        if depth == 0:
                            break
                        depth -= 1
                    elif depth == 0 and (m2 := re.match(rf"setstage\s+{re.escape(qedid)}\s+(\d+)$", l2, re.I)):
                        stage = int(m2.group(1))
                found[(qkey, stage)] = MENU_COMMANDS[m.group(1).lower()]
    if not found:
        return []
    by_key = {key: edid for key, edid in quests.values()}
    waiting = {}
    for key, (src, r) in lo.winning({"PACK"}).items():
        for k, v in r.subs:
            if k != "CTDA" or len(v) < 20:
                continue
            op, value, func, param = v[0], *struct.unpack_from("<fII", v, 4)
            if func != GET_STAGE or op >> 5 != 0:
                continue
            qkey = lo.remap(src, param) if src is not lo.sources[0] else param
            if (qkey, int(value)) in found:
                waiting.setdefault((qkey, int(value)), []).append((src, r))
    return [dict(quest=by_key[q], stage=st, kind=kind, packages=waiting[(q, st)])
            for (q, st), kind in sorted(found.items()) if (q, st) in waiting]


def gated_package(lo, src, r, gate):
    """A package's copy that also wants the gate global at 1."""
    subs = remap_record(lo, src, r, set())
    if src is not lo.sources[0] or src.masters:
        # Location and target: a form id at offset 4 for these kinds (reference, cell, object id).
        out = []
        for k, v in subs:
            if (k == "PLDT" and len(v) >= 8 and struct.unpack_from("<I", v)[0] in (0, 1, 4)) or \
               (k == "PTDT" and len(v) >= 8 and struct.unpack_from("<I", v)[0] in (0, 1)):
                fid = lo.remap(src, struct.unpack_from("<I", v, 4)[0])
                v = v[:4] + struct.pack("<I", fid or 0) + v[8:]
            out.append((k, v))
        subs = out
    last = max((i for i, (k, _) in enumerate(subs) if k == "CTDA"), default=len(subs) - 1)
    subs.insert(last + 1, ("CTDA", struct.pack("<B3sfIIII", 0, b"\0\0\0", 1.0, GET_GLOBAL_VALUE, gate, 0, 0)))
    return tes4write.record("PACK", lo.remap(src, r.formid) if src is not lo.sources[0] else r.formid, subs,
                            r.flags & ~0x40000)


def menu_choices(lo, kind):
    """Editor ids the gate script tests the player against, for a menu it can read: the birthsigns, the playable classes."""
    if kind == "birthsign":
        return sorted(r.edid for src, r in lo.winning({"BSGN"}).values() if r.edid)
    if kind == "class":
        # CLAS DATA: attributes (8), specialization (4), major skills (28), then flags (bit 0: playable).
        return sorted(r.edid for src, r in lo.winning({"CLAS"}).values()
                      if r.edid and len(r.get("DATA") or b"") >= 44 and struct.unpack_from("<I", r.get("DATA"), 40)[0] & 1)
    return []


def menu_gate_names(lo):
    """Editor id (lower case) -> form id for the quests, birthsigns and classes the gate script names."""
    return {r.edid.lower(): key for key, (src, r) in lo.winning({"QUST", "BSGN", "CLAS"}).items() if r.edid}


def menu_gate_script(gates, lo):
    lines = ["scn CQSMenuGateScript", "float fQuestDelayTime", "short now"]
    for i, _ in enumerate(gates):
        lines += [f"short seen{i}", f"short was{i}", f"short wait{i}"]
    lines += ["begin GameMode", "set fQuestDelayTime to 0.5"]
    for i, g in enumerate(gates):
        q, st, gv = g["quest"], g["stage"], g["global"]
        test = {"birthsign": "GetIsPlayerBirthsign {}", "class": "player.GetIsClass {}"}.get(g["kind"])
        choices = menu_choices(lo, g["kind"]) if test else []
        lines += [f"if GetStage {q} == {st} && {gv} == 0", "set now to 0"]
        lines += [f"if {test.format(c)} == 1\r\nset now to {j}\r\nendif" for j, c in enumerate(choices, 1)]
        lines += [f"if seen{i} == 0", f"set seen{i} to 1", f"set was{i} to now", f"set wait{i} to 0", "endif",
                  f"set wait{i} to wait{i} + 1",
                  f"if now != was{i} || wait{i} >= {MENU_MAX_TICKS}", f"set {gv} to 1",
                  # Kept what they had (or a menu the script can't read): a minute.
                  # A birthsign is always one of the list (a new character has none yet); a class can be the player's own.
                  (f"elseif was{i} != 0 && wait{i} >= {MENU_KEPT_TICKS}" if g["kind"] == "birthsign"
                   else f"elseif wait{i} >= {MENU_KEPT_TICKS}"),
                  f"set {gv} to 1",
                  "endif",
                  f"elseif GetStage {q} > {st} && {gv} == 0", f"set {gv} to 1",
                  "endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


# Shops. In the game a shop is off limits (red door, "Trespassing") unless its owner is running the package where they
# sell ("Offers Services") in it. Under OblivionMP the owner's schedule isn't kept in every player's game: a player
# whose game started at night (the start save is at 1:00) found every shop in the Market District closed and was
# charged with trespassing at mid-afternoon, with the door open and the owner behind the counter (2026-12-02). The
# server keeps the shop doors on its own schedule instead (the seed loader: unlocked 10:00 to 22:00 by default). So a
# shop is public, in every player's game, exactly while a door into it from outside is unlocked: SetCellPublicFlag, set
# again only when the door changes. Its back rooms (upstairs, basement) stay private, as in the game.
SERVICES = 0x0001       # PKDT flag: the package offers services (trading, training, spells...)
SHOPS_PER_SCRIPT = 20


def actor_cells(buf):
    """{NPC base form id: [(ref, cell)] where it is placed}, {placed actor ref: its cell}, {placed actor ref: DATA}."""
    by_base, ref_cell, ref_data = {}, {}, {}

    def walk(i, end, cell):
        while i < end:
            t = buf[i:i + 4]
            if t == b"GRUP":
                gsize, label, gtype = struct.unpack_from("<IIi", buf, i + 4)
                walk(i + 20, i + gsize, label if gtype in (6, 8, 9, 10) else None if gtype == 0 else cell)
                i += gsize
                continue
            dsize, flags, formid = struct.unpack_from("<III", buf, i + 4)
            if t == b"ACHR":
                data = buf[i + 20:i + 20 + dsize]
                if flags & 0x00040000:
                    data = zlib.decompress(data[4:])
                subs = dict(tes4.parse_subs(data))
                name = subs.get("NAME")
                if name:
                    by_base.setdefault(struct.unpack("<I", name[:4])[0], []).append((formid, cell))
                ref_cell[formid] = cell
                if subs.get("DATA"):
                    ref_data[formid] = subs["DATA"]
            i += 20 + dsize

    walk(0, len(buf), None)
    return by_base, ref_cell, ref_data


def find_shops(lo):
    """[{cell, editorId, doors, keepers}] for every interior where its owner (an NPC, or a member of the owning faction)
    offers services, with the doors that lead into it from outside (persistent refs), and who sells there: each
    seller's placed reference and the spot they sell from (their own place in the shop, or the place their package
    names), in the game's units."""
    buf = lo.sources[0].buf
    recs, ref_cell, cell_ws = world_index(buf)
    placed, actor_cell, actor_data = actor_cells(buf)
    npcs, packs, factions = {}, {}, set()
    for r in tes4.iter_records(buf, want={"NPC_", "PACK", "FACT"}):
        if r.type == "NPC_":
            npcs[r.formid] = r
        elif r.type == "PACK":
            packs[r.formid] = r
        else:
            factions.add(r.formid)
    members = {}
    for f, n in npcs.items():
        for v in n.all("SNAM"):
            members.setdefault(struct.unpack_from("<I", v)[0], []).append(f)

    def where(p, npc):
        """The cell a package runs in, when it is one place."""
        v = p.get("PLDT")
        if not v:
            return None
        kind, value = struct.unpack_from("<iI", v)
        if kind == 1:                       # in a cell
            return value
        if kind == 0:                       # near a reference
            return ref_cell.get(value) or actor_cell.get(value)
        if kind == 3:                       # near the NPC's editor location
            spots = placed.get(npc, [])
            return spots[0][1] if len(spots) == 1 else None
        return None

    def spot(p, npc, cell):
        """(the NPC's placed ref, the spot it sells from as DATA) for a services package in that cell, or None."""
        spots = placed.get(npc, [])
        if len(spots) != 1:
            return None
        ref, at = spots[0]
        kind, value = struct.unpack_from("<iI", p.get("PLDT"))
        if kind == 0 and (ref_cell.get(value) == cell or actor_cell.get(value) == cell):
            data = recs[value].get("DATA") if value in recs else actor_data.get(value)
            return (ref, data) if data else None
        if at == cell and ref in actor_data:
            return ref, actor_data[ref]
        return None

    def sells_in(npc):
        out = {}
        for v in npcs[npc].all("PKID"):
            p = packs.get(struct.unpack("<I", v)[0])
            d = p.get("PKDT") if p else None
            if d and struct.unpack_from("<I" if len(d) >= 8 else "<H", d)[0] & SERVICES:
                out.setdefault(where(p, npc), p)
        return out

    shops = {}
    for c, r in recs.items():
        if r.type != "CELL" or cell_ws.get(c) is not None or not r.get("XOWN"):
            continue
        data = r.get("DATA")
        if not data or data[0] & 0x20:      # public already
            continue
        owner = struct.unpack("<I", r.get("XOWN")[:4])[0]
        people = [owner] if owner in npcs else members.get(owner, []) if owner in factions else []
        sellers = [(n, sells_in(n).get(c)) for n in people]
        sellers = [(n, p) for n, p in sellers if p is not None]
        if sellers:
            keepers = []
            for n, p in sellers:
                found = spot(p, n, c)
                if found:
                    ref, data = found
                    x, y, z, _, _, rz = struct.unpack_from("<6f", data)
                    keepers.append(dict(ref=ref, editorId=npcs[n].edid, pos=[round(x, 1), round(y, 1), round(z, 1)],
                                        rotZ=round(rz, 4)))
            shops[c] = dict(cell=c, editorId=r.edid, doors=[], keepers=keepers)
    for f, r in recs.items():
        x = r.get("XTEL") if r.type == "REFR" else None
        if not x or not r.flags & 0x400 or cell_ws.get(ref_cell.get(f)) is None:
            continue
        to = ref_cell.get(struct.unpack("<I", x[:4])[0])
        if to in shops:
            shops[to]["doors"].append(f)
    return sorted((s for s in shops.values() if s["doors"]), key=lambda s: s["cell"])


def shop_script(edid, chunk):
    """chunk: shops; o<i> is what this game's flag was last set to (1 open, 2 closed, 0 not yet)."""
    lines = [f"scn {edid}", "float fQuestDelayTime"] + [f"short o{i}" for i in range(len(chunk))]
    lines += ["begin GameMode", "set fQuestDelayTime to 1"]
    for i, s in enumerate(chunk):
        cell = f"CQSPlace{s['cell']:08X}"
        unlocked = " || ".join(f"CQSRef{d:08X}.GetLocked == 0" for d in s["doors"])
        lines += [f"if {unlocked}",
                  f"if o{i} != 1", f"SetCellPublicFlag {cell} 1", f"set o{i} to 1", "endif",
                  f"elseif o{i} != 2", f"SetCellPublicFlag {cell} 0", f"set o{i} to 2",
                  "endif"]
    return "\r\n".join(lines + ["end"]) + "\r\n"


# ---------------------------------------------------------------------------------------------------------------
# Records

def scpt_record(formid, edid, source, resolve, globals_=(), extvar=None):
    s = obscript.Script(resolve, [*GLOBALS.keys(), *globals_])
    s.extvar = extvar
    code = s.compile(source)
    subs = [("EDID", edid),
            ("SCHR", struct.pack("<IIIIHH", 0, len(s.refs), len(code), len(s.vars), 1, 0)),
            ("SCDA", code), ("SCTX", source.encode("cp1252"))]
    for i, (name, is_int) in enumerate(s.vars, 1):
        subs.append(("SLSD", struct.pack("<I", i) + b"\0" * 12 + bytes([1 if is_int else 0]) + b"\0" * 7))
        subs.append(("SCVR", name))
    for fid in s.refs:
        subs.append(("SCRO", struct.pack("<I", fid)))
    return tes4write.record("SCPT", formid, subs), len(code)


def token_record(formid, edid):
    return tes4write.record("CLOT", formid, [
        ("EDID", edid), ("FULL", TOKEN_NAME),
        ("BMDT", struct.pack("<HBB", 0x0040, 0x40, 0)),   # ring slot, 0x40 = not playable
        ("MODL", "Clothes\\Ring\\Novice01.NIF"), ("MODB", struct.pack("<f", 0)),
        ("ICON", "Clothes\\Ring\\RingNovice.dds"),
        ("DATA", struct.pack("<If", 0, 0.0))])


def glob_record(formid, edid):
    return tes4write.record("GLOB", formid, [("EDID", edid), ("FNAM", b"s"), ("FLTV", struct.pack("<f", 0.0))])


def quest_record(formid, edid, script_id):
    return tes4write.record("QUST", formid, [
        ("EDID", edid), ("SCRI", struct.pack("<I", script_id)),
        ("DATA", bytes([0x01, 0x00]))])               # start game enabled, priority 0


def script_groups(subs):
    """Yields (start, end) index ranges of each embedded script: SCHR followed by SCDA/SCTX/SCRO/SCRV..."""
    i = 0
    while i < len(subs):
        if subs[i][0] == "SCHR":
            j = i + 1
            while j < len(subs) and subs[j][0] in ("SCDA", "SCTX", "SCRO", "SCRV", "SLSD", "SCVR"):
                j += 1
            yield i, j
            i = j
        else:
            i += 1


def read_script(subs, i, j):
    code, refs = b"", []
    for k, v in subs[i:j]:
        if k == "SCDA":
            code = v
        elif k == "SCRO":
            refs.append(struct.unpack_from("<I", v)[0])
        elif k == "SCRV":
            refs.append(("var", struct.unpack_from("<I", v)[0]))
    return code, refs


def write_script(subs, i, j, code, refs):
    """Replaces one embedded script's compiled data, keeping its source text and local variables."""
    old = subs[i:j]
    schr = bytearray(old[0][1])
    struct.pack_into("<I", schr, 4, len(refs))
    struct.pack_into("<I", schr, 8, len(code))
    group = [("SCHR", bytes(schr)), ("SCDA", code)]
    group += [(k, v) for k, v in old[1:] if k in ("SCTX", "SLSD", "SCVR")]
    for ref in refs:
        if isinstance(ref, tuple):
            group.append(("SCRV", struct.pack("<I", ref[1])))
        else:
            group.append(("SCRO", struct.pack("<I", ref)))
    return subs[:i] + group + subs[j:]


def patch_quest(subs, ids):
    """Guards every player effect in the quest's stage result scripts. Returns (subs, {stage: categories})."""
    effects, stage = {}, None
    i = 0
    while i < len(subs):
        k, v = subs[i]
        if k == "INDX":
            stage = struct.unpack_from("<H", v)[0]
        if k == "SCHR":
            j = i + 1
            while j < len(subs) and subs[j][0] in ("SCDA", "SCTX", "SCRO", "SCRV", "SLSD", "SCVR"):
                j += 1
            code, refs = read_script(subs, i, j)
            if code:
                new, nrefs, found = scriptpatch.guard(code, refs, ids)
                if found:
                    effects.setdefault(stage, set()).update(found)
                    subs = write_script(subs, i, j, new, nrefs)
                    j = i + 1
                    while j < len(subs) and subs[j][0] in ("SCDA", "SCTX", "SCRO", "SCRV", "SLSD", "SCVR"):
                        j += 1
            i = j
            continue
        i += 1
    return subs, effects


def stage_texts(subs):
    """Stage index -> its journal entry (the last one, which is the PC wording when there are two)."""
    out, cur = {}, None
    for k, v in subs:
        if k == "INDX":
            cur = struct.unpack("<H", v[:2])[0]
        elif k == "CNAM" and cur is not None:
            text = re.sub(r"&\w+;", "...", v.rstrip(b"\0").decode("cp1252")).strip()
            if text:
                out[cur] = text if len(text) <= 240 else text[:237] + "..."
    return out


def stage_list(subs):
    """Stage indexes that have at least one log entry or result script."""
    out = []
    for k, v in subs:
        if k == "INDX":
            s = struct.unpack("<H", v[:2])[0]
            if s not in out:
                out.append(s)
    return sorted(out)


def text_of(v):
    return v.rstrip(b"\0").decode("cp1252", "replace") if v else None


def load_ids(path, first):
    ids = {}
    if os.path.exists(path):
        with open(path) as f:
            ids = {k: int(v, 16) for k, v in json.load(f).items()}
    return ids, max([first - 1, *ids.values()]) + 1


def save_ids(path, ids):
    with open(path, "w") as f:
        json.dump({k: f"{v:06X}" for k, v in sorted(ids.items(), key=lambda kv: kv[1])}, f, indent=0)


def group_typed(label_int, gtype, records):
    body = b"".join(records)
    return b"GRUP" + struct.pack("<IIiI", 20 + len(body), label_int, gtype, 0) + body


# ---------------------------------------------------------------------------------------------------------------

def build_main(lo, outdir, only):
    quests = []
    winners = lo.winning({"QUST"})
    for key, (src, r) in winners.items():
        subs = remap_record(lo, src, r, {"SCRI", "QSTA", "SCRO"})
        stages = stage_list(subs)
        if not stages or not r.edid or r.edid.lower() in SKIP_QUESTS:
            continue
        if only and r.edid.lower() not in only:
            continue
        quests.append(dict(edid=r.edid, formid=key, subs=subs, sync=r.edid.lower() not in LOCAL_ONLY,
                           texts=stage_texts(subs), stages=stages, name=text_of(r.get("FULL"))))
    quests.sort(key=lambda q: q["formid"])

    mod = lo.mod
    names = {"cqsbeacon": mod | BEACON, "cqsseq": mod | SEQ, "cqsbusy": mod | BUSY, "cqsack": mod | ACK,
             "cqsfreeze": mod | FREEZE}
    start_items = {"CQSStartOffer": START_OFFER, "CQSStartPrison": START_PRISON, "CQSStartDone": START_DONE,
                   "CQSIntro": START_INTRO, "CQSStartKit": START_KIT}
    names.update({k.lower(): mod | v for k, v in start_items.items()})
    names.update({k.lower(): mod | v for k, v in GLOBALS.items()})
    names.update({f"cqsallow{c}": mod | v for c, v in ALLOW.items()})
    for q in quests:
        names[q["edid"].lower()] = q["formid"]
    # Token ids must never change once players carry them, so they are kept in token-ids.json:
    # existing stages keep their id, new ones get the next free id.
    ids, nxt = load_ids(IDS_FILE, FIRST_FREE)

    def token_id(k):
        nonlocal nxt
        if k not in ids:
            ids[k] = nxt
            nxt += 1
        return ids[k]

    clot, scpt, qust, mapping = [], [], [], []
    for local, edid in ((BEACON, "CQSBeacon"), (SEQ, "CQSSeq"), (BUSY, "CQSBusy"), (ACK, "CQSAck"),
                        (FREEZE, "CQSFreeze")):
        clot.append(token_record(mod | local, edid))
    for c, local in ALLOW.items():
        clot.append(token_record(mod | local, f"CQSAllow{c.capitalize()}"))
    for edid, local in start_items.items():
        clot.append(token_record(mod | local, edid))
    for local in LEGACY:
        clot.append(token_record(mod | local, f"CQSLegacy{local:06X}"))
    glob = [glob_record(mod | v, k) for k, v in GLOBALS.items()]

    # Quest overrides: the stage result scripts with every player effect behind a switch.
    guard_ids = {"replay": mod | GLOB_REPLAY, "allow": {c: mod | v for c, v in ALLOW.items()}}
    overrides = []
    for q in quests:
        if not q["sync"]:
            q["effects"] = {}
            continue
        subs, effects = patch_quest(q["subs"], guard_ids)
        q["effects"] = effects
        if effects:
            overrides.append(tes4write.record("QUST", q["formid"], subs))

    plan = []
    for q in quests:
        toks = []
        for st in q["stages"]:
            tid = token_id(f"{q['edid']}:{st}")
            tedid = f"CQSt{clean(q['edid'])}_{st}"
            names[tedid.lower()] = mod | tid
            toks.append((st, tedid, tid))
        for i in range(0, len(toks), STAGES_PER_SCRIPT):
            part = "" if len(toks) <= STAGES_PER_SCRIPT else f"_{i // STAGES_PER_SCRIPT + 1}"
            sid = nxt; qid = nxt + 1; nxt += 2
            plan.append((q, part, toks[i:i + STAGES_PER_SCRIPT], sid, qid))
    resolve = lambda n: names.get(n.lower())
    max_code = 0
    by_quest = {}
    for q, part, toks, sid, qid in plan:
        for st, tedid, tid in toks:
            clot.append(token_record(mod | tid, tedid))
        src = quest_script(q, part, [(st, te) for st, te, _ in toks])
        rec, size = scpt_record(mod | sid, f"CQSs{clean(q['edid'])}{part}", src, resolve)
        max_code = max(max_code, size)
        scpt.append(rec)
        qust.append(quest_record(mod | qid, f"CQSq{clean(q['edid'])}{part}", mod | sid))
        entry = by_quest.get(q["edid"])
        if entry is None:
            entry = by_quest[q["edid"]] = dict(editorId=q["edid"], formId=f"{q['formid']:08X}", name=q["name"],
                                               sync=q["sync"], stages=[])
            mapping.append(entry)
        entry["stages"] += [dict(stage=st, token=f"{tid:06X}", replay=q["sync"], text=q["texts"].get(st),
                                 effects=sorted(q["effects"].get(st, ()), key=scriptpatch.CATEGORIES.index))
                            for st, _, tid in toks]
    csid, cqid = nxt, nxt + 1; nxt += 2
    rec, _ = scpt_record(mod | csid, "CQSControlScript", CONTROL_SCRIPT, resolve)
    scpt.append(rec)
    qust.append(quest_record(mod | cqid, "CQSControl", mod | csid))
    # The new-player start. Its own names: vanilla forms the quest tables above may leave out (Charactergen is never
    # mirrored), on top of ours.
    start_names = {**vanilla_forms(lo, START_FORMS), **names, "cqscrumblewall": CRUMBLE_WALL}
    nsid, nqid = nxt, nxt + 1; nxt += 2
    rec, _ = scpt_record(mod | nsid, "CQSNewStartScript", NEW_START_SCRIPT, lambda n: start_names.get(n.lower()))
    scpt.append(rec)
    qust.append(quest_record(mod | nqid, "CQSNewStart", mod | nsid))

    # Menus a quest opens while an NPC's force greet waits for the stage (see find_menu_gates).
    packs, gates = [], []
    for g in ([] if only else find_menu_gates(lo)):
        g["global"] = f"CQSMenuGate{len(gates) + 1}"
        gid = g["gid"] = token_id(f"menugate:{g['quest']}:{g['stage']}")
        glob.append(glob_record(mod | gid, g["global"]))
        packs += [gated_package(lo, src, r, mod | gid) for src, r in g["packages"]]
        gates.append(g)
    if gates:
        gate_names = {**menu_gate_names(lo), **{g["global"].lower(): mod | g["gid"] for g in gates}}
        gsid, gqid = nxt, nxt + 1; nxt += 2
        rec, _ = scpt_record(mod | gsid, "CQSMenuGateScript", menu_gate_script(gates, lo),
                             lambda n: gate_names.get(n.lower()), [g["global"] for g in gates])
        scpt.append(rec)
        qust.append(quest_record(mod | gqid, "CQSMenuGates", mod | gsid))

    # Scripted deaths: one token per actor, scripts of DEATHS_PER_SCRIPT actors each.
    deaths = []
    for ref, ref_edid in ([] if only else find_scripted_deaths(lo)):
        tid = token_id(f"dead:{ref:08X}")
        tedid = f"CQSDead{ref:08X}"
        names[tedid.lower()] = mod | tid
        clot.append(token_record(mod | tid, tedid))
        deaths.append(dict(token=f"{tid:06X}", ref=f"{ref:08X}", editorId=ref_edid))
    corpses = [dict(ref=f"{ref:08X}", editorId=ref_edid) for ref, ref_edid in ([] if only else find_placed_corpses(lo))]
    death_names = {**names, **{f"cqsref{int(d['ref'], 16):08x}": int(d["ref"], 16) for d in deaths}}

    # Kills on a hit by a given actor (see find_hit_kills).
    # Only actors with a death token: the server kills them when the plugin reports the death.
    tokens = {int(d["ref"], 16): f"CQSDead{d['ref']}" for d in deaths}
    hits = [dict(h, token=tokens[h["victim"]]) for h in ([] if only else find_hit_kills(lo)) if h["victim"] in tokens]
    for i in range(0, len(hits), HITS_PER_SCRIPT):
        chunk = hits[i:i + HITS_PER_SCRIPT]
        part = i // HITS_PER_SCRIPT + 1
        hit_names = {**names, **{f"cqsref{f:08x}": f for h in chunk for f in (h["victim"], h["attacker"])}}
        hsid, hqid = nxt, nxt + 1; nxt += 2
        variables = {(f"cqsref{h['victim']:08x}", var): h["variables"][var] for h in chunk for var in h["variables"]}
        rec, size = scpt_record(mod | hsid, f"CQSHitKillScript{part}", hit_kill_script(f"CQSHitKillScript{part}", chunk),
                                lambda n: hit_names.get(n.lower()),
                                extvar=lambda ref, var: variables.get((ref.lower(), var.lower())))
        max_code = max(max_code, size)
        scpt.append(rec)
        qust.append(quest_record(mod | hqid, f"CQSHitKills{part}", mod | hsid))
    for i in range(0, len(deaths), DEATHS_PER_SCRIPT):
        chunk = [(int(d["ref"], 16), f"CQSDead{d['ref']}", f"d{j}") for j, d in enumerate(deaths[i:i + DEATHS_PER_SCRIPT])]
        part = i // DEATHS_PER_SCRIPT + 1
        dsid, dqid = nxt, nxt + 1; nxt += 2
        rec, size = scpt_record(mod | dsid, f"CQSDeathScript{part}", death_script(f"CQSDeathScript{part}", chunk),
                                lambda n: death_names.get(n.lower()))
        max_code = max(max_code, size)
        scpt.append(rec)
        qust.append(quest_record(mod | dqid, f"CQSDeaths{part}", mod | dsid))

    # Oblivion gates (see find_oblivion_gates).
    gate_list, realms = ([], {}) if only else find_oblivion_gates(lo)
    gate_out = []
    if gate_list:
        gnames = {**names, "mq00": vanilla_forms(lo, ["MQ00"])["mq00"]}
        for g in gate_list:
            tid = token_id(f"gate:{g['ref']:08X}")
            g["token"] = f"CQSGate{g['ref']:08X}"
            gnames[g["token"].lower()] = mod | tid
            gnames[f"cqsref{g['ref']:08x}"] = g["ref"]
            clot.append(token_record(mod | tid, g["token"]))
            gate_out.append(dict(token=f"{tid:06X}", ref=f"{g['ref']:08X}", editorId=g["editorId"]))
        for number, (ws, cells) in realms.items():
            for place in ws + cells:
                gnames[f"cqsplace{place:08x}"] = place
        worlds = sorted({g["world"] for g in gate_list})
        for w in worlds:
            gnames[f"cqsplace{w:08x}"] = w
        for name in GATE_GLOBALS:
            gid = token_id(f"global:{name}")
            glob.append(glob_record(mod | gid, name))
            gnames[name.lower()] = mod | gid
        near_gate = script_variable(lo, "MQ00Script", "nearOblivionGate")
        gate_var = lambda ref, var: near_gate if (ref.lower(), var.lower()) == ("mq00", "nearobliviongate") else None
        gate_resolve = lambda n: gnames.get(n.lower())
        rsid, rqid = nxt, nxt + 1; nxt += 2
        rec, size = scpt_record(mod | rsid, "CQSGateRealmScript", gate_realm_script(gate_list, realms, worlds),
                                gate_resolve, GATE_GLOBALS)
        max_code = max(max_code, size)
        scpt.append(rec)
        qust.append(quest_record(mod | rqid, "CQSGateRealm", mod | rsid))
        numbered = list(enumerate(gate_list, 1))
        for i in range(0, len(numbered), GATES_PER_SCRIPT):
            part = i // GATES_PER_SCRIPT + 1
            gsid, gqid = nxt, nxt + 1; nxt += 2
            rec, size = scpt_record(mod | gsid, f"CQSGateScript{part}",
                                    gate_script(f"CQSGateScript{part}", numbered[i:i + GATES_PER_SCRIPT]),
                                    gate_resolve, GATE_GLOBALS, extvar=gate_var)
            max_code = max(max_code, size)
            scpt.append(rec)
            qust.append(quest_record(mod | gqid, f"CQSGates{part}", mod | gsid))

    # Shops open while their door is (see find_shops).
    shops = [] if only else find_shops(lo)
    shop_names = {**names, **{f"cqsplace{s['cell']:08x}": s["cell"] for s in shops},
                  **{f"cqsref{d:08x}": d for s in shops for d in s["doors"]}}
    for i in range(0, len(shops), SHOPS_PER_SCRIPT):
        part = i // SHOPS_PER_SCRIPT + 1
        ssid, sqid = nxt, nxt + 1; nxt += 2
        rec, size = scpt_record(mod | ssid, f"CQSShopScript{part}", shop_script(f"CQSShopScript{part}", shops[i:i + SHOPS_PER_SCRIPT]),
                                lambda n: shop_names.get(n.lower()))
        max_code = max(max_code, size)
        scpt.append(rec)
        qust.append(quest_record(mod | sqid, f"CQSShops{part}", mod | ssid))

    count = len(glob) + len(clot) + len(scpt) + len(qust) + len(overrides) + len(packs)
    data = tes4write.header(count, nxt, "CoopQuestSync generator",
                            "Mirrors vanilla quest stages into hidden token items for OblivionMP co-op.",
                            lo.masters)
    data += (tes4write.group("GLOB", glob) + tes4write.group("SCPT", scpt)
             + tes4write.group("CLOT", clot) + tes4write.group("QUST", qust + overrides))
    if packs:
        data += tes4write.group("PACK", packs)
    if not only:
        save_ids(IDS_FILE, ids)
    with open(os.path.join(outdir, PLUGIN), "wb") as f:
        f.write(data)
    quest_items = sorted(find_quest_items(lo))
    with open(os.path.join(outdir, "tokens.json"), "w") as f:
        json.dump(dict(plugin=PLUGIN, masters=lo.masters, beacon=f"{BEACON:06X}", seq=f"{SEQ:06X}",
                       busy=f"{BUSY:06X}", ack=f"{ACK:06X}", freeze=f"{FREEZE:06X}",
                       allow={c: f"{v:06X}" for c, v in ALLOW.items()}, categories=scriptpatch.CATEGORIES,
                       newStart=dict(offer=f"{START_OFFER:06X}", prison=f"{START_PRISON:06X}",
                                     done=f"{START_DONE:06X}", intro=f"{START_INTRO:06X}", kit=f"{START_KIT:06X}"),
                       legacy=[f"{BASE + 0x10:06X}", f"{BASE + 0x30:06X}"], tokenName=TOKEN_NAME, deaths=deaths, corpses=corpses,
                       gates=gate_out,
                       shops=[dict(cell=f"{x['cell']:08X}", editorId=x["editorId"], doors=[f"{d:08X}" for d in x["doors"]],
                                   keepers=[dict(k, ref=f"{k['ref']:08X}") for k in x["keepers"]]) for x in shops],
                       questItems=[f"{x:08X}" for x in quest_items], quests=mapping), f, indent=1)
    stages = sum(len(q["stages"]) for q in quests)
    patched = sum(len(q["effects"]) for q in quests)
    print(f"{PLUGIN}: {len(deaths)} actors killed by script watched, {len(corpses)} actors placed dead, "
          + f"{len(hits)} kills on a hit, {len(shops)} shops, {len(gate_out)} Oblivion gates in {len(realms)} realm(s), menu gates: " + (", ".join(f"{g['quest']} {g['stage']} ({g['kind']}, {len(g['packages'])} package(s))" for g in gates) or "none"))
    print(f"{PLUGIN}: {len(quests)} quests, {stages} stages, {patched} stages with guarded effects in "
          f"{len(overrides)} quest overrides, {len(quest_items)} quest items, {count} records, {len(data)} bytes, "
          f"largest script {max_code} bytes")


def find_quest_items(lo):
    """Items some script marks with SetQuestObject: keys, letters and the like that quests need."""
    out = set()
    for key, (src, r) in lo.winning({"SCPT", "QUST", "INFO"}).items():
        subs = remap_record(lo, src, r, {"SCRO"})
        for i, j in script_groups(subs):
            code, refs = read_script(subs, i, j)
            if not code:
                continue
            try:
                stmts = scriptpatch.split(code)
            except Exception:
                continue
            for st in stmts:
                if st.op == 0x110D and len(st.body) >= 5 and st.body[2] == 0x72:
                    idx = struct.unpack_from("<H", st.body, 3)[0]
                    if 0 < idx <= len(refs) and not isinstance(refs[idx - 1], tuple):
                        out.add(refs[idx - 1])
    return out


def build_dialogue(lo, outdir, npc_names, quest_edids):
    mod = lo.mod
    ids, nxt = load_ids(DLG_IDS_FILE, DLG_FIRST)
    clot = [token_record(mod | DLG_BEACON, "CQSDlgBeacon")]
    names = {"cqsdlgbeacon": mod | DLG_BEACON}
    menus = {}
    for i, (name, _) in enumerate(DLG_MENUS, 1):
        clot.append(token_record(mod | DLG_BEACON + i, dlg_menu_edid(name)))
        names[dlg_menu_edid(name).lower()] = mod | DLG_BEACON + i
        menus[f"{DLG_BEACON + i:06X}"] = name
    groups, table, n_infos = [], {}, 0
    for topic_id, (tsrc, dial, infos) in lo.dialogue().items():
        data = dial.get("DATA")
        if not data or data[0] != TOPIC or not infos:
            continue
        topic_name = text_of(dial.get("FULL")) or dial.edid
        recs = []
        for info_id, (src, r) in infos.items():
            subs = remap_record(lo, src, r, {"QSTI", "TPIC", "NAME", "TCLT", "TCLF", "SCRO", "PNAM"})
            # NAM2 is the voice actors' direction ("Shock, then fear"): Bethesda's text, and the game never shows it.
            # Keep the field (each response is TRDT, NAM1, NAM2) but empty it.
            subs = [(k, b"\0") if k == "NAM2" else (k, v) for k, v in subs]
            if not any(k == "SCHR" for k, _ in subs):
                continue                      # old record layout (SCHD): leave alone
            key = f"info:{info_id:08X}"
            if key not in ids:
                ids[key] = nxt
                nxt += 1
            tid = mod | ids[key]
            i, j = next(script_groups(subs))
            code, refs = read_script(subs, i, j)
            refs = list(refs)
            gives, takes = [], []
            if code:
                try:
                    # Only unconditional ones: a reward inside an if block may not have been handed out.
                    gives = [[f"{fid:08X}", cnt] for fid, cnt in scriptpatch.player_item_calls(code, refs, 0x1002, True)]
                    takes = [[f"{fid:08X}", cnt] for fid, cnt in scriptpatch.player_item_calls(code, refs, 0x1052, True)]
                except Exception:
                    pass
            # player.AddItem <token> 1, appended to the line's result script.
            for fid in (scriptpatch.PLAYER, tid):
                if fid not in refs:
                    refs.append(fid)
            body = struct.pack("<H", 2) + b"\x72" + struct.pack("<H", refs.index(tid) + 1) + b"\x6e" + struct.pack("<i", 1)
            stmt = struct.pack("<HHHH", scriptpatch.REFCALL, refs.index(scriptpatch.PLAYER) + 1, 0x1002, len(body)) + body
            subs = write_script(subs, i, j, code + stmt, refs)
            recs.append(tes4write.record("INFO", info_id, subs))
            clot.append(token_record(tid, f"CQSd{ids[key]:06X}"))
            lines = [text_of(v) for k, v in subs if k == "NAM1"]
            speakers = []
            for k, v in subs:
                if k == "CTDA" and len(v) >= 16 and struct.unpack_from("<I", v, 8)[0] == GET_IS_ID and not v[0] & 0x01:
                    nm = npc_names.get(struct.unpack_from("<I", v, 12)[0])
                    if nm and nm not in speakers:
                        speakers.append(nm)
            qsti = [struct.unpack_from("<I", v)[0] for k, v in subs if k == "QSTI"]
            entry = dict(topic=topic_name, lines=[l for l in lines if l])
            if len(speakers) == 1:
                entry["speaker"] = speakers[0]
            if qsti and qsti[0] in quest_edids:
                entry["quest"] = quest_edids[qsti[0]]
            if gives:
                entry["gives"] = gives
            if takes:
                entry["takes"] = takes
            table[f"{ids[key]:06X}"] = entry
            n_infos += 1
        if recs:
            dsubs = remap_record(lo, tsrc, dial, {"QSTI", "QSTR"})
            groups.append(tes4write.record("DIAL", topic_id, dsubs) + group_typed(topic_id, 7, recs))
    resolve = lambda n: names.get(n.lower())
    sid, qid = nxt, nxt + 1
    nxt += 2
    rec, _ = scpt_record(mod | sid, "CQSDialogueControlScript", DLG_CONTROL_SCRIPT, resolve)
    count = len(clot) + 2 + n_infos + len(groups)
    data = tes4write.header(count, nxt, "CoopQuestSync generator",
                            "Reports each line of dialogue to the OblivionMP co-op server, so other players can follow the conversation.",
                            lo.masters)
    body = b"".join(groups)
    data += (tes4write.group("SCPT", [rec]) + tes4write.group("CLOT", clot)
             + tes4write.group("QUST", [quest_record(mod | qid, "CQSDialogueControl", mod | sid)])
             + b"GRUP" + struct.pack("<I", 20 + len(body)) + b"DIAL" + struct.pack("<iI", 0, 0) + body)
    save_ids(DLG_IDS_FILE, ids)
    with open(os.path.join(outdir, DIALOGUE_PLUGIN), "wb") as f:
        f.write(data)
    with open(os.path.join(outdir, "dialogue.json"), "w") as f:
        json.dump(dict(plugin=DIALOGUE_PLUGIN, beacon=f"{DLG_BEACON:06X}", menus=menus, lines=table), f, separators=(",", ":"))
    print(f"{DIALOGUE_PLUGIN}: {n_infos} dialogue lines in {len(groups)} topics, {len(data)} bytes")


def npc_table(lo):
    out = {}
    for key, (src, r) in lo.winning({"NPC_", "CREA"}).items():
        nm = text_of(r.get("FULL"))
        if nm:
            out[key] = nm
    return out


def snake(name):
    """DarkElf -> dark_elf: the remaster's voice events name races this way."""
    voice = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name).replace(" ", "_").lower()
    return {"golden_saint": "holy_saint"}.get(voice, voice)   # the game's voice folder for Golden Saints


def voice_table(lo):
    """Who speaks with which voice: NPC base id -> "<race>_<m|f>", and the same by name key (for lines whose
    speaker is only known by name). The remaster's voice events are Play_<race>_<sex>_<quest>_<topic>_<info>_<n>."""
    races = {key: r.edid for key, (src, r) in lo.winning({"RACE"}).items() if r.edid}
    by_id, by_name = {}, {}
    for key, (src, r) in lo.winning({"NPC_"}).items():
        rnam, acbs = r.get("RNAM"), r.get("ACBS")
        if not rnam or len(rnam) < 4 or not acbs:
            continue
        race = races.get(lo.remap(src, struct.unpack_from("<I", rnam)[0]))
        if not race:
            continue
        voice = f"{snake(race)}_{'f' if struct.unpack_from('<I', acbs)[0] & 1 else 'm'}"
        by_id[f"{key:08X}"] = voice
        name = text_of(r.get("FULL"))
        if name and name not in by_name:
            by_name[name] = voice
    return dict(npcs=by_id, names=by_name)


def cell_table(lo):
    """Interior cells: form id -> editor id, for `player.PositionCell` (bringing a player back inside a building)."""
    out = {}
    for key, (src, r) in lo.winning({"CELL"}).items():
        data = r.get("DATA")
        if r.edid and data and data[0] & 0x01:
            out[f"{key:08X}"] = r.edid
    return out


def main():
    esm, outdir = sys.argv[1], sys.argv[2]
    only = None
    if "--only" in sys.argv:
        only = {x.lower() for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
    paths = [esm]
    if "--plugins" in sys.argv:
        for p in sys.argv[sys.argv.index("--plugins") + 1].split(","):
            paths.append(p if os.path.isabs(p) or os.path.exists(p) else os.path.join(os.path.dirname(esm), p))
    lo = LoadOrder(paths)
    os.makedirs(outdir, exist_ok=True)
    build_main(lo, outdir, only)
    if only:
        return
    cells = cell_table(lo)
    with open(os.path.join(outdir, "cells.json"), "w") as f:
        json.dump(cells, f, separators=(",", ":"), sort_keys=True)
    print(f"cells.json: {len(cells)} interior cells")
    voices = voice_table(lo)
    with open(os.path.join(outdir, "voices.json"), "w") as f:
        json.dump(voices, f, separators=(",", ":"), sort_keys=True)
    print(f"voices.json: {len(voices['npcs'])} voiced NPCs")
    npcs = npc_table(lo)
    with open(os.path.join(outdir, "npcs.json"), "w") as f:
        json.dump({f"{k:08X}": v for k, v in sorted(npcs.items())}, f, separators=(",", ":"))
    quest_edids = {key: r.edid for key, (src, r) in lo.winning({"QUST"}).items() if r.edid}
    build_dialogue(lo, outdir, npcs, quest_edids)


if __name__ == "__main__":
    main()
