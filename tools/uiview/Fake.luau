--!nocheck
-- A small stand-in for Roblox's client engine, enough to run the game's real interface code in Lune: instances with
-- the engine's default properties, signals, a virtual clock, tweens. Layout.luau lays the tree out, paint.mjs draws it.
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local fs = require("@lune/fs")
local luau = require("@lune/luau")

return function(role)
local Fake = { role = role or "client" }
local db = roblox.getReflectionDatabase()
local api = serde.decode("json", fs.readFile("/tmp/api.json"))
Fake.warnings = {}

-- typeof / type -------------------------------------------------------------------------------------------------
local TYPE = setmetatable({}, { __mode = "k" })
local rawtypeof, rawtype = typeof, type
local function ftypeof(v)
	if rawtype(v) == "table" then
		return TYPE[v] or "table"
	end
	return rawtypeof(v)
end
local function ftype(v)
	if rawtype(v) == "table" and TYPE[v] then
		return "userdata"
	end
	return rawtype(v)
end
Fake.typeof, Fake.type = ftypeof, ftype
Fake.TYPE = TYPE

-- Enum (interned, so items work as table keys) --------------------------------------------------------------------
local enumCache = {}
local Enum = setmetatable({}, {
	__index = function(_, name)
		local e = enumCache[name]
		if e then
			return e
		end
		local desc = db:GetEnum(name)
		if not desc then
			error(`{name} is not a valid Enum`, 2)
		end
		local items, list = {}, {}
		local enum
		for itemName, value in desc.Items do
			local item = {}
			TYPE[item] = "EnumItem"
			setmetatable(item, {
				__index = function(_, k)
					if k == "Name" then
						return itemName
					elseif k == "Value" then
						return value
					elseif k == "EnumType" then
						return enum
					elseif k == "IsA" then
						return function(_, n)
							return n == name
						end
					end
					error(`{k} is not a valid member of EnumItem`, 2)
				end,
				__tostring = function()
					return `Enum.{name}.{itemName}`
				end,
			})
			items[itemName] = item
			table.insert(list, item)
		end
		table.sort(list, function(a, b)
			return a.Value < b.Value
		end)
		enum = setmetatable({}, {
			__index = function(_, k)
				if k == "GetEnumItems" then
					return function()
						return table.clone(list)
					end
				elseif k == "FromName" then
					return function(_, n)
						return items[n]
					end
				elseif k == "FromValue" then
					return function(_, n)
						for _, item in list do
							if item.Value == n then
								return item
							end
						end
						return nil
					end
				end
				local item = items[k]
				if not item then
					error(`{k} is not a valid member of Enum.{name}`, 2)
				end
				return item
			end,
			__tostring = function()
				return name
			end,
		})
		TYPE[enum] = "Enum"
		enumCache[name] = enum
		return enum
	end,
})
TYPE[Enum] = "Enums"
Fake.Enum = Enum

-- Datatypes Lune lacks ------------------------------------------------------------------------------------------------
local function record(typeName, fields, methods)
	local obj = fields
	TYPE[obj] = typeName
	return setmetatable(obj, methods and { __index = methods } or nil)
end
local fontCache = {}
local FONT_MT = {
	__index = function(self, k)
		if k == "Bold" then
			return self.Weight.Value >= 600
		end
		return nil
	end,
}
local Font = {}
function Font.new(family, weight, style)
	weight = weight or Enum.FontWeight.Regular
	style = style or Enum.FontStyle.Normal
	local key = `{family}|{weight.Value}|{style.Value}`
	local f = fontCache[key]
	if not f then
		f = setmetatable({ Family = family, Weight = weight, Style = style }, FONT_MT)
		TYPE[f] = "Font"
		fontCache[key] = f
	end
	return f
end
function Font.fromEnum(item)
	local name = item.Name
	local weight = Enum.FontWeight.Regular
	if string.find(name, "Bold") then
		weight = Enum.FontWeight.Bold
	elseif string.find(name, "Medium") then
		weight = Enum.FontWeight.Medium
	end
	local base = string.gsub(string.gsub(name, "Bold", ""), "Medium", "")
	return Font.new(`rbxasset://fonts/families/{base}.json`, weight)
end
Font.fromName = function(name, w, s)
	return Font.new(`rbxasset://fonts/families/{name}.json`, w, s)
end
Font.fromId = Font.fromName
Fake.Font = Font

