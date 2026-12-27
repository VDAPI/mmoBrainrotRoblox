--!strict
-- Owner 2026-11-10 ("too much text, things covering each other, too detailed descriptions, nothing folds"): the UI
-- plan's HUD zone map (Logic/HudZones) on the plan's PC screens and tablets, with Roblox's top bar 0, 36 and 58 px
-- tall: every place lies inside the HUD layer, no two persistent places meet, and the message zone starts GAP under
-- the target band in every named state and holds the alert line. UI package A owns this spec after package F (owner
-- 2026-11-10, the plan's L1-L3, L6 and L11): the busy states fill the column (Logic/HudStack.place folds and hides
-- instead of passing the floor), 2,000 fixed-seed states per PC screen join the named ones, the chat estimate follows
-- the state (Hud/ChatDock shortens Roblox's window under the bark slot), every element of HudZones.ELEMENTS reads its
-- place, and the PC screens meet nothing at all. The tablets keep KNOWN and THIN: see there.

local fs = require("@lune/fs")

local HudBar = require("../src/shared/Logic/HudBar")
local HudStack = require("../src/shared/Logic/HudStack")
local HudZones = require("../src/shared/Logic/HudZones")
local Locale = require("../src/shared/Util/Locale")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local TextScan = require("./TextScan")
local WindowFrame = require("../src/shared/Logic/WindowFrame")

type Rect = HudZones.Rect
type State = HudZones.State
type Named = HudZones.Named

-- Real screens: the plan's three PC screens, then hudlayout.spec's virtual set as the real screens that give it (1920
-- x 1200, a 2560 x 1080 ultrawide, 1280 x 1024, 1024 x 768 and 1024 x 600 at the 0.6 floor, a short 1280 x 600
-- window); tablets: hudlayout.spec's TABLET list as real screens (1280 x 720, 1280 x 800, an iPad 1024 x 768 and a
-- 1024 x 600 tablet at the touch floor, an iPad Pro 1366 x 1024). The HUD layer always comes from Logic/UiScale.
local PC = {
	{ 1920, 1080 },
	{ 1366, 768 },
	{ 1280, 720 },
	{ 1920, 1200 },
	{ 2560, 1080 },
	{ 1280, 1024 },
	{ 1024, 768 },
	{ 1024, 600 },
	{ 1280, 600 },
}
local TABLET = { { 1280, 720 }, { 1280, 800 }, { 1024, 768 }, { 1024, 600 }, { 1366, 1024 } }
local BARS = { 0, 36, 58 }

type Screen = { name: string, device: string, touch: boolean, w: number, h: number, scale: number }

local function screens(): { Screen }
	local out: { Screen } = {}
	for _, set in { { touch = false, sizes = PC }, { touch = true, sizes = TABLET } } do
		for _, size in set.sizes do
			for _, bar in BARS do
				local w, h, k = HudZones.layer(size[1], size[2], set.touch, bar)
				local device = if set.touch then "tablet" else "pc"
				table.insert(out, {
					name = `{device} {size[1]}x{size[2]} bar {bar}`,
					device = device,
					touch = set.touch,
					w = w,
					h = h,
					scale = k,
				})
			end
		end
	end
	return out
end

-- The plan's named states, each quiet and busy (4 party members, the guide bar, 4 waiting buttons, 15 effects, the
-- Auto popover open).
local NAMED: { { name: string, state: State } } = {
	{ name = "no target", state = { target = "none" } },
	{ name = "monster target", state = { target = "monster" } },
	{ name = "arena panel", state = { target = "player", arena = "match" } },
	{ name = "dungeon boss bar with an add", state = { bossBar = true, add = true, target = "monster" } },
}

-- Every named state, quiet and busy; `base` is the name in NAMED.
local function states(): { { name: string, base: string, state: State } }
	local out = {}
	for _, named in NAMED do
		table.insert(out, { name = named.name, base = named.name, state = named.state })
		local busy = table.clone(named.state)
		busy.party = 4
		busy.guide = true
		busy.waiting = 4
		busy.effects = 15
		busy.autoPopover = true
		-- owner 2026-12-16: a full belt (both rows) never meets anything
		busy.pins = HudBar.BELT_MAX
		-- every event panel and a long tracker: more than any column holds
		busy.column = { 160, 140, 120, 180, 200, 420 }
		table.insert(out, { name = `{named.name}, busy`, base = named.name, state = busy })
	end
	return out
end

-- The plan's fixed-seed samples: `n` states over every field of HudZones.State (Park-Miller, so every run sees the
-- same states): column items 0-7 of 32-420, effects 0-15. An arena match is its own place: no dungeon boss there.
local function seeded(n: number, seed: number): { State }
	local x = seed
	local function roll(count: number): number
		x = (x * 16807) % 2147483647
		return x % count
	end
	local targets: { HudZones.TargetKind } = { "none", "monster", "player", "elite" }
	local arenas: { HudZones.ArenaState } = { "none", "match", "return", "queue" }
	local out: { State } = {}
	for _ = 1, n do
		local column: { number } = {}
		for _ = 1, roll(8) do
			table.insert(column, 32 + roll(389))
		end
		local arena = arenas[1 + roll(4)]
		local boss = roll(4) == 0 and (arena == "none" or arena == "queue")
		table.insert(out, {
			target = targets[1 + roll(4)],
			bossBar = boss,
			add = boss and roll(2) == 0,
			arena = arena,
			party = roll(5),
			guide = roll(2) == 0,
			waiting = roll(5),
			column = column,
			effects = roll(16),
			autoPopover = roll(2) == 0,
		})
	end
	return out
end

local function show(r: Rect): string
	return string.format("(%.1f, %.1f)-(%.1f, %.1f)", r.left, r.top, r.right, r.bottom)
end

local function inside(r: Rect, outer: Rect): boolean
	local e = 1e-6
	return r.left >= outer.left - e
		and r.top >= outer.top - e
		and r.right <= outer.right + e
		and r.bottom <= outer.bottom + e
end

