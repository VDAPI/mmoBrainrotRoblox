--!strict
-- Blender meshes of ore veins and herbs (owner 2026-12-07). The model of a node kind lives at
-- ReplicatedStorage.Assets.Gather.<kindId>; every mesh piece is named `<role>_<n>` and takes its colour and material
-- from the kind's look (Data/GatherLooks) through `style`. GatherService places the pieces; without the model (or its
-- markers) the node keeps its procedural parts (Logic/GatherLayout). Pure, so the mapping is tested in Lune.
--   ore:  rock (main rock, solid, primary), side (smaller rocks, solid, a touch darker), cap, vein, streak, glint (neon)
--   herb: stem (primary), leaf, petal, centre, bud, ground (moss / grass tuft); nothing on a herb collides

local GatherLayout = require("./GatherLayout")
local GatherLooks = require("../Data/GatherLooks")

export type Style = {
	color: string, -- hex
	material: string, -- Enum.Material name
	transparency: number,
	solid: boolean, -- CanCollide
	neon: boolean,
}

local GatherMesh = {}

GatherMesh.ROLES = table.freeze({
	ore = table.freeze({ "rock", "side", "cap", "vein", "streak", "glint" }),
	herb = table.freeze({ "stem", "leaf", "petal", "centre", "bud", "ground" }),
})

-- The piece that carries the node's prompt (Model.PrimaryPart) and the pieces a look's light goes on, first found first.
GatherMesh.PRIMARY = table.freeze({ ore = "rock", herb = "stem" })
GatherMesh.LIGHT = table.freeze({
	ore = table.freeze({ "glint", "vein" }),
	herb = table.freeze({ "centre", "petal" }),
})

-- (role, n) of a mesh piece's name `<role>_<n>` (Blender's ".001" ignored); n is 0 when the name has no number.
function GatherMesh.parse(name: string): (string, number)
	local base = string.gsub(name, "%.%d+$", "")
	local cut = string.find(base, "_", 1, true)
	local role = if cut then string.sub(base, 1, cut - 1) else base
	local n = if cut then tonumber(string.match(string.sub(base, cut + 1), "^%d+")) else nil
	return string.lower(role), n or 0
end

local function style(color: string, material: string, transparency: number?, solid: boolean): Style
	return {
		color = color,
		material = material,
		transparency = transparency or 0,
		solid = solid,
		neon = material == "Neon",
	}
end

local function ore(look: GatherLooks.OreLook, role: string): Style?
	local rock, vein = look.rock, look.vein
	local mesh = GatherLooks.mesh
	if role == "rock" then
		return style(rock.color, rock.material, 0, true)
	elseif role == "side" then
		return style(GatherLayout.shade(rock.color, mesh.sideShade), rock.material, 0, true)
	elseif role == "cap" then
		return style(rock.color, rock.capMaterial or rock.material, 0, false)
	elseif role == "vein" then
		return style(vein.color, vein.material, vein.transparency, false)
	elseif role == "streak" then
		local streak = look.streak
		if streak then
			return style(streak.color, streak.material, 0, false)
		end
		return style(GatherLayout.shade(rock.color, mesh.streakShade), rock.material, 0, false)
	elseif role == "glint" then
		local glint = look.glint
		return style(if glint then glint.color else vein.color, "Neon", 0, false)
	end
	return nil
end

local function herb(look: GatherLooks.HerbLook, role: string): Style?
	local fl, leaf = look.flower, look.leaf
	if role == "stem" then
		return style(look.stemColor, "Grass", 0, false) -- the procedural stems are Grass too (GatherLayout)
	elseif role == "leaf" then
		return style(leaf.color, leaf.material, 0, false)
	elseif role == "petal" then
		return style(fl.color, fl.material, fl.transparency, false)
	elseif role == "centre" then
		return style(fl.centre, fl.centreMaterial, 0, false)
	elseif role == "bud" then
		return style(fl.bud, fl.material, 0, false)
	elseif role == "ground" then
		return style(GatherLayout.shade(leaf.color, GatherLooks.mesh.groundShade), "Grass", 0, false)
	end
	return nil
end

-- Category of the kind's look ("ore" / "herb"), nil for a kind without one (fishing spots).
function GatherMesh.category(kindId: string): ("ore" | "herb")?
	local look = GatherLooks.get(kindId)
	return if look then look.kind else nil
end

-- How a piece of `role` on a node of `kindId` looks; nil for an unknown kind or role (the piece is dropped).
function GatherMesh.style(kindId: string, role: string): Style?
	local look = GatherLooks.get(kindId)
	if not look then
		return nil
	end
	if look.kind == "ore" then
		return ore(look.ore, role)
	end
	return herb(look.herb, role)
end

-- The look's light (Data/GatherLooks), nil when it has none.
function GatherMesh.light(kindId: string): GatherLooks.Light?
	local look = GatherLooks.get(kindId)
	if not look then
		return nil
	end
	return if look.kind == "ore" then look.ore.light else look.herb.light
end

return table.freeze(GatherMesh)