local TweenInfo = {
	new = function(time, style, dir, rep, reverses, delay)
		return record("TweenInfo", {
			Time = time or 1,
			EasingStyle = style or Enum.EasingStyle.Quad,
			EasingDirection = dir or Enum.EasingDirection.Out,
			RepeatCount = rep or 0,
			Reverses = reverses or false,
			DelayTime = delay or 0,
		})
	end,
}
local Random = {
	new = function(seed)
		local state = (seed or 7) % 2147483647 + 1
		local function nxt()
			state = (state * 48271) % 2147483647
			return state / 2147483647
		end
		local r
		r = record("Random", {}, {
			NextNumber = function(_, a, b)
				return if a then a + nxt() * (b - a) else nxt()
			end,
			NextInteger = function(_, a, b)
				return a + math.floor(nxt() * (b - a + 1))
			end,
			NextUnitVector = function()
				return roblox.Vector3.new(0, 1, 0)
			end,
			Clone = function()
				return r
			end,
			Shuffle = function() end,
		})
		return r
	end,
}
local function params(typeName)
	return {
		new = function()
			return record(typeName, {}, {
				AddToFilter = function() end,
			})
		end,
	}
end

local skew = 0
-- Scheduler on a virtual clock --------------------------------------------------------------------------------------
local now = 1000
local queue, deferred, seq = {}, {}, 0
Fake.errors = {}
function Fake.now()
	return now
end
local function report(co, err)
	local msg = tostring(err) .. "\n" .. debug.traceback(co)
	if #Fake.errors < 400 then
		table.insert(Fake.errors, msg)
	end
end
local spawned = 0
local function resume(co, ...)
	spawned += 1
	if spawned % 200000 == 0 then
		print("SPAWNED", spawned, debug.traceback())
	end
	if coroutine.status(co) ~= "suspended" then
		return
	end
	local ok, err = coroutine.resume(co, ...)
	if not ok then
		report(co, err)
	end
end
local function toThread(f)
	return if rawtype(f) == "thread" then f else coroutine.create(f)
end
local cancelled = setmetatable({}, { __mode = "k" })
local task = {}
function task.spawn(f, ...)
	local co = toThread(f)
	resume(co, ...)
	return co
end
function task.defer(f, ...)
	local co = toThread(f)
	table.insert(deferred, { co = co, args = table.pack(...) })
	return co
end
function task.delay(t, f, ...)
	local co = toThread(f)
	seq += 1
	table.insert(queue, { at = now + (t or 0), seq = seq, co = co, args = table.pack(...) })
	return co
end
function task.wait(t)
	local co = coroutine.running()
	seq += 1
	local start = now
	table.insert(queue, { at = now + math.max(t or 0, 1 / 60), seq = seq, co = co, args = { n = 0 }, wait = true })
	coroutine.yield()
	return now - start
end
function task.cancel(co)
	cancelled[co] = true
	pcall(coroutine.close, co)
end
function task.synchronize() end
function task.desynchronize() end
Fake.task = task

local function flushDeferred()
	local guard = 0
	while #deferred > 0 do
		guard += 1
		if guard > 200 then
			table.insert(Fake.errors, "deferred loop")
			table.clear(deferred)
			return
		end
		local batch = deferred
		deferred = {}
		for _, e in batch do
			if not cancelled[e.co] then
				resume(e.co, table.unpack(e.args, 1, e.args.n))
			end
		end
	end
end
Fake.flush = flushDeferred
Fake.onStep = {} -- run before the render step of every frame (layout)

-- Signals ---------------------------------------------------------------------------------------------------------------
local Signal = {}
Signal.__index = Signal
local CONN = {
	__index = {
		Disconnect = function(self)
			self.Connected = false
			local list = rawget(self, "_list")
			local i = table.find(list, self)
			if i then
				table.remove(list, i)
			end
		end,
	},
}
local function newSignal()
	local s = setmetatable({ _c = {} }, Signal)
	TYPE[s] = "RBXScriptSignal"
	return s
end
function Signal:Connect(fn)
	local c = setmetatable({ Connected = true, _list = self._c, fn = fn }, CONN)
	TYPE[c] = "RBXScriptConnection"
	table.insert(self._c, c)
	return c
end
Signal.ConnectParallel = Signal.Connect
function Signal:Once(fn)
	local c
	c = self:Connect(function(...)
		c:Disconnect()
		fn(...)
	end)
	return c
end
function Signal:Wait()
	local co = coroutine.running()
	self:Once(function(...)
		task.spawn(co, ...)
	end)
	return coroutine.yield()
end
local function fire(s, ...)
	if #s._c == 0 then
		return
	end
	for _, c in table.clone(s._c) do
		if c.Connected then
			task.spawn(c.fn, ...)
		end
	end
end
Fake.newSignal, Fake.fire = newSignal, fire

