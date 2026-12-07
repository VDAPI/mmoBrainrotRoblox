--!strict
-- Studio helper (2026-12-07): after Import 3D of every file in Downloads\do_wgrania\DO_IMPORTU at once (models land
-- in Workspace, one Model per file, named after the file), copy this whole file into View -> Command Bar and press
-- Enter (Edit mode, not Play). It moves each imported model by name prefix into the folder the game reads:
--   kit_*, npc_*   -> ReplicatedStorage.Assets.ClassLooks   (outfit kits of classes, shop and NPCs)
--   pet_*          -> ReplicatedStorage.Assets.Pets
--   fx_*           -> ReplicatedStorage.Assets.Vfx
--   vein_*, bush_* -> ReplicatedStorage.Assets.Gather
--   cape_long, cleric_robe, hunter_coat, mage_robe, warrior_surcoat (.fbx, imported as layered clothing, i.e. an
--                     Accessory with a WrapLayer) -> ReplicatedStorage.Assets.Layered.<id> (the Accessory itself)
-- A model of the same name already there is replaced; scripts inside are removed. Anything else stays in Workspace.
-- Then save the place. One undo step (Ctrl+Z) reverts the whole move.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ROUTES: { { prefix: string, folder: string } } = {
	{ prefix = "kit_", folder = "ClassLooks" },
	{ prefix = "npc_", folder = "ClassLooks" },
	{ prefix = "pet_", folder = "Pets" },
	{ prefix = "fx_", folder = "Vfx" },
	{ prefix = "vein_", folder = "Gather" },
	{ prefix = "bush_", folder = "Gather" },
}

-- Layered clothing (Data/LayeredLooks): the game wants an Accessory named <id> in Assets.Layered; Import 3D may wrap
-- it in a Model named after the file.
local LAYERED = { cape_long = true, cleric_robe = true, hunter_coat = true, mage_robe = true, warrior_surcoat = true }

local function layeredAccessory(item: Instance): Instance?
	if item:IsA("Accessory") then
		return item
	end
	return item:FindFirstChildWhichIsA("Accessory", true)
end

local function folder(parent: Instance, name: string): Instance
	local found = parent:FindFirstChild(name)
	if found then
		return found
	end
	local made = Instance.new("Folder")
	made.Name = name
	made.Parent = parent
	return made
end

local function route(name: string): string?
	for _, r in ROUTES do
		if string.sub(name, 1, #r.prefix) == r.prefix then
			return r.folder
		end
	end
	return nil
end

local recording = ChangeHistoryService:TryBeginRecording("Vaelthorn: sort imported models")
local assets = folder(ReplicatedStorage, "Assets")
local moved: { [string]: number } = {}
local noAccessory: { string } = {}
for _, item in workspace:GetChildren() do
	if LAYERED[item.Name] then
		local accessory = layeredAccessory(item)
		if not accessory then
			table.insert(noAccessory, item.Name)
			continue
		end
		local dest = folder(assets, "Layered")
		local old = dest:FindFirstChild(item.Name)
		if old and old ~= accessory then
			old:Destroy()
		end
		accessory.Name = item.Name
		accessory.Parent = dest
		if item ~= accessory then
			item:Destroy()
		end
		moved.Layered = (moved.Layered or 0) + 1
		continue
	end
	if not (item:IsA("Model") or item:IsA("MeshPart")) then
		continue
	end
	local target = route(item.Name)
	if not target then
		continue
	end
	local dest = folder(assets, target)
	local old = dest:FindFirstChild(item.Name)
	if old and old ~= item then
		old:Destroy()
	end
	for _, d in item:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		end
	end
	item.Parent = dest
	moved[target] = (moved[target] or 0) + 1
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
local parts = {}
for name, n in moved do
	table.insert(parts, `{name} {n}`)
end
table.sort(parts)
print(
	`[sort_imports] moved: {table.concat(parts, ", ")} (expected ClassLooks 28, Gather 10, Layered 5, Pets 7, Vfx 16)`
)
if #noAccessory > 0 then
	warn(
		`[sort_imports] not imported as layered clothing (no Accessory inside), left in Workspace: {table.concat(
			noAccessory,
			", "
		)}`
	)
end
