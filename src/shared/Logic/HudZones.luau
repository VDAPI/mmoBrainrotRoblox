--!strict
-- Owner 2026-11-10 ("too much text, things covering each other, too detailed descriptions, nothing folds"): the UI
-- plan's HUD zone map as pure rectangles, so every HUD element has one place and a spec can prove that no two places
-- meet. The zones on PC (and on a tablet, a touch screen that is not a phone):
--   Z1 the character (portrait, Auto button, effects row) top left; Z2 the party rows and the NPC bark under it;
--   Z3 the target band top centre (target or dungeon boss bar, the add under the bar, the arena panel);
--   Z8 the message zone under the band (the alert, banner, toasts and prompt of Logic/TopBand);
--   Z4 the menu, minimap and "something waits" row top right; Z5 the column of panels under them;
--   Z6 the card slot of the PC corner (a tablet's touch buttons stand there); Z7 the action bar, cast line, guide bar
--   and EXP bar at the bottom; and the Roblox chat window in the lower left (an estimate: it is Roblox's own CoreGui).
-- Numbers come from today's code, through Logic/HudStack where it already holds them (never copied here); the few
-- that only client files hold are kept below with their file named. The plan's [proposed] places (the Auto popover,
-- the effects cap, the bark slot, the add frame under the boss bar, the arena panel under the target, the card slot)
-- are marked so. A phone's HUD is Logic/PhoneHud's. UI package A moved Screens/Hud onto it (the elements of ELEMENTS
-- read their places here through UI/HudSlots.Zones; the column's panels go through Logic/HudStack.place, which folds
-- and hides instead of passing the floor), package B the message band. All numbers are virtual pixels of the HUD's
-- layer (Screens, which starts under Roblox's top bar), measured from its top-left corner; w x h is that layer's size
-- (`layer`).
-- HUD R02 (owner 2026-12-15, R01/PYTANIA P2 and P6 accepted; plan docs/zespol/hud/R02-PLAN.md §0 and §5): on PC the
-- player and the target stand over the action bar ("console", Z1 moved down: the portrait over the bar's left half,
-- the target frame mirrored over its right half, the cast line between them), the top left corner is empty, the
-- party rows start at eye height on the left edge (Z2) with the bark and the chat under them, the top band holds only
-- the boss bar (with its add frame) and the arena panel, the card slot keeps the right corner. Every new size is about
-- 85% of the R01 mock-ups (owner: "smaller and more readable than the mock-ups", HUD in a fight <= 30% of a PC screen,
-- the centre free). A tablet keeps the layout before R02 (its own pass is package uklad-2).
-- Owner 2026-12-16 after testing R02 ("the portrait with my HP and energy is at the bottom, it belongs in the top left
-- corner"; changes P2): on PC the portrait (its R02 size, FRAME_PC) stands in the top left corner again with its
-- effects row under it, the target frame beside it on the right (its effects and a player's 'Actions' under it), the
-- party rows and the bark under the effects row; only the cast line stays over the action bar (`topLeft`).

local HudBar = require("./HudBar")
local HudStack = require("./HudStack")
local PhoneHud = require("./PhoneHud")
local UiScale = require("./UiScale")

local HudZones = {}

export type Rect = HudStack.Rect
export type TargetKind = "none" | "monster" | "player" | "elite"
-- "queue": the arena's queue pill, which stands in the column (HudStack.ORDER "arena"), not in the band
export type ArenaState = "none" | "match" | "return" | "queue"
export type CardKind = "betterItem" | "fight" | "bossReward" | "legend"
export type Device = "pc" | "tablet" | "phone"

-- What the HUD shows. Every field may be left out: no target, no boss bar, no party, nothing waiting.
export type State = {
	touch: boolean?, -- a tablet: touch, not a phone (PhoneHud.compact false); PC zones with the touch corner
	target: TargetKind?, -- the target frame (no boss bar)
	bossBar: boolean?, -- the dungeon boss bar (the boss itself has no target frame)
	add: boolean?, -- with the boss bar: an add or a player is the target, its frame goes under the bar
	arena: ArenaState?,
	party: number?, -- party members besides the player, 0..4
	guide: boolean?, -- the guide bar over the cast line (Hud/NavBar)
	waiting: number?, -- buttons in the "something waits" row (Hud/WaitingRow), 0..4
	column: { number }?, -- heights of the column's shown elements, top down (Logic/HudStack.place lays them out; the
	-- last one is the tracker, which grows)
	effects: number?, -- the player's own effect icons
	autoPopover: boolean?, -- the Auto popover is open
	scale: number?, -- the screen's UI scale (`layer`): Roblox sizes its chat window in real pixels; default 1
	pins: number?, -- owner 2026-12-16: the belt's pinned views (Logic/HudBar; default #HudBar.DEFAULT)
	beltFolded: boolean?, -- owner 2026-12-16: the belt folded to its chevron, ☰ and gear
}

-- The places of one HUD state by name. A missing place is not shown in that state (or has no room).
export type Zones = {
	topLeft: boolean?, -- PC (owner 2026-12-16): the target frame beside the portrait in the top left corner (Z1)
	portrait: Rect,
	auto: Rect,
	autoPopover: Rect?,
	effects: Rect,
	party: { Rect },
	bark: Rect?,
	target: Rect?,
	targetEffects: Rect?,
	targetActions: Rect?,
	bossBar: Rect?,
	addFrame: Rect?,
	arenaPanel: Rect?,
	menuBar: Rect,
	menuBar2: Rect?, -- the bar's second row (owner 2026-12-09), only while it holds a view
	minimap: Rect,
	guide: Rect?,
	waiting: Rect?,
	column: Rect?,
	stack: { [string]: Rect }?, -- the column's elements of `State.column` ("panel1".., "tracker") as HudStack placed them
	chip: Rect?, -- their '+N' chip while one is hidden
	card: Rect?,
	corner: { [string]: Rect },
	castLine: Rect,
	actionBar: Rect,
	expBar: Rect,
	chatEstimate: Rect?,
}

-- One place of `list`: its name ("party2", "corner.attack"), its zone ("Z1".."Z7", "chat") and whether it is an
-- overlay the player opens (it may cover the HUD, never the controls).
export type Named = { name: string, zone: string, rect: Rect, overlay: boolean }

local GAP = HudStack.GAP
local MARGIN = HudStack.MARGIN

-- Z1. The Auto popover (Hud/AutoGroup's panel of Lure, Auto Hunt and Auto Potion): a tablet's opens right of the Auto
-- button, top-aligned with it; PC's GAP under the effects row (owner 2026-12-16).
HudZones.AUTO_POPOVER = table.freeze({ w = 170, h = 72 })
-- [proposed] At most this many own effect icons, then a '+N' chip (Hud/EffectIcons' frame holds 8 today, more run
-- past it).
HudZones.EFFECTS_CAP = 9

-- Z2. UI/Screens/PartyFrames: WIDTH x HEIGHT, a row every HudStack.PARTY_ROW from HudStack.PARTY_TOP (a tablet; PC
-- before R02).
HudZones.PARTY_FRAME = table.freeze({ w = 260, h = 58 })
-- HUD R02 (hud.grupa P1: 393 x 90 at 1920, here ~80%): a PC party row, one every `row` from HudStack.PARTY_TOP (under
-- the portrait's effects row, owner 2026-12-16). PartyFrames draws at most this (package grupa).
HudZones.PARTY_PC = table.freeze({ w = 312, h = 72, row = 78 })
HudZones.PARTY_MAX = 4
-- Hud/BarkToast at its PC size. [proposed] GAP under the last party row: today it stands at x 16, 42 % down the
-- screen, over party rows 3 and 4.
HudZones.BARK = table.freeze({ w = 380, h = 76 })

-- Z3. Hud/TargetFrame: 420 x 92 at the top centre (Theme.Padding.Large down); its effect icons (Hud/EffectIcons at
-- size 26: 26 * 8 + 28 by 26 + 14) stand Theme.Padding.Medium in from its left and 10 under it; a player target's
-- 'Actions' button (120 x MinTouch + 8) stands right of it, Padding.Medium + 8 from its padded edge and its top
-- padding (8) down.
HudZones.TARGET = table.freeze({
	w = 420,
	h = 92,
	effectsInset = 14,
	effectsGap = 10,
	effectsW = 236,
	effectsH = 40,
	actionsW = 120,
	actionsH = 52,
	actionsGap = 8,
	actionsTop = 8,
})
-- Controllers/DungeonController: the boss bar, 720 x 112 centred. The band starts at MARGIN like the target frame
-- (the plan's 22..134, package B moves the bar there; today it stands at 16). [proposed] An add or player target goes
-- GAP under the bar (today the target frame lies under it).
-- HUD R02 (hud.cel: ~120 with the boss's cast line under the bar; 85% wide, 80% tall of 720 x 120): 612 x 96. On PC
-- the band always keeps the room of the add frame (hud.cel P5: a low 330 x 46 frame under the bar, here 280 x 38), so
-- the messages under the band never jump when an add is picked, and start where they did before R02 (172 at 1080p).
HudZones.BOSS_BAR = table.freeze({ w = 612, h = 96 })
HudZones.ADD_FRAME = table.freeze({ w = 280, h = 38 })
-- A tablet keeps the band before R02 (package uklad-2 gives it its own): 720 wide, the boss bar's room 112 tall, the
-- target frame and its effects at the top centre.
HudZones.BAND_TABLET = table.freeze({ w = 720, h = 112 })
-- Hud/ArenaPanel's match and return panels on PC and a tablet take this size (UI/HudSlots.sizeOf) and hold their rows
-- in it (tests/hudzones.spec). [proposed] 68 tall, GAP under the target's effects (they stood at 70 and 160, over the
-- target frame).
HudZones.ARENA_PANEL = table.freeze({ w = 420, h = 68 })

-- Z1 on PC: the sizes of HUD R02 (the portrait hud.postac 340 x 112 at 85%: the medallion and the wedge with the
-- bars; the target frame hud.cel, TARGET h 78 at 85%). Owner 2026-12-16 (changes R02's P2 console over the action
-- bar): the portrait at MARGIN in the top left corner, its own effects row (`effects` tall) GAP under it; the Auto
-- button in the portrait's row of discs (hud.postac P4; owner 2026-12-27, the frame without a panel; `auto` px at `autoAt` from the portrait's corner), its popover GAP under
-- the effects row; the target frame GAP right of the portrait, top-aligned with it, its effect icons (left,
-- `targetEffectsW`) and a player target's 'Actions' button (right, `actions`) GAP under it.
HudZones.FRAME_PC = table.freeze({
	portrait = table.freeze({ w = 280, h = 98 }),
	target = table.freeze({ w = 300, h = 66 }),
	effects = 34, -- the icons; their seconds hang in the gap under them
	auto = 32, -- its height; as wide as its word "AUTO" needs (owner 2026-12-27 took the turning arrow for a reset)
	autoW = 46,
	autoNoPet = 48, -- how far left it moves without a pet, so the row has no hole
	autoAt = table.freeze({ x = 174, y = 63 }),
	targetEffectsW = 196,
	actions = table.freeze({ w = 96, h = 34 }),
})

-- Z4. Hud/Minimap's frame (SIZE 220 + 44; its height is counted in HudStack.RIGHT_TOP),
-- right-aligned in the menu (Hud/init).
HudZones.MINIMAP_W = 264
-- Z7. The guide bar (Hud/NavBar), centred GAP over the cast line (owner 2026-12-29: "a mini menu at the bottom centre
-- over the skills"); narrower on a tablet, beside its touch buttons.
HudZones.GUIDE = table.freeze({ w = 400, touchW = 340, h = 44 })
HudZones.WAITING_MAX = 4

-- Z6. [proposed] The card slot of the PC corner (owner question 1 of the plan, on by default): one card at a time,
-- this wide, bottom-aligned; the height of each kind's one-line summary. Final UI review 2026-11-10: 318 (it was 330),
-- so the slot starts where the centred backpack window (1240 wide) ends on a 16:9 screen: at 330 a legendary card
-- met that window by 12 px and waited while the player looked at the new item (tests/hudzones.spec).
HudZones.CARD_W = 286 -- UI review 2: the column's width (HudStack.PANEL_PC)
-- HUD R02 (audit uklad problem 2: the card slot lay over the PvP toggle's and the mail's corner spots): the buttons of
-- the corner a PC really draws. PvP is the dot of the portrait there (UI/PvpSwitch) and the mail sits in the row under
-- the minimap (Hud/WaitingRow), so none: HudStack.fixed's PC spots only bound the column. `cornerButtons`.
HudZones.CORNER_PC = table.freeze({} :: { string })
-- Places that stand inside another place by design (HUD R02): the Auto button in the portrait's medallion (hud.postac
-- P4). Logic/HudZones' specs let exactly these pairs meet.
HudZones.INSIDE = table.freeze({ auto = "portrait" } :: { [string]: string })
HudZones.CARDS = table.freeze({ betterItem = 96, fight = 152, bossReward = 152, legend = 152 } :: { [string]: number })

-- Z7. Hud/init's action bar: SKILL_SLOTS (Data/Skills.HOTBAR_SLOTS) slots of SLOT_SIZE, then a Gap frame
-- (Theme.Padding.Large = MARGIN), Hud/PotionBar (`potions` slots `gap` apart; audit R01 mikstury P1 / walka-E: 2, health
-- and the class resource) and, on PC with a mount,
-- MountGap (Padding.Large) and the mount slot; every part `gap` apart (its UIListLayout), the bar 14 +
-- Theme.Padding.Medium over the bottom. The widest bar (with the mount) is the zone.
-- HUD R02 (package pasek, Hud/SkillBar SET_W / DIVIDER_W): on PC the skills group starts with the set switch (`set`
-- wide) and has a diamond (`divider` wide) between slots 1-5 and 6-0, each `gap` apart in the list; a tablet and a
-- phone hide that group, so only PC's width counts them (918 -> 962 at 1920). Audit R01 (sterowanie): 2 potion
-- slots (Hud/PotionBar SHOWN); HUD R02 (owner R01/PYTANIA 7) keeps room for a third flask, the Cloak of Luring.
HudZones.ACTION_BAR = table.freeze({ slots = 10, slot = 56, gap = 6, potions = 3, bottom = 28, set = 22, divider = 10 })
-- Hud/CastBar: a tablet's 360 x 26, its bottom 100 over the layer's bottom. PC (HUD R02): `pc` (85%), centred GAP over
-- the action bar (owner 2026-12-16: it stays there when the portrait and the target went to the top left).
HudZones.CAST_BAR = table.freeze({ w = 360, h = 26, bottom = 100, pc = table.freeze({ w = 300, h = 22 }) })
-- Hud/ExpBar: 10 tall, 2 over the bottom; a tablet's the full width less 2 x `inset`, PC's (HUD R02, audit uklad
-- problem 7: the one thing that touched both edges) as wide as the action bar, under it.
-- `touch`: a thinner one closer to the edge, clear of the lowest skill button (UI review 2, round 4).
HudZones.EXP_BAR = table.freeze({ inset = 4, h = 10, bottom = 6, touchH = 6, touchBottom = 1 })
-- [inferred] Roblox's chat window, which Hud/ChatDock moves to the lower left on PC: about this many real pixels
-- tall, give or take `spread`; its bottom GAP over the EXP bar (Hud/init: in Studio 2026-10-31 they touched while the
-- bar's top stood 20 over the bottom). A touch screen keeps Roblox's own top-left place, opened from the top bar.
-- UI plan package A: shortened so its top stays HudStack.CHAT_GAP screen px under the bark slot, down to
-- HudStack.CHAT_MIN_H of its height (HUD R02 czat: Hud/ChatPanel stands at the bottom of this place on PC).
HudZones.CHAT = table.freeze({ height = 250, spread = 0.2 })

-- Z8. The message zone: at most this wide, centred where the screen has room (`messageZone` cuts it short of Z1 and
-- the right column on a narrow one), from GAP under the target band down to this share of the layer's height. The
-- alert line (`alert` tall) is the one message that always shows, so the zone must hold it: hudzones.spec checks that,
-- and its THIN list names today's tablet states where the zone is shorter.
HudZones.MESSAGE = table.freeze({ width = 980, bottom = HudStack.MESSAGE_BOTTOM, alert = 44 })

-- The thumbstick zone of a touch screen as shares of the layer (left, top, width, height): the model of Roblox's
-- dynamic thumbstick [inferred]. Logic/PhoneHud holds it (its stack ends over it); UI/HudAnchors points the tutorial's
-- move step at it (`thumb`).
HudZones.THUMB = PhoneHud.THUMB

-- Hud/DeathScreen's content: `share` of the layer's width, at most `w` wide, `h` tall, centred in the HUD's layer and
-- scaled down to fit a short one (`edge` from its top and bottom, never under `least`; a phone's layer is ~436 high).
-- Final UI review 2026-11-10: the message band treats it as a modal dialog (UI/HudCover.SetDeath): a message that
-- would meet it waits until the screen closes (its alert line, toasts and a phone's M line stood on its title and
-- countdown).
-- HUD R02 (hud.smierc: 468 x ~600, here 85%): 396 x 510. 2026-12-15 pvp_list_gonczy (audit pvp_strefy P7): `card` =
-- the "Defeated by a player" card with its gap, added to the height only after a PvP death (the content grows and
-- scales as one).
HudZones.DEATH = table.freeze({ w = 396, h = 510, share = 0.92, edge = 8, least = 0.5, card = 132 })
-- HUD R02 uklad-2 (WPISY smierc, audit hud.smierc problem 7: the tower scaled down to 0.5 put its buttons under 44 pt):
-- a phone's death card in two columns, `w` x `h` centred in the layer (85% of the mock-up's 764 pt), the lantern and the
-- title in the left `split` of it, the choice plate (64-px tiles) in the rest, `gap` between them; scaled to fit a
-- short layer `edge` from its top and bottom, never under `least` (64-px tiles stay >= 44 pt).
HudZones.DEATH_PHONE = table.freeze({ w = 720, h = 360, split = 0.45, gap = 16, edge = 8, least = 0.8 })

-- The elements of src/client/UI/Screens/Hud that package A moves onto a HudZones place, by their Name: the place and
-- the file under Screens/Hud that builds them (a Name can repeat in another file: the bark's NPC portrait). Only A's
-- files: the NPC bark (Hud/BarkToast) is package B's, which reads barkSlot there; the party rows
-- (UI/Screens/PartyFrames) and the boss bar (DungeonController) live outside Screens/Hud. The menu's root holds the
-- minimap and the waiting row in its list; the target frame stands at addFrame under the boss bar.
export type Element = { place: string, file: string }
local elements: { [string]: Element } = {
	Portrait = { place = "portrait", file = "Portrait" },
	AutoButton = { place = "auto", file = "AutoGroup" },
	AutoPanel = { place = "autoPopover", file = "AutoGroup" },
	EffectsRow = { place = "effects", file = "EffectsRow" },
	TargetFrame = { place = "target", file = "TargetFrame" },
	PlayerMenu = { place = "targetActions", file = "TargetFrame" },
	ArenaMatch = { place = "arenaPanel", file = "ArenaPanel" },
	-- ArenaReturn: gone (audit arena_mecz 2026-12-15: the "Match over" card, Hud/ArenaResult, took its place)
	Menu = { place = "menuBar", file = "MenuBelt" },
	CastBar = { place = "castLine", file = "CastBar" },
	PoolLabel = { place = "castLine", file = "PoolLabel" },
	ActionBar = { place = "actionBar", file = "init" },
	Exp = { place = "expBar", file = "ExpBar" },
	StackChip = { place = "chip", file = "StackChip" },
}
for _, element in elements do
	table.freeze(element)
end
HudZones.ELEMENTS = table.freeze(elements)

local function box(left: number, top: number, w: number, h: number): Rect
	return { left = left, top = top, right = left + w, bottom = top + h }
end

local function centred(cx: number, top: number, w: number, h: number): Rect
	return box(cx - w / 2, top, w, h)
end

-- The HUD layer of a real w x h screen with Roblox's top bar `topBar` real pixels tall: its size and the UI scale
-- (Logic/UiScale; a phone's area is PhoneHud.area).
function HudZones.layer(w: number, h: number, touch: boolean, topBar: number): (number, number, number)
	local lw, lh = UiScale.hud(w, h, touch, topBar)
	return lw, lh, UiScale.factor(w, h, touch)
end

-- Which HUD a touch flag and layer height get: "pc", "tablet" or "phone" (Logic/PhoneHud's).
function HudZones.device(touch: boolean, h: number): Device
	if PhoneHud.compact(touch, h) then
		return "phone"
	end
	return if touch then "tablet" else "pc"
end

local function others(state: State): number
	return math.clamp(state.party or 0, 0, HudZones.PARTY_MAX)
end

-- Party row `i` (1-based).
local function partyRow(i: number, touch: boolean?): Rect
	if not touch then
		local p = HudZones.PARTY_PC
		return box(MARGIN, HudStack.PARTY_TOP + (i - 1) * p.row, p.w, p.h)
	end
	return box(
		MARGIN,
		HudStack.PARTY_TOP + (i - 1) * HudStack.PARTY_ROW,
		HudZones.PARTY_FRAME.w,
		HudZones.PARTY_FRAME.h
	)
end

-- The right edge of what stands on the left under the top: a tablet's Z1 (the Auto button's; the effects row ends
-- there too), PC's Z2 (the party rows and the bark; the portrait and the target frame end over the message zone).
local function zoneOneRight(touch: boolean?): number
	if not touch then
		return MARGIN + math.max(HudZones.PARTY_PC.w, HudZones.BARK.w)
	end
	return HudStack.EXTRAS.x + HudStack.EXTRAS.w
end

-- The band's width: the boss bar's on PC (HUD R02), the band before R02 on a tablet.
local function bandWidth(touch: boolean?): number
	return if touch then HudZones.BAND_TABLET.w else HudZones.BOSS_BAR.w
end

local function minimapRect(w: number): Rect
	local top = MARGIN + HudStack.ICON + GAP
	return {
		left = w - MARGIN - HudZones.MINIMAP_W,
		top = top,
		right = w - MARGIN,
		bottom = HudStack.RIGHT_TOP - GAP,
	}
end

-- The parts of the target band, top down: the target frame or the boss bar (with the add's frame under it), the
-- frame's effects, the arena panel. The band keeps the effects' room whether or not a frame shows, so the messages
-- under it never jump.
type Band = {
	rect: Rect,
	target: Rect?,
	effects: Rect?,
	actions: Rect?,
	boss: Rect?,
	add: Rect?,
	arena: Rect?,
}

-- PC's band (HUD R02): only the boss bar with the add's low frame under it, or the arena panel; its bottom keeps the
-- room of the bar and the add frame in every state, so the messages under it never jump. Its width is the boss bar's
-- while one shows, else the arena panel's (owner 2026-12-16: the target frame beside the portrait stands top left, and
-- on a 1707-wide layer (1024 x 600 at the 0.6 floor) the boss bar's width would reach it; the boss bar hides it).
local function pcBand(w: number, state: State): Band
	local cx = w / 2
	local out: Band = { rect = box(0, 0, 0, 0) }
	local bottom = MARGIN + HudZones.BOSS_BAR.h + GAP + HudZones.ADD_FRAME.h
	if state.bossBar then
		local boss = centred(cx, MARGIN, HudZones.BOSS_BAR.w, HudZones.BOSS_BAR.h)
		out.boss = boss
		if state.add then
			out.add = centred(cx, boss.bottom + GAP, HudZones.ADD_FRAME.w, HudZones.ADD_FRAME.h)
		end
	elseif state.arena == "match" or state.arena == "return" then
		local arena = centred(cx, MARGIN, HudZones.ARENA_PANEL.w, HudZones.ARENA_PANEL.h)
		out.arena = arena
		bottom = math.max(bottom, arena.bottom)
	end
	local half = (if state.bossBar then HudZones.BOSS_BAR.w else HudZones.ARENA_PANEL.w) / 2
	out.rect = { left = cx - half, top = MARGIN, right = cx + half, bottom = bottom }
	return out
end

local function band(w: number, state: State): Band
	if not state.touch then
		return pcBand(w, state)
	end
	local t = HudZones.TARGET
	local cx = w / 2
	local room = HudZones.BAND_TABLET
	local out: Band = { rect = box(0, 0, 0, 0) }
	local frame: Rect
	local shown: boolean
	if state.bossBar then
		out.boss = centred(cx, MARGIN, HudZones.BOSS_BAR.w, HudZones.BOSS_BAR.h)
		frame = centred(cx, MARGIN + room.h + GAP, t.w, t.h)
		shown = state.add == true
	else
		frame = centred(cx, MARGIN, t.w, t.h)
		shown = (state.target or "none") ~= "none"
	end
	local effects = box(frame.left + t.effectsInset, frame.bottom + t.effectsGap, t.effectsW, t.effectsH)
	if shown then
		if state.bossBar then
			out.add = frame
		else
			out.target = frame
		end
		out.effects = effects
		if state.target == "player" then
			out.actions = box(frame.right + t.actionsGap, frame.top + t.actionsTop, t.actionsW, t.actionsH)
		end
	end
	local bottom = effects.bottom
	if state.arena == "match" or state.arena == "return" then
		local arena = centred(cx, bottom + GAP, HudZones.ARENA_PANEL.w, HudZones.ARENA_PANEL.h)
		out.arena = arena
		bottom = arena.bottom
	end
	out.rect = { left = cx - room.w / 2, top = MARGIN, right = cx + room.w / 2, bottom = bottom }
	return out
end

-- Z4: the room of the HUD bar over the minimap on a layer `w` wide (PC and a tablet; owner 2026-12-07, Logic/HudBar):
-- from GAP right of the target band (as wide as the boss bar whether or not one shows, so the bar never jumps and
-- never meets the boss bar, the target frame or its 'Actions' button) to the right MARGIN. The minimap stands under
-- the bar, so it only bounds the bar from below.
-- `touch`: a tablet (its band is wider, HUD R02 keeps it).
function HudZones.menuSpace(w: number, touch: boolean?): number
	return math.max(0, (w - MARGIN) - (w / 2 + bandWidth(touch) / 2 + GAP))
end

-- Z4: the room of the HUD bar's second row (owner 2026-12-09, Logic/HudBar.rows): under the first row, level with the
-- minimap's top, from GAP right of the target band to GAP left of the minimap.
function HudZones.menuSpace2(w: number, touch: boolean?): number
	return math.max(0, (minimapRect(w).left - GAP) - (w / 2 + bandWidth(touch) / 2 + GAP))
end

-- Z4 (owner 2026-12-16, Hud/MenuBelt): the belt's metrics: its icons, their gap, the plate's padding round them and
-- the fold chevron's width. The fixed cells, right to left: the gear, the ☰ and the chevron, which also parts them from
-- the pins (it took the separator's place, so a 1366-wide screen keeps the four default pins in one row).
HudZones.BELT = table.freeze({ icon = 48, gap = 4, pad = 8, fold = 14 })

local function beltFixed(): number
	local b = HudZones.BELT
	return b.fold + 2 * b.icon + 2 * b.gap
end

-- Z4 (owner 2026-12-16): how many pinned views the belt's rows hold on a layer `w` wide: the first row (over the
-- minimap, its padding and fixed cells kept out) and the second (left of the minimap, under the
-- first: HudZones.menuSpace2, so it never meets the minimap or the target band), BELT_MAX in all (Logic/HudBar).
-- `pins`: how many are pinned (nil: as many as fit); a folded belt holds none.
function HudZones.beltRows(w: number, touch: boolean?, pins: number?, folded: boolean?): (number, number)
	if folded then
		return 0, 0
	end
	local b = HudZones.BELT
	local room = HudZones.menuSpace(w, touch) - 2 * b.pad - beltFixed()
	local want = math.min(pins or HudBar.BELT_MAX, HudBar.BELT_MAX)
	local n1 = math.min(HudBar.slots(room - b.gap, b.icon, b.gap), want)
	local n2 = math.min(HudBar.slots(HudZones.menuSpace2(w, touch), b.icon, b.gap), want - n1)
	return math.max(0, n1), math.max(0, n2)
end

-- Z4 (owner 2026-12-16): the belt's width with `n` pins in its first row (the plate's padding counted).
function HudZones.beltWidth(n: number): number
	local b = HudZones.BELT
	local w = 2 * b.pad + beltFixed()
	if n > 0 then
		w += n * (b.icon + b.gap)
	end
	return w
end

-- Z3: the target band of a layer `w` wide: as wide as the boss bar, from MARGIN down to the lowest of its parts.
function HudZones.targetBand(w: number, state: State): Rect
	return band(w, state).rect
end

-- Z8: the message zone, GAP under the target band, MESSAGE.width wide where the screen has room and never closer than
-- GAP to Z1 / Z2 on the left or the minimap and the column on the right. Its bottom never rises above its top, so
-- where the band ends at 0.4 h or lower, less GAP (a short tablet with the boss bar), the zone is empty.
function HudZones.messageZone(w: number, h: number, state: State): Rect
	local top = band(w, state).rect.bottom + GAP
	local right = minimapRect(w).left
	if not state.touch then
		right = math.min(right, w - MARGIN - math.max(HudStack.TRACKER, HudStack.PANEL_PC))
	end
	local half = HudZones.MESSAGE.width / 2
	return {
		left = math.max(w / 2 - half, zoneOneRight(state.touch) + GAP),
		top = top,
		right = math.min(w / 2 + half, right - GAP),
		bottom = math.max(top, h * HudZones.MESSAGE.bottom),
	}
end

-- Z6: the card slot of a w x h PC layer, or the place of a card of `kind` in it (bottom-aligned): from the column's
-- floor + GAP (the corner's top, HudStack.cornerTop) down to the mail spot's bottom, CARD_W wide at MARGIN from the
-- right edge. PC only: a tablet's touch buttons stand in that corner, its cards go into the message zone (package B).
function HudZones.cardSlot(w: number, h: number, kind: CardKind?): Rect
	local right = w - MARGIN
	local bottom = h - HudStack.MAIL.bottom
	local top = if kind then bottom - HudZones.CARDS[kind] else HudStack.cornerTop(false, w, h)
	return { left = right - HudZones.CARD_W, top = top, right = right, bottom = bottom }
end

-- Z2: the NPC bark's slot GAP under the last party row (at the first row's place with no party). PC only: a tablet's
-- column of panels stands there (the bark gives way to it, the plan's yield ladder), so nil.
function HudZones.barkSlot(state: State): Rect?
	if state.touch then
		return nil
	end
	local n = others(state)
	local top = if n > 0 then partyRow(n, false).bottom + GAP else HudStack.PARTY_TOP
	return box(MARGIN, top, HudZones.BARK.w, HudZones.BARK.h)
end

-- The death screen's content height (unscaled), with the "Defeated by a player" card or without.
function HudZones.deathHeight(card: boolean?): number
	local d = HudZones.DEATH
	return d.h + (if card then d.card else 0)
end

-- The death screen's scale on a HUD layer `h` high (its UIScale).
function HudZones.deathScale(h: number, card: boolean?): number
	local d = HudZones.DEATH
	return math.clamp((h - 2 * d.edge) / HudZones.deathHeight(card), d.least, 1)
end

-- The death screen's content on a w x h HUD layer (PC, tablet or phone).
function HudZones.death(w: number, h: number, card: boolean?): Rect
	local d = HudZones.DEATH
	local k = HudZones.deathScale(h, card)
	local cw, ch = math.min(w * d.share, d.w) * k, HudZones.deathHeight(card) * k
	return centred(w / 2, (h - ch) / 2, cw, ch)
end

-- A phone's death card on a w x h HUD layer: the card, its left column (lantern, title, killer line) and its right one
-- (the reviver strip, the choice tiles, "Rise now"), and its UIScale.
function HudZones.deathPhone(w: number, h: number): (Rect, Rect, Rect, number)
	local d = HudZones.DEATH_PHONE
	local k = math.clamp(math.min((h - 2 * d.edge) / d.h, (w - 2 * d.edge) / d.w), d.least, 1)
	local cw, ch = d.w * k, d.h * k
	local card = centred(w / 2, (h - ch) / 2, cw, ch)
	local lw = cw * d.split
	local left = box(card.left, card.top, lw, ch)
	local right = box(card.left + lw + d.gap * k, card.top, cw - lw - d.gap * k, ch)
	return card, left, right, k
end

-- The thumbstick zone of a touch layer w x h (nothing persistent belongs there).
function HudZones.thumb(w: number, h: number): Rect
	local t = HudZones.THUMB
	return { left = w * t.x, top = h * t.y, right = w * (t.x + t.w), bottom = h * (t.y + t.h) }
end

-- The action bar's width: the skill slots, the potions and, on PC, the set switch, the divider and the mount.
function HudZones.actionBarWidth(touch: boolean): number
	local b = HudZones.ACTION_BAR
	local skills = b.slots * b.slot + (b.slots - 1) * b.gap
	local potions = b.potions * b.slot + (b.potions - 1) * b.gap
	local width = skills + b.gap + MARGIN + b.gap + potions
	if not touch then
		width += b.set + b.gap + b.divider + b.gap
		width += b.gap + MARGIN + b.gap + b.slot
	end
	return width
end

local function actionBar(w: number, h: number, touch: boolean): Rect
	local b = HudZones.ACTION_BAR
	return centred(w / 2, h - b.bottom - b.slot, HudZones.actionBarWidth(touch), b.slot)
end

local function expBar(w: number, h: number, touch: boolean?): Rect
	local e = HudZones.EXP_BAR
	if not touch then
		local bar = actionBar(w, h, false)
		return { left = bar.left, top = h - e.bottom - e.h, right = bar.right, bottom = h - e.bottom }
	end
	local bottom = h - e.touchBottom
	return { left = e.inset, top = bottom - e.touchH, right = w - e.inset, bottom = bottom }
end

-- PC's top left corner (owner 2026-12-16, HudZones.FRAME_PC) on a w x h layer: the portrait at MARGIN, the Auto
-- button in its medallion, its effects row and the Auto popover under it; the target frame GAP right of the portrait,
-- its effects (left) and 'Actions' (right) under it; the cast line centred GAP over the action bar.
type Corner = {
	portrait: Rect,
	auto: Rect,
	effects: Rect,
	popover: Rect,
	cast: Rect,
	target: Rect,
	targetEffects: Rect,
	actions: Rect,
}

-- Owner 2026-12-16 after testing R02 ("the interface seems very small; the portrait with my HP, energy and nick seems
-- very small"): PC draws the portrait, its effects row, the Auto button and the target frame up to FRAME_BOOST times
-- their FRAME_PC size (Hud/Portrait, Hud/EffectsRow, Hud/TargetFrame through a UIScale, so text and bars grow too):
-- as large as the room between the corner and the target band's widest part (the arena panel) allows, never under 1.
-- 1.18 on every 16:9 PC screen (they lay out 1920 wide), ~1.0 on the narrowest (1024 x 600 at the 0.6 floor).
HudZones.FRAME_BOOST = 1.18

-- The scale of PC's top left corner on a layer `w` wide (1 on a touch screen: a tablet and a phone keep theirs).
function HudZones.frameScale(w: number, touch: boolean?): number
	if touch then
		return 1
	end
	local c = HudZones.FRAME_PC
	local room = w / 2 - HudZones.ARENA_PANEL.w / 2 - GAP - MARGIN - GAP
	return math.clamp(room / (c.portrait.w + c.target.w), 1, HudZones.FRAME_BOOST)
end

local function topLeft(w: number, h: number): Corner
	local c = HudZones.FRAME_PC
	local k = HudZones.frameScale(w, false)
	local portrait = box(MARGIN, MARGIN, c.portrait.w * k, c.portrait.h * k)
	local effects = box(portrait.left, portrait.bottom + GAP, c.portrait.w * k, c.effects * k)
	local target = box(portrait.right + GAP, portrait.top, c.target.w * k, c.target.h * k)
	local targetEffects = box(target.left, target.bottom + GAP, c.targetEffectsW * k, c.effects * k)
	local cast = HudZones.CAST_BAR.pc
	local bar = actionBar(w, h, false)
	return {
		portrait = portrait,
		auto = box(portrait.left + c.autoAt.x * k, portrait.top + c.autoAt.y * k, c.autoW * k, c.auto * k),
		effects = effects,
		popover = box(portrait.left, effects.bottom + GAP, HudZones.AUTO_POPOVER.w, HudZones.AUTO_POPOVER.h),
		cast = centred(w / 2, bar.top - GAP - cast.h, cast.w, cast.h),
		target = target,
		targetEffects = targetEffects,
		actions = box(target.right - c.actions.w * k, targetEffects.top, c.actions.w * k, c.actions.h * k),
	}
end

-- The estimated chat window on a w x h PC layer at UI scale `scale`, its height grown by `grow` (-0.2 .. 0.2 covers
-- the estimate's spread): from MARGIN to HudStack.CHAT_GAP screen pixels left of the action bar, its top
-- HudStack.CHAT_GAP screen pixels under the bark slot of `state` (Hud/ChatPanel stands at its bottom).
function HudZones.chat(w: number, h: number, scale: number, grow: number?, state: State?): Rect
	local bottom = expBar(w, h, false).top - GAP
	local height = HudZones.CHAT.height * (1 + (grow or 0)) / scale
	local slot = HudZones.barkSlot(state or {})
	if slot then
		local room = bottom - slot.bottom - HudStack.CHAT_GAP / scale
		height = math.min(height, math.max(room, height * HudStack.CHAT_MIN_H))
	end
	return {
		left = MARGIN,
		top = bottom - height,
		right = actionBar(w, h, false).left - HudStack.CHAT_GAP / scale,
		bottom = bottom,
	}
end

-- The column's elements of `heights` (top down; the last one the tracker, which grows) placed by HudStack in the column
-- of a w x h layer: by name ("panel1".., "tracker"), with the '+N' chip while one is hidden.
function HudZones.stack(w: number, h: number, state: State, heights: { number }): ({ [string]: Rect }, Rect?)
	local touch = state.touch == true
	local n = others(state)
	local waiting = math.clamp(state.waiting or 0, 0, HudZones.WAITING_MAX)
	local panel = if touch then HudStack.PANEL_TOUCH else HudStack.PANEL_PC
	local line = if touch then HudStack.LINE_TOUCH else HudStack.LINE_PC
	local boxes: { [string]: HudStack.Box } = {}
	local names: { [string]: string } = {}
	local ids = { "arena", "worldBoss", "worldEvent", "bloodMoon", "tourney" }
	for i, height in heights do
		if i == #heights then
			boxes.questTracker = { shown = true, w = HudStack.TRACKER, h = height, line = HudStack.TRACKER_LEAST }
			names.questTracker = "tracker"
		elseif ids[i] then
			boxes[ids[i]] = { shown = true, w = panel, h = height, line = math.min(line, height) }
			names[ids[i]] = `panel{i}`
		end
	end
	local placed = HudStack.arrange(touch, false, w, h, n, boxes, nil, waiting > 0, nil, band(w, state).rect.bottom)
	local out: { [string]: Rect } = {}
	for id, rect in placed.rects do
		out[names[id]] = rect
	end
	return out, placed.chip
end

-- The guide bar over the cast line `cast`, while the guide leads somewhere; on a tablet it moves left of the touch
-- corner's buttons that reach as far down.
local function guideBar(w: number, h: number, cast: Rect, state: State): Rect?
	local g = HudZones.GUIDE
	if not state.guide then
		return nil
	end
	local width = if state.touch then g.touchW else g.w
	local top = cast.top - GAP - g.h
	local right = w / 2 + width / 2
	if state.touch then
		for _, r in HudStack.fixed(true, w, h) do
			if r.top < top + g.h + GAP and r.bottom > top - GAP then
				right = math.min(right, r.left - GAP)
			end
		end
	end
	return box(right - width, top, width, g.h)
end

-- Every place of `state` on a w x h layer (PC, or a tablet with `state.touch`).
function HudZones.pc(w: number, h: number, state: State): Zones
	local touch = state.touch == true
	local n = others(state)
	local waiting = math.clamp(state.waiting or 0, 0, HudZones.WAITING_MAX)
	local e = HudStack.EXTRAS
	local auto = box(e.x, e.y, e.w, e.h)
	local parts = band(w, state)

	local party: { Rect } = {}
	for i = 1, n do
		table.insert(party, partyRow(i, touch))
	end

	-- owner 2026-12-07: the pinned views (Logic/HudBar) as the belt fits them in its room; 2026-12-09: what passes the
	-- first row stands in the second, left of the minimap; 2026-12-16: the player's own count of pins (default
	-- DEFAULT), the ☰, the gear and the fold chevron in fixed cells, nothing but those while folded
	local n1, n2 = HudZones.beltRows(w, touch, state.pins or #HudBar.DEFAULT, state.beltFolded)
	local menuW = HudZones.beltWidth(n1)
	local menu2W = HudBar.width(n2, HudZones.BELT.icon, HudZones.BELT.gap)
	local minimap = minimapRect(w)
	local waitingRect: Rect? = nil
	if waiting > 0 then
		local width = waiting * HudStack.WAITING + (waiting - 1) * GAP
		waitingRect = box(w - MARGIN - width, HudStack.RIGHT_TOP, width, HudStack.WAITING)
	end

	-- Z5: the column's whole lane, as wide as its widest element (the tracker), from its top down to its floor
	local col = HudStack.column(touch, false, w, h, n, waiting > 0, nil, parts.rect.bottom)
	local laneW = math.max(HudStack.TRACKER, if touch then HudStack.PANEL_TOUCH else HudStack.PANEL_PC)
	local laneLeft = if col.right then col.x - laneW else col.x
	local column = if col.floor > col.top
		then { left = laneLeft, top = col.top, right = laneLeft + laneW, bottom = col.floor }
		else nil

	local stack: { [string]: Rect }? = nil
	local chip: Rect? = nil
	if state.column and #state.column > 0 then
		stack, chip = HudZones.stack(w, h, state, state.column)
	end

	local zones: Zones
	if not touch then
		-- owner 2026-12-16: the portrait and the target frame top left; the target frame there while one is picked
		-- and no boss bar holds it (a boss bar's add or player target stands in the band's add frame)
		local c = topLeft(w, h)
		local kind = state.target or "none"
		local shown = kind ~= "none" and not state.bossBar
		zones = {
			topLeft = true,
			portrait = c.portrait,
			auto = c.auto,
			autoPopover = if state.autoPopover then c.popover else nil,
			effects = c.effects,
			party = party,
			bark = HudZones.barkSlot(state),
			target = if shown then c.target else nil,
			targetEffects = if shown then c.targetEffects else nil,
			targetActions = if shown and kind == "player" then c.actions else nil,
			bossBar = parts.boss,
			addFrame = parts.add,
			arenaPanel = parts.arena,
			menuBar = box(w - MARGIN - menuW, MARGIN, menuW, HudStack.ICON),
			menuBar2 = if menu2W > 0 then box(minimap.left - GAP - menu2W, minimap.top, menu2W, HudStack.ICON) else nil,
			minimap = minimap,
			guide = guideBar(w, h, c.cast, state),
			waiting = waitingRect,
			column = column,
			stack = stack,
			chip = chip,
			card = HudZones.cardSlot(w, h, nil),
			corner = {},
			castLine = c.cast,
			actionBar = actionBar(w, h, false),
			expBar = expBar(w, h, false),
			chatEstimate = HudZones.chat(w, h, state.scale or 1, nil, state),
		}
		return zones
	end
	local portrait = HudStack.PORTRAIT
	local effectsTop = MARGIN + portrait.h + GAP
	local line = HudZones.CAST_BAR
	local cast = centred(w / 2, h - line.bottom - line.h, line.w, line.h)
	return {
		portrait = box(MARGIN, MARGIN, portrait.w, portrait.h),
		auto = auto,
		autoPopover = if state.autoPopover
			then box(auto.right + GAP, auto.top, HudZones.AUTO_POPOVER.w, HudZones.AUTO_POPOVER.h)
			else nil,
		effects = {
			left = MARGIN,
			top = effectsTop,
			right = zoneOneRight(true),
			bottom = effectsTop + HudStack.EFFECTS,
		},
		party = party,
		bark = HudZones.barkSlot(state),
		target = parts.target,
		targetEffects = parts.effects,
		targetActions = parts.actions,
		bossBar = parts.boss,
		addFrame = parts.add,
		arenaPanel = parts.arena,
		menuBar = box(w - MARGIN - menuW, MARGIN, menuW, HudStack.ICON),
		menuBar2 = if menu2W > 0 then box(minimap.left - GAP - menu2W, minimap.top, menu2W, HudStack.ICON) else nil,
		minimap = minimap,
		guide = guideBar(w, h, cast, state),
		waiting = waitingRect,
		column = column,
		stack = stack,
		chip = chip,
		card = if touch then nil else HudZones.cardSlot(w, h, nil),
		corner = if touch then HudStack.fixed(true, w, h) else {},
		castLine = cast,
		actionBar = actionBar(w, h, touch),
		expBar = expBar(w, h, true),
		chatEstimate = if touch then nil else HudZones.chat(w, h, state.scale or 1, nil, state),
	}
end

-- The zone of each place of `Zones` (party rows and corner buttons by their prefix).
local ZONE = table.freeze({
	portrait = "Z1",
	auto = "Z1",
	autoPopover = "Z1",
	effects = "Z1",
	bark = "Z2",
	target = "Z3",
	targetEffects = "Z3",
	targetActions = "Z3",
	bossBar = "Z3",
	addFrame = "Z3",
	arenaPanel = "Z3",
	menuBar = "Z4",
	menuBar2 = "Z4",
	minimap = "Z4",
	guide = "Z7",
	waiting = "Z4",
	column = "Z5",
	chip = "Z5",
	card = "Z6",
	castLine = "Z7",
	actionBar = "Z7",
	expBar = "Z7",
	chatEstimate = "chat",
} :: { [string]: string })
-- The order of `list` (stable, for readable spec messages).
local ORDER = table.freeze({
	"portrait",
	"auto",
	"autoPopover",
	"effects",
	"bark",
	"target",
	"targetEffects",
	"targetActions",
	"bossBar",
	"addFrame",
	"arenaPanel",
	"menuBar",
	"minimap",
	"guide",
	"waiting",
	"column",
	"chip",
	"card",
	"castLine",
	"actionBar",
	"expBar",
	"chatEstimate",
})
-- The target band's places that PC's top left corner holds (owner 2026-12-16).
local CORNER_TARGET =
	table.freeze({ target = true, targetEffects = true, targetActions = true } :: { [string]: boolean })
-- The overlays the player opens.
HudZones.OVERLAYS = table.freeze({ autoPopover = true } :: { [string]: boolean })

-- Every place of `zones` as one list: the named places in a fixed order, then the party rows ("party1"..) and the
-- corner's buttons ("corner.attack"..., sorted).
function HudZones.list(zones: Zones): { Named }
	local out: { Named } = {}
	local byName = zones :: any
	for _, name in ORDER do
		local rect: Rect? = byName[name]
		if rect then
			-- PC: the target frame, its effects and 'Actions' stand beside the portrait (Z1), not in the band
			local zone = if zones.topLeft and CORNER_TARGET[name] then "Z1" else ZONE[name]
			table.insert(out, { name = name, zone = zone, rect = rect, overlay = HudZones.OVERLAYS[name] == true })
		end
	end
	for i, rect in zones.party do
		table.insert(out, { name = `party{i}`, zone = "Z2", rect = rect, overlay = false })
	end
	local stack = zones.stack
	if stack then
		local placed: { string } = {}
		for name in stack do
			table.insert(placed, name)
		end
		table.sort(placed)
		for _, name in placed do
			table.insert(out, { name = `stack.{name}`, zone = "Z5", rect = stack[name], overlay = false })
		end
	end
	local corner: { string } = {}
	for name in zones.corner do
		table.insert(corner, name)
	end
	table.sort(corner)
	for _, name in corner do
		table.insert(out, { name = `corner.{name}`, zone = "Z6", rect = zones.corner[name], overlay = false })
	end
	return out
end

return HudZones
