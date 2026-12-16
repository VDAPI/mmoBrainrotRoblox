--!strict
-- Writes the effect cosmetics (Data/Cosmetics kinds aura, trail, weapon) with their colours and their layers
-- (Data/CosmeticStyles) as JSON for tools/icons/make_cosmetic_icons.py.
--   lune run tools/icons/cosmetic_styles.luau <out.json>
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local process = require("@lune/process")

local CosmeticStyles = require("../../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../../src/shared/Data/Cosmetics")

local out = {}
for _, def in Cosmetics.list do
	if def.kind == "aura" or def.kind == "trail" or def.kind == "weapon" then
		local style = CosmeticStyles.get(def.id, def.kind)
		if style then
			table.insert(out, {
				id = def.id,
				kind = def.kind,
				color = def.color,
				color2 = def.color2 or def.color,
				style = style,
			})
		end
	end
end
table.sort(out, function(a, b)
	return a.id < b.id
end)
local path = process.args[1] or "build/icons/cosmetic_styles.json"
fs.writeFile(
	path,
	serde.encode(
		"json",
		{
			heights = {
				feet = CosmeticStyles.FEET,
				head = CosmeticStyles.HEAD,
				above = CosmeticStyles.ABOVE,
				back = CosmeticStyles.BACK,
			},
			cosmetics = out,
		},
		true
	)
)
print(`{#out} effect cosmetics -> {path}`)
