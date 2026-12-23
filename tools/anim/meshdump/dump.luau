--!nonstrict
-- Reads the drawn models of ReplicatedStorage.Assets.<folder> out of Studio (edit mode, READ ONLY: nothing in the place
-- changes) and posts them to tools/anim/meshdump/recv.py on this computer, so the monsters' motions can be filmed in the
-- cloud (tools/anim/film/mobs). Run through the Studio MCP (execute_luau) with HttpService.HttpEnabled on for the while.
-- FOLDERS / ONLY / SKIP choose the models. Progress: workspace attributes are not touched, see recv.py's output.

local FOLDERS = { "Monsters", "Npcs" }
local ONLY = nil -- e.g. { wolf = true }
local URL = "http://127.0.0.1:8765/"
local TEX = 512 -- the colour map's side in the dump

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")

local CHUNK = 700000

local function post(name: string, text: string)
	local n = math.max(1, math.ceil(#text / CHUNK))
	for i = 1, n do
		local res = HttpService:RequestAsync({
			Url = `{URL}{HttpService:UrlEncode(name)}?part={i}&of={n}`,
			Method = "POST",
			Headers = { ["Content-Type"] = "text/plain" },
			Body = string.sub(text, (i - 1) * CHUNK + 1, i * CHUNK),
		})
		if not res.Success then
			error(`post {name}: {res.StatusCode}`)
		end
	end
end

local function r(x: number): number
	return math.round(x * 1e5) / 1e5
end

local function cfOf(cf: CFrame): { number }
	local out = { cf:GetComponents() }
	for i, v in out do
		out[i] = r(v)
	end
	return out
end

local function texture(name: string, content: any): boolean
	local ok, img = pcall(function()
		return AssetService:CreateEditableImageAsync(content)
	end)
	if not ok or not img then
		return false
	end
	local size = img.Size
	local w, h = size.X, size.Y
	local step = math.max(1, math.floor(math.max(w, h) / TEX))
	local src = img:ReadPixelsBuffer(Vector2.zero, size)
	img:Destroy()
	local ow, oh = w // step, h // step
	local out = buffer.create(ow * oh * 3)
	local at = 0
	for y = 0, oh - 1 do
		for x = 0, ow - 1 do
			for c = 0, 2 do
				local sum = 0
				for dy = 0, step - 1 do
					for dx = 0, step - 1 do
						sum += buffer.readu8(src, ((y * step + dy) * w + x * step + dx) * 4 + c)
					end
				end
				buffer.writeu8(out, at, sum // (step * step))
				at += 1
			end
		end
		if y % 32 == 0 then
			task.wait()
		end
	end
	post(`{name}.{ow}x{oh}.rgb64`, buffer.tostring(EncodingService:Base64Encode(out)))
	return true
end

local function meshOf(part: MeshPart): any
	local em = AssetService:CreateEditableMeshAsync((part :: any).MeshContent, { FixedSize = true })
	local index: { [number]: number } = {}
	local verts, weights = {}, {}
	local boneNames, boneIndex = {}, {}
	for i, b in em:GetBones() do
		boneIndex[b] = i
		boneNames[i] = em:GetBoneName(b)
	end
	local k = part.Size / part.MeshSize
	for i, v in em:GetVertices() do
		index[v] = i - 1
		local p = em:GetPosition(v) * k
		table.insert(verts, r(p.X))
		table.insert(verts, r(p.Y))
		table.insert(verts, r(p.Z))
		if #boneNames > 0 then
			local ids, ws = em:GetVertexBones(v), em:GetVertexBoneWeights(v)
			local w = {}
			for j, id in ids do
				if (ws[j] or 0) > 0.004 then
					table.insert(w, boneIndex[id])
					table.insert(w, math.round(ws[j] * 1000) / 1000)
				end
			end
			table.insert(weights, w)
		end
		if i % 2000 == 0 then
			task.wait()
		end
	end
	local faces, uvs = {}, {}
	for i, f in em:GetFaces() do
		for _, v in em:GetFaceVertices(f) do
			table.insert(faces, index[v])
		end
		for _, id in em:GetFaceUVs(f) do
			local uv = em:GetUV(id) or Vector2.zero
			table.insert(uvs, math.round(uv.X * 1e4) / 1e4)
			table.insert(uvs, math.round(uv.Y * 1e4) / 1e4)
		end
		if i % 2000 == 0 then
			task.wait()
		end
	end
	em:Destroy()
	return { verts = verts, weights = weights, faces = faces, uvs = uvs, boneNames = boneNames }
end

local function dump(folder: string, model: Model)
	local root = model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart
	local space = root and root.CFrame or model:GetPivot()
	local out = {
		model = model.Name,
		folder = folder,
		root = root and root.Name,
		pivot = cfOf(space:ToObjectSpace(model:GetPivot())),
		parts = {},
		bones = {},
	}
	local seen = 0
	for _, d in model:GetDescendants() do
		if d:IsA("Bone") then
			table.insert(out.bones, {
				name = d.Name,
				parent = d.Parent:IsA("Bone") and d.Parent.Name or nil,
				part = d.Parent:IsA("BasePart") and d.Parent.Name or nil,
				cf = cfOf(space:ToObjectSpace(d.WorldCFrame)),
			})
		elseif d:IsA("BasePart") then
			local p = {
				name = d.Name,
				class = d.ClassName,
				size = { r(d.Size.X), r(d.Size.Y), r(d.Size.Z) },
				cf = cfOf(space:ToObjectSpace(d.CFrame)),
				transparency = d.Transparency,
				color = { d.Color.R, d.Color.G, d.Color.B },
			}
			if d:IsA("MeshPart") and d.Transparency < 1 then
				seen += 1
				local ok, res = pcall(meshOf, d)
				if ok then
					p.mesh = res
				else
					p.error = tostring(res)
				end
				local sa = d:FindFirstChildOfClass("SurfaceAppearance")
				local content = sa and (sa :: any).ColorMapContent or (d :: any).TextureContent
				local file = `{folder}.{model.Name}.{seen}`
				local okT, did = pcall(texture, file, content)
				p.texture = if okT and did then file else nil
				p.textureError = if okT then nil else tostring(did)
			end
			table.insert(out.parts, p)
		end
	end
	post(`{folder}.{model.Name}.json`, HttpService:JSONEncode(out))
end

task.spawn(function()
	local done, failed = 0, {}
	for _, folder in FOLDERS do
		local f = game:GetService("ReplicatedStorage").Assets:FindFirstChild(folder)
		for _, model in f and f:GetChildren() or {} do
			if model:IsA("Model") and (not ONLY or ONLY[model.Name]) then
				local ok, err = pcall(dump, folder, model)
				if ok then
					done += 1
				else
					table.insert(failed, `{folder}.{model.Name}: {err}`)
				end
				task.wait()
			end
		end
	end
	post("DONE.txt", `{done} models\n{table.concat(failed, "\n")}`)
end)
return "started"
