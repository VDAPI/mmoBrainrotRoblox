--!strict
-- Head B (Data/HeadB): what the names of the imported meshes mean and which of them a look wears. Pure functions;
-- Util/AvatarBuild places the meshes.

local HeadB = require("../Data/HeadB")
local OutfitsB = require("../Data/OutfitsB")

local HeadPieces = {}

-- `level`: the half of a hairstyle cut at HeadB.CUT_HEIGHT; nil = whole
export type Piece = { group: string, role: string, level: ("low" | "top")? }

-- `<group>-<role>[_dol|_gora]` (what Blender and Import 3D add at the end, ".001" and "_Node", left out); nil for
-- anything else (a marker, a helper part).
function HeadPieces.parse(name: string): Piece?
	local base = string.gsub(name, "%.%d+$", "")
	base = string.gsub(base, "_Node$", "")
	base = string.gsub(base, "%.%d+$", "")
	local group, role, suffix = string.match(base, "^([%l%d]+_[%l%d_]*[%l%d])%-(%l+)_?(%l*)$")
	if not group or not role then
		return nil
	end
	if suffix == "" then
		-- a role never ends with "_"
		return if string.sub(base, -1) == "_" then nil else { group = group, role = role }
	elseif suffix == HeadB.LOW then
		return { group = group, role = role, level = "low" }
	elseif suffix == HeadB.TOP then
		return { group = group, role = role, level = "top" }
	end
	return nil
end

-- Whether a piece of a hairstyle is worn in `mode`: under a hat only what was cut off below it.
function HeadPieces.worn(level: string?, mode: HeadB.HairMode): boolean
	return mode == "all" or (mode == "low" and level == "low")
end

-- The hair under the headwear of a body B outfit (Data/OutfitsB id): its own word, else HeadB.OUTFIT_HAIR, else none
-- under a hood.
function HeadPieces.hairMode(outfit: string?): HeadB.HairMode
	local def = if outfit then OutfitsB.outfits[outfit] else nil
	if not outfit or not def then
		return "all"
	end
	return def.hair or HeadB.OUTFIT_HAIR[outfit] or (if def.hood == true then "none" else "all")
end

-- The hairstyle drawn for the choice `hairId` in a body B outfit (HeadB.OUTFIT_STYLES): its own, the one in its stead,
-- or nil when the outfit has no room for it.
function HeadPieces.wornHair(outfit: string?, hairId: string): string?
	local rule = if outfit then HeadB.OUTFIT_STYLES[outfit] else nil
	if not rule then
		return hairId
	end
	local id = if rule.swap then rule.swap[hairId] or hairId else hairId
	if (rule.only and not table.find(rule.only, id)) or (rule.never and table.find(rule.never, id)) then
		return nil
	end
	return id
end

-- The modelled group worn for the choice `id`: its own, the closest one that is there (HeadB.nearest), else the first of
-- `any` that is there; nil = nothing to wear.
function HeadPieces.pick(id: string, has: (group: string) -> boolean, any: { string }?): string?
	if has(id) then
		return id
	end
	local near: { string } = HeadB.nearest[id] or {}
	for _, other in near do
		if has(other) then
			return other
		end
	end
	local rest: { string } = any or {}
	for _, other in rest do
		if has(other) then
			return other
		end
	end
	return nil
end

-- The group of the choice `id` on the face `faceId`: a mesh of its own for every face (HeadB.PER_FACE), else the id.
function HeadPieces.group(id: string, faceId: string): string
	return if HeadB.PER_FACE[id] then `{id}_{faceId}` else id
end

local function madeForFace(group: string): boolean
	for id in HeadB.PER_FACE do
		if string.sub(group, 1, #id + 1) == id .. "_" then
			return true
		end
	end
	return false
end

-- The feature of the face `group` moves with ("brow", "mouth", "chin"), or nil.
function HeadPieces.follow(group: string): string?
	local listed = HeadB.FOLLOWS[group]
	if listed then
		return listed
	elseif string.sub(group, 1, 6) == "brows_" then
		return "brow"
	elseif string.sub(group, 1, 6) == "beard_" and not madeForFace(group) then
		return "chin"
	end
	return nil
end

-- How `group` sits on the face `faceId`: (forward, up) in studs on the modelled head, and its scale across the face.
function HeadPieces.shift(faceId: string, group: string): (number, number, number)
	local face = HeadB.faces[faceId]
	local feature = HeadPieces.follow(group)
	local shift = if face and feature then (face :: any)[feature] else nil
	if not shift then
		return 0, 0, 1
	end
	return shift[1] or 0, shift[2] or 0, shift[3] or 1
end

-- Whether a built figure shows a head: its Head part, or the skin of a sculpted head over it (`skinMark` = the
-- attribute Util/AvatarBuild marks it with).
function HeadPieces.seen(model: Instance, skinMark: string): boolean
	for _, item in model:GetDescendants() do
		if
			item:IsA("BasePart")
			and item.Transparency < 1
			and (item.Name == "Head" or item:GetAttribute(skinMark) == true)
		then
			return true
		end
	end
	return false
end

return HeadPieces
