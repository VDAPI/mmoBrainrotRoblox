--!strict
-- Studio helper (2026-12-23): after Import 3D of the worn lights' files (light_latarnia.glb, light_swiece.glb,
-- light_now.glb, light_sfera.glb; one or all of them), copy this whole file into View -> Command Bar and press Enter
-- (Edit mode, not Play). It finds their parts in Workspace by name, makes from them the models the game reads
-- (ReplicatedStorage.Assets.CosmeticLights, Data/CosmeticLights `model`), each with its own three markers, and sets what
-- an import does not: Neon, Glass and their colours. The imported models are then removed from Workspace; one undo step
-- (Ctrl+Z) reverts it all. A light with a part missing is left as it was and listed. Then save the place.

local ChangeHistoryService = game:GetService("ChangeHistoryService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

type Look = { material: Enum.Material?, color: string?, alpha: number? }
type Spec = { markers: string, parts: { [string]: Look } } -- `markers`: the name before __ref / __up / __fwd

local METAL: Look = { material = Enum.Material.Metal } -- keeps its SurfaceAppearance
local function neon(color: string, alpha: number?): Look
	return { material = Enum.Material.Neon, color = color, alpha = alpha }
end

local MODELS: { [string]: Spec } = {
	light_latarnia = {
		markers = "light_latarnia",
		parts = {
			latarnia_kuta = METAL,
			latarnia_szyby = { material = Enum.Material.Glass, color = "#FFB35C", alpha = 0.6 },
			latarnia_zar = neon("#D2742A"),
			latarnia_blask = neon("#F2A04A"),
			plomien_glow = neon("#FFE2A0"),
		},
	},
	light_now_ksiezyc = {
		markers = "light_now_ksiezyc",
		parts = {
			light_now_ksiezyc_srebro = METAL,
			light_now_ksiezyc_rabek = neon("#BCCDF4"),
			light_now_ksiezyc_rabek_cien = neon("#7F8DB4"),
			light_now_ksiezyc_glow_blysk = neon("#EEF3FF"),
			light_now_ksiezyc_glow_poswiata = neon("#EEF3FF", 0.5), -- the soft edge of the flash
		},
	},
	light_now_dzwonki = { markers = "light_now_dzwonki", parts = { light_now_dzwonki_mosiadz = METAL } },
	light_sfera_4 = {
		markers = "light_sfera",
		parts = {
			light_sfera_4_glow = neon("#FFD08A"),
			light_sfera_4_cien_glow = neon("#D9802B"),
			light_sfera_4_jadro = neon("#FFF0CC"),
		},
	},
}
for i = 1, 5 do
	local name = `light_swiece_{i}`
	MODELS[name] = { markers = name, parts = { [`{name}_wosk`] = {}, [`{name}_glow_plomien`] = neon("#FFC070") } }
end
for i = 1, 3 do
	local name = `light_sfera_{i}`
	MODELS[name] = { markers = "light_sfera", parts = { [name] = METAL, [`{name}_zar`] = neon("#F0A850") } }
end

-- Every name an imported part of a light may have.
local ours: { [string]: boolean } = {}
for _, spec in MODELS do
	for part in spec.parts do
		ours[part] = true
	end
	for _, suffix in { "__ref", "__up", "__fwd" } do
		ours[spec.markers .. suffix] = true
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

local recording = ChangeHistoryService:TryBeginRecording("Import worn lights")
local assets = ReplicatedStorage:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name = "Assets"
assets.Parent = ReplicatedStorage
local folder = assets:FindFirstChild("CosmeticLights") or Instance.new("Folder")
folder.Name = "CosmeticLights"
folder.Parent = assets

local made, whole = 0, true
for name, spec in MODELS do
	local wanted: { [string]: Look } = table.clone(spec.parts)
	for _, suffix in { "__ref", "__up", "__fwd" } do
		wanted[spec.markers .. suffix] = { alpha = 1 }
	end
	local present = false
	for part in spec.parts do
		present = present or found[part] ~= nil
	end
	if not present then
		continue -- its file is not imported
	end
	local missing = {}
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
	for part, look in wanted do
		local copy = found[part]:Clone()
		copy.Name = if string.find(part, "__", 1, true)
			then name .. string.sub(part, #spec.markers + 1) -- the sphere's four pieces share one set of markers
			else part
		copy.Anchored = true
		copy.CanCollide = false
		if look.material then
			copy.Material = look.material
			if look.material ~= Enum.Material.Metal then
				for _, child in copy:GetChildren() do
					if child:IsA("SurfaceAppearance") then
						child:Destroy()
					end
				end
				if copy:IsA("MeshPart") then
					copy.TextureID = ""
				end
			end
		end
		if look.color then
			copy.Color = Color3.fromHex(look.color)
		elseif not look.alpha then
			copy.Color = Color3.new(1, 1, 1)
			if
				copy:IsA("MeshPart")
				and copy.TextureID == ""
				and not copy:FindFirstChildWhichIsA("SurfaceAppearance")
			then
				warn(`{part}: came without its texture, import its file again`)
			end
		end
		copy.Transparency = look.alpha or 0
		copy.Parent = model
	end
	local old = folder:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	model.Parent = folder
	made += 1
	print(`{name}: {#model:GetChildren()} parts`)
end
if whole then
	for _, item in roots do
		item:Destroy()
	end
end
if recording then
	ChangeHistoryService:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
end
print(`Worn lights: {made} models in ReplicatedStorage.Assets.CosmeticLights (all four files: 12)`)
