--!strict
-- Kapłan A (package K): the Fortune coin of the Golden Loot road. Rules: Logic/Coin, numbers: node hooks + Data/Luck.coin.
--   * An elite you get credit for (CombatService.MonsterKilled, variants of Data/Luck.coin.from) leaves you a coin
--     where it fell when a node of yours has coinDrop: a small gold disc with a soft light, for Data.coin.life s.
--   * Only its owner picks it up by walking into it (Data.coin.pickup studs; Magnet: coinMagnet studs away it flies to
--     him). A picked coin starts or lengthens the Gold Rush Fever (coinDrop s): coinLuck monsterItem as timed luck
--     (PathService.SetTimedLuck -> Logic/Luck.withTimed, capped by Data/Luck) and coinMove move speed (own statBuff).
--   * Purse (coinPurse): picked coins are kept up to that many (published, kept until the player leaves); SpendPurse
--     spends them all for one Fever of coinDrop x count s (at most Data.coin.feverMax).
--   * Golden Touch (coinHeal): every picked coin restores coinHeal % of max HP and of max mana.
-- Published to the player: { "skills", "coins" } = { purse = n, fever = server time the Fever ends (nil = none) }.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Coin = require(Shared.Logic.Coin)
local Luck = require(Shared.Logic.Luck)
local LuckData = require(Shared.Data.Luck)
local Net = require(Shared.Net)

local CoinService = {
	Name = "CoinService",
	Deps = {
		"PlayerStateService",
		"CombatService",
		"SkillService",
		"PathService",
		"ResourceService",
		"StatService",
		"StatusEffectService",
		"EntityService",
	},
}

local PlayerStateService: any
local CombatService: any
local SkillService: any
local PathService: any
local ResourceService: any
local StatService: any
local StatusEffectService: any
local EntityService: any

local FEVER_ID = "coinFever" -- skillId of the Fever's move speed buff
local STEP = 0.1 -- s between pickup checks
local SIZE = Vector3.new(0.25, 1.6, 1.6) -- a cylinder lies along X: thickness, then the disc
local GOLD = Color3.fromRGB(232, 186, 72)
local GLOW = Color3.fromRGB(255, 214, 120)

type GroundCoin = { owner: Player, part: BasePart, droppedAt: number }
type Fever = { endsAt: number, luck: number }

local ground: { GroundCoin } = {}
local purses: { [Player]: number } = {}
local fevers: { [Player]: Fever } = {}
local folder: Folder? = nil
local random = Random.new() -- looks only (where a coin lies, how it turns)

local function rulesOf(player: Player): Coin.Rules?
	local hooks: { [string]: number } = {}
	for _, key in Coin.HOOKS do
		hooks[key :: string] = SkillService.PassiveHook(player, key :: string)
	end
	return Coin.rules(hooks)
end

local function publish(player: Player)
	if not PlayerStateService.HasState(player) or PlayerStateService.Get(player, { "skills" }) == nil then
		return
	end
	local fever = fevers[player]
	local left = if fever then fever.endsAt - os.clock() else 0
	PlayerStateService.Set(player, { "skills", "coins" }, {
		purse = purses[player] or 0,
		fever = if left > 0 then Workspace:GetServerTimeNow() + left else nil,
	})
end

local function coinFolder(): Folder
	local existing = folder
	if existing and existing.Parent then
		return existing
	end
	local made = Instance.new("Folder")
	made.Name = "FortuneCoins"
	made.Parent = Workspace
	folder = made
	return made
end

-- The ground under `position`: terrain and collidable parts a little above or below it (never a player, a monster, a
-- pet or another coin); the point itself when nothing is hit. The disc stands on its edge, so its centre is lifted.
local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude
groundParams.RespectCanCollide = true
local function groundAt(position: Vector3): Vector3
	local skip: { Instance } = { coinFolder() }
	for _, name in { "Monsters", "VaelthornPets" } do
		local found = Workspace:FindFirstChild(name)
		if found then
			table.insert(skip, found)
		end
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(skip, player.Character)
		end
	end
	groundParams.FilterDescendantsInstances = skip
	local hit = Workspace:Raycast(position + Vector3.new(0, 4, 0), Vector3.new(0, -12, 0), groundParams)
	return if hit then hit.Position + Vector3.new(0, SIZE.Y / 2, 0) else position
end

-- A small gold disc standing on its edge, with a soft light (no assets).
local function makeCoin(owner: Player, at: Vector3): BasePart
	local part = Instance.new("Part")
	part.Name = "Coin"
	part.Shape = Enum.PartType.Cylinder
	part.Size = SIZE
	part.Color = GOLD
	part.Material = Enum.Material.Metal
	part.Reflectance = 0.15
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.CFrame = CFrame.new(at) * CFrame.Angles(0, math.rad(random:NextInteger(0, 179)), 0)
	part:SetAttribute("Owner", owner.UserId)
	local light = Instance.new("PointLight")
	light.Color = GLOW
	light.Brightness = 1.2
	light.Range = 6
	light.Shadows = false
	light.Parent = part
	part.Parent = coinFolder()
	return part
end

local function removeAt(index: number)
	local coin = table.remove(ground, index)
	if coin then
		coin.part:Destroy()
	end