-- Instances --------------------------------------------------------------------------------------------------------------
local classInfo = {}
local function info(class)
	local c = classInfo[class]
	if c then
		return c
	end
	local a = api[class]
	if not a then
		error(`unknown class {class}`)
	end
	c = { name = class, props = {}, methods = {}, events = {}, defaults = {}, is = { [class] = true } }
	local sup = a.super
	if sup and api[sup] then
		local p = info(sup)
		for k, v in p.props do
			c.props[k] = v
		end
		for k in p.methods do
			c.methods[k] = true
		end
		for k in p.events do
			c.events[k] = true
		end
		for k in p.is do
			c.is[k] = true
		end
		for k, v in p.defaults do
			c.defaults[k] = v
		end
	end
	for k, v in a.props do
		c.props[k] = v
	end
	for _, k in a.methods do
		c.methods[k] = true
	end
	for _, k in a.events do
		c.events[k] = true
	end
	local desc = db:GetClass(class)
	if desc then
		for k, v in desc.DefaultProperties do
			if rawtypeof(v) == "EnumItem" then
				local en, it = string.match(tostring(v), "Enum%.(%w+)%.(%w+)")
				v = Enum[en][it]
			elseif rawtypeof(v) == "Font" then
				v = Font.new(v.Family)
			end
			c.defaults[k] = v
		end
	end
	if c.is.UIGridStyleLayout then -- set by an abstract class, so the database does not know them
		c.defaults.FillDirection = if class == "UIListLayout" then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
		c.defaults.HorizontalAlignment = Enum.HorizontalAlignment.Left
		c.defaults.VerticalAlignment = Enum.VerticalAlignment.Top
		c.defaults.SortOrder = Enum.SortOrder.Name
	end
	classInfo[class] = c
	return c
end
Fake.info = info
local VEC0 = roblox.Vector2.new(0, 0)
local TYPE_DEFAULT = {
	number = 0,
	boolean = false,
	string = "",
	Vector2 = VEC0,
	Vector3 = roblox.Vector3.new(0, 0, 0),
	CFrame = roblox.CFrame.new(),
	Color3 = roblox.Color3.new(),
	UDim2 = roblox.UDim2.new(),
	Content = "",
	ContentId = "",
	Rect = roblox.Rect.new(0, 0, 0, 0),
}
local METHODS = {}
local INST = {}
local dirty = { v = 1 }
Fake.dirty = dirty
local GUI_PROP_IGNORE = { AbsoluteSize = true, AbsolutePosition = true }

local function changed(self, prop)
	local s = rawget(self, "_psig")
	if s and s[prop] then
		fire(s[prop], self[prop])
	end
	local e = rawget(self, "_events")
	if e and e.Changed then
		fire(e.Changed, prop)
	end
end
Fake.changed = changed

local function event(self, name)
	local e = rawget(self, "_events")
	if not e then
		e = {}
		rawset(self, "_events", e)
	end
	local s = e[name]
	if not s then
		s = newSignal()
		e[name] = s
	end
	return s
end
Fake.event = event

INST.__index = function(self, k)
	local props = rawget(self, "_props")
	local v = props[k]
	if v ~= nil then
		return v
	end
	if k == "Parent" then
		return rawget(self, "_parent")
	elseif k == "ClassName" then
		return rawget(self, "_info").name
	elseif k == "Name" then
		return rawget(self, "_info").name
	end
	local m = METHODS[k]
	local inf = rawget(self, "_info")
	if m and (inf.methods[k] or inf.is.DataModel) then
		return m
	end
	local own = rawget(self, "_methods")
	if own and own[k] then
		return own[k]
	end
	if inf.events[k] then
		return event(self, k)
	end
	local pt = inf.props[k]
	if pt then
		local d = inf.defaults[k]
		if d ~= nil then
			return d
		end
		d = TYPE_DEFAULT[pt]
		if d ~= nil then
			return d
		end
		local en = string.match(pt, "^Enum(%w+)$")
		if en then
			local ok, first = pcall(function()
				return Enum[en]:GetEnumItems()[1]
			end)
			return ok and first or nil
		end
		return nil
	end
	for _, c in rawget(self, "_children") do
		if c.Name == k then
			return c
		end
	end
	if inf.methods[k] then
		return function() end
	end
	error(`{k} is not a valid member of {inf.name} "{METHODS.GetFullName(self)}"`, 2)
end

