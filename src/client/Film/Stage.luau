--!strict
-- The figures of a film scene on this client (Data/FilmScenes, 2026-12-25): clones of the bodies the server built
-- (ReplicatedStorage.VaelthornFilmCast, Admin/FilmStage), set on mounts and followed by pets here, moved every frame by
-- the action's clock (Logic/FilmStage.at), so every take of a scene shows the same action from another side and the
-- movement is as smooth as the picture (nothing of it comes over the network). A figure is an anchored root whose
-- joints play the game's own idle, walk and run clips; the tag FilmShots.ACTOR_TAG gives it the living layer and the
-- rider's pose (AnimationController), casts go through VfxController.Preview like the actors' of /film actors. Feet stand on
-- what a ray finds under them. Everything lives in Workspace.VaelthornFilmStage of this client only.

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local CosmeticLook = require(Shared.Util.CosmeticLook)
local FilmScenes = require(Shared.Data.FilmScenes)
local FilmShots = require(Shared.Data.FilmShots)
local Locomotion = require(Shared.Data.Locomotion)
local Log = require(Shared.Util.Log)
local MapTerrain = require(Shared.Logic.MapTerrain)
local Maps = require(Shared.Data.Maps)
local MountLook = require(Shared.Util.MountLook)
local StageLogic = require(Shared.Logic.FilmStage)

local log = Log.new("FilmStage")

local Stage = {}
Stage.__index = Stage

local FOLDER = "VaelthornFilmStage"
local CAST_FOLDER = "VaelthornFilmCast"
local PET_FOLDER = "VaelthornPets"
local BUILD_TIMEOUT = 60 -- seconds the server may take to build the bodies
local AWAY = 600 -- studs up: where a figure waits that is not in the picture now
local RAY_UP = 7 -- studs over the feet the ground ray starts from (a stair, a kerb), and its length
local RAY_LENGTH = 40
local CHASE_FROM = 6 -- studs a boss may leave a figure's place before it follows
local CHASE_SPEED = 17
local BODY_SHARE = 0.3 -- of a boss's height: how far its body reaches from its middle
local FEET_RATE = 14 -- per second: how fast the feet follow the ground (no steps in the picture)
local KEY_COLOR = Color3.fromRGB(255, 232, 205) -- of the light over a hero in a dark land
local TURN_RATE = 9 -- and the body its new way

type Clips = { idle: AnimationTrack?, walk: AnimationTrack?, run: AnimationTrack? }

type Runtime = {
	figure: FilmScenes.Figure,
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	half: number, -- studs from the feet to the root
	clips: Clips,
	pet: Model?,
	feet: number?, -- world height
	yaw: Vector3?,
	spot: Vector3?, -- a boss scene: where it stands
	stepping: boolean, -- and whether it runs after the boss to its place
	shown: boolean,
	burst: boolean, -- its aura is due to come up at once
	turns: boolean,
}

type Deps = { VfxController: any, AnimationController: any }

export type Stage = typeof(setmetatable(
	{} :: {
		scene: FilmScenes.Scene,
		deps: Deps,
		folder: Folder,
		figures: { [number]: Runtime },
		offset: Vector3,
		time: number,
		boss: Model?,
		params: RaycastParams,
		ownerFeet: number,
		bossRadius: number,
		calm: boolean, -- a boss's portrait: nobody else in the picture
		win: boolean, -- a `win` take, from the action's second `began`
		began: number,
		bossWay: Vector3, -- from the boss to the owner's character as the take began
	},
	Stage
))

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

local function clip(animator: Animator, id: string, priority: Enum.AnimationPriority): AnimationTrack?
	local animation = Instance.new("Animation")
	animation.AnimationId = id
	local ok, track = pcall(function()
		return animator:LoadAnimation(animation)
	end)
	if not ok or not track then
		return nil
	end
	track.Priority = priority
	track.Looped = true
	return track
end

