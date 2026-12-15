--!strict
-- Audit lochy R01 "telegrafy" (P6, owner 2026-12-15): what the dungeon boss bar (Controllers/DungeonController) counts
-- down to and where its phase marks stand. The 15 min limit misled ("6:00 left" just as the enrage kills everyone):
-- the bar counts to the enrage, then to the fury, and only then the limit. Pure (Lune).
--   next(boss, now)   "enrage" | "fury" | "limit" and the seconds left to it (state branch `boss`: endsAt, enrageAt?,
--                     furyAt?, enraged; server time)
--   marks(phases)     the HP shares of the phase thresholds (Data/Bosses `phases`, e.g. { 0.7, 0.35 }), in (0, 1)

local BossClock = {}

export type Kind = "enrage" | "fury" | "limit"

function BossClock.next(boss: { [string]: any }, now: number): (Kind, number)
	local enrageAt = tonumber(boss.enrageAt)
	if enrageAt and not boss.enraged and enrageAt > now then
		return "enrage", enrageAt - now
	end
	local furyAt = tonumber(boss.furyAt)
	if furyAt and furyAt > now then
		return "fury", furyAt - now
	end
	return "limit", math.max(0, (tonumber(boss.endsAt) or now) - now)
end

function BossClock.marks(phases: { number }?): { number }
	local out: { number } = {}
	local list: { number } = phases or {}
	for _, share in list do
		if share > 0 and share < 1 then
			table.insert(out, share)
		end
	end
	return out
end

return BossClock
