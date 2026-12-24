--!strict
-- The level-up scenes at given moments as JSON for klatki.py: the very functions the game draws (Logic/LevelUpScene).
-- Run from the repo root:
--   lune run tools/postac/awans/klatki.luau OUT_DIR [ID,ID|all] [SECONDS,SECONDS|-] [now]
-- `now`: the scenes as the game plays them today, before the uploads (LevelUpScene.NEEDS, stand-ins).
-- Without moments: six over the scene, the fourth at its climax. FINE cuts of a band stand between two of its beams.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local CosmeticRules = require("../../../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local LevelUpScene = require("../../../src/shared/Logic/LevelUpScene")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")
local pl = require("../../../src/shared/Data/Localization/pl")

local FINE = 28
local out = process.args[1]
local wanted = process.args[2] or "all"
local today = process.args[4] == "now"

local function dump(id: string, def: any)
	local look = CosmeticRules.levelUpStyle(def)
	local scene = LevelUpScene.build(look, not today)
	local times: { number } = {}
	if process.args[3] and process.args[3] ~= "-" then
		for _, text in string.split(process.args[3], ",") do
			table.insert(times, tonumber(text) :: number)
		end
	else
		local p, s = scene.peak, scene.seconds
		if p < 0.5 then
			p = 0.5 -- the effect of before has no climax: its middle
		end
		times = { 0.28 * p, 0.55 * p, 0.8 * p, p, p + 0.42 * (s - p), p + 0.76 * (s - p) }
	end
	local actors, files = {}, {}
	local function file(key: string?): string?
		if key and not files[key] then
			local entry = VfxTextures.get(key) :: any
			files[key] = {
				file = entry.file,
				stand = if entry.id == "" and entry.stand then VfxTextures.get(entry.stand).file else entry.file,
			}
		end
		return key
	end
	for _, a in scene.actors do
		local frames = {}
		for _, t in times do
			if a.pose then
				table.insert(frames, { a.pose(t) } :: any)
			elseif a.node then
				local nodes = {}
				local n = (a.count or 1) * FINE
				for i = 0, n do
					table.insert(nodes, { a.node(t, i / n) })
				end
				table.insert(frames, nodes :: any)
			end
		end
		table.insert(actors, {
			kind = a.kind,
			shape = a.shape,
			mesh = a.mesh,
			material = a.material,
			texture = file(a.texture),
			color = a.color,
			color2 = a.color2,
			emission = a.emission,
			count = a.count,
			point = a.point,
			sharp = a.sharp,
			tip = a.tip,
			turning = a.turning,
			half = a.half,
			extra = a.extra,
			frames = frames,
		})
	end
	for _, b in scene.bursts do
		file(b.texture)
	end
	fs.writeFile(
		`{out}/{id}.json`,
		serde.encode("json", {
			look = { look.color, look.color2 },
			id = id,
			name = if def then pl[`cosmetic.{id}`] else "Bez kosmetyku",
			style = scene.style,
			seconds = scene.seconds,
			peak = scene.peak,
			light = scene.light,
			times = times,
			fine = FINE,
			actors = actors,
			bursts = scene.bursts,
			files = files,
			cost = LevelUpScene.cost(scene, false),
			reduced = LevelUpScene.cost(scene, true),
		})
	)
end

fs.writeDir(out)
if wanted == "all" or wanted == "levelup_none" then
	dump("levelup_none", nil)
end
for _, def in Cosmetics.list do
	if def.kind == "levelup" and (wanted == "all" or table.find(string.split(wanted, ","), def.id)) then
		dump(def.id, def)
	end
end
