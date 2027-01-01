--!strict
-- Admin /film <number> (film scenes on one command, owner 2026-12-25), the server half; required from Admin/Film. The
-- scenes are Data/FilmScenes, who stands where Logic/FilmStage, the camera and the moving figures client Film/Stage.
--   Start: remembers where the owner's character stands (map, spot, god mode, mount, the clock), builds the bodies of the
--     figures once per scene into ReplicatedStorage.VaelthornFilmCast (only the server may build them; the client
--     clones them) and tells the client to play.
--   Set ("film set <n>", before every take): the hour, the owner's character on the scene's stand (immortal in a camera
--     scene, the client hides it and shows its blows on a hero), the monsters fresh again, or the boss: its own dungeon, or the world boss.
--   Go ("film go <n> <second>"): the take opened: the numbers of every cast fall on time (CombatFx only: nothing is
--     dealt in the owner's name, so a scene gives no EXP, loot, quest progress or boss reward) and the marked casts
--     fell their pack without a killer.
--   Finish: the monsters, the boss, the drop and the cast go; the owner's character returns to its place on its mount.
-- In a `hud` scene the owner plays: what the owner kills there counts as always.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Bosses = require(Shared.Data.Bosses)
local Config = require(Shared.Config)
local FilmScenes = require(Shared.Data.FilmScenes)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Items = require(Shared.Data.Items)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local Rarities = require(Shared.Data.Rarities)
local Rng = require(Shared.Logic.Rng)
local SkillMotions = require(Shared.Data.SkillMotions)
local StageLogic = require(Shared.Logic.FilmStage)
local WorldBossData = require(Shared.Data.WorldBoss)

local Context = require(script.Parent.Context)
local FilmActors = require(script.Parent.FilmActors)
local FilmFigure = require(script.Parent.FilmFigure)

local reply = Context.reply

local FilmStage = {}

local CAST_FOLDER = "VaelthornFilmCast"
local BUILDERS = 6 -- bodies built at the same time
local RESPAWN = 4 -- seconds a fallen pack of a hud scene stays away
local STAND_NEAR = 12 -- studs: the owner's character is still on the stand
local LOOT_ITEM = "sword2h_100"
local LOOT_ID = "film"
local FRONT_OFF = { 10, 26 } -- studs the hidden character is kept from a boss, at least and at most
local FRONT_KEEP = 0.75 -- (cosine) how far round the boss may have got before it is put back
local FRONT_HEIGHT = 3.2 -- its middle over the ground
local FRONT_EVERY = 0.4 -- seconds between two looks
local WORLD_BOSS_STAND = 55 -- studs south of the barrow's middle

type Saved = {
	map: string,
	at: CFrame,
	god: boolean,
	riding: boolean,
	hold: any,
	offset: any,
}

type Session = {
	scene: FilmScenes.Scene,
	saved: Saved,
	packs: { [number]: { any } },
	run: number, -- counts takes: timed hits of an older one do nothing
	worldBoss: boolean,
	dungeon: boolean,
	loot: boolean,
	rng: Rng.Rng,
	front: { scene: string, way: Vector3, off: number }?, -- a boss scene: where the heroes stand from the boss
	facing: {}?, -- the token of `keepFacing`
}

local sessions: { [Player]: Session } = {}
-- the scene played last and, for a hud scene, its language (/film r, /film next)
local last: { [Player]: { n: number, id: string, lang: string? } } = {}
local castOf: string? = nil -- the scene whose figures stand in ReplicatedStorage
local castRun = 0

-- The figures ---------------------------------------------------------------------------------------------------------

-- Builds the scene's bodies (attribute Ready when all are done). The scene before leaves.
local function buildCast(scene: FilmScenes.Scene)
	if castOf == scene.id then
		return
	end
	castOf = scene.id
	castRun += 1
	local mine = castRun
	local old = ReplicatedStorage:FindFirstChild(CAST_FOLDER)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = CAST_FOLDER
	folder:SetAttribute("Scene", scene.id)
	folder.Parent = ReplicatedStorage
	local figures = StageLogic.figures(scene)
	local nextIndex, left = 1, #figures
	if left == 0 then
		folder:SetAttribute("Ready", true)
		return
	end
	for _ = 1, math.min(BUILDERS, #figures) do
		task.spawn(function()
			while castRun == mine and nextIndex <= #figures do
				local i = nextIndex
				nextIndex += 1
				local ok: boolean, model: any = pcall(FilmFigure.build, figures[i].kit)
				if not ok then
					Context.log:warn("film scene %s figure %d: %s", scene.id, i, tostring(model))
				elseif model then
					if castRun == mine then
						model.Name = tostring(i)
						model.Parent = folder
					else
						model:Destroy()
					end
				end
				left -= 1
				if left == 0 then
					folder:SetAttribute("Ready", true)
				end
			end
		end)
	end
end

local function dropCast()
	castRun += 1
	castOf = nil
	local folder = ReplicatedStorage:FindFirstChild(CAST_FOLDER)
	if folder then
		folder:Destroy()
	end
end

-- Monsters ------------------------------------------------------------------------------------------------------------

local function clearPacks(session: Session)
	local MonsterService = Context.services.MonsterService
	for _, list in session.packs do
		for _, monster in list do
			if monster:IsAlive() then
				MonsterService.Despawn(monster)
			end
		end
	end
	table.clear(session.packs)
end

local function spawnPack(session: Session, n: number)
	local scene = session.scene
	local pack = if scene.packs then scene.packs[n] else nil
	local mapId = scene.map
	local map = if mapId then Maps.get(mapId) else nil
	if not pack or not mapId or not map then
		return
	end
	local services = Context.services
	local rng = session.rng
	local turn = rng:float(0, 360)
	local list = {}
	for i = 1, pack.count do
		-- one in the middle, the others round it, none on a perfect circle
		local a = math.rad(turn + 360 * i / math.max(pack.count - 1, 1) + rng:float(-14, 14))
		local r = if i == pack.count then 0 else pack.spread * rng:float(0.7, 1.05)
		local spot: CFrame = (
			services.WorldService.SafeSpot(mapId, pack.at[1] + math.cos(a) * r, pack.at[2] + math.sin(a) * r)
		)
		local stand: { number } = scene.stand or pack.at
		local toward = Vector3.new(map.offset.x + stand[1], spot.Position.Y, map.offset.z + stand[2])
		local at = if (toward - spot.Position).Magnitude > 0.5
			then CFrame.lookAt(spot.Position, toward)
			else CFrame.new(spot.Position)
		local monster = services.MonsterService.SpawnAt(pack.monster, "normal", pack.level, at)
		if monster then
			monster.model:SetAttribute(FilmScenes.TAG_PACK, n)
			monster.hold = scene.hud ~= true -- it waits where it stands (a scorpion strolled before the lens: trial 5)
			table.insert(list, monster)
		end
	end
	session.packs[n] = list
end

-- The boss of a boss scene -----------------------------------------------------------------------------------------------

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function bossNear(player: Player): any
	local root = rootOf(player)
	if not root then
		return nil
	end
	local _, entity = FilmActors.nearestBoss(root.Position)
	return entity
end

-- The last picture of a boss scene: the fight rests for `seconds` (0: it goes on).
local function hush(player: Player, bossId: string?, seconds: number)
	local def = if bossId then Bosses.get(bossId) else nil
	if not bossId or not def then
		return
	end
	local services = Context.services
	local boss = if def.world
		then services.WorldBossService.Standing()
		else services.DungeonService.BossOf(player, bossId)
	if boss then
		boss:Hush(seconds)
	end
end

-- Brings the scene's boss and the owner's character together. Yields until it stands (false: it did not come).
local function bringBoss(player: Player, session: Session, bossId: string): boolean
	if bossNear(player) then
		return true
	end
	local services = Context.services
	local def = Bosses.get(bossId)
	if not def then
		return false
	end
	if def.world then
		local spot = WorldBossData.spots[1]
		local map = Maps.get(WorldBossData.map)
		if not services.WorldBossService.Standing() then
			local ok, err = services.WorldBossService.Force(true)
			if not ok then
				reply(player, err or "admin.film.noBoss", { boss = bossId })
				return false
			end
			session.worldBoss = true
		end
		if map then
			local look = Vector3.new(map.offset.x + spot.x, 0, map.offset.z + spot.z)
			local at = services.WorldService.SafeSpotFacing(WorldBossData.map, spot.x, spot.z + WORLD_BOSS_STAND, look)
			services.TravelService.TeleportToMap(player, WorldBossData.map, at)
		end
	else
		if not services.DungeonService.ForceStart(player, bossId) then
			reply(player, "admin.film.noBoss", { boss = bossId })
			return false
		end
		session.dungeon = true
	end
	local deadline = os.clock() + FilmScenes.BOSS_WAIT
	while os.clock() < deadline do
		if player.Parent == nil or sessions[player] ~= session then
			return false
		end
		if bossNear(player) then
			task.wait(FilmScenes.BOSS_SETTLE)
			return bossNear(player) ~= nil
		end
		task.wait(0.25)
	end
	reply(player, "admin.film.noBoss", { boss = bossId })
	return false
end

-- The boss turns to the owner's hidden character: that one is kept on the heroes' side, also when the boss ran past it
-- (Grimrok showed the party his cape for whole takes: trial 5, 2027-01-01).
local function keepFacing(player: Player, session: Session, scene: FilmScenes.Scene)
	local token = {}
	session.facing = token
	local function place(): boolean
		local root, entity = rootOf(player), bossNear(player)
		local character = player.Character
		if not root or not character or not entity or not entity.model.Parent then
			return false
		end
		local at = entity.model:GetPivot().Position
		local off = (root.Position - at) * Vector3.new(1, 0, 1)
		local front = session.front
		if not front or front.scene ~= scene.id then
			if off.Magnitude > 1 then
				session.front =
					{ scene = scene.id, way = off.Unit, off = math.clamp(off.Magnitude, FRONT_OFF[1], FRONT_OFF[2]) }
			end
			return true
		end
		if off.Magnitude > 1 and off.Unit:Dot(front.way) > FRONT_KEEP then
			return true
		end
		local goal = at + front.way * front.off
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { character, entity.model }
		local ground =
			Workspace:Raycast(Vector3.new(goal.X, root.Position.Y + 6, goal.Z), Vector3.new(0, -24, 0), params)
		if ground then -- (past the chamber's edge: it stays where it is)
			local y = ground.Position.Y + FRONT_HEIGHT
			character:PivotTo(CFrame.lookAt(Vector3.new(goal.X, y, goal.Z), Vector3.new(at.X, y, at.Z)))
		end
		return true
	end
	place()
	task.spawn(function()
		while player.Parent and sessions[player] == session and session.facing == token and session.scene == scene do
			place()
			task.wait(FRONT_EVERY)
		end
	end)
end

-- A mythic drop only this client sees: no bag exists on the server, so there is nothing to pick up.
local function showLoot(player: Player, session: Session)
	local scene = session.scene
	local loot = scene.loot
	local mapId = scene.map
	if not loot or not mapId or not Items.get(LOOT_ITEM) then
		return
	end
	if session.loot then
		Net.Fire(player, "LootRemove", LOOT_ID)
	end
	session.loot = true
	local item = ItemRoll.rollItem(LOOT_ITEM, Config.MaxLevel, Rarities.MYTHIC, session.rng, LOOT_ID)
	Net.Fire(player, "LootSpawn", {
		id = LOOT_ID,
		position = Context.services.WorldService.FloorAt(mapId, loot[1][1], loot[1][2]),
		items = { item },
		legendary = false,
		mythic = true,
		best = Rarities.MYTHIC,
		personal = true,
		first = false,
		owner = player.UserId,
		expiresIn = Config.LootLifetime,
		reservedIn = 0,
		chest = false,
		film = true,
	})
end

-- A played boss scene (2026-12-30: the owner's character died behind the slate): blows count and the bar moves, but
-- none takes more than BLOW of the life and the last KEEP stays.
-- (over Config.LowHp: under it the whole picture glows red)
-- 2027-01-01 (owner: "we take no damage"): under MEND the party's healer gives HEAL back, so the bar keeps moving and a
-- blow never comes to nothing ("Absorbed") at KEEP.
local BLOW, KEEP, MEND, HEAL = 0.1, 0.4, 0.65, 0.3
local MEND_DELAY = 0.5
local mending: { [Player]: boolean } = {}
local guarded = false

local function mend(player: Player)
	if mending[player] then
		return
	end
	mending[player] = true
	task.delay(MEND_DELAY, function()
		mending[player] = nil
		if sessions[player] and player.Parent then
			local ResourceService = Context.services.ResourceService
			ResourceService.Heal(player, ResourceService.Max(player, "hp") * HEAL)
		end
	end)
end

local function guard()
	if guarded then
		return
	end
	guarded = true
	local ResourceService = Context.services.ResourceService
	ResourceService.SetDamageFilter(function(player: Player, amount: number): number
		local session = sessions[player]
		if not session or session.scene.hud ~= true then
			return amount
		end
		local hp = ResourceService.Get(player)
		local most = ResourceService.Max(player, "hp")
		local taken = math.clamp(hp - most * KEEP, 0, math.min(amount, most * BLOW))
		if hp - taken < most * MEND then
			mend(player)
		end
		return taken
	end, ResourceService.FilterPriority.arena + 1)
end

-- Steps of a scene ------------------------------------------------------------------------------------------------------

-- The boss of the scene before leaves when the next one does not need it.
local function dismissBoss(player: Player, session: Session)
	local services = Context.services
	if session.worldBoss then
		session.worldBoss = false
		services.WorldBossService.Stop()
	end
	if session.dungeon then
		session.dungeon = false
		services.DungeonService.ForceStop(player)
	end
end

local function sessionFor(player: Player, scene: FilmScenes.Scene): Session?
	local services = Context.services
	local character = services.PlayerStateService.GetCharacter(player)
	local model = player.Character
	if not character or not model then
		return nil
	end
	local known = sessions[player]
	if known then
		if known.scene ~= scene then
			clearPacks(known)
			if known.scene.boss ~= scene.boss then
				dismissBoss(player, known)
			end
			known.run += 1
			known.scene = scene
		end
		return known
	end
	local session: Session = {
		scene = scene,
		saved = {
			map = character.location.map,
			at = model:GetPivot(),
			god = services.ResourceService.IsGod(player),
			riding = services.MountService.IsRiding(player),
			hold = Workspace:GetAttribute("DayHold"),
			offset = Workspace:GetAttribute("DayOffset"),
		},
		packs = {},
		run = 0,
		worldBoss = false,
		dungeon = false,
		loot = false,
		rng = Rng.new(),
	}
	sessions[player] = session
	return session
end

-- `key`: a scene's number or id, "r" (again) or "next". `options` in any order: "pl" / "en" (a hud scene's language;
-- without it Polish, and /film next plays the English one), "solo" (without the crowd), a number (seconds to wait).
-- nil: not a scene (Admin/Film goes on).
function FilmStage.Start(player: Player, key: string, options: { string }): (boolean?, string?)
	local scene: FilmScenes.Scene? = nil
	local lang: string? = nil
	local before = last[player]
	local all = key == FilmScenes.ALL -- /film all [n]: every camera scene from n on, one after another (the client asks for each)
	if all then
		scene = FilmScenes.selfFrom(tonumber(options[1]) or 1)
		options = {}
		if not scene then
			reply(player, "admin.film.allDone")
			return true, nil
		end
	elseif key == "r" then
		scene = FilmScenes.get(if before then before.id else 1)
		lang = if before then before.lang else nil
	elseif key == "next" then
		scene, lang = FilmScenes.after(if before then before.n else 0, if before then before.lang else nil)
	else
		scene = FilmScenes.get(key)
	end
	if not scene then
		return nil
	end
	local delay = 0
	for _, option in options do
		if option == FilmScenes.SOLO then
			scene = FilmScenes.solo(scene)
		elseif table.find(FilmScenes.LANGS, option) then
			lang = option
		else
			delay = math.clamp(math.floor(tonumber(option) or 0), 0, 30)
		end
	end
	lang = if scene.hud then lang or FilmScenes.LANGS[1] else nil
	if not Context.services.PlayerStateService.GetCharacter(player) or not player.Character then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	last[player] = { n = scene.n, id = scene.id, lang = lang }
	reply(player, if scene.hud then "admin.film.scenePlay" else "admin.film.scene", {
		n = scene.n,
		name = `@film.scene.{scene.n}`,
		takes = #scene.takes,
		lang = string.upper(lang or ""),
	})
	FilmActors.Clear(player)
	buildCast(scene)
	Net.Fire(player, "AdminClient", "film", { scene = scene.id, delay = delay, lang = lang, all = all })
	return true, nil
end

function FilmStage.Set(player: Player, key: string?): (boolean, string?)
	local scene = if key then FilmScenes.get(key) else nil
	local session = if scene then sessionFor(player, scene) else nil
	if not scene or not session then
		reply(player, "admin.needCharacter")
		return false, "admin.needCharacter"
	end
	local services = Context.services
	buildCast(scene)
	session.run += 1
	guard()
	clearPacks(session)
	local bossScene = scene.boss
	services.ResourceService.SetGod(player, scene.hud ~= true) -- a played scene shows real blows, also with /god on
	if scene.hour then
		Workspace:SetAttribute("DayHold", scene.hour)
		Workspace:SetAttribute("DayOffset", nil)
	end
	if services.MountService.IsRiding(player) then
		services.MountService.Dismount(player, "admin")
	end
	if bossScene then
		if not bringBoss(player, session, bossScene) then
			return false, "admin.film.noBoss"
		end
		hush(player, bossScene, 0)
		if not scene.hud then
			keepFacing(player, session, scene)
		end
	else
		local mapId, stand = scene.map, scene.stand
		local map = if mapId then Maps.get(mapId) else nil
		if not mapId or not map or not stand or not services.WorldService.IsBuilt(mapId) then
			reply(player, "admin.maps.notBuilt", { map = mapId or "" })
			return false, "admin.maps.notBuilt"
		end
		local root = rootOf(player)
		local wanted = Vector3.new(map.offset.x + stand[1], 0, map.offset.z + stand[2])
		local away = if root then (Vector3.new(root.Position.X, 0, root.Position.Z) - wanted).Magnitude else math.huge
		if away > STAND_NEAR then
			local face: { number } = scene.face or { stand[1], stand[2] - 10 }
			local look = Vector3.new(map.offset.x + face[1], 0, map.offset.z + face[2])
			services.TravelService.TeleportToMap(
				player,
				mapId,
				(services.WorldService.SafeSpotFacing(mapId, stand[1], stand[2], look))
			)
		end
		dismissBoss(player, session)
	end
	if player.Parent == nil or sessions[player] ~= session then
		return false, "admin.film.stop"
	end
	local packs: { FilmScenes.Pack } = scene.packs or {}
	for n in packs do
		spawnPack(session, n)
	end
	showLoot(player, session)
	return true, nil
end

-- One cast landed: a number over everyone it hit; with `kill` the pack falls.
local function land(player: Player, session: Session, figure: FilmScenes.Figure, cast: FilmScenes.Cast)
	local services = Context.services
	local mine = services.EntityService.GetPlayerEntity(player)
	local rng = session.rng
	local function number(entity: any)
		local model = entity and entity.model
		if model and model.Parent then
			local crit = rng:chance(FilmScenes.CRIT)
			local amount = rng:float(FilmScenes.DAMAGE[1], FilmScenes.DAMAGE[2]) * (if crit then 1.8 else 1)
			services.CombatService.QueueFx(model:GetPivot().Position, {
				k = "dmg",
				e = entity.id,
				-- a hero's numbers look like one's own, the crowd's like other players'
				s = if figure.hero and mine then mine.id else nil,
				a = math.floor(amount),
				c = crit,
				d = false,
				sk = cast.skill,
			})
		end
	end
	if cast.boss then
		number(bossNear(player))
	elseif cast.pack then
		local pack: { any } = session.packs[cast.pack] or {}
		for _, monster in pack do
			if monster:IsAlive() then
				number(monster.entity)
				if cast.kill then
					monster:Slay(nil)
				end
			end
		end
	end
end

-- Pack 1 goes for the spot `at` (map-local): the character stands there, unseen and immortal.
local function rush(player: Player, session: Session, scene: FilmScenes.Scene, at: { number })
	local mapId = scene.map
	local map = if mapId then Maps.get(mapId) else nil
	local character = player.Character
	local pack: { any }? = session.packs[1]
	if not mapId or not map or not character or not pack then
		return
	end
	character:PivotTo((Context.services.WorldService.SafeSpot(mapId, at[1], at[2])))
	for _, monster in pack do
		if monster:IsAlive() then
			monster:AddThreat(player, 1)
		end
	end
end

-- The picture opened at second `from` of the action. `mode`: "win" = a boss scene's last take (the fight rests, nothing
-- lands), "still" = the pack stays where it stands.
function FilmStage.Go(player: Player, key: string?, fromText: string?, mode: string?): (boolean, string?)
	local scene = if key then FilmScenes.get(key) else nil
	local session = sessions[player]
	if not scene or not session or session.scene ~= scene then
		return false, "error.badRequest"
	end
	local from = tonumber(fromText) or 0
	session.run += 1
	local run = session.run
	if mode == "win" then
		hush(player, scene.boss, FilmScenes.WIN_HUSH)
		return true, nil
	end
	local function live(): boolean
		return sessions[player] == session and session.run == run and player.Parent ~= nil
	end
	for _, figure in StageLogic.figures(scene) do
		for _, cast in figure.casts do
			if cast.at >= from and (cast.pack or cast.boss) then
				local delay = cast.at - from + SkillMotions.hitDelay(cast.skill) + FilmScenes.HIT_LAG
				task.delay(delay, function()
					if live() then
						land(player, session, figure, cast)
					end
				end)
			end
		end
	end
	-- the pack rushes at the first hero: the owner's hidden character is put where that hero stands
	local charge, first = scene.charge, scene.heroes[1]
	if charge and first and #first.path > 0 and mode ~= "still" then
		task.delay(math.max(0, charge - from), function()
			if live() then
				rush(player, session, scene, first.path[1])
			end
		end)
	end
	local packs: { FilmScenes.Pack } = scene.packs or {}
	if scene.hud and #packs > 0 then
		task.spawn(function()
			while live() do
				for n, pack in packs do
					local standing = false
					local members: { any } = session.packs[n] or {}
					for _, monster in members do
						standing = standing or monster:IsAlive()
					end
					if pack.respawn and not standing then
						task.wait(RESPAWN)
						if live() then
							spawnPack(session, n)
						end
					end
				end
				task.wait(1)
			end
		end)
	end
	return true, nil
end

-- Everything of the scenes goes and the owner's character is back where it stood. False: no scene was on.
function FilmStage.Finish(player: Player): boolean
	local session = sessions[player]
	if not session then
		return false
	end
	-- Immortal until the boss is gone: with the session its guard goes, and the next blow killed the character the owner
	-- had just played in the chamber (trial 4, 2027-01-01)
	Context.services.ResourceService.SetGod(player, true)
	sessions[player] = nil
	dropCast()
	clearPacks(session)
	if session.loot then
		Net.Fire(player, "LootRemove", LOOT_ID)
	end
	local saved = session.saved
	Workspace:SetAttribute("DayHold", saved.hold)
	Workspace:SetAttribute("DayOffset", saved.offset)
	if player.Parent and player.Character then
		local services = Context.services
		-- a boss chamber is no place to come back to (its fight is over): the capital
		local chamber = string.sub(saved.map, 1, 8) == "dungeon_"
		services.TravelService.TeleportToMap(
			player,
			if chamber then "city" else saved.map,
			if chamber then nil else saved.at
		)
		if player.Parent then
			if saved.riding and not services.MountService.IsRiding(player) then
				task.delay(0.5, function()
					if player.Parent and not sessions[player] then
						services.MountService.Ride(player, true)
					end
				end)
			end
		end
	end
	dismissBoss(player, session)
	local ResourceService = Context.services.ResourceService
	if player.Parent and not sessions[player] then
		ResourceService.Heal(player, ResourceService.Max(player, "hp"))
		ResourceService.SetGod(player, session.saved.god)
	end
	return true
end

function FilmStage.Active(player: Player): boolean
	return sessions[player] ~= nil
end

function FilmStage.Leaving(player: Player)
	local session = sessions[player]
	last[player] = nil
	if session then
		sessions[player] = nil
		clearPacks(session)
		dropCast()
		Workspace:SetAttribute("DayHold", session.saved.hold)
		Workspace:SetAttribute("DayOffset", session.saved.offset)
		if session.worldBoss then
			Context.services.WorldBossService.Stop()
		end
	end
end

return FilmStage
