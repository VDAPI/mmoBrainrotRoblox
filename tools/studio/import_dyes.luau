--!strict
-- Studio helper (postac R11, 2026-12-23): after Import 3D of the dyes_*.fbx files (any number at once; one card per
-- outfit, a part named dye_<outfit> wearing the outfit's dye map), copy this whole file into View -> Command Bar and
-- press Enter (Edit mode, not Play). From each card and the outfit already in the place (Assets.BodyB.kb_<outfit>) it
-- makes the SurfaceAppearance the game reads, ReplicatedStorage.Assets.BodyB.dye_<outfit>: the card's colour map, the
-- outfit's own (a starting outfit baza_<class>_<cut>, tools/postac/starty.py: those of baza_<class>) normal, metalness and roughness maps, AlphaMode TintMask (Util/BodyB.dye sets its Color). The cards then
-- leave Workspace; one whose outfit is not in the place yet stays there and is listed: import the outfit, run this
-- again. 2026-12-26: a reward outfit (Data/RewardOutfits) needs no card, its map comes with its ornament: from every
-- kb_<look> sorted into Assets.BodyB (tools/studio/sort_imports.luau) it makes dye_<look>: the colour map (and the normal map,
-- when the look has its own) of the kb_, the rest of the shop outfit it is cut from. One undo step (Ctrl+Z) reverts it all. Then save the place. Only Studio may write the maps, no game script.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local PREFIX = "dye_"

-- "dye_astrolog.001", "dye_astrolog_Node" -> "astrolog"
local function outfitOf(name: string): string?
	local base = string.gsub(string.gsub(name, "%.%d+$", ""), "_Node$", "")
	return string.match(base, "^" .. PREFIX .. "([%l_]+)$")
end

local function lookOf(part: Instance): SurfaceAppearance?
	return part:FindFirstChildOfClass("SurfaceAppearance")
end

-- the card's colour map: on its SurfaceAppearance, or on the part when the importer made none
local function colorMap(card: MeshPart): string
	local look = lookOf(card)
	return if look and look.ColorMap ~= "" then look.ColorMap else card.TextureID
end

-- the painted look every piece of the outfit shares
local function outfitLook(folder: Instance, outfit: string): SurfaceAppearance?
	local kit = folder:FindFirstChild("kb_" .. outfit)
	local items: { Instance } = if kit then kit:GetDescendants() else {}
	for _, item in items do
		local look = if item:IsA("MeshPart") then lookOf(item) else nil
		if look and look.ColorMap ~= "" then
			return look
		end
	end
	return nil
end

-- The SurfaceAppearance the game reads for `outfit`: `map` as its colours, `own` for the surface.
local function makeDye(folder: Instance, outfit: string, map: string, normal: string, own: SurfaceAppearance)
	local old = folder:FindFirstChild(PREFIX .. outfit)
	if old then
		old:Destroy()
	end
	local dye = Instance.new("SurfaceAppearance")
	dye.Name = PREFIX .. outfit
	dye.ColorMap = map
	dye.NormalMap = normal
	dye.MetalnessMap = own.MetalnessMap
	dye.RoughnessMap = own.RoughnessMap
	dye.AlphaMode = Enum.AlphaMode.TintMask
	dye.Parent = folder
end

type Reward = { id: string, base: string, normal: boolean? }

-- Data/RewardOutfits as the game has it; empty (and said so) when Rojo has not brought it
local function rewards(): { Reward }
	local shared = ReplicatedStorage:FindFirstChild("Shared")
	local data = shared and shared:FindFirstChild("Data")
	local module = data and data:FindFirstChild("RewardOutfits")
	local ok, found = false, nil :: any
	if module and module:IsA("ModuleScript") then
		ok, found = pcall(require, module)
	end
	if not ok then
		warn("[import_dyes] no ReplicatedStorage.Shared.Data.RewardOutfits (Rojo not synced?): the reward outfits left")
		return {}
	end
	return found.list
end

local assets = ReplicatedStorage:FindFirstChild("Assets")
local folder = assets and assets:FindFirstChild("BodyB")
if not folder then
	error("[import_dyes] no ReplicatedStorage.Assets.BodyB: import the outfits first")
end
local recording = ChangeHistoryService:TryBeginRecording("Vaelthorn: dye maps")
local made: { string } = {}
local waiting: { string } = {}
local roots: { [Instance]: boolean } = {} -- the imported models the used cards came in
for _, card in Workspace:GetDescendants() do
	local outfit = if card:IsA("MeshPart")
		then outfitOf(card.Name) or (if card.Parent then outfitOf(card.Parent.Name) else nil)
		else nil
	if not outfit then
		continue
	end
	local map = colorMap(card :: MeshPart)
	local own = outfitLook(folder, outfit) or outfitLook(folder, string.match(outfit, "^(baza_%l+)_%l+$") or outfit)
	if map == "" then
		table.insert(waiting, `{outfit} (the card has no texture)`)
		continue
	elseif not own then
		table.insert(waiting, `{outfit} (kb_{outfit} is not in the place)`)
		continue
	end
	makeDye(folder, outfit, map, own.NormalMap, own)
	table.insert(made, outfit)
	local root: Instance = card
	while root.Parent and root.Parent ~= Workspace do
		root = root.Parent
	end
	roots[root] = true
	card:Destroy()
end
for root in roots do
	if root.Parent and not root:FindFirstChildWhichIsA("BasePart", true) then
		root:Destroy()
	end
end
local missing: { string } = {} -- reward outfits not made, and why
for _, reward in rewards() do
	local kit = folder:FindFirstChild("kb_" .. reward.id)
	if not kit then
		continue -- not imported yet
	end
	local look = outfitLook(folder, reward.id)
	local base = outfitLook(folder, reward.base)
	if not look then
		table.insert(missing, `{reward.id} (kb_{reward.id} has no texture)`)
	elseif not base then
		table.insert(missing, `{reward.id} (kb_{reward.base} is not in the place)`)
	else
		local own = reward.normal == true and look.NormalMap ~= ""
		if reward.normal and not own then
			warn(
				`[import_dyes] kb_{reward.id} came without its normal map: upload {reward.id}_normal.png, put its id in`
			)
			warn(`    Assets.BodyB.{PREFIX}{reward.id}.NormalMap (the shop outfit's stands there now)`)
		end
		makeDye(folder, reward.id, look.ColorMap, if own then look.NormalMap else base.NormalMap, base)
		table.insert(made, reward.id)
	end
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
table.sort(made)
table.sort(waiting)
print(`[import_dyes] {#made} dye maps in Assets.BodyB: {table.concat(made, ", ")}`)
if #waiting > 0 then
	warn(`[import_dyes] left in Workspace: {table.concat(waiting, "; ")}`)
end
if #missing > 0 then
	warn(`[import_dyes] reward outfits not made: {table.concat(missing, "; ")}`)
end
