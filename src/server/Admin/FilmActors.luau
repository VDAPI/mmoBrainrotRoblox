--!strict
-- Admin /film actors (PROMO-AKTORZY 2026-12-15; Data/FilmShots.actors, Logic/FilmActors), required from Admin/Film.
-- The owner records promo films alone in Roblox Player; the party scenes need other characters, so the server makes
-- "actors": figures built like a player's character (the class body and outfit of Util/AvatarBuild, the class weapon
-- of Util/WeaponBuild in mythic colour with a weapon effect, the attributes the name plates read: CharName, Level,
-- ClassId) driven by the server like a quest companion (Humanoid:MoveTo, server network owner, the companions'
-- collision group, the game's walk / idle clips played on the server's Animator). They are no players and no
-- entities: nothing is saved, no monster targets them, no remote takes them as a target. Tag ACTOR_TAG: the clients
-- give them a name plate (NameplateController) and the living layer (AnimationController).
-- Fight mode: round the nearest boss in their roles (FilmActors.roleSpot), facing it, casting their class's crew
-- skills in turn: the clients near play the real skill motion and pieces (AdminClient "film" { actorCast },
-- FilmController -> VfxController.Preview, the code of the skills window and AnimLab) and the leader's damage x
-- ACTOR_DAMAGE lands on the boss through CombatService.DealDamage (numbers, aggro and loot are the leader's). The healer
-- heals the leader or another actor now and then (looks only: the leader has /god). Line mode: a row beside the leader,
-- everyone in its class's emote ({ actorLine }). The actors go on `/film actors stop`, /film stop, the leader leaving
-- and after ACTOR_SECONDS.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage").Shared

local AvatarBuild = require(Shared.Util.AvatarBuild)
local BodyB = require(Shared.Util.BodyB)
local BodyGroups = require(Shared.Data.BodyGroups)
local Bosses = require(Shared.Data.Bosses)
local CharacterLook = require(Shared.Logic.CharacterLook)
local ClassLooks = require(Shared.Data.ClassLooks)
local Config = require(Shared.Config)
local CosmeticLook = require(Shared.Util.CosmeticLook)
local FilmActorsLogic = require(Shared.Logic.FilmActors)
local FilmShots = require(Shared.Data.FilmShots)
local Items = require(Shared.Data.Items)
local Locomotion = require(Shared.Data.Locomotion)
local LookBuild = require(Shared.Util.LookBuild)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local Rarities = require(Shared.Data.Rarities)
local RigJoints = require(Shared.Util.RigJoints)
local Rng = require(Shared.Logic.Rng)
local SkillData = require(Shared.Data.Skills)
local SkillMotions = require(Shared.Data.SkillMotions)
local WeaponBuild = require(Shared.Util.WeaponBuild)

local Context = require(script.Parent.Context)

local reply = Context.reply

local FilmActors = {}

FilmActors.TAG = FilmShots.ACTOR_TAG

local FOLDER = "VaelthornFilmActors"
-- a quest companion's states that never fit a figure that must stand (CompanionService)
local OFF_STATES = {
	Enum.HumanoidStateType.Dead,
	Enum.HumanoidStateType.FallingDown,
	Enum.HumanoidStateType.Ragdoll,
	Enum.HumanoidStateType.Physics,
}

type Actor = {
	class: string,
	kit: FilmShots.ActorKit,
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	nextCast: number,
	castIndex: number,
	nextHeal: number,
	healIndex: number,
}

type Session = {
	actors: { Actor },
	mode: "fight" | "line",
	stop: boolean,
	deadline: number,
	rng: Rng.Rng,
}

local sessions: { [Player]: Session } = {}

-- The body (EntityService.Body) and the entity of the living boss nearest `at` within FilmShots.CREW_BOSS_NEAR.
function FilmActors.nearestBoss(at: Vector3): (any, any)
	local EntityService = Context.services.EntityService
	local best, bestEntity, bestDistance = nil, nil, math.huge
	for _, entity in EntityService.QueryMonsterBodies(at, FilmShots.CREW_BOSS_NEAR) do
		local model = entity.model
		local id = model and model:GetAttribute("MonsterId")
		local body = EntityService.Body(entity)
		if type(id) == "string" and Bosses.get(id) and body and entity.monster and entity.monster:IsAlive() then
			local distance = EntityService.BodyDistance(entity, at) or math.huge
			if distance < bestDistance then
				best, bestEntity, bestDistance = body, entity, distance
			end
		end
	end
	return best, bestEntity
end

-- Building ----------------------------------------------------------------------------------------------------------

-- The best real model of a weapon type at the top tier (the nearest lower tier present), like the fame statues.
local function weaponDef(weaponType: string): any
	local ok, def = pcall(function()
		return Items.get(`{weaponType}_{Items.generate.tierFor(Config.MaxLevel)}`)
	end)
	return if ok then def else nil
end

local function folder(): Instance
	local found = Workspace:FindFirstChild(FOLDER)
	if found then
		return found
	end
	local created = Instance.new("Folder")
	created.Name = FOLDER
	created.Parent = Workspace
	return created
end

-- One looping clip of Data/Locomotion on the figure's Animator (played by the server, so it replicates).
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

local function animate(humanoid: Humanoid)
	local found = humanoid:FindFirstChildOfClass("Animator")
	local animator: Animator
	if found then
		animator = found
	else
		animator = Instance.new("Animator")
		animator.Parent = humanoid
	end
	local idle = clip(animator, Locomotion.clips.idle, Enum.AnimationPriority.Idle)
	local walk = clip(animator, Locomotion.clips.walk, Enum.AnimationPriority.Movement)
	if idle then
		idle:Play()
	end
	if walk then
		local track = walk
		humanoid.Running:Connect(function(speed: number)
			if speed > 0.5 then
				if not track.IsPlaying then
					track:Play(0.15)
				end
				track:AdjustSpeed(speed / Locomotion.stride.walk)
			elseif track.IsPlaying then
				track:Stop(0.2)
			end
		end)
	end
end

-- The figure of `class` (unparented), or nil when Roblox could not build the body. Yields.
local function build(class: string, kit: FilmShots.ActorKit, leader: Player): Model?
	local spec = CharacterLook.resolve({
		classId = class,
		look = table.clone(ClassLooks.DEFAULT_LOOK) :: any,
		robloxAvatar = false,
	})
	local ok, built = pcall(function()
		return Players:CreateHumanoidModelFromDescription(AvatarBuild.description(spec, nil), Enum.HumanoidRigType.R15)
	end)
	if not ok or not built then
		Context.log:warn("film actor %s: no body (%s)", class, tostring(built))
		return nil
	end
	local model = built :: Model
	AvatarBuild.solveJoints(model)
	-- the held models of a player (EquipmentService): the type's best model, the rarity colour on its accents and the
	-- light of a valuable rarity
	local accent = Color3.fromHex(Rarities.get(Rarities.MYTHIC).hex)
	local held = WeaponBuild.attach(model, kit.weapon, accent, "VaelthornWeapon", weaponDef(kit.weapon))
	if held then
		local light = Instance.new("PointLight")
		light.Color = accent
		light.Range = 6
		light.Brightness = 1
		light.Parent = held
	end
	if kit.offhand then
		WeaponBuild.attach(model, kit.offhand, accent, "VaelthornOffhand", weaponDef(kit.offhand))
	end
	-- the class look over the body (after the off-hand: a quiver in hand hides the outfit's own), then the weapon effect
	AvatarBuild.applyProcedural(model, spec)
	CosmeticLook.applyWeapon(model, kit.fx)
	LookBuild.stripScripts(model)
	-- one rigid body the clips still move (NpcService.Figure): the avatar joints hold the limbs as loose bodies
	RigJoints.motorize(model, Instance.new)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not humanoid or not root then
		model:Destroy()
		return nil
	end
	-- R10: a class outfit on body B stands on that body's legs (the joints are Motor6Ds now)
	local hip = if BodyB.worn(model) then BodyB.hipHeight(model) else nil
	if hip then
		humanoid.HipHeight = hip
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = false
			part.CanCollide = part == root
			part.CanTouch = false
			part.CanQuery = false -- never in the way of a click or a target ray
			part.Massless = part ~= root
			part.CollisionGroup = BodyGroups.COMPANIONS
		end
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.WalkSpeed = FilmShots.ACTOR_WALK
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	for _, state in OFF_STATES do
		humanoid:SetStateEnabled(state, false)
	end
	model.Name = `FilmActor_{kit.name}`
	model:SetAttribute("CharName", kit.name)
	model:SetAttribute("Level", FilmShots.ACTOR_LEVEL)
	model:SetAttribute("ClassId", class)
	model:SetAttribute("FilmActorOf", leader.UserId)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	CollectionService:AddTag(model, FilmActors.TAG)
	return model
end

-- Puts the figure on the floor at world (x, z) of `mapId`, facing `face`.
local function place(actor: Actor, mapId: string, x: number, z: number, face: Vector3)
	local map = Maps.get(mapId)
	if not map then
		return
	end
	local feet = Context.services.WorldService.FloorAt(mapId, x - map.offset.x, z - map.offset.z)
	local at = feet + Vector3.new(0, actor.humanoid.HipHeight + actor.root.Size.Y / 2 + 0.2, 0)
	local look = Vector3.new(face.X, at.Y, face.Z)
	actor.model:PivotTo(if (look - at).Magnitude > 0.1 then CFrame.lookAt(at, look) else CFrame.new(at))
	actor.root.AssemblyLinearVelocity = Vector3.zero
	actor.root.AssemblyAngularVelocity = Vector3.zero
	actor.humanoid:MoveTo(at)
end

-- A part no rigid joint holds to the root would fall off the walking figure: welded where it stands (CompanionService).
local function holdLoose(root: BasePart, model: Model)
	local held: { [BasePart]: boolean } = { [root] = true }
	for _, part in root:GetConnectedParts(true) do
		held[part] = true
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and not held[part] then
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = root
			weld.Part1 = part
			weld.Parent = part
		end
	end
end

-- Session -----------------------------------------------------------------------------------------------------------

local function remove(session: Session)
	session.stop = true
	for _, actor in session.actors do
		actor.model:Destroy()
	end
	table.clear(session.actors)
end

-- Takes the leader's actors away; how many there were.
function FilmActors.Clear(player: Player): number
	local session = sessions[player]
	sessions[player] = nil
	if not session then
		return 0
	end
	local n = #session.actors
	remove(session)
	return n
end

local function leaderRoot(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function flat(v: Vector3): Vector3
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else Vector3.new(0, 0, -1)
end

local function fire(at: Vector3, payload: { [string]: any })
	local players = Context.services.EntityService.PlayersNear(at, FilmShots.ACTOR_FX_RADIUS)
	Net.FireList(players, "AdminClient", "film", payload)
end

-- Where actor `i` stands now: its role round the boss, else beside the leader.
local function spotOf(session: Session, i: number, actor: Actor, root: BasePart, boss: any): Vector3
	local at = root.Position
	if boss then
		local s =
			FilmActorsLogic.roleSpot(boss.at.X, boss.at.Z, boss.radius, at.X, at.Z, actor.kit.angle, actor.kit.distance)
		return Vector3.new(s.x, at.Y, s.z)
	end
	local look = flat(root.CFrame.LookVector)
	local spots = FilmActorsLogic.lineSpots(at.X, at.Z, look.X, look.Z, #session.actors, FilmShots.ACTOR_BESIDE)
	local s = spots[i]
	return Vector3.new(s.x, at.Y, s.z)
end

local function attackKind(player: Player): "phys" | "magic"
	local StatService = Context.services.StatService
	return if StatService.GetValue(player, "magAtk") > StatService.GetValue(player, "physAtk") then "magic" else "phys"
end

-- One cast of `actor` at the boss (`entity`), or a heal on the leader / another actor.
local function cast(player: Player, session: Session, actor: Actor, entity: any, now: number)
	local role = FilmShots.crew[actor.class]
	if not role then
		return
	end
	local heals = role.heals
	if heals and #heals > 0 and now >= actor.nextHeal then
		local allies: { Model } = {}
		if player.Character then
			table.insert(allies, player.Character)
		end
		for _, other in session.actors do
			table.insert(allies, other.model)
		end
		local skillId = heals[actor.healIndex]
		actor.healIndex = actor.healIndex % #heals + 1
		actor.nextHeal = now + session.rng:float(FilmShots.ACTOR_HEAL_GAP[1], FilmShots.ACTOR_HEAL_GAP[2])
		actor.nextCast = math.max(actor.nextCast, now + FilmShots.ACTOR_CAST_GAP[1] / 2)
		fire(actor.root.Position, { actorCast = { m = actor.model, s = skillId, a = session.rng:pick(allies) } })
		return
	end
	if now < actor.nextCast or #role.skills == 0 then
		return
	end
	local skillId = role.skills[actor.castIndex]
	actor.castIndex = actor.castIndex % #role.skills + 1
	actor.nextCast = now + session.rng:float(FilmShots.ACTOR_CAST_GAP[1], FilmShots.ACTOR_CAST_GAP[2])
	local skill = SkillData.get(skillId)
	if not skill then
		return
	end
	fire(actor.root.Position, { actorCast = { m = actor.model, s = skillId, t = entity.id } })
	task.delay(SkillMotions.hitDelay(skillId) + FilmShots.ACTOR_HIT_LAG, function()
		if session.stop or player.Parent == nil or not entity.monster or not entity.monster:IsAlive() then
			return
		end
		Context.services.CombatService.DealDamage(player, entity, {
			kind = attackKind(player),
			multiplier = FilmShots.ACTOR_DAMAGE,
			element = (skill :: any).element,
			canDodge = false,
			isSkill = true,
		}, nil, { consumeShot = false, noProc = true, skill = skillId })
	end)
end

local function step(player: Player, session: Session, now: number)
	local root = leaderRoot(player)
	local character = Context.services.PlayerStateService.GetCharacter(player)
	if not root or not character or session.mode ~= "fight" then
		return
	end
	local mapId = character.location.map
	local boss, entity = FilmActors.nearestBoss(root.Position)
	for i, actor in session.actors do
		local spot = spotOf(session, i, actor, root, boss)
		local at = actor.root.Position
		local away = Vector3.new(spot.X - at.X, 0, spot.Z - at.Z).Magnitude
		local target = if boss then boss.at else at + flat(root.CFrame.LookVector) * 10
		if away > FilmShots.ACTOR_LEASH then
			place(actor, mapId, spot.X, spot.Z, target)
		elseif away > FilmShots.ACTOR_SLACK then
			local map = Maps.get(mapId)
			if map then
				local feet = Context.services.WorldService.FloorAt(mapId, spot.X - map.offset.x, spot.Z - map.offset.z)
				actor.humanoid:MoveTo(feet)
			end
		else
			-- standing on its spot: turned to the boss (or the leader's way), then it casts
			local want = flat(target - at)
			if flat(actor.root.CFrame.LookVector):Dot(want) < 0.99 then
				actor.root.CFrame = CFrame.lookAt(at, at + want)
			end
			if boss and entity then
				cast(player, session, actor, entity, now)
			end
		end
	end
end

local function run(player: Player, session: Session)
	while not session.stop and player.Parent ~= nil and os.clock() < session.deadline do
		local ok: boolean, err: any = pcall(step, player, session, os.clock())
		if not ok then
			Context.log:warn("film actors: %s", tostring(err))
		end
		task.wait(FilmShots.ACTOR_TICK)
	end
	if sessions[player] == session then
		sessions[player] = nil
	end
	remove(session)
end

-- Builds the actors of `classes` beside the leader (round the boss when one is near) and starts their loop. Yields.
local function spawnActors(player: Player, classes: { string }): Session?
	local root = leaderRoot(player)
	local character = Context.services.PlayerStateService.GetCharacter(player)
	if not root or not character then
		return nil
	end
	local session: Session = {
		actors = {},
		mode = "fight",
		stop = false,
		deadline = os.clock() + FilmShots.ACTOR_SECONDS,
		rng = Rng.new(),
	}
	sessions[player] = session
	local now = os.clock()
	for _, class in classes do
		local kit = FilmShots.actors[class]
		local model = if kit then build(class, kit, player) else nil
		if session.stop or sessions[player] ~= session then
			if model then
				model:Destroy()
			end
			return nil
		end
		if model and kit then
			local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
			local actorRoot = model:FindFirstChild("HumanoidRootPart") :: BasePart
			table.insert(session.actors, {
				class = class,
				kit = kit,
				model = model,
				humanoid = humanoid,
				root = actorRoot,
				nextCast = now + session.rng:float(0.3, FilmShots.ACTOR_CAST_GAP[2]),
				castIndex = 1,
				nextHeal = now + session.rng:float(FilmShots.ACTOR_HEAL_GAP[1], FilmShots.ACTOR_HEAL_GAP[2]),
				healIndex = 1,
			})
		end
	end
	local leader = leaderRoot(player) or root
	local boss = FilmActors.nearestBoss(leader.Position)
	local mapId = character.location.map
	for i, actor in session.actors do
		local spot = spotOf(session, i, actor, leader, boss)
		holdLoose(actor.root, actor.model)
		place(actor, mapId, spot.X, spot.Z, if boss then boss.at else leader.Position)
		actor.model.Parent = folder()
		pcall(function()
			actor.root:SetNetworkOwner(nil)
		end)
		animate(actor.humanoid)
	end
	task.spawn(run, player, session)
	return session
end

-- `/film actors line`: the row beside the leader, everyone in its class's emote (the leader too).
local function line(player: Player, session: Session)
	local root = leaderRoot(player)
	local character = Context.services.PlayerStateService.GetCharacter(player)
	if not root or not character then
		return
	end
	session.mode = "line"
	local at = root.Position
	local look = flat(root.CFrame.LookVector)
	local spots = FilmActorsLogic.lineSpots(at.X, at.Z, look.X, look.Z, #session.actors, FilmShots.ACTOR_LINE_GAP)
	local models: { Model } = {}
	local emotes: { string } = {}
	local own = FilmShots.actors[character.class]
	if player.Character and own then
		table.insert(models, player.Character)
		table.insert(emotes, own.emote)
	end
	for i, actor in session.actors do
		local s = spots[i]
		place(actor, character.location.map, s.x, s.z, Vector3.new(s.x, 0, s.z) + look * 10)
		table.insert(models, actor.model)
		table.insert(emotes, actor.kit.emote)
	end
	-- the figures land first, then every client near plays the emotes
	task.delay(FilmShots.ACTOR_LINE_SETTLE, function()
		if not session.stop then
			fire(at, { actorLine = { models = models, emotes = emotes } })
		end
	end)
end

-- /film actors [n | line | stop]
function FilmActors.Command(player: Player, arg: string?): (boolean, string?)
	if arg == "stop" then
		reply(player, "admin.film.actorsStop", { n = FilmActors.Clear(player) })
		return true, nil
	end
	local character = Context.services.PlayerStateService.GetCharacter(player)
	if not character or not leaderRoot(player) then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	local session = sessions[player]
	if arg == "line" then
		local lined = if session and not session.stop
			then session
			else spawnActors(
				player,
				FilmActorsLogic.classes(FilmShots.ACTOR_ORDER, character.class, FilmShots.ACTOR_DEFAULT)
			)
		if not lined or #lined.actors == 0 then
			FilmActors.Clear(player)
			reply(player, "admin.film.actorsFailed")
			return false, "admin.film.actorsFailed"
		end
		line(player, lined)
		reply(player, "admin.film.actorsLine", { n = #lined.actors })
		return true, nil
	end
	local n = if arg then tonumber(arg) else nil
	if arg and not n then
		reply(player, "admin.usage.film")
		return false, "admin.usage.film"
	end
	-- the same cast again only goes back to the fight; a number (or a first call) builds them anew
	if session and not session.stop and not n then
		session.mode = "fight"
		reply(player, "admin.film.actors", { n = #session.actors })
		return true, nil
	end
	FilmActors.Clear(player)
	local classes = FilmActorsLogic.classes(FilmShots.ACTOR_ORDER, character.class, n or FilmShots.ACTOR_DEFAULT)
	local spawned = spawnActors(player, classes)
	if not spawned or #spawned.actors == 0 then
		FilmActors.Clear(player)
		reply(player, "admin.film.actorsFailed")
		return false, "admin.film.actorsFailed"
	end
	reply(player, "admin.film.actors", { n = #spawned.actors })
	return true, nil
end

Players.PlayerRemoving:Connect(function(player)
	FilmActors.Clear(player)
end)

return FilmActors