local function setParent(self, parent)
	local old = rawget(self, "_parent")
	if old == parent then
		return
	end
	if rawget(self, "_dead") and parent then
		error("The Parent property of " .. self.Name .. " is locked", 3)
	end
	if old then
		local kids = rawget(old, "_children")
		table.remove(kids, table.find(kids, self))
	end
	rawset(self, "_parent", parent)
	dirty.v += 1
	if parent then
		table.insert(rawget(parent, "_children"), self)
	end
	changed(self, "Parent")
	local e = rawget(self, "_events")
	if e and e.AncestryChanged then
		fire(e.AncestryChanged, self, parent)
	end
	if old then
		local oe = rawget(old, "_events")
		if oe and oe.ChildRemoved then
			fire(oe.ChildRemoved, self)
		end
	end
	local p = parent
	if p then
		local pe = rawget(p, "_events")
		if pe and pe.ChildAdded then
			fire(pe.ChildAdded, self)
		end
		while p do
			local de = rawget(p, "_events")
			if de and de.DescendantAdded then
				fire(de.DescendantAdded, self)
				for _, d in METHODS.GetDescendants(self) do
					fire(de.DescendantAdded, d)
				end
			end
			p = rawget(p, "_parent")
		end
	end
end

-- a frame that writes far too much is a loop: say where (once)
local writes, LIMIT = 0, 1500000
local function watch()
	writes += 1
	if writes == LIMIT then
		print("LOOP?", debug.traceback())
	end
end
INST.__newindex = function(self, k, v)
	watch()
	if k == "Parent" then
		setParent(self, v)
		return
	end
	local inf = rawget(self, "_info")
	if not inf.props[k] and k ~= "Name" then
		if string.sub(k, 1, 2) == "On" then
			rawget(self, "_props")[k] = v
			return
		end
		error(`{k} is not a valid member of {inf.name} "{self.Name}"`, 2)
	end
	local want = inf.props[k]
	if want == "number" and rawtype(v) ~= "number" or want == "UDim2" and rawtypeof(v) ~= "UDim2" then
		if v == nil or want == "UDim2" then
			error(`Unable to assign property {k}. {want} expected, got {ftypeof(v)}`, 2)
		end
	elseif want == "string" then
		if rawtype(v) == "number" then
			v = tostring(v)
		elseif rawtype(v) ~= "string" then
			error(`Unable to assign property {k}. string expected, got {ftypeof(v)}`, 2)
		end
	elseif want == "Color3" and rawtypeof(v) ~= "Color3" then
		error(`Unable to assign property {k}. Color3 expected, got {ftypeof(v)}`, 2)
	end
	if k == "Font" and ftypeof(v) == "EnumItem" then
		rawget(self, "_props").FontFace = Font.fromEnum(v)
	end
	local props = rawget(self, "_props")
	local old = props[k]
	if old == nil then
		old = self[k]
	end
	props[k] = v
	if old ~= v then
		dirty.v += 1
		changed(self, k)
	end
end
INST.__tostring = function(self)
	return self.Name
end

function Fake.new(class, parent)
	local self = { _props = {}, _children = {}, _info = info(class) }
	TYPE[self] = "Instance"
	setmetatable(self, INST)
	if parent then
		self.Parent = parent
	end
	return self
end

function METHODS.IsA(self, c)
	return rawget(self, "_info").is[c] == true
end
function METHODS.GetChildren(self)
	return table.clone(rawget(self, "_children"))
end
function METHODS.GetDescendants(self)
	local out = {}
	local function walk(i)
		for _, c in rawget(i, "_children") do
			table.insert(out, c)
			walk(c)
		end
	end
	walk(self)
	return out
end
function METHODS.FindFirstChild(self, name, recursive)
	for _, c in rawget(self, "_children") do
		if c.Name == name then
			return c
		end
	end
	if recursive then
		for _, c in METHODS.GetDescendants(self) do
			if c.Name == name then
				return c
			end
		end
	end
	return nil
end
function METHODS.WaitForChild(self, name, timeout)
	local c = METHODS.FindFirstChild(self, name)
	local waited = 0
	while not c do
		if waited > (timeout or 1e9) then
			return nil
		end
		waited += task.wait(0.2)
		c = METHODS.FindFirstChild(self, name)
	end
	return c
end
function METHODS.FindFirstChildOfClass(self, class)
	for _, c in rawget(self, "_children") do
		if c.ClassName == class then
			return c
		end
	end
	return nil
end
function METHODS.FindFirstChildWhichIsA(self, class, rec)
	for _, c in if rec then METHODS.GetDescendants(self) else rawget(self, "_children") do
		if METHODS.IsA(c, class) then
			return c
		end
	end
	return nil
end
function METHODS.FindFirstAncestor(self, name)
	local p = self.Parent
	while p and p.Name ~= name do
		p = p.Parent
	end
	return p
end
function METHODS.FindFirstAncestorOfClass(self, class)
	local p = self.Parent
	while p and p.ClassName ~= class do
		p = p.Parent
	end
	return p
