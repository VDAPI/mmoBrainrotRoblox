--!strict
-- Fishing (DESIGN §12). StartFishing(node) checks the rod and distance, then the server waits a random bite
-- delay and rolls the fish — the client never chooses it. On the bite the client gets the minigame
-- parameters (FishingBite) and answers FishingResult(sessionId, hits). The server accepts a catch only for
-- the current session, after at least MIN_DURATION and within TIME_LIMIT of the bite, with all hits.
-- State branch `fishing` = { sessionId, phase = "waiting" | "bite", spot } drives the client.
-- Moving away, damage or leaving cancels. Admin /fish auto makes the next bites succeed by themselves.
-- Owner 2026-12-10 ("niech trzeba założyć wędkę i zarzucam normalnie do wody spławik"):
--   * the rod is taken into the hand by using it in the backpack (use kind "rod", again = put away); the weapon and the
--     off-hand go away meanwhile (EquipmentService.SetStowed), the rod is built on the character (Util/RodBuild) and
--     the character carries the attribute RodOut. Fishing needs the rod in the hand. An attack (StowRod from the
--     client, a basic hit, a skill), damage, a mount or a new body put it away;
--   * the cast lands the bobber where the player aimed (`aim`: a click on the water, or the water in front of them)
--     when that is water within Fish.CAST_RANGE of the player and Fish.POND_RANGE of the spot's buoys, else on the
--     buoys' middle (the pond);
--   * every client draws the cast, the bobber on its line, the bite and the reel from the character's attributes
--     FishPhase ("cast" | "wait" | "bite" | "reel"), FishAt (the bobber's spot), FishCatch (the rarity of a fish on the
--     hook while reeling, 0 = none) (Controllers/FishingLookController, Logic/FishPose).

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local Clock = require(Shared.Util.Clock)
local Experiment = require(Shared.Logic.Experiment)
local Experiments = require(Shared.Data.Experiments)
local Fish = require(Shared.Data.Fish)
local RodBuild = require(Shared.Util.RodBuild)
local GatherNodes = require(Shared.Data.GatherNodes)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Rng = require(Shared.Logic.Rng)

local log = Log.new("FishingService")

local FishingService = {
	Name = "FishingService",
	Deps = {
		"PlayerStateService",
		"InventoryService",
		"ResourceService",
		"CharacterService",
		"GatherService",
		"MountService", -- S96: fishing dismounts
		"EquipmentService", -- owner 2026-12-10: the weapon goes away while the rod is in the hand
		"CombatService",
		"SkillService",
	},
}

type Session = {
	id: string,
	nodeUid: string,
	spot: string,
	fish: Fish.FishEntry,
	biteAt: number?, -- os.clock() of the bite
	start: Vector3,
	at: Vector3, -- where the bobber floats
}

local PlayerStateService: any
local InventoryService: any
local ResourceService: any
local CharacterService: any
local GatherService: any
local MountService: any
local EquipmentService: any
local CombatService: any
local SkillService: any

local rng = Rng.new()
local sessions: { [Player]: Session } = {}
local autoSuccess: { [Player]: boolean } = {}
-- owner 2026-12-10: who holds the rod (its model and the watch on the Mount attribute)
local rods: { [Player]: { model: Model, part: BasePart, mountWatch: RBXScriptConnection } } = {}
-- bumped on every new look of the line, so a late reel end never clears a newer cast
local lookToken: { [Player]: number } = {}

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- The line's look on the character (the attributes every client draws from); phase nil = no line.
local function setLook(player: Player, phase: string?, at: Vector3?, catchRarity: number?)
	lookToken[player] = (lookToken[player] or 0) + 1
	local model = player.Character
	if not model then
		return
	end
	model:SetAttribute("FishAt", at)
	model:SetAttribute("FishCatch", catchRarity)
	model:SetAttribute("FishPhase", phase)
end

