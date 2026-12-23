--!strict
-- Mastery feats of a won boss fight (audit lochy 2026-12-15): what the party did well, for the achievements of the set
-- counter `bossFeats` (Data/Achievements, cosmetic rewards only: titles, never power). Pure (Lune): the boss scripts
-- count (Entities/BossScripts), DungeonService sends the feats with the "boss" event.
--
--   vg_warm      Vaelgrath: nobody of the party froze in the storm (no full storm blow), phase 3 reached
--   vg_zero      Vaelgrath: every Absolute Zero broken (at least one cast)
--   vg_swift     Vaelgrath: the fight won under FAST_SECONDS
--   az_coolhead  Azgor: nobody burned on the lava of phase 3 (phase 3 reached)

export type Stats = {
	seconds: number, -- from the boss's rise to the kill
	phase: number, -- the last phase reached
	channels: number, -- channels (Absolute Zero) cast
	broken: number, -- channels broken
	frozen: number?, -- Vaelgrath: full storm blows on fighters
	burns: number?, -- Azgor: lava burns on fighters
}

local BossFeats = {}

BossFeats.FAST_SECONDS = 270 -- 4.5 min (bossy.pomysly A8; 3.5 before, the model's party of 3 needs 4.8, of 5 3.9)

-- Every feat id (achievements, tests).
BossFeats.ids = table.freeze({ "vg_warm", "vg_zero", "vg_swift", "az_coolhead" })

function BossFeats.of(bossId: string, s: Stats): { string }
	local out = {}
	if bossId == "vaelgrath" then
		if s.phase >= 3 and (s.frozen or 0) == 0 then
			table.insert(out, "vg_warm")
		end
		if s.channels > 0 and s.broken >= s.channels then
			table.insert(out, "vg_zero")
		end
		if s.seconds < BossFeats.FAST_SECONDS then
			table.insert(out, "vg_swift")
		end
	elseif bossId == "azgor" then
		if s.phase >= 3 and (s.burns or 0) == 0 then
			table.insert(out, "az_coolhead")
		end
	end
	return out
end

return BossFeats
