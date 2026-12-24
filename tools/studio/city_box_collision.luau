--!strict
-- Studio helper (2026-12-24): the whole Blender buildings and bridges of the city (Data/Town/models, BridgeModels) and
-- the horizon's mountains never collide by their meshes: Util/TownModels places its own invisible blocks. Import 3D
-- still gives every mesh a decomposed collision shape, which each server and phone loads and keeps. This turns their
-- CollisionFidelity to Box (looks and walking stay the same). Edit mode only, in the Command Bar or through the MCP;
-- it prints what it changed. Never run it on models that collide by themselves (houses, walls, trees: Data/Kit slots):
-- a name that also stands in a Kit slot is skipped. One undo step (Ctrl+Z) reverts it.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Kit = require(ReplicatedStorage.Shared.Data.Kit) :: any
local Town = require(ReplicatedStorage.Shared.Data.Town) :: any

-- every model name the kit's slots use, wherever it stands in the table
local inKit: { [string]: boolean } = {}
local seen: { [any]: boolean } = {}
local function scan(t: any)
	if seen[t] then
		return
	end
	seen[t] = true
	for key, value in t do
		if type(value) == "table" then
			scan(value)
		elseif type(value) == "string" then
			inKit[value] = true
		end
		if type(key) == "string" then
			inKit[key] = true
		end
	end
end
scan(Kit)

local names: { [string]: boolean } = {}
local function add(name: any)
	if type(name) == "string" and not inKit[name] then
		names[name] = true
	end
end
for _, model in Town.models do
	add(model.geo.model)
	add(model.geo.lighter)
end
for _, bridge in Town.bridgeModels do
	add(bridge.model)
end
for i = 1, 4 do
	add(`city_massif_0{i}`)
end

local folder = (ReplicatedStorage :: any).Assets.Kit.city
local recording = ChangeHistoryService:TryBeginRecording("City box collision")
local models, meshes = 0, 0
for name in names do
	local model = folder:FindFirstChild(name)
	if not model then
		continue
	end
	local changed = 0
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") and d.CollisionFidelity ~= Enum.CollisionFidelity.Box then
			d.CollisionFidelity = Enum.CollisionFidelity.Box
			changed += 1
		end
	end
	if changed > 0 then
		models += 1
		meshes += changed
		print(`{name}: {changed} meshes`)
	end
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
print(`city box collision: {meshes} meshes in {models} models`)
