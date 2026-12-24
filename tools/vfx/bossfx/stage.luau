--!nonstrict
-- A stage without Studio for client/Vfx/BossFx (bossy.efekty): loads the GAME'S OWN effect modules (BossFx, SgKit, LmKit,
-- Library, Pool, Clock, GroundTelegraph) in Lune on Lune's Roblox instances, runs them frame by frame on a virtual clock
-- and says what is live (tests/bossfx.spec: budget and clean-up) and what a camera would see (dump.luau -> render.py).
-- Approximated here: how the engine flies particles (spread, drag, acceleration), and nothing of its light or bloom.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")

local Vector3, Color3 = roblox.Vector3, roblox.Color3
-- Lune's CFrame.lookAt turns the wrong way in Z (it looks along the mirrored direction): the engine's own rule here.
local CFrame: any = setmetatable({
	lookAt = function(from: any, to: any, up: any?): any
		local look = (to - from).Unit
		local right = look:Cross(up or roblox.Vector3.yAxis)
		if right.Magnitude < 1e-4 then
			right = look:Cross(roblox.Vector3.xAxis)
		end
		right = right.Unit
		return roblox.CFrame.fromMatrix(from, right, right:Cross(look), -look)
	end,
}, { __index = roblox.CFrame })
local SRC = "../../../src/"
local DISK = "src/"
local DT = 1 / 60

local Stage = {}

-- (Lune has no Random)
local Random = {
	new = function(seed: number?)
		local x = (seed or 11) % 2147483647
		local r = {}
		function r.NextNumber(_, a: number?, b: number?)
			x = x * 16807 % 2147483647
			local u = x / 2147483647
			return if a and b then a + (b - a) * u else u
		end
		function r.NextInteger(self, a: number, b: number)
			return a + math.min(b - a, math.floor(self:NextNumber() * (b - a + 1)))
		end
		return r
	end,
}

-- one stage at a time: the engine's methods are implemented once for all instances
local cur: any = nil

local KEY_BY_ID: { [string]: string } = {}
for _, key in VfxTextures.ORDER do
	local id = VfxTextures.idOf(key)
	if id and not KEY_BY_ID[id] then
		KEY_BY_ID[id] = key
	end
end

