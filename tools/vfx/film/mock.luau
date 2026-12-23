--!nocheck
-- A small stand-in for the Roblox engine, enough to run the game's REAL effect modules (src/client/Vfx/*,
-- Controllers/VfxController, Controllers/StatusAuraController) in Lune on an artificial clock:
--   * instances with classes, defaults and property checks from Lune's reflection database: a property that does not
--     exist or gets a value of the wrong type raises an error like in Studio, so broken pieces show up
--   * game / workspace / services, signals, task, os.clock, RunService steps, TweenService, Random (seeded)
--   * a module loader: `require(script.Parent.X)` / `require(ReplicatedStorage.Shared.X)` load the files of src/
--     (client modules with this environment, shared Data / Logic / Config natively through Lune, as the tests do)
-- dump.luau drives it frame by frame and records what the effects look like.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local ROOT = "../../../" -- the repo root from this file (require paths)

local M = {}

local Vector3, Color3 = roblox.Vector3, roblox.Color3
-- Lune 0.10.5 builds lookAt / lookAlong / new(at, target) with the rotation transposed (looking at -Z turns to +Z):
-- the same constructors, right
local CFrame = {}
function CFrame.lookAlong(at, dir, up)
	if dir.Magnitude < 1e-6 then
		return roblox.CFrame.new(at)
	end
	local back = -dir.Unit
	local right = (up or Vector3.yAxis):Cross(back)
	if right.Magnitude < 1e-5 then
		right = if math.abs(back.Y) > 0.9 then Vector3.xAxis else Vector3.yAxis:Cross(back)
	end
	right = right.Unit
	return roblox.CFrame.fromMatrix(at, right, back:Cross(right), back)
end
function CFrame.lookAt(at, target, up)
	return CFrame.lookAlong(at, target - at, up)
end
function CFrame.new(a, b, ...)
	if typeof(a) == "Vector3" and typeof(b) == "Vector3" then
		return CFrame.lookAlong(a, b - a)
	elseif a == nil then
		return roblox.CFrame.new()
	elseif b == nil then
		return roblox.CFrame.new(a)
	end
	return roblox.CFrame.new(a, b, ...)
end
setmetatable(CFrame :: any, { __index = roblox.CFrame })
M.CFrame = CFrame
local Enum = roblox.Enum
local baseTypeof = typeof

-- Time ----------------------------------------------------------------------------------------------------------

M.START = 100 -- os.clock() of the film's first frame
M.now = M.START
M.logs = {} -- { t, kind, text }: warnings and errors of the game's modules
local seen = {}

function M.log(kind, text)
	text = tostring(text)
	local key = kind .. text
	if seen[key] then
		seen[key].count += 1
		return
	end
	local row = { t = M.now - M.START, kind = kind, text = text, count = 1 }
	seen[key] = row
	table.insert(M.logs, row)
end

local jobs = {}
local jobId = 0

local function resume(co, ...)
	local ok, err = coroutine.resume(co, ...)
	if not ok then
		M.log("error", `{err}\n{debug.traceback(co)}`)
	end
end

local function schedule(seconds, co, ...)
	jobId += 1
	local job = { at = M.now + math.max(0, seconds or 0), id = jobId, co = co, args = table.pack(...) }
	table.insert(jobs, job)
	return job
end

local task = {}
local function thread(fn)
	return if type(fn) == "thread" then fn else coroutine.create(fn)
end
function task.spawn(fn, ...)
	local co = thread(fn)
	resume(co, ...)
	return co
end
function task.defer(fn, ...)
	local co = thread(fn)
	schedule(0, co, ...)
	return co
end
function task.delay(seconds, fn, ...)
	local co = thread(fn)
	schedule(seconds, co, ...)
	return co
end
function task.wait(seconds)
	local at = M.now
	schedule(seconds or 0, coroutine.running())
	coroutine.yield()
	return M.now - at
end
function task.cancel(co)
	for i = #jobs, 1, -1 do
		if jobs[i].co == co then
			table.remove(jobs, i)
		end
	end
end
M.task = task

local function runJobs()
	local due = {}
	for i = #jobs, 1, -1 do
		if jobs[i].at <= M.now + 1e-9 then
			table.insert(due, table.remove(jobs, i))
		end
	end
	table.sort(due, function(a, b)
		return if a.at ~= b.at then a.at < b.at else a.id < b.id
	end)
	for _, job in due do
		resume(job.co, table.unpack(job.args, 1, job.args.n))
	end
end

-- Signals -------------------------------------------------------------------------------------------------------

local Signal = {}
Signal.__index = Signal
local function newSignal()
	return setmetatable({ list = {} }, Signal)
end
M.signal = newSignal
function Signal:Connect(fn)
	local connection = { Connected = true }
	connection.fn = fn
	function connection:Disconnect()
		connection.Connected = false
		local i = table.find(self.owner.list, connection)
		if i then
			table.remove(self.owner.list, i)
		end
	end
	connection.owner = self
	table.insert(self.list, connection)
	return connection
end
function Signal:Once(fn)
	local connection
	connection = self:Connect(function(...)
		connection:Disconnect()
		fn(...)
	end)
	return connection