-- The rider on its mount, the way MountService does it for a player.
local function saddle(model: Model, humanoid: Humanoid, root: BasePart, kit: FilmScenes.Kit)
	local id = kit.mount
	if not id then
		return
	end
	local mount, seat = MountLook.build(id, root.Size.Y / 2, { skin = kit.skin })
	local primary = mount and mount.PrimaryPart
	if not mount or not seat or not primary then
		return
	end
	mount:PivotTo(root.CFrame * CFrame.new(seat.offset[1], seat.offset[2], seat.offset[3]))
	if mount:GetAttribute("MountRig") == "static" then
		for _, part in mount:GetDescendants() do
			if part:IsA("BasePart") and part ~= primary then
				local hold = Instance.new("WeldConstraint")
				hold.Part0 = primary
				hold.Part1 = part
				hold.Parent = part
			end
		end
	end
	local weld = Instance.new("Weld")
	weld.Name = "MountWeld"
	weld.Part0 = root
	weld.Part1 = primary
	weld.C0 = root.CFrame:ToObjectSpace(primary.CFrame)
	weld.Parent = mount
	mount.Parent = model
	humanoid.HipHeight = seat.hipHeight
	model:SetAttribute("Mount", id)
end

function Stage.new(scene: FilmScenes.Scene, deps: Deps): Stage
	local old = Workspace:FindFirstChild(FOLDER)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = FOLDER
	folder.Parent = Workspace
	local map = if scene.map then Maps.get(scene.map) else nil
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.RespectCanCollide = true
	params.IgnoreWater = true
	return setmetatable({
		scene = scene,
		deps = deps,
		folder = folder,
		figures = {},
		offset = if map then Vector3.new(map.offset.x, map.offset.y, map.offset.z) else Vector3.zero,
		time = 0,
		boss = nil,
		params = params,
		ownerFeet = 0,
		bossRadius = 3,
		calm = false,
		win = false,
		began = 0,
		bossWay = Vector3.zAxis,
	}, Stage)
end

-- Clones the bodies once the server has built them and loads their pictures. `alive` false ends the wait.
function Stage.Load(self: Stage, alive: () -> boolean)
	local figures = StageLogic.figures(self.scene)
	local deadline = os.clock() + BUILD_TIMEOUT
	local cast: Instance? = nil
	while alive() and os.clock() < deadline do
		cast = ReplicatedStorage:FindFirstChild(CAST_FOLDER)
		if cast and cast:GetAttribute("Scene") == self.scene.id and cast:GetAttribute("Ready") == true then
			break
		end
		cast = nil
		task.wait(0.1)
	end
	if not cast then
		log:warn("scene %s: the figures did not come", self.scene.id)
		return
	end
	local pets = Workspace:FindFirstChild(PET_FOLDER)
	for i, figure in figures do
		local body = cast:FindFirstChild(tostring(i))
		if body and body:IsA("Model") then
			local model = body:Clone()
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			if humanoid and root then
				model.Name = `FilmFigure_{i}`
				humanoid.EvaluateStateMachine = false -- its root is moved by hand
				-- the whole body, not its root alone: outside the Workspace no joint takes the rest along
				model.PrimaryPart = root
				model:PivotTo(CFrame.new(self.offset + Vector3.new(0, AWAY, 0)) * root.PivotOffset)
				saddle(model, humanoid, root, figure.kit)
				model.Parent = self.folder
				CollectionService:AddTag(model, FilmShots.ACTOR_TAG)
				local animator = humanoid:FindFirstChildOfClass("Animator")
				if not animator then
					local made = Instance.new("Animator")
					made.Parent = humanoid
					animator = made
				end
				local clips: Clips = {
					idle = clip(animator :: Animator, Locomotion.clips.idle, Enum.AnimationPriority.Idle),
					walk = clip(animator :: Animator, Locomotion.clips.walk, Enum.AnimationPriority.Movement),
					run = clip(animator :: Animator, Locomotion.clips.run, Enum.AnimationPriority.Movement),
				}
				if clips.idle then
					clips.idle:Play(0)
					clips.idle.TimePosition = i * 0.37 % math.max(clips.idle.Length, 0.1) -- nobody breathes in step
				end
				if self.scene.key and figure.hero then
					local at = Instance.new("Attachment")
					at.Name = "FilmKey"
					at.Position = Vector3.new(0, 6, 0)
					local light = Instance.new("PointLight")
					light.Color = KEY_COLOR
					light.Range = 26
					light.Brightness = 1.6
					light.Shadows = false
					light.Parent = at
					at.Parent = root
				end
				local pet: Model? = nil
				if figure.kit.pet and pets then
					pet = CosmeticLook.buildPet(figure.kit.pet)
					if pet then
						pet.Name = `FilmPet_{i}`
						pet:SetAttribute("PetId", figure.kit.pet)
						local owner = Instance.new("ObjectValue")
						owner.Name = "FilmOwner" -- PetController follows it instead of a player
						owner.Value = model
						owner.Parent = pet
						pet:PivotTo(root.CFrame)
						pet.Parent = pets
					end
				end
				self.figures[i] = {
					figure = figure,
					model = model,
					humanoid = humanoid,
					root = root,
					half = humanoid.HipHeight + root.Size.Y / 2,
					clips = clips,
					pet = pet,
					feet = nil,
					yaw = nil,
					spot = nil,
					stepping = false,
					shown = false,
					burst = false,
					turns = StageLogic.turns(self.scene, figure),
				}
			else
				model:Destroy()
			end
		else
			log:warn("scene %s: figure %d is missing", self.scene.id, i)
		end
	end
	local loaded = false
	task.spawn(function()
		pcall(function()
			ContentProvider:PreloadAsync({ self.folder })
		end)
		loaded = true
	end)
	local limit = os.clock() + FilmScenes.LOAD
	while alive() and not loaded and os.clock() < limit do
		task.wait(0.1)
	end