end
function METHODS.FindFirstAncestorWhichIsA(self, class)
	local p = self.Parent
	while p and not METHODS.IsA(p, class) do
		p = p.Parent
	end
	return p
end
METHODS.FindFirstDescendant = function(self, n)
	return METHODS.FindFirstChild(self, n, true)
end
function METHODS.IsDescendantOf(self, other)
	local p = self.Parent
	while p do
		if p == other then
			return true
		end
		p = p.Parent
	end
	return other == nil
end
function METHODS.IsAncestorOf(self, other)
	return METHODS.IsDescendantOf(other, self)
end
function METHODS.GetFullName(self)
	local parts = { rawget(self, "_props").Name or rawget(self, "_info").name }
	local p = rawget(self, "_parent")
	while p do
		table.insert(parts, 1, p.Name)
		p = rawget(p, "_parent")
	end
	return table.concat(parts, ".")
end
function METHODS.Destroy(self)
	if rawget(self, "_dead") then
		return
	end
	local e = rawget(self, "_events")
	if e and e.Destroying then
		fire(e.Destroying)
	end
	setParent(self, nil)
	rawset(self, "_dead", true)
	for _, c in table.clone(rawget(self, "_children")) do
		METHODS.Destroy(c)
	end
	if e then
		for _, s in e do
			table.clear(s._c)
		end
	end
	rawset(self, "_psig", nil)
end
METHODS.Remove = METHODS.Destroy
function METHODS.ClearAllChildren(self)
	for _, c in METHODS.GetChildren(self) do
		METHODS.Destroy(c)
	end
end
function METHODS.Clone(self)
	local c = Fake.new(self.ClassName)
	for k, v in rawget(self, "_props") do
		rawget(c, "_props")[k] = v
	end
	rawset(c, "_attrs", rawget(self, "_attrs") and table.clone(rawget(self, "_attrs")))
	for _, kid in rawget(self, "_children") do
		METHODS.Clone(kid).Parent = c
	end
	return c
end
function METHODS.GetPropertyChangedSignal(self, prop)
	local s = rawget(self, "_psig")
	if not s then
		s = {}
		rawset(self, "_psig", s)
	end
	if not s[prop] then
		s[prop] = newSignal()
	end
	return s[prop]
end
function METHODS.GetAttribute(self, k)
	local a = rawget(self, "_attrs")
	return a and a[k]
end
function METHODS.GetAttributes(self)
	return table.clone(rawget(self, "_attrs") or {})
end
function METHODS.SetAttribute(self, k, v)
	local a = rawget(self, "_attrs")
	if not a then
		a = {}
		rawset(self, "_attrs", a)
	end
	if a[k] == v then
		return
	end
	a[k] = v
	local s = rawget(self, "_asig")
	if s and s[k] then
		fire(s[k])
	end
	local e = rawget(self, "_events")
	if e and e.AttributeChanged then
		fire(e.AttributeChanged, k)
	end
end
function METHODS.GetAttributeChangedSignal(self, k)
	local s = rawget(self, "_asig")
	if not s then
		s = {}
		rawset(self, "_asig", s)
	end
	if not s[k] then
		s[k] = newSignal()
	end
	return s[k]
end
local tags = {}
function METHODS.AddTag(self, t)
	tags[t] = tags[t] or {}
	table.insert(tags[t], self)
end
function METHODS.HasTag(self, t)
	return tags[t] ~= nil and table.find(tags[t], self) ~= nil
end
function METHODS.RemoveTag(self, t)
	local i = tags[t] and table.find(tags[t], self)
	if i then
		table.remove(tags[t], i)
	end
end
function METHODS.GetTags(self)
	return {}
end
function METHODS.GetPivot(self)
	return rawget(self, "_pivot") or roblox.CFrame.new()
end
function METHODS.PivotTo(self, cf)
	rawset(self, "_pivot", cf)
end
function METHODS.GetBoundingBox(self)
	return METHODS.GetPivot(self), roblox.Vector3.new(4, 5, 4)
end
function METHODS.GetExtentsSize()
	return roblox.Vector3.new(4, 5, 4)
end
function METHODS.IsLoaded()
	return true
end
function METHODS.GetScale()
	return 1
end

-- Services ---------------------------------------------------------------------------------------------------------------
local game = Fake.new("DataModel")
Fake.game = game
rawget(game, "_props").Name = "Game"
local services = {}
local renderSteps = {}
local SERVICE = {}
function METHODS.GetService(_, name)
	local s = services[name]
	if not s then
		s = Fake.new(name)
		rawget(s, "_props").Name = name
		rawset(s, "_methods", SERVICE[name])
		services[name] = s
		s.Parent = game
	end
	return s
