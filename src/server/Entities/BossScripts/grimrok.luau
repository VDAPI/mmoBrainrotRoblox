--!strict
-- Grimrok, Goblin Warchief (DESIGN §16), the first boss and the school of bosses (lochy-R01). The data drives the fight
-- (Data/Bosses, BossTuning): phase 1 only the sweep (cone at the tank) and the leap on a random player (with its shock
-- ring); phase 2 (70 %) a shield wave of goblin scouts (4 solo, 8 from two) while he throws fans
-- of axes from the centre, then the ground splitter, the bombs and the axes at a kiting fighter; phase 3 (35 %) the
-- war drums, the chieftain's boulder (stand together in the golden circle), the whirlwind with its axes and +25 % speed. A fighter who never beat him gets a short hint under the boss bar at each first threat. The red war
-- paint of phase 3 is in Data/MonsterLooks (phases), applied by clients when the Phase attribute changes (S24).

-- The script adds the war drums (bossy.pomysly B4): one at the foot of each gallery calls scouts (Data/Bosses
-- Summon.drums) until a fighter runs up to it; Grimrok fights on meanwhile, without a shield.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArenaSign = require(script.Parent.Parent.ArenaSign)
local BossTuning = require(ReplicatedStorage.Shared.Data.BossTuning)

local Grimrok = {}

local GOLD = "#E8C25A" -- gold = come here (the telegraph colours)
local WOOD = "#6B4426"

local function sideOf(x: number): number
	return if x < 0 then -1 else 1
end

function Grimrok.onPhase(boss: any, phase: number)
	if phase ~= 3 or boss.drums then
		return
	end
	local rule = BossTuning.drums
	boss.drums = {}
	for _, side in { -1, 1 } do
		local at = (boss.centre :: CFrame).Position + Vector3.new(side * rule.out, 0, 0)
		local body = ArenaSign.column("GrimrokDrum", 3, 5, at, WOOD, 0)
		body.Material = Enum.Material.Wood
		boss.drums[side] = {
			at = at,
			parts = {
				body,
				ArenaSign.disc("GrimrokDrumRing", rule.reach, at + Vector3.new(0, 0.05, 0), GOLD, 0.35),
				ArenaSign.column("GrimrokDrumBeam", 0.6, 30, at, GOLD, 0.4),
			},
		}
	end
end

-- Whether the drum of the anchor's side still calls.
function Grimrok.calls(boss: any, anchor: { number }): boolean
	if boss.drums and not boss.drums[sideOf(anchor[1])] then
		return false
	end
	local alive = 0
	for _, helper in boss.summons do
		alive += if helper:IsAlive() then 1 else 0
	end
	return alive < BossTuning.drums.most
end

local function silence(boss: any, side: number)
	local drum = boss.drums[side]
	boss.drums[side] = nil
	for _, part in drum.parts do
		part:Destroy()
	end
end

function Grimrok.onTick(boss: any, now: number): boolean?
	if not boss.drums then
		return nil
	end
	for side, drum in boss.drums do
		drum.parts[3].Transparency = 0.3 + 0.5 * math.abs(math.sin(now * 4)) -- the beat
		for _, player in boss.services.fighters() do
			local p = boss.services.position(player)
			if p and Vector3.new(p.X - drum.at.X, 0, p.Z - drum.at.Z).Magnitude <= BossTuning.drums.reach then
				silence(boss, side)
				local left = next(boss.drums) ~= nil
				boss.services.announce(if left then "boss.grimrok.drumDown" else "boss.grimrok.drumsDown", nil)
				return nil
			end
		end
	end
	return nil
end

function Grimrok.onDestroy(boss: any)
	for side in table.clone((boss.drums or {}) :: { [number]: any }) do
		silence(boss, side)
	end
end

return Grimrok
