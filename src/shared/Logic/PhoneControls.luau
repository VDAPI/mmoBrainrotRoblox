--!strict
-- HUD R02 (package `telefon`, audit R01 telefon P1 + P3, accepted): the right thumb's controls on a phone that
-- Logic/PhoneHud (package `uklad`, its numbers are not changed here) leaves to the drawing code.
--
-- * `jumpPlace`: the game's own jump button (Hud/JumpButton; Roblox's own TouchGui jump button is hidden, it lay on
--   ~70% of the attack button). A tall layer has PhoneHud's `jump` place; a short one (Roblox's top bar on an
--   844 x 390 or 667 x 375 phone) has none, so the button takes the same size inside the short arc: between its
--   second and third skill, GAP_TOUCH from the attack button's rim (no number of its own, all from PhoneHud).
-- * `arcBox`: the box from the layer's bottom-right corner that holds the five skills of the arc (Hud/MobileSkills
--   binds it as one element of the player's HUD layout, UI/HudSlots "actionBar").
-- * `dots`: the page button's five dots, what the other page holds ("ready", "cooling", "empty"), so the player sees
--   a ready skill there without turning the page (audit P3).
-- Pure; tests/phonecontrols.spec checks the jump on every phone under every top bar against every PhoneHud place.

local PhoneHud = require("./PhoneHud")
local SkillData = require("../Data/Skills")
local SkillSlotState = require("./SkillSlotState")

local PhoneControls = {}

-- Skills on one page of the arc (two pages: slots 1-5 and 6-10).
PhoneControls.PAGE_SIZE = 5

-- The place of the jump button on a w x h layer (a round touch control of PhoneHud.JUMP.size).
function PhoneControls.jumpPlace(w: number, h: number): PhoneHud.Place
	local own = PhoneHud.places(w, h).jump
	if own then
		return own
	end
	local arc = PhoneHud.arc(h)
	local j = PhoneHud.JUMP
	local angle = math.rad((arc.angles[2] + arc.angles[3]) / 2)
	local radius = arc.attack / 2 + PhoneHud.GAP_TOUCH + j.size / 2
	local cx = PhoneHud.CORNER.x + arc.attack / 2 - math.cos(angle) * radius
	local cy = PhoneHud.CORNER.y + arc.attack / 2 + math.sin(angle) * radius
	return {
		edge = "br",
		x = cx - j.size / 2,
		y = cy - j.size / 2,
		w = j.size,
		h = j.size,
		touch = true,
		round = true,
		control = true,
	}
end

-- Width and height of the box from the layer's bottom-right corner that holds the arc's five skills.
function PhoneControls.arcBox(w: number, h: number): (number, number)
	local places = PhoneHud.places(w, h)
	local bw, bh = 0, 0
	for i = 1, PhoneControls.PAGE_SIZE do
		local p = places[`skill{i}`]
		if p then
			bw = math.max(bw, p.x + p.w)
			bh = math.max(bh, p.y + p.h)
		end
	end
	return bw, bh
end

export type Dot = "ready" | "cooling" | "empty"

-- The other page's five dots: `hotbar` (character.hotbar, slot string -> skill id), `cooldowns` (the `skills` state
-- branch), server time `now`, `page` the page shown now (0 or 1). A skill counts as ready once its own cooldown is
-- over (the global cooldown passes in a moment and is not shown).
function PhoneControls.dots(hotbar: any, cooldowns: any, now: number, page: number): { Dot }
	local other = 1 - page
	local out: { Dot } = {}
	for i = 1, PhoneControls.PAGE_SIZE do
		local slot = other * PhoneControls.PAGE_SIZE + i
		local id = if type(hotbar) == "table" and slot <= SkillData.HOTBAR_SLOTS then hotbar[tostring(slot)] else nil
		if type(id) ~= "string" or SkillData.get(id) == nil then
			out[i] = "empty"
		else
			local own = SkillSlotState.remaining(cooldowns, id, now)
			out[i] = if own > 0 then "cooling" else "ready"
		end
	end
	return out
end

-- How many of the dots are ready (the page button's amber rim while any is).
function PhoneControls.readyCount(dots: { Dot }): number
	local n = 0
	for _, d in dots do
		if d == "ready" then
			n += 1
		end
	end
	return n
end

return PhoneControls