end

local function groundUnder(self: Stage, x: number, z: number, from: number): number?
	local hit = Workspace:Raycast(Vector3.new(x, from + RAY_UP, z), Vector3.new(0, -RAY_LENGTH, 0), self.params)
	return if hit then hit.Position.Y else nil
end

-- The ground of a map-local point: the map's own height, then what stands on it.
function Stage.Ground(self: Stage, x: number, z: number): number
	local mapId = self.scene.map
	local height = if mapId then MapTerrain.height(mapId, x, z) else nil
	local from = if height then self.offset.Y + height else self.ownerFeet
	return groundUnder(self, self.offset.X + x, self.offset.Z + z, from) or from
end

-- A boss scene: the place of a figure round the boss standing at `centre`.
local function roundBoss(self: Stage, one: Runtime, centre: Vector3): Vector3?
	local polar = one.figure.polar
	if not polar then
		return nil
	end
	local x, z = StageLogic.round(polar, self.bossRadius, self.bossWay.X, self.bossWay.Z)
	local abreast = if self.win and one.figure.hero then FilmScenes.WIN[table.find(self.figures, one) or 0] else nil
	if abreast then
		x, z = StageLogic.abreast(abreast, self.bossRadius, self.bossWay.X, self.bossWay.Z)
	end
	return Vector3.new(centre.X + x, self.ownerFeet, centre.Z + z)
end

-- Before a take: the action goes to second `time`; a boss scene puts everyone round the boss as it stands now.
-- `owner` = the feet of the owner's character (hidden there).
function Stage.Place(self: Stage, time: number, owner: Vector3, boss: Model?, win: boolean?, calm: boolean?)
	self.win = win == true
	self.calm = calm == true
	self.began = time
	self.time = time
	self.boss = boss
	self.ownerFeet = owner.Y
	local ignore: { Instance } = { self.folder }
	for _, name in { "Monsters", PET_FOLDER, "Vaelthorn_CombatFx" } do
		local found = Workspace:FindFirstChild(name)
		if found then
			table.insert(ignore, found)
		end
	end
	for _, player in game:GetService("Players"):GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	self.params.FilterDescendantsInstances = ignore
	local centre: Vector3? = if boss then boss:GetPivot().Position else nil
	local bossRoot = if boss then boss:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	-- its hitbox is slimmer than its body: a hero at the hitbox's edge stood under the dragon
	self.bossRadius = if boss and bossRoot
		then math.max(bossRoot.Size.X / 2, bossRoot.Size.Z / 2, boss:GetExtentsSize().Y * BODY_SHARE)
		else 3
	local way = if centre then flat(owner - centre) else Vector3.zAxis
	self.bossWay = if way.Magnitude > 0.5 then way.Unit else Vector3.zAxis
	for _, one in self.figures do
		one.feet = nil
		one.yaw = nil
		one.shown = false
		one.stepping = false
		one.spot = if centre then roundBoss(self, one, centre) else nil
	end
	self:Step(0, time)
