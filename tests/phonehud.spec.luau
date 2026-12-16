--!strict
-- W29: the phone HUD (Logic/PhoneHud): on 844 x 390, 667 x 375 and 932 x 430 landscape phones nothing overlaps,
-- nothing leaves the safe area and every touch target keeps the minimum size. UI plan package A (owner 2026-11-10,
-- "things covering each other"; the plan's L5): the same under Roblox's top bar of 0, 36 and 58 px, nothing in the
-- thumb zone, the right thumb's controls at least 52, the stack's lines as the zone map counts them, and the grid's
-- parts (one Auto button, the '⋯' by the target, the minimap at 0.5 under 420, the drawer clear of PvP). Package A
-- review (owner 2026-11-10): the '+N' list (Logic/HudStack.chipList) at its longest stays in the layer and in the left
-- column over the stack, clear of every control of the centre and the thumbs. Final UI review 2026-11-10: a target's
-- effect icons hold their place over the cast line and go into the frame under the dungeon's boss strip.
local fs = require("@lune/fs")

local HudStack = require("../src/shared/Logic/HudStack")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")
local TargetHud = require("../src/shared/Logic/TargetHud")
local TopBand = require("../src/shared/Logic/TopBand")

type Rect = { left: number, top: number, right: number, bottom: number }

local function within(r: Rect, outer: Rect): boolean
	return r.left >= outer.left and r.top >= outer.top and r.right <= outer.right and r.bottom <= outer.bottom
end

T.describe("Phone HUD (W29)", function()
	T.it("phones in landscape are compact, tablets and PC are not", function()
		for _, d in PhoneHud.DEVICES do
			local _, h = PhoneHud.area(d)
			T.expect(PhoneHud.compact(true, h)).toBe(true)
		end
		-- a 1024 x 768 tablet at the touch minimum scale, and a mouse on a short window
		T.expect(PhoneHud.compact(true, 768 / PhoneHud.SCALE)).toBe(false)
		T.expect(PhoneHud.compact(false, 400)).toBe(false)
	end)

	T.it("nothing overlaps and nothing leaves the screen on the phones", function()
		for _, d in PhoneHud.DEVICES do
			local w, h = PhoneHud.area(d)
			local clashes, outside = PhoneHud.problems(w, h)
			if #clashes > 0 or #outside > 0 then
				error(`{d.name}: overlaps {table.concat(clashes, ", ")}; outside {table.concat(outside, ", ")}`)
			end
		end
	end)

	T.it("every touch target is at least 44 points on the screen on its short side", function()
		-- walka-G: measured in points of the screen (virtual x 44 / 52), not virtual pixels: "44" in the grid was 37
		T.expect(PhoneHud.MIN_POINTS).toBe(44)
		for _, d in PhoneHud.ARC_DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				for name, place in PhoneHud.places(w, h) do
					if place.touch then
						local side = PhoneHud.points(math.min(place.w, place.h))
						if side < PhoneHud.MIN_POINTS - 1e-6 then
							error(`{d.name} bar {bar} {name}: {side} points`)
						end
					end
				end
			end
		end
		-- a fault shows: a 44-virtual button is 37 points
		T.expect(math.round(PhoneHud.points(44))).toBe(37)
	end)

	-- HUD R02 merge: walka-G's arc (radius 150, step 24) gave way to HUD R02's arcs (PhoneHud.ARCS); its checks stay:
	-- the whole grid on the shortest layer too, a fingertip between two skills, clear of the minimap
	T.it("walka-G: a fingertip fits between the arc's buttons on every layer, the 812 x 375 one too", function()
		for _, d in PhoneHud.ARC_DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				local places = PhoneHud.places(w, h)
				local where = `{d.name} bar {bar}`
				-- the whole grid holds on the shortest layer too (overlaps, off the layer, small or crowded targets)
				local clashes, outside, faults = PhoneHud.problems(w, h)
				T.expect({ where, clashes, outside, faults }).toEqual({ where, {}, {}, {} })
				local least = math.huge
				for i = 2, #PhoneHud.arc(h).angles do
					local a = PhoneHud.rect(places[`skill{i - 1}`], w, h)
					local b = PhoneHud.rect(places[`skill{i}`], w, h)
					least = math.min(least, PhoneHud.gap(a, b))
				end
				-- the old arc (125 / 25) left 2 virtual pixels; HUD R02's short one 6.7, its tall one GAP_TOUCH
				T.expect({ where, least >= PhoneHud.TOUCH_GAP }).toEqual({ where, true })
				-- clear of the minimap and its buttons by at least 4
				local top = PhoneHud.rect(places.skill5, w, h)
				for _, name in { "minimap", "menuToggle", "pvp" } do
					T.expect({ where, name, PhoneHud.gap(top, PhoneHud.rect(places[name], w, h)) >= 4 })
						.toEqual({ where, name, true })
				end
			end
		end
		-- the page and target buttons are 52 (44 points), the jump a control inside the arc
		local page, target = PhoneHud.PLACES.page, PhoneHud.PLACES.targetButton
		T.expect({ page.w, page.h, target.w, target.h }).toEqual({ 52, 52, 52, 52 })
		T.expect(PhoneHud.PLACES.jump.control).toBe(true)
	end)

	T.it("walka-G: two touch targets closer than the gap are a fault", function()
		local function r(l: number, t: number, s: number, round: boolean): PhoneHud.Rect
			return { left = l, top = t, right = l + s, bottom = t + s, round = round }
		end
		T.expect(PhoneHud.gap(r(0, 0, 10, false), r(13, 0, 10, false))).toBe(3)
		T.expect(PhoneHud.gap(r(0, 0, 10, true), r(20, 0, 10, true))).toBe(10)
		T.expect(PhoneHud.gap(r(0, 0, 10, false), r(5, 5, 10, false))).toBe(0)
	end)

	T.it("UI plan phase 1: the emote button left the sprint row (a tile of the game menu now)", function()
		T.expect(PhoneHud.place("emote")).toBeNil()
		T.expect(PhoneHud.place("sprint") ~= nil).toBe(true)
		T.expect(PhoneHud.place("mount") ~= nil).toBe(true)
		-- the drawer button and the PvP toggle under it keep their places by the minimap
		T.expect(PhoneHud.place("menuToggle") ~= nil).toBe(true)
		T.expect(PhoneHud.place("pvp") ~= nil).toBe(true)
	end)

	T.it("the skill arc keeps its buttons apart and clear of the attack button", function()
		local attack = PhoneHud.rect(PhoneHud.PLACES.attack, 800, 440)
		for i = 1, #PhoneHud.ANGLES do
			local a = PhoneHud.rect(PhoneHud.PLACES[`skill{i}`], 800, 440)
			T.expect(PhoneHud.overlaps(a, attack)).toBe(false)
			if i > 1 then
				local b = PhoneHud.rect(PhoneHud.PLACES[`skill{i - 1}`], 800, 440)
				T.expect(PhoneHud.overlaps(a, b)).toBe(false)
			end
		end
	end)

	T.it("measures overlaps of rectangles and round buttons", function()
		local function r(l: number, t: number, s: number, round: boolean): PhoneHud.Rect
			return { left = l, top = t, right = l + s, bottom = t + s, round = round }
		end
		T.expect(PhoneHud.overlaps(r(0, 0, 10, false), r(5, 5, 10, false))).toBe(true)
		T.expect(PhoneHud.overlaps(r(0, 0, 10, false), r(10, 0, 10, false))).toBe(false)
		-- two circles whose boxes touch at the corner do not overlap
		T.expect(PhoneHud.overlaps(r(0, 0, 10, true), r(8, 8, 10, true))).toBe(false)
		T.expect(PhoneHud.overlaps(r(0, 0, 10, true), r(9, 9, 10, false))).toBe(false)
		T.expect(PhoneHud.overlaps(r(0, 0, 10, true), r(4, 4, 10, false))).toBe(true)
	end)

	T.it("turns a place into a UDim2 and an anchor point", function()
		local xs, xo, ys, yo, ax, ay = PhoneHud.udim(PhoneHud.PLACES.minimap)
		T.expect(xs).toBe(1)
		T.expect(xo).toBe(-8)
		T.expect(ys).toBe(0)
		T.expect(yo).toBe(8)
		T.expect(ax).toBe(1)
		T.expect(ay).toBe(0)
		-- UI plan package A: the stack ends 8 over the thumb zone (or 28 over the bottom, whichever is higher)
		local stack = PhoneHud.rect(PhoneHud.PLACES.stack, 800, 440)
		T.expect(stack.bottom).toBe(math.min(440 - PhoneHud.STACK_BOTTOM, math.round(440 * PhoneHud.THUMB_TOP) - 8))
		T.expect(stack.bottom).toBe(PhoneHud.stackBottom(440))
	end)
end)

T.describe("Phone HUD grid (UI plan package A)", function()
	T.it(
		"on every phone under a top bar of 0, 36 and 58 px: no overlap, nothing off it, in the thumb zone or small",
		function()
			local lines: { [string]: number } = {}
			for _, d in PhoneHud.DEVICES do
				for _, bar in { 0, 36, 58 } do
					local w, h = PhoneHud.area(d, bar)
					local where = `{d.name} bar {bar}`
					local clashes, outside, faults = PhoneHud.problems(w, h)
					if #clashes > 0 or #outside > 0 or #faults > 0 then
						error(
							`{where}: overlaps {table.concat(clashes, ", ")}; outside {table.concat(outside, ", ")}; `
								.. table.concat(faults, ", ")
						)
					end
					-- the stack: 52-px lines from y 153 down to min(H - 28, round(0.58 H) - 8), at least one
					T.expect(PhoneHud.stackBottom(h)).toBe(math.min(h - 28, math.round(0.58 * h) - 8))
					T.expect({ where, PhoneHud.stackLines(h) >= 1 }).toEqual({ where, true })
					lines[where] = PhoneHud.stackLines(h)
					-- the minimap at 0.6 from 420 high, 0.5 from 380 (walka-G), else 0.4
					T.expect(PhoneHud.minimapScale(h)).toBe(if h >= 420 then 0.6 elseif h >= 380 then 0.5 else 0.4)
					-- the open drawer (left of its button, Hud/init) never reaches the PvP toggle under the button
					local places = PhoneHud.places(w, h)
					local toggle = PhoneHud.rect(places.menuToggle, w, h)
					local pvp = PhoneHud.rect(places.pvp, w, h)
					T.expect({ where, pvp.left >= toggle.left }).toEqual({ where, true })
				end
			end
			-- the zone map's counts
			T.expect(lines["844x390 bar 0"]).toBe(1)
			T.expect(lines["844x390 bar 58"]).toBe(1)
			T.expect(lines["932x430 bar 0"]).toBe(2)
			-- a fault shows: a button in the thumb zone, a control under 52
			T.expect(PhoneHud.overlaps(PhoneHud.thumb(886, 436), { left = 40, top = 300, right = 92, bottom = 352 }))
				.toBe(true)
		end
	)

	T.it("the right thumb's controls are at least 52, every other touch target at least 44", function()
		for _, name in
			{ "attack", "skill1", "skill2", "skill3", "skill4", "skill5", "menuToggle", "sprint", "mount", "jump" }
		do
			local place = assert(PhoneHud.PLACES[name], name)
			T.expect({ name, place.control == true, math.min(place.w, place.h) >= PhoneHud.CONTROL }).toEqual({
				name,
				true,
				true,
			})
		end
		for name, place in PhoneHud.PLACES do
			if place.touch then
				T.expect({ name, math.min(place.w, place.h) >= PhoneHud.MIN_TOUCH }).toEqual({ name, true })
			end
		end
	end)

	T.it(
		"one Auto button, a '⋯' by the target, the cast line in M, the party as tiles, the death screen centred",
		function()
			-- one Auto button (its popover holds Lure, Auto Hunt and Auto Potion), in the row with the effects
			T.expect(PhoneHud.place("auto") ~= nil).toBe(true)
			for _, gone in { "lure", "autoGrind", "autoPotion", "blessing", "actions", "pool", "pvpBadge" } do
				T.expect({ gone, PhoneHud.place(gone) }).toEqual({ gone, nil })
			end
			local auto, effects = PhoneHud.PLACES.auto, PhoneHud.PLACES.effects
			T.expect(auto.y).toBe(effects.y)
			local popover = fs.readFile("src/client/UI/Screens/Hud/AutoGroup.luau")
			T.expect(string.find(popover, "PhoneHud.AUTO_POPOVER", 1, true) ~= nil).toBe(true)
			-- the '⋯' actions button: 52 x 52 right of the target
			local target, actions = PhoneHud.PLACES.target, PhoneHud.PLACES.targetActions
			T.expect({ actions.w, actions.h }).toEqual({ 52, 52 }) -- walka-G: 44 points
			T.expect(actions.x >= target.x + target.w).toBe(true)
			-- the cast line and the target's effects in the M zone
			for _, d in PhoneHud.DEVICES do
				local w, h = PhoneHud.area(d, 0)
				local left, top, right, bottom = PhoneHud.mZone(w, h)
				for _, name in { "castBar", "targetEffects" } do
					local r = PhoneHud.rect(PhoneHud.places(w, h)[name], w, h)
					local inside = r.left >= left and r.top >= top and r.right <= right and r.bottom <= bottom
					T.expect({ d.name, name, inside }).toEqual({ d.name, name, true })
				end
			end
			-- the PvP countdown inside its toggle; HUD R02 grupa: the party's 4 tiles fill the stack line's strip (no '+N'),
			-- each at least a touch target wide
			local pvp = fs.readFile("src/client/UI/Screens/Hud/PvpToggle.luau")
			T.expect(string.find(pvp, 'Name = "Countdown"', 1, true) ~= nil).toBe(true)
			local party = fs.readFile("src/client/UI/Screens/PartyFrames.luau")
			T.expect(string.find(party, "local STRIP = PhoneHud.PARTY_WIDTH", 1, true) ~= nil).toBe(true)
			T.expect(string.find(party, "local LINE = PhoneHud.LINE", 1, true) ~= nil).toBe(true)
			local tile = math.floor((PhoneHud.PARTY_WIDTH - 3 * PhoneHud.PARTY_GAP) / 4)
			T.expect(tile >= PhoneHud.MIN_TOUCH_PT).toBe(true)
			-- the death screen centred in the HUD's layer
			local death = fs.readFile("src/client/UI/Screens/Hud/DeathScreen.luau")
			T.expect(string.find(death, "Position = UDim2.fromScale(0.5, 0.5)", 1, true) ~= nil).toBe(true)
		end
	)
	T.it(
		"a target's effect icons hold their place over the cast line, and go into the frame under the boss strip",
		function()
			-- final UI review 2026-11-10: 26-px icons under the frame (y 110..150) reached 6 px into the cast line and lay
			-- under the dungeon's boss strip (Logic/TopBand.bossBar), and no spec saw the row
			local icons = PhoneHud.TARGET_ICONS
			local inside = icons.inside
			local frame = fs.readFile("src/client/UI/Screens/Hud/TargetFrame.luau")
			for _, literal in
				{
					"PHONE_EFFECTS.x - PHONE_TARGET.x, PHONE_EFFECTS.y - PHONE_TARGET.y",
					-- HUD R02 efekty: the row takes its place's width, PHONE_ICON-px bad icons (the seconds on the icon)
					"Size = PHONE_ICON,",
					"Width = PHONE_EFFECTS.w,",
					"local PHONE_ICON = 30",
					'Position = at("cast"),',
					"Size = ICONS.inside.size,",
					"TargetHud.insideIcons(use(layout), ICONS.inside.size, ICONS.inside.max)",
					"Caption = false,",
					"Visible = strip,",
				}
			do
				if not string.find(frame, literal, 1, true) then
					error(`Hud/TargetFrame no longer has '{literal}'`)
				end
			end
			for _, d in PhoneHud.DEVICES do
				for _, bar in { 0, 36, 58 } do
					local w, h = PhoneHud.area(d, bar)
					local where = `{d.name} bar {bar}`
					local places = PhoneHud.places(w, h)
					local place = PhoneHud.rect(places.targetEffects, w, h)
					local cast = PhoneHud.rect(places.castBar, w, h)
					local target = PhoneHud.rect(places.target, w, h)
					-- the row: its icons and the '+N' chip in the place's width
					-- (HUD R02 efekty: its bad icons 30 tall, the seconds' plaque 5 under them)
					local row = {
						left = place.left,
						top = place.top,
						right = place.right,
						bottom = place.top + 30 + 5,
					}
					T.expect({ where, within(row, place), row.bottom + 4 <= cast.top }).toEqual({ where, true, true })
					-- the strip lies on that place, so under it the icons stand in the frame on its cast row (HUD R02 cel:
					-- Logic/TargetHud.frame), under the HP bar, inside the frame and clear of the strip
					local strip = TopBand.bossBar("phone", w, h)
					T.expect({ where, PhoneHud.overlaps(place, strip) }).toEqual({ where, true })
					local rows = TargetHud.frame(target.right - target.left, target.bottom - target.top)
					local into = {
						left = target.left + rows.cast.x,
						top = target.top + rows.cast.y,
						right = target.left
							+ rows.cast.x
							+ (TargetHud.insideIcons(rows, inside.size, inside.max) + 1) * (inside.size + 4),
						bottom = target.top + rows.cast.y + inside.size,
					}
					T.expect({
						where,
						within(into, target),
						PhoneHud.overlaps(into, strip),
						rows.cast.y >= rows.bar.y + rows.bar.h,
					}).toEqual({ where, true, false, true })
				end
			end
		end
	)

	T.it("the '+N' list at its longest stays in the layer, over the left column, clear of the controls", function()
		local line = PhoneHud.LINE
		local panel = PhoneHud.PANEL_WIDTH
		local function box(w: number, h: number): HudStack.Box
			return { shown = true, w = w, h = h, line = line }
		end
		-- every element of the stack at once: most of them wait behind the chip
		local boxes: { [string]: HudStack.Box } = {
			party = box(PhoneHud.PARTY_WIDTH, line),
			arena = box(panel, line),
			worldBoss = box(panel, 120),
			worldEvent = box(panel, 120),
			bloodMoon = box(panel, 140),
			tourney = box(panel, 120),
			guide = box(panel, line),
			questTracker = box(PhoneHud.TRACKER_WIDTH, HudStack.TRACKER_MIN),
		}
		-- what the list may cover while open: the left column over the stack (the portrait, its row) and the stack
		local mayCover = { portrait = true, auto = true, effects = true, stack = true }
		for _, d in PhoneHud.DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				local placed = HudStack.arrange(true, true, w, h, 0, boxes)
				local chip = assert(placed.chip, `{d.name} bar {bar}: no '+N' chip`)
				local count = #HudStack.ORDER
				local list, scrolls = HudStack.chipList(chip, count, line, true)
				local at = `{d.name} bar {bar}`
				T.expect({ at, list.top >= HudStack.LIST_MARGIN }).toEqual({ at, true })
				T.expect({ at, list.left >= 0 and list.right <= w }).toEqual({ at, true })
				T.expect({ at, list.bottom <= chip.top }).toEqual({ at, true })
				-- at least one whole row shows; the rest scrolls
				T.expect({ at, list.bottom - list.top >= line + 2 * HudStack.LIST_PAD }).toEqual({ at, true })
				local content = count * line + (count - 1) * HudStack.LIST_PAD + 2 * HudStack.LIST_PAD
				T.expect({ at, scrolls }).toEqual({ at, list.bottom - list.top < content })
				for name, place in PhoneHud.places(w, h) do
					if not mayCover[name] and PhoneHud.overlaps(list, PhoneHud.rect(place, w, h)) then
						error(`{at}: the '+N' list covers {name}`)
					end
				end
			end
		end
	end)
end)

T.describe("Phone HUD: the right thumb's zone (HUD R02, audit R01 telefon P2 + P3)", function()
	-- the gap between two placed elements (circles for round buttons; 0 where they meet)
	local function gap(a: PhoneHud.Rect, b: PhoneHud.Rect): number
		local function circle(r: PhoneHud.Rect): (number, number, number)
			return (r.left + r.right) / 2, (r.top + r.bottom) / 2, math.min(r.right - r.left, r.bottom - r.top) / 2
		end
		if a.round and b.round then
			local ax, ay, ar = circle(a)
			local bx, by, br = circle(b)
			return math.max(0, math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2) - ar - br)
		end
		if a.round or b.round then
			local c, r = if a.round then a else b, if a.round then b else a
			local cx, cy, radius = circle(c)
			local nx, ny = math.clamp(cx, r.left, r.right), math.clamp(cy, r.top, r.bottom)
			return math.max(0, math.sqrt((cx - nx) ^ 2 + (cy - ny) ^ 2) - radius)
		end
		local dx = math.max(0, a.left - b.right, b.left - a.right)
		local dy = math.max(0, a.top - b.bottom, b.top - a.bottom)
		return math.sqrt(dx * dx + dy * dy)
	end
	local CONTROLS = {
		"attack",
		"skill1",
		"skill2",
		"skill3",
		"skill4",
		"skill5",
		"jump",
		"page",
		"targetButton",
		"mail",
		"potions",
		"sprint",
		"mount",
		"lureUse",
	}

	T.it("44 pt is 52 virtual pixels; the thumb's buttons keep it and stand at least 8 apart", function()
		T.expect(PhoneHud.points(PhoneHud.CONTROL)).toBeNear(PhoneHud.MIN_TOUCH_PT, 0.05)
		for _, d in PhoneHud.DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				local where = `{d.name} bar {bar}`
				local places = PhoneHud.places(w, h)
				local rects: { [string]: PhoneHud.Rect } = {}
				for _, name in CONTROLS do
					local place = places[name]
					if place then
						rects[name] = PhoneHud.rect(place, w, h)
						if name ~= "mail" and name ~= "potions" then
							local side = PhoneHud.points(math.min(place.w, place.h))
							T.expect({ where, name, side >= PhoneHud.MIN_TOUCH_PT - 0.05 })
								.toEqual({ where, name, true })
						end
					end
				end
				for i, a in CONTROLS do
					for j = i + 1, #CONTROLS do
						local b = CONTROLS[j]
						if rects[a] and rects[b] then
							local g = gap(rects[a], rects[b])
							-- a short layer's arc keeps its skills 6.7 apart (no room under the minimap) and its jump 6.5
							-- off skills 2 and 3 (uklad-2: package telefon's place, 8 off the attack)
							local function arcy(n: string): boolean
								return string.sub(n, 1, 5) == "skill" or n == "jump"
							end
							local short = h < (PhoneHud.ARCS.tall.from :: number) and arcy(a) and arcy(b)
							if g < (if short then 6.4 else PhoneHud.GAP_TOUCH) - 1e-6 then
								error(string.format("%s: %s / %s %.1f apart", where, a, b, g))
							end
						end
					end
				end
			end
		end
	end)

	T.it(
		"a tall layer: attack 84, skills 58 on the wider arc, the jump inside it, the potions right behind it",
		function()
			for _, d in PhoneHud.DEVICES do
				for _, bar in { 0, 36, 58 } do
					local w, h = PhoneHud.area(d, bar)
					local where = `{d.name} bar {bar}`
					local arc = PhoneHud.arc(h)
					local places = PhoneHud.places(w, h)
					T.expect({ where, places.attack.w }).toEqual({ where, arc.attack })
					T.expect({ where, places.skill1.w }).toEqual({ where, arc.skill })
					if h >= (PhoneHud.ARCS.tall.from :: number) then
						T.expect({ where, arc.attack, arc.skill }).toEqual({ where, 84, 58 })
						local attack = PhoneHud.rect(places.attack, w, h)
						local ax, ay = (attack.left + attack.right) / 2, (attack.top + attack.bottom) / 2
						-- the jump inside the arc: nearer the attack's centre than the skills' inner edge
						local jump = PhoneHud.rect(assert(places.jump, where), w, h)
						local jx, jy = (jump.left + jump.right) / 2, (jump.top + jump.bottom) / 2
						local jumpOuter = math.sqrt((jx - ax) ^ 2 + (jy - ay) ^ 2) + PhoneHud.JUMP.size / 2
						T.expect({ where, jumpOuter < arc.radius - arc.skill / 2 }).toEqual({ where, true })
						-- the potion next to the arc ~190 pt from the attack's centre (the audit: it was ~290)
						local potions = PhoneHud.rect(places.potions, w, h)
						local px, py = potions.right - 28, (potions.top + potions.bottom) / 2
						local far = PhoneHud.points(math.sqrt((px - ax) ^ 2 + (py - ay) ^ 2))
						T.expect({ where, far <= 200 }).toEqual({ where, true })
					else
						-- uklad-2: the short arc's jump between skills 2 and 3, GAP_TOUCH off the attack's rim
						local jump = PhoneHud.rect(assert(places.jump, where), w, h)
						local off = gap(jump, PhoneHud.rect(places.attack, w, h))
						T.expect({ where, math.abs(off - PhoneHud.GAP_TOUCH) < 1e-6 }).toEqual({ where, true })
						T.expect({ where, arc.attack, arc.skill }).toEqual({ where, 80, 52 })
					end
				end
			end
			-- the constants stay the short arc (it fits every layer); Hud/MobileSkills reads PhoneHud.arc(h) (phonecontrols.spec)
			T.expect(PhoneHud.ANGLES).toEqual(PhoneHud.ARCS.short.angles)
			T.expect(PhoneHud.SKILL).toBe(PhoneHud.ARCS.short.skill)
		end
	)
end)

T.describe("Phone HUD numbers (HUD R02 uklad-2)", function()
	T.it("the portrait's place keeps its pills >= 11 px and matches Hud/Portrait's size", function()
		local HudZones = require("../src/shared/Logic/HudZones")
		T.expect(PhoneHud.PORTRAIT).toEqual(HudZones.FRAME_PC.portrait)
		local place = PhoneHud.PLACES.portrait
		local k = math.min(place.w / PhoneHud.PORTRAIT.w, place.h / PhoneHud.PORTRAIT.h)
		-- Components/Bar writes a pill's numbers at Theme.TextSize.Tiny (13); the phone's least is 11
		local theme = fs.readFile("src/client/UI/Theme.luau")
		local tiny = tonumber(string.match(theme, "Tiny = (%d+),")) :: number
		T.expect(tiny * k >= 11).toBe(true)
		-- it ends over the Auto row
		T.expect(place.y + place.h < PhoneHud.ROW_TOP).toBe(true)
	end)

	T.it("the party strip holds four tiles and no '+N'", function()
		T.expect({ PhoneHud.PARTY_TILES, PhoneHud.PARTY_MORE }).toEqual({ 4, 0 })
		T.expect(math.floor((PhoneHud.PARTY_WIDTH - 3 * PhoneHud.PARTY_GAP) / 4)).toBe(PhoneHud.PARTY_TILE)
		T.expect(PhoneHud.PARTY_TILE >= PhoneHud.MIN_TOUCH).toBe(true)
	end)

	T.it("every layer has a jump place, which PhoneControls reads", function()
		local PhoneControls = require("../src/shared/Logic/PhoneControls")
		for _, d in PhoneHud.DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				T.expect(PhoneControls.jumpPlace(w, h)).toEqual(PhoneHud.places(w, h).jump)
			end
		end
	end)
end)
