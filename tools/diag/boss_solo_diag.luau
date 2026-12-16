--!strict
-- Boss difficulty report (2026-12-09, owner: "bosses must be hard solo"): fight length for 1-5 players, solo at the
-- boss level and a few levels above, the biggest hits. Run: lune run tools/diag/boss_solo_diag.luau
local B = require("../../tests/Balance")
local Bosses = require("../../src/shared/Data/Bosses")

for _, bossId in { "grimrok", "morvane", "azgor", "vaelgrath" } do
	local def = Bosses.byId[bossId] :: any
	local L = def.level - 1
	local line = `{bossId} L{def.level} enrage {def.enrageAfter}s:`
	for n = 1, 5 do
		local f = B.bossFight(bossId, B.team(n, L))
		line ..= ` {n}p={string.format("%.1f", f.seconds / 60)}m`
		if n == 1 then
			line ..= ` (hp {math.floor(f.hp)})`
		end
	end
	print(line)
	for _, gap in { 0, 3, 5 } do
		local s = B.bossNoSupport(bossId, 1, def.level + gap)
		local m = s.members[1]
		print(
			`  solo L{def.level + gap} {m.classId}: {string.format("%.1f", s.seconds / 60)} min, intake/sustain {string.format(
				"%.2f",
				m.ratio
			)}, biggest {string.format("%.2f", m.biggest)}, split {string.format(
				"%.2f",
				s.fight.mechanics.split[m.classId] or 0
			)}, channel broken {tostring(s.fight.mechanics.channelBroken)}`
		)
	end
end

-- parties with skills (the S91 no-support builds) at the boss level - 1; 2026-12-15 goal (Data/Bosses.FEW): 3 players
-- ~4-5 min (Grimrok ~3-4), 2 players ~6-8, solo past the fury wall
local BossScaling = require("../../src/shared/Logic/BossScaling")
for _, bossId in { "grimrok", "morvane", "azgor", "vaelgrath" } do
	local def = Bosses.byId[bossId] :: any
	local line = `{bossId} with skills L{def.level - 1} (fury wall {BossScaling.furyWall(def)} s):`
	for n = 1, 5 do
		local s = B.bossNoSupport(bossId, n, def.level - 1)
		line ..= ` {n}p={string.format("%.1f", s.seconds / 60)}m`
	end
	print(line)
end

-- the golden circle (Data/Bosses.SPLIT): the share of its own max HP a fighter takes, inside / nobody inside
print(`golden circle: inside {Bosses.SPLIT.inside} max HP each (any party), nobody inside {Bosses.SPLIT.empty} each`)
