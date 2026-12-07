--!strict
-- Blender meshes of the skill effects (owner 2026-12-07, Data/VfxMeshes): finds ReplicatedStorage.Assets.Vfx.<name> (a
-- MeshPart, or the first MeshPart inside a Model from Import 3D), keeps one clean template per mesh and pools its clones.
-- A piece asks for a mesh first and keeps its old look when the answer is nil: the mesh is not imported, the device's
-- live-mesh limit (Data/VfxMeshes.maxLive) is reached, or an optional layer is asked for far away or on low quality.
--   take   a clone placed at a frame for a size in studs (Logic/VfxMesh.fit), for a caller that moves it itself (a
--          projectile, a falling rock, a thrown leaf); Pool.release / Pool.later give it back (Pool.releaseMesh)
--   place  moves a taken part to a frame (its anchor offset kept; any other part simply takes the frame)
--   play   a clone on one life curve (Data/VfxMeshes.timing: grow, hold, fade, sink) with an optional turn and a part to
--          follow, on the effect clock (Vfx/Clock: AnimLab freezes it); returns a stop function (loops fade early)
-- Sizes are studs: a radius for the round meshes, a length for the leaf, the feather and the ice shard.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Clock = require(script.Parent.Clock)
local Pool = require(script.Parent.Pool)
local State = require(script.Parent.Parent.UI.State)
local VfxMesh = require(ReplicatedStorage.Shared.Logic.VfxMesh)
local VfxMeshes = require(ReplicatedStorage.Shared.Data.VfxMeshes)

local MeshFx = {}

export type TakeOpts = {
	height: number?, -- studs: replaces the scaled height (columns, auras)
	material: Enum.Material?, -- default: the mesh's (Data/VfxMeshes)
	transparency: number?, -- default: the mesh's
	optional: boolean?, -- an extra layer: none far away (`simple`) or on low quality
	simple: boolean?,
}

