--!strict
-- What an admin can make a boss do (/boss cast <boss> <id>, Entities/Boss.AdminCast): one flat id list per boss, made of
-- its attacks (Data/Bosses), its patterns outside them (Data/BossTuning.patterns / extra, by pattern id), the events of
-- its script (BossScripts `events`) and the common ones: phase<n>, enrage, fury, stillQuake, unshield. Pure.

local BossTuning = require("../Data/BossTuning")
local Bosses = require("../Data/Bosses")

local BossCasts = {}

export type Kind =
	"attack"
	| "ambient"
	| "far"
	| "shield"
	| "event"
	| "phase"
	| "enrage"
	| "fury"
	| "stillQuake"
	| "unshield"
-- `n` = the phase of "phase", the index in the boss's ambient patterns of "ambient"
export type Entry = { id: string, kind: Kind, n: number? }

-- Every entry of a boss, without repeats (a pattern used twice is listed once); `events` = its script's event ids.
function BossCasts.list(def: Bosses.BossDef, events: { string }): { Entry }
	local out: { Entry } = {}
	local seen: { [string]: boolean } = {}
	local function add(id: string, kind: Kind, n: number?)
		if not seen[id] then
			seen[id] = true
			table.insert(out, { id = id, kind = kind, n = n })
		end
	end
	for _, attack in def.attacks do
		add(attack.id, "attack")
	end
	local patterns = (BossTuning.patterns :: any)[def.id]
	for i, entry in (if patterns and patterns.ambient then patterns.ambient else {}) :: { any } do
		add(entry.pattern, "ambient", i)
	end
	local extra = (BossTuning.extra :: any)[def.id] or {}
	if extra.shield then
		add(extra.shield.pattern, "shield")
	end
	if extra.far then
		add(extra.far.pattern, "far")
	end
	for _, id in events do
		add(id, "event")
	end
	for phase = 1, #def.phases + 1 do
		add(`phase{phase}`, "phase", phase)
	end
	add("enrage", "enrage")
	if not def.world then
		add("fury", "fury")
		add("stillQuake", "stillQuake")
		add("unshield", "unshield")
	end
	return out
end

return table.freeze(BossCasts)