end

local function drop(owner: Player, position: Vector3)
	-- a crowded floor loses the owner's oldest coin first
	local mine = 0
	for _, coin in ground do
		if coin.owner == owner then
			mine += 1
		end
	end
	if mine >= LuckData.coin.maxOnGround then
		for i, coin in ground do
			if coin.owner == owner then
				removeAt(i)
				break
			end
		end
	end
	local offset = Vector3.new(random:NextNumber(-1, 1), 0, random:NextNumber(-1, 1))
	table.insert(ground, { owner = owner, part = makeCoin(owner, groundAt(position + offset)), droppedAt = os.clock() })
end

-- Starts or lengthens the Fever by `coins` coins.
local function feed(player: Player, rules: Coin.Rules, coins: number)
	local now = os.clock()
	local current = fevers[player]
	local endsAt = Coin.feverEnd(now, if current and current.endsAt > now then current.endsAt else nil, rules, coins)
	fevers[player] = { endsAt = endsAt, luck = rules.luck }
	local entity = EntityService.GetPlayerEntity(player)
	if entity and rules.move > 0 then
		StatusEffectService.Apply(entity, "statBuff", {
			duration = endsAt - now,
			stats = { moveSpeed = rules.move },
			source = player,
			skillId = FEVER_ID,
		})
	end
	publish(player)
end

local function pick(player: Player, rules: Coin.Rules)
	if Coin.onPick(rules, purses[player] or 0) == "purse" then
		purses[player] = (purses[player] or 0) + 1
		publish(player)
	else
		feed(player, rules, 1)
	end
	local hp, mana = Coin.heal(rules, StatService.GetValue(player, "maxHp"), StatService.GetValue(player, "maxMana"))
	if hp > 0 then
		ResourceService.Add(player, "hp", hp)
	end
	if mana > 0 then
		ResourceService.Add(player, "mana", mana)
	end
end

local function step(dt: number)
	local now = os.clock()
	for i = #ground, 1, -1 do
		local coin = ground[i]
		if coin.owner.Parent == nil or Coin.expired(coin.droppedAt, now) then
			removeAt(i)
			continue
		end
		local char = coin.owner.Character
		local root = if char then char:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
		if not root or ResourceService.IsDead(coin.owner) then
			continue
		end
		local rules = rulesOf(coin.owner)
		if not rules then
			continue -- the node is gone (another build set): the coin waits and expires
		end
		local offset = root.Position - coin.part.Position
		local distance = offset.Magnitude
		local reach = Coin.reach(distance, rules)
		if reach == "pick" then
			removeAt(i)
			pick(coin.owner, rules)
		elseif reach == "pull" then
			local moved = coin.part.Position + offset * Coin.pullFraction(distance, dt)
			coin.part.CFrame = CFrame.new(moved) * coin.part.CFrame.Rotation
		end
	end
	for player, fever in fevers do
		if fever.endsAt <= now then
			fevers[player] = nil
			publish(player)
		end
	end
end

local function onMonsterKilled(info: any, credit: { Player })
	if info.boss or info.noLoot or not Coin.dropsFrom(info.variant) or typeof(info.position) ~= "Vector3" then
		return
	end
	for _, player in credit do
		if rulesOf(player) then
			drop(player, info.position)
		end
	end
end

-- Purse: every kept coin into one Fever.
local function spendPurse(player: Player): (boolean, string?)
	local rules = rulesOf(player)
	local count = purses[player] or 0
	if not rules or count <= 0 or ResourceService.IsDead(player) then
		return false, "skills.coin.emptyPurse"
	end
	purses[player] = 0
	feed(player, rules, count)
	return true, nil
end

-- The running Fever as timed luck (PathService.GetLuck); nothing in PvP is decided there (Logic/Luck options).
local function timedLuck(player: Player): { Luck.Timed }
	local fever = fevers[player]
	if not fever or fever.luck <= 0 or fever.endsAt <= os.clock() then
		return {}
	end
	return { { field = "monsterItem", value = fever.luck, endsAt = fever.endsAt } }
end

local function forget(player: Player)
	purses[player] = nil
	fevers[player] = nil
	for i = #ground, 1, -1 do
		if ground[i].owner == player then
			removeAt(i)
		end
	end
end

function CoinService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CombatService = registry.Get("CombatService")
	SkillService = registry.Get("SkillService")
	PathService = registry.Get("PathService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PathService.SetTimedLuck(timedLuck)
end

function CoinService.Start()
	CombatService.MonsterKilled:Connect(onMonsterKilled)
	Net.Handle("SpendPurse", spendPurse)
	Players.PlayerRemoving:Connect(forget)
	-- a new character (slot switch, Reset) starts with an empty purse and no coins or Fever of the last one
	PlayerStateService.Ready:Connect(function(player: Player)
		forget(player)
		publish(player)
	end)
	local acc = 0
	RunService.Heartbeat:Connect(function(dt: number)
		acc += dt
		if acc < STEP then
			return
		end
		local elapsed = acc
		acc = 0
		step(elapsed)
	end)
end

-- Tests and admin: a coin for `player` at `position`.
function CoinService.Drop(player: Player, position: Vector3)
	drop(player, position)
end

return CoinService
