--!strict
-- Studio helper (2026-12-23): after Import 3D of the weapon signatures (wfx_*.glb, written by tools/postac/bron/build.py; one or
-- all of them), copy this whole file into View -> Command Bar and press Enter (Edit mode, not Play). It finds their parts in
-- Workspace by name and makes the models the game reads (ReplicatedStorage.Assets.CosmeticWeapons, Data/WeaponFx `models`),
-- each with its own three markers. The imported models are then removed from Workspace; one undo step (Ctrl+Z) reverts it
-- all. An effect with a part missing keeps its old look and is listed. Then save the place.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

-- model -> the file's markers and the meshes in it
local MODELS: { [string]: { file: string, parts: { string } } } = {
	wfx_grot = { file = "wfx_grot", parts = { "lod", "zyla", "brzeg" } },
	wfx_sopel_a = { file = "wfx_sople", parts = { "lod", "rdzen" } },
	wfx_sopel_b = { file = "wfx_sople", parts = { "lod", "rdzen" } },
	wfx_odlam = { file = "wfx_sople", parts = { "lod", "rdzen" } },
	wfx_pioro_a = { file = "wfx_piora", parts = { "pioro", "blask", "brzeg" } },
	wfx_pioro_b = { file = "wfx_piora", parts = { "pioro", "blask", "brzeg" } },
	wfx_pioro_c = { file = "wfx_piora", parts = { "pioro", "blask" } },
	wfx_pioro_d = { file = "wfx_piora", parts = { "pioro", "blask" } },
	wfx_bryla_a = { file = "wfx_lodowiec", parts = { "lod", "szczelina", "rdzen" } },
	wfx_bryla_b = { file = "wfx_lodowiec", parts = { "lod", "szczelina", "rdzen" } },
	wfx_bryla_c = { file = "wfx_lodowiec", parts = { "lod", "szczelina", "rdzen" } },
	wfx_kra = { file = "wfx_lodowiec", parts = { "lod" } },
	wfx_sierp = { file = "wfx_gladiator", parts = { "braz", "zar", "odblask" } },
	wfx_sierp_maly = { file = "wfx_gladiator", parts = { "braz", "zar" } },
	wfx_zuzel = { file = "wfx_gladiator", parts = { "braz", "zar" } },
	wfx_blysk = { file = "wfx_gladiator", parts = { "zar" } },
	wfx_platek_a = { file = "wfx_platek", parts = { "szron", "swiatlo" } },
	wfx_platek_b = { file = "wfx_platek", parts = { "szron", "swiatlo" } },
	wfx_krag = { file = "wfx_platek", parts = { "blysk" } },
	wfx_platek_maly = { file = "wfx_platek", parts = { "szron", "swiatlo" } },
}
local MARKERS = { "__ref", "__up", "__fwd" }

local ours: { [string]: boolean } = {}
for name, spec in MODELS do
	for _, part in spec.parts do
		ours[`{name}_{part}`] = true
	end
	for _, suffix in MARKERS do
		ours[spec.file .. suffix] = true
	end
end

-- A part's name in the file: its own, or its node's when the importer wrapped it in a Model ("<node>_Node").
local function nodeName(part: BasePart): string?
	local own = string.gsub(part.Name, "%.%d+$", "")
	if ours[own] then
		return own
	end
	local holder = part.Parent
	local node = if holder and holder:IsA("Model")
		then string.gsub(string.gsub(holder.Name, "%.%d+$", ""), "_Node$", "")
		else ""
	return if ours[node] then node else nil
end

local found: { [string]: BasePart } = {}
local roots: { Instance } = {}
for _, item in Workspace:GetChildren() do
	if not (item:IsA("Model") or item:IsA("Folder")) then
		continue
	end
	local some, others = false, false
	for _, d in item:GetDescendants() do
		if d:IsA("BasePart") then
			local name = nodeName(d)
			if name then
				some = true
				found[name] = d
			else
				others = true
			end
		end
	end
	if some and not others then
		table.insert(roots, item)
	elseif some then
		warn(`{item.Name}: has other parts too, left in Workspace`)
	end
end

local recording = ChangeHistoryService:TryBeginRecording("Import weapon signatures")
local assets = ReplicatedStorage:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name = "Assets"
assets.Parent = ReplicatedStorage
local folder = assets:FindFirstChild("CosmeticWeapons") or Instance.new("Folder")
folder.Name = "CosmeticWeapons"
folder.Parent = assets

local made, whole = 0, true
for name, spec in MODELS do
	local wanted: { [string]: string } = {} -- in the file -> in the model
	local present, missing = false, {}
	for _, part in spec.parts do
		wanted[`{name}_{part}`] = `{name}_{part}`
		present = present or found[`{name}_{part}`] ~= nil
	end
	for _, suffix in MARKERS do
		wanted[spec.file .. suffix] = name .. suffix
	end
	if not present then
		continue -- its file is not imported
	end
	for part in wanted do
		if not found[part] then
			table.insert(missing, part)
		end
	end
	if #missing > 0 then
		whole = false
		warn(`{name}: not made, parts missing: {table.concat(missing, ", ")}`)
		continue
	end
	local model = Instance.new("Model")
	model.Name = name
	for part, called in wanted do
		local copy = found[part]:Clone()
		copy.Name = called
		copy.Anchored = true
		copy.CanCollide = false
		copy.CanTouch = false
		copy.CanQuery = false
		copy.CastShadow = false
		if string.find(called, "__", 1, true) then
			copy.Transparency = 1
		end
		copy.Parent = model
	end
	local old = folder:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	model.Parent = folder
	made += 1
end
if whole then
	for _, item in roots do
		item:Destroy()
	end
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
print(`[Vaelthorn] made {made} weapon signature models in ReplicatedStorage.Assets.CosmeticWeapons`)