end
METHODS.FindService = METHODS.GetService
rawset(game, "_methods", { GetService = METHODS.GetService, BindToClose = function() end })

SERVICE.RunService = {
	IsClient = function()
		return Fake.role == "client"
	end,
	IsServer = function()
		return Fake.role == "server"
	end,
	IsStudio = function()
		return true
	end,
	IsRunning = function()
		return true
	end,
	IsRunMode = function()
		return false
	end,
	BindToRenderStep = function(_, id, prio, fn)
		renderSteps[id] = { prio = prio, fn = fn }
	end,
	UnbindFromRenderStep = function(_, id)
		renderSteps[id] = nil
	end,
}
local guid = 0
SERVICE.HttpService = {
	GenerateGUID = function(_, wrap)
		guid += 1
		local g = string.format("%08X-0000-4000-8000-000000000000", guid)
		return if wrap == false then g else `\{{g}\}`
	end,
	JSONEncode = function(_, t)
		return serde.encode("json", t)
	end,
	JSONDecode = function(_, s)
		return serde.decode("json", s)
	end,
}
SERVICE.CollectionService = {
	GetTagged = function(_, t)
		return table.clone(tags[t] or {})
	end,
	GetInstanceAddedSignal = function()
		return newSignal()
	end,
	GetInstanceRemovedSignal = function()
		return newSignal()
	end,
	HasTag = function(_, i, t)
		return METHODS.HasTag(i, t)
	end,
	AddTag = function(_, i, t)
		METHODS.AddTag(i, t)
	end,
	RemoveTag = function(_, i, t)
		METHODS.RemoveTag(i, t)
	end,
}
SERVICE.ContentProvider = {
	PreloadAsync = function(_, list, cb)
		for _, item in list do
			if cb and ftypeof(item) == "Instance" then
				local ok, id = pcall(function()
					return item.Image
				end)
				cb(ok and id or "", Enum.AssetFetchStatus.Success)
			end
		end
	end,
	GetAssetFetchStatus = function()
		return Enum.AssetFetchStatus.Success
	end,
	GetAssetFetchStatusChangedSignal = function()
		return newSignal()
	end,
}
SERVICE.UserInputService = {
	GetMouseLocation = function()
		return VEC0
	end,
	IsKeyDown = function()
		return false
	end,
	IsMouseButtonPressed = function()
		return false
	end,
	GetKeysPressed = function()
		return {}
	end,
	GetLastInputType = function()
		return Enum.UserInputType.MouseMovement
	end,
	GetStringForKeyCode = function(_, k)
		return k.Name
	end,
	GetGamepadConnected = function()
		return false
	end,
	GetConnectedGamepads = function()
		return {}
	end,
	GetImageForKeyCode = function()
		return ""
	end,
	GetFocusedTextBox = function()
		return nil
	end,
}
SERVICE.LocalizationService = {
	GetTranslatorForPlayerAsync = function()
		return nil
	end,
	GetCountryRegionForPlayerAsync = function()
		return "PL"
	end,
}
SERVICE.Players = {
	GetPlayers = function(self)
		return METHODS.GetChildren(self)
	end,
	GetPlayerFromCharacter = function(self, c)
		return if c == self.LocalPlayer.Character then self.LocalPlayer else nil
	end,
	GetPlayerByUserId = function(self, id)
		for _, p in METHODS.GetChildren(self) do
			if p.UserId == id then
				return p
			end
		end
		return nil
	end,
	GetUserThumbnailAsync = function()
		return "", true
	end,
	GetNameFromUserIdAsync = function(_, id)
		return `Gracz{id}`
	end,
}
SERVICE.MarketplaceService = {
	GetProductInfo = function()
		return { PriceInRobux = 99, Name = "x" }
	end,
	GetProductInfoAsync = function()
		return { PriceInRobux = 99, Name = "x" }
	end,
	UserOwnsGamePassAsync = function()
		return false
	end,
}
SERVICE.Workspace = {
	Raycast = function()
		return nil
	end,
	GetServerTimeNow = function()
		return Fake.epoch()
	end,
	GetPartBoundsInBox = function()
		return {}
	end,
	GetPartBoundsInRadius = function()
		return {}
	end,
	Spherecast = function()
		return nil
	end,
	Blockcast = function()
		return nil
	end,
	GetPartsInPart = function()
		return {}
	end,
}
local sinceStart = 0
function Fake.epoch()
	return 1798380000 + (now - 1000)
end

