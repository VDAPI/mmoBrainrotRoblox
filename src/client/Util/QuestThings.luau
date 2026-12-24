--!strict
-- What stands at a quest anchor before its use (Logic/QuestThings says which kind and when; QuestAnchorController
-- places it, for this player only): the frosted wolf of the first hunt, the wild stallion, a net stuck in the lake,
-- sprung snares, ... Nothing collides or takes clicks. A builder draws into `model` in the frame `base`: the ground
-- under the anchor, turned by the anchor's yaw.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local MonsterLooks = require(ReplicatedStorage.Shared.Data.MonsterLooks)
local MonsterViewController = require(script.Parent.Parent.Controllers.MonsterViewController)
local MountGear = require(ReplicatedStorage.Shared.Util.MountGear)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local QuadMotion = require(ReplicatedStorage.Shared.Logic.QuadMotion)
local QuadPose = require(ReplicatedStorage.Shared.Logic.QuadPose)
local QuadRig = require(script.Parent.Parent.Anim.QuadRig)

local QuestThings = {}

local M = Enum.Material
local BALL, CYLINDER = Enum.PartType.Ball, Enum.PartType.Cylinder
-- cylinders lie along X; this stands them along Y
local UP = CFrame.Angles(0, 0, math.rad(90))

local function part(
	model: Model,
	size: Vector3,
	cframe: CFrame,
	color: string,
	material: Enum.Material,
	shape: Enum.PartType?,
	transparency: number?
): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = (transparency or 0) < 0.5 and math.max(size.X, size.Y, size.Z) >= 2
	p.Size = size
	p.CFrame = cframe
	p.Color = Color3.fromHex(color)
	p.Material = material
	p.Transparency = transparency or 0
	if shape then
		p.Shape = shape
	end
	p.Parent = model
	return p
end

local function light(at: BasePart, color: string, range: number, brightness: number)
	local l = Instance.new("PointLight")
	l.Color = Color3.fromHex(color)
	l.Range = range
	l.Brightness = brightness
	l.Shadows = false
	l.Parent = at
end

-- A flat snowflake with a thorn driven through its middle, lying on `at` (its up vector away from the surface), `r` studs to its tips.
local function snowflake(model: Model, at: CFrame, r: number)
	for k = 0, 2 do
		local arm = at * CFrame.Angles(0, math.rad(k * 60), 0)
		part(model, Vector3.new(0.16, 0.08, r * 2), arm, "#7FC4F0", M.Neon)
		for _, side in { -1, 1 } do
			for _, turn in { -40, 40 } do
				part(
					model,
					Vector3.new(0.12, 0.08, r * 0.42),
					arm
						* CFrame.new(0, 0, side * r * 0.6)
						* CFrame.Angles(0, math.rad(turn), 0)
						* CFrame.new(0, 0, side * r * 0.2),
					"#7FC4F0",
					M.Neon
				)
			end
		end
	end
	-- the thorn: a stem bending and thinning evenly to its point, thick end up, two small thorns on it (many short
	-- round pieces, each deep in the next: six long ones read as blocks)
	local STEPS = 22
	local color = "#4A1F2A"
	local joint = at * CFrame.new(0, -0.1, 0) * CFrame.Angles(0, math.rad(28), math.rad(-18))
	for k = 1, STEPS do
		local width = 0.05 + 0.3 * k / STEPS
		part(model, Vector3.new(0.16, width, width), joint * UP, color, M.SmoothPlastic, CYLINDER)
		if k == 9 or k == 16 then
			local barb = joint * CFrame.Angles(0, 0, math.rad(if k == 9 then -68 else 62))
			for n = 0, 6 do
				local thin = 0.17 * (1 - n / 7) + 0.02
				part(
					model,
					Vector3.new(0.09, thin, thin),
					barb * CFrame.new(0, width / 2 - 0.04 + n * 0.06, 0) * UP,
					color,
					M.SmoothPlastic,
					CYLINDER
				)
			end
		end
		joint *= CFrame.new(0, 0.095, 0) * CFrame.Angles(0, 0, math.rad(-2))
	end
	part(model, Vector3.one * 0.35, joint, color, M.SmoothPlastic, BALL)
end

-- The frosted wolf (firstHunt) ------------------------------------------------------------------------------------