-- The reel look for REEL_SECONDS (with the fish's rarity on the hook, 0 = an empty hook), then no line.
local function reelLook(player: Player, at: Vector3, catchRarity: number)
	setLook(player, "reel", at, catchRarity)
	local token = lookToken[player]
	task.delay(Fish.REEL_SECONDS, function()
		if lookToken[player] == token and not sessions[player] then
			setLook(player, nil, nil, nil)
		end
	end)
end

local function clear(player: Player, toastKey: string?, reel: boolean?)
	local session = sessions[player]
	if not session then
		return
	end
	sessions[player] = nil
	if reel then
		reelLook(player, session.at, 0)
	else
		setLook(player, nil, nil, nil)
	end
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "fishing" }, nil)
	end
	if toastKey then
		Net.Fire(player, "Toast", toastKey, nil, "warning")
	end
end

local function catch(player: Player, session: Session): (boolean, string?, any)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local spot = Fish.get(session.spot)
	local drops: { { id: string, n: number } } = { { id = session.fish.id, n = 1 } }
	local chest = spot ~= nil and rng:chance(spot.chestChance)
	if chest then
		for _, entry in Fish.CHEST_LOOT do
			if rng:chance(entry.chance) then
				table.insert(drops, { id = entry.id, n = rng:int(entry.min, entry.max) })
			end
		end
	end
	local stacks = {}
	for _, drop in drops do
		table.insert(stacks, ItemRoll.makeStack(drop.id, drop.n, "check"))
	end
	if not InventoryService.CanFit(player, stacks) then
		return false, "inventory.full"
	end
	for _, drop in drops do
		InventoryService.GiveNew(player, drop.id, drop.n)
	end
	local gold = 0
	if chest then
		gold = char.level * Fish.CHEST_GOLD
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(value: number)
			return value + gold
		end)
		Analytics.gold(player, gold, balance, "fishing")
	end
	reelLook(player, session.at, session.fish.rarity)
	log:info("%s caught %s%s", player.Name, session.fish.id, if chest then " + chest" else "")
	QuestEvents.fire(player, "fish", { fishId = session.fish.id })
	return true, nil, { fish = session.fish.id, rarity = session.fish.rarity, chest = chest, gold = gold }
end

local hold: (player: Player) -> (boolean, string?)

-- Where the bobber lands: `aim` when it is water near the player and the spot, else the spot's pond.
local function castSpot(node: any, root: BasePart, aim: any): Vector3
	local pond = node.model and node.model:GetAttribute("Pond")
	local centre: Vector3 = if typeof(pond) == "Vector3" and pond ~= Vector3.zero then pond else node.position
	if typeof(aim) ~= "Vector3" then
		return centre
	end
	local flat = Vector3.new(1, 0, 1)
	if
		((aim - root.Position) * flat).Magnitude > Fish.CAST_RANGE
		or ((aim - centre) * flat).Magnitude > Fish.POND_RANGE
	then
		return centre
	end
	-- the water's surface under the aim (terrain water only)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = false
	local hit = Workspace:Raycast(Vector3.new(aim.X, centre.Y + 8, aim.Z), Vector3.new(0, -20, 0), params)
	if not hit or hit.Material ~= Enum.Material.Water then
		return centre
	end
	return Vector3.new(aim.X, hit.Position.Y + 0.15, aim.Z)
end

