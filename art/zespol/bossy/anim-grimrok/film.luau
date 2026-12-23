--!nonstrict
-- tools/anim/film/mobs/sim.luau for a boss (bossy.anim-grimrok): the game's own rig on his real mesh, every cast with
-- the timing the client gives it (tools/anim/bossfilm/casts: hit, hold, turn, the leap's arc and landing). Same output:
--   lune run art/zespol/bossy/anim-grimrok/film.luau <meshes dir> <out.json> <fps> grimrok[:name,name]
-- A name is a cast's action (the first cast of it), or a state: guard idle walk run enraged shielded flinch.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local SRC = "../../../../src/"
local DISK = "src/"
local DEFAULT = { "idle", "walk", "run", "attack1", "attack2", "cast", "hit", "death" }

local Casts: any = require("../../../../tools/anim/bossfilm/casts")
local Bosses: any = require("../../../../src/shared/Data/Bosses")
local BipedStyles = require("../../../../src/shared/Data/BipedStyles")
local CombatData: any = require("../../../../src/shared/Data/Combat")
local FlyerStyles = require("../../../../src/shared/Data/FlyerStyles")
local MonsterAbilities: any = require("../../../../src/shared/Data/MonsterAbilities")
local MonsterLooks = require("../../../../src/shared/Data/MonsterLooks")
local MonsterMove = require("../../../../src/shared/Logic/MonsterMove")
local Monsters: any = require("../../../../src/shared/Data/Monsters")
local QuadStyles = require("../../../../src/shared/Data/QuadStyles")
local RigidStyles = require("../../../../src/shared/Data/RigidStyles")

local clockNow = 0

-- ── instances ──────────────────────────────────────────────────────────────────────────────────────────────────
local Methods = {}
local ISA = {
	Bone = { Bone = true, Attachment = true },
	MeshPart = { MeshPart = true, BasePart = true, PVInstance = true },
	Part = { Part = true, BasePart = true, PVInstance = true },
	Model = { Model = true, PVInstance = true },
}

local function make(class: string, name: string?): any
	local raw = { ClassName = class, Name = name or class, _kids = {}, _attr = {}, _isInst = true }
	return setmetatable(raw, Methods.meta)
end

local function modelOf(inst: any): any
	local at = inst
	while at do
		if at.ClassName == "Model" then
			return at
		end
		at = rawget(at, "Parent_")
	end
	return nil
end

local function restWorld(bone: any): any
	local p = bone.Parent
	return (if p.ClassName == "Bone" then restWorld(p) else p.CFrame) * bone.CFrame
end
local function posedWorld(bone: any): any
	local p = bone.Parent
	return (if p.ClassName == "Bone" then posedWorld(p) else p.CFrame) * bone.CFrame * bone.Transform
end

function Methods.IsA(self, class)
	local set = ISA[self.ClassName]
	return class == self.ClassName or class == "Instance" or (set ~= nil and set[class] == true)
end
function Methods.GetChildren(self)
	return table.clone(self._kids)
end
function Methods.GetDescendants(self)
	local out = {}
	local function walk(i)
		for _, k in i._kids do
			table.insert(out, k)
			walk(k)
		end
	end
	walk(self)
	return out
end
function Methods.FindFirstChild(self, name, deep)
	for _, k in if deep then self:GetDescendants() else self._kids do
		if k.Name == name then
			return k
		end
	end
	return nil
end
function Methods.FindFirstChildOfClass(self, class)
	for _, k in self._kids do
		if k.ClassName == class then
			return k
		end
	end
	return nil
end
function Methods.FindFirstChildWhichIsA(self, class, deep)
	for _, k in if deep then self:GetDescendants() else self._kids do
		if k:IsA(class) then
			return k
		end
	end
	return nil
end
function Methods.IsDescendantOf(self, other)
	return self.Parent ~= nil
end
function Methods.GetAttribute(self, n)
	return self._attr[n]
end
function Methods.SetAttribute(self, n, v)
	self._attr[n] = v
end
function Methods.GetPivot(self)
	if self.ClassName == "Model" then
		return self.PrimaryPart.CFrame * self.PrimaryPart.PivotOffset
	end
	return self.CFrame * self.PivotOffset
end
function Methods.PivotTo(self, cf)
	self.PrimaryPart.CFrame = cf * self.PrimaryPart.PivotOffset:Inverse()
end
function Methods.GetScale(self)
	return self._scale or 1
end
function Methods.Destroy(self)
	self.Parent = nil
end
function Methods.ClearAllChildren(self)
	for _, k in table.clone(self._kids) do
		k.Parent = nil
	end
end
function Methods.Clone(self)
	local c = make(self.ClassName, self.Name)
	for k, v in self do
		if k ~= "_kids" and k ~= "_attr" and k ~= "Parent_" then
			rawset(c, k, v)
		end
	end
	return c
end
function Methods.ApplyMesh(self, other)
	rawset(self, "_em", other._em)
	rawset(self, "MeshSize", other.MeshSize)
end

local SIGNAL = {
	Connect = function()
		return { Disconnect = function() end }
	end,
}

Methods.meta = {
	__index = function(self, key)
		if key == "Parent" then
			return rawget(self, "Parent_")
		elseif key == "CFrame" then
			-- (the parts hang on the PrimaryPart like welds)
			local rel = rawget(self, "_rel")
			if rel then
				return modelOf(self)._base * rel
			end
			return rawget(self, "_cf") or CFrame.identity
		elseif key == "Position" then
			return self.CFrame.Position
		elseif key == "WorldCFrame" then
			return restWorld(self) -- (the engine's WorldCFrame of a Bone leaves its Transform out)
		elseif key == "TransformedWorldCFrame" then
			return posedWorld(self)
		elseif key == "WorldPosition" then
			return restWorld(self).Position
		elseif key == "MeshContent" then
			return { _em = rawget(self, "_em") }
		elseif key == "HasSkinnedMesh" then
			return #self._em.bones > 0
		elseif key == "AncestryChanged" or key == "Destroying" then
			return SIGNAL
		end
		return Methods[key]
	end,
	__newindex = function(self, key, value)
		if key == "Parent" then
			local was = rawget(self, "Parent_")
			if was then
				local at = table.find(was._kids, self)
				if at then
					table.remove(was._kids, at)
				end
			end
			rawset(self, "Parent_", value)
			if value then
				table.insert(value._kids, self)
			end
		elseif key == "CFrame" then
			local rel = rawget(self, "_rel")
			if rel then
				modelOf(self)._base = value * rel:Inverse()
			else
				rawset(self, "_cf", value)
			end
		else
			rawset(self, key, value)
		end
	end,
	__tostring = function(self)
		return self.Name
	end,
}

-- ── the editable mesh ──────────────────────────────────────────────────────────────────────────────────────────
local EM = {}
EM.__index = EM
local function editable(mesh: any): any
	return setmetatable({
		pos = table.clone(mesh.pos),
		faces = mesh.faces,
		bones = table.clone(mesh.bones),
		skin = table.clone(mesh.skin),
		src = mesh.src or mesh,
		version = 0,
	}, EM)
end
function EM:GetVertices()
	local ids = table.create(#self.pos)
	for i = 1, #self.pos do
		ids[i] = i
	end
	return ids
end
function EM:GetPosition(i)
	return self.pos[i]
end
function EM:SetPosition(i, v)
	self.pos[i] = v
	self.moved = true
	self.version += 1
end
function EM:SetNormal() end
function EM:GetFaces()
	local ids = {}
	for i = 1, #self.faces / 3 do
		ids[i] = i
	end
	return ids
end
function EM:GetFaceVertices(f)
	return { self.faces[f * 3 - 2] + 1, self.faces[f * 3 - 1] + 1, self.faces[f * 3] + 1 }
end
function EM:GetBones()
	local ids = {}
	for i in self.bones do
		ids[i] = i
	end
	return ids
end
function EM:GetBoneName(i)
	return self.bones[i].name
end
function EM:GetBoneByName(name)
	for i, b in self.bones do
		if b.name == name then
			return i
		end
	end
	return nil
end
function EM:GetBoneCFrame(i)
	return self.bones[i].cf or CFrame.identity
end
function EM:GetBoneParent(i)
	return self.bones[i].parent
end
function EM:AddBone(o)
	table.insert(self.bones, { name = o.Name, parent = o.ParentId, cf = o.CFrame })
	return #self.bones
end
function EM:GetVertexBones(i)
	local ids = {}
	for k = 1, #(self.skin[i] or {}), 2 do
		table.insert(ids, self.skin[i][k])
	end
	return ids
end
function EM:GetVertexBoneWeights(i)
	local ws = {}
	for k = 2, #(self.skin[i] or {}), 2 do
		table.insert(ws, self.skin[i][k])
	end
	return ws
end
function EM:SetVertexBones(i, ids)
	self.skin[i] = {}
	for _, id in ids do
		table.insert(self.skin[i], id)
		table.insert(self.skin[i], 0)
	end
	self.reskinned = true
end
function EM:SetVertexBoneWeights(i, ws)
	for k, w in ws do
		self.skin[i][k * 2] = w
	end
end
function EM:Destroy() end

-- ── the client modules, loaded with the stand-ins ──────────────────────────────────────────────────────────────
local replicated = make("Folder", "ReplicatedStorage")
local assets = make("Folder", "Assets")
assets.Parent = replicated
local monstersFolder = make("Folder", "Monsters")
monstersFolder.Parent = assets

local function sharedPath(path: string): any
	return setmetatable({ _path = path }, {
		__index = function(self, key)
			return sharedPath(self._path .. "/" .. key)
		end,
	})
end
rawset(replicated, "Shared", sharedPath("shared"))

local AssetService = {
	CreateEditableMeshAsync = function(_, content)
		return editable(content._em)
	end,
	CreateMeshPartAsync = function(_, content)
		local p = make("MeshPart", "Temp")
		rawset(p, "_em", content._em)
		return p
	end,
}
local RunService = {
	IsStudio = function()
		return false
	end,
	IsClient = function()
		return true
	end,
}
local Players = {
	GetPlayers = function()
		return {}
	end,
	GetPlayerByUserId = function()
		return nil
	end,
}
local Workspace = {
	CurrentCamera = nil,
	FindFirstChild = function()
		return nil
	end,
	GetServerTimeNow = function()
		return clockNow
	end,
	Raycast = function()
		return nil
	end,
}
local SERVICES = {
	ReplicatedStorage = replicated,
	AssetService = AssetService,
	RunService = RunService,
	Players = Players,
	Workspace = Workspace,
	UserInputService = { TouchEnabled = false, KeyboardEnabled = true },
}
local env: any = {
	game = {
		GetService = function(_, name)
			return SERVICES[name] or error("no service " .. name)
		end,
	},
	workspace = Workspace,
	CFrame = CFrame,
	Vector3 = Vector3,
	Vector2 = roblox.Vector2,
	Color3 = roblox.Color3,
	Instance = {
		new = function(class)
			local i = make(class)
			if class == "Bone" then
				i.Transform = CFrame.identity
				i.CFrame = CFrame.identity
			end
			return i
		end,
	},
	Content = {
		fromObject = function(em)
			return { _em = em }
		end,
	},
	Enum = setmetatable({}, {
		__index = function(_, a)
			return setmetatable({}, {
				__index = function(_, b)
					return a .. "." .. b
				end,
			})
		end,
	}),
	RaycastParams = {
		new = function()
			return {}
		end,
	},
	task = {
		spawn = function(f, ...)
			f(...)
		end,
		wait = function()
			return 0
		end,
		delay = function() end,
		defer = function(f, ...)
			f(...)
		end,
	},
	os = setmetatable({
		clock = function()
			return clockNow
		end,
	}, { __index = os }),
	typeof = function(v)
		if type(v) == "table" and rawget(v, "_isInst") then
			return "Instance"
		end
		return typeof(v)
	end,
}
local loaded: { [string]: any } = {}
local function scriptAt(path: string): any
	return setmetatable({ _path = path }, {
		__index = function(self, key)
			if key == "Parent" then
				return scriptAt((string.match(self._path, "^(.*)/[^/]+$")))
			end
			return scriptAt(self._path .. "/" .. key)
		end,
	})
end
local function load(path: string): any
	if path == "client/UI/State" then
		return {
			Get = function()
				return nil
			end,
		}
	end
	if string.sub(path, 1, 7) == "shared/" and string.sub(path, 1, 12) ~= "shared/Util/" then
		return require(SRC .. path)
	end
	if path == "shared/Util/MountGear" then
		return {
			isGear = function()
				return false
			end,
		}
	end
	if loaded[path] == nil then
		local e = table.clone(env)
		e.script = scriptAt(path)
		e.require = function(p)
			return load(p._path)
		end
		loaded[path] =
			luau.load(fs.readFile(`{DISK}{path}.luau`), { debugName = path, environment = e, injectGlobals = true })()
	end
	return loaded[path]
end

local BipedRig = load("client/Anim/BipedRig")
local QuadRig = load("client/Anim/QuadRig")
local FlyerRig = load("client/Anim/FlyerRig")
local RigidRig = load("client/Anim/RigidRig")

-- ── a look from the dump ───────────────────────────────────────────────────────────────────────────────────────
local dir, out, fps = process.args[1], process.args[2], tonumber(process.args[3]) or 30
local dumps: { [string]: any } = {}
local function dumpOf(model: string): any
	if not dumps[model] then
		dumps[model] = serde.decode("json", fs.readFile(`{dir}/Monsters.{model}.json`))
	end
	return dumps[model]
end

local function cfOf(c: { number }, k: number): any
	return CFrame.new(c[1] * k, c[2] * k, c[3] * k, c[4], c[5], c[6], c[7], c[8], c[9], c[10], c[11], c[12])
end

local function lookOf(modelName: string, k: number): any
	local d = dumpOf(modelName)
	local look = make("Model", modelName)
	rawset(look, "_base", CFrame.identity)
	rawset(look, "_scale", k)
	local parts: { [string]: any } = {}
	for i, p in d.parts do
		local part = make(if p.mesh then "MeshPart" else "Part", p.name)
		rawset(part, "_rel", cfOf(p.cf, k))
		part.Size = Vector3.new(p.size[1], p.size[2], p.size[3]) * k
		part.Transparency = p.transparency
		part.PivotOffset = CFrame.identity
		if p.mesh then
			local m = p.mesh
			if not m.pos then
				m.pos, m.skin, m.bones = {}, m.weights or {}, {}
				for v = 1, #m.verts, 3 do
					table.insert(m.pos, Vector3.new(m.verts[v], m.verts[v + 1], m.verts[v + 2]))
				end
				for j, n in m.boneNames or {} do
					m.bones[j] = { name = n }
				end
			end
			rawset(part, "_em", m)
			rawset(part, "_part", i)
			part.MeshSize = Vector3.new(p.size[1], p.size[2], p.size[3])
			part.MeshId = modelName .. i
			part.TextureContent = ""
		end
		part.Parent = look
		if p.name == d.root and not look.PrimaryPart then
			look.PrimaryPart = part
			part.PivotOffset = cfOf(d.pivot, k)
		end
		parts[p.name] = parts[p.name] or part
	end
	local bones, world = {}, {}
	for _, b in d.bones do
		world[b.name] = world[b.name] or cfOf(b.cf, k)
	end
	for _, b in d.bones do
		if not bones[b.name] then
			local bone = make("Bone", b.name)
			bone.Transform = CFrame.identity
			bones[b.name] = bone
		end
	end
	for _, b in d.bones do
		local bone = bones[b.name]
		if not bone.Parent then
			local parent = if b.parent then bones[b.parent] else parts[b.part]
			local base = if b.parent then world[b.parent] else parts[b.part]._rel
			bone.CFrame = base:Inverse() * world[b.name]
			bone.Parent = parent
		end
	end
	look.Parent = replicated
	if not monstersFolder:FindFirstChild(modelName) then
		local t = make("Model", modelName)
		rawset(t, "_scale", 1)
		t.Parent = monstersFolder
	end
	return look
end

-- ── the plan of a cast or a state ────────────────────────────────────────────────────────────────────────────
local PRE, POST = 0.3, 0.6
local LOOPS = { guard = 2, idle = 4, walk = 2.4, run = 2.4, enraged = 2, shielded = 2, flinch = 3 }
local function plan(rig: any, def: any, state: string): (number, number?, (number) -> any)
	local base = { now = 0, dt = 0, speed = 0, yawRate = 0, combat = true, look = { 0, -6, -12 } }
	if LOOPS[state] then
		return LOOPS[state],
			nil,
			function(t)
				local i = table.clone(base)
				i.now = t
				if state == "idle" then
					i.combat, i.look = false, nil
				elseif state == "walk" or state == "run" then
					i.speed, i.gait = def.moveSpeed * (if state == "walk" then 0.5 else 1), state
				elseif state == "flinch" and t >= 0 then
					local k = math.clamp(math.floor(t), 0, 2)
					i.hitAt, i.hitSide = k, ({ "front", "left", "back" })[k + 1]
				end
				i.enraged, i.shielded = state == "enraged", state == "shielded"
				return i
			end
	end
	local cast
	for _, c in Casts.of("grimrok") do
		if c.name == state then
			cast = c
			break
		end
	end
	local action = rig.motion.style.actions[state]
	assert(cast and action, state)
	local hit = rig.mod.ownHit(action) or cast.hit
	local run = {
		name = state,
		start = PRE,
		hit = cast.hit,
		reach = cast.reach,
		hold = cast.hold,
		turn = cast.turn,
		arc = cast.arc,
	}
	local after = table.clone(run)
	after.reach = nil
	return PRE + rig.mod.length(action, cast.hit, cast.hold) + POST,
		PRE + hit,
		function(t)
			local i = table.clone(base)
			i.now = t
			if t >= PRE - 1e-6 then
				i.action = run
			end
			-- (a leap: the server's landing with the blow; then the root is there and the reach is dropped)
			if cast.arc and t > PRE + hit + 1e-6 then
				i.root, i.action = run.reach, after
			end
			if state == "death" then
				i.look = nil
			end
			return i
		end
end

local function r4(x: number): number
	return math.round(x * 1e4) / 1e4
end
local function flat(cf: any): { number }
	local c = { cf:GetComponents() }
	for i, v in c do
		c[i] = r4(v)
	end
	return c
end

local function rigOf(look: any, id: string, asset: any): (any, string)
	local styleId = MonsterLooks.motionOf(asset, function(bone)
		return look:FindFirstChild(bone, true) ~= nil
	end) :: string
	local rig
	if BipedStyles.get(styleId) then
		rig = BipedRig.new(look, styleId, 3.1, asset.grip, asset.model)
	elseif QuadStyles.get(styleId) then
		rig = QuadRig.new(look, styleId, 7.3, asset.model)
	elseif RigidStyles.get(styleId) then
		rig = (FlyerStyles.get(styleId) and FlyerRig.new(look, styleId, 7.3, asset.model))
			or RigidRig.new(look, styleId, 7.3, asset.model, nil)
	else
		rig = FlyerRig.new(look, styleId, 7.3, asset.model)
	end
	return rig, styleId
end
local APPLY = { quad = QuadRig, rigid = RigidRig, flyer = FlyerRig, biped = BipedRig }

local films = {}
for a = 4, #process.args do
	local id, list = string.match(process.args[a], "^([^:]+):?(.*)$")
	local states = if list ~= "" then string.split(list, ",") else DEFAULT
	local kind = Bosses.byId[id]
	local look = MonsterLooks.get(id, kind.region) :: any
	local asset = look.asset
	local k = kind.look.size * (asset.visual or 1)
	local film = { id = id, model = asset.model, scale = k, tint = asset.color, fps = fps, states = {} }
	for _, state in states do
		clockNow = 0
		local model = lookOf(asset.model, k)
		local rig, styleId = rigOf(model, id, asset)
		if not rig then
			print(`{id}: no rig ({styleId})`)
			break
		end
		film.style, film.kind = styleId, rig.kind
		local style = rig.motion.style
		local length, hit, input = plan(rig, kind, state)
		-- a second of the same input's start first, so springs, heads and gaits have settled as in the game
		local SETTLE = 1
		local dt = 1 / 60
		local frames = {}
		local travel, yaw = 0, 0
		local last = nil
		local shifted: { of: any, run: any } = { of = nil, run = nil }
		local n = math.floor((SETTLE + length) / dt)
		local every = math.max(1, math.floor(60 / fps + 0.5))
		for f = 0, n do
			local t = f * dt - SETTLE
			clockNow = 100 + t
			local i = input(if t < 0 and hit then 0 else t)
			i.now = clockNow
			i.dt = if f == 0 then 0 else dt
			i.snap = f == 0
			i.serverNow = clockNow
			if i.action then
				-- one table for the whole action, as the controllers keep it (QuadMotion fades by its identity)
				if shifted.of ~= i.action then
					-- (the landing keeps the run: only its reach is dropped)
					if i.root and shifted.run then
						shifted.run.reach = nil
						model._base = CFrame.new(i.root[1], i.root[2], i.root[3]) * model._base
					else
						shifted.run = table.clone(i.action)
						shifted.run.start += 100
					end
					shifted.of = i.action
				end
				i.action = shifted.run
			end
			if i.hitAt then
				i.hitAt += 100
			end
			i.root = nil
			local posed = rig.mod.step(rig.motion, i)
			APPLY[rig.kind].apply(rig, posed, i.now)
			if t >= 0 then
				travel += i.speed * dt
				yaw += i.yawRate * dt
			end
			if t >= -1e-6 and math.round(t / dt) % every == 0 then
				local parts = {}
				for _, p in model:GetDescendants() do
					local em = rawget(p, "_em")
					if em and p.Transparency < 1 then
						local s = p.Size
						local entry: any = {
							p = rawget(p, "_part"),
							cf = flat(p.CFrame),
							size = { r4(s.X), r4(s.Y), r4(s.Z) },
							a = r4(p.Transparency),
						}
						if #em.bones > 0 then
							entry.bones = {}
							for j, b in em.bones do
								local bone = p:FindFirstChild(b.name, true) or model:FindFirstChild(b.name, true)
								if bone then
									entry.bones[j] = flat(posedWorld(bone) * restWorld(bone):Inverse())
								else
									entry.bones[j] = flat(CFrame.identity)
								end
							end
							if em.reskinned then
								entry.skin = `{id}.{rawget(p, "_part")}`
								film.skins = film.skins or {}
								film.skins[entry.skin] = film.skins[entry.skin] or em.skin
							end
						end
						if em.moved and em.version ~= last then
							local flatPos = {}
							for _, v in em.pos do
								table.insert(flatPos, r4(v.X))
								table.insert(flatPos, r4(v.Y))
								table.insert(flatPos, r4(v.Z))
							end
							entry.pos = flatPos
						end
						table.insert(parts, entry)
					end
				end
				table.insert(frames, { t = r4(t), travel = r4(travel), yaw = r4(yaw), parts = parts })
			end
		end
		if rig.head then
			film.head = rig.head.state .. " " .. (rig.head.shared.why or "")
		end
		table.insert(film.states, { state = state, hit = hit, length = length, frames = frames })
	end
	table.insert(films, film)
	print(`{id}: {film.kind} {film.style} head={film.head}`)
end
fs.writeFile(out, serde.encode("json", films))