-- Tweens: jump along a linear ramp (the views are stills taken after the motion)
SERVICE.TweenService = {
	GetValue = function(_, a, style, dir)
		a = math.clamp(a, 0, 1)
		if style == Enum.EasingStyle.Linear then
			return a
		end
		return if dir == Enum.EasingDirection.In then a * a else 1 - (1 - a) * (1 - a)
	end,
	Create = function(_, inst, ti, goal)
		local t = Fake.new("Tween")
		rawset(t, "_methods", {
			Play = function(self)
				local delay = ti.DelayTime + ti.Time
				if ti.RepeatCount ~= 0 then
					return
				end
				task.delay(delay, function()
					if rawget(self, "_stop") then
						return
					end
					for k, v in goal do
						if not rawget(inst, "_dead") then
							inst[k] = v
						end
					end
					fire(event(self, "Completed"), Enum.PlaybackState.Completed)
				end)
			end,
			Cancel = function(self)
				rawset(self, "_stop", true)
			end,
			Pause = function(self)
				rawset(self, "_stop", true)
			end,
		})
		return t
	end,
}
for _, m in { "Play", "Cancel", "Pause" } do
	info("Tween").methods[m] = nil
end

-- One frame
function Fake.step(dt)
	dt = dt or 1 / 60
	now += dt
	writes = 0
	flushDeferred()
	local due = {}
	for i = #queue, 1, -1 do
		if queue[i].at <= now then
			table.insert(due, table.remove(queue, i))
		end
	end
	table.sort(due, function(a, b)
		return if a.at == b.at then a.seq < b.seq else a.at < b.at
	end)
	for _, e in due do
		if not cancelled[e.co] then
			resume(e.co, table.unpack(e.args, 1, e.args.n))
		end
	end
	flushDeferred()
	for _, fn in Fake.onStep do
		fn()
	end
	flushDeferred()
	local rs = METHODS.GetService(game, "RunService")
	local steps = {}
	for _, s in renderSteps do
		table.insert(steps, s)
	end
	table.sort(steps, function(a, b)
		return a.prio < b.prio
	end)
	for _, s in steps do
		task.spawn(s.fn, dt)
	end
	for _, n in { "PreRender", "RenderStepped", "PreAnimation", "PreSimulation", "Stepped", "PostSimulation", "Heartbeat" } do
		local e = rawget(rs, "_events")
		if e and e[n] then
			if n == "Stepped" then
				fire(e[n], now, dt)
			else
				fire(e[n], dt)
			end
		end
	end
	flushDeferred()
end

-- Modules -------------------------------------------------------------------------------------------------------------------
local moduleSource = setmetatable({}, { __mode = "k" })
local moduleCache = {}
local fileText = {} -- read while mounting: Lune's fs yields, which the virtual threads must not
local env
Fake.preload = {} -- file path -> replacement value
Fake.moduleErrors = {}

local function resolveString(from, path)
	local parts = string.split(path, "/")
	local at
	if parts[1] == "@self" then
		at = from
	elseif parts[1] == "." then
		at = from.Parent
	elseif parts[1] == ".." then
		at = from.Parent.Parent
	else
		error(`cannot require "{path}"`)
	end
	for i = 2, #parts do
		if parts[i] == ".." then
			at = at.Parent
		else
			local nextAt = METHODS.FindFirstChild(at, parts[i])
			if not nextAt then
				error(`require "{path}" from {METHODS.GetFullName(from)}: no {parts[i]}`)
			end
			at = nextAt
		end
	end
	return at
end

local function makeRequire(from)
	return function(target)
		if rawtype(target) == "string" then
			target = resolveString(from, target)
		end
		local cached = moduleCache[target]
		if cached then
			if cached.err then
				error(cached.err, 0)
			end
			if cached.loading then
				error("cyclic require " .. METHODS.GetFullName(target), 0)
			end
			return cached.value
		end
		local file = moduleSource[target]
		if not file then
			error("not a module: " .. tostring(target and METHODS.GetFullName(target)), 2)
		end
		cached = { loading = true }
		moduleCache[target] = cached
		if Fake.preload[file] ~= nil then
			cached.value = Fake.preload[file]
			cached.loading = nil
			return cached.value
		end
		local e = setmetatable({ script = target, require = makeRequire(target) }, { __index = env })
		local fn = luau.load(fileText[file], { debugName = file, environment = e, codegenEnabled = false, injectGlobals = false })
		local ok, value = pcall(fn)
		cached.loading = nil
		if not ok then
			cached.err = value
			error(value, 0)
		end
		cached.value = value
		return value
	end
end
Fake.makeRequire = makeRequire

local function isInit(dir)
	for _, n in { "init.luau", "init.lua", "init.client.luau", "init.server.luau" } do
		if fs.isFile(`{dir}/{n}`) then
			return n
		end
	end
	return nil