local WOLF_SCALE = 1.6 -- the Meadows' wolves are drawn at 1.3
-- Logic/QuadPose controls: on its flank, the legs loosely drawn up, the head on the ground.
local WOLF_POSE: QuadPose.Controls = {
	broll = math.rad(88),
	by = 0.28,
	sflex = 0.2,
	npitch = 0.35,
	tpitch = 0.1,
	FLu = 0.5,
	FLf = 0.5,
	FLp = 0.5,
	FRu = 0.15,
	FRf = 0.9,
	FRp = 0.6,
	HLu = 0.45,
	HLf = 0.4,
	HLp = 0.3,
	HRu = 0.05,
	HRf = 0.25,
	HRp = 0.3,
}
-- The middle of the lying body from its feet's point, in the wolf's own studs at scale 1 (measured on its mesh).
local WOLF_MIDDLE = Vector3.new(-1.2, 0.7, 0)
local RIME = 1.03 -- how much larger the clear shell of ice over the fur is

local function lyingWolf(model: Model, look: MonsterLooks.Look, scale: number, middle: CFrame): Model
	local wolf, info = MonsterViewController.BuildPreview("iceWolf", look, "normal", scale, CFrame.identity)
	-- nothing may play over the pose
	local controller = wolf:FindFirstChildOfClass("AnimationController")
	if controller then
		controller:Destroy()
	end
	for _, item in wolf:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
		end
	end
	if info.real then
		wolf:PivotTo(middle * CFrame.new(-WOLF_MIDDLE * scale))
	else
		-- no imported model: the generator's wolf laid on its side
		wolf:PivotTo(middle * CFrame.Angles(0, 0, math.rad(88)))
	end
	wolf.Parent = model
	local rig = if info.real then QuadRig.new(wolf, "canine", 1, "wolf") else nil
	if rig then
		rig.maxTurn = nil
		QuadRig.apply(rig, QuadPose.solve(rig.skel, WOLF_POSE))
	end
	return wolf
end

local function frostWolf(model: Model, base: CFrame)
	-- on a patch of snow painted into the summer grass (Data/Terrain/meadows `patches`)
	local look = MonsterLooks.get("iceWolf", 4)
	if look then
		local middle = base * CFrame.new(-1.6, WOLF_MIDDLE.Y * WOLF_SCALE - 0.1, 0)
		lyingWolf(model, look, WOLF_SCALE, middle)
		if look.asset then
			local shell = lyingWolf(model, look, WOLF_SCALE * RIME, middle)
			for _, item in shell:GetDescendants() do
				if item:IsA("SurfaceAppearance") then
					item:Destroy()
				elseif item:IsA("MeshPart") and item.Transparency < 1 then
					item.TextureID = ""
					item.Color = Color3.fromHex("#DDF1FF")
					item.Material = M.Ice
					item.Transparency = 0.55
					item.CastShadow = false
				end
			end
		end
	end
	-- drifts against the back, spikes of ice grown out of the ground behind it
	for _, d in { { -4.4, -1.6, 3.4 }, { -4.6, 1.8, 3 }, { -2.4, -4.3, 2.6 }, { -1.6, 4.4, 2.4 } } do
		local drift =
			part(model, Vector3.new(d[3], 1.3, d[3] * 1.2), base * CFrame.new(d[1], 0.05, d[2]), "#F2F8FC", M.Snow)
		-- (a Ball part is always round)
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = drift
	end
	-- { x, z, height, lean outward }: pointed blades of ice behind its back (square posts read as lost bricks)
	for _, c in
		{
			{ -5.2, -2.6, 1.5, 24 },
			{ -5.9, -0.6, 2.2, 14 },
			{ -5.4, 1.5, 1.7, 20 },
			{ -5, 3.3, 1.1, 30 },
		}
	do
		local root = base * CFrame.new(c[1], -0.1, c[2]) * CFrame.Angles(0, c[2] * 0.4, math.rad(c[4]))
		for _, side in { 0, 180 } do
			-- two thin wedges back to back make one point
			part(
				model,
				Vector3.new(0.3, c[3], c[3] * 0.24),
				root * CFrame.Angles(0, math.rad(side), 0) * CFrame.new(0, c[3] / 2, -c[3] * 0.12),
				"#A6D8F2",
				M.Ice,
				Enum.PartType.Wedge,
				0.1
			)
		end
	end
	local cold = part(model, Vector3.new(7, 0.4, 8), base * CFrame.new(-1.6, 1, 0), "#FFFFFF", M.SmoothPlastic)
	cold.Transparency = 1
	cold.CastShadow = false
	light(cold, "#BFE3FF", 16, 0.9)
	local flakes = Instance.new("ParticleEmitter")
	flakes.Color = ColorSequence.new(Color3.fromHex("#F2FAFF"), Color3.fromHex("#9FE0FF"))
	flakes.Rate = 9
	flakes.Speed = NumberRange.new(0.3, 0.9)
	flakes.Lifetime = NumberRange.new(2, 3.5)
	flakes.SpreadAngle = Vector2.new(40, 40)
	flakes.LightEmission = 0.6
	flakes.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.24), NumberSequenceKeypoint.new(1, 0) })
	flakes.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
	flakes.Parent = cold
