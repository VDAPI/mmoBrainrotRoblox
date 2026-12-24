--!strict
-- Studio helper (postac R11, 2026-12-23): after Import 3D of the dyes_*.fbx files (any number at once; one card per
-- outfit, a part named dye_<outfit> wearing the outfit's dye map), copy this whole file into View -> Command Bar and
-- press Enter (Edit mode, not Play). From each card and the outfit already in the place (Assets.BodyB.kb_<outfit>) it
-- makes the SurfaceAppearance the game reads, ReplicatedStorage.Assets.BodyB.dye_<outfit>: the card's colour map, the
-- outfit's own (a starting outfit baza_<class>_<cut>, tools/postac/starty.py: those of baza_<class>) normal, metalness and roughness maps, AlphaMode TintMask (Util/BodyB.dye sets its Color). The cards then
-- leave Workspace; one whose outfit is not in the place yet stays there and is listed: import the outfit, run this
-- again. One undo step (Ctrl+Z) reverts it all. Then save the place. Only Studio may write the maps, no game script.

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
	local old = folder:FindFirstChild(PREFIX .. outfit)
	if old then
		old:Destroy()
	end
	local dye = Instance.new("SurfaceAppearance")
	dye.Name = PREFIX .. outfit
	dye.ColorMap = map
	dye.NormalMap = own.NormalMap
	dye.MetalnessMap = own.MetalnessMap
	dye.RoughnessMap = own.RoughnessMap
	dye.AlphaMode = Enum.AlphaMode.TintMask
	dye.Parent = folder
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
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
table.sort(made)
table.sort(waiting)
print(`[import_dyes] {#made} dye maps in Assets.BodyB: {table.concat(made, ", ")}`)
if #waiting > 0 then
	warn(`[import_dyes] left in Workspace: {table.concat(waiting, "; ")}`)
end
