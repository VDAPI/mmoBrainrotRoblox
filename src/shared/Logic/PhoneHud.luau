--!strict
-- W29: the HUD of a phone in landscape ("compact"): a touch screen whose UI area is shorter than MAX_HEIGHT virtual
-- pixels (UI/Scale keeps touch buttons at least Theme.Size.MinTouch, so an 844 x 390 or 667 x 375 phone is only
-- ~440 virtual pixels high, while the HUD is laid out for 720).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"; UI plan package A, the phone grid of
-- the zone map): every element has one place in one grid, measured from an edge of the HUD's layer (Screens, under
-- Roblox's top bar, `area`):
--   left    the portrait (scaled); one row under it with the Auto button (Lure, Auto Hunt and Auto Potion in its
--           popover, as on PC) and the blessing, elixirs, return bonus and effect icons; then the "stack" of 52-px
--           lines (party strip, arena, event panels, Elite II, the guide when M has no room, the quest tracker) down to
--           the thumb zone, the rest behind a '+N' chip at the stack's right end (Logic/HudStack.place);
--   centre  the target frame with a '⋯' button for the player menu beside it, and under it the M zone: the target's
--           effect icons, the cast line (cast bar or weapon pool name) and the guide bar while M reaches 218;
--   right   the minimap (0.6, or 0.5 on a layer under 420 high so the arc stays clear), the menu drawer button and the
--           PvP toggle (its countdown inside) left of it;
--   bottom  attack button in the corner, five skill buttons on an arc around it, page and target buttons, potions,
--           sprint and mount, the mail icon over the target button (owner 2026-10-21), unchanged since W29.
--           walka-G (combat audit "phone", owner 2026-12-15) and HUD R02 (audit R01 telefon P2 + P3) redrew the same
--           cluster; the merge keeps HUD R02's arcs and places (ARCS, the jump inside the arc, the ring over the
--           potions) and walka-G's measures: every touch target at least MIN_POINTS on the screen, TOUCH_GAP between
--           two of them, the 52-px chip and guide bar, drag aiming (AIM), the extra 812 x 375 layer (ARC_DEVICES) and
--           the 0.4 minimap under MINIMAP_SHORT.
-- The left thumb zone (Logic/HudZones.thumb, Roblox's dynamic thumbstick) holds nothing persistent: the stack ends
-- 8 px above it. A place is a rectangle measured from one corner of the layer (`edge` "tl" / "tr" / "bl" / "br", `x`,
-- `y` = the distance of the rectangle's corner on that side from the layer's corner); the stack runs down to
-- `stackBottom`. Pure; tests/phonehud.spec checks the three phones of DEVICES under a top bar of 0, 36 and 58 px:
-- nothing overlaps, nothing leaves the layer or lies in the thumb zone, and every touch target keeps its size.

local PhoneHud = {}

PhoneHud.MAX_HEIGHT = 560

-- The phones the layout is checked on: viewport (points), safe-area insets (left, top, right, bottom) and the UI
-- scale (UI/Scale: the touch minimum 44 / 52 on every phone).
PhoneHud.DEVICES = {
	{ name = "844x390", w = 844, h = 390, insets = { 47, 0, 47, 21 } },
	{ name = "667x375", w = 667, h = 375, insets = { 0, 0, 0, 0 } },
	{ name = "932x430", w = 932, h = 430, insets = { 59, 0, 59, 21 } },
}
-- walka-G: the bottom cluster (the arc, its buttons, the potions) is checked on one more, the shortest layer: an
-- 812 x 375 phone (under the 58-px top bar its stack has no whole line yet, so the stack's specs keep DEVICES).
PhoneHud.ARC_DEVICES = table.clone(PhoneHud.DEVICES)
table.insert(PhoneHud.ARC_DEVICES, 1, { name = "812x375", w = 812, h = 375, insets = { 44, 0, 44, 21 } })
PhoneHud.SCALE = 44 / 52
PhoneHud.MIN_TOUCH = 44
-- walka-G: a touch target's least size on the screen in points (the platforms' 44 pt); at the touch scale 44 / 52 that
-- is 52 virtual pixels, so a "44" in the grid was 37 points under a thumb.
PhoneHud.MIN_POINTS = 44 -- the same as HUD R02's MIN_TOUCH_PT
-- walka-G: the least gap between two touch targets (virtual pixels; the old arc had 2)
PhoneHud.TOUCH_GAP = 4
-- The controls of the right thumb (attack, skills, the drawer button, sprint, mount) keep at least this.
PhoneHud.CONTROL = 52

export type Place = {
	edge: "tl" | "tr" | "bl" | "br",
	x: number,
	y: number,
	w: number,
	h: number,
	bottom: number?, -- legacy: down to this many pixels above the bottom
	stack: boolean?, -- the stack: down to `stackBottom` of the layer
	scale: number?, -- UIScale of the element (its own size is w / scale x h / scale)
	round: boolean?, -- a round button (overlap measured between circles)
	touch: boolean?, -- a touch target (at least MIN_TOUCH on its short side)
	control: boolean?, -- a control of the right thumb (at least CONTROL)
}

-- Element scales: the portrait, and the minimap's two sizes (`minimapScale`).
-- HUD R02 uklad-2 (WPISY postac): Hud/Portrait draws 280 x 98 (Logic/HudZones.FRAME_PC.portrait; kept here because
-- HudZones stands above this module, tests/phonehud.spec checks the two agree) and scales to its place. At 0.85 its
-- mana and energy pills (Theme.TextSize.Tiny 13) stay >= 11 virtual px, the phone's least (was 0.7 of 340 x 110).
PhoneHud.PORTRAIT = table.freeze({ w = 280, h = 98 })
PhoneHud.PORTRAIT_SCALE = 0.85
PhoneHud.MINIMAP_SCALE = 0.6
PhoneHud.MINIMAP_SMALL = 0.5
-- A layer at least this high takes the 0.6 minimap; a shorter one the 0.5 (the skill arc reaches up to it).
PhoneHud.MINIMAP_TALL = 420
-- Hud/Minimap's frame at scale 1 (SIZE 220 + 44, SIZE + 46): 158 x 160 at 0.6, 132 x 133 at 0.5.
-- walka-G: a layer under MINIMAP_SHORT (an 812 x 375 or 844 x 390 phone under the 58-px top bar) takes the 0.4 one, so
-- the arc stays clear of it.
PhoneHud.MINIMAP_TINY = 0.4
PhoneHud.MINIMAP_SHORT = 380
PhoneHud.MINIMAP = table.freeze({ w = 264, h = 266 })

-- The bottom-right arc (MobileSkills): attack button size, skill button size, arc radius, angles (degrees, 0 = right,
-- 90 = up) and the distance of the attack button from the corner.
-- HUD R02 (audit R01 telefon P2 + P3, accepted): the right thumb's zone. On a layer at least ARCS.tall.from high the
-- attack button is 84 in the corner and five 58-px skills stand on a wider arc (radius 156 from its centre), every
-- two buttons at least GAP_TOUCH apart, with room for the game's own jump button inside the arc (`jump`); the life
-- and resource potions right behind the arc (the potion next to it ~190 pt from the attack's centre, was ~290), the
-- page button "1/2" and the target button beside it, the further ring (sprint, mount, cloak) over the potions. A
-- shorter layer (Roblox's top bar on an 844 x 390 or 667 x 375 phone) has no room for that arc under the minimap:
-- its `short` arc keeps 76 / 56 on radius 141 (gaps 6.2) and its jump button between the second and third
-- skill, GAP_TOUCH from the attack's rim (package telefon's PhoneControls.jumpPlace, moved here by uklad-2). The constants
-- below are the short arc, which fits every layer: Hud/MobileSkills draws them until package telefon reads
-- PhoneHud.arc(h) (the places of a layer, `places`, already do).
export type Arc = { attack: number, skill: number, radius: number, angles: { number }, from: number? }
PhoneHud.ARCS = table.freeze({
	tall = table.freeze({
		attack = 84,
		skill = 58,
		radius = 156,
		angles = { 184, 159.25, 134.5, 109.75, 85 },
		from = 400,
	}),
	-- UI review 2, round 7: 56 on 141 (was 52 on 130), the gaps >= 6 to each other and to the minimap
	-- 2026-12-31: 54 (46 pt), so the gaps are GAP_TOUCH (8) as on the tall arc
	short = table.freeze({ attack = 76, skill = 54, radius = 141, angles = { 185, 159.5, 134, 108.5, 83 } }),
} :: { tall: Arc, short: Arc })
PhoneHud.ATTACK = PhoneHud.ARCS.short.attack
PhoneHud.SKILL = PhoneHud.ARCS.short.skill
PhoneHud.RADIUS = PhoneHud.ARCS.short.radius
PhoneHud.ANGLES = PhoneHud.ARCS.short.angles
PhoneHud.CORNER = { x = 8, y = 24 } -- y clears the EXP bar
-- HUD R02 (P3): one touch measure in points. 44 pt (Apple's least) is 52 virtual pixels at the phones' UI scale; the
-- right thumb's controls keep it (CONTROL) and stand at least GAP_TOUCH apart (the arc's buttons were 2 apart).
PhoneHud.MIN_TOUCH_PT = 44
PhoneHud.GAP_TOUCH = 8
-- The game's own jump button (package telefon, Roblox's is hidden): 52, inside the tall arc at `angle`, `radius` from
-- the attack's centre; inside the short arc halfway between its second and third skill, GAP_TOUCH off the attack.
-- On the short arc `gap` virtual pixels off the attack, about as far as off the skills.
PhoneHud.JUMP = table.freeze({ size = 52, angle = 146, radius = 78, gap = 12 })
-- walka-G: drag aiming from a skill button (SkillController.AimMove, Hud/MobileSkills), in points of the screen: the
-- drag starts aiming at `start` (releasing closer cancels), the full range at `full` (it was 150: a thumb by the
-- screen's edge reached 20-50 % of it).
PhoneHud.AIM = table.freeze({ start = 30, full = 90 })

-- The arc of a layer `h` high.
function PhoneHud.arc(h: number): Arc
	local tall = PhoneHud.ARCS.tall
	return if h >= (tall.from or math.huge) then tall else PhoneHud.ARCS.short
end

-- Virtual pixels in screen points at the phones' UI scale.
function PhoneHud.points(virtual: number): number
	return virtual * PhoneHud.SCALE
end

-- The left column: the row under the portrait (Auto, then the buffs), the stack from STACK_TOP in LINE-px lines down
-- to STACK_BOTTOM over the layer's bottom or 8 over the thumb zone's top (THUMB_TOP of the layer's height), whichever
-- is higher. The '+N' chip stands at the stack's right end (CHIP, Logic/HudStack.place).
PhoneHud.ROW_TOP = 93
PhoneHud.ROW = 52
PhoneHud.LINE = 52
PhoneHud.LINE_GAP = 8
PhoneHud.STACK_TOP = 153
PhoneHud.STACK_BOTTOM = 28
PhoneHud.STACK_WIDTH = 268 -- walka-G: +8 for the 52-wide chip (the panels keep 210)
PhoneHud.THUMB_TOP = 0.58
PhoneHud.CHIP = table.freeze({ w = 52, h = 52 }) -- walka-G: 44 pt on the screen

-- The M zone (centre): from M_LEFT to the drawer button less M_RIGHT, from M_TOP down to M_BOTTOM or 8 over the right
-- thumb's cluster (HUD R02; it was the mail icon). Its parts top down: the target's effect icons, the cast line, the
-- guide bar (only while M reaches M_BOTTOM).
PhoneHud.M_LEFT = 284 -- walka-G: 12 to the left (the stack ends at 276) for the 52-wide "⋯"
PhoneHud.M_TOP = 80 -- UI review 2, round 2: right under the 68-px target frame (was 104)
PhoneHud.M_BOTTOM = 222 -- walka-G: the guide bar 52 high (44 pt), right under the cast line
PhoneHud.M_RIGHT = 78 -- past the minimap's width: the drawer button (52), its gap (14) and 12 (10 points)

-- Widths of the elements that change on a phone.
PhoneHud.TARGET_WIDTH = 220
-- UI review 2, round 2: a monster's frame (no "⋯" beside it) takes up to this much of M, so its name stays on one line.
PhoneHud.MONSTER_WIDTH = 296
-- With a dungeon boss the boss comes first: his strip at the top of the centre column (`y`, `h`), the target as one low
-- line under it (`target` tall), then its effect icons over the cast line.
PhoneHud.BOSS = table.freeze({ y = 8, h = 40, gap = 8, target = 26 })
PhoneHud.CASTBAR_WIDTH = 220
PhoneHud.NAVBAR_WIDTH = 300 -- owner 2026-12-29: + the Stop / Go button
-- Every item of the stack ends 6 px left of the '+N' chip, so it can stand beside the chip in the stack's last line:
-- the panels, the arena's pill and the guide line (PANEL_WIDTH), the tracker, which grows down to the floor where the
-- chip stands (TRACKER_WIDTH), and the party's strip (PARTY_WIDTH: PARTY_TILES tiles of one line, PARTY_GAP apart, and
-- a PARTY_MORE wide "+N" tile). Package A review (owner 2026-11-10, "things covering each other"): wider ones (the
-- party 218, the event panels 220 and 240, the pill 280, the tracker 260) met the chip and went behind it, so a phone
-- could show nothing but '+N', and picking one from the list brought nothing back.
PhoneHud.PANEL_WIDTH = PhoneHud.STACK_WIDTH - PhoneHud.CHIP.w - 6
PhoneHud.TRACKER_WIDTH = PhoneHud.PANEL_WIDTH
-- HUD R02 uklad-2 (WPISY grupa, P5): four `PARTY_TILE` tiles, no "+N" tile (a party holds four others), the strip as
-- wide as fits PANEL_WIDTH (208 of 210).
PhoneHud.PARTY_TILES = 4
PhoneHud.PARTY_TILE = 49
PhoneHud.PARTY_GAP = 4
PhoneHud.PARTY_MORE = 0
PhoneHud.PARTY_WIDTH = PhoneHud.PARTY_TILES * PhoneHud.PARTY_TILE
	+ (PhoneHud.PARTY_TILES - 1) * PhoneHud.PARTY_GAP
	+ PhoneHud.PARTY_MORE
-- The Auto popover (Lure, Auto Hunt, Auto Potion): right of the Auto button over the row, an overlay the player opens.
PhoneHud.AUTO_POPOVER = table.freeze({ w = 3 * 52 + 4 * 8, h = 52 + 2 * 8 })

-- The minimap's scale on a layer `h` high.
function PhoneHud.minimapScale(h: number): number
	return if h >= PhoneHud.MINIMAP_TALL
		then PhoneHud.MINIMAP_SCALE
		elseif h >= PhoneHud.MINIMAP_SHORT then PhoneHud.MINIMAP_SMALL
		else PhoneHud.MINIMAP_TINY
end

-- The minimap's size on a layer `h` high (rounded like the zone map: 158 x 160, 132 x 133).
function PhoneHud.minimapSize(h: number): (number, number)
	local s = PhoneHud.minimapScale(h)
	return math.round(PhoneHud.MINIMAP.w * s), math.round(PhoneHud.MINIMAP.h * s)
end

-- The bottom of the stack on a layer `h` high: 28 over the bottom, or 8 over the thumb zone, whichever is higher.
function PhoneHud.stackBottom(h: number): number
	return math.min(h - PhoneHud.STACK_BOTTOM, math.round(PhoneHud.THUMB_TOP * h) - 8)
end

-- How many LINE-px lines the stack holds on a layer `h` high (the '+N' chip shares the last one).
function PhoneHud.stackLines(h: number): number
	local room = PhoneHud.stackBottom(h) - PhoneHud.STACK_TOP
	return math.max(0, math.floor((room + PhoneHud.LINE_GAP) / (PhoneHud.LINE + PhoneHud.LINE_GAP)))
end

-- The centre of skill button `i` (1..5) of the arc of a layer `h` high (default: the short arc, PhoneHud.ANGLES), as
-- offsets from the bottom-right corner (negative = left / up).
function PhoneHud.skillCenter(i: number, h: number?): (number, number)
	local arc = if h then PhoneHud.arc(h) else PhoneHud.ARCS.short
	local cx = -(PhoneHud.CORNER.x + arc.attack / 2)
	local cy = -(PhoneHud.CORNER.y + arc.attack / 2)
	local a = math.rad(arc.angles[i])
	return cx + math.cos(a) * arc.radius, cy - math.sin(a) * arc.radius
end

-- HUD R02: the right thumb's zone left of the arc (distances of a place's corner from the bottom-right corner): the
-- potions GAP_TOUCH left of the arc's lowest skill (the one next to it ~190 pt from the attack's centre), the page
-- and target buttons left of them on the bottom row, the further ring (sprint, mount, cloak) over the potions and the
-- mail icon at its end (owner 2026-10-21: only while parcels wait). Everything stays right of the thumbstick's zone on
-- the narrowest phone and under the M zone's cast line on the shortest layer.
local THUMB_X = 244
local POTIONS = table.freeze({ x = THUMB_X, y = 24, w = 180, h = 56 })
local FLASK_STEP = 62 -- Hud/PotionBar: 56 wide, 6 apart
local PAGE = table.freeze({ x = THUMB_X + 180 + 8, y = 24, w = 52, h = 52 })
-- round 7: 14 (12 real pixels) between the two, so a thumb does not turn the page instead of taking a target
local TARGET_BUTTON = table.freeze({ x = PAGE.x + 52 + 14, y = 24, w = 52, h = 52 })
-- 2026-12-31: 56 (was 64, larger than a skill)
local RING = table.freeze({ x = THUMB_X, y = 92, size = 56, step = 64 })
local MAIL = table.freeze({ x = RING.x + 3 * RING.step, y = RING.y, w = 52, h = 52 })
-- The top of the right thumb's cluster left of the arc, from the layer's bottom (the M zone ends 8 over it).
local CLUSTER_TOP = math.max(RING.y + RING.size, MAIL.y + MAIL.h)

