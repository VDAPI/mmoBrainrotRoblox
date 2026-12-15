--!strict
-- alchemia: kociol (2026-12-15, docs/zespol/alchemia/WDROZENIE.md "Pakiet 2"): the Cauldron of Experiments
-- (Data/Experiments, Logic/Experiment). The server decides everything:
--   * BrewExperiment(ids) / BrewKnown(recipeId): next to the cauldron, 2-3 ingredients one of each and
--     GOLD_PER_LEVEL x level gold, taken at once; a hit gives the Strange Potion and the page of the Book of Alchemy
--     (character.cauldron.found, QuestEvents "discover" for the titles and the aura), a miss the Murky Brew (fumes round
--     the brewer for MURKY_SECONDS). BrewKnown only for a found page, the ingredients picked from the backpack.
--   * The cauldron bubbles BREW_SECONDS for everyone: the anchor's attributes (BrewSeq, BrewColor, BrewColor2,
--     BrewUntil, then ResultSeq, Result, ResultColor) drive the clients' effects (Controllers/CauldronController).
--     The result shows to the brewer after the same time; the first discovery of a recipe on this server is announced
--     to everyone then (AnnounceService).
--   * A Strange Potion used from the backpack (use kind "strange") starts its effect (character.cauldron.fx). Looks are
--     built on the character by the server (Util/CosmeticLook layers, a Highlight, glowing eyes, the emote fire), so
--     everyone sees them; size and transparency are the model attributes StrangeScale / StrangeGhost that every client
--     draws (Controllers/StrangeFxController), never the hitbox. Size never shows in the arena, in PvP, in a duel or on
--     a mount (Logic/Experiment.sizeAllowed).
--   * Useful potions: GatherService (Gatherer), FishingService (Angler) and the minimap (Tracker) read the state through
--     Logic/Experiment; Lightfoot is this service's walk bonus (StatService.SetWalkBonus) out of combat, on foot.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Cauldron = require(script.Parent.Parent.World.Cauldron)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)

local Clock = require(Shared.Util.Clock)
local CosmeticLook = require(Shared.Util.CosmeticLook)
local Experiment = require(Shared.Logic.Experiment)
local Experiments = require(Shared.Data.Experiments)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Items = require(Shared.Data.Items)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Time = require(Shared.Logic.Time)
local Types = require(Shared.Types)

local log = Log.new("ExperimentService")

local ExperimentService = {
	Name = "ExperimentService",
	Deps = {
		"PlayerStateService",
		"InventoryService",
		"CharacterService",
		"WorldService",
		"StatService",
		"ResourceService",
		"PvpService",
		"MountService",
		"AnnounceService",
	},
}

-- Instances this service adds to a character (all named FX_NAME, removed together)
local FX_NAME = "VaelthornStrange"
-- Tags the clients read (Controllers/StrangeFxController)
ExperimentService.NIGHT_EYES_TAG = "VaelthornNightEyes"
ExperimentService.EMOTE_FX_TAG = "VaelthornEmoteFx"

local TICK = 1 -- seconds between the checks of effects, looks and the walk bonus
local NEAR_SLACK = 3 -- studs over the cauldron's range the server still accepts (lag)

local PlayerStateService: any
local InventoryService: any
local CharacterService: any
local WorldService: any
local StatService: any
local ResourceService: any
local PvpService: any
local MountService: any
local AnnounceService: any
local registry: any

local anchor: BasePart? = nil
local brewSeq = 0
local resultSeq = 0
local busy: { [Player]: boolean } = {}
-- recipes discovered on this server so far (the first one is announced)
local serverFound: { [string]: boolean } = {}
-- Lightfoot: whether the bonus counts now (changes refresh the walk speed)
local walkBonusOn: { [Player]: boolean } = {}

local function stateOf(player: Player): (Types.CharacterData?, Experiment.State?)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return nil, nil
	end
	return char, Experiment.sanitize((char :: any).cauldron)
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

function ExperimentService.Near(player: Player): boolean
	local root = rootOf(player)
	if not anchor or not root then
		return false
	end
	local offset = root.Position - anchor.Position
	return Vector3.new(offset.X, 0, offset.Z).Magnitude <= Experiments.CAULDRON.range + NEAR_SLACK
end

local function optional(name: string): any
	local ok, service = pcall(registry.Get, name)
	return if ok then service else nil
end