end
function Signal:Wait()
	local co = coroutine.running()
	self:Once(function(...)
		schedule(0, co, ...)
	end)
	return coroutine.yield()
end
function Signal:Fire(...)
	for _, connection in table.clone(self.list) do
		if connection.Connected then
			resume(coroutine.create(connection.fn), ...)
		end
	end
end

-- Classes -------------------------------------------------------------------------------------------------------

local db = roblox.getReflectionDatabase()
local classes = {}

-- { props = { [name]: { kind, enum } }, defaults, supers = { [class]: true } }
local function classOf(name)
	local known = classes[name]
	if known then
		return known
	end
	local info = { props = {}, defaults = {}, supers = {} }
	local at = name
	local first = db:GetClass(name)
	if not first then
		error(`Unable to create an Instance of type "{name}"`)
	end
	for k, v in first.DefaultProperties do
		info.defaults[k] = v
	end
	while at do
		local c = db:GetClass(at)
		if not c then
			break
		end
		info.supers[at] = true
		for k, p in c.Properties do
			if not info.props[k] then
				info.props[k] = tostring(p.Datatype)
			end
		end
		at = c.Superclass
	end
	classes[name] = info
	return info
end

local EXTRA_DEFAULTS = {
	BasePart = {
		CFrame = CFrame.new(),
		Size = Vector3.new(4, 1.2, 2),
		Color = Color3.fromRGB(163, 162, 165),
		Transparency = 0,
		Anchored = false,
		Material = Enum.Material.Plastic,
		AssemblyLinearVelocity = Vector3.zero,
		AssemblyAngularVelocity = Vector3.zero,
		Massless = false,
	},
	Part = { Shape = Enum.PartType.Block },
	Attachment = { CFrame = CFrame.new() },
	Humanoid = { WalkSpeed = 16, HipHeight = 2, Health = 100, MaxHealth = 100, CameraOffset = Vector3.zero },
	Beam = { TextureSpeed = 1, LightEmission = 0, LightInfluence = 0, Brightness = 1 },
	SurfaceGui = { Brightness = 1, LightInfluence = 0 },
}

-- Datatype text of the database -> what typeof() of the assigned value must be
local WANT = {
	["Value(Vector3)"] = "Vector3",
	["Value(CFrame)"] = "CFrame",
	["Value(Color3)"] = "Color3",
	["Value(Color3uint8)"] = "Color3",
	["Value(NumberSequence)"] = "NumberSequence",
	["Value(ColorSequence)"] = "ColorSequence",
	["Value(NumberRange)"] = "NumberRange",
	["Value(Vector2)"] = "Vector2",
	["Value(UDim2)"] = "UDim2",
	["Value(Float32)"] = "number",
	["Value(Float64)"] = "number",
	["Value(Int32)"] = "number",
	["Value(Int64)"] = "number",
	["Value(Bool)"] = "boolean",
}

M.tracked = {} -- instances dump.luau looks at every frame, in creation order
local TRACK = {
	ParticleEmitter = "emitter",
	Beam = "beam",
	Trail = "trail",
	PointLight = "light",
	SpotLight = "light",
	SurfaceLight = "light",
	SurfaceGui = "surface",
	Decal = "decal",
	Part = "part",
	WedgePart = "part",
	MeshPart = "part",
	BillboardGui = "other",
	ParticleEmitterLegacy = "other",
	Fire = "other",
	Smoke = "other",
	Sparkles = "other",
}
local welds = {}

local Methods = {}
local mt = {}
M.emitHook = nil -- (emitter, count) -> ()
M.clearHook = nil -- (emitter) -> (): Clear() or taken out of the world

local SIGNALS = {
	ChildAdded = true,
	ChildRemoved = true,
	DescendantAdded = true,
	DescendantRemoving = true,
	AncestryChanged = true,
	Destroying = true,
	Changed = true,
	CharacterAdded = true,
	CharacterRemoving = true,
	PlayerAdded = true,
	PlayerRemoving = true,
	Heartbeat = true,
	RenderStepped = true,
	Stepped = true,
	PreRender = true,
	PreAnimation = true,
	PreSimulation = true,
	PostSimulation = true,
	Completed = true,
	Died = true,
	HealthChanged = true,
	StateChanged = true,
	Ended = true,
	Loaded = true,
	InputBegan = true,
	InputEnded = true,
}

local uid = 0
local function newInstance(class, name)
	local info = classOf(class)
	uid += 1
	local self = setmetatable({
		_id = uid,
		_class = class,
		_info = info,
		_p = {},
		_name = name or class,
		_parent = nil,
		_children = {},
		_attributes = {},
		_signals = {},
	}, mt)
	local kind = TRACK[class]
	if kind then
		rawset(self, "_kind", kind)
		table.insert(M.tracked, self)
	elseif class == "Weld" or class == "WeldConstraint" then
		table.insert(welds, self)
	end
	return self
end
M.new = newInstance

local function isInstance(v)
	return type(v) == "table" and getmetatable(v) == mt
end
M.isInstance = isInstance

local function defaultOf(self, key)
	for super, list in EXTRA_DEFAULTS do
		if list[key] ~= nil and self._info.supers[super] then
			return list[key]
		end
	end
	return self._info.defaults[key]