export type PlayOpts = {
	measure: number, -- studs (radius / length)
	height: number?,
	color: Color3,
	material: Enum.Material?,
	transparency: number?,
	seconds: number,
	timing: (string | VfxMeshes.Timing)?, -- default: the mesh's
	spin: number?, -- rad/s round the frame's Y axis
	follow: BasePart?, -- the frame is then relative to this part's position (it ends when the part goes)
	optional: boolean?,
	simple: boolean?,
	-- owner 2026-12-07 (lasting auras): grows in over `seconds` (the curve's grow), then holds without fading until the
	-- returned stop function is called
	lasting: boolean?,
}

type Template = { part: MeshPart, native: VfxMesh.Vec }

local templates: { [string]: Template } = {}
local missingUntil: { [string]: number } = {}
local free: { [string]: { BasePart } } = {}
local materials: { [string]: Enum.Material } = {}
local live = 0

local function lowQuality(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

local function materialOf(name: string): Enum.Material
	local known = materials[name]
	if known then
		return known
	end
	local ok, value = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	local m: Enum.Material = if ok and value then value else Enum.Material.Neon
	materials[name] = m
	return m
end

local function find(name: string): MeshPart?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(VfxMeshes.FOLDER)
	local item = folder and folder:FindFirstChild(name)
	if not item then
		return nil
	end
	if item:IsA("MeshPart") then
		return item
	end
	for _, d in item:GetDescendants() do
		if d:IsA("MeshPart") then
			return d
		end
	end
	return nil
end

local function template(name: string): Template?
	local known = templates[name]
	if known then
		return known
	end
	if not VfxMeshes.meshes[name] then
		return nil
	end
	local waitUntil = missingUntil[name]
	if waitUntil and os.clock() < waitUntil then
		return nil
	end
	local mesh = find(name)
	if not mesh or mesh.Size.Magnitude < 1e-3 then
		missingUntil[name] = os.clock() + VfxMeshes.recheck
		return nil
	end
	local clean = mesh:Clone()
	for _, child in clean:GetChildren() do
		child:Destroy() -- textures, surface appearances, scripts, welds of the import
	end
	pcall(function()
		clean.TextureID = ""
	end)
	clean.Anchored = true
	clean.CanCollide = false
	clean.CanQuery = false
	clean.CanTouch = false
	clean.CastShadow = false
	clean.Massless = true
	clean.Name = name
	clean:SetAttribute("VfxMesh", name)
	local size = mesh.Size
	local t: Template = { part = clean, native = { x = size.X, y = size.Y, z = size.Z } }
	templates[name] = t
	return t
end

-- True when the mesh is imported (looked up again every Data/VfxMeshes.recheck s while it is missing).
function MeshFx.has(name: string): boolean
	return template(name) ~= nil
end

-- Live mesh parts allowed on this device.
function MeshFx.limit(): number
	return if Pool.isTouch() then VfxMeshes.maxLive.touch else VfxMeshes.maxLive.desktop
end

function MeshFx.liveCount(): number
	return live
end

local function v3(v: VfxMesh.Vec): Vector3
	return Vector3.new(v.x, v.y, v.z)
end

-- Size and anchor offset of a mesh for `measure` studs (and an optional height).
local function fitOf(name: string, t: Template, measure: number, height: number?): (Vector3, CFrame)
	local size, offset = VfxMesh.fit(VfxMeshes.meshes[name], t.native, measure, height)
	return v3(size), CFrame.new(v3(offset))
end

-- A clone of mesh `name` at `frame`, `measure` studs, tinted; nil when it is not imported, past the device's limit or
-- an optional layer that is not wanted now (the caller keeps its old look).
function MeshFx.take(name: string, frame: CFrame, measure: number, color: Color3, opts: TakeOpts?): BasePart?
	local o: TakeOpts = opts or {}
	if o.optional and (o.simple or lowQuality()) then
		return nil
	end
	local t = template(name)
	if not t or live >= MeshFx.limit() then
		return nil
	end
	local spec = VfxMeshes.meshes[name]
	local list = free[name]
	local p: BasePart? = if list then table.remove(list) else nil
	local part: BasePart = if p then p else t.part:Clone() :: BasePart
	local size, offset = fitOf(name, t, measure, o.height)
	part.Size = size
	part:SetAttribute("VfxMeshOffset", offset)
	part.Color = color
	part.Material = o.material or materialOf(spec.material)
	part.Transparency = o.transparency or spec.transparency
	part.Anchored = true
	part.CFrame = frame * offset
	part.Parent = Pool.folder()
	live += 1
	return part
end

-- Moves a part to `frame`: a mesh part keeps its anchor offset, any other part takes the frame.
function MeshFx.place(p: BasePart, frame: CFrame)
	local offset = p:GetAttribute("VfxMeshOffset")
	p.CFrame = if typeof(offset) == "CFrame" then frame * offset else frame
end

-- Back to the mesh's own free list (Pool.release sends every VfxMesh part here).
local function release(p: BasePart)
	local name = p:GetAttribute("VfxMesh")
	live = math.max(0, live - 1)
	p:ClearAllChildren()
	p.Parent = nil
	p.Anchored = true
	if type(name) ~= "string" then
		p:Destroy()
		return
	end
	local list = free[name]
	if not list then
		list = {}
		free[name] = list
	end
	if #list < VfxMeshes.freePerName then
		table.insert(list, p)
	else
		p:Destroy()
	end
end
Pool.releaseMesh = release

-- One Heartbeat connection for every played mesh; nothing moves while the effect clock is frozen.
type Ticker = (now: number) -> boolean
local tickers: { Ticker } = {}
local connection: RBXScriptConnection? = nil

local function animate(fn: Ticker)
	table.insert(tickers, fn)
	if connection then
		return
	end
	connection = RunService.Heartbeat:Connect(function()
		if Clock.frozen() then
			return
		end
		local now = Clock.now()
		for i = #tickers, 1, -1 do
			local ok, finished = pcall(tickers[i], now)
			if not ok then
				warn(`[Vfx.MeshFx] {tostring(finished)}`)
			end
			if not ok or finished then
				table.remove(tickers, i)
			end
		end
		local c = connection
		if #tickers == 0 and c then
			c:Disconnect()
			connection = nil
		end
	end)
end

-- Plays mesh `name` at `frame` on its life curve (o.timing, default the mesh's) for o.seconds. Returns the function
-- that fades it out early and the part (a light may go on it; it goes back to the pool by itself), nil when the mesh is
-- not played (the caller keeps its old look).
function MeshFx.play(name: string, frame: CFrame, o: PlayOpts): ((() -> ())?, BasePart?)
	local t = template(name)
	if not t then
		return nil, nil
	end
	local timing = VfxMesh.timing(o.timing or VfxMeshes.meshes[name].timing)
	local p = MeshFx.take(name, frame, o.measure * timing.from, o.color, {
		height = if o.height then o.height * timing.from else nil,
		material = o.material,
		transparency = o.transparency,
		optional = o.optional,
		simple = o.simple,
	})
	if not p then
		return nil, nil
	end
	local part = p :: BasePart
	local base = part.Transparency
	local life = math.max(0.05, o.seconds)
	local spin = o.spin or 0
	local follow = o.follow
	local started = Clock.now()
	local stoppedAt: number? = nil
	local finished = false
	local function step(now: number): boolean
		if finished then
			return true
		end
		if not part.Parent or (follow and not follow.Parent) then
			finished = true
			Pool.release(part)
			return true
		end
		local elapsed = now - started
		local scale, fade, sink, done
		if o.lasting then
			-- the grow part of the curve over `life` seconds, then held (never past the grow share)
			local u = math.min(elapsed / life, 1) * math.min(timing.grow, timing.fadeAt)
			scale, fade, sink, done = VfxMesh.sample(timing, 1, u)
		else
			scale, fade, sink, done = VfxMesh.sample(timing, life, elapsed)
		end
		local stopAt = stoppedAt
		if stopAt then
			local early = math.clamp((now - stopAt) / VfxMeshes.stopFade, 0, 1)
			fade = math.max(fade, early)
			done = done or early >= 1
		end
		local size, offset = fitOf(name, t, o.measure * scale, if o.height then o.height * scale else nil)
		local anchor = if follow then CFrame.new(follow.Position) * frame else frame
		part.Size = size
		part.CFrame = anchor * CFrame.Angles(0, spin * elapsed, 0) * CFrame.new(0, -sink * size.Y, 0) * offset
		part.Transparency = VfxMesh.alpha(base, fade)
		if done then
			finished = true
			Pool.release(part)
			return true
		end
		return false
	end
	step(started)
	animate(step)
	return function()
		if not stoppedAt and not finished then
			stoppedAt = Clock.now()
		end
	end, part
end

-- The frame at `at` whose flat XZ plane faces `towards` (a mesh lying in XZ stood up: a star or ring seen face on).
function MeshFx.facing(at: Vector3, towards: Vector3): CFrame
	local d = towards - at
	local look = if d.Magnitude > 0.05 then d.Unit else Vector3.zAxis
	-- +Y of the result points along `look`
	return CFrame.lookAt(at, at - look) * CFrame.Angles(math.pi / 2, 0, 0)
end

-- The frame facing the camera (falls back to `at` alone without one).
function MeshFx.facingCamera(at: Vector3): CFrame
	local camera = workspace.CurrentCamera
	return MeshFx.facing(at, if camera then camera.CFrame.Position else at + Vector3.zAxis)
end

return MeshFx