-- Whether a size change may show on the player now.
local function sizeAllowed(player: Player, char: Types.CharacterData): boolean
	local arena = optional("ArenaService")
	local duel = optional("DuelService")
	local tourney = optional("TourneyService")
	return ServerMode.isWorld()
		and Experiment.sizeAllowed({
			pvp = char.pvpEnabled == true,
			arena = PvpService.InArena(player) or (arena ~= nil and arena.InMatch(player)),
			duel = duel ~= nil and duel.InDuel(player),
			fight = PvpService.InPvpCombat(player) or (tourney ~= nil and tourney.InTourney(player)),
			riding = MountService.IsRiding(player),
		})
end

-- Looks ----------------------------------------------------------------------------------------------------------

local function weldTo(part: BasePart, to: BasePart, offset: CFrame)
	part.CFrame = to.CFrame * offset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = to
	weld.Part1 = part
	weld.Parent = part
end

local function bare(name: string, size: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	return part
end

local function addEyes(model: Model, color: string)
	local head = model:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return
	end
	for _, side in { -1, 1 } do
		local eye = bare(FX_NAME, Vector3.new(0.18, 0.12, 0.05))
		eye.Material = Enum.Material.Neon
		eye.Color = Color3.fromHex(color)
		weldTo(eye, head, CFrame.new(side * 0.22, 0.12, -head.Size.Z / 2 - 0.02))
		eye.Parent = model
		CollectionService:AddTag(eye, ExperimentService.NIGHT_EYES_TAG)
	end
	local light = Instance.new("PointLight")
	light.Name = FX_NAME
	light.Color = Color3.fromHex(color)
	light.Brightness = 0.8
	light.Range = 5
	light.Shadows = false
	light.Parent = head
	CollectionService:AddTag(light, ExperimentService.NIGHT_EYES_TAG)
end

local function addBreath(model: Model, color: string)
	local head = model:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return
	end
	local mouth = bare(FX_NAME, Vector3.new(0.2, 0.2, 0.2))
	mouth.Transparency = 1
	weldTo(mouth, head, CFrame.new(0, -0.25, -head.Size.Z / 2 - 0.1))
	mouth.Parent = model
	local fire = Instance.new("ParticleEmitter")
	fire.Name = FX_NAME
	fire.EmissionDirection = Enum.NormalId.Front
	fire.Color = ColorSequence.new(Color3.fromRGB(255, 230, 160), Color3.fromHex(color))
	fire.LightEmission = 1
	fire.Rate = 45
	fire.Lifetime = NumberRange.new(0.5, 0.8)
	fire.Speed = NumberRange.new(9, 13)
	fire.SpreadAngle = Vector2.new(12, 12)
	fire.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.4),
		NumberSequenceKeypoint.new(1, 1.8),
	})
	fire.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(1, 1),
	})
	fire.Acceleration = Vector3.new(0, 3, 0)
	fire.Drag = 2
	fire.Enabled = false
	fire.Parent = mouth
	CollectionService:AddTag(fire, ExperimentService.EMOTE_FX_TAG)
end

local function addTint(model: Model, color: string)
	local highlight = Instance.new("Highlight")
	highlight.Name = FX_NAME
	highlight.FillColor = Color3.fromHex(color)
	highlight.OutlineColor = Color3.fromHex(color)
	highlight.FillTransparency = 0.78
	highlight.OutlineTransparency = 0.7
	highlight.DepthMode = Enum.HighlightDepthMode.Occluded
	highlight.Adornee = model
	highlight.Parent = model
end

-- Builds what the active effects draw on the player's model (only when it changed).
local function applyLooks(player: Player, force: boolean?)
	local model = player.Character
	local char, state = stateOf(player)
	if not model or not char or not state then
		return
	end
	local now = Clock.now()
	local scale = Experiment.scaleOf(state, now, sizeAllowed(player, char))
	local key = Experiment.lookKey(state, now, scale)
	if not force and model:GetAttribute("StrangeKey") == key then
		return
	end
	model:SetAttribute("StrangeKey", key)
	CosmeticLook.clearNamed(model, FX_NAME)
	model:SetAttribute("StrangeScale", if scale ~= 1 then scale else nil)
	local ghost = Experiment.ghostOf(state, now)
	model:SetAttribute("StrangeGhost", if ghost > 0 then ghost else nil)
	for _, id in Experiment.active(state, now) do
		local look = Experiment.lookOf(id)
		local recipe = Experiments.get(id)
		local color = if recipe then recipe.color else Experiments.MURKY_COLOR
		local color2 = if recipe then recipe.color2 else Experiments.MURKY_COLOR2
		if look then
			if look.style then
				CosmeticLook.addStyle(model, look.style, color, color2, FX_NAME)
			end
			if look.eyes then
				addEyes(model, look.eyes)
			end
			if look.breath then
				addBreath(model, look.breath)
			end
			if look.tint then
				addTint(model, look.tint)
			end
		end
	end
