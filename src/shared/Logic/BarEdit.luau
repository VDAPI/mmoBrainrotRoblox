--!strict
-- The skill bar inside the skills window (audit R01 okno-umiejetnosci P3, 2026-12-16): what a tap on one of its slots
-- does, the same on PC and on the phone (the HUD's arc has no editing). Pure: SkillsWindow/BarStrip sends the steps
-- (SetPoolBar(pool, slot, skillId?) each; the server keeps a skill in one slot only, so placing a skill clears its old
-- slot).
--   * a slot armed before: a tap on another slot moves the armed skill there and the other slot's skill (if any) into
--     the armed slot (a swap); a tap on the armed slot itself disarms it;
--   * nothing armed, a skill selected in the window that is not on the bar: a tap on an empty slot puts it there;
--   * nothing armed: a tap on a filled slot arms it (gold frame, its "×" clears it);
--   * anything else does nothing.

local BarEdit = {}

export type Step = { slot: number, skillId: string? }
export type Result = {
	kind: "swap" | "move" | "place" | "arm" | "disarm" | "none",
	steps: { Step }, -- server calls in order
	armed: number?, -- the armed slot after the tap
}

local function at(bar: { [string]: string }?, slot: number): string?
	if type(bar) ~= "table" then
		return nil
	end
	local id = bar[tostring(slot)]
	return if type(id) == "string" and id ~= "" then id else nil
end

local function onBar(bar: { [string]: string }?, skillId: string): boolean
	if type(bar) ~= "table" then
		return false
	end
	for _, id in bar do
		if id == skillId then
			return true
		end
	end
	return false
end

-- `bar`: slot ("1".."10") -> skill id; `slot`: the tapped slot; `armed`: the slot armed before (nil: none);
-- `selected`: the skill selected in the window that can go on this bar (nil: none, or a passive / locked one).
function BarEdit.tap(bar: { [string]: string }?, slot: number, armed: number?, selected: string?): Result
	local here = at(bar, slot)
	if armed ~= nil then
		if armed == slot then
			return { kind = "disarm", steps = {}, armed = nil }
		end
		local moving = at(bar, armed)
		if moving == nil then
			-- the armed slot was emptied meanwhile: the tap starts over
			return BarEdit.tap(bar, slot, nil, selected)
		end
		local steps: { Step } = { { slot = slot, skillId = moving } }
		if here ~= nil then
			table.insert(steps, { slot = armed, skillId = here })
			return { kind = "swap", steps = steps, armed = nil }
		end
		return { kind = "move", steps = steps, armed = nil }
	end
	if here == nil then
		if selected ~= nil and not onBar(bar, selected) then
			return { kind = "place", steps = { { slot = slot, skillId = selected } }, armed = nil }
		end
		return { kind = "none", steps = {}, armed = nil }
	end
	return { kind = "arm", steps = {}, armed = slot }
end

return BarEdit