end

-- What the player finds beside the wolf (the anchor's done look): the sign drawn in the rime before its paws.
function QuestThings.rimeSign(model: Model, base: CFrame)
	local at = base * CFrame.new(3.4, -0.02, 0)
	part(model, Vector3.new(0.3, 4.4, 4.4), at * UP, "#EAF5FC", M.Snow, CYLINDER)
	snowflake(model, at * CFrame.new(0, 0.18, 0), 1.4)
end

-- The wild stallion (side_stable_stallion) ------------------------------------------------------------------------

-- The bay horse's own mesh wears a saddle and a bridle. The same horse without them (tools/mountgear/bare_horse.py) is
-- put on it like a look's gear, in its texture, and the body hidden; until that model is imported the saddled one stays.
local BARE: any = { id = "mountskin_horse_bare" }

local function untack(horse: Model)
	local bodies: { MeshPart } = {}
	for _, item in horse:GetDescendants() do
		if item:IsA("MeshPart") and item.Transparency < 1 then
			table.insert(bodies, item)
		end
	end
	local body = bodies[1]
	local bare = if body and MountGear.has(BARE) then MountGear.attach(horse, BARE) else nil
	if not bare then
		return
	end
	for _, item in bare:GetDescendants() do
		if item:IsA("MeshPart") and item.Transparency < 1 then
			item.TextureID = body.TextureID
			item.Color = body.Color
			item.Material = body.Material
			local surface = body:FindFirstChildOfClass("SurfaceAppearance")
			if surface and not item:FindFirstChildOfClass("SurfaceAppearance") then
				surface:Clone().Parent = item
			end
		end
	end
	for _, item in bodies do
		item.Transparency = 1
	end
end

local function stallion(model: Model, base: CFrame, tacked: boolean)
	local horse = MountLook.preview("mount_horse")
	if not horse then
		return
	end
	if not tacked then
		untack(horse)
	end
	-- side on to the player's way in, behind the stake of the halter
	horse:PivotTo(base * CFrame.new(0, 0, -3) * CFrame.Angles(0, math.rad(90), 0) * horse:GetPivot())
	horse.Parent = model
	local rig = QuadRig.new(horse, "horse", 3, "mount_horse")
	if not rig then
		return
	end
	-- it breathes, looks round and shifts its weight while the camera is near
	local connection = RunService.PreSimulation:Connect(function(dt: number)
		local camera = workspace.CurrentCamera
		if camera and (camera.CFrame.Position - base.Position).Magnitude < 120 then
			QuadRig.apply(
				rig,
				QuadMotion.step(rig.motion, { now = os.clock(), dt = dt, speed = 0, yawRate = 0, combat = false })
			)
		end
	end)
	model.Destroying:Connect(function()
		connection:Disconnect()
	end)
end

-- Small things ----------------------------------------------------------------------------------------------------

local function shield(model: Model, at: CFrame)
	-- a knight's round shield, its face along local Z
	local face = at * CFrame.Angles(0, math.rad(90), 0)
	part(model, Vector3.new(0.24, 2.6, 2.6), face, "#9FB6C9", M.Metal, CYLINDER)
	part(model, Vector3.new(0.3, 2.2, 2.2), face, "#2F3A4A", M.Wood, CYLINDER)
	part(model, Vector3.new(0.6, 0.6, 0.6), at, "#C8D0D8", M.Metal, BALL)
	for _, turn in { 0, 60, 120 } do
		part(model, Vector3.new(0.14, 1.8, 0.36), at * CFrame.Angles(0, 0, math.rad(turn)), "#C8D0D8", M.Metal)
	end
end

local BUILDERS: { [string]: (model: Model, base: CFrame) -> () } = {
	frostWolf = frostWolf,
	stallion = function(model, base)
		stallion(model, base, false)
	end,
	stallionTacked = function(model, base)
		stallion(model, base, true)
	end,
	-- a net snagged on a sunken trunk in the wet sand below the anchor (the shore falls ~0.6 towards the lake): cork
	-- floats in a ring, its rope coming up to the player
	netStuck = function(model, base)
		local at = base * CFrame.new(0, -0.5, 0)
		part(model, Vector3.new(5, 0.3, 3.6), at * CFrame.new(0, 0.3, 4.6), "#4A4236", M.Fabric)
		part(
			model,
			Vector3.new(6, 0.8, 0.8),
			at * CFrame.new(0.6, 0.3, 5) * CFrame.Angles(0, math.rad(24), math.rad(9)),
			"#5A4632",
			M.Wood,
			CYLINDER
		)
		for k = 0, 7 do
			local a = k / 8 * math.pi * 2
			part(
				model,
				Vector3.new(0.6, 0.6, 0.6),
				at * CFrame.new(math.cos(a) * 3, 0.55, 4.6 + math.sin(a) * 2.2),
				if k % 2 == 0 then "#C9573A" else "#E8D9B8",
				M.Wood,
				BALL
			)
		end
		part(
			model,
			Vector3.new(0.2, 0.2, 4.4),
			at * CFrame.new(-0.4, 0.55, 1.2) * CFrame.Angles(math.rad(7), math.rad(8), 0),
			"#8A6A44",
			M.Fabric
		)
	end,
	-- the climbers asleep for good under the snow: two bedrolls with their hoods, an ice axe (the shroud covers them)
	climbers = function(model, base)
		for k, x in { -1.3, 0.3 } do
			local roll = base * CFrame.new(x, 0.35, 1.6) * CFrame.Angles(0, math.rad(8 + k * 3), 0)
			part(
				model,
				Vector3.new(4, 1.1, 1.1),
				roll * CFrame.Angles(0, math.rad(90), 0),
				if k == 1 then "#7A4A36" else "#4A5A6E",
				M.Fabric,
				CYLINDER
			)
			part(model, Vector3.new(1, 1, 1), roll * CFrame.new(0, 0.05, -2.3), "#8A7A5E", M.Fabric, BALL)
			part(model, Vector3.new(1.2, 0.3, 2.6), roll * CFrame.new(0, 0.5, 0.5), "#F2F8FC", M.Snow)
		end
		local axe = base * CFrame.new(1.7, 1, 1.4) * CFrame.Angles(0, 0, math.rad(-12))
		part(model, Vector3.new(0.16, 2.4, 0.16), axe, "#6B5038", M.Wood)
		part(model, Vector3.new(1.2, 0.18, 0.12), axe * CFrame.new(0.1, 1.1, 0), "#9FB6C9", M.Metal)
	end,
	-- the crystal to break on the lake's open ice: a glowing cluster where its shards will lie
	crystal = function(model, base)
		-- violet and beating, among the blue ones of the Crystal Heart: the only one of its kind, seen from the way in
		local beat = TweenInfo.new(1.1, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)
		for k, c in
			{
				{ 0, 2.3, 7, 1.6, 0, 0 },
				{ -1.2, 2, 4.4, 1.1, 6, 20 },
				{ 1.2, 2.1, 3.9, 1.1, 4, -22 },
				{ 0.5, 3.4, 3.3, 1, 24, -6 },
				{ -0.3, 1.1, 2.4, 0.8, -24, 8 },
			}
		do
			local at = base
				* CFrame.new(c[1], c[3] * 0.42, c[2])
				* CFrame.Angles(math.rad(c[5]), math.rad(k * 31), math.rad(c[6]))
			part(model, Vector3.new(c[4], c[3], c[4]), at, "#5A1FB0", M.SmoothPlastic)
			-- its point: a cube standing on its corner
			part(
				model,
				Vector3.one * c[4] * 0.72,
				at
					* CFrame.new(0, c[3] / 2, 0)
					* CFrame.Angles(0, 0, math.rad(35.3))
					* CFrame.Angles(math.rad(45), 0, 0),
				"#7A35D6",
				M.SmoothPlastic
			)
			-- the light inside, breaking out of the middle of every face
			for turn = 0, 1 do
				local vein = part(
					model,
					Vector3.new(c[4] * 1.04, c[3] * 0.86, c[4] * 0.26),
					at * CFrame.Angles(0, math.rad(turn * 90), 0),
					"#8E3BFF",
					M.Neon
				)
				TweenService:Create(vein, beat, { Color = Color3.fromHex("#F0A8FF") }):Play()
			end
		end
		-- dark broken ice at its foot
		for k = 0, 6 do
			local a = k / 7 * math.pi * 2
			part(
				model,
				Vector3.new(1.1, 0.7, 0.8),
				base
					* CFrame.new(math.cos(a) * 2.3, 0.12, 2.2 + math.sin(a) * 2)
					* CFrame.Angles(math.rad(k * 23 % 40 - 20), a, math.rad(k * 31 % 50 - 25)),
				if k % 2 == 0 then "#2A1F5E" else "#46308E",
				M.Ice
			)
		end
		local glow = part(model, Vector3.new(0.2, 0.2, 0.2), base * CFrame.new(0, 3, 0.2), "#FFFFFF", M.SmoothPlastic)
		glow.Transparency = 1
		light(glow, "#A55CFF", 24, 1.2)
		local lamp = glow:FindFirstChildOfClass("PointLight")
		if lamp then
			TweenService:Create(lamp, beat, { Brightness = 3.5 }):Play()
		end
	end,
	-- a snare the leopards sprang: the stake pulled over, the empty loop on trampled snow
	snareSprung = function(model, base)
		part(model, Vector3.new(0.12, 3.2, 3.2), base * CFrame.new(0, 0.05, 0) * UP, "#B9C4CE", M.Slate, CYLINDER)
		local stake = base * CFrame.new(0.2, 0.35, 0) * CFrame.Angles(0, math.rad(25), math.rad(76))
		part(model, Vector3.new(0.25, 1.8, 0.25), stake, "#5A4632", M.Wood)
		part(model, Vector3.new(0.5, 0.6, 0.06), stake * CFrame.new(0.2, 0.6, 0), "#A3282A", M.Fabric)
		for k = 0, 7 do
			local a = k / 8 * math.pi * 2
			part(
				model,
				Vector3.new(0.1, 0.1, 0.5),
				base * CFrame.new(-0.2 + math.cos(a) * 0.6, 0.18, -0.9 + math.sin(a) * 0.6) * CFrame.Angles(0, -a, 0),
				"#5A5E64",
				M.Metal
			)
		end
	end,
	-- the great horn's end and its stand sticking out of the avalanche's snow (dugHorn digs at the same place)
	hornBuried = function(model, base)
		local pit = base * CFrame.new(0, 0, -1.6)
		part(model, Vector3.new(5.6, 5.6, 5.6), pit * CFrame.new(0, -1.7, 0), "#EEF3F7", M.Snow, BALL)
		part(model, Vector3.new(3.4, 3.4, 3.4), pit * CFrame.new(-2, -0.9, 0.5), "#EEF3F7", M.Snow, BALL)
		local horn = pit * CFrame.new(1.2, 1.4, 0.3) * CFrame.Angles(0, math.rad(20), math.rad(38))
		part(model, Vector3.new(2.6, 0.6, 0.6), horn, "#3A2A1E", M.Wood, CYLINDER)
		part(model, Vector3.new(0.7, 1.1, 1.1), horn * CFrame.new(1.5, 0, 0), "#3A2A1E", M.Wood, CYLINDER)
		part(model, Vector3.new(0.25, 0.8, 0.8), horn * CFrame.new(0.5, 0, 0), "#8A6A3A", M.Metal, CYLINDER)
		local post = pit * CFrame.new(-1.6, 1.6, -0.4) * CFrame.Angles(0, 0, math.rad(24))
		part(model, Vector3.new(0.35, 2.6, 0.35), post, "#5A4632", M.Wood)
	end,
	-- the stone with the Watch's runes at the colossus's foot (the rubbing is pinned to the same stone)
	runeStone = function(model, base)
		local stone = base * CFrame.new(0, 0, -1.4)
		part(model, Vector3.new(1.76, 1.18, 0.78), stone * CFrame.new(0, 0.59, 0), "#8E9CA8", M.Slate)
		for k = 0, 4 do
			local rune = stone * CFrame.new(-0.6 + k * 0.3, 0.72, 0.4)
			part(model, Vector3.new(0.06, 0.5, 0.04), rune, "#9FE0FF", M.Neon)
			part(
				model,
				Vector3.new(0.06, 0.24, 0.04),
				rune * CFrame.new(0.06, 0.1, 0) * CFrame.Angles(0, 0, math.rad(if k % 2 == 0 then 45 else -45)),
				"#9FE0FF",
				M.Neon
			)
		end
	end,
	-- a dead knight's shield hung on a post before the Watch's wall; taken down, it leans against the post's foot
	shieldHung = function(model, base)
		local post = base * CFrame.new(0, 0, -2.6)
		part(model, Vector3.new(0.4, 5, 0.4), post * CFrame.new(0, 2.5, 0), "#4A4E56", M.Wood)
		part(model, Vector3.new(1.6, 0.3, 0.3), post * CFrame.new(0, 4.7, 0), "#4A4E56", M.Wood)
		shield(model, post * CFrame.new(0, 3.4, 0.36))
	end,
	shieldDown = function(model, base)
		local post = base * CFrame.new(0, 0, -2.6)
		part(model, Vector3.new(0.4, 5, 0.4), post * CFrame.new(0, 2.5, 0), "#4A4E56", M.Wood)
		part(model, Vector3.new(1.6, 0.3, 0.3), post * CFrame.new(0, 4.7, 0), "#4A4E56", M.Wood)
		shield(model, post * CFrame.new(0.5, 1.2, 0.75) * CFrame.Angles(math.rad(-18), 0, 0))
	end,
	-- traces of `track` objectives
	footprints = function(model, base)
		for k = 0, 7 do
			local side = if k % 2 == 0 then -0.45 else 0.45
			local at = base * CFrame.new(side + math.sin(k * 0.5) * 0.5, 0.05, 3.4 - k * 1.1)
			part(model, Vector3.new(0.55, 0.1, 0.8), at, "#2E2A28", M.Slate, nil, 0.25)
			part(model, Vector3.new(0.45, 0.1, 0.35), at * CFrame.new(0, 0, 0.7), "#2E2A28", M.Slate, nil, 0.25)
		end
	end,
	oilDrops = function(model, base)
		for k = 0, 6 do
			local r = 0.5 + (k * 5 % 4) * 0.22
			part(
				model,
				Vector3.new(0.08, r, r),
				base * CFrame.new(math.sin(k * 1.7) * 0.7, 0.06, 3 - k) * UP,
				"#D9A23A",
				M.Glass,
				CYLINDER,
				0.1
			)
		end
	end,
	-- Mira's mark: a ring of dark thorns with a red rose in it, on a flat stone
	thornRose = function(model, base)
		local at = base * CFrame.new(0, 0.2, 0)
		part(model, Vector3.new(0.4, 2.4, 2.4), at * UP, "#7A808A", M.Slate, CYLINDER)
		for k = 0, 8 do
			part(
				model,
				Vector3.new(0.12, 0.14, 0.75),
				at
					* CFrame.Angles(0, k / 9 * math.pi * 2, 0)
					* CFrame.new(0.8, 0.26, 0)
					* CFrame.Angles(0, math.rad(if k % 2 == 0 then 18 else -18), 0),
				"#2A2024",
				M.Wood
			)
		end
		for k = 0, 4 do
			part(
				model,
				Vector3.new(0.42, 0.24, 0.42),
				at * CFrame.Angles(0, k / 5 * math.pi * 2, 0) * CFrame.new(0.24, 0.32, 0),
				"#B3262E",
				M.Fabric,
				nil
			)
		end
	end,
}

QuestThings.BUILDERS = BUILDERS

function QuestThings.build(kind: string, model: Model, base: CFrame)
	local builder = BUILDERS[kind]
	if builder then
		builder(model, base)
	end
end

return QuestThings
