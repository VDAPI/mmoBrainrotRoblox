--!strict
-- Owner 2026-12-07: names of the meshes of a Blender pet (Data/PetModels): `<piece>-<colour>[-<motion>]`.

local PetModels = require("../Data/PetModels")

local PetMesh = {}

export type Parsed = { piece: string, color: string, motion: string? }

-- The mesh name without the importer's ".003" suffix.
function PetMesh.clean(name: string): string
	return (string.gsub(name, "%.%d+$", ""))
end

-- The piece, colour key and motion of a mesh name, nil for a marker or a name outside the scheme.
function PetMesh.parse(name: string): Parsed?
	local clean = PetMesh.clean(name)
	if string.find(clean, "__", 1, true) or string.sub(clean, -#PetModels.MARKERS.pivot) == PetModels.MARKERS.pivot then
		return nil
	end
	local parts = string.split(clean, "-")
	if #parts < 2 or #parts > 3 or parts[1] == "" or parts[2] == "" then
		return nil
	end
	local named: string? = parts[3]
	local motion: string? = if named and PetModels.MOTION[named] then named else nil
	return { piece = parts[1], color = parts[2], motion = motion }
end

-- The piece a pivot marker belongs to, nil for any other name.
function PetMesh.pivotOf(name: string): string?
	local clean = PetMesh.clean(name)
	local suffix = PetModels.MARKERS.pivot
	if #clean > #suffix and string.sub(clean, -#suffix) == suffix then
		return string.sub(clean, 1, -#suffix - 1)
	end
	return nil
end

-- Hex of a colour key: the look's colours first, then the fixed colours, then the look's base.
function PetMesh.color(key: string, colors: { [string]: string }?): string
	local own = colors and colors[key]
	if own then
		return own
	end
	return PetModels.FIXED[key] or (colors and colors.base) or "#808080"
end

-- Material name of a colour key: the look's materials, then the fixed ones, then SmoothPlastic.
function PetMesh.material(key: string, materials: { [string]: string }?): string
	return (materials and materials[key]) or PetModels.MATERIAL[key] or "SmoothPlastic"
end

-- Model name in Assets.Pets for a pet id.
function PetMesh.model(id: string): string
	return PetModels.MODEL[id] or id
end

-- The model names to look for in Assets.Pets, in order: the pet's model, its stand-in, the pet's own id.
function PetMesh.candidates(id: string): { string }
	local out: { string } = {}
	local function add(name: string?)
		if name and not table.find(out, name) then
			table.insert(out, name)
		end
	end
	local model = PetMesh.model(id)
	add(model)
	add(PetModels.FALLBACK[model])
	add(id)
	return out
end

return PetMesh