local function startFishing(player: Player, uid: string, aim: any): (boolean, string?, string?)
	local node = GatherService.Get(uid)
	if not node or node.kind.category ~= "fishing" or not node.kind.spot then
		return false, "error.badRequest"
	end
	if not PlayerStateService.GetCharacter(player) or ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	if sessions[player] or GatherService.Busy(player) then
		return false, "gather.already"
	end
	if not GatherService.InRange(player, node) then
		return false, "npc.error.tooFar"
	end
	if InventoryService.Count(player, node.kind.tool or "fishing_rod") < 1 then
		FishingService.Stow(player)
		return false, "gather.needTool.fishing_rod"
	end
	if not rods[player] then
		-- owner 2026-12-10 ("nie mogę założyć wędki"): E at a spot takes the rod from the backpack into the hand itself
		local held, holdErr = hold(player)
		if not held then
			return false, holdErr
		end
	end
	local spot = Fish.get(node.kind.spot)
	local root = rootOf(player)
	if not spot or not root then
		return false, "error.badRequest"
	end
	local session: Session = {
		id = HttpService:GenerateGUID(false),
		nodeUid = uid,
		spot = node.kind.spot,
		fish = Fish.pick(spot, rng:next()),
		start = root.Position,
		at = castSpot(node, root, aim),
	}
	sessions[player] = session
	PlayerStateService.Set(player, { "fishing" }, { sessionId = session.id, phase = "waiting", node = uid })
	setLook(player, "cast", session.at, nil)
	task.delay(Fish.CAST_SECONDS, function()
		if sessions[player] == session and not session.biteAt then
			setLook(player, "wait", session.at, nil)
		end
	end)

	local delay = Fish.CAST_SECONDS + rng:float(Fish.BITE_MIN, Fish.BITE_MAX)
	task.spawn(function()
		local biteAt = os.clock() + delay
		while os.clock() < biteAt do
			task.wait(0.1)
			if sessions[player] ~= session then
				return
			end
			local now = rootOf(player)
			local moved = if now then (now.Position - session.start) * Vector3.new(1, 0, 1) else nil
			if not moved or moved.Magnitude > GatherNodes.MOVE_LIMIT then
				clear(player, "fish.cancelled")
				return
			end
		end
		session.biteAt = os.clock()
		PlayerStateService.Set(player, { "fishing", "phase" }, "bite")
		setLook(player, "bite", session.at, nil)
		-- alchemia: kociol (2026-12-15): the Angler's Brew widens the zone and slows the marker
		local char: any = PlayerStateService.GetCharacter(player)
		local angler =
			Experiment.isActive(if char then Experiment.sanitize(char.cauldron) else nil, "angler", Clock.now())
		Net.Fire(player, "FishingBite", session.id, {
			zone = session.fish.zone * (if angler then Experiments.ANGLER.zoneMul else 1),
			speed = session.fish.speed * (if angler then Experiments.ANGLER.speedMul else 1),
			hits = Fish.HITS,
			misses = Fish.MISSES,
			shrink = Fish.ZONE_SHRINK,
			speedUp = Fish.SPEED_UP,
			timeLimit = Fish.TIME_LIMIT,
			auto = autoSuccess[player] == true,
		})
		-- Expire the minigame if the client never answers.
		task.delay(Fish.TIME_LIMIT + 2, function()
			if sessions[player] == session then
				clear(player, "fish.escaped", true)
			end
		end)
	end)
	return true, nil, session.id
end

local function result(player: Player, sessionId: string, hits: number): (boolean, string?, any)
	local session = sessions[player]
	if not session or session.id ~= sessionId or not session.biteAt then
		return false, "error.badRequest"
	end
	local elapsed = os.clock() - session.biteAt
	sessions[player] = nil
	PlayerStateService.Set(player, { "fishing" }, nil)
	local auto = autoSuccess[player] == true
	if not auto and (hits < Fish.HITS or elapsed < Fish.MIN_DURATION or elapsed > Fish.TIME_LIMIT + 1) then
		if hits >= Fish.HITS then
			log:warn("%s fishing result rejected (%.2f s)", player.Name, elapsed)
		end
		reelLook(player, session.at, 0)
		return false, "fish.escaped"
	end
	local ok, err, payload = catch(player, session)
	if not ok then
		reelLook(player, session.at, 0)
	end
	return ok, err, payload
end

-- The rod ------------------------------------------------------------------------------------------------------