end
local function classOf(file)
	if string.find(file, "%.client%.luau$") then
		return "LocalScript"
	elseif string.find(file, "%.server%.luau$") then
		return "Script"
	end
	return "ModuleScript"
end
function Fake.mount(path, name, parent)
	local inst
	local project = `{path}/default.project.json`
	if fs.isDir(path) and fs.isFile(project) then
		local tree = serde.decode("json", fs.readFile(project)).tree
		return Fake.mount(`{path}/{tree["$path"]}`, name, parent)
	end
	if fs.isDir(path) then
		local init = isInit(path)
		if init then
			inst = Fake.new(classOf(init))
			moduleSource[inst] = `{path}/{init}`
			fileText[`{path}/{init}`] = fs.readFile(`{path}/{init}`)
		else
			inst = Fake.new("Folder")
		end
		inst.Name = name
		local list = fs.readDir(path)
		table.sort(list)
		for _, f in list do
			local full = `{path}/{f}`
			if fs.isDir(full) then
				Fake.mount(full, f, inst)
			elseif string.find(f, "%.luau?$") and not string.find(f, "^init%.") then
				Fake.mount(full, (string.gsub(string.gsub(string.gsub(f, "%.luau?$", ""), "%.client$", ""), "%.server$", "")), inst)
			end
		end
	elseif fs.isFile(path) then
		inst = Fake.new(classOf(path))
		moduleSource[inst] = path
		fileText[path] = fs.readFile(path)
		inst.Name = name
	else
		inst = Fake.new("Folder")
		inst.Name = name
	end
	inst.Parent = parent
	return inst
end

local fos = setmetatable({
	clock = function()
		skew += 1e-6 -- a loop that waits for the clock must end
		return now + skew
	end,
	time = function(t)
		return if t then os.time(t) else math.floor(Fake.epoch())
	end,
	date = function(f, t)
		return os.date(f, t or math.floor(Fake.epoch()))
	end,
}, { __index = os })
local dbg = setmetatable({
	profilebegin = function() end,
	profileend = function() end,
	setmemorycategory = function() end,
	resetmemorycategory = function() end,
}, { __index = debug })

local function warnf(...)
	local parts = {}
	for i = 1, select("#", ...) do
		table.insert(parts, tostring((select(i, ...))))
	end
	table.insert(Fake.warnings, table.concat(parts, " "))
end

env = {
	game = game,
	workspace = nil,
	Enum = Enum,
	Font = Font,
	TweenInfo = TweenInfo,
	Random = Random,
	RaycastParams = params("RaycastParams"),
	OverlapParams = params("OverlapParams"),
	CatalogSearchParams = params("CatalogSearchParams"),
	PathWaypoint = params("PathWaypoint"),
	Instance = {
		new = function(class, parent)
			return Fake.new(class, parent)
		end,
		fromExisting = function(i)
			return METHODS.Clone(i)
		end,
	},
	typeof = ftypeof,
	type = ftype,
	task = task,
	os = fos,
	debug = dbg,
	warn = warnf,
	print = warnf,
	tick = function()
		skew += 1e-6 -- a loop that waits for the clock must end
		return now + skew
	end,
	time = function()
		return now
	end,
	elapsedTime = function()
		return now
	end,
	shared = {},
	_G = {},
	DateTime = {
		now = function()
			return record("DateTime", { UnixTimestamp = math.floor(Fake.epoch()), UnixTimestampMillis = math.floor(Fake.epoch() * 1000) }, {
				ToUniversalTime = function()
					return os.date("!*t", math.floor(Fake.epoch()))
				end,
			})
		end,
	},
}
for _, n in { "Axes", "BrickColor", "CFrame", "Color3", "ColorSequence", "ColorSequenceKeypoint", "Faces", "NumberRange", "NumberSequence", "NumberSequenceKeypoint", "PhysicalProperties", "Ray", "Rect", "Region3", "UDim", "UDim2", "Vector2", "Vector3", "Vector3int16", "Vector2int16", "Content" } do
	env[n] = roblox[n]
end
env.vector = vector
for k, v in {
	string = string, table = table, math = math, bit32 = bit32, buffer = buffer, utf8 = utf8, coroutine = coroutine,
	pcall = pcall, xpcall = xpcall, error = error, assert = assert, pairs = pairs, ipairs = ipairs, next = next,
	select = select, tostring = tostring, tonumber = tonumber, rawget = rawget, rawset = rawset, rawequal = rawequal,
	rawlen = rawlen, setmetatable = setmetatable, getmetatable = getmetatable, unpack = table.unpack, newproxy = newproxy,
	gcinfo = function()
		return 1000
	end,
} do
	env[k] = v
end
env.workspace = METHODS.GetService(game, "Workspace")
Fake.env = env

return Fake
end