end

local function play(track: AnimationTrack?, speed: number?)
	if not track then
		return
	end
	if speed then
		if not track.IsPlaying then
			track:Play(0.2)
		end
		track:AdjustSpeed(speed)
	elseif track.IsPlaying then
		track:Stop(0.2)
	end
end

-- A living monster of pack `n`, the one nearest `at`.
local function prey(n: number, at: Vector3): Model?
	local folder = Workspace:FindFirstChild("Monsters")
	local best: Model? = nil
	local near = math.huge
	for _, model in if folder then folder:GetChildren() else {} do
		if model:IsA("Model") and model:GetAttribute(FilmScenes.TAG_PACK) == n then
			local distance = (model:GetPivot().Position - at).Magnitude
			local hp = model:GetAttribute("Hp")
			if distance < near and (type(hp) ~= "number" or hp > 0) then
				best, near = model, distance
			end
		end
	end
	return best
end

local function cast(self: Stage, one: Runtime, c: FilmScenes.Cast)
	local target: Model? = nil
	if c.boss then
		target = self.boss
	elseif c.pack then
		target = prey(c.pack, one.root.Position)
		if not target then
			return -- nobody left to strike
		end
	end
	local ally = if c.ally and self.figures[c.ally] then self.figures[c.ally].model else nil
	self.deps.VfxController.Preview(one.model, c.skill, target, ally)
end

-- An aura switched on far away has emitted nothing yet, and its great sign comes once in four seconds: all of it at once.
local function burst(model: Model)
	for _, item in model:GetDescendants() do
		if item:IsA("ParticleEmitter") and item.Name == CosmeticLook.AURA_NAME then
			local life = (item.Lifetime.Min + item.Lifetime.Max) / 2
			item:Emit(math.clamp(math.floor(item.Rate * life * 0.6), 1, 30))
		end
	end
end

