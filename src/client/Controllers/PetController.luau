--!strict
-- Pets (DESIGN §22): the server spawns anchored pet models in Workspace.VaelthornPets (attribute OwnerId)
-- and never moves them; every client moves every pet locally each frame, so following is smooth for the
-- owner and for everyone else. Flying pets (attribute Flies, from Data/Cosmetics) hover higher and bob.
-- S24: pets are anchored Anatomy looks (Util/CosmeticLook.buildPet); parts with a Role attribute move by CFrame
-- around their Pivot: "flap" wings beat, "orbit" sparks circle, "tail" wags. PetLift = height of the model's pivot
-- above the pet's feet.
-- Owner 2026-12-08 (POPRAWKI1 #13: pets half in the ground and stiff): a walker stands on the ground under it (a
-- downward ray that only sees collidable parts and terrain, so slopes, rocks and bridges hold it), leans a little
-- with the slope, and is no longer glued to one spot at the owner's side: while the owner moves it trots after them
-- (faster when left behind), once they stand still it ambles round them (Logic/PetWander: points of a ring, a pause,
-- a look at the owner or aside, on again), breathes while it stands and wags faster on the move. Flyers do the same
-- at shoulder height. Each client keeps its own pet minds (cosmetic, nothing on the server).
-- Owner 2026-12-11 (pets remade in Blender, tools/pets): a skinned pet (attribute PetModel) moves its bones by
-- client/Anim/PetRig (Logic/PetMotion: gaits by its pace, a sit after standing, wingbeats, a frog's hops, blinking):
-- it stands on its feet (no whole-model hop or breath) and a flyer leans by its own motion. Far from the camera the
-- bones are updated less often (ANIM_MID, ANIM_FAR) and not at all beyond ANIM_OFF.
-- Owner 2026-12-15 (pets variant A, PetService): a fighting pet runs to the monster named by its model's PetTarget
-- (melee pets to Data/PetCombat STYLE reach, ranged ones keep their place by the owner) and on every new PetStrike hops
-- at it with a small flash (ranged: a short beam), larger for a skill (PetSkill). The damage is the server's.
-- 2026-12-24: a pet with a `breath` (the dragon) puffs smoke now and then, near the camera only (Vfx/PetBreath).
-- D1 (2026-12-22): the pets grew (Data/PetRigs `scale`): each keeps the gap it had to its owner, a stroll's ring and a
-- monster (Logic/PetWander.room), a flyer hovers with its middle where it was. Data/PetCombat is unchanged.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Library = require(script.Parent.Parent.Vfx.Library)
local PetBreath = require(script.Parent.Parent.Vfx.PetBreath)
local PetCombat = require(ReplicatedStorage.Shared.Data.PetCombat)
local PetWindow = require(script.Parent.Parent.UI.Screens.PetWindow)
local PetRig = require(script.Parent.Parent.Anim.PetRig)
local PetWander = require(ReplicatedStorage.Shared.Logic.PetWander)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
local WardrobeStart = require(script.Parent.Parent.UI.WardrobeStart)

local PetController = {
	Name = "PetController",
	Deps = { "WindowManager" },
}

-- owner 2026-12-15 (pets variant A): the pet window (the HUD's pet ring, the wardrobe's pet tab)
function PetController.Init(registry)
	local WindowManager = registry.Get("WindowManager")
	WindowManager.Register({
		id = "pet",
		titleKey = "window.pet.title",
		size = Vector2.new(440, 370), -- small: it never hides much of the world (owner 2026-12-15)
		build = function(windowScope: any)
			return PetWindow(windowScope, {
				ChangePet = function()
					WardrobeStart.kind = "pet"
					WindowManager.Close("wardrobe")
					WindowManager.Open("wardrobe")
				end,
			})
		end,
	})
end

local FOLLOW_OFFSET = Vector3.new(2.6, 0, 2.4) -- the owner's back right, in the owner's space (plus the pet's room)
local TELEPORT_DISTANCE = 60
local ANIMATED = { flap = true, orbit = true, tail = true }
-- skinned pets: studs from the camera beyond which the bones update ANIM_MID_RATE and ANIM_FAR_RATE times a second, and
-- not at all
local ANIM_MID, ANIM_MID_RATE = 45, 30 -- (a wolf's bones take about 0.15 ms an update)
local ANIM_FAR = 90
local ANIM_FAR_RATE = 15
local ANIM_OFF = 220
-- 2026-12-24 (lag): beyond ANIM_OFF a pet moves as a whole FAR_RATE times a second; a pet that stands (within
-- GROUND_SAME studs) asks for the ground under it again only after GROUND_AGAIN seconds
local FAR_RATE = 12
local GROUND_AGAIN, GROUND_SAME = 0.25, 0.03

local MOVE = {
	ownerMoving = 1.2, -- studs/s: above this the owner counts as moving
	walk = 4.2, -- stroll speed (studs/s)
	flyWalk = 5.5,
	followGain = 3.2, -- follow speed per stud of distance to the spot
	followMin = 8, -- the follow speed never caps below this
	cap = 70,
	accel = 8, -- velocity smoothing per second
	turnMoving = 7, -- radians/s
	turnIdle = 3,
	hopPerSpeed = 0.035, -- trot hop height per stud/s
	hopMax = 0.3,
	strideLength = 0.6, -- studs per hop
	breath = 0.025, -- idle up/down
	slopeLean = 0.55, -- 0 = upright, 1 = fully along the ground's normal
	hover = 4.8, -- flyers above the ground
	hoverBob = 0.35,
	flyPitch = 0.022, -- forward pitch per stud/s of a flyer
	flyPitchMax = 0.3,
	rayUp = 4, -- the ground ray starts this far above the higher of the owner's feet and the pet
	rayDown = 18,
	maxStep = 2.5, -- a stroll point may lie at most this far above or below the owner's feet
}

type Moving = { part: BasePart, rest: CFrame, pivot: Vector3, role: string, side: number, phase: number, amp: number }

type PetState = {
	brain: PetWander.Brain,
	x: number,
	z: number,
	y: number, -- smoothed ground height under the pet
	vx: number,
	vz: number,
	yaw: number,
	up: Vector3,
	stride: number,
	wag: number,
	phase: number,
	ownerAt: Vector3?,
	ownerSpeed: number,
	still: number, -- seconds without moving (a skinned pet sits after a while)
	shownYaw: number, -- the yaw of the last frame (the turn rate of a skinned pet's motion)
	animAt: number, -- the clock of the bones' last update
	strike: number, -- the last PetStrike seen
	leap: number, -- seconds left of the strike hop
	room: PetWander.Room, -- what its size takes more (none for a rigid look)
	tuning: PetWander.Tuning,
	owed: number, -- seconds not lived yet (a far pet, FAR_RATE)
	under: { x: number, z: number, at: number, y: number?, normal: Vector3 }?, -- the last look for the ground
}

-- the fight look (owner 2026-12-15)
local FIGHT = {
	leap = 0.32, -- seconds of the strike hop
	leapHeight = 1.4,
	meleeGap = 2.2, -- studs a melee pet stands short of its reach from the monster's centre
	followRange = 40, -- a target farther from the owner is ignored (the server's leash is 30)
	flash = 1.6,
	skillFlash = 3,
}

-- The monster model with attribute EntityId == id (cached until it leaves).
local targetCache: { [string]: Model } = {}
local missing: { [string]: number } = {} -- the clock of a search that found none: again after MISSING_AGAIN
local MISSING_AGAIN = 0.25
local function monsterModel(id: string): Model?
	local cached = targetCache[id]
	if cached and cached.Parent then
		return cached
	end
	targetCache[id] = nil
	local now = os.clock()
	if now - (missing[id] or -math.huge) < MISSING_AGAIN then
		return nil
	end
	local folder = Workspace:FindFirstChild("Monsters")
	if not folder then
		return nil
	end
	for _, child in folder:GetChildren() do
		if child:IsA("Model") and child:GetAttribute("EntityId") == id then
			targetCache[id] = child
			missing[id] = nil
			return child
		end
	end
	missing[id] = now
	return nil
end

local function wrap(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

local function yawOf(dx: number, dz: number): number
	return math.atan2(dx, dz)
end

function PetController.Start()
	-- the server makes the folder in CosmeticService.Start, after the whole world is built: on a fresh live server that
	-- can take longer than a minute, and a controller that gave up then left every pet standing where it was put
	local folder = Workspace:WaitForChild("VaelthornPets", math.huge)
	if not folder then
		return
	end
	local clock = 0
	local states: { [Instance]: PetState } = {}
	-- Rest offsets of the animated parts from the pet's pivot, captured before the first frame.
	local moving: { [Instance]: { Moving } } = {}
	-- the bones of the skinned pets (and the pets with a rigid look)
	local rigs: { [Instance]: PetRig.Rig } = {}
	local rigless: { [Instance]: boolean } = {}
	local breaths: { [Instance]: PetBreath.Breath } = {}
	folder.ChildRemoved:Connect(function(pet)
		states[pet] = nil
		moving[pet] = nil
		rigs[pet] = nil
		rigless[pet] = nil
		breaths[pet] = nil
	end)

	-- A bone rig that fails is dropped with one warning: the pet then follows as a whole model (never stands still).
	local function dropRig(pet: Model, err: any)
		warn(`[PetController] {pet:GetAttribute("PetModel")}: bones off ({err})`)
		rigs[pet] = nil
		rigless[pet] = true
		breaths[pet] = nil
	end

	local function rigOf(pet: Model): PetRig.Rig?
		local known = rigs[pet]
		if known or rigless[pet] then
			return known
		end
		if type(pet:GetAttribute("PetModel")) ~= "string" then
			rigless[pet] = true -- a rigid look
			return nil
		end
		if not pet.PrimaryPart then
			return nil -- still streaming in: again next frame
		end
		local made: PetRig.Rig? = nil
		local ok, err = pcall(function()
			made = PetRig.new(pet, Rng.seedOf(pet.Name) + (pet:GetAttribute("OwnerId") :: number? or 0))
		end)
		if not ok then
			dropRig(pet, err)
			return nil
		end
		if made then
			rigs[pet] = made
			breaths[pet] = PetBreath.new(pet, made) :: any
		else
			rigless[pet] = true
		end
		return made
	end

	-- The ground ray sees terrain and collidable parts only (no grass, leaves, loot, effects), never people or pets.
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.RespectCanCollide = true
	params.IgnoreWater = false
	local sightParams = RaycastParams.new()
	sightParams.FilterType = Enum.RaycastFilterType.Exclude
	sightParams.RespectCanCollide = true
	sightParams.IgnoreWater = true
	local filterAge = math.huge
	local function refreshFilter()
		local list: { Instance } = { folder }
		local monsters = Workspace:FindFirstChild("Monsters")
		if monsters then
			table.insert(list, monsters)
		end
		for _, player in Players:GetPlayers() do
			if player.Character then
				table.insert(list, player.Character)
			end
		end
		params.FilterDescendantsInstances = list
		sightParams.FilterDescendantsInstances = list
		filterAge = 0
		table.clear(missing)
	end

	-- Ground height and normal under (x, z), looking down from `from` (world Y). Nil over a void.
	local function ground(x: number, z: number, from: number): (number?, Vector3, boolean)
		local hit = Workspace:Raycast(Vector3.new(x, from, z), Vector3.new(0, -(MOVE.rayUp + MOVE.rayDown), 0), params)
		if not hit then
			return nil, Vector3.yAxis, false
		end
		return hit.Position.Y, hit.Normal, hit.Material == Enum.Material.Water
	end

	local function movingOf(pet: Model): { Moving }
		local list = moving[pet]
		if list then
			return list
		end
		local found: { Moving } = {}
		local pivot = pet:GetPivot()
		for _, part in pet:GetDescendants() do
			local role = part:GetAttribute("Role")
			if part:IsA("BasePart") and type(role) == "string" and ANIMATED[role] then
				local at = part:GetAttribute("Pivot")
				table.insert(found, {
					part = part,
					rest = pivot:ToObjectSpace(part.CFrame),
					pivot = if typeof(at) == "Vector3" then at else pivot:PointToObjectSpace(part.Position),
					role = role,
					side = (part:GetAttribute("Side") :: number?) or 0,
					phase = (part:GetAttribute("Phase") :: number?) or 0,
					amp = (part:GetAttribute("Amp") :: number?) or 1,
				})
			end
		end
		moving[pet] = found
		return found
	end

	local function stateOf(pet: Model, feetY: number): PetState
		local state = states[pet]
		if state then
			return state
		end
		local at = pet:GetPivot()
		local look = at.LookVector
		local seed = Rng.seedOf(pet.Name) + math.floor(os.clock() * 1000)
		local size, scale = pet:GetAttribute("PetSize"), pet:GetAttribute("PetRoom")
		local room = if typeof(size) == "Vector3" and type(scale) == "number"
			then PetWander.room(size.X, size.Y, size.Z, scale)
			else PetWander.room(0, 0, 0, 1)
		local created: PetState = {
			brain = PetWander.new(seed),
			x = at.Position.X,
			z = at.Position.Z,
			y = feetY,
			vx = 0,
			vz = 0,
			yaw = yawOf(look.X, look.Z),
			up = Vector3.yAxis,
			stride = 0,
			wag = 0,
			phase = (seed % 1000) / 1000 * math.pi * 2,
			ownerAt = nil,
			ownerSpeed = 0,
			still = 0,
			shownYaw = yawOf(look.X, look.Z),
			animAt = 0,
			strike = (pet:GetAttribute("PetStrike") :: number?) or 0,
			leap = 0,
			room = room,
			tuning = PetWander.tuned(room),
			owed = 0,
			under = nil,
		}
		states[pet] = created
		return created
	end

	RunService.RenderStepped:Connect(function(frameDt)
		clock += frameDt
		filterAge += frameDt
		local camera = Workspace.CurrentCamera
		local eye = if camera then camera.CFrame.Position else nil
		if filterAge > 1 then
			refreshFilter()
		end
		for _, pet in folder:GetChildren() do
			if not pet:IsA("Model") then
				continue
			end
			local owner = Players:GetPlayerByUserId(pet:GetAttribute("OwnerId") :: number? or 0)
			-- the pet of a film figure (client/Film/Stage) follows the figure
			local film = pet:FindFirstChild("FilmOwner")
			local character = if film and film:IsA("ObjectValue")
				then film.Value :: Model?
				else owner and owner.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not root then
				continue
			end
			local flying = pet:GetAttribute("Flies") == true
			local rig = rigOf(pet)
			local humanoid = (character :: Model):FindFirstChildOfClass("Humanoid")
			local ownerFeet = root.Position.Y - (root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 2))
			local liftAttr = pet:GetAttribute("PetLift")
			local lift = if type(liftAttr) == "number" then liftAttr else 0.6
			local state = stateOf(pet, ownerFeet)
			state.owed += frameDt
			if
				eye
				and state.owed < 1 / FAR_RATE
				and (eye - Vector3.new(state.x, state.y, state.z)).Magnitude > ANIM_OFF
			then
				continue
			end
			local dt = state.owed
			state.owed = 0

			-- the owner's ground speed (works mounted and for other players' replicated characters)
			local rootAt = root.Position
			local last = state.ownerAt
			local instant = if last
				then Vector3.new(rootAt.X - last.X, 0, rootAt.Z - last.Z).Magnitude / math.max(dt, 1e-3)
				else 0
			state.ownerAt = rootAt
			state.ownerSpeed += (instant - state.ownerSpeed) * math.min(1, dt * 8)
			local ownerMoving = state.ownerSpeed > MOVE.ownerMoving

			local follow = root.CFrame * CFrame.new(FOLLOW_OFFSET + Vector3.new(state.room.side, 0, state.room.along))
			local fx, fz = follow.Position.X, follow.Position.Z
			if Vector3.new(state.x - fx, 0, state.z - fz).Magnitude > TELEPORT_DISTANCE then
				state.x, state.z, state.vx, state.vz = fx, fz, 0, 0
				state.y = ownerFeet
				state.brain.mode = "follow"
			end

			-- a stroll point: ground near the owner's feet, not water, and the owner can see it
			local function valid(x: number, z: number): boolean
				local y, _, water = ground(x, z, ownerFeet + MOVE.rayUp)
				if not y or water or math.abs(y - ownerFeet) > MOVE.maxStep then
					return false
				end
				local eye = rootAt
				local to = Vector3.new(x, math.max(y + 1, eye.Y), z)
				return Workspace:Raycast(eye, to - eye, sightParams) == nil
			end
			local mode = PetWander.think(
				state.brain,
				dt,
				state.x,
				state.z,
				rootAt.X,
				rootAt.Z,
				ownerMoving,
				fx,
				fz,
				valid,
				state.tuning
			)

			-- owner 2026-12-15: the fight (PetService's attributes): a melee pet runs to the monster, then hops on a strike
			local petId = pet:GetAttribute("PetId")
			local style = if type(petId) == "string" then PetCombat.STYLE[petId] else nil
			local targetId = pet:GetAttribute("PetTarget")
			local target = if type(targetId) == "string" then monsterModel(targetId) else nil
			local targetAt = if target then target:GetPivot().Position else nil
			if
				targetAt
				and Vector3.new(targetAt.X - rootAt.X, 0, targetAt.Z - rootAt.Z).Magnitude > FIGHT.followRange
			then
				targetAt = nil
			end
			if targetAt and style and not style.ranged then
				local away = Vector3.new(state.x - targetAt.X, 0, state.z - targetAt.Z)
				-- (its nose as far from the monster as before, never out of the reach)
				local stand = math.clamp(style.reach - FIGHT.meleeGap + state.room.along, 1, style.reach)
				local dir = if away.Magnitude > 1e-3 then away.Unit else Vector3.xAxis
				state.brain.tx, state.brain.tz = targetAt.X + dir.X * stand, targetAt.Z + dir.Z * stand
				mode = "follow"
			end
			local strikeNo = pet:GetAttribute("PetStrike")
			if type(strikeNo) == "number" and strikeNo ~= state.strike then
				state.strike = strikeNo
				if targetAt then
					state.leap = FIGHT.leap
					local def = Cosmetics.get(if type(petId) == "string" then petId else "")
					local color = if def then Color3.fromHex(def.color) else Color3.new(1, 1, 1)
					local skill = pet:GetAttribute("PetSkill")
					local size = if skill == "basic" or skill == nil then FIGHT.flash else FIGHT.skillFlash
					local hitAt = targetAt + Vector3.new(0, 2, 0)
					-- an effect that fails never stops the pets' frame
					pcall(function()
						if style and style.ranged then
							Library.beam(pet:GetPivot().Position, hitAt, color, 0.25, 0.15)
						end
						Library.impactFlash(hitAt, size, color, { simple = true })
					end)
				end
			end

			-- speed towards the brain's target, slowing down on arrival
			local dx, dz = state.brain.tx - state.x, state.brain.tz - state.z
			local distance = math.sqrt(dx * dx + dz * dz)
			local speed = 0
			if mode == "follow" then
				local top = math.max(state.ownerSpeed * 1.25 + 2, MOVE.followMin)
				speed = math.min(distance * MOVE.followGain, top, MOVE.cap)
			elseif mode == "walk" then
				speed = math.min(if flying then MOVE.flyWalk else MOVE.walk, distance * 3)
			end
			local wantX, wantZ = 0, 0
			if distance > 1e-3 and speed > 0 then
				wantX, wantZ = dx / distance * speed, dz / distance * speed
			end
			local blend = math.min(1, dt * MOVE.accel)
			state.vx += (wantX - state.vx) * blend
			state.vz += (wantZ - state.vz) * blend
			local stepX, stepZ = state.vx * dt, state.vz * dt
			local step = math.sqrt(stepX * stepX + stepZ * stepZ)
			if step >= distance and distance > 0 and mode ~= "idle" then
				state.x, state.z = state.brain.tx, state.brain.tz
			else
				state.x += stepX
				state.z += stepZ
			end
			local pace = math.sqrt(state.vx * state.vx + state.vz * state.vz)

			-- feet on the ground: up at once, down smoothly (steps, slopes); over a void the owner's feet
			local under = state.under
			if
				not under
				or clock - under.at > GROUND_AGAIN
				or math.abs(state.x - under.x) + math.abs(state.z - under.z) > GROUND_SAME
			then
				local y, slope = ground(state.x, state.z, math.max(ownerFeet, state.y) + MOVE.rayUp)
				under = { x = state.x, z = state.z, at = clock, y = y, normal = slope }
				state.under = under
			end
			local groundY, normal = (under :: any).y :: number?, (under :: any).normal :: Vector3
			local targetY = groundY or ownerFeet
			if targetY > state.y then
				state.y = targetY
			else
				state.y += (targetY - state.y) * math.min(1, dt * 12)
			end

			-- facing: where it goes, else the owner (or the glance aside); turning is smoothed
			local wantYaw: number
			if targetAt and (pace <= 0.4 or state.leap > 0) then
				wantYaw = yawOf(targetAt.X - state.x, targetAt.Z - state.z)
			elseif pace > 0.4 then
				wantYaw = yawOf(state.vx, state.vz)
			else
				wantYaw = yawOf(rootAt.X - state.x, rootAt.Z - state.z) + state.brain.glance
			end
			local turn = (if pace > 0.4 then MOVE.turnMoving else MOVE.turnIdle) * dt
			state.yaw = wrap(state.yaw + math.clamp(wrap(wantYaw - state.yaw), -turn, turn))
			local face = Vector3.new(math.sin(state.yaw), 0, math.cos(state.yaw))

			local height: number
			local up: Vector3
			if flying then
				height = state.y + MOVE.hover - state.room.up + math.sin(clock * 2.5 + state.phase) * MOVE.hoverBob
				up = Vector3.yAxis
			else
				state.stride += pace * dt / MOVE.strideLength
				local hop = math.abs(math.sin(state.stride * math.pi)) * math.min(MOVE.hopMax, pace * MOVE.hopPerSpeed)
				local breath = if pace < 0.3 then (math.sin(clock * 2.2 + state.phase) + 1) * 0.5 * MOVE.breath else 0
				if rig then
					-- its legs step and its body bobs on the bones
					hop, breath = 0, 0
				end
				height = state.y + lift + hop + breath
				local lean = if groundY then normal:Lerp(Vector3.yAxis, 1 - MOVE.slopeLean).Unit else Vector3.yAxis
				state.up = state.up:Lerp(lean, math.min(1, dt * 10)).Unit
				up = state.up
			end
			if state.leap > 0 then
				state.leap = math.max(0, state.leap - dt)
				height += math.sin((1 - state.leap / FIGHT.leap) * math.pi) * FIGHT.leapHeight
			end
			local position = Vector3.new(state.x, height, state.z)
			-- keep the facing flat to the slope (lookAt fails when face and up are parallel, never the case here)
			local flatFace = (face - up * face:Dot(up)).Unit
			local look = CFrame.lookAt(position, position + flatFace, up)
			if flying and pace > 0.4 and not (rig and rig.flies) then
				look *= CFrame.Angles(-math.min(MOVE.flyPitchMax, pace * MOVE.flyPitch), 0, 0)
			end

			local parts = movingOf(pet)
			pet:PivotTo(look)
			if rig then
				-- the bones: the pace and the turn of this frame, how long it has stood; far away less often
				state.still = if pace < 0.3 then state.still + dt else 0
				local far = if eye then (eye - position).Magnitude else 0
				local since = clock - state.animAt
				local rate = if far < ANIM_MID then nil elseif far < ANIM_FAR then ANIM_MID_RATE else ANIM_FAR_RATE
				if far < ANIM_OFF and (not rate or since >= 0.9 / rate) then
					local turned = wrap(state.yaw - state.shownYaw)
					local input = {
						now = clock,
						dt = math.min(since, 0.25),
						speed = pace,
						yawRate = turned / math.max(since, 1e-3),
						still = state.still,
						snap = state.animAt == 0,
					}
					local ok, err = pcall(function()
						PetRig.step(rig, input)
					end)
					if not ok then
						dropRig(pet, err)
					end
					state.animAt = clock
					state.shownYaw = state.yaw
				end
				local breath = breaths[pet]
				if breath then
					PetBreath.step(breath, clock, camera)
				end
			end
			state.wag += dt * (1 + math.min(1.5, pace * 0.15))
			for _, m in parts do
				local turnPart: CFrame
				if m.role == "flap" then
					turnPart = CFrame.Angles(0, 0, m.side * math.sin(clock * 9 + m.phase * math.pi * 2) * 0.5 * m.amp)
				elseif m.role == "orbit" then
					turnPart = CFrame.Angles(0, (clock * 1.2 * m.amp) % (math.pi * 2), 0)
				else
					turnPart = CFrame.Angles(0, math.sin(state.wag * 5 + m.phase * math.pi * 2) * 0.35 * m.amp, 0)
				end
				m.part.CFrame = look * CFrame.new(m.pivot) * turnPart * CFrame.new(-m.pivot) * m.rest
			end
		end
	end)
end

return PetController
