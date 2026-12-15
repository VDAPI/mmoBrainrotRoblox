--!strict
-- audyt-spolecznosc 2026-12-15 (druzyna P2, P4): what the party frames and the party window say about a member "here and
-- now", from the state branch `party` (PartyService) and the local character's place. Pure (Lune tests).
--   status       dead / away (the connection dropped, PartyService P5) / far (another map or past
--                Progression.partyRange: no share of a kill) / outOfHeal (past the Cleric's heal range) / near
--   nearCount    the members (the local player too) sharing a kill now: alive, same map, within partyRange
--   awayLeft     whole seconds left of a dropped member's place

local Progression = require("../Data/Progression")
local SkillData = require("../Data/Skills")

local PartyView = {}

export type Status = "dead" | "away" | "far" | "outOfHeal" | "near"
export type Place = { map: string?, x: number?, z: number? }
export type Member = { id: number, map: string?, x: number?, z: number?, dead: boolean? }

PartyView.RANGE = Progression.partyRange
-- the Cleric's single-target heal (Data/Skills "heal"); 30 if the skill ever goes
local heal = SkillData.get("heal")
PartyView.HEAL_RANGE = if heal and heal.range then heal.range else 30

-- Flat distance between the local place and a member on the same map; nil when either has no place or the maps differ.
function PartyView.distance(me: Place?, member: Member): number?
	if not me or me.map == nil or me.map == "" or member.map ~= me.map then
		return nil
	end
	if me.x == nil or me.z == nil or member.x == nil or member.z == nil then
		return nil
	end
	local dx, dz = member.x - me.x, member.z - me.z
	return math.sqrt(dx * dx + dz * dz)
end

function PartyView.status(me: Place?, member: Member, away: boolean?): Status
	if away then
		return "away"
	end
	if member.dead then
		return "dead"
	end
	local d = PartyView.distance(me, member)
	if d == nil or d > PartyView.RANGE then
		return "far"
	end
	if d > PartyView.HEAL_RANGE then
		return "outOfHeal"
	end
	return "near"
end

-- (near, total): members sharing a kill now (the local player counts when alive) and all members incl. the dropped.
function PartyView.nearCount(me: Place?, myId: number, members: { Member }, awayCount: number?): (number, number)
	local near = 0
	for _, member in members do
		if member.id == myId then
			if not member.dead then
				near += 1
			end
		else
			local status = PartyView.status(me, member)
			if status == "near" or status == "outOfHeal" then
				near += 1
			end
		end
	end
	return near, #members + (awayCount or 0)
end

-- Whole seconds left of a dropped member's place (`back` = server time the place ends).
function PartyView.awayLeft(back: number?, serverNow: number): number
	if type(back) ~= "number" then
		return 0
	end
	return math.max(0, math.floor(back - serverNow))
end

return PartyView