-- Every place of `state` on `screen`: HudZones.pc's, the message zone, the target band and the chat estimate at both
-- ends of its spread (PC).
local function places(screen: Screen, state: State): { Named }
	local s = table.clone(state)
	s.touch = screen.touch
	s.scale = screen.scale
	local all = HudZones.list(HudZones.pc(screen.w, screen.h, s))
	local function add(name: string, zone: string, rect: Rect)
		table.insert(all, { name = name, zone = zone, rect = rect, overlay = false })
	end
	add("messageZone", "Z8", HudZones.messageZone(screen.w, screen.h, s))
	add("targetBand", "band", HudZones.targetBand(screen.w, s))
	if not screen.touch then
		for _, grow in { -HudZones.CHAT.spread, HudZones.CHAT.spread } do
			add("chatEstimate", "chat", HudZones.chat(screen.w, screen.h, screen.scale, grow, s))
		end
	end
	return all
end

local function control(p: Named): boolean
	return p.name == "actionBar" or string.sub(p.name, 1, 7) == "corner."
end

-- Whether two places may meet: the band holds its own parts; the corner's buttons among themselves are
-- hudlayout.spec's (the skill arc's round buttons); the chat estimate is checked against Z1, Z2 and Z7 only (the plan:
-- Roblox's window, its size inferred); an overlay the player opens may cover the HUD but never the controls.
local function mayMeet(a: Named, b: Named): boolean
	if (a.zone == "band" and b.zone == "Z3") or (b.zone == "band" and a.zone == "Z3") then
		return true
	end
	if string.sub(a.name, 1, 7) == "corner." and string.sub(b.name, 1, 7) == "corner." then
		return true
	end
	-- HUD R02: a place that stands inside another by design (the Auto button in the portrait's medallion)
	if HudZones.INSIDE[a.name] == b.name or HudZones.INSIDE[b.name] == a.name then
		return true
	end
	local function chatFree(c: Named, o: Named): boolean
		return c.zone == "chat" and o.zone ~= "Z1" and o.zone ~= "Z2" and o.zone ~= "Z7"
	end
	if chatFree(a, b) or chatFree(b, a) then
		return true
	end
	-- Z5: the column's lane holds its elements and the '+N' chip, which never meet each other
	if (a.name == "column" and b.zone == "Z5") or (b.name == "column" and a.zone == "Z5") then
		return true
	end
	if a.overlay or b.overlay then
		return not control(if a.overlay then b else a)
	end
	return false
end

-- Collisions the zone map does not remove yet, by device and pair, for package A (and B: the boss bar) to empty. A
-- listed pair that no longer meets anywhere fails, so the list only shrinks.
-- UI package A emptied it on PC (the chat estimate reached the bark slot and party rows 3 and 4 on short screens:
-- Hud/ChatDock shortens the window now). The tablets stay: the plan's acceptance names the PC screens, and a tablet
-- needs a layout of its own (a target band narrower than the boss bar, the touch corner under the minimap), a proposal
-- for the owner.
local KNOWN: { [string]: boolean } = {
	-- Tablets ("PC zones apply" in the plan): 1210..1280 wide, so the 720-wide target band and boss bar do not fit
	-- between Z1 (to x 414) and the minimap (the HUD bar keeps its own room, Logic/HudBar, owner 2026-12-07); 1210 wide,
	-- not even the 420-wide target frame and its effects clear the Auto button and the effects row
	["tablet auto/targetBand"] = true,
	["tablet effects/targetBand"] = true,
	["tablet portrait/targetBand"] = true,
	["tablet minimap/targetBand"] = true,
	["tablet column/targetBand"] = true,
	["tablet party1/targetBand"] = true,
	["tablet party2/targetBand"] = true,
	["tablet auto/bossBar"] = true,
	["tablet bossBar/portrait"] = true,
	["tablet auto/target"] = true,
	["tablet auto/targetEffects"] = true,
	["tablet effects/targetEffects"] = true,
	["tablet addFrame/effects"] = true,
	["tablet arenaPanel/effects"] = true,
	-- Tablets up to 800 tall: the touch corner's skill arc and target button (HudStack.fixed) reach up into the minimap,
	-- the guide bar and the waiting row
	["tablet corner.attack/guide"] = true,
	["tablet corner.attack/waiting"] = true,
	["tablet corner.skill2/guide"] = true,
	["tablet corner.skill2/minimap"] = true,
	["tablet corner.skill3/guide"] = true,
	["tablet corner.skill3/minimap"] = true,
	["tablet corner.skill3/waiting"] = true,
	["tablet corner.skill4/guide"] = true,
	["tablet corner.skill4/minimap"] = true,
	["tablet corner.skill4/waiting"] = true,
	["tablet corner.skill5/guide"] = true,
	["tablet corner.skill5/minimap"] = true,
	["tablet corner.skill5/waiting"] = true,
	["tablet corner.target/guide"] = true,
	["tablet corner.target/minimap"] = true,
	["tablet corner.target/waiting"] = true,
}

-- Message zones shorter than the alert line (HudZones.MESSAGE.alert, the one message that always shows), by device and
-- named state, for package A to clear (package B places its messages in the zone). On tablets the PC band ends less
-- than 44 above 0.4 h, or below it: with the arena panel on 1280 x 720 and 1024 x 600 (8 to 40 px left), with the boss
-- bar on 1280 x 720 and 1024 x 600 (nothing left), 1280 x 800 (5 to 28 px) and 1024 x 768 under the 58 px bar (43.6
-- px). A listed state that has room everywhere fails, so the list only shrinks.
local THIN: { [string]: boolean } = {
	["tablet arena panel"] = true,
	["tablet dungeon boss bar with an add"] = true,
}

-- The pairs that meet on `screen` in `state` ("pc bark/chatEstimate"), with where.
-- The name a pair's key gives a place: the column's elements are the column's (KNOWN names the lane).
local function lane(p: Named): string
	return if string.sub(p.name, 1, 6) == "stack." then "column" else p.name
end

local function collisions(screen: Screen, label: string, state: State, out: { [string]: string })
	local all = places(screen, state)
	for i, a in all do
		for j = i + 1, #all do
			local b = all[j]
			if not mayMeet(a, b) and HudStack.overlaps(a.rect, b.rect) then
				local first, second = a, b
				if lane(b) < lane(a) then
					first, second = b, a
				end
				local key = `{screen.device} {lane(first)}/{lane(second)}`
				if not out[key] then
					out[key] = `{screen.name}, {label}: {show(first.rect)} / {show(second.rect)}`
				end
			end
		end
	end
end

-- Elements that read their place elsewhere: the pool label gets its place from Hud/init (it shares the cast line with
-- the cast bar, which wins), the player menu stands inside the target frame by HudZones.TARGET's actions numbers.
local READS: { [string]: { file: string, place: string } } = {
	PoolLabel = { file = "init", place = "castLine" },
	PlayerMenu = { file = "TargetFrame", place = "target" },
}

T.describe("HUD zones (owner 2026-11-10)", function()
	T.it("every place lies inside the HUD layer", function()
		for _, screen in screens() do
			local layer = { left = 0, top = 0, right = screen.w, bottom = screen.h }
			for _, named in states() do
				for _, p in places(screen, named.state) do
					if not inside(p.rect, layer) then
						error(`{screen.name}, {named.name}: {p.name} {show(p.rect)} leaves the layer`)
					end
				end
			end
		end
	end)

	T.it("no two persistent places meet but the listed ones, and every listed one still does", function()
		local found: { [string]: string } = {}
		for _, screen in screens() do
			for _, named in states() do
				collisions(screen, named.name, named.state, found)
			end
		end
		local bad = {}
		for key, where in found do
			if not KNOWN[key] then
				table.insert(bad, `{key} ({where})`)
			end
		end
		table.sort(bad)
		if #bad > 0 then
			error(`places meet:\n{table.concat(bad, "\n")}`)
		end
		for key in KNOWN do
			if not found[key] then
				error(`{key} no longer meets: take it off KNOWN`)
			end
		end
	end)

	T.it("the message zone starts GAP under the target band, which holds its parts", function()
		for _, screen in screens() do
			for _, named in states() do
				local s = table.clone(named.state)
				s.touch = screen.touch
				local band = HudZones.targetBand(screen.w, s)
				local zone = HudZones.messageZone(screen.w, screen.h, s)
				local where = `{screen.name}, {named.name}`
				T.expect(zone.top).toBe(band.bottom + HudStack.GAP)
				T.expect(zone.bottom >= zone.top).toBe(true)
				if zone.right <= zone.left then
					error(`{where}: a message zone with no width {show(zone)}`)
				end
				for _, p in HudZones.list(HudZones.pc(screen.w, screen.h, s)) do
					if p.zone == "Z3" and not inside(p.rect, band) then
						error(`{where}: {p.name} {show(p.rect)} leaves the target band {show(band)}`)
					end
				end
			end
		end
	end)

	T.it("the message zone holds the alert line but in the listed states", function()
		local found: { [string]: string } = {}
		for _, screen in screens() do
			for _, named in states() do
				local s = table.clone(named.state)
				s.touch = screen.touch
				local zone = HudZones.messageZone(screen.w, screen.h, s)
				local tall = zone.bottom - zone.top
				local key = `{screen.device} {named.base}`
				if tall < HudZones.MESSAGE.alert and not found[key] then
					found[key] = string.format("%s, %s: %.1f px", screen.name, named.name, tall)
				end
			end
		end
		local bad = {}
		for key, where in found do
			if not THIN[key] then
				table.insert(bad, `{key} ({where})`)
			end
		end
		table.sort(bad)
		if #bad > 0 then
			error(`message zones under the {HudZones.MESSAGE.alert} px alert line:\n{table.concat(bad, "\n")}`)
		end
		for key in THIN do
			if not found[key] then
				error(`{key} holds the alert line everywhere: take it off THIN`)
			end
		end
	end)

	T.it("the card slot stands under the column's floor, the bark slot under the last party row", function()
		for _, screen in screens() do
			if screen.touch then
				continue
			end
			local floor = HudStack.column(false, false, screen.w, screen.h, 0).floor
			local slot = HudZones.cardSlot(screen.w, screen.h)
			T.expect(slot.top).toBe(floor + HudStack.GAP)
			for kind in HudZones.CARDS do
				local card = HudZones.cardSlot(screen.w, screen.h, kind :: any)
				if not inside(card, slot) or card.bottom ~= slot.bottom then
					error(`{screen.name}: the {kind} card {show(card)} is not at the bottom of its slot {show(slot)}`)
				end
			end
		end
		for n = 0, HudZones.PARTY_MAX do
			local zones = HudZones.pc(1920, 1022, { party = n })
			local bark = assert(HudZones.barkSlot({ party = n }), "a PC bark slot")
			T.expect(#zones.party).toBe(n)
			local last = zones.party[n]
			T.expect(bark.top).toBe(if last then last.bottom + HudStack.GAP else HudStack.PARTY_TOP)
		end
		-- a tablet's column of panels stands there: the bark has no slot of its own
		T.expect(HudZones.barkSlot({ touch = true, party = 2 })).toBeNil()
	end)

	T.it("the card slot stands beside the centred backpack window on 16:9 and 16:10 screens", function()
		-- final UI review 2026-11-10 (known item 4): the legendary card is the only way to the reveal; it met the
		-- centred backpack window (Controllers/ScreenController: "character") by 12 px, so it waited while the player
		-- looked at the new item, then dropped
		local src = fs.readFile("src/client/Controllers/ScreenController.luau")
		local from = assert(string.find(src, 'id = "character",', 1, true), "the backpack window's registration")
		local cw, ch = string.match(src, "size = Vector2%.new%((%d+), (%d+)%)", from)
		local size = { w = assert(tonumber(cw), "its width"), h = assert(tonumber(ch), "its height") }
		for _, screen in { { 1920, 1080 }, { 1366, 768 }, { 1280, 720 }, { 1920, 1200 }, { 2560, 1080 } } do
			for _, bar in BARS do
				local w, h = HudZones.layer(screen[1], screen[2], false, bar)
				local window = WindowFrame.rect({ w = w, h = h }, size, nil, false, bar).window
				for kind in HudZones.CARDS do
					local card = HudZones.cardSlot(w, h, kind :: any)
					if card.left < window.right then
						error(`{screen[1]} x {screen[2]} bar {bar}: the {kind} card {show(card)} meets the window`)
					end
				end
			end
		end
	end)

	T.it("reproduces the zone map's numbers at 1920 x 1080 with the 58 px bar", function()
		local w, h = HudZones.layer(1920, 1080, false, 58)
		T.expect(h).toBe(1022)
		local function rect(left: number, top: number, right: number, bottom: number): Rect
			return { left = left, top = top, right = right, bottom = bottom }
		end
		local busy = HudZones.pc(w, h, { target = "player", party = 4, guide = true, waiting = 4, autoPopover = true })
		-- owner 2026-12-16 (changes HUD R02's P2 console): the portrait in the top left corner with the Auto button in
		-- its row of discs (owner 2026-12-27, the frame without a panel: 280 x 98), its effects row and the Auto popover under it; the target frame right of it, top-aligned, its
		-- effects and 'Actions' under it; only the cast line stays over the action bar (479..1441, HUD R02 pasek: 962)
		-- owner 2026-12-16 after testing R02 ("very small"): the corner at HudZones.FRAME_BOOST (1.18) of FRAME_PC
		T.expect(busy.topLeft).toBe(true)
		T.expect(HudZones.frameScale(w)).toBe(1.18)
		T.expect(HudZones.frameScale(w, true)).toBe(1)
		local function near(got: Rect?, want: Rect)
			local r = assert(got, "a place")
			for _, key in { "left", "top", "right", "bottom" } do
				T.expect((r :: any)[key]).toBeNear((want :: any)[key], 0.01)
			end
		end
		near(busy.portrait, rect(22, 22, 352.4, 137.64))
		near(busy.auto, rect(171.86, 96.34, 209.62, 134.1))
		T.expect(inside(busy.auto, busy.portrait)).toBe(true)
		near(busy.effects, rect(22, 145.64, 352.4, 185.76))
		near(busy.autoPopover, rect(22, 193.76, 192, 265.76))
		near(busy.target, rect(360.4, 22, 714.4, 99.88))
		near(busy.targetEffects, rect(360.4, 107.88, 591.68, 148))
		near(busy.targetActions, rect(601.12, 107.88, 714.4, 148))
		-- the narrowest PC (1024 x 600 at the 0.6 floor) keeps about FRAME_PC
		local nw = HudZones.layer(1024, 600, false, 58)
		T.expect(HudZones.frameScale(nw) < 1.02).toBe(true)
		T.expect(busy.castLine).toEqual(rect(810, 908, 1110, 930))
		-- the party rows (hud.grupa at ~80%) from eye height on the left edge, the bark under the last
		T.expect(busy.party[4]).toEqual(rect(22, 436, 334, 508))
		T.expect(busy.bark).toEqual(rect(22, 516, 402, 592))
		-- owner 2026-12-07: the default bar of Logic/HudBar, clear of the target band; owner 2026-12-16: four views and
		-- the fixed cells (Hud/MenuBelt: 4 x 48 pins, the fold chevron, the ☰ and the gear, HudZones.beltWidth 342)
		T.expect(busy.menuBar).toEqual(rect(1556, 22, 1898, 74))
		T.expect(busy.minimap).toEqual(rect(1634, 82, 1898, 348))
		T.expect(busy.guide).toEqual(rect(1634, 356, 1898, 400))
		-- uklad-2: the lane as wide as the panels and the tracker (280)
		T.expect(busy.column).toEqual(rect(1618, 356 + 52 + 52, 1898, 830))
		-- final UI review 2026-11-10: 12 px narrower than the plan's 1568, beside the centred backpack window
		T.expect(busy.card).toEqual(rect(1580, 838, 1898, 990))
		T.expect(busy.actionBar).toEqual(rect(479, h - 84, 1441, h - 28))
		-- audit uklad problem 7: the EXP bar as wide as the action bar, no longer edge to edge
		T.expect(busy.expBar).toEqual(rect(479, h - 12, 1441, h - 2))
		-- 2026-12-16: the "next reward" line stands between the action bar and the EXP bar, on neither
		local line = HudZones.nextReward(w, h, 200)
		T.expect(line.top >= busy.actionBar.bottom).toBe(true)
		T.expect(line.bottom <= busy.expBar.top).toBe(true)
		T.expect(line.right).toBe(busy.expBar.right)
		T.expect(line.left >= busy.actionBar.left).toBe(true)
		-- the band: the boss bar (hud.cel at 85%) and the add's low frame under it, or the arena panel at the top
		local arena = HudZones.pc(w, h, { target = "monster", arena = "match" })
		T.expect(arena.arenaPanel).toEqual(rect(750, 22, 1170, 90))
		local boss = HudZones.pc(w, h, { bossBar = true, add = true, target = "monster" })
		T.expect(boss.bossBar).toEqual(rect(654, 22, 1266, 118))
		T.expect(boss.addFrame).toEqual(rect(820, 126, 1100, 164))
		T.expect(boss.target).toBeNil()
		T.expect(boss.targetEffects).toBeNil()
		-- the message zone: 172 (as before R02) down to 0.40 h in every state (the band keeps the add frame's room)
		T.expect(HudZones.messageZone(w, h, {})).toEqual(rect(470, 172, 1450, h * 0.4))
		T.expect(HudZones.messageZone(w, h, { arena = "return" }).top).toBe(172)
		T.expect(HudZones.messageZone(w, h, { bossBar = true }).top).toBe(172)
		for _, case in { { 1366, 768, 399.4 }, { 1280, 720, 397.2 } } do
			local lw, lh = HudZones.layer(case[1], case[2], false, 58)
			T.expect(HudZones.messageZone(lw, lh, {}).bottom).toBeNear(case[3], 0.05)
		end
	end)

	T.it("takes its numbers from today's code", function()
		local function has(path: string, literal: string)
			if not string.find(fs.readFile(path), literal, 1, true) then
				error(`{path} no longer has '{literal}': HudZones copies it`)
			end
		end
		local hud = "src/client/UI/Screens/Hud/"
		local bar = HudZones.ACTION_BAR
		has("src/shared/Data/Skills/init.luau", `HOTBAR_SLOTS = {bar.slots},`)
		has(hud .. "init.luau", `local SKILL_SLOTS = {bar.slots}`)
		has(hud .. "init.luau", `local SLOT_SIZE = {bar.slot}`)
		-- UI package A: the bar stands at its zone (14 + Theme.Padding.Medium over the bottom, as it stood before)
		has(hud .. "init.luau", 'HudSlots.point(scope, "actionBar", 0.5, 1)')
		T.expect(bar.bottom).toBe(14 + 14)
		has(hud .. "init.luau", "Padding = UDim.new(0, 6)")
		has(hud .. "ExpBar.luau", 'Position = HudSlots.at(scope, "expBar")')
		has(hud .. "ExpBar.luau", 'Size = HudSlots.sizeOf(scope, "expBar")')
		has("src/client/UI/Theme.luau", "Medium = 14,")
		has("src/client/UI/Theme.luau", `Large = {HudStack.MARGIN},`)
		has(hud .. "PotionBar.luau", `local SIZE = {bar.slot}`)
		-- audit R01: 2 potion slots; HUD R02: the cloak's flask third (the room for it is kept)
		has(hud .. "PotionBar.luau", `local SHOWN = {bar.potions - 1}`)
		has(hud .. "PotionBar.luau", "UDim2.fromOffset(SIZE * (SHOWN + 1) + 6 * SHOWN, SIZE)")
		-- 10 slots, Gap, 3 flasks, MountGap and the mount, 6 apart; HUD R02 pasek: PC's set switch (22) and the 1-5 /
		-- 6-0 diamond (10) join the list (Hud/SkillBar)
		has(hud .. "SkillBar.luau", `local SET_W = {bar.set}`)
		has(hud .. "SkillBar.luau", `local DIVIDER_W = {bar.divider}`)
		T.expect(HudZones.actionBarWidth(false)).toBe(962)
		T.expect(HudZones.actionBarWidth(true)).toBe(828)
		-- the cast bar and the pool label read the cast line (UI package A; the line kept the bar's place and size)
		local cast = HudZones.CAST_BAR
		T.expect({ cast.w, cast.h, cast.bottom }).toEqual({ 360, 26, 100 })
		has(hud .. "CastBar.luau", 'HudSlots.at(scope, "castLine")')
		has(hud .. "CastBar.luau", 'HudSlots.sizeOf(scope, "castLine")')
		local t = HudZones.TARGET
		-- HUD R02 cel: the frame takes its place's size (the band's TARGET on a tablet), its effects and "Actions" stand
		-- at the zone map's places relative to it, the band's effect icons 26 px
		has(hud .. "TargetFrame.luau", "return zones.addFrame or zones.target")
		has(hud .. "TargetFrame.luau", 'local effectsPlace = relative("targetEffects")')
		has(hud .. "TargetFrame.luau", 'local actionsPlace = relative("targetActions")')
		has(hud .. "TargetFrame.luau", "local TABLET_ICON = 26")
		has(hud .. "TargetFrame.luau", "Size = TABLET_ICON,")
		-- HUD R02 efekty: a row is as tall as its bad icons (the seconds stand on the icon) and as wide as its place
		has(hud .. "EffectIcons.luau", "return UDim2.fromOffset(use(width), bad)")
		has(hud .. "TargetFrame.luau", "return if p then p.w else HudZones.FRAME_PC.targetEffectsW")
		T.expect(t.effectsW).toBe(26 * 8 + 28)
		T.expect(t.effectsH).toBe(26 + 14)
		-- the minimap's frame (its height is in HudStack.RIGHT_TOP), the guide bar, the arena panel, the party rows
		-- HUD R02 minimapa: the frame keeps the zone's size, the medallion (disc 188) stands inside it
		has(hud .. "Minimap.luau", "local FRAME_W = HudZones.MINIMAP_W")
		has(
			hud .. "Minimap.luau",
			"local FRAME_H = HudStack.RIGHT_TOP - HudStack.MARGIN - HudStack.ICON - 2 * HudStack.GAP"
		)
		has(hud .. "Minimap.luau", "Size = UDim2.fromOffset(FRAME_W, FRAME_H)")
		T.expect(HudZones.MINIMAP_W).toBe(220 + 44)
		T.expect(HudStack.RIGHT_TOP - HudStack.MARGIN - HudStack.ICON - 2 * HudStack.GAP).toBe(220 + 46)
		has(hud .. "NavBar.luau", `local WIDTH = {HudZones.GUIDE_W}`)
		has(hud .. "ArenaPanel.luau", 'local zoneSize = HudSlots.sizeOf(scope, "arenaPanel")')
		-- the Auto popover (package A review): its three parts (a 48-px button, its time under it) PART_GAP apart in the
		-- PC place and a phone's popover, which it takes as its size
		has(hud .. "AutoGroup.luau", "local PART_W = 48")
		has(hud .. "AutoGroup.luau", "local PART_GAP = 8")
		has(hud .. "AutoGroup.luau", 'local zoneSize = HudSlots.sizeOf(scope, "autoPopover")')
		has(hud .. "AutoGroup.luau", "UDim2.fromOffset(PhoneHud.AUTO_POPOVER.w, PhoneHud.AUTO_POPOVER.h)")
		has(hud .. "AutoGroup.luau", "Size = panelSize,")
		T.expect(string.find(fs.readFile(hud .. "AutoGroup.luau"), "AutomaticSize", 1, true)).toBe(nil)
		for _, part in { "LureButton", "AutoGrindButton", "AutoPotionButton" } do
			has(hud .. part .. ".luau", "local SIZE = 48")
			has(hud .. part .. ".luau", "Size = UDim2.fromOffset(SIZE, SIZE + 20),")
		end
		for _, popover in { HudZones.AUTO_POPOVER, PhoneHud.AUTO_POPOVER } do
			T.expect({ popover.w, popover.h, 3 * 48 + 2 * 8 <= popover.w and 48 + 20 <= popover.h }).toEqual({
				popover.w,
				popover.h,
				true,
			})
		end
		-- HUD R02 grupa: the rows are HudZones.PARTY_PC (a tablet scales them to HudStack.PARTY_ROW)
		has("src/client/UI/Screens/PartyFrames.luau", "local ROW = HudZones.PARTY_PC")
		has("src/client/UI/Screens/PartyFrames.luau", "HudStack.PARTY_ROW / ROW.row")
		T.expect(HudStack.PARTY_ROW - HudZones.PARTY_FRAME.h).toBe(6)
		-- the thumbstick model (UI/HudAnchors points the move step at it) and the plan's number for it: 253..401 on an
		-- 844 x 390 phone
		local j = HudZones.THUMB
		T.expect({ j.x, j.y, j.w, j.h }).toEqual({ 0.04, 0.58, 0.26, 0.34 })
		has("src/client/UI/HudAnchors.luau", "HudZones.thumb(size.X, size.Y)")
		local pw, ph = PhoneHud.area(PhoneHud.DEVICES[1])
		local thumb = HudZones.thumb(pw, ph)
		T.expect(thumb.top).toBeNear(252.9, 0.05)
		T.expect(thumb.bottom).toBeNear(401.2, 0.05)
	end)

	T.it("a tablet's corner buttons, sprint and mount among them, stand clear of the thumbstick's zone", function()
		-- final UI review 2026-11-10: the sprint and mount buttons stood at literal offsets over the joystick (60 and 132
		-- from the left, 260 over the bottom), on party rows 3 and 4 and inside the thumbstick's zone; they stand in the
		-- touch corner left of the page button now (Logic/HudStack.SPRINT and MOUNT), so the collision check above meets
		-- them too
		for _, screen in screens() do
			if not screen.touch then
				continue
			end
			local thumb = HudZones.thumb(screen.w, screen.h)
			for _, named in states() do
				local s = table.clone(named.state)
				s.touch = true
				s.scale = screen.scale
				local corner = HudZones.pc(screen.w, screen.h, s).corner
				T.expect(corner.sprint ~= nil and corner.mount ~= nil).toBe(true)
				for name, r in corner do
					if HudStack.overlaps(r, thumb) then
						error(`{screen.name}, {named.name}: corner.{name} {show(r)} stands in the thumbstick's zone`)
					end
				end
			end
		end
		-- the review's numbers: 1280 x 720 with no bar, 1024 x 600 under the 58 px bar
		local function at(w: number, h: number, bar: number): (Rect, Rect)
			local lw, lh = HudZones.layer(w, h, true, bar)
			local f = HudStack.fixed(true, lw, lh)
			return f.sprint, f.mount
		end
		local sprint, mount = at(1280, 720, 0)
		T.expect({ sprint.left, sprint.right, mount.left, mount.right, mount.top, mount.bottom }).toEqual({
			736,
			800,
			808,
			872,
			516,
			580,
		})
		sprint, mount = at(1024, 600, 58)
		T.expect(math.floor(sprint.left)).toBe(666)
		T.expect(math.floor(mount.right)).toBe(802)
		T.expect(math.floor(mount.top)).toBe(436)
		-- the buttons read them, and a phone keeps Logic/PhoneHud's places
		for file, literal in
			{
				SprintButton = "UDim2.new(1, HudStack.SPRINT.x, 1, HudStack.SPRINT.y)",
				MountButton = "UDim2.new(1, HudStack.MOUNT.x, 1, HudStack.MOUNT.y)",
			}
		do
			local src = fs.readFile(`src/client/UI/Screens/Hud/{file}.luau`)
			T.expect(string.find(src, literal, 1, true) ~= nil).toBe(true)
			T.expect(string.find(src, "1, -260)", 1, true)).toBeNil()
		end
	end)

	T.it("the arena's match panel holds its rows in the arena place; the result card's texts fit", function()
		-- package A review (owner 2026-11-10, "things covering each other"): the return panel grew to 140 px under its
		-- AutomaticSize and stood in the message zone with its button, where the result's toast shows. Audit arena_mecz
		-- 2026-12-15: the "Match over" card (Hud/ArenaResult) replaced the return panel and the result line
		local path = "src/client/UI/Screens/Hud/ArenaPanel.luau"
		local src = fs.readFile(path)
		local function has(literal: string)
			if not string.find(src, literal, 1, true) then
				error(`{path} no longer has '{literal}'`)
			end
		end
		local function number(name: string): number
			return tonumber(string.match(src, `\nlocal {name} = (%d+)\n`)) or error(`{path}: no local {name}`)
		end
		local place = HudZones.ARENA_PANEL
		-- it takes the place's size; nothing grows past it
		has('local zoneSize = HudSlots.sizeOf(scope, "arenaPanel")')
		has("return use(zoneSize)")
		T.expect(string.find(src, "AutomaticSize", 1, true)).toBe(nil)
		-- the match panel: paddings 6 and 8, the score row, 2 apart, the round line
		has("PaddingTop = PhoneLayout.Pick(scope, UDim.new(0, 0), UDim.new(0, 6)),")
		has("PaddingBottom = UDim.new(0, 8),")
		has("Padding = UDim.new(0, 2),")
		T.expect(6 + number("SCORE") + 2 + number("ROUND") + 8).toBe(place.h)
		-- the surrender flag spans both rows at the right edge, MinTouch wide (the rows keep clear of it)
		T.expect(number("FLAG") >= 44).toBe(true)
		has("Size = UDim2.fromOffset(FLAG, SCORE + 2 + ROUND),")
		has("return UDim2.new(1, if use(canFlag) then -2 * FLAG else 0, 0, height)")
		-- the card's buttons (each half of the card's 460 less paddings 2 x 20 and their gap 10) hold their labels on
		-- one line at Body (20) within the button's side paddings (Theme.Padding.Medium)
		local card = fs.readFile("src/client/UI/Screens/Hud/ArenaResult.luau")
		T.expect(string.find(card, "local WIDTH = 460", 1, true) ~= nil).toBe(true)
		local half = (460 - 2 * 20 - 10) / 2 - 2 * 14
		for _, lang in { "pl", "en" } do
			for _, text in { Locale.T("arena.end.again", nil, lang), Locale.T("arena.end.back", { s = 8 }, lang) } do
				T.expect({ lang, text, TextCaps.width(text, 20) <= half }).toEqual({ lang, text, true })
			end
		end
	end)

	T.it("names elements of package A's files in Screens/Hud, each reading its place (L11)", function()
		-- a short PC layer (1920 x 700) with a busy column: the '+N' chip shows too
		local zones = HudZones.pc(1920, 700, {
			target = "player",
			arena = "match",
			party = 1,
			guide = true,
			waiting = 1,
			autoPopover = true,
			column = { 200, 200, 200, 200, 200, 400 },
		})
		local named: { [string]: boolean } = {}
		for _, p in HudZones.list(zones) do
			named[p.name] = true
		end
		for name, element in HudZones.ELEMENTS do
			local path = `src/client/UI/Screens/Hud/{element.file}.luau`
			-- package A moves them (B's bark reads barkSlot in its own file): the plan's path table
			if TextScan.ownerOfFile(path) ~= "A" then
				error(`{name}: {path} is not package A's`)
			end
			if not string.find(fs.readFile(path), `Name = "{name}"`, 1, true) then
				error(`no element {name} in {path}`)
			end
			if not named[element.place] then
				error(`{name}: pc has no place {element.place}`)
			end
			-- it stands where HudZones puts it: its file reads the place through UI/HudSlots (the pool label gets its
			-- place from Hud/init; the player menu stands in the target frame by HudZones.TARGET's actions numbers)
			local via = READS[name] or { file = element.file, place = element.place }
			local src = fs.readFile(`src/client/UI/Screens/Hud/{via.file}.luau`)
			local reads = false
			for _, pattern in
				{
					`HudSlots.at(scope, "{via.place}")`,
					`HudSlots.point(scope, "{via.place}",`,
					`zones.{via.place}`,
					if via.place == "chip" then "HudSlots.Chip" else nil,
				}
			do
				reads = reads or string.find(src, pattern, 1, true) ~= nil
			end
			if not reads then
				error(`{name}: Hud/{via.file} does not read its place {via.place} from UI/HudSlots`)
			end
		end
	end)

	T.it("the PC chat window stays under the bark slot, as Hud/ChatDock shortens it", function()
		for _, screen in screens() do
			if screen.touch then
				continue
			end
			for n = 0, HudZones.PARTY_MAX do
				local state: State = { party = n }
				local bark = assert(HudZones.barkSlot(state))
				for _, grow in { -HudZones.CHAT.spread, 0, HudZones.CHAT.spread } do
					local chat = HudZones.chat(screen.w, screen.h, screen.scale, grow, state)
					local where = `{screen.name}, party {n}, {grow}`
					T.expect({ where, chat.top >= bark.bottom + HudStack.CHAT_GAP / screen.scale - 1e-6 }).toEqual({
						where,
						true,
					})
				end
			end
		end
		-- HUD R02 czat: a PC draws our own chat panel on the bottom of that place (Hud/ChatPanel) instead of Roblox's
		local panel = fs.readFile("src/client/UI/Screens/Hud/ChatPanel.luau")
		T.expect(string.find(panel, 'HudSlots.point(scope, "chatEstimate", 0, 1)', 1, true) ~= nil).toBe(true)
	end)

	T.it(
		"2,000 fixed-seed states per PC screen: inside the layer, nothing meets, the column ends at its floor",
		function()
			local found: { [string]: string } = {}
			for index, screen in screens() do
				-- the plan's acceptance names the PC screens; the tablets keep their named states and KNOWN
				if screen.touch then
					continue
				end
				local layer = { left = 0, top = 0, right = screen.w, bottom = screen.h }
				for i, state in seeded(2000, 7919 * index) do
					local s = table.clone(state)
					s.touch = screen.touch
					s.scale = screen.scale
					local label = `seed {i}`
					for _, p in places(screen, s) do
						if not inside(p.rect, layer) then
							error(`{screen.name}, {label}: {p.name} {show(p.rect)} leaves the layer`)
						end
					end
					collisions(screen, label, s, found)
					-- L3: the message zone starts GAP under the band
					T.expect(HudZones.messageZone(screen.w, screen.h, s).top)
						.toBe(HudZones.targetBand(screen.w, s).bottom + HudStack.GAP)
					-- L4 through the zones: nothing of the column passes its floor, and the chip shows while one waits
					local zones = HudZones.pc(screen.w, screen.h, s)
					local column = s.column or {}
					if #column > 0 then
						-- the column and its spare lanes: from their tops down to the floor, never past it
						local col = HudStack.column(
							screen.touch,
							false,
							screen.w,
							screen.h,
							s.party or 0,
							s.guide,
							(s.waiting or 0) > 0,
							nil,
							HudZones.targetBand(screen.w, s).bottom
						)
						local top = math.min(col.top, col.spareTop or col.top)
						local placed = 0
						for name, rect in zones.stack or {} do
							placed += 1
							if rect.bottom > col.floor + 1e-6 or rect.top < top - 1e-6 then
								error(
									`{screen.name}, {label}: {name} {show(rect)} leaves the column ({top}..{col.floor})`
								)
							end
						end
						local boxes = math.min(#column - 1, 5) + 1 -- HudZones.stack: five panels and the tracker
						T.expect({ label, zones.chip ~= nil }).toEqual({ label, placed < boxes })
					end
				end
			end
			local bad = {}
			for key, where in found do
				if not KNOWN[key] then
					table.insert(bad, `{key} ({where})`)
				end
			end
			table.sort(bad)
			if #bad > 0 then
				error(`places meet:\n{table.concat(bad, "\n")}`)
			end
		end
	)

	T.it("HUD R02: the card slot never meets the corner buttons a PC draws", function()
		-- audit uklad problem 2: the card slot lay over the PvP toggle's and the mail's corner spots. A PC draws neither
		-- there (the PvP switch is the portrait's dot, the mail stands in the row under the minimap), so
		-- HudZones.CORNER_PC lists none; a corner button a PC starts to draw must join it, and the card must clear it
		local toggle = fs.readFile("src/client/UI/Screens/Hud/PvpToggle.luau")
		T.expect(string.find(toggle, "return use(Device.Touch) == true", 1, true) ~= nil).toBe(true)
		local mail = fs.readFile("src/client/UI/Screens/Hud/MailButton.luau")
		T.expect(string.find(mail, "use(PhoneLayout.Compact) ~= inRow", 1, true) ~= nil).toBe(true)
		for _, screen in screens() do
			if screen.touch then
				continue
			end
			local spots = HudStack.fixed(false, screen.w, screen.h)
			for _, kind in { "betterItem", "fight", "bossReward", "legend" } do
				local card = HudZones.cardSlot(screen.w, screen.h, kind :: any)
				for _, name in HudZones.CORNER_PC do
					local spot = assert(spots[name], name)
					if HudStack.overlaps(card, spot) then
						error(`{screen.name}: the {kind} card {show(card)} meets the corner's {name} {show(spot)}`)
					end
				end
				-- nor the portrait, the target, the action bar or the column above it
				local zones = HudZones.pc(screen.w, screen.h, { target = "player", column = { 200, 420 } })
				for _, p in HudZones.list(zones) do
					if p.name ~= "card" and p.zone ~= "chat" and HudStack.overlaps(card, p.rect) then
						error(`{screen.name}: the {kind} card {show(card)} meets {p.name} {show(p.rect)}`)
					end
				end
			end
		end
	end)

	T.it("owner 2026-12-16: PC's portrait stands in the top left corner, the target frame right of it", function()
		-- changes HUD R02's P2 (the console over the action bar): on every PC screen the portrait at MARGIN, its effects
		-- row and the party rows under it, the target frame GAP right of it and top-aligned, its effects and 'Actions'
		-- under it, both clear of the band's arena panel; the cast line alone over the action bar; a boss bar's add
		-- stays in the band's add frame
		for _, screen in screens() do
			if screen.touch then
				continue
			end
			local where = screen.name
			local z = HudZones.pc(screen.w, screen.h, { target = "player", arena = "match", party = 4 })
			T.expect({ where, z.topLeft }).toEqual({ where, true })
			T.expect({ where, z.portrait.left, z.portrait.top }).toEqual({ where, HudStack.MARGIN, HudStack.MARGIN })
			local target = assert(z.target, "a target frame")
			T.expect({ where, target.left, target.top })
				.toEqual({ where, z.portrait.right + HudStack.GAP, z.portrait.top })
			local effects = assert(z.targetEffects, "the target's effects")
			local actions = assert(z.targetActions, "the target's 'Actions'")
			T.expect({ where, effects.top, actions.top }).toEqual({ where, target.bottom + HudStack.GAP, effects.top })
			T.expect({ where, actions.right <= target.right, effects.right <= actions.left })
				.toEqual({ where, true, true })
			T.expect({ where, z.effects.top }).toEqual({ where, z.portrait.bottom + HudStack.GAP })
			T.expect({ where, z.party[1].top > z.effects.bottom }).toEqual({ where, true })
			local arena = assert(z.arenaPanel, "the arena panel")
			T.expect({ where, HudStack.overlaps(arena, target), HudStack.overlaps(arena, actions) })
				.toEqual({ where, false, false })
			T.expect({ where, z.castLine.bottom }).toEqual({ where, z.actionBar.top - HudStack.GAP })
			local zone = HudZones.messageZone(screen.w, screen.h, { target = "player" })
			T.expect({ where, zone.top > actions.bottom }).toEqual({ where, true })
			local boss = HudZones.pc(screen.w, screen.h, { bossBar = true, add = true, target = "player" })
			T.expect({ where, boss.target == nil, boss.addFrame ~= nil }).toEqual({ where, true, true })
			T.expect({ where, HudStack.overlaps(assert(boss.bossBar, "a boss bar"), boss.portrait) })
				.toEqual({ where, false })
		end
	end)

	T.it("HUD R02: in a fight the PC HUD takes at most 30% of the screen and leaves the centre free", function()
		-- owner 2026-12-15 (R02-PLAN §5): smaller than the mock-ups, the centre empty. The persistent places of a fight
		-- (four party rows, the portrait and target, the action and EXP bars, the menu, minimap and a tracker; the band with the boss
		-- bar and an add) never meet, so their areas add up; Roblox's chat window and the overlays are not counted
		local fights: { State } = {
			{ target = "monster", party = 4, column = { 200 } },
			{ bossBar = true, add = true, target = "monster", party = 4, column = { 200 } },
			{ target = "player", arena = "match", party = 2, column = { 140, 200 } },
		}
		for _, screen in screens() do
			if screen.touch then
				continue
			end
			local centre = {
				left = screen.w * 0.3,
				top = screen.h * 0.2,
				right = screen.w * 0.7,
				bottom = screen.h * 0.7,
			}
			for i, fight in fights do
				local zones = HudZones.pc(screen.w, screen.h, fight)
				local area = 0
				for _, p in HudZones.list(zones) do
					local skip = p.overlay
						or p.name == "chatEstimate"
						or p.name == "column"
						or p.name == "card"
						or p.name == "bark"
					if not skip then
						area += (p.rect.right - p.rect.left) * (p.rect.bottom - p.rect.top)
						if HudStack.overlaps(p.rect, centre) then
							error(`{screen.name}, fight {i}: {p.name} {show(p.rect)} stands in the centre`)
						end
					end
				end
				-- uklad-2: 30% on every PC screen (1024 x 600 under the 58 px bar: 29.8% with the boss bar)
				local share = area / (screen.w * screen.h)
				if share > 0.3 then
					error(
						string.format("%s, fight %d: the HUD takes %.1f%% of the screen", screen.name, i, share * 100)
					)
				end
			end
		end
	end)

	T.it("HUD R02 uklad-2: a phone's death card in two columns, inside the layer, tiles >= 44 pt", function()
		for _, device in PhoneHud.DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(device, bar)
				local card, left, right, k = HudZones.deathPhone(w, h)
				local where = `{device.name} bar {bar}`
				local layer = { left = 0, top = 0, right = w, bottom = h }
				T.expect({ where, inside(card, layer), inside(left, card), inside(right, card) })
					.toEqual({ where, true, true, true })
				T.expect({ where, HudStack.overlaps(left, right) }).toEqual({ where, false })
				T.expect({ where, PhoneHud.points(64 * k) >= PhoneHud.MIN_TOUCH_PT }).toEqual({ where, true })
			end
		end
	end)

	T.it("tells PC, tablet and phone HUDs apart", function()
		for _, screen in screens() do
			T.expect(HudZones.device(screen.touch, screen.h)).toBe(screen.device)
		end
		for _, device in PhoneHud.DEVICES do
			local _, h = PhoneHud.area(device)
			T.expect(HudZones.device(true, h)).toBe("phone")
		end
	end)
end)