end

-- Effects --------------------------------------------------------------------------------------------------------

local function setFx(player: Player, fx: { [string]: number })
	PlayerStateService.Set(player, { "character", "cauldron", "fx" }, fx)
	applyLooks(player)
	StatService.RefreshWalkSpeed(player)
end

local function useStrange(player: Player, index: number, item: Types.ItemInstance): (boolean, string?)
	local def = Items.get(item.id)
	local recipe = def and def.use and def.use.target and Experiments.get(def.use.target)
	local _, state = stateOf(player)
	if not recipe or not state then
		return false, "error.badRequest"
	end
	if InventoryService.ConsumeAt(player, index) == nil then
		return false, "error.badRequest"
	end
	setFx(player, Experiment.drink(state.fx, recipe, Clock.now()))
	Net.Fire(player, "Toast", "cauldron.drunk", { name = `#item:{recipe.itemId}:0`, min = recipe.minutes }, "success")
	return true, nil
end

-- Lightfoot: the walk speed multiplier now (StatService asks on every walk speed update).
local function walkBonus(player: Player): number
	local _, state = stateOf(player)
	if not state or not Experiment.isActive(state, "lightfoot", Clock.now()) then
		walkBonusOn[player] = nil
		return 1
	end
	if ResourceService.InCombat(player) then
		walkBonusOn[player] = false
		return 1
	end
	walkBonusOn[player] = true
	return Experiments.LIGHTFOOT
end

local function tickPlayer(player: Player)
	local _, state = stateOf(player)
	if not state then
		return
	end
	local now = Clock.now()
	-- expired effects out of the save
	local kept: { [string]: number } = {}
	local dropped = false
	for id, untilTs in state.fx do
		if untilTs > now then
			kept[id] = untilTs
		else
			dropped = true
		end
	end
	if dropped then
		PlayerStateService.Set(player, { "character", "cauldron", "fx" }, kept)
	end
	applyLooks(player)
	-- Lightfoot follows combat: refresh the walk speed when the bonus switches on or off
	local was = walkBonusOn[player]
	local should = Experiment.isActive(state, "lightfoot", now) and not ResourceService.InCombat(player)
	if (was == true) ~= should or dropped then
		StatService.RefreshWalkSpeed(player)
	end
end

-- Brewing --------------------------------------------------------------------------------------------------------

local function today(): number
	return Time.dayNumber(Clock.now())
end

local function showBrew(ids: { string })
	local a = anchor
	if not a then
		return
	end
	local c1, c2 = Experiment.mixColors(ids)
	brewSeq += 1
	a:SetAttribute("BrewColor", c1)
	a:SetAttribute("BrewColor2", c2)
	a:SetAttribute("BrewUntil", Workspace:GetServerTimeNow() + Experiments.BREW_SECONDS)
	a:SetAttribute("BrewSeq", brewSeq)
end

local function showResult(recipe: Experiments.Recipe?)
	local a = anchor
	if not a then
		return
	end
	resultSeq += 1
	a:SetAttribute("Result", if recipe then "found" else "murky")
	a:SetAttribute("ResultColor", if recipe then recipe.color else Experiments.MURKY_COLOR)
	a:SetAttribute("ResultSeq", resultSeq)
end

