--!strict
-- Studio, Edit, read only: outlines of the Meadows weapons (they exist only as Roblox meshes) for the weapon forge,
-- which fits rarity ornaments to them. Run through execute_luau or the Command Bar, once per FROM; changes nothing.
-- Returns one line per model: name | sizeX sizeY sizeZ | then BANDS groups "minX maxX minZ maxZ" from the lowest Y to
-- the highest, thousandths of a stud in the mesh's own frame ("-" = nothing in that band).
local FROM, COUNT, BANDS = 1, 31, 28

local AssetService = game:GetService("AssetService")
local folder = (game:GetService("ReplicatedStorage") :: any).Assets.Weapons.Meadows
local parts: { MeshPart } = {}
for _, item in folder:GetDescendants() do
	if item:IsA("MeshPart") then
		table.insert(parts, item)
	end
end
table.sort(parts, function(a, b)
	return a.Name < b.Name
end)

local function round(v: number): number
	return math.round(v * 1000)
end

local function measure(part: MeshPart): string
	local mesh = AssetService:CreateEditableMeshAsync((part :: any).MeshContent)
	local size, native = part.Size, part.MeshSize
	local scale = Vector3.new(size.X / native.X, size.Y / native.Y, size.Z / native.Z)
	local low, step = -size.Y / 2, size.Y / BANDS
	local band: { { number } } = {}
	local function put(i: number, x: number, z: number)
		local b = band[i]
		if not b then
			band[i] = { x, x, z, z }
			return
		end
		b[1], b[2], b[3], b[4] = math.min(b[1], x), math.max(b[2], x), math.min(b[3], z), math.max(b[4], z)
	end
	local function at(y: number): number
		return math.clamp(math.floor((y - low) / step) + 1, 1, BANDS)
	end
	for _, face in mesh:GetFaces() do
		local ids = mesh:GetFaceVertices(face)
		for k = 1, 3 do
			local a, b = mesh:GetPosition(ids[k]) * scale, mesh:GetPosition(ids[k % 3 + 1]) * scale
			if a.Y > b.Y then
				a, b = b, a
			end
			put(at(a.Y), a.X, a.Z)
			put(at(b.Y), b.X, b.Z)
			-- where the edge crosses from band to band it belongs to both
			for i = at(a.Y), at(b.Y) - 1 do
				local t = (low + i * step - a.Y) / math.max(1e-6, b.Y - a.Y)
				local p = a:Lerp(b, math.clamp(t, 0, 1))
				put(i, p.X, p.Z)
				put(i + 1, p.X, p.Z)
			end
		end
	end
	mesh:Destroy()
	local out = {}
	for i = 1, BANDS do
		local b = band[i]
		table.insert(out, if b then `{round(b[1])} {round(b[2])} {round(b[3])} {round(b[4])}` else "-")
	end
	return `{part.Name}|{round(size.X)} {round(size.Y)} {round(size.Z)}|{table.concat(out, ";")}`
end

local lines = {}
for i = FROM, math.min(#parts, FROM + COUNT - 1) do
	local ok, line = pcall(measure, parts[i])
	table.insert(lines, if ok then line else `{parts[i].Name}|ERROR {line}`)
end
return table.concat(lines, "\n")