end

local function worldCFrame(self)
	if self._info.supers.Attachment then
		local parent = self._parent
		local own = self._p.CFrame or CFrame.new()
		return if parent then worldCFrame(parent) * own else own
	end
	return self._p.CFrame or CFrame.new()
end
M.worldCFrame = worldCFrame

local function rad(v)
	return CFrame.fromOrientation(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
end

local COMPUTED = {
	Name = function(self)
		return self._name
	end,
	ClassName = function(self)
		return self._class
	end,
	Parent = function(self)
		return self._parent
	end,
	Position = function(self)
		return if self._info.supers.BasePart or self._info.supers.Attachment
			then (self._p.CFrame or CFrame.new()).Position
			else nil
	end,
	WorldPosition = function(self)
		return worldCFrame(self).Position
	end,
	WorldCFrame = function(self)
		return worldCFrame(self)
	end,
	WorldAxis = function(self)
		return worldCFrame(self).XVector
	end,
	Axis = function(self)
		return (self._p.CFrame or CFrame.new()).XVector
	end,
	RootPart = function(self)
		return if self._class == "Humanoid" and self._parent
			then self._parent:FindFirstChild("HumanoidRootPart")
			else nil
	end,
	IsLoaded = function()
		return true
	end,
	TimeLength = function()
		return 1
	end,
	AbsoluteSize = function()
		return roblox.Vector2.new(1280, 720)
	end,
	ViewportSize = function()
		return roblox.Vector2.new(1280, 720)
	end,
}

mt.__index = function(self, key)
	if type(key) == "string" and string.byte(key, 1) == 95 then
		return nil -- an unset field of this file (_parent, _destroyed...)
	end
	local method = Methods[key]
	if method then
		return method
	end
	local value = self._p[key]
	if value ~= nil then
		return value
	end
	local computed = COMPUTED[key]
	if computed then
		return computed(self)
	end
	if SIGNALS[key] then
		local signal = self._signals[key]
		if not signal then
			signal = newSignal()
			self._signals[key] = signal
		end
		return signal
	end
	value = defaultOf(self, key)
	if value ~= nil then
		return value
	end
	for _, child in self._children do
		if child._name == key then
			return child
		end
	end
	local lazy = rawget(self, "_lazy")
	if lazy then
		local child = lazy(self, key)
		if child then
			return child
		end
	end
	if self._info.props[key] then
		return nil
	end
	error(`{key} is not a valid member of {self._class} "{self._name}"`, 2)
end

mt.__tostring = function(self)
	return self._name
end

local function ancestry(self)
	local signal = self._signals.AncestryChanged
	if signal then
		signal:Fire(self, self._parent)
	end
	for _, child in self._children do
		ancestry(child)
	end
end

local function setParent(self, parent)
	local old = self._parent
	if old == parent then
		return
	end
	if parent and self._destroyed then
		error(`The Parent property of {self._name} is locked (destroyed)`, 3)
	end
	if old then
		local i = table.find(old._children, self)
		if i then
			table.remove(old._children, i)
		end
	end
	self._parent = parent
	local removed = old and old._signals.ChildRemoved
	if removed then
		removed:Fire(self)
	end
	if next(self._signals) or old then
		ancestry(self)
	end
	if parent then
		table.insert(parent._children, self)
		local signal = parent._signals.ChildAdded
		if signal then
			signal:Fire(self)
		end
	end
end

local function inWorld(self)
	local at = self
	while at do
		if at == M.workspace then
			return true
		end
		at = at._parent
	end
	return false
end
M.inWorld = inWorld

-- Particles of every emitter under `self` end (out of the world or cleared).
local function clearEmitters(self)
	if self._kind == "emitter" and M.clearHook then
		M.clearHook(self)
	end
	for _, child in self._children do
		clearEmitters(child)
	end
end

mt.__newindex = function(self, key, value)
	if string.byte(key, 1) == 95 then
		rawset(self, key, value)
		return
	end
	if key == "Parent" then
		if value == nil and inWorld(self) then
			clearEmitters(self)
		end
		setParent(self, value)
		return
	elseif key == "Name" then
		rawset(self, "_name", tostring(value))
		return
	elseif key == "Position" and (self._info.supers.BasePart or self._info.supers.Attachment) then
		local cf = self._p.CFrame or CFrame.new()
		self._p.CFrame = (cf - cf.Position) + value
		return
	elseif key == "Orientation" and self._info.supers.BasePart then
		self._p.CFrame = CFrame.new((self._p.CFrame or CFrame.new()).Position) * rad(value)
		return
	elseif key == "Orientation" and self._info.supers.Attachment then
		self._p.CFrame = CFrame.new((self._p.CFrame or CFrame.new()).Position) * rad(value)
		return
	elseif key == "WorldPosition" and self._info.supers.Attachment then
		local parent = if self._parent then worldCFrame(self._parent) else CFrame.new()
		self.Position = parent:PointToObjectSpace(value)
		return
	elseif key == "WorldCFrame" and self._info.supers.Attachment then
		local parent = if self._parent then worldCFrame(self._parent) else CFrame.new()
		self._p.CFrame = parent:Inverse() * value
		return
	elseif key == "CFrame" and self._info.supers.BasePart and not self._p.Anchored then
		-- an unanchored welded part keeps its place on the other part
		rawset(self, "_reweld", true)
	end
	local datatype = self._info.props[key]
	if not datatype and EXTRA_DEFAULTS[self._class] == nil and defaultOf(self, key) == nil then
		error(`{key} is not a valid member of {self._class} "{self._name}"`, 2)
	end
	local want = datatype and WANT[datatype]
	if want and baseTypeof(value) ~= want then
		error(`Unable to assign property {key}. {want} expected, got {baseTypeof(value)}`, 2)
	end
	if want == "number" and value ~= value then
		M.log("warn", `{self._class}.{key} set to NaN`)
	end
	self._p[key] = value
end

function Methods:IsA(class)
	return self._info.supers[class] == true
end
function Methods:GetFullName()
	return if self._parent then `{self._parent:GetFullName()}.{self._name}` else self._name
end
function Methods:GetChildren()
	return table.clone(self._children)
end
function Methods:GetDescendants()
	local out = {}
	local function walk(node)
		for _, child in node._children do
			table.insert(out, child)
			walk(child)
		end
	end
	walk(self)
	return out
end
function Methods:FindFirstChild(name, recursive)
	for _, child in self._children do
		if child._name == name then
			return child
		end
	end
	if recursive then
		for _, child in self._children do
			local found = child:FindFirstChild(name, true)
			if found then
				return found
			end
		end
	end
	return nil
end
function Methods:WaitForChild(name)
	return self:FindFirstChild(name) or (rawget(self, "_lazy") and rawget(self, "_lazy")(self, name)) or nil
end
function Methods:FindFirstChildOfClass(class)
	for _, child in self._children do
		if child._class == class then
			return child
		end
	end
	return nil
end
function Methods:FindFirstChildWhichIsA(class, recursive)
	for _, child in if recursive then self:GetDescendants() else self._children do
		if child:IsA(class) then
			return child
		end
	end
	return nil
end
function Methods:FindFirstAncestorOfClass(class)
	local at = self._parent
	while at and at._class ~= class do
		at = at._parent
	end
	return at
end
function Methods:FindFirstAncestorWhichIsA(class)
	local at = self._parent
	while at and not at:IsA(class) do
		at = at._parent
	end
	return at
end
function Methods:IsDescendantOf(other)
	local at = self._parent
	while at do
		if at == other then
			return true
		end
		at = at._parent
	end
	return false
end
function Methods:IsAncestorOf(other)
	return other:IsDescendantOf(self)
end
function Methods:GetAttribute(name)
	return self._attributes[name]
end
function Methods:GetAttributes()
	return table.clone(self._attributes)
end
function Methods:SetAttribute(name, value)
	if self._attributes[name] == value then
		return
	end
	self._attributes[name] = value
	local signal = self._signals["@" .. name]
	if signal then
		signal:Fire()
	end
end
function Methods:GetAttributeChangedSignal(name)
	local signal = self._signals["@" .. name] or newSignal()
	self._signals["@" .. name] = signal
	return signal
end
function Methods:GetPropertyChangedSignal(name)
	local signal = self._signals["." .. name] or newSignal()
	self._signals["." .. name] = signal
	return signal
end
function Methods:Destroy()
	if self._destroyed then
		return
	end
	if inWorld(self) then
		clearEmitters(self)
	end
	if self._signals.Destroying then
		self._signals.Destroying:Fire()
	end
	setParent(self, nil)
	rawset(self, "_destroyed", true)
	for _, child in table.clone(self._children) do
		child:Destroy()
	end
end
Methods.Remove = Methods.Destroy
function Methods:ClearAllChildren()
	for _, child in table.clone(self._children) do
		child:Destroy()
	end
end
function Methods:Clone()
	local copy = newInstance(self._class, self._name)
	for k, v in self._p do
		copy._p[k] = v
	end
	for k, v in self._attributes do
		copy._attributes[k] = v
	end
	for _, child in self._children do
		setParent(child:Clone(), copy)
	end
	return copy
end
function Methods:Emit(count)
	if M.emitHook then
		M.emitHook(self, count or 16)
	end
end
function Methods:Clear()
	if self._kind == "emitter" and M.clearHook then
		M.clearHook(self)
	end
end
local function pivotPart(self)
	return self:FindFirstChild("HumanoidRootPart") or self:FindFirstChildWhichIsA("BasePart", true)
end
function Methods:GetPivot()
	if self._info.supers.BasePart then
		return self.CFrame
	end
	local part = self._p.PrimaryPart or pivotPart(self)
	return if part then part.CFrame else CFrame.new()
end
function Methods:PivotTo(cf)
	if self._info.supers.BasePart then
		self.CFrame = cf
		return
	end
	local from = self:GetPivot():Inverse()
	for _, part in self:GetDescendants() do
		if part._info.supers.BasePart then
			part.CFrame = cf * (from * part.CFrame)
		end
	end
end
function Methods:GetBoundingBox()
	local root = self:FindFirstChild("HumanoidRootPart")
	if root and self:FindFirstChildOfClass("Humanoid") then
		return root.CFrame * CFrame.new(0, -0.35, 0), Vector3.new(2.6, 5.8, 1.6)
	end
	local lo, hi = nil, nil
	for _, part in self:GetDescendants() do
		if part._info.supers.BasePart then
			local p, h = part.CFrame.Position, Vector3.one * (part.Size.Magnitude / 2)
			lo = if lo then lo:Min(p - h) else p - h
			hi = if hi then hi:Max(p + h) else p + h
		end
	end
	if not lo then
		return self:GetPivot(), Vector3.zero
	end
	return CFrame.new((lo + hi) / 2), hi - lo
end
function Methods:GetExtentsSize()
	local _, size = self:GetBoundingBox()
	return size
end
function Methods:ScaleTo() end
function Methods:GetScale()
	return 1
end
function Methods:Play() end
function Methods:Stop() end
function Methods:MoveTo() end
function Methods:GetState()
	return Enum.HumanoidStateType.Running
end

local Instance = {
	new = function(class, parent)
		local i = newInstance(class)
		if parent then
			i.Parent = parent
		end
		return i
	end,
}

-- Services ------------------------------------------------------------------------------------------------------

local game = newInstance("DataModel", "game")
local services = {}
local function service(name, class)
	local s = newInstance(class or name, name)
	services[name] = s
	setParent(s, game)
	return s
end

M.workspace = service("Workspace")
local workspace = M.workspace
local terrain = newInstance("Terrain", "Terrain")
setParent(terrain, workspace)
rawset(terrain, "GetMaterialColor", function()
	return Color3.fromHex("#6F8A4B")
end)
workspace._p.Terrain = terrain
M.camera = newInstance("Camera", "Camera")
setParent(M.camera, workspace)
workspace._p.CurrentCamera = M.camera
rawset(workspace, "GetServerTimeNow", function()
	return M.now
end)
M.ground = newInstance("Part", "Ground") -- the floor (top at y = 0)
M.ground.Size = Vector3.new(400, 2, 400)
M.ground.CFrame = CFrame.new(0, -1, 0)
M.ground.Anchored = true
M.ground.Color = Color3.fromHex("#6F8A4B")
M.ground.Material = Enum.Material.Grass
rawset(M.ground, "_kind", "world")
setParent(M.ground, workspace)
rawset(workspace, "Raycast", function(_, from, direction)
	if direction.Y >= 0 or from.Y < 0 or from.Y + direction.Y > 0 then
		return nil
	end
	local u = -from.Y / direction.Y
	return {
		Position = from + direction * u,
		Normal = Vector3.yAxis,
		Instance = M.ground,
		Material = Enum.Material.Grass,
		Distance = direction.Magnitude * u,
	}
end)

local Players = service("Players")
M.players = Players
M.playerList = {}
rawset(Players, "GetPlayers", function()
	return table.clone(M.playerList)
end)
rawset(Players, "GetPlayerFromCharacter", function(_, model)
	for _, p in M.playerList do
		if p.Character == model then
			return p
		end
	end
	return nil
end)
function M.addPlayer(name, character, isLocal)
	local p = newInstance("Player", name)
	setParent(p, Players)
	p._p.Character = character
	table.insert(M.playerList, p)
	if isLocal then
		Players._p.LocalPlayer = p
		setParent(newInstance("PlayerGui", "PlayerGui"), p)
	end
	return p
end

local RunService = service("RunService")
local renderSteps = {}
rawset(RunService, "BindToRenderStep", function(_, name, priority, fn)
	renderSteps[name] = { priority = priority, fn = fn }
end)
rawset(RunService, "UnbindFromRenderStep", function(_, name)
	renderSteps[name] = nil
end)
rawset(RunService, "IsStudio", function()
	return false
end)
rawset(RunService, "IsClient", function()
	return true
end)
rawset(RunService, "IsServer", function()
	return false
end)
rawset(RunService, "IsRunning", function()
	return true
end)

local UserInputService = service("UserInputService")
UserInputService._p.TouchEnabled = false
UserInputService._p.KeyboardEnabled = true
local Debris = service("Debris")
rawset(Debris, "AddItem", function(_, item, seconds)
	task.delay(seconds or 10, function()
		item:Destroy()
	end)
end)
service("Lighting")
service("SoundService")
service("GuiService")
service("ContentProvider")
service("CollectionService")

-- TweenService --------------------------------------------------------------------------------------------------

local PI = math.pi
local EASE_IN = {
	Linear = function(t)
		return t
	end,
	Sine = function(t)
		return 1 - math.cos(t * PI / 2)
	end,
	Quad = function(t)
		return t ^ 2
	end,
	Cubic = function(t)
		return t ^ 3
	end,
	Quart = function(t)
		return t ^ 4
	end,
	Quint = function(t)
		return t ^ 5
	end,
	Exponential = function(t)
		return if t <= 0 then 0 else 2 ^ (10 * (t - 1))
	end,
	Circular = function(t)
		return 1 - math.sqrt(math.max(0, 1 - t * t))
	end,
	Back = function(t)
		return t * t * (2.70158 * t - 1.70158)
	end,
	Elastic = function(t)
		if t <= 0 or t >= 1 then
			return math.clamp(t, 0, 1)
		end
		return -(2 ^ (10 * (t - 1))) * math.sin((t - 1.075) * 2 * PI / 0.3)
	end,
	Bounce = function(t)
		local u = 1 - t
		local v
		if u < 1 / 2.75 then
			v = 7.5625 * u * u
		elseif u < 2 / 2.75 then
			u -= 1.5 / 2.75
			v = 7.5625 * u * u + 0.75
		elseif u < 2.5 / 2.75 then
			u -= 2.25 / 2.75
			v = 7.5625 * u * u + 0.9375
		else
			u -= 2.625 / 2.75
			v = 7.5625 * u * u + 0.984375
		end
		return 1 - v
	end,
}
local function ease(t, style, direction)
	local f = EASE_IN[style.Name] or EASE_IN.Quad
	if direction == Enum.EasingDirection.In then
		return f(t)
	elseif direction == Enum.EasingDirection.Out then
		return 1 - f(1 - t)
	end
	return if t < 0.5 then f(t * 2) / 2 else 1 - f((1 - t) * 2) / 2
end

local TweenInfo = {
	new = function(seconds, style, direction, repeats, reverses, delay)
		return {
			_type = "TweenInfo",
			Time = seconds or 1,
			EasingStyle = style or Enum.EasingStyle.Quad,
			EasingDirection = direction or Enum.EasingDirection.Out,
			RepeatCount = repeats or 0,
			Reverses = reverses or false,
			DelayTime = delay or 0,
		}
	end,
}

local function mix(a, b, t)
	if type(a) == "number" then
		return a + (b - a) * t
	elseif type(a) == "boolean" then
		return if t >= 1 then b else a
	end
	return a:Lerp(b, t)
end

local playing = {} -- the running tweens in play order
local TweenService = service("TweenService")
rawset(TweenService, "GetValue", function(_, t, style, direction)
	return ease(math.clamp(t, 0, 1), style, direction)
end)
rawset(TweenService, "Create", function(_, instance, info, goals)
	if not isInstance(instance) then
		error("TweenService:Create expects an Instance", 2)
	end
	for key, goal in goals do
		local current = instance[key]
		if current == nil then
			error(`TweenService:Create no property named '{key}' for object '{instance._name}'`, 2)
		elseif baseTypeof(current) ~= baseTypeof(goal) then
			error(`TweenService:Create property named '{key}' cannot be tweened due to type mismatch`, 2)
		elseif baseTypeof(goal) == "NumberSequence" or baseTypeof(goal) == "ColorSequence" then
			error(
				`TweenService:Create property named '{key}' on object '{instance._name}' is not a data type that can be tweened`,
				2
			)
		end
	end
	local tween = {
		_type = "Instance",
		Instance = instance,
		TweenInfo = info,
		Completed = newSignal(),
		PlaybackState = Enum.PlaybackState.Begin,
		elapsed = 0,
	}
	function tween:Play()
		if not tween.from then
			tween.from = {}
			for key in goals do
				tween.from[key] = instance[key]
			end
		end
		if tween.PlaybackState == Enum.PlaybackState.Completed then
			tween.elapsed = 0
		end
		-- a newer tween of the same property takes it over
		for i = #playing, 1, -1 do
			local other = playing[i]
			if other ~= tween and other.Instance == instance then
				for key in goals do
					if other.goals[key] ~= nil then
						other.goals[key] = nil
					end
				end
				if next(other.goals) == nil then
					table.remove(playing, i)
					other.PlaybackState = Enum.PlaybackState.Cancelled
					task.defer(function()
						other.Completed:Fire(Enum.PlaybackState.Cancelled)
					end)
				end
			end
		end
		tween.goals = table.clone(goals)
		tween.PlaybackState = Enum.PlaybackState.Playing
		if not table.find(playing, tween) then
			table.insert(playing, tween)
		end
	end
	function tween:Pause()
		tween.PlaybackState = Enum.PlaybackState.Paused
		local i = table.find(playing, tween)
		if i then
			table.remove(playing, i)
		end
	end
	function tween:Cancel()
		tween:Pause()
		tween.elapsed = 0
		tween.from = nil
		tween.PlaybackState = Enum.PlaybackState.Cancelled
		tween.Completed:Fire(Enum.PlaybackState.Cancelled)
	end
	function tween:Destroy()
		tween:Pause()
	end
	tween.goals = table.clone(goals)
	return tween
end)

local function stepTweens(dt)
	for _, tween in table.clone(playing) do
		if tween.PlaybackState == Enum.PlaybackState.Playing then
			tween.elapsed += dt
			local info = tween.TweenInfo
			local t = tween.elapsed - info.DelayTime
			if t >= 0 then
				local span = math.max(1e-4, info.Time) * (if info.Reverses then 2 else 1)
				local cycles = info.RepeatCount + 1
				local done = info.RepeatCount >= 0 and t >= span * cycles
				local u = if done then (if info.Reverses then 0 else 1) else (t % span) / math.max(1e-4, info.Time)
				if u > 1 then
					u = 2 - u
				end
				local k = ease(u, info.EasingStyle, info.EasingDirection)
				if not tween.Instance._destroyed then
					for key, goal in tween.goals do
						tween.Instance[key] = mix(tween.from[key], goal, k)
					end
				end
				if done then
					local i = table.find(playing, tween)
					if i then
						table.remove(playing, i)
					end
					tween.PlaybackState = Enum.PlaybackState.Completed
					tween.Completed:Fire(Enum.PlaybackState.Completed)
				end
			end
		end
	end
end

-- Random (xoshiro-free: a plain LCG pair, seeded, so a film repeats exactly) ------------------------------------

local seedCount = 0
M.seed = 1
local Random = {}
local RandomMt = {}
RandomMt.__index = RandomMt
function Random.new(seed)
	seedCount += 1
	local s = seed or (M.seed * 7919 + seedCount * 104729)
	return setmetatable({ _type = "Random", s = (math.floor(s) % 2147483646) + 1 }, RandomMt)
end
local function roll(self)
	self.s = (self.s * 48271) % 2147483647
	return self.s / 2147483647
end
function RandomMt:NextNumber(a, b)
	local v = roll(self)
	return if a then a + (b - a) * v else v
end
function RandomMt:NextInteger(a, b)
	if a > b then
		error("Random:NextInteger interval is empty", 2)
	end
	return math.min(b, a + math.floor(roll(self) * (b - a + 1)))
end
function RandomMt:NextUnitVector()
	local z = roll(self) * 2 - 1
	local a = roll(self) * PI * 2
	local r = math.sqrt(1 - z * z)
	return Vector3.new(r * math.cos(a), r * math.sin(a), z)
end
function RandomMt:Clone()
	return setmetatable({ _type = "Random", s = self.s }, RandomMt)
end
function RandomMt:Shuffle(list)
	for i = #list, 2, -1 do
		local j = self:NextInteger(1, i)
		list[i], list[j] = list[j], list[i]
	end
end

local mathMock = table.clone(math)
local shared = Random.new(12345)
mathMock.random = function(a, b)
	if not a then
		return shared:NextNumber()
	elseif not b then
		return shared:NextInteger(1, a)
	end
	return shared:NextInteger(a, b)
end

-- The environment of the game's modules -------------------------------------------------------------------------

game._p.Loaded = nil
rawset(game, "GetService", function(_, name)
	return services[name] or service(name)
end)
rawset(game, "IsLoaded", function()
	return true
end)

local env = {
	game = game,
	workspace = workspace,
	Workspace = workspace,
	Instance = Instance,
	Enum = Enum,
	TweenInfo = TweenInfo,
	Random = Random,
	RaycastParams = {
		new = function()
			return {
				_type = "RaycastParams",
				FilterType = Enum.RaycastFilterType.Exclude,
				FilterDescendantsInstances = {},
			}
		end,
	},
	OverlapParams = {
		new = function()
			return { _type = "OverlapParams" }
		end,
	},
	task = task,
	math = mathMock,
	delay = task.delay,
	spawn = task.spawn,
	wait = task.wait,
	os = {
		clock = function()
			return M.now
		end,
		time = function()
			return math.floor(M.now)
		end,
		date = os.date,
	},
	tick = function()
		return M.now
	end,
	time = function()
		return M.now
	end,
	print = function(...)
		M.log("print", table.concat({ tostring((...)) }, " "))
	end,
	warn = function(...)
		local parts = {}
		for _, v in { ... } do
			table.insert(parts, tostring(v))
		end
		M.log("warn", table.concat(parts, " "))
	end,
	typeof = function(v)
		if type(v) == "table" then
			local m = getmetatable(v)
			if m == mt then
				return "Instance"
			elseif m == Signal then
				return "RBXScriptSignal"
			end
			local t = rawget(v, "_type")
			if type(t) == "string" then
				return t
			end
		end
		return baseTypeof(v)
	end,
}
for _, name in
	{
		"Vector3",
		"Vector2",
		"CFrame",
		"Color3",
		"ColorSequence",
		"ColorSequenceKeypoint",
		"NumberSequence",
		"NumberSequenceKeypoint",
		"NumberRange",
		"UDim",
		"UDim2",
		"Rect",
		"BrickColor",
		"Ray",
		"Region3",
		"Font",
		"PhysicalProperties",
		"Content",
	}
do
	env[name] = (roblox :: any)[name]
end
env.CFrame = CFrame
for name, value in
	{
		assert = assert,
		error = error,
		getmetatable = getmetatable,
		ipairs = ipairs,
		next = next,
		newproxy = newproxy,
		pairs = pairs,
		pcall = pcall,
		rawequal = rawequal,
		rawget = rawget,
		rawlen = rawlen,
		rawset = rawset,
		select = select,
		setmetatable = setmetatable,
		string = string,
		table = table,
		tonumber = tonumber,
		tostring = tostring,
		type = type,
		unpack = unpack,
		utf8 = utf8,
		xpcall = xpcall,
		coroutine = coroutine,
		bit32 = bit32,
		buffer = buffer,
		debug = debug,
		_VERSION = _VERSION,
		vector = vector,
	} :: any
do
	env[name] = value
end
env._G = {}
M.env = env

-- Modules: a tree of ModuleScripts over src/, looked up lazily -------------------------------------------------------

local loaded = {}
M.stubs = {} -- [path from the repo root without .luau] = the module's stand-in

local base -- the repo root on disk
local isDirAt, isFileAt = {}, {} -- read once: Lune's fs yields, which a metamethod may not do
function M.setRoot(root)
	base = root
	local function walk(path)
		isDirAt[path] = true
		for _, name in fs.readDir(base .. "/" .. path) do
			if string.match(name, "%.luau$") then
				isFileAt[path .. "/" .. name] = true
			elseif not string.find(name, ".", 1, true) then
				walk(path .. "/" .. name)
			end
		end
	end
	walk("src/client")
	walk("src/shared")
end

local function node(path, name)
	local isDir = isDirAt[path]
	local file = nil
	if isFileAt[path .. ".luau"] then
		file = path .. ".luau"
	elseif isDir and isFileAt[path .. "/init.luau"] then
		file = path .. "/init.luau"
	end
	if not isDir and not file and not M.stubs[path] then
		return nil
	end
	local self = newInstance(if file or M.stubs[path] then "ModuleScript" else "Folder", name)
	rawset(self, "_path", path)
	rawset(self, "_file", file)
	rawset(self, "_lazy", function(parent, key)
		local child = node(path .. "/" .. key, key)
		if child then
			setParent(child, parent)
		end
		return child
	end)
	return self
end

local function load(script)
	local path = rawget(script, "_path")
	if not path then
		error("require of something that is not a module", 2)
	end
	local known = loaded[path]
	if known then
		return known.value
	end
	local stub = M.stubs[path]
	if stub then
		loaded[path] = { value = stub }
		return stub
	end
	local file = rawget(script, "_file")
	if not file then
		error(`no module at {path}`, 2)
	end
	-- shared data and logic are plain Luau: Lune loads them natively, like the tests
	if string.match(path, "^src/shared/") then
		local source = fs.readFile(base .. "/" .. file)
		if not string.find(source, "game:GetService", 1, true) then
			local value = (require)(ROOT .. path)
			loaded[path] = { value = value }
			return value
		end
	end
	local own = setmetatable({ script = script }, { __index = env })
	own.require = function(target)
		if type(target) == "string" then
			local full = path
			full = string.gsub(full, "/[^/]*$", "")
			local at = full
			for part in string.gmatch(target, "[^/]+") do
				if part == ".." then
					at = string.gsub(at, "/[^/]*$", "")
				elseif part ~= "." then
					at = at .. "/" .. part
				end
			end
			local n = node(at, string.match(at, "[^/]+$"))
			if not n then
				error(`no module at {at}`, 2)
			end
			return load(n)
		end
		return load(target)
	end
	local chunk = luau.load(
		fs.readFile(base .. "/" .. file),
		{ debugName = file, environment = own, injectGlobals = false, codegenEnabled = true }
	)
	local value = chunk()
	loaded[path] = { value = value }
	return value
end

-- Mounts src/client and src/shared where Rojo puts them; M.require("src/client/Vfx/SgKit") loads a client module.
function M.mount()
	local ReplicatedStorage = services.ReplicatedStorage or service("ReplicatedStorage")
	local sharedNode = node("src/shared", "Shared")
	setParent(sharedNode, ReplicatedStorage)
	local client = node("src/client", "Client")
	setParent(client, Players)
	function M.require(path)
		local at = client
		for part in string.gmatch(string.gsub(path, "^src/client/", ""), "[^/]+") do
			at = (at :: any)[part]
		end
		return load(at)
	end
end

-- One frame -----------------------------------------------------------------------------------------------------

-- `animate(dt)` moves the figures between the render steps and Heartbeat, like the game's animation step.
function M.step(dt, animate)
	M.now += dt
	local steps = {}
	for name, s in renderSteps do
		table.insert(steps, { name = name, s = s })
	end
	table.sort(steps, function(a, b)
		return a.s.priority < b.s.priority
	end)
	for _, s in steps do
		resume(coroutine.create(s.s.fn), dt)
	end
	RunService.RenderStepped:Fire(dt)
	RunService.PreRender:Fire(dt)
	stepTweens(dt)
	if animate then
		animate(dt)
	end
	RunService.Stepped:Fire(M.now, dt)
	RunService.Heartbeat:Fire(dt)
	runJobs()
	-- welded parts follow
	for i = #welds, 1, -1 do
		local w = welds[i]
		if w._destroyed then
			table.remove(welds, i)
		else
			local p0, p1 = w.Part0, w.Part1
			if p0 and p1 and not p1._destroyed then
				if w._class == "Weld" then
					p1._p.CFrame = p0.CFrame * (w.C0 or CFrame.new()) * (w.C1 or CFrame.new()):Inverse()
				else
					if not rawget(w, "_offset") or rawget(p1, "_reweld") then
						rawset(w, "_offset", p0.CFrame:Inverse() * p1.CFrame)
						rawset(p1, "_reweld", nil)
					end
					p1._p.CFrame = p0.CFrame * rawget(w, "_offset")
				end
			end
		end
	end
end

function M.pending()
	return #jobs, #playing
end

return M
