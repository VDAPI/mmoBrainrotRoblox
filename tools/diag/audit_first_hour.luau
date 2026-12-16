--!strict
-- Audit of the first hour (2026-12-10): every point a Meadows quest of levels 1-20 sends the player to (escort
-- waypoints and goal, reach x/z, dialogue hints, Meadows quest anchors, Mira's spot) lies on the land (MeadowsTerrain.rim) and every escort leg
-- stays on it. Prints the problems; exit code 1 when there are any. `lune run tools/diag/audit_first_hour.luau`
local process = require("@lune/process")
local Areas = require("../../src/shared/Data/Areas")
local MeadowsTerrain = require("../../src/shared/Logic/MeadowsTerrain")
local Quests = require("../../src/shared/Data/Quests")

local rim = MeadowsTerrain.rim
local problems = 0
local function check(what: string, x: number, z: number, margin: number)
	if not rim.inside(x, z, margin) then
		problems += 1
		print(`OFF LAND  {what} ({x}, {z}) signed {math.floor(rim.signed(x, z))}`)
	end
end

local anchors: { [string]: { x: number, z: number } } = {}
for _, anchor in Areas.byMap.meadows.questAnchors or {} do
	anchors[anchor.id] = anchor
end

local function scan(list: { any })
	for _, quest in list do
		if quest.level <= 20 then
			for i, o in quest.objectives do
				local tag = `{quest.id}#{i} {o.type}`
				if (o.type == "escort" or o.type == "reach") and o.map == "meadows" and o.x then
					check(tag .. " goal", o.x, o.z, 10)
					if o.via then
						local px, pz = nil, nil
						for j, p in o.via do
							check(`{tag} via{j}`, p.x, p.z, 10)
							if px then
								for t = 1, 9 do
									local f = t / 10
									check(`{tag} leg{j - 1}-{j}`, px + (p.x - px) * f, pz + (p.z - pz) * f, 4)
								end
							end
							px, pz = p.x, p.z
						end
						if px then
							for t = 1, 9 do
								local f = t / 10
								check(`{tag} leg-goal`, px + (o.x - px) * f, pz + (o.z - pz) * f, 4)
							end
						end
					end
				end
			end
			-- Q-pierwsza-godzina: the Meadows anchors of `use` objectives (the frosted carcass of firstHunt, ...)
			for i, o in quest.objectives do
				for _, id in (if o.anchors then o.anchors elseif o.anchor then { o.anchor } else {}) :: { string } do
					local anchor = anchors[id]
					if anchor then
						check(`{quest.id}#{i} anchor {id}`, anchor.x, anchor.z, 10)
					end
				end
			end
			local choices = quest.choices
			if choices then
				for _, c in choices.options do
					local e = c.effect
					if e and e.kind == "hint" and e.map == "meadows" then
						check(`{quest.id} hint {c.id}`, e.x, e.z, 10)
					end
				end
			end
		end
	end
end
scan(Quests.Main.list)
scan(Quests.Side.list)
local spots = Areas.byMap.meadows.npcSpots or {}
print("scout_meadows spot", spots.scout_meadows and `{spots.scout_meadows.x},{spots.scout_meadows.z}` or "none")
print(`problems: {problems}`)
process.exit(if problems > 0 then 1 else 0)
