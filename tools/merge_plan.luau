--!strict
-- 2027-01-01 (lagi): which meshes of a city building may be drawn as one (tools/kit/merge_meshes.py merges them).
--   lune run tools/merge_plan.luau <model> <names.json: mesh names of its import file> <out.json>
-- Writes { [mesh] = { into = "<merged mesh>", color = { r, g, b } } }: the colour the game would paint it in
-- (Logic/KitPaint), for the vertices. A mesh left out of the plan stays as it is: glowing and glass ones (the day and
-- night colours are the client's), see-through, moving and tagged ones, the hidden ground and the marker. Meshes that
-- hide indoors only join others of the same prefix, those without a shadow only each other.
-- A kit model (Data/Kit: a stall, a wall piece) must stand on its hidden shell pieces (KitCollision.modelCollides false):
-- one that collides by its own meshes would close the gaps between them once they are one.

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Kit = require("../src/shared/Data/Kit")
local KitCollision = require("../src/shared/Logic/KitCollision")
local KitColors = require("../src/shared/Data/KitColors")
local KitPaint = require("../src/shared/Logic/KitPaint")
local KitShadow = require("../src/shared/Logic/KitShadow")
local Town = require("../src/shared/Data/Town")

local OWN = { "__ref", "anim_", "kolo_", "lantern", "lustro", "mgla" }

local function prefixOf(name: string, list: { string }): string?
	for _, prefix in list do
		if string.sub(name, 1, #prefix) == prefix then
			return prefix
		end
	end
	return nil
end

local geo: any = nil
for _, model in Town.models do
	if model.geo.model == process.args[1] then
		geo = model.geo
	end
end
if not geo then
	local name = process.args[1]
	for key, entry in Kit.slots :: any do
		for _, list in entry do
			for _, first in if type(list) == "table" then list else {} do
				local variant = first
				while variant do
					if variant.model == name then
						assert(not KitCollision.modelCollides(key), `{name} collides by itself ({key})`)
						assert(
							not (variant.colors or variant.paints or variant.paint or variant.tint),
							`{name} is repainted`
						)
						geo = { colors = KitColors[name], transparent = Kit.TRANSPARENT, hide = {} }
					end
					variant = variant.fallback
				end
			end
		end
	end
end
assert(geo and geo.colors, `no town or kit model {process.args[1]}`)

local plan: { [string]: { into: string, color: { number } } } = {}
local members: { [string]: { string } } = {}
for _, mesh: string in serde.decode("json", fs.readFile(process.args[2])) :: any do
	local base, material = string.match(mesh, "^(.-)__(%a+)$")
	local hex = base and KitPaint.color(geo.colors, base)
	local own = not hex or material == "Neon" or material == "Glass" or geo.transparent[base] ~= nil
	for _, word in OWN do
		own = own or string.find(mesh, word, 1, true) ~= nil
	end
	if own or prefixOf(mesh, geo.hide) then
		continue
	end
	local indoors = if geo.interior then prefixOf(mesh, geo.interior.hide) else nil
	local casts = KitShadow.casts(mesh) and not string.find(mesh, "fuga", 1, true)
	local head = if not indoors then "" elseif string.sub(indoors, -1) == "_" then indoors else indoors .. "_"
	local into = `{head}{KitPaint.MERGED}{if casts then "" else "_cien"}__{material}`
	local rgb = roblox.Color3.fromHex(hex :: string)
	plan[mesh] = { into = into, color = { KitPaint.tone(rgb.R, rgb.G, rgb.B, material) } }
	members[into] = members[into] or {}
	table.insert(members[into], mesh)
end
for _, list in members do
	if #list == 1 then
		plan[list[1]] = nil -- alone: keeps its name and its own colour
	end
end
fs.writeFile(process.args[3], serde.encode("json", plan))
