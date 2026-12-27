--!nonstrict
-- Mends the skin weights of ReplicatedStorage.Assets.Mounts.mount_azgor in place (tools/mountgear/lew_wagi.py fills in the
-- data between the marks). Run once in Studio, Edit mode, in the command bar or through the Studio MCP.
--   way 1: no import. The lion's own mesh is read, only the listed vertices get new weights, the mesh is uploaded.
--   way 2: when Studio does not let a script upload: import mount_azgor_wagi.glb first and leave the imported model in
--          Workspace under the name mount_azgor_wagi; the script takes the mesh from it.
-- The MeshPart, its bones, attributes, children, Size and texture stay; a copy of the old model goes to ServerStorage.

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")

local BONES = "@BONES@"
local PART = "@CF@" -- the MeshPart from the model's pivot, when the weights were measured
local COUNT, PATCH = "@COUNT@", "@PATCH@"
local DATA = "@DATA@"

local model = game.ReplicatedStorage.Assets.Mounts.mount_azgor
local part = model:FindFirstChildWhichIsA("MeshPart", true)
assert(part, "no MeshPart in mount_azgor")

-- the new weights by place, cells of 1/250 stud
local raw = EncodingService:Base64Decode(buffer.fromstring(DATA))
assert(buffer.len(raw) == PATCH * 18, "the data are cut short")
local cells = {}
local function key(x, y, z)
	return x * 4000000 + y * 2000 + z
end
for i = 0, PATCH - 1 do
	local at = i * 18
	local p = Vector3.new(buffer.readi16(raw, at), buffer.readi16(raw, at + 2), buffer.readi16(raw, at + 4)) / 2000
	local names, ws = {}, {}
	for k = 0, 3 do
		local w = buffer.readu16(raw, at + 10 + k * 2) / 65535
		if w > 0 then
			table.insert(names, BONES[buffer.readu8(raw, at + 6 + k) + 1])
			table.insert(ws, w)
		end
	end
	local id = key(math.floor(p.X * 250), math.floor(p.Y * 250), math.floor(p.Z * 250))
	cells[id] = cells[id] or {}
	table.insert(cells[id], { p = p, names = names, ws = ws })
end
local function find(p)
	local x, y, z = math.floor(p.X * 250), math.floor(p.Y * 250), math.floor(p.Z * 250)
	local best, far = nil, 0.001
	for a = x - 1, x + 1 do
		for b = y - 1, y + 1 do
			for c = z - 1, z + 1 do
				for _, e in cells[key(a, b, c)] or {} do
					local r = (e.p - p).Magnitude
					if r < far then
						best, far = e, r
					end
				end
			end
		end
	end
	return best
end

-- Every listed vertex of `em` (mesh space, `k` = Size / MeshSize): `set` writes its weights, otherwise they are compared.
-- Returns the number of listed places found and the largest difference of a weight.
local function pass(em, k, set)
	local ids = {}
	for _, b in em:GetBones() do
		ids[em:GetBoneName(b)] = b
	end
	for _, n in BONES do
		assert(ids[n], `the mesh has no bone {n}`)
	end
	local seen, found, worst = {}, 0, 0
	for i, v in em:GetVertices() do
		local e = find(PART * (em:GetPosition(v) * k))
		if e then
			if not seen[e] then
				seen[e] = true
				found += 1
			end
			if set then
				local bones = {}
				for j, n in e.names do
					bones[j] = ids[n]
				end
				em:SetVertexBones(v, bones)
				em:SetVertexBoneWeights(v, e.ws)
			else
				local has = {}
				local ws = em:GetVertexBoneWeights(v)
				for j, b in em:GetVertexBones(v) do
					has[b] = ws[j]
				end
				for j, n in e.names do
					worst = math.max(worst, math.abs((has[ids[n]] or 0) - e.ws[j]))
				end
			end
		end
		if i % 2000 == 0 then
			task.wait()
		end
	end
	return found, worst
end

-- the lion must be the one that was measured
local old = AssetService:CreateEditableMeshAsync(part.MeshContent, { FixedSize = false })
assert(#old:GetVertices() == COUNT, `another mesh: {#old:GetVertices()} vertices, not {COUNT}`)
local found, off = pass(old, part.Size / part.MeshSize, false)
assert(found == PATCH, `another mesh: {found} of {PATCH} places found`)
if off < 0.01 then
	print("[lew_wagi] the lion already has the new weights, nothing to do")
	return
end

local donor
local imported = workspace:FindFirstChild("mount_azgor_wagi")
if imported then
	donor = if imported:IsA("MeshPart") then imported else imported:FindFirstChildWhichIsA("MeshPart", true)
	assert(donor, "no MeshPart in the imported model")
	assert(
		(donor.Size - part.Size).Magnitude < 0.02,
		`imported at another scale or turned: {donor.Size}, the lion is {part.Size}`
	)
else
	pass(old, part.Size / part.MeshSize, true)
	local ok, result, id = pcall(function()
		return AssetService:CreateAssetAsync(old, Enum.AssetType.Mesh, {
			Name = "mount_azgor_wagi",
			Description = "mount_azgor, mended skin weights",
			CreatorId = game.CreatorId,
			CreatorType = if game.CreatorType == Enum.CreatorType.Group
				then Enum.AssetCreatorType.Group
				else Enum.AssetCreatorType.User,
		})
	end)
	assert(
		ok and result == Enum.CreateAssetResult.Success,
		`Studio did not upload the mesh ({result} {id}); nothing was changed, use way 2 (IMPORT.txt)`
	)
	donor = AssetService:CreateMeshPartAsync(Content.fromAssetId(id), {
		CollisionFidelity = part.CollisionFidelity,
		RenderFidelity = part.RenderFidelity,
	})
end
old:Destroy()

-- the donor is checked before the lion is touched: every place there, with the new weights
local new = AssetService:CreateEditableMeshAsync(donor.MeshContent, { FixedSize = false })
found, off = pass(new, part.Size / donor.MeshSize, false)
new:Destroy()
assert(found == PATCH and off < 0.02, `the new mesh is not right ({found} of {PATCH}, {off}); nothing was changed`)

local keep = game.ServerStorage:FindFirstChild("KopiaLwa") or Instance.new("Folder")
keep.Name = "KopiaLwa"
keep.Parent = game.ServerStorage
model:Clone().Parent = keep

local size, cf, texture = part.Size, part.CFrame, part.TextureContent
local render, collide = part.RenderFidelity, part.CollisionFidelity
part:ApplyMesh(donor)
part.Size, part.CFrame, part.TextureContent = size, cf, texture
pcall(function()
	part.RenderFidelity, part.CollisionFidelity = render, collide
end)
if imported then
	imported:Destroy()
end
print(
	`[lew_wagi] done: {PATCH} places, largest difference {off}, mesh {part.MeshId}; the old lion is in ServerStorage.KopiaLwa`
)