-- `env` (-1 to 1, a particle's own): its place in the keypoints' envelopes (the engine draws one for every keypoint).
local function seqNumber(seq: any, u: number, env: number?): number
	local keys = seq.Keypoints
	local e = env or 0
	local function at(k: any): number
		return k.Value + k.Envelope * e
	end
	for i = 2, #keys do
		if u <= keys[i].Time then
			local a, b = keys[i - 1], keys[i]
			local k = if b.Time > a.Time then (u - a.Time) / (b.Time - a.Time) else 1
			return at(a) + (at(b) - at(a)) * k
		end
	end
	return at(keys[#keys])
end

local function seqColor(seq: any, u: number): any
	local keys = seq.Keypoints
	for i = 2, #keys do
		if u <= keys[i].Time then
			local a, b = keys[i - 1], keys[i]
			local k = if b.Time > a.Time then (u - a.Time) / (b.Time - a.Time) else 1
			return a.Value:Lerp(b.Value, k)
		end
	end
	return keys[#keys].Value
end

local NORMALS = {
	Top = CFrame.Angles(math.pi / 2, 0, 0), -- turns -Z onto the emission direction
	Bottom = CFrame.Angles(-math.pi / 2, 0, 0),
	Front = CFrame.identity,
	Back = CFrame.Angles(0, math.pi, 0),
	Right = CFrame.Angles(0, -math.pi / 2, 0),
	Left = CFrame.Angles(0, math.pi / 2, 0),
}

local function emit(e: any, n: number)
	local s = cur
	local holder = e.Parent
	local cf, size = holder.CFrame, holder.Size
	-- what the particles look like is read when they are born, except the sequences (the game reads them live; a pooled
	-- emitter is only dressed again after its last particle has gone)
	local look = {
		key = KEY_BY_ID[e.Texture] or "glow",
		color = e.Color,
		size = e.Size,
		alpha = e.Transparency,
		emission = e.LightEmission,
		brightness = e.Brightness,
		parallel = e.Orientation.Name == "VelocityParallel",
		accel = e.Acceleration,
		drag = e.Drag,
		loop = e.FlipbookMode.Name == "Loop",
	}
	local r = s.rng
	for _ = 1, n do
		local p = cf
			* Vector3.new(
				r:NextNumber(-0.5, 0.5) * size.X,
				r:NextNumber(-0.5, 0.5) * size.Y,
				r:NextNumber(-0.5, 0.5) * size.Z
			)
		local sx, sy = math.rad(e.SpreadAngle.X), math.rad(e.SpreadAngle.Y)
		local turn = NORMALS[e.EmissionDirection.Name] * CFrame.Angles(r:NextNumber(-sy, sy), r:NextNumber(-sx, sx), 0)
		local dir = (cf.Rotation * turn).LookVector
		table.insert(s.particles, {
			e = e,
			look = look,
			born = s.now,
			life = r:NextNumber(e.Lifetime.Min, e.Lifetime.Max),
			pos = p,
			vel = dir * r:NextNumber(e.Speed.Min, e.Speed.Max),
			rot = r:NextNumber(e.Rotation.Min, e.Rotation.Max),
			spin = r:NextNumber(e.RotSpeed.Min, e.RotSpeed.Max),
			frame = r:NextInteger(0, 15),
			env = r:NextNumber(-1, 1),
		})
	end
	s.emitted += n
end

local function implement()
	roblox.implementMethod("ParticleEmitter", "Emit", function(self, n)
		emit(self, n or 16)
	end)
	roblox.implementMethod("ParticleEmitter", "Clear", function(self)
		local kept = {}
		for _, p in cur.particles do
			if p.e ~= self then
				table.insert(kept, p)
			end
		end
		cur.particles = kept
	end)
	roblox.implementMethod("WorldRoot", "Raycast", function(_, from)
		-- a flat floor at 0
		return { Position = Vector3.new(from.X, 0, from.Z), Instance = cur.floor, Normal = Vector3.yAxis }
	end)
	roblox.implementMethod("Workspace", "GetServerTimeNow", function()
		return cur.now
	end)
end
implement()

local EASE = {
	Linear = function(u)
		return u
	end,
	Quad = function(u)
		return u * u
	end,
	Back = function(u)
		return u * u * (2.70158 * u - 1.70158)
	end,
}
local function eased(info: any, u: number): number
	local f = EASE[info.EasingStyle.Name] or EASE.Quad
	if info.EasingDirection.Name == "In" then
		return f(u)
	end
	return 1 - f(1 - u)
end

local function lerpValue(a: any, b: any, k: number): any
	if type(a) == "number" then
		return a + (b - a) * k
	end
	return a:Lerp(b, k)
end

local function signal(): any
	local list = {}
	return {
		fire = function(...)
			for _, c in table.clone(list) do
				if c.on then
					c.fn(...)
				end
			end
		end,
		Connect = function(_, fn)
			local c = { on = true, fn = fn }
			function c.Disconnect(self)
				self.on = false
				local i = table.find(list, self)
				if i then
					table.remove(list, i)
				end
			end
			table.insert(list, c)
			return c
		end,
		Once = function(_, fn)
			table.insert(list, { on = true, fn = fn })
		end,
	}
end

export type Options = { quality: string?, touch: boolean?, fighters: { any }?, seed: number? }

-- A stage: `load("client/Vfx/BossFx")`, `step()` one frame, `see()` what is visible, `live()` the counts.
function Stage.new(options: Options?): any
	local o: any = options or {}
	local s: any = {
		now = 0,
		particles = {},
		trails = {},
		emitted = 0,
		rng = Random.new(o.seed or 7),
		errors = {},
	}
	cur = s
	local world = roblox.Instance.new("DataModel"):GetService("Workspace")
	s.world = world
	local heartbeat = signal()
	local tweens = {}

	s.floor = roblox.Instance.new("Part")
	s.floor.Color = o.floor or Color3.fromHex("#5A5560")

	local function sharedPath(path: string): any
		return setmetatable({ _path = path }, {
			__index = function(self, key)
				if key == "FindFirstChild" then
					return function()
						return nil
					end
				end
				return sharedPath(self._path .. "/" .. key)
			end,
		})
	end
	local fighters = o.fighters or {}
	local SERVICES = {
		ReplicatedStorage = {
			Shared = sharedPath("shared"),
			FindFirstChild = function()
				return nil -- (no Blender effect meshes: the pieces of BossFx use none)
			end,
		},
		RunService = { Heartbeat = heartbeat, RenderStepped = signal() },
		Workspace = world,
		UserInputService = { TouchEnabled = o.touch == true, KeyboardEnabled = o.touch ~= true },
		Players = {
			LocalPlayer = {},
			GetPlayers = function()
				return fighters
			end,
		},
		TweenService = {
			Create = function(_, instance, info, goal)
				local t = { PlaybackState = "Begin", Completed = signal() }
				function t.Play()
					local from = {}
					for k in goal do
						from[k] = instance[k]
						-- a newer tween of the same property takes it over, as in the engine
						for _, other in tweens do
							if other.instance == instance then
								other.from[k] = nil
							end
						end
					end
					table.insert(
						tweens,
						{ instance = instance, info = info, goal = goal, from = from, at = s.now, tween = t }
					)
				end
				function t.Pause() end
				return t
			end,
			GetValue = function(_, u, style, direction)
				return eased({ EasingStyle = style, EasingDirection = direction }, u)
			end,
		},
	}
	local env: any = {
		game = {
			GetService = function(_, name)
				return SERVICES[name] or error("no service " .. name)
			end,
		},
		workspace = world,
		Instance = {
			new = function(class, parent)
				local i = roblox.Instance.new(class)
				if class == "Part" then
					i.Position = Vector3.zero -- (Lune keeps it apart from the CFrame: put right every frame)
				elseif class == "Trail" then
					table.insert(s.trails, { trail = i, points = {} })
				end
				if parent then
					i.Parent = parent
				end
				return i
			end,
		},
		os = setmetatable({
			clock = function()
				return s.now
			end,
		}, { __index = os }),
		task = {
			spawn = function(f, ...)
				f(...)
			end,
			defer = function(f, ...)
				f(...)
			end,
		},
		warn = function(...)
			table.insert(s.errors, table.concat({ ... }, " "))
		end,
		typeof = roblox.typeof or typeof,
		Random = Random,
		CFrame = CFrame,
	}
	for _, name in
		{
			"Vector3",
			"Vector2",
			"Color3",
			"ColorSequence",
			"ColorSequenceKeypoint",
			"NumberSequence",
			"NumberSequenceKeypoint",
			"NumberRange",
			"UDim",
			"UDim2",
			"Enum",
			"Rect",
		}
	do
		env[name] = roblox[name]
	end
	env.TweenInfo = {
		new = function(seconds, style, direction)
			return {
				Time = seconds or 1,
				EasingStyle = style or roblox.Enum.EasingStyle.Quad,
				EasingDirection = direction or roblox.Enum.EasingDirection.Out,
			}
		end,
	}
	env.RaycastParams = {
		new = function()
			return {}
		end,
	}
	env.OverlapParams = env.RaycastParams
	local loaded: { [string]: any } = {
		["client/UI/State"] = {
			Get = function(path)
				return if path[3] == "quality" then o.quality or "high" else nil
			end,
		},
		-- (nothing to load here: every image counts as here)
		["client/Vfx/TextureLoad"] = {
			hold = function() end,
			ensure = function() end,
			ensureKeys = function() end,
			clearFailed = function() end,
			failed = function()
				return false
			end,
			held = function()
				return false
			end,
		},
		["client/Vfx/ViewportFx"] = {
			ready = function()
				return false
			end,
		},
	}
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
		if loaded[path] == nil then
			if string.sub(path, 1, 7) == "shared/" and string.sub(path, 1, 12) ~= "shared/Util/" then
				loaded[path] = require(SRC .. path)
			else
				local e = table.clone(env)
				e.script = scriptAt(path)
				e.require = function(p)
					return load(p._path)
				end
				loaded[path] = luau.load(
					fs.readFile(`{DISK}{path}.luau`),
					{ debugName = path, environment = e, injectGlobals = true }
				)()
			end
		end
		return loaded[path]
	end
	s.load = load
	function s.step()
		cur = s
		s.now += DT
		heartbeat.fire(DT)
		for i = #tweens, 1, -1 do
			local t = tweens[i]
			local u = math.clamp((s.now - t.at) / math.max(1e-3, t.info.Time), 0, 1)
			local k = eased(t.info, u)
			for name, from in t.from do
				t.instance[name] = lerpValue(from, t.goal[name], k)
			end
			if u >= 1 then
				table.remove(tweens, i)
				t.tween.Completed.fire()
			end
		end
		-- continuous emitters
		for _, holder in s.shown() do
			holder.Position = holder.CFrame.Position
			local e = holder:FindFirstChildOfClass("ParticleEmitter")
			if e and e.Rate > 0 then
				local owed = (s.owed and s.owed[e] or 0) + e.Rate * DT
				local n = math.floor(owed)
				s.owed = s.owed or {}
				s.owed[e] = owed - n
				if n > 0 then
					emit(e, n)
				end
			end
		end
		local kept = {}
		for _, p in s.particles do
			if s.now - p.born < p.life then
				table.insert(kept, p)
				p.vel = (p.vel + p.look.accel * DT) * 2 ^ (-p.look.drag * DT)
				p.pos += p.vel * DT
			end
		end
		s.particles = kept
		for _, t in s.trails do
			local part = t.trail.Parent
			if part and part.Parent then
				if t.trail.Enabled then
					table.insert(t.points, 1, { p = part.CFrame.Position, at = s.now })
				end
				while #t.points > 0 and s.now - t.points[#t.points].at > t.trail.Lifetime do
					table.remove(t.points)
				end
			else
				t.points = {}
			end
		end
	end

	function s.shown(): { any }
		local f = world:FindFirstChild("Vaelthorn_SkillFx")
		return if f then f:GetChildren() else {}
	end

	-- Live counts: parts drawn, emitter holders, ground images, trails, lights, particles alive.
	function s.live(): any
		local n = { parts = 0, emitters = 0, surfaces = 0, trails = 0, lights = 0, particles = #s.particles, all = 0 }
		for _, p in s.shown() do
			n.all += 1
			if p:FindFirstChildOfClass("ParticleEmitter") then
				n.emitters += 1
			elseif p:FindFirstChildOfClass("SurfaceGui") then
				n.surfaces += 1
			elseif p:FindFirstChildOfClass("Trail") then
				n.trails += 1
			else
				n.parts += 1
			end
			if p:FindFirstChildOfClass("PointLight") then
				n.lights += 1
			end
		end
		return n
	end

	local function v(p: any): { number }
		return { p.X, p.Y, p.Z }
	end
	local function c(q: any): { number }
		return { q.R, q.G, q.B }
	end

	-- What a camera would see now (plain tables for JSON).
	function s.see(): any
		local out = { t = s.now, parts = {}, images = {}, circles = {}, trails = {}, lights = {}, sprites = {} }
		for _, p in s.shown() do
			local light = p:FindFirstChildOfClass("PointLight")
			if light then
				table.insert(out.lights, {
					at = v(p.Position),
					color = c(light.Color),
					range = light.Range,
					brightness = light.Brightness,
				})
			end
			if p.Transparency < 0.985 then
				table.insert(out.parts, {
					shape = p.Shape.Name,
					class = p.ClassName,
					cf = { p.CFrame:GetComponents() },
					size = v(p.Size),
					color = c(p.Color),
					alpha = 1 - p.Transparency,
					material = p.Material.Name,
				})
			end
			for _, gui in p:GetChildren() do
				if gui.ClassName == "SurfaceGui" then
					for _, item in gui:GetChildren() do
						if item.ClassName == "ImageLabel" and item.ImageTransparency < 0.99 then
							table.insert(out.images, {
								key = KEY_BY_ID[item.Image] or "glow",
								cf = { p.CFrame:GetComponents() },
								size = p.Size.X,
								color = c(item.ImageColor3),
								alpha = 1 - item.ImageTransparency,
								gain = gui.Brightness,
							})
						elseif item.ClassName == "Frame" and item.Visible then
							local stroke = item:FindFirstChildOfClass("UIStroke")
							local gradient = stroke and stroke:FindFirstChildOfClass("UIGradient")
							local k = gui.PixelsPerStud
							table.insert(out.circles, {
								at = v(p.Position),
								z = item.ZIndex,
								r = item.Size.X.Offset / k / 2,
								fill = c(item.BackgroundColor3),
								fillAlpha = 1 - item.BackgroundTransparency,
								stroke = if stroke
									then c(if gradient then gradient.Color.Keypoints[1].Value else stroke.Color)
									else nil,
								strokeAlpha = if stroke then 1 - stroke.Transparency else 0,
								thick = if stroke then stroke.Thickness / k else 0,
							})
						end
					end
				end
			end
		end
		for _, t in s.trails do
			if #t.points > 1 then
				local trail = t.trail
				local a0, a1 = trail.Attachment0, trail.Attachment1
				local w = (a0.Position - a1.Position).Magnitude
				local points = {}
				for _, q in t.points do
					local u = math.clamp((s.now - q.at) / trail.Lifetime, 0, 1)
					table.insert(points, {
						at = v(q.p),
						w = w * seqNumber(trail.WidthScale, u),
						color = c(seqColor(trail.Color, u)),
						alpha = 1 - seqNumber(trail.Transparency, u),
					})
				end
				table.insert(out.trails, {
					soft = trail.Texture ~= nil and tostring(trail.Texture) ~= "",
					emission = trail.LightEmission,
					points = points,
				})
			end
		end
		for _, p in s.particles do
			local u = math.clamp((s.now - p.born) / p.life, 0, 1)
			local look = p.look
			local alpha = 1 - seqNumber(look.alpha, u)
			local size = seqNumber(look.size, u, p.env)
			if alpha > 0.01 and size > 0.02 then
				local def = VfxTextures.get(look.key)
				local frame = -1
				if def and def.grid then
					frame = if def.mode == "loop"
						then (p.frame + math.floor((s.now - p.born) * 20)) % (def.frames or 16)
						elseif def.mode == "random" then p.frame
						else math.min((def.frames or 16) - 1, math.floor(u * (def.frames or 16)))
				end
				table.insert(out.sprites, {
					key = look.key,
					at = v(p.pos),
					size = size,
					color = c(seqColor(look.color, u)),
					alpha = alpha,
					emission = look.emission,
					brightness = look.brightness,
					rot = p.rot + p.spin * (s.now - p.born),
					frame = frame,
					along = if look.parallel then v(p.vel) else nil,
				})
			end
		end
		return out
	end
	return s
end

-- A character or a boss for the effects: a model with a root part at `at`.
function Stage.figure(name: string, at: any, height: number): any
	local model = roblox.Instance.new("Model")
	model.Name = name
	local root = roblox.Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2, 2, 1)
	root.CFrame = CFrame.new(at + Vector3.new(0, height, 0))
	root.Position = root.CFrame.Position
	root.Parent = model
	local holder = roblox.Instance.new("Folder")
	model.Parent = holder
	return model, root
end

Stage.DT = DT
return Stage
