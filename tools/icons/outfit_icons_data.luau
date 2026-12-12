--!strict
-- Writes the wardrobe's kit outfits as JSON for tools/icons/outfit_icons.py (2026-12-12): every outfit cosmetic that
-- wears a Blender kit (Data/Cosmetics `outfit.kit`) with its colours per role (Logic/ClassKit.colors), its card tint and
-- whether it has a picture yet (Logic/UiArt.cell), the colour role of every piece of its kit (Data/ClassKitPieces with
-- Data/ClassKits.RECOLOR) and of the shared parts kit, and each role's material (Data/ClassKits.ROLES).
--   lune run tools/icons/outfit_icons_data.luau <out.json>
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local ClassKit = require("../../src/shared/Logic/ClassKit")
local ClassKitPieces = require("../../src/shared/Data/ClassKitPieces")
local ClassKits = require("../../src/shared/Data/ClassKits")
local Cosmetics = require("../../src/shared/Data/Cosmetics")
local UiArt = require("../../src/shared/Logic/UiArt")

local function rolesOf(kit: string): { [string]: string }
	local out = {}
	for name, piece in (ClassKitPieces :: any)[kit] or {} do
		out[name] = ClassKits.RECOLOR[name] or piece.role
	end
	return out
end

local outfits, kits = {}, {}
for _, def in Cosmetics.list do
	local spec = (def :: any).outfit
	if def.kind == "outfit" and spec and spec.kit then
		table.insert(outfits, {
			id = def.id,
			kit = spec.kit,
			tint = def.color,
			class = (def :: any).class,
			hasArt = UiArt.cell(UiArt.cosmetic(def.id)) ~= nil,
			colors = ClassKit.colors(spec.colors),
		})
		kits[spec.kit] = kits[spec.kit] or { roles = rolesOf(spec.kit) }
	end
end
local roles = {}
for name, role in ClassKits.ROLES do
	roles[name] = { material = (role :: any).material or "Plastic" }
end
local path = process.args[1] or "build/outfit_icons/outfits.json"
local dir = string.match(path, "^(.*)/[^/]+$")
if dir and not fs.isDir(dir) then
	fs.writeDir(dir)
end
fs.writeFile(
	path,
	serde.encode("json", { outfits = outfits, kits = kits, parts = rolesOf(ClassKits.PARTS), roles = roles }, true)
)
local missing = 0
for _, o in outfits do
	if not o.hasArt then
		missing += 1
	end
end
print(`{#outfits} kit outfits ({missing} without a picture) -> {path}`)
