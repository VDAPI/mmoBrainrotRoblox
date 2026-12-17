--!strict
-- The watch over the fields on the server (owner 2026-12-17, docs/zespol/swiat/PLAN.md §14 "Straż pól"; data
-- Data/FieldWatch, rules Logic/FieldWatch). Server-light: a site works only while a player stands within its wake
-- radius (hysteresis to sleepRadius); asleep it costs one distance per player a second and nothing more. The guards are
-- Data/Npcs figures placed by NpcService (a patrol's figure stands at its loop's start; the clients walk it from the
-- server time, FieldWatchController), never monsters: nothing here touches the monster budget.
--   * the alarm: a monster within RULES.alertRange of an awake site's watch point sounds the site's horn (at most every
--     alarmCooldown seconds): the site's guards' models get the attributes WatchAlarm (the server time), WatchAlarmAt
--     (the monster's position) and, on the guard nearest the monster, WatchShout (the Locale key of the shout); the
--     clients play the horn, the bubble and the turn (FieldWatchController). Attributes, no remote: they replicate to
--     everyone near and late joiners ignore old ones.
--   * the drive: a monster standing in the farmland belt with a guard (where it stands now: the post, or the patrol's
--     place on its loop) within driveRange, whose home lies outside the belt and whom no player hit for playerGrace
--     seconds, goes home at once (Monster.StartReturn: its leash return, no healing and no damage from the guards);
--     a fight a player started stays theirs, and with it the EXP and the loot. The leash already keeps every group's
--     monsters out of the fields (tests/fieldwatch.spec), so this is a safety for chasers and strays.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local FieldWatch = require(Shared.Logic.FieldWatch)
local Log = require(Shared.Util.Log)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)

local log = Log.new("FieldWatchService")

local FieldWatchService = {
	Name = "FieldWatchService",
	Deps = { "MonsterService", "NpcService" },
}

local MonsterService: any

local RULES = FieldWatch.RULES

type SiteState = { awake: boolean, lastAlarm: number?, alarms: number }

local states: { [string]: SiteState } = {}
local alarmsRaised = 0
local driven = 0

local function npcModel(id: string): Model?
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Npcs")
	local model = folder and folder:FindFirstChild(id)
	return if model and model:IsA("Model") then model else nil
end

local function flatDistance(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- Every playing character's flat position.
local function playerSpots(): { Vector3 }
	local out: { Vector3 } = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			table.insert(out, root.Position)
		end
	end
	return out
end

-- Wakes and puts to sleep the sites; returns the awake ones.
local function updateSleep(spots: { Vector3 }): { FieldWatch.Site }
	local awake: { FieldWatch.Site } = {}
	for _, site in FieldWatch.SITES do
		local state = states[site.id]
		local nearest: number? = nil
		for _, p in spots do
			local d = flatDistance(p.X, p.Z, site.watch[1], site.watch[2])
			if nearest == nil or d < nearest then
				nearest = d
			end
		end
		state.awake = FieldWatch.awake(nearest, state.awake)
		if state.awake then
			table.insert(awake, site)
		end
	end
	return awake
end

local function soundAlarm(site: FieldWatch.Site, at: Vector3, now: number)
	local state = states[site.id]
	state.lastAlarm = now
	state.alarms += 1
	alarmsRaised += 1
	local serverNow = Workspace:GetServerTimeNow()
	local shouter: Model? = nil
	local best = math.huge
	for _, g in FieldWatch.guardsOf(site.id) do
		local model = npcModel(g.id)
		if model then
			model:SetAttribute("WatchAlarmAt", at)
			model:SetAttribute("WatchAlarm", serverNow)
			local x, z = FieldWatch.guardAt(g, serverNow)
			local d = flatDistance(x, z, at.X, at.Z)
			if d < best then
				best, shouter = d, model
			end
		end
	end
	if shouter then
		shouter:SetAttribute("WatchShout", FieldWatch.shoutKey(state.alarms))
		shouter:SetAttribute("WatchShoutAt", serverNow)
	end
end

-- One pass over the monsters near the awake sites.
local function check(awake: { FieldWatch.Site })
	local now = os.clock()
	local serverNow = Workspace:GetServerTimeNow()
	-- the guards of the awake sites where they stand now
	local guardSpots: { { number } } = {}
	for _, site in awake do
		for _, g in FieldWatch.guardsOf(site.id) do
			local x, z = FieldWatch.guardAt(g, serverNow)
			table.insert(guardSpots, { x, z })
		end
	end
	local reach = RULES.alertRange + RULES.driveRange
	for _, monster in MonsterService.All() do
		if not monster:IsAlive() then
			continue
		end
		local p = monster:Position()
		local near = false
		for _, site in awake do
			local d = flatDistance(p.X, p.Z, site.watch[1], site.watch[2])
			if d > reach + 200 then
				continue
			end
			near = true
			if d <= RULES.alertRange and FieldWatch.alarmDue(states[site.id].lastAlarm, now) then
				soundAlarm(site, p, now)
			end
		end
		-- far from every awake site no guard can reach it (the patrols keep within 200 studs of their tower)
		if not near or not FieldWatch.inBelt(p.X, p.Z) then
			continue
		end
		local nearest = math.huge
		for _, g in guardSpots do
			nearest = math.min(nearest, flatDistance(p.X, p.Z, g[1], g[2]))
		end
		local home: Vector3 = monster.home or monster.spawnCFrame.Position
		local intruder: FieldWatch.Intruder = {
			inBelt = true,
			homeInBelt = FieldWatch.inBelt(home.X, home.Z),
			guardDistance = nearest,
			sinceHit = now - (monster.lastHit or 0),
			boss = monster.isBoss == true,
			state = monster.state,
		}
		if FieldWatch.drives(intruder) then
			driven += 1
			monster:StartReturn()
		end
	end
end

local function pass()
	local awake = updateSleep(playerSpots())
	if #awake > 0 then
		check(awake)
	end
end

-- Counters for the admin / diagnostics: sites awake, alarms raised, monsters driven back.
function FieldWatchService.Stats(): (number, number, number)
	local n = 0
	for _, state in states do
		if state.awake then
			n += 1
		end
	end
	return n, alarmsRaised, driven
end

function FieldWatchService.Init(registry: any)
	MonsterService = registry.Get("MonsterService")
	for _, site in FieldWatch.SITES do
		states[site.id] = { awake = false, lastAlarm = nil, alarms = 0 }
	end
end

function FieldWatchService.Start()
	if not ServerMode.isWorld() then
		return
	end
	task.spawn(function()
		while true do
			task.wait(RULES.checkEvery)
			local ok, err = pcall(function()
				pass()
			end)
			if not ok then
				log:warn("field watch pass failed: %s", tostring(err))
			end
		end
	end)
end

return FieldWatchService