-- The next frame: the action runs `dt` further (or jumps to `time`), everyone moves, casts and emotes come due.
function Stage.Step(self: Stage, dt: number, time: number?)
	local before = self.time
	local now = time or before + dt
	self.time = now
	for i, one in self.figures do
		local figure = one.figure
		local shown = not self.calm and StageLogic.visible(figure, now)
		if not shown then
			if one.shown or time then
				one.root.CFrame = CFrame.new(self.offset + Vector3.new(0, AWAY, 0))
				one.root.AssemblyLinearVelocity = Vector3.zero
				one.feet = nil
				one.yaw = nil
			end
			one.shown = false
			continue
		end
		local x: number, z: number, way: Vector3, speed: number
		if one.spot then
			local boss = self.boss
			local centre = if boss and boss.Parent then boss:GetPivot().Position else nil
			local goal = if centre and not self.win then roundBoss(self, one, centre) else nil
			local left = if goal then flat(goal - one.spot) else Vector3.zero
			-- the boss walked away: the figure runs after it to its place, then stands and strikes again
			if left.Magnitude > CHASE_FROM then
				one.stepping = true
			elseif left.Magnitude < 0.5 then
				one.stepping = false
			end
			speed = 0
			local to = if self.win then -self.bossWay elseif centre then flat(centre - one.spot) else Vector3.zero
			if one.stepping and dt > 0 then
				speed = CHASE_SPEED
				one.spot += left.Unit * math.min(left.Magnitude, CHASE_SPEED * dt)
				to = left
			end
			local stand = one.spot :: Vector3
			x, z = stand.X, stand.Z
			way = if to.Magnitude > 0.5 then to.Unit else one.yaw or -Vector3.zAxis
		elseif #figure.path > 0 then
			local pose = StageLogic.at(figure, now, one.turns)
			x, z, speed = self.offset.X + pose.x, self.offset.Z + pose.z, pose.speed
			way = Vector3.new(pose.dx, 0, pose.dz)
		else
			continue
		end
		-- the feet: found anew on the first frame, then eased along the ground
		local feet = one.feet
		if feet then
			local ground = groundUnder(self, x, z, feet) or feet
			feet += (ground - feet) * (1 - math.exp(-dt * FEET_RATE))
		elseif one.spot then
			feet = groundUnder(self, x, z, self.ownerFeet) or self.ownerFeet
		else
			feet = self:Ground(x - self.offset.X, z - self.offset.Z)
		end
		one.feet = feet
		local yaw = one.yaw
		if yaw and dt > 0 then
			local mixed = yaw:Lerp(way, 1 - math.exp(-dt * TURN_RATE))
			way = if mixed.Magnitude > 0.05 then mixed.Unit else way
		end
		one.yaw = way
		local first = not one.shown
		one.shown = true
		local at = Vector3.new(x, feet :: number + one.half, z)
		one.root.CFrame = CFrame.lookAt(at, at + way)
		one.root.AssemblyLinearVelocity = way * speed -- what the gait, the living layer and the rider read
		-- the legs: on a mount the rider's pose takes them
		local walking = speed > 0.5 and not figure.kit.mount
		local running = walking and speed >= (Locomotion.blend.walkUntil + Locomotion.blend.runFrom) / 2
		play(one.clips.walk, if walking and not running then speed / Locomotion.stride.walk else nil)
		play(one.clips.run, if running then speed / Locomotion.stride.run else nil)
		if one.burst then
			one.burst = false
			burst(one.model)
		elseif first and figure.kit.aura then
			one.burst = true -- on the next frame: what it emits starts where it stands now
		end
		if not time and self.win then
			local at = StageLogic.cheers(self.began, i)
			if figure.hero and at > before and at <= now then
				self.deps.AnimationController.Emote(one.model, "cheer")
			end
		elseif not time and not self.calm then
			for _, c in StageLogic.due(figure, before, now) do
				cast(self, one, c)
			end
			for _, e in figure.emotes do
				if e.at > before and e.at <= now then
					self.deps.AnimationController.Emote(one.model, e.id)
				end
			end
		end
	end
end

-- Where figure `i` is (its root) and its way; the first hero in the picture without `i`.
function Stage.Focus(self: Stage): (Vector3?, Vector3)
	for i = 1, #self.scene.heroes do
		local one = self.figures[i]
		if one and one.shown then
			return one.root.Position, one.yaw or -Vector3.zAxis
		end
	end
	return nil, -Vector3.zAxis
end

-- The middle of the heroes in the picture and their way to the boss (a boss scene's "party" cameras).
function Stage.Party(self: Stage): (Vector3?, Vector3)
	local sum, n = Vector3.zero, 0
	for i = 1, #self.scene.heroes do
		local one = self.figures[i]
		if one and one.shown then
			sum += one.root.Position
			n += 1
		end
	end
	return if n > 0 then sum / n else nil, -self.bossWay
end

-- The hero a blow of `attacker` lands on: mostly the nearest one, now and then another (a boss's wide attacks).
function Stage.Struck(self: Stage, attacker: Model?): Model?
	local from = if attacker then attacker:GetPivot().Position else nil
	local near: Model? = nil
	local best = math.huge
	local shown: { Model } = {}
	for i = 1, #self.scene.heroes do
		local one = self.figures[i]
		if one and one.shown then
			table.insert(shown, one.model)
			local away = if from then flat(one.root.Position - from).Magnitude else i
			if away < best then
				near, best = one.model, away
			end
		end
	end
	if #shown > 1 and math.random() < FilmScenes.TAKEN_OTHER then
		return shown[math.random(#shown)]
	end
	return near
end

function Stage.Destroy(self: Stage)
	for _, one in self.figures do
		if one.pet then
			one.pet:Destroy()
		end
	end
	table.clear(self.figures)
	self.folder:Destroy()
end

return Stage