-- Puts the rod away (the line goes too) and gives the weapon back to the hand.
function FishingService.Stow(player: Player)
	local rod = rods[player]
	if not rod then
		return
	end
	rods[player] = nil
	clear(player, nil)
	setLook(player, nil, nil, nil)
	rod.mountWatch:Disconnect()
	rod.part:Destroy()
	if rod.model.Parent then
		rod.model:SetAttribute("RodOut", nil)
	end
	EquipmentService.SetStowed(player, false)
end

-- Takes the rod into the hand (it must be in the backpack): off the mount, the weapon away.
function hold(player: Player): (boolean, string?)
	local model = player.Character
	if not model or not PlayerStateService.GetCharacter(player) or ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	if InventoryService.Count(player, "fishing_rod") < 1 then
		return false, "gather.needTool.fishing_rod"
	end
	MountService.Dismount(player, "action")
	EquipmentService.SetStowed(player, true)
	local part = RodBuild.attach(model)
	if not part then
		EquipmentService.SetStowed(player, false)
		return false, "error.wrongPhase"
	end
	model:SetAttribute("RodOut", true)
	Net.Fire(player, "Toast", "fish.rodInHand", nil, "info")
	rods[player] = {
		model = model,
		part = part,
		mountWatch = model:GetAttributeChangedSignal("Mount"):Connect(function()
			local mount = model:GetAttribute("Mount")
			if type(mount) == "string" and mount ~= "" then
				FishingService.Stow(player)
			end
		end),
	}
	return true
end

-- Use kind "rod" (the backpack's "Use"): in the hand, or away again.
local function useRod(player: Player): (boolean, string?)
	if rods[player] then
		FishingService.Stow(player)
		return true
	end
	return hold(player)
end

-- A new body or leaving: the rod went with the old body; forget it without building anything on that body.
local function forgetRod(player: Player)
	local rod = rods[player]
	sessions[player] = nil
	if not rod then
		return
	end
	rods[player] = nil
	rod.mountWatch:Disconnect()
	EquipmentService.SetStowed(player, false, true)
end

function FishingService.SetAuto(player: Player, enabled: boolean)
	(autoSuccess :: any)[player] = if enabled then true else nil
end

function FishingService.IsAuto(player: Player): boolean
	return autoSuccess[player] == true
end

function FishingService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	ResourceService = registry.Get("ResourceService")
	CharacterService = registry.Get("CharacterService")
	GatherService = registry.Get("GatherService")
	MountService = registry.Get("MountService")
	EquipmentService = registry.Get("EquipmentService")
	CombatService = registry.Get("CombatService")
	SkillService = registry.Get("SkillService")
	InventoryService.UseHandlers.rod = useRod
end

function FishingService.Start()
	Net.Handle("StartFishing", startFishing)
	Net.Handle("FishingResult", result)
	Net.On("CancelFishing", function(player: Player)
		clear(player, nil, true)
	end)
	Net.On("StowRod", function(player: Player)
		FishingService.Stow(player)
	end)
	ResourceService.Damaged:Connect(function(player: Player, amount: number)
		if amount <= 0 then
			return
		end
		if sessions[player] then
			clear(player, "fish.cancelled")
		end
		FishingService.Stow(player) -- a fight: the weapon back into the hand
	end)
	-- an attack or a skill puts the rod away too
	CombatService.BasicHit:Connect(function(player: Player)
		if typeof(player) == "Instance" and player:IsA("Player") then
			FishingService.Stow(player)
		end
	end)
	SkillService.Casted:Connect(function(player: Player)
		FishingService.Stow(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		clear(player, nil)
		forgetRod(player)
	end)
	CharacterService.ModelSpawned:Connect(function(player: Player)
		forgetRod(player)
	end)
	Players.PlayerRemoving:Connect(function(player)
		sessions[player] = nil
		autoSuccess[player] = nil
		lookToken[player] = nil
		forgetRod(player)
	end)
end

return FishingService
