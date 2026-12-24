--!strict
-- Studio helper (2026-12-23): asks Studio to upload again the texture packs of the SurfaceAppearances that our helpers
-- make by hand (tools/studio/sort_imports: heads, eyes, stubble; tools/studio/import_dyes: the dyes). Studio packs a
-- SurfaceAppearance's maps when it is made or changed; many at once run into Roblox's limit ("Failed to upload
-- TexturePack ... 429 RESOURCE_EXHAUSTED ... Change a TextureId property to retry").
-- Edit mode only. Run with FROM = 1, wait two minutes, run with the FROM it prints, until it says it is done. Every map
-- ends as it was; nothing is uploaded as a new image. Then save the place.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local FROM = 1
local BATCH = 5

assert(not RunService:IsRunning(), "[retry_textures] Edit mode only")
local assets = ReplicatedStorage:FindFirstChild("Assets")
assert(assets, "[retry_textures] no ReplicatedStorage.Assets")

-- One of each texture: the eyes and the stubble share theirs between the faces.
local list: { { name: string, look: any, map: string } } = {}
local seen: { [string]: boolean } = {}
local empty: { string } = {}
local function add(look: any)
	local map: string = look.ColorMap
	if map == "" then
		table.insert(empty, look:GetFullName())
	elseif not seen[map] then
		seen[map] = true
		table.insert(list, { name = look:GetFullName(), look = look, map = map })
	end
end
local faces = assets:FindFirstChild("FaceLooks")
for _, d in if faces then faces:GetDescendants() else {} do
	-- the ones made by hand have a colour map alone; Import 3D packed the others itself
	if d:IsA("SurfaceAppearance") and (d :: any).NormalMap == "" then
		add(d)
	end
end
local bodies = assets:FindFirstChild("BodyB")
for _, d in if bodies then bodies:GetChildren() else {} do
	if d:IsA("SurfaceAppearance") then
		add(d)
	end
end
table.sort(list, function(a, b)
	return a.name < b.name
end)

local last = math.min(#list, FROM + BATCH - 1)
for i = FROM, last do
	local entry = list[i]
	entry.look.ColorMap = ""
	task.wait(0.2)
	entry.look.ColorMap = entry.map
	print(`[retry_textures] {i}/{#list} {entry.name} {entry.map}`)
	task.wait(1)
end
if #empty > 0 then
	warn(`[retry_textures] without a colour map: {table.concat(empty, "; ")}`)
end
print(if last < #list then `[retry_textures] next: FROM = {last + 1}` else "[retry_textures] done, save the place")