local function brew(player: Player, ids: { string }): (boolean, string?, any)
	local char, state = stateOf(player)
	if not char or not state or ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	if busy[player] then
		return false, "cauldron.error.busy"
	end
	if not ExperimentService.Near(player) then
		return false, "npc.error.tooFar"
	end
	local bad = Experiment.check(ids)
	if bad then
		return false, bad
	end
	for _, id in ids do
		if InventoryService.Count(player, id) < 1 then
			return false, "smith.missing"
		end
	end
	local cost = Experiment.goldCost(char.level)
	if char.gold < cost then
		return false, "shop.error.gold"
	end
	local recipe = Experiment.match(ids)
	if recipe and not InventoryService.CanFit(player, { ItemRoll.makeStack(recipe.itemId, 1, "check") }) then
		return false, "inventory.full"
	end
	-- everything is taken and given now (a leave during the show loses nothing); the show only delays the reveal
	for _, id in ids do
		InventoryService.Remove(player, id, 1)
	end
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - cost
	end)
	Analytics.gold(player, -cost, balance, "cauldron")
	local day = today()
	local page = false
	local first = false
	if recipe then
		InventoryService.GiveNew(player, recipe.itemId, 1)
		if state.found[recipe.id] == nil then
			page = true
			PlayerStateService.Set(player, { "character", "cauldron", "found", recipe.id }, day)
			QuestEvents.fire(player, "discover", { id = recipe.id })
		end
		if not serverFound[recipe.id] then
			serverFound[recipe.id] = true
			first = true
		end
	end
	if state.since <= 0 then
		PlayerStateService.Set(player, { "character", "cauldron", "since" }, day)
	end
	PlayerStateService.Set(player, { "character", "cauldron", "brews" }, state.brews + 1)
	log:info("%s brewed %s -> %s", player.Name, Experiment.key(ids), if recipe then recipe.id else "murky")

	busy[player] = true
	showBrew(ids)
	task.delay(Experiments.BREW_SECONDS, function()
		busy[player] = nil
		showResult(recipe)
		if player.Parent ~= Players then
			return
		end
		if not recipe then
			local _, now = stateOf(player)
			if now then
				setFx(player, Experiment.drink(now.fx, nil, Clock.now()))
			end
		elseif first then
			AnnounceService.Server("cauldron.announce", { player = player.Name, name = `#item:{recipe.itemId}:0` })
		end
	end)
	return true,
		nil,
		{
			id = if recipe then recipe.id else nil,
			found = recipe ~= nil,
			page = page,
			first = first,
			seconds = Experiments.BREW_SECONDS,
		}
end

local function brewExperiment(player: Player, ids: any): (boolean, string?, any)
	if Experiment.check(ids) then
		return false, Experiment.check(ids)
	end
	return brew(player, ids :: { string })
end

local function brewKnown(player: Player, recipeId: string): (boolean, string?, any)
	local recipe = Experiments.get(recipeId)
	local _, state = stateOf(player)
	if not recipe or not state or state.found[recipe.id] == nil then
		return false, "error.badRequest"
	end
	return brew(player, table.clone(recipe.ingredients))
end

-- The cauldron in the city -------------------------------------------------------------------------------------

local function placeCauldron()
	local spot = Experiments.CAULDRON
	if not WorldService.WaitBuilt(spot.map, 900) then
		log:warn("map %s not built, placing the cauldron anyway", spot.map)
	end
	local own = Cauldron.findOwn()
	if own then
		anchor = Cauldron.prepare(own)
		log:info("using the Workspace cauldron %s", own:GetFullName())
		return
	end
	local floor = WorldService.FloorAt(spot.map, spot.x, spot.z)
	local model = Cauldron.build(floor, spot.facing)
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(spot.map)
	model.Parent = folder or world or Workspace
	anchor = Cauldron.prepare(model)
end

function ExperimentService.Init(reg)
	registry = reg
	PlayerStateService = reg.Get("PlayerStateService")
	InventoryService = reg.Get("InventoryService")
	CharacterService = reg.Get("CharacterService")
	WorldService = reg.Get("WorldService")
	StatService = reg.Get("StatService")
	ResourceService = reg.Get("ResourceService")
	PvpService = reg.Get("PvpService")
	MountService = reg.Get("MountService")
	AnnounceService = reg.Get("AnnounceService")
	InventoryService.UseHandlers.strange = useStrange
	StatService.SetWalkBonus(walkBonus)
end

function ExperimentService.Start()
	Net.Handle("BrewExperiment", brewExperiment)
	Net.Handle("BrewKnown", brewKnown)
	if ServerMode.isWorld() then
		task.spawn(placeCauldron)
	end
	CharacterService.ModelSpawned:Connect(function(player: Player)
		task.defer(function()
			if PlayerStateService.HasState(player) then
				applyLooks(player, true)
			end
		end)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		busy[player] = nil
		walkBonusOn[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			for _, player in Players:GetPlayers() do
				if PlayerStateService.HasState(player) then
					local ok, err = pcall(function()
						tickPlayer(player)
					end)
					if not ok then
						log:warn("tick %s: %s", player.Name, tostring(err))
					end
				end
			end
		end
	end)
end

return ExperimentService