-- The M zone of a w x h layer: left, top, right, bottom.
function PhoneHud.mZone(w: number, h: number): (number, number, number, number)
	local mw = PhoneHud.minimapSize(h)
	local clusterTop = h - CLUSTER_TOP
	return PhoneHud.M_LEFT, PhoneHud.M_TOP, w - (mw + PhoneHud.M_RIGHT), math.min(PhoneHud.M_BOTTOM, clusterTop - 8)
end

-- The guide bar's place in the M zone of a w x h layer (walka-G: 52 high, 44 points, right under the cast line).
local function navBarPlace(w: number, h: number): Place
	local left, top, right = PhoneHud.mZone(w, h)
	return {
		edge = "tl",
		x = left,
		y = top + 66,
		w = math.min(PhoneHud.NAVBAR_WIDTH, right - left),
		h = 52,
		touch = true,
	}
end

-- Whether the guide bar has its place in M (else it takes a line of the stack, Logic/HudStack "guide").
function PhoneHud.guideInM(w: number, h: number): boolean
	local _, _, _, bottom = PhoneHud.mZone(w, h)
	return bottom >= PhoneHud.M_BOTTOM
end

-- Every place of a w x h layer by name.
-- `flasks`: the potion slots shown now (1..3, the cloak's too; default 3): the page and target buttons stand right left of
-- them, so a thumb reaches them (they kept the room of empty slots).
PhoneHud.FLASKS = 3
function PhoneHud.places(w: number, h: number, flasks: number?): { [string]: Place }
	local spare = (PhoneHud.FLASKS - math.clamp(flasks or PhoneHud.FLASKS, 1, PhoneHud.FLASKS)) * FLASK_STEP
	local arc = PhoneHud.arc(h)
	local mw, mh = PhoneHud.minimapSize(h)
	local left, top, right = PhoneHud.mZone(w, h)
	local mWidth = right - left
	local out: { [string]: Place } = {
		-- left
		-- HUD R02 uklad-2: Hud/Portrait's 280 x 98 at PORTRAIT_SCALE (238 x 83, 2 over the Auto row)
		portrait = {
			edge = "tl",
			x = 8,
			y = 8,
			w = math.round(PhoneHud.PORTRAIT.w * PhoneHud.PORTRAIT_SCALE),
			h = math.round(PhoneHud.PORTRAIT.h * PhoneHud.PORTRAIT_SCALE),
			scale = PhoneHud.PORTRAIT_SCALE,
		},
		auto = { edge = "tl", x = 8, y = PhoneHud.ROW_TOP, w = 52, h = PhoneHud.ROW, touch = true },
		-- the blessing, elixirs, return bonus and effect icons, then their '+N'
		effects = { edge = "tl", x = 8 + 52 + 8, y = PhoneHud.ROW_TOP, w = PhoneHud.M_LEFT - 4 - 68, h = PhoneHud.ROW },
		stack = {
			edge = "tl",
			x = 8,
			y = PhoneHud.STACK_TOP,
			w = PhoneHud.STACK_WIDTH,
			h = 0,
			stack = true,
		},
		-- centre
		target = { edge = "tl", x = left, y = 8, w = PhoneHud.TARGET_WIDTH, h = 68 },
		-- the player menu's "⋯" right of the frame (4 px: the drawer button of the narrowest phone starts 48 px on)
		targetActions = { edge = "tl", x = left + PhoneHud.TARGET_WIDTH + 2, y = 8, w = 52, h = 52, touch = true },
		targetEffects = { edge = "tl", x = left, y = top, w = math.min(236, mWidth), h = 36 },
		-- the cast line: the cast bar, or the weapon pool's name while no cast runs (Hud/PoolLabel)
		castBar = { edge = "tl", x = left, y = top + 40, w = math.min(PhoneHud.CASTBAR_WIDTH, mWidth), h = 26 },
		-- right
		minimap = { edge = "tr", x = 8, y = 8, w = mw, h = mh, scale = PhoneHud.minimapScale(h) },
		menuToggle = { edge = "tr", x = mw + 14, y = 8, w = 52, h = 52, touch = true, control = true },
		-- the countdown stands inside the toggle (no badge under it)
		pvp = { edge = "tr", x = mw + 14, y = 66, w = 52, h = 52, touch = true, round = true },
		-- bottom
		attack = {
			edge = "br",
			x = PhoneHud.CORNER.x,
			y = PhoneHud.CORNER.y,
			w = arc.attack,
			h = arc.attack,
			touch = true,
			round = true,
			control = true,
		},
		page = {
			edge = "br",
			x = PAGE.x - spare,
			y = PAGE.y,
			w = PAGE.w,
			h = PAGE.h,
			touch = true,
			round = true,
			control = true,
		},
		targetButton = {
			edge = "br",
			x = TARGET_BUTTON.x - spare,
			y = TARGET_BUTTON.y,
			w = TARGET_BUTTON.w,
			h = TARGET_BUTTON.h,
			touch = true,
			round = true,
			control = true,
		},
		mail = { edge = "br", x = MAIL.x, y = MAIL.y, w = MAIL.w, h = MAIL.h, touch = true },
		potions = { edge = "br", x = POTIONS.x, y = POTIONS.y, w = POTIONS.w, h = POTIONS.h, touch = true },
		sprint = {
			edge = "br",
			x = RING.x,
			y = RING.y,
			w = RING.size,
			h = RING.size,
			touch = true,
			round = true,
			control = true,
		},
		mount = {
			edge = "br",
			x = RING.x + RING.step,
			y = RING.y,
			w = RING.size,
			h = RING.size,
			touch = true,
			control = true,
		},
		-- owner 2026-12-11: the Cloak of Luring (Hud/LureTouchButton, only while the account has cloak time)
		lureUse = {
			edge = "br",
			x = RING.x + 2 * RING.step,
			y = RING.y,
			w = RING.size,
			h = RING.size,
			touch = true,
			round = true,
			control = true,
		},
	}
	-- HUD R02: the game's own jump button inside the arc: the tall arc's own place; on the short one (uklad-2, from
	-- package telefon's PhoneControls.jumpPlace) halfway between skills 2 and 3, GAP_TOUCH off the attack's rim
	do
		local j = PhoneHud.JUMP
		local a, radius = math.rad(j.angle), j.radius
		if arc ~= PhoneHud.ARCS.tall then
			a = math.rad((arc.angles[2] + arc.angles[3]) / 2)
			radius = arc.attack / 2 + j.gap + j.size / 2
		end
		local jx = PhoneHud.CORNER.x + arc.attack / 2 - math.cos(a) * radius
		local jy = PhoneHud.CORNER.y + arc.attack / 2 + math.sin(a) * radius
		out.jump = {
			edge = "br",
			x = jx - j.size / 2,
			y = jy - j.size / 2,
			w = j.size,
			h = j.size,
			touch = true,
			round = true,
			control = true,
		}
	end
	if PhoneHud.guideInM(w, h) then
		out.navBar = navBarPlace(w, h)
	end
	for i = 1, #arc.angles do
		local dx, dy = PhoneHud.skillCenter(i, h)
		out[`skill{i}`] = {
			edge = "br",
			x = -dx - arc.skill / 2,
			y = -dy - arc.skill / 2,
			w = arc.skill,
			h = arc.skill,
			touch = true,
			round = true,
			control = true,
		}
	end
	return out
end

-- The top of the stack: the party strip is one of its lines (UI plan package A), so `others` no longer moves it.
PhoneHud.PARTY_ROW = 58 + 6
function PhoneHud.stackTop(_others: number?): number
	return PhoneHud.STACK_TOP
end

-- Whether the HUD takes the phone layout: a touch screen shorter than MAX_HEIGHT virtual pixels.
function PhoneHud.compact(touch: boolean, virtualHeight: number): boolean
	return touch and virtualHeight < PhoneHud.MAX_HEIGHT
end

-- The place of an element on a w x h layer (default: the reference phone), nil for an unknown name.
function PhoneHud.place(name: string, w: number?, h: number?): Place?
	if w and h then
		return PhoneHud.places(w, h)[name]
	end
	return PhoneHud.PLACES[name]
end

-- UDim2 parts and anchor point of a place: (xScale, xOffset, yScale, yOffset, anchorX, anchorY).
function PhoneHud.udim(place: Place): (number, number, number, number, number, number)
	local right = place.edge == "tr" or place.edge == "br"
	local bottom = place.edge == "bl" or place.edge == "br"
	return if right then 1 else 0,
		if right then -place.x else place.x,
		if bottom then 1 else 0,
		if bottom then -place.y else place.y,
		if right then 1 else 0,
		if bottom then 1 else 0
end

export type Rect = { left: number, top: number, right: number, bottom: number, round: boolean }

-- The rectangle of a place on a UI area of w x h virtual pixels.
function PhoneHud.rect(place: Place, w: number, h: number): Rect
	local height = if place.stack
		then PhoneHud.stackBottom(h) - place.y
		elseif place.bottom then h - place.bottom - place.y
		else place.h
	local left = if place.edge == "tr" or place.edge == "br" then w - place.x - place.w else place.x
	local top = if place.edge == "bl" or place.edge == "br" then h - place.y - height else place.y
	return { left = left, top = top, right = left + place.w, bottom = top + height, round = place.round == true }
end

-- The UI area (the HUD's layer) of a device in virtual pixels: the safe area under Roblox's top bar (`topBar` real
-- pixels, default 0), divided by the UI scale.
function PhoneHud.area(device: { w: number, h: number, insets: { number } }, topBar: number?): (number, number)
	local i = device.insets
	local top = math.max(i[2], topBar or 0)
	return (device.w - i[1] - i[3]) / PhoneHud.SCALE, (device.h - top - i[4]) / PhoneHud.SCALE
end

-- The thumbstick zone of a w x h layer (Logic/HudZones.THUMB as shares; kept here so HudZones stays above PhoneHud).
PhoneHud.THUMB = table.freeze({ x = 0.04, y = PhoneHud.THUMB_TOP, w = 0.26, h = 0.34 })
function PhoneHud.thumb(w: number, h: number): Rect
	local t = PhoneHud.THUMB
	return { left = w * t.x, top = h * t.y, right = w * (t.x + t.w), bottom = h * (t.y + t.h), round = false }
end

local function overlapRects(a: Rect, b: Rect): boolean
	return a.left < b.right and b.left < a.right and a.top < b.bottom and b.top < a.bottom
end

local function circle(r: Rect): (number, number, number)
	return (r.left + r.right) / 2, (r.top + r.bottom) / 2, math.min(r.right - r.left, r.bottom - r.top) / 2
end

-- walka-G: the distance between two placed elements' edges (circles for round buttons), 0 when they overlap.
function PhoneHud.gap(a: Rect, b: Rect): number
	if a.round and b.round then
		local ax, ay, ar = circle(a)
		local bx, by, br = circle(b)
		return math.max(0, math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2) - ar - br)
	end
	if a.round or b.round then
		local c, r = if a.round then a else b, if a.round then b else a
		local cx, cy, radius = circle(c)
		local nx = math.clamp(cx, r.left, r.right)
		local ny = math.clamp(cy, r.top, r.bottom)
		return math.max(0, math.sqrt((cx - nx) ^ 2 + (cy - ny) ^ 2) - radius)
	end
	local dx = math.max(0, a.left - b.right, b.left - a.right)
	local dy = math.max(0, a.top - b.bottom, b.top - a.bottom)
	return math.sqrt(dx * dx + dy * dy)
end

-- Whether two placed elements overlap (circles for two round buttons, circle against rectangle for one).
function PhoneHud.overlaps(a: Rect, b: Rect): boolean
	if not overlapRects(a, b) then
		return false
	end
	if a.round and b.round then
		local ax, ay, ar = circle(a)
		local bx, by, br = circle(b)
		return (ax - bx) ^ 2 + (ay - by) ^ 2 < (ar + br) ^ 2
	end
	if a.round or b.round then
		local c, r = if a.round then a else b, if a.round then b else a
		local cx, cy, radius = circle(c)
		local nx = math.clamp(cx, r.left, r.right)
		local ny = math.clamp(cy, r.top, r.bottom)
		return (cx - nx) ^ 2 + (cy - ny) ^ 2 < radius * radius
	end
	return true
end

-- Every pair of elements that overlap on a w x h area, as "a / b" strings, the elements reaching off the area and (UI
-- plan package A) the faults: an element in the thumb zone ("name in the thumb zone") and a touch target under its
-- minimum, CONTROL for the right thumb's controls and MIN_TOUCH for the others ("name 40 < 44").
function PhoneHud.problems(w: number, h: number): ({ string }, { string }, { string })
	local places = PhoneHud.places(w, h)
	local names = {}
	for name in places do
		table.insert(names, name)
	end
	table.sort(names)
	local rects: { [string]: Rect } = {}
	local outside = {}
	for _, name in names do
		local r = PhoneHud.rect(places[name], w, h)
		rects[name] = r
		if r.left < 0 or r.top < 0 or r.right > w or r.bottom > h or r.bottom <= r.top then
			table.insert(outside, name)
		end
	end
	local clashes = {}
	for i, a in names do
		for j = i + 1, #names do
			local b = names[j]
			if PhoneHud.overlaps(rects[a], rects[b]) then
				table.insert(clashes, `{a} / {b}`)
			end
		end
	end
	local faults = {}
	local thumb = PhoneHud.thumb(w, h)
	for _, name in names do
		local place = places[name]
		if PhoneHud.overlaps(rects[name], thumb) then
			table.insert(faults, `{name} in the thumb zone`)
		end
		if place.touch then
			local least = if place.control then PhoneHud.CONTROL else PhoneHud.MIN_TOUCH
			local side = math.min(place.w, place.h)
			if side < least then
				table.insert(faults, `{name} {side} < {least}`)
			end
			-- walka-G: measured on the screen, in points
			local points = PhoneHud.points(side)
			if points < PhoneHud.MIN_POINTS - 1e-6 then
				table.insert(faults, `{name} {math.round(points)} pt < {PhoneHud.MIN_POINTS} pt`)
			end
		end
	end
	-- walka-G: two touch targets closer than TOUCH_GAP (a thumb hits the neighbour)
	for i, a in names do
		for j = i + 1, #names do
			local b = names[j]
			if places[a].touch and places[b].touch then
				local apart = PhoneHud.gap(rects[a], rects[b])
				if apart < PhoneHud.TOUCH_GAP then
					table.insert(faults, `{a} / {b} {math.round(apart * 10) / 10} apart`)
				end
			end
		end
	end
	return clashes, outside, faults
end

-- The places of the 844 x 390 phone of DEVICES without a top bar: the reference set for code and specs that need one
-- place by name (every place but the minimap, the M zone's and the stack's ends is the same on each phone).
local REFERENCE_W = (844 - 47 - 47) / PhoneHud.SCALE
local REFERENCE_H = (390 - 0 - 21) / PhoneHud.SCALE
PhoneHud.PLACES = table.freeze(PhoneHud.places(REFERENCE_W, REFERENCE_H))

return PhoneHud
