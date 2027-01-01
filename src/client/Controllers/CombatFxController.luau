--!strict
-- Draws the server's batched "CombatFx" events locally (ARCHITECTURE §7):
--   dmg    : floating damage number + hit flash. S29: text and style come from Logic/DamageText (our hits big
--            and white, "✽1 234!" crits warm orange with a pop, others' hits smaller and dimmer, hits on us
--            red, "Absorbed" / "Immune" / "Dodge", DoT ticks small in their element's colour); numbers of one
--            target stack upwards instead of overlapping (DamageText.newStack: at most 6, fast hits merge)
--   heal   : green "+N" (heals and heal-over-time ticks)
--   atk    : swing (melee) or projectile (arrow / bolt) from attacker to target; S22: players play the attack
--            pose of their weapon (AnimationController.Attack) with a rarity-coloured trail on the blade, arrows
--            fly from the bow on an arc and stick in the target, crossbow bolts fly straight, wand / staff bolts
--            leave the tip in the weapon's element colour; the hit flash and the number of that attack wait for
--            the blow / the arrival (at most 0.5 s), the server's damage itself is not delayed
--   tele   : red ground telegraph that fills during the windup (circle / cone / line / ring); S117: telegraphs 2.0
--            (Vfx/GroundTelegraph: from the edge to the centre, pulsing rim, flash and effect at the blow)
--            S134e: a lethal blow (`x`) dark crimson, thick-rimmed, pulsing faster at the end
--   reward : "+EXP · +gold" above our character; walka-C: added up over close kills into one line over the skill bar
--            (Logic/RewardTally, Hud/RewardTicker: "+480 EXP · +42 zł ×4", never "+0 zł")
--   hz / hzx / hzc : S159 dodgeable hazards (Vfx/HazardFx: projectiles, lobs, waves, rings, breaths); the caster
--            poses (a boss pattern gathers like a telegraph), "hzx" bursts a bolt that hit, "hzc" clears a cast
--   aw     : S159 a monster's basic attack draws back before the blow lands (its "atk" then strikes without a
--            second windup); a hit with `bg` (a heavy blow on us) flashes the screen red and shakes the camera
-- Damage numbers: setting "all / mine and received / off" (settings.dmgMode, DamageText.mode; the old
-- dmgNumbers = false counts as "off"); telegraphs and hit flashes always show. Tuning in Data/DamageNumbers.
-- S110: the attack and telegraph visuals run on the effect clock (Vfx/Clock: delays, tweens, trails, flights), so
-- AnimLab freezes them with the pose; damage numbers and floating texts stay on real time (they are not motion).
-- S111: sounds through SfxController (Data/Sfx): a basic attack's draw / swing / release on the effect clock, the
-- hit's material plus hit.crit, block, miss, a monster's attack and pain, the telegraph warning and the caster's attack
-- after the windup, the gold clink of a reward.
-- S113 (DESIGN-16 §5): a basic attack plays its combo step (AnimationController.Attack); the effects of the moment of
-- the hit (dust and smoke of a smash, the holy flash, the shot of a ranged weapon, the release sound) run once as
-- `onHit` at the server's hit time (a clip's "Hit" marker or AttackMotions.SERVER_HIT), the swing sounds at the start
-- of the blow and the weapon trail (Vfx/Library.weaponTrail basic) by the step's timing; keys from
-- AttackMotions.SFX through Logic/SfxRules.attackKeys. A basic hit (dmg without `sk`) sprays sparks by the target's
-- material (Data/HitFx, the material rule of the hit sounds; players are "armor") back towards the attacker, and the
-- struck character leans away from the blow, a generated monster turns its body away (AnimationController).
-- walka-C (owner 2026-12-15, audit walka-liczby): the colour says good or bad for me (what saved me light blue, my blow
-- that came to nothing grey, a party member's damage dim red, crits warm orange "✽1 038!", gold only for loot); my skill
-- hits keep white glyphs with an outline in the skill's colour, the skill's name is 21 px in that colour; the numbers
-- follow the UI scale (a phone keeps at most DamageNumbers.phoneMaxPerTarget over one target); a crowd (at least
-- DamageNumbers.crowdPlayers other players near, counted once a second) turns "all" into "mine" by itself.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local AttackMotions = require(ReplicatedStorage.Shared.Data.AttackMotions)
local BasicBlow = require(ReplicatedStorage.Shared.Logic.BasicBlow)
local AttackPose = require(ReplicatedStorage.Shared.Logic.AttackPose)
local BossFx = require(script.Parent.Parent.Vfx.BossFx)
local BossMotions = require(ReplicatedStorage.Shared.Data.BossMotions)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local ClipFit = require(ReplicatedStorage.Shared.Logic.ClipFit)
local Config = require(ReplicatedStorage.Shared.Config)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local DamageNumbers = require(ReplicatedStorage.Shared.Data.DamageNumbers)
local DamageText = require(ReplicatedStorage.Shared.Logic.DamageText)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local HitFx = require(ReplicatedStorage.Shared.Data.HitFx)
local SkillJuice = require(ReplicatedStorage.Shared.Logic.SkillJuice)
local SkillVfx = require(ReplicatedStorage.Shared.Data.SkillVfx)
local HitFeel = require(ReplicatedStorage.Shared.Logic.HitFeel)
local MonsterAbilities = require(ReplicatedStorage.Shared.Data.MonsterAbilities)
local MonsterLooks = require(ReplicatedStorage.Shared.Data.MonsterLooks)
local MountData = require(ReplicatedStorage.Shared.Data.Mounts)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Sfx = require(ReplicatedStorage.Shared.Data.Sfx)
local SfxRules = require(ReplicatedStorage.Shared.Logic.SfxRules)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Telegraph = require(ReplicatedStorage.Shared.Logic.Telegraph)
local BossCast = require(ReplicatedStorage.Shared.Logic.BossCast)
local TelegraphCue = require(ReplicatedStorage.Shared.Logic.TelegraphCue)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local WallClock = require(ReplicatedStorage.Shared.Util.Clock)
local BossCastBar = require(script.Parent.Parent.Vfx.BossCastBar)
local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)
local FightView = require(script.Parent.Parent.UI.FightView)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UI.UiArtState)
local Clock = require(script.Parent.Parent.Vfx.Clock)
local GroundTelegraph = require(script.Parent.Parent.Vfx.GroundTelegraph)
local HazardGesture = require(ReplicatedStorage.Shared.Logic.HazardGesture)
local HazardPatterns = require(ReplicatedStorage.Shared.Data.HazardPatterns)
local Hazards = require(ReplicatedStorage.Shared.Logic.Hazards)
local MonsterMotions = require(ReplicatedStorage.Shared.Data.MonsterMotions)
local Library = require(script.Parent.Parent.Vfx.Library)
local MonsterCue = require(script.Parent.Parent.Vfx.MonsterCue) -- walka-D
local PhoneLayout = require(script.Parent.Parent.UI.PhoneLayout)
local RewardTicker = require(script.Parent.Parent.UI.Screens.Hud.RewardTicker)
local Scale = require(script.Parent.Parent.UI.Scale)
local LmShots = require(script.Parent.Parent.Vfx.LmShots)
local MonsterBox = require(script.Parent.Parent.Util.MonsterBox)
local MotionFx = require(script.Parent.Parent.Vfx.MotionFx)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local Textures = require(script.Parent.Parent.Vfx.Textures)
local HazardFx = require(script.Parent.Parent.Vfx.HazardFx)
local WkFx = require(script.Parent.Parent.Vfx.WkFx)

-- S136: colours of the 3D effects (world, not interface): the old gold and magic blue of the legacy UI palette
-- (walka-C: the plain gold went with the reward text; gold is the loot's).
-- Single colours share one table: only 200 top-level locals fit in a script, and this one sits at the limit (numbers and
-- strings are free, Luau folds them; tables, functions and changing values are not).
local TINT = {
	WORLD_GOLD_BRIGHT = Color3.fromHex("#E8C25A"),
	WORLD_MAGIC = Color3.fromHex("#4A8FE7"),
	TELEGRAPH_COLOR = Color3.fromHex(Config.Telegraph.cue.run),
	LETHAL_COLOR = Color3.fromHex(Config.Telegraph.lethalArea), -- S134e
	SHIELD_FLASH = Color3.fromHex("#9FC8FF"),
	MONSTER_SLASH = Color3.fromHex("#FFE2B0"),
	MONSTER_MAGIC = Color3.fromHex("#C77BFF"),
	DUST_TINT = Color3.fromHex(HitFx.smashTint), -- S113: the smoke of a smash
	SHARD_COLOR = Color3.fromHex("#F4EEE0"),
}

local CombatFxController = {
	Name = "CombatFxController",
	Deps = {
		"EffectsController",
		"AnimationController",
		"MonsterViewController",
		"VfxController",
		"DungeonController",
		"SfxController",
	},
}

local AnimationController: any
local SfxController: any
local VfxController: any
local MonsterView: any
local DungeonController: any = nil

local player = Players.LocalPlayer

-- Audit lochy R01 (WSPOLNE §4): the inside of a physical blow is the "get out" orange (was red #D64A3E); a lethal
-- blow's inside is pale under its striped rim (was dark crimson, banned)

local ELEMENT_COLORS: { [string]: Color3 } = {
	fire = Color3.fromHex("#FF7A1A"),
	ice = Color3.fromHex("#7FD4FF"),
	lightning = Color3.fromHex("#E8E25A"),
	poison = Color3.fromHex("#7ACB3A"),
}

-- S29: colours of the number styles (Data/DamageNumbers.styles); DoT ticks use DOT_COLORS by element.
-- walka-C: crits warm orange (gold is the loot's alone), "guard" (what saved me) light blue, "ally" (a party member's
-- damage taken) a dimmed red, a critical heal a brighter green.
local STYLE_COLORS: { [string]: Color3 } = {
	mine = Color3.new(1, 1, 1),
	mineCrit = Color3.fromHex("#FF8A3D"),
	other = Color3.fromHex("#E4DED2"),
	otherCrit = Color3.fromHex("#E9A27A"),
	guard = Color3.fromHex("#8FD3FF"),
	ally = Color3.fromHex("#D98A84"),
	healCrit = Color3.fromHex("#7DF28C"),
	received = Color3.fromHex("#FF5A4E"),
	receivedCrit = Color3.fromHex("#FF2E22"),
	absorbed = Color3.fromHex("#A9B2BD"),
	immune = Color3.fromHex("#C9C3E6"),
	dodge = Color3.fromHex("#B8B4AA"),
	blocked = Color3.fromHex("#9FB7D9"), -- S64: cool steel, unlike dodge and absorbed
	heal = Color3.fromHex("#5BD66B"),
	hot = Color3.fromHex("#8FE39A"),
	dot = Color3.fromHex("#C9A0FF"),
}
local DOT_COLORS: { [string]: Color3 } = {
	fire = Color3.fromHex("#FF7A1A"),
	ice = Color3.fromHex("#7FD4FF"),
	lightning = Color3.fromHex("#E8E25A"),
	poison = Color3.fromHex("#7ACB3A"),
	bleed = Color3.fromHex("#D97BA0"), -- walka-C: a dusky rose, never the red of damage taken (no blood)
	holy = Color3.fromHex("#FFE8A0"),
}

local fxFolder: Folder
local guiFolder: Folder
-- S29: the billboards live in their own ScreenGui with ResetOnSpawn = false (they survive our respawn).
local numbersGui: ScreenGui? = nil
local pool: { BillboardGui } = {}
-- Hit flashes: at most MAX_FLASHES Highlights (Roblox draws 31 at once); the least recently used is reused. walka-B
-- (P7): a phone keeps HitFx.phoneFlashes.
local PHONE = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
local MAX_FLASHES = if PHONE then HitFx.phoneFlashes else 20
local flashes: { [Model]: any } = {}
local flashCount = 0

-- Entity lookup ---------------------------------------------------------------------------------------------

local function findModel(entityId: string?): Model?
	if not entityId then
		return nil
	end
	if string.sub(entityId, 1, 1) == "p" then
		for _, other in Players:GetPlayers() do
			local character = other.Character
			if character and character:GetAttribute("EntityId") == entityId then
				return character
			end
		end
		return nil
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		for _, child in monsters:GetChildren() do
			if child:GetAttribute("EntityId") == entityId then
				return child :: Model
			end
		end
	end
	return nil
end

-- Top of a monster's look (S24: MonsterView.top), the bounding box for characters and as a fallback (a monster's from
-- its look, never its blocker column: Util/MonsterBox, owner 2026-11-10).
local function headPosition(model: Model): Vector3
	-- S96: a rider's box holds the mount too; the head of the rider is the top that counts
	local head = model:FindFirstChild("Head")
	if head and head:IsA("BasePart") and model:FindFirstChild("VaelthornMount") then
		return head.Position + Vector3.new(0, head.Size.Y / 2 + 0.5, 0)
	end
	local cframe, size = MonsterBox.of(model)
	local top = if MonsterView then MonsterView.top(model) else nil
	if top then
		return Vector3.new(cframe.Position.X, top + 0.5, cframe.Position.Z)
	end
	return cframe.Position + Vector3.new(0, size.Y / 2 + 0.5, 0)
end

local function centre(model: Model): Vector3
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then root.Position else model:GetPivot().Position
end

-- Floating numbers ---------------------------------------------------------------------------------------

local function numbersContainer(): ScreenGui
	local existing = numbersGui
	if existing and existing.Parent then
		return existing
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "Vaelthorn_CombatNumbers"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.Parent = player:WaitForChild("PlayerGui")
	numbersGui = gui
	table.clear(pool) -- the pooled billboards went with the old container
	return gui
end

local function newBillboard(): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "FloatingText"
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.Size = UDim2.fromOffset(340, 80)
	gui.MaxDistance = DamageNumbers.maxDistance
	gui.Enabled = false
	local label = Instance.new("TextLabel")
	label.Name = "Label"
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = Theme.Fonts.Numbers
	label.TextScaled = false
	label.TextStrokeTransparency = 1
	label.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = label
	-- W28: a rounded dark outline in the number's own hue instead of the flat text stroke, and a sheen gradient
	local stroke = Instance.new("UIStroke")
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	stroke.LineJoinMode = Enum.LineJoinMode.Round
	stroke.Parent = label
	local sheen = Instance.new("UIGradient")
	sheen.Rotation = 90
	sheen.Enabled = false
	sheen.Parent = label
	gui.Parent = numbersContainer()
	return gui
end

local function takeBillboard(): BillboardGui
	local container = numbersContainer()
	while #pool > 0 do
		local gui = table.remove(pool) :: BillboardGui
		if gui.Parent == container then
			return gui
		end
		gui:Destroy()
	end
	return newBillboard()
end

-- One number in the air.
type Live = {
	gui: BillboardGui,
	label: TextLabel,
	scale: UIScale,
	stroke: UIStroke,
	anchor: Attachment,
	tweens: { Tween },
	done: boolean,
	stackId: number?,
	target: string?,
}

type TextOptions = {
	base: number?, -- studs above the anchor at the start (stack slot)
	rise: number?, -- studs it rises
	dim: number?, -- starting transparency
	pop: number?, -- starting scale (crits)
	twitch: boolean?,
	sheen: boolean?, -- W28: light top on the glyphs (crits, heals)
	heavy: boolean?, -- W28: thicker outline (crits)
	edge: Color3?, -- walka-C: the outline's colour (my skill hits: the skill's element) instead of the darkened hue
}

local stack = DamageText.newStack()
local live: { [number]: Live } = {}

local function finish(entry: Live)
	if entry.done then
		return
	end
	entry.done = true
	for _, tween in entry.tweens do
		tween:Cancel()
	end
	entry.gui.Enabled = false
	(entry.gui :: any).Adornee = nil
	entry.anchor:Destroy()
	if entry.stackId then
		live[entry.stackId] = nil
		if entry.target then
			stack:release(entry.target, entry.stackId)
		end
	end
	if #pool < DamageNumbers.poolSize and entry.gui.Parent then
		table.insert(pool, entry.gui)
	else
		entry.gui:Destroy()
	end
end

local function play(entry: Live, instance: Instance, info: TweenInfo, goal: { [string]: any })
	local tween = TweenService:Create(instance, info, goal)
	table.insert(entry.tweens, tween)
	tween:Play()
end

-- Small sideways twitch of a critical number while it pops.
local function twitch(entry: Live)
	task.spawn(function()
		local px = DamageNumbers.twitch
		for _, dx in { px, -px, px * 0.5, 0 } do
			if entry.done then
				return
			end
			entry.label.Position = UDim2.new(0.5, dx, 0.5, 0)
			task.wait(DamageNumbers.popSeconds / 4)
		end
	end)
end

local function floatText(at: Vector3, text: string, color: Color3, size: number, options: TextOptions?): Live
	local o: TextOptions = options or {}
	local gui = takeBillboard()
	local label = gui:FindFirstChild("Label") :: TextLabel
	local scale = label:FindFirstChildOfClass("UIScale") :: UIScale
	local stroke = label:FindFirstChildOfClass("UIStroke") :: UIStroke
	local sheen = label:FindFirstChildOfClass("UIGradient") :: UIGradient
	local anchor = Instance.new("Attachment")
	anchor.WorldPosition = at + Vector3.new((math.random() - 0.5) * 0.8, 0, (math.random() - 0.5) * 0.8)
	anchor.Parent = Workspace.Terrain
	local base = o.base or 0
	local dim = o.dim or 0
	local lifetime = DamageNumbers.lifetime
	local side = if math.random() < 0.5 then -1 else 1
	gui.Adornee = anchor
	gui.StudsOffsetWorldSpace = Vector3.new(0, base, 0)
	gui.StudsOffset = Vector3.zero
	label.Text = text
	label.TextColor3 = color
	label.TextSize = size
	label.TextTransparency = dim
	label.Position = UDim2.fromScale(0.5, 0.5)
	stroke.Color = o.edge or color:Lerp(Color3.new(0, 0, 0), DamageNumbers.strokeDark)
	stroke.Thickness = if o.heavy then DamageNumbers.strokeCrit else DamageNumbers.stroke
	stroke.Transparency = dim
	-- the gradient multiplies the text colour: white text, the gradient carries the hue
	sheen.Enabled = o.sheen == true
	if o.sheen then
		label.TextColor3 = Color3.new(1, 1, 1)
		sheen.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), DamageNumbers.sheen), color)
	end
	scale.Scale = o.pop or DamageNumbers.popAll
	gui.Enabled = true
	local entry: Live =
		{ gui = gui, label = label, scale = scale, stroke = stroke, anchor = anchor, tweens = {}, done = false }
	play(
		entry,
		gui,
		TweenInfo.new(lifetime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ StudsOffsetWorldSpace = Vector3.new(0, base + (o.rise or DamageNumbers.rise), 0) }
	)
	-- W28: a sideways drift in screen space, so fast hits fan out instead of piling into one column
	play(
		entry,
		gui,
		TweenInfo.new(lifetime, Enum.EasingStyle.Sine, Enum.EasingDirection.Out),
		{ StudsOffset = Vector3.new(side * DamageNumbers.drift, 0, 0) }
	)
	local fade = TweenInfo.new(lifetime * 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, lifetime * 0.5)
	play(entry, label, fade, { TextTransparency = 1 })
	play(entry, stroke, fade, { Transparency = 1 })
	-- pop in (Back: overshoots a little), then shrink while fading
	play(
		entry,
		scale,
		TweenInfo.new(DamageNumbers.popSeconds, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
		{ Scale = 1 }
	)
	task.delay(DamageNumbers.popSeconds, function()
		if not entry.done then
			play(
				entry,
				scale,
				TweenInfo.new(
					lifetime * 0.5,
					Enum.EasingStyle.Quad,
					Enum.EasingDirection.In,
					0,
					false,
					lifetime * 0.5 - DamageNumbers.popSeconds
				),
				{ Scale = DamageNumbers.shrink }
			)
		end
	end)
	if o.twitch then
		twitch(entry)
	end
	task.delay(lifetime + 0.05, finish, entry)
	return entry
end

local function myEntityId(): string?
	local character = player.Character
	local id = character and character:GetAttribute("EntityId")
	return if type(id) == "string" then id else nil
end

-- walka-C (SPOJNE 11): other players near, recounted every DamageNumbers.crowdCheck s (a loop over the players, not
-- the monsters), and the entity ids of our party members (their damage taken shows as "ally").
local crowd = 0
local crowdAt = -math.huge
local allies: DamageText.Allies = {}
local alliesFrom: any = nil

local function countCrowd()
	local now = os.clock()
	if now - crowdAt < DamageNumbers.crowdCheck then
		return
	end
	crowdAt = now
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		crowd = 0
		return
	end
	local count = 0
	for _, other in Players:GetPlayers() do
		local body = if other ~= player then other.Character else nil
		local part = body and body:FindFirstChild("HumanoidRootPart")
		if part and part:IsA("BasePart") and (part.Position - root.Position).Magnitude <= DamageNumbers.crowdRadius then
			count += 1
		end
	end
	crowd = count
end

local function partyAllies(): DamageText.Allies
	local party = State.Get({ "party" })
	if party == alliesFrom then
		return allies
	end
	alliesFrom = party
	local list: DamageText.Allies = {}
	if type(party) == "table" and type(party.members) == "table" then
		for _, member in party.members do
			if type(member) == "table" and type(member.id) == "number" and member.id ~= player.UserId then
				list[`p{member.id}`] = true
			end
		end
	end
	allies = list
	return list
end

local function numberMode(): DamageText.Mode
	countCrowd()
	return DamageText.effective(DamageText.mode(State.Get({ "account", "settings" })), crowd)
end

-- walka-C (P4): the numbers follow the UI scale within DamageNumbers' bounds, never under minSize pixels; a phone keeps
-- fewer of them over one target.
local function numberSize(size: number): number
	local scale = math.clamp(Fusion.peek(Scale.Value), DamageNumbers.minScale, DamageNumbers.maxScale)
	return math.max(DamageNumbers.minSize, math.floor(size * scale + 0.5))
end

local stackPhone: boolean? = nil
local function fitStack()
	local phone = Fusion.peek(PhoneLayout.Compact) == true
	if phone ~= stackPhone then
		stackPhone = phone
		stack:setLimit(if phone then DamageNumbers.phoneMaxPerTarget else nil)
	end
end

local function styleColor(result: DamageText.Result): Color3
	if result.style == "dot" and result.element then
		return DOT_COLORS[result.element] or STYLE_COLORS.dot
	end
	return STYLE_COLORS[result.style] or STYLE_COLORS.mine
end

-- Draws one formatted number above `model`, stacked with the other numbers of `targetId` (S29).
-- walka-C: `edge` (my skill hits) outlines the number in the skill's colour.
local function showNumber(model: Model, targetId: string, result: DamageText.Result, skill: boolean, edge: Color3?)
	local style = DamageNumbers.styles[result.style] or DamageNumbers.styles.mine
	local now = os.clock()
	fitStack()
	local placement = stack:add(targetId, now, result.style, result.amount)
	if placement.action == "merge" then
		local entry = live[placement.id]
		if entry and not entry.done then
			entry.label.Text = DamageText.sumText(result.style, placement.sum, placement.hits)
			entry.scale.Scale = 1.15
			play(entry, entry.scale, TweenInfo.new(DamageNumbers.popSeconds), { Scale = 1 })
			return
		end
		-- The merged number is gone already: draw a new one.
		stack:release(targetId, placement.id)
		placement = stack:add(targetId, now, "none", result.amount)
	end
	if placement.evict then
		local old = live[placement.evict]
		if old then
			finish(old)
		end
	end
	local size = numberSize(style.size + (if skill and result.style ~= "dot" then DamageNumbers.skillBonus else 0))
	local entry = floatText(headPosition(model), result.text, styleColor(result), size, {
		base = placement.slot * DamageNumbers.stackStep,
		rise = style.rise,
		dim = style.dim,
		pop = style.pop,
		twitch = result.crit,
		sheen = result.crit or result.style == "heal" or result.style == "healCrit",
		heavy = result.crit,
		edge = edge,
	})
	entry.stackId = placement.id
	entry.target = targetId
	live[placement.id] = entry
end

type Flash = { highlight: Highlight, used: number }

local function flashEntry(model: Model): Flash
	local existing = flashes[model]
	if existing then
		return existing
	end
	local entry: Flash? = nil
	if flashCount >= MAX_FLASHES then
		-- Reuse the least recently used Highlight instead of creating one more.
		local oldest: Model? = nil
		local oldestUsed = math.huge
		for other, e in flashes do
			if e.used < oldestUsed then
				oldest, oldestUsed = other, e.used
			end
		end
		if oldest then
			entry = flashes[oldest]
			flashes[oldest] = nil
		end
	end
	if not entry then
		local created = Instance.new("Highlight")
		created.FillColor = Color3.new(1, 1, 1)
		created.OutlineTransparency = 1
		created.FillTransparency = 1
		created.DepthMode = Enum.HighlightDepthMode.Occluded
		created.Parent = guiFolder
		flashCount += 1
		entry = { highlight = created, used = 0 }
	end
	local e = entry :: Flash
	e.highlight.Adornee = model
	flashes[model] = e
	model.Destroying:Connect(function()
		if flashes[model] == e then
			flashes[model] = nil
			e.highlight:Destroy()
			flashCount -= 1
		end
	end)
	return e
end

-- walka-B: `alpha` the fill's strength (0..1; nil = 0.65), `seconds` its fade (nil = 0.15): the hit recipe's row.
-- A film scene is on (CombatFxController.StandIn): a flash is a hint, never a body gone white (recording 2027-01-01).
type StandIn = (attacker: Model?) -> (Model?, number)
local film = { on = false, standIn = nil :: StandIn?, FLASH = 0.16, LEAST = 100, ID = "film" }

local function flash(model: Model, color: Color3?, alpha: number?, seconds: number?)
	local strength = math.clamp(alpha or 0.65, 0, if film.on then film.FLASH else 1)
	if strength <= 0.01 then
		return
	end
	local e = flashEntry(model)
	local stamp = os.clock()
	e.used = stamp
	local h = e.highlight
	h.Adornee = model
	h.FillColor = color or Color3.new(1, 1, 1)
	h.FillTransparency = 1 - strength
	local fade = seconds or 0.15
	Clock.tween(h, TweenInfo.new(fade), { FillTransparency = 1 })
	-- walka-A: Roblox draws one Highlight per model, so the flash lets go after its fade and the target outline shows
	-- again
	task.delay(math.max(0.2, fade + 0.05), function()
		if e.used == stamp and h.Adornee == model then
			(h :: any).Adornee = nil
		end
	end)
end

-- Attack visuals ----------------------------------------------------------------------------------------

local function effectPart(name: string, size: Vector3, color: Color3, shape: Enum.PartType?): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Neon
	part.Color = color
	part.Size = size
	if shape then
		part.Shape = shape
	end
	part.Parent = fxFolder
	return part
end

-- Destroys an effect part after `seconds` of the effect clock (S110: instead of Debris).
local function destroyLater(instance: Instance, seconds: number)
	Clock.after(seconds, function()
		instance:Destroy()
	end)
end

local function lowQuality(): boolean
	return State.Get({ "account", "settings", "quality" }) == "low"
end

-- audyt-spolecznosc 2026-12-15 (P6, PartyAuraService): a class aura starts reaching an ally: a flat ring of the
-- aura's radius in the class colour grows out from the owner's feet and fades (one second).
local function auraRing(event: { [string]: any })
	local model = findModel(event.e)
	local root = model and model:FindFirstChild("HumanoidRootPart")
	local radius = tonumber(event.r)
	if not root or not root:IsA("BasePart") or not radius then
		return
	end
	local class = Classes.get(if type(event.c) == "string" then event.c else "")
	local color = if class then Color3.fromHex(class.color) else Color3.fromRGB(240, 220, 150)
	local feet = root.Position - Vector3.new(0, root.Size.Y / 2 + 2.6, 0)
	local ring = effectPart("AuraRing", Vector3.new(0.2, 2, 2), color, Enum.PartType.Cylinder)
	ring.CFrame = CFrame.new(feet) * CFrame.Angles(0, 0, math.rad(90))
	ring.Transparency = 0.35
	local seconds = if lowQuality() then 0.5 else 1
	TweenService:Create(ring, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.new(0.2, radius * 2, radius * 2),
		Transparency = 1,
	}):Play()
	destroyLater(ring, seconds + 0.1)
end

-- Small burst at the point of impact. walka-B (P7): the balls come from a small pool (no new part per hit).
local IMPACT_POOL = 6
local impactFree: { Part } = {}
local function impact(model: Model, crit: boolean)
	if lowQuality() then
		return
	end
	local at = centre(model)
	local size = if crit then 3.2 else 2
	local ball = table.remove(impactFree)
	if not ball then
		ball = effectPart("Impact", Vector3.one * 0.4, Color3.new(1, 1, 1), Enum.PartType.Ball)
	end
	local part = ball :: Part
	part.Color = if crit then TINT.WORLD_GOLD_BRIGHT else Color3.new(1, 1, 1)
	part.Size = Vector3.one * 0.4
	part.Transparency = 0.2
	part.CFrame = CFrame.new(at + Vector3.new((math.random() - 0.5) * 0.8, 0.5, (math.random() - 0.5) * 0.8))
	Clock.tween(part, TweenInfo.new(0.16, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.one * size,
		Transparency = 1,
	})
	Clock.after(0.2, function()
		if #impactFree < IMPACT_POOL and part.Parent then
			part.Transparency = 1
			table.insert(impactFree, part)
		else
			part:Destroy()
		end
	end)
end

-- Short camera kick when we take a heavy (critical) hit or a big skill lands nearby (S28). Owner 2026-11-10: one
-- smooth kick for every shake of the game (Vfx/CameraShake, Logic/CameraShake), scaled by the setting "Hit feel"
-- (settings.shake 0..1, default 1, 0 = none) and the graphics level (low shakes least).
local function shake(strength: number, toward: Vector3?)
	CameraShake.Kick(strength, toward)
end

local function swing(attacker: Model, target: Model)
	local from = centre(attacker)
	local to = centre(target)
	local direction = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if direction.Magnitude < 0.1 then
		return
	end
	local arc = effectPart("Swing", Vector3.new(4, 0.2, 0.5), Color3.new(1, 1, 1))
	arc.Transparency = 0.3
	local base = CFrame.lookAt(from, from + direction) * CFrame.new(0, 0.5, -2.2)
	arc.CFrame = base * CFrame.Angles(0, math.rad(-50), math.rad(20))
	Clock.tween(arc, TweenInfo.new(0.15), {
		CFrame = base * CFrame.Angles(0, math.rad(50), math.rad(-20)),
		Transparency = 1,
	})
	destroyLater(arc, 0.2)
end

-- Projectiles (S22): pooled parts moved every frame, homing on the target's centre; arrows fly an arc and
-- stick in the target for a moment (not on low quality), bolts fly straight, magic bolts carry a trail.
type Flight = {
	part: BasePart,
	kind: string,
	from: Vector3,
	target: Model,
	start: number,
	duration: number,
	arc: number,
	onArrive: (() -> ())?,
}

local flights: { Flight } = {}
local projectilePool: { [string]: { BasePart } } = {}

local function takeProjectile(kind: string, color: Color3?): BasePart
	local list = projectilePool[kind]
	local part = list and table.remove(list)
	if not part then
		if kind == "arrow" then
			local arrow = effectPart("Arrow", Vector3.new(0.12, 0.12, 2.4), Color3.fromHex("#8A6B4A"))
			arrow.Material = Enum.Material.Wood
			local head = effectPart("Head", Vector3.new(0.22, 0.22, 0.4), Color3.fromHex("#C9CED6"))
			head.Material = Enum.Material.Metal
			head.Anchored = false
			local fletch = effectPart("Fletching", Vector3.new(0.04, 0.32, 0.5), Color3.fromHex("#E8E2D0"))
			fletch.Material = Enum.Material.Fabric
			fletch.Anchored = false
			for _, piece in { { head, -1.3 }, { fletch, 1.0 } } :: { { any } } do
				local p = piece[1] :: BasePart
				p.CFrame = arrow.CFrame * CFrame.new(0, 0, piece[2] :: number)
				local weld = Instance.new("WeldConstraint")
				weld.Part0 = arrow
				weld.Part1 = p
				weld.Parent = p
				p.Parent = arrow
			end
			part = arrow
		elseif kind == "bolt" then
			local bolt = effectPart("CrossbowBolt", Vector3.new(0.14, 0.14, 1.4), Color3.fromHex("#5E5E66"))
			bolt.Material = Enum.Material.Metal
			part = bolt
		else
			-- W03: a small hot core; the colour is in the glow sprite and the textured streak (a big neon ball read as a
			-- flat blob under the bloom)
			local orb = effectPart("MagicBolt", Vector3.new(0.45, 0.45, 0.45), TINT.WORLD_MAGIC, Enum.PartType.Ball)
			local glow = Instance.new("ParticleEmitter")
			glow.Name = "Glow"
			glow.LightEmission = 1
			glow.Rate = 40
			glow.Lifetime = NumberRange.new(0.12, 0.2)
			glow.Speed = NumberRange.new(0)
			glow.Size = NumberSequence.new(1.1, 0.2)
			glow.Transparency = NumberSequence.new(0.35, 1)
			glow.LockedToPart = true
			if Textures.particle(glow, "glow") then
				glow.Parent = orb
				Clock.track(glow)
			else
				glow:Destroy()
			end
			local light = Instance.new("PointLight")
			light.Range = 8
			light.Parent = orb
			local a0 = Instance.new("Attachment")
			a0.Name = "A0"
			a0.Position = Vector3.new(0, 0.3, 0)
			a0.Parent = orb
			local a1 = Instance.new("Attachment")
			a1.Name = "A1"
			a1.Position = Vector3.new(0, -0.3, 0)
			a1.Parent = orb
			local trail = Instance.new("Trail")
			trail.Attachment0 = a0
			trail.Attachment1 = a1
			trail.Lifetime = 0.22
			trail.LightEmission = 1
			trail.Transparency = NumberSequence.new(0.15, 1)
			trail.WidthScale = NumberSequence.new(1, 0)
			Textures.trail(trail, "trailSoft")
			trail.Parent = orb
			Clock.track(trail)
			part = orb
		end
	end
	local p = part :: BasePart
	-- W30: arrows and bolts draw a thin bright streak (made once per pooled shot, switched on per flight)
	if kind ~= "magic" then
		local streak = p:FindFirstChild("LmStreak")
		if not streak then
			local a0 = Instance.new("Attachment")
			a0.Position = Vector3.new(0, 0.08, 0)
			a0.Parent = p
			local a1 = Instance.new("Attachment")
			a1.Position = Vector3.new(0, -0.08, 0)
			a1.Parent = p
			local trail = Instance.new("Trail")
			trail.Name = "LmStreak"
			trail.Attachment0 = a0
			trail.Attachment1 = a1
			trail.FaceCamera = true
			trail.LightEmission = 1
			trail.Lifetime = if kind == "bolt" then 0.1 else 0.14
			trail.Color =
				ColorSequence.new(if kind == "bolt" then Color3.fromHex("#FFE0A0") else Color3.fromHex("#F4F1E0"))
			trail.Transparency = NumberSequence.new(0.25, 1)
			trail.WidthScale = NumberSequence.new(1, 0)
			-- (2026-12-09, Studio review of the skills: trailStreak is a few hairlines on a clear image, so on this
			-- 0.16-stud trail it was all but invisible) an untextured trail: a crisp bright tracer
			trail.Texture = ""
			trail.Parent = p
			Clock.track(trail)
			streak = trail
		end
		if streak and streak:IsA("Trail") then
			streak:Clear()
			streak.Enabled = not lowQuality()
		end
	end
	if kind == "magic" then
		local c = color or TINT.WORLD_MAGIC
		p.Color = c:Lerp(Color3.new(1, 1, 1), 0.2)
		local glow = p:FindFirstChild("Glow")
		if glow and glow:IsA("ParticleEmitter") then
			glow.Color = ColorSequence.new(c)
			glow.Enabled = not lowQuality()
		end
		local light = p:FindFirstChildOfClass("PointLight")
		if light then
			light.Color = c
		end
		local trail = p:FindFirstChildOfClass("Trail")
		if trail then
			trail.Color = ColorSequence.new(c)
			trail.Enabled = not lowQuality()
		end
	end
	p.Transparency = 0
	for _, child in p:GetChildren() do
		if child:IsA("BasePart") then
			child.Transparency = 0
		end
	end
	p.Parent = fxFolder
	return p
end

local function giveBack(kind: string, part: BasePart)
	part.Parent = nil
	local trail = part:FindFirstChildOfClass("Trail")
	if trail then
		trail.Enabled = false
	end
	local list = projectilePool[kind]
	if not list then
		list = {}
		projectilePool[kind] = list
	end
	if #list < 24 then
		table.insert(list, part)
	else
		part:Destroy()
	end
end

-- Seconds a projectile of `kind` needs for `distance` studs (shared with the server's hit delay).
local flightTime = AttackPose.flightTime

local function launch(kind: string, from: Vector3, target: Model, color: Color3?, onArrive: (() -> ())?)
	local to = centre(target)
	local distance = (to - from).Magnitude
	if distance < 0.5 then
		if onArrive then
			onArrive()
		end
		return
	end
	local part = takeProjectile(kind, color)
	part.CFrame = CFrame.lookAt(from, to)
	table.insert(flights, {
		part = part,
		kind = kind,
		from = from,
		target = target,
		start = Clock.now(),
		duration = flightTime(kind, distance),
		arc = if kind == "arrow" then math.min(4, distance * 0.08) else 0,
		onArrive = onArrive,
	})
end

local function stepFlights()
	if #flights == 0 then
		return
	end
	local now = Clock.now()
	for i = #flights, 1, -1 do
		local f = flights[i]
		local to = if f.target.Parent then centre(f.target) else f.part.Position
		local t = math.clamp((now - f.start) / f.duration, 0, 1)
		local function at(k: number): Vector3
			return f.from:Lerp(to, k) + Vector3.new(0, f.arc * 4 * k * (1 - k), 0)
		end
		local position = at(t)
		local ahead = at(math.min(1, t + 0.05))
		if (ahead - position).Magnitude > 1e-3 then
			f.part.CFrame = CFrame.lookAt(position, ahead)
		else
			f.part.CFrame = CFrame.new(position) * f.part.CFrame.Rotation
		end
		if t >= 1 then
			table.remove(flights, i)
			if f.onArrive then
				task.spawn(f.onArrive)
			end
			local part, kind = f.part, f.kind
			if kind == "arrow" and not lowQuality() and f.target.Parent then
				-- Stuck in the target for a moment, then gone.
				part.CFrame = part.CFrame * CFrame.new(0, 0, -0.6)
				Clock.after(0.6, function()
					giveBack(kind, part)
				end)
			else
				if kind == "magic" and not lowQuality() then
					-- W03: a short textured flash and a few sparks instead of a growing neon ball
					local trail = part:FindFirstChildOfClass("Trail")
					local tint = if trail then trail.Color.Keypoints[1].Value else part.Color
					Library.impactFlash(part.Position, 1.4, tint)
					Library.sparks(part.Position, tint, { count = 5, life = { 0.12, 0.25 } })
				end
				giveBack(kind, part)
			end
		end
	end
end

-- S162m: where a monster's shot leaves its body: the root's Muzzle (Data/MonsterRelease, the server's RigBuilder), else
-- `lift` studs over its centre (models streamed in before the attachment existed).
local function muzzleOf(attacker: Model, lift: number): Vector3
	local root = attacker:FindFirstChild("HumanoidRootPart")
	local muzzle = root and root:FindFirstChild("Muzzle")
	if muzzle and muzzle:IsA("Attachment") then
		return muzzle.WorldPosition
	end
	return centre(attacker) + Vector3.new(0, lift, 0)
end

-- Old monster projectiles (no weapon in hand): from the mouth / beak / hand (S162m; was the chest).
local function projectile(attacker: Model, target: Model, style: string)
	local from = muzzleOf(attacker, 0.8)
	launch(if style == "arrow" then "arrow" else "magic", from, target, nil, nil)
end

-- Owner 2026-10-21 ("monster attacks are plain"): a monster's basic blow is a bold slash in front of it with sparks
-- and dust at the target; a shot is a glowing orb (or an arrow) with a trail and a flash where it lands.

local function monsterMelee(attacker: Model, target: Model)
	local from = centre(attacker)
	local to = centre(target)
	local direction = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if direction.Magnitude < 0.1 then
		return
	end
	local simple = lowQuality()
	local reach = math.clamp(direction.Magnitude * 0.6, 2.5, 6)
	local frame = CFrame.lookAt(from, from + direction) * CFrame.new(0, 0.4, 0)
	Library.slash(frame, reach, 70, -70, TINT.MONSTER_SLASH, if math.random() < 0.5 then 25 else -25, simple)
	Clock.after(0.1, function()
		local hit = centre(target)
		Library.sparks(hit, TINT.MONSTER_SLASH, { simple = simple, dir = -direction.Unit, count = 8 })
		Library.impactFlash(hit, 1.6, TINT.MONSTER_SLASH, { simple = simple })
	end)
end

local function monsterShot(attacker: Model, target: Model, style: string)
	if style == "arrow" then
		projectile(attacker, target, style)
		return
	end
	local simple = lowQuality()
	local from = muzzleOf(attacker, 1)
	Library.projectile(from, target, "orb", TINT.MONSTER_MAGIC, {
		simple = simple,
		size = 1.2,
		flame = true,
		onArrive = function(point: Vector3)
			Library.impactFlash(point, 2.2, TINT.MONSTER_MAGIC, { simple = simple })
			Library.sparks(point, TINT.MONSTER_MAGIC, { simple = simple, count = 8 })
		end,
	})
end

-- Weapon helpers (S22) ------------------------------------------------------------------------------------

local function weaponOf(model: Model): BasePart?
	local part = model:FindFirstChild("VaelthornWeapon")
	return if part and part:IsA("BasePart") then part else nil
end

local function attachmentPosition(weapon: BasePart?, name: string): Vector3?
	local a = weapon and weapon:FindFirstChild(name)
	return if a and a:IsA("Attachment") then a.WorldPosition else nil
end

-- Small glow growing at the tip of a wand / staff during the windup.
local function charge(weapon: BasePart?, color: Color3, seconds: number)
	local at = attachmentPosition(weapon, "VaelthornTip")
	if not at or lowQuality() then
		return
	end
	-- W03: a small core that brightens and a soft glow sprite round it (the colour lives in the glow)
	local spark = effectPart("Charge", Vector3.one * 0.15, color:Lerp(Color3.new(1, 1, 1), 0.2), Enum.PartType.Ball)
	spark.CFrame = CFrame.new(at)
	spark.Transparency = 0.3
	local glow = Instance.new("ParticleEmitter")
	glow.Color = ColorSequence.new(color)
	glow.LightEmission = 1
	glow.Rate = 30
	glow.Lifetime = NumberRange.new(0.12, 0.2)
	glow.Speed = NumberRange.new(0)
	glow.Size = NumberSequence.new(0.9, 0.2)
	glow.Transparency = NumberSequence.new(0.4, 1)
	if Textures.particle(glow, "glow") then
		glow.Parent = spark
		Clock.track(glow)
	else
		glow:Destroy()
	end
	Clock.tween(spark, TweenInfo.new(seconds), { Size = Vector3.one * 0.5, Transparency = 0.1 })
	destroyLater(spark, seconds)
end

-- Dust ring at the target (hammer / mace blows).
local function dust(target: Model)
	if lowQuality() then
		return
	end
	local at = centre(target) - Vector3.new(0, 2.5, 0)
	local ring = effectPart("Dust", Vector3.new(0.2, 1, 1), Color3.fromHex("#B8A888"), Enum.PartType.Cylinder)
	ring.Material = Enum.Material.SmoothPlastic
	ring.Transparency = 0.35
	ring.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.rad(90))
	Clock.tween(ring, TweenInfo.new(0.3), { Size = Vector3.new(0.2, 7, 7), Transparency = 1 })
	destroyLater(ring, 0.35)
end

-- Bright flash at the target (priest weapons).
local function holyFlash(target: Model)
	if lowQuality() then
		return
	end
	local ball = effectPart("Holy", Vector3.one * 0.6, Color3.fromHex("#FFF2B8"), Enum.PartType.Ball)
	ball.CFrame = CFrame.new(centre(target))
	ball.Transparency = 0.1
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex("#FFE8A0")
	light.Range = 14
	light.Brightness = 3
	light.Parent = ball
	Clock.tween(ball, TweenInfo.new(0.25), { Size = Vector3.one * 4, Transparency = 1 })
	destroyLater(ball, 0.3)
end

-- S111: the entity id of a model (the per-source cooldown of its sounds), else its name.
local function sourceOf(model: Model): string
	local id = model:GetAttribute("EntityId")
	return if type(id) == "string" then id else model.Name
end

-- S111 / S113: the sounds of a basic attack on the effect clock (keys: Logic/SfxRules.attackKeys of the combo step):
-- `start` at 0, the swing at the start of the blow (the end of the windup; with a clip just before the hit). The
-- release plays with the hit itself (onHit in attackFx). With a clip: ClipFit.SWING_LEAD / TRAIL_AFTER.

local function attackSounds(attacker: Model, keys: SfxRules.AttackKeys, timing: AttackPose.Timing, clipped: boolean)
	local who = SfxController.WhoOf(attacker)
	local source = sourceOf(attacker)
	if keys.start then
		SfxController.After(0, keys.start, attacker, who, source)
	end
	if keys.swing then
		local at = if clipped then math.max(0, timing.hitAt - ClipFit.SWING_LEAD) else timing.windup
		SfxController.After(at, keys.swing, attacker, who, source)
	end
end

-- The rarity colour of a held weapon (attribute Accent), white without one.
local function accentOf(weapon: BasePart?): Color3
	local accent = weapon and weapon:GetAttribute("Accent")
	return if typeof(accent) == "Color3" then accent else Color3.new(1, 1, 1)
end

-- S113: the basic attack's weapon trail (Vfx/Library.weaponTrail basic): the step's window, or the default one
-- (windup - 0.02 .. windup + strike + 0.04); with a clip from the start until just after the hit. None on low quality.
local function attackTrail(
	attacker: Model,
	weapon: BasePart,
	motion: string,
	timing: AttackPose.Timing,
	clipped: boolean
)
	if lowQuality() then
		return
	end
	local step = AttackPose.step(motion, timing.step)
	local from, to
	if clipped then
		from, to = 0, timing.hitAt + ClipFit.TRAIL_AFTER
	elseif step.trail then
		local k = if step.windup > 0 then timing.windup / step.windup else 1
		from, to = step.trail.from * k, step.trail.to * k
	else
		from, to = math.max(0, timing.windup - 0.02), timing.windup + timing.strike + 0.04
	end
	Library.weaponTrail(attacker, accentOf(weapon), from, to, {
		basic = true,
		base = AttackMotions.TRAIL.baseByMotion[motion] or AttackMotions.TRAIL.base,
	})
end

-- A character's basic attack (S22): the pose and the weapon effects. FIX 2026-10-09: the server sends the damage
-- when the blow lands or the shot arrives (AttackPose.hitDelay), so numbers are no longer held back here. S113: the
-- combo step and the effects of the hit's moment as onHit; `target` nil in previews (no target effects, no shot);
-- `step` forces a combo step (AnimLab).
local function attackFx(
	attacker: Model,
	target: Model?,
	weaponType: string?,
	melee: boolean,
	element: string?,
	step: number?
)
	local weapon = weaponOf(attacker)
	local motion = AttackPose.motionFor(weaponType)
	-- the event's style decides (a weaponless Hunter / Mage shoots too: motion "unarmed", kind "magic")
	local ranged = not melee
	local kind = if motion == "bow" then "arrow" elseif motion == "crossbow" then "bolt" else "magic"
	local color = ELEMENT_COLORS[element or ""] or TINT.WORLD_MAGIC
	local release: string? = nil
	local function onHit()
		if release then
			SfxController.Play(release, attacker, SfxController.WhoOf(attacker), sourceOf(attacker))
		end
		if not target or not target.Parent or not attacker.Parent then
			return
		end
		if ranged then
			-- arrows from the bow's grip, bolts and magic from the tip, at the release moment
			local from = attachmentPosition(
				weaponOf(attacker),
				if kind == "arrow" then "VaelthornGrip" else "VaelthornTip"
			) or centre(attacker) + Vector3.new(0, 0.8, 0)
			-- W30: the release (a ring of air, sparks, a flick of the weapon's colour) and the hit by the motion and
			-- the element (Vfx/LmShots); the far and low-quality versions keep only the core
			local camera = Workspace.CurrentCamera
			local simple = lowQuality()
				or (camera ~= nil and (from - camera.CFrame.Position).Magnitude > Config.Vfx.simpleBeyond)
			LmShots.release(kind, motion, from, centre(target), color, simple)
			launch(kind, from, target, color, function()
				if target.Parent then
					local to = centre(target)
					LmShots.arrive(kind, motion, to, to - from, color, element, simple)
				end
			end)
			return
		end
		if motion == "smash" then
			dust(target)
			if not lowQuality() then
				Library.smokePuff(centre(target), HitFx.puffSize, TINT.DUST_TINT)
				-- walka-wk: a heavy head knocks a few chips out of the ground
				WkFx.chips(centre(target), if weaponType == "hammer2h" then 4 else 2)
			end
		end
		if weaponType == "holystaff" or weaponType == "scepter" then
			holyFlash(target)
			-- walka-wk: a small ring of light facing the Cleric
			WkFx.holyTap(centre(target), centre(attacker), lowQuality())
		end
	end
	local timing, clipped = AnimationController.Attack(attacker, weaponType, nil, onHit, step)
	-- owner 2026-12-08: the weapon's own sounds (Data/Sfx.WEAPON_GROUP) over the motion's when they can play
	local keys = SfxRules.attackKeys(motion, timing.step, weaponType, Sfx.playable)
	release = keys.release
	attackSounds(attacker, keys, timing, clipped)
	if ranged or AttackPose.projectile(motion) then
		if kind == "magic" and AttackPose.projectile(motion) then
			charge(weapon, color, timing.hitAt)
		end
		return
	end
	if motion == "unarmed" or not weapon then
		if target then
			Clock.after(timing.hitAt * 0.7, swing, attacker, target)
		end
	else
		attackTrail(attacker, weapon, motion, timing, clipped)
	end
end

local function playerAttack(attacker: Model, target: Model, event: { [string]: any })
	local camera = Workspace.CurrentCamera
	if camera and (centre(attacker) - camera.CFrame.Position).Magnitude > Config.EffectRadius then
		return
	end
	local weaponType = if type(event.w) == "string" then event.w else nil
	attackFx(attacker, target, weaponType, event.st == "melee", if type(event.el) == "string" then event.el else nil)
end

-- S113 hit sparks ----------------------------------------------------------------------------------------------

-- The hit material of a model: a monster's (SfxController.Mob: look, family, else flesh), a player's HitFx.player.
local function materialOf(model: Model): string
	local info = SfxController.Mob(model)
	if info then
		return info.material
	end
	return if model:GetAttribute("MonsterId") ~= nil then HitFx.default else HitFx.player
end

-- Owner 2026-12-07 ("dynamiczne"): a blade's basic hit cuts a crescent across the target along the blow (HitFx.marks
-- by the attacker's weapon motion): the arc's middle on the hit point, sweeping either way, rolled at random.
local function hitMark(attacker: Model?, at: Vector3, d: Vector3, crit: boolean, simple: boolean)
	local weapon = if attacker then weaponOf(attacker) else nil
	local kind = weapon and weapon:GetAttribute("WeaponType")
	local mark = if type(kind) == "string" then HitFx.marks[AttackPose.motionFor(kind)] else nil
	if not mark or not weapon or d.Magnitude < 0.05 then
		return
	end
	local radius = mark.radius * (if crit then HitFx.markCritScale else 1)
	local half = mark.arc / 2
	local left = math.random() < 0.5
	local origin = CFrame.lookAt(at - d * radius, at)
	local color = accentOf(weapon):Lerp(Color3.new(1, 1, 1), HitFx.markWhite)
	local tilt = (math.random() * 2 - 1) * mark.tilt
	Library.slash(origin, radius, if left then -half else half, if left then half else -half, color, tilt, simple)
end

-- Sparks of a basic hit by the target's material, sprayed back towards the attacker and up from the target's surface
-- on the attacker's side; a gold flash on a critical. Returns false when the texture is missing (the caller keeps
-- the old impact burst).
-- walka-B: `share` scales the sparks (the "Hit feel" option, others' hits on a phone; nil = 1).
local function hitSparks(
	model: Model,
	from: Vector3?,
	material: string,
	crit: boolean,
	attacker: Model?,
	share: number?
): boolean
	local spark = HitFx.byMaterial[material] or HitFx.byMaterial[HitFx.default]
	if not Textures.id(spark.key) then
		return false
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	local middle = centre(model)
	local radius = if root and root:IsA("BasePart") then math.max(root.Size.X, root.Size.Z) / 2 else 1
	local away = if from then Vector3.new(middle.X - from.X, 0, middle.Z - from.Z) else Vector3.zero
	local d = if away.Magnitude > 0.05 then away.Unit else Vector3.zero
	local at = middle - d * HitFx.surface * radius + Vector3.new(0, 0.4, 0)
	local dir = (-d + Vector3.new(0, 0.6, 0)).Unit
	local simple = lowQuality()
	local count = spark.count * (if crit then HitFx.crit.countMul else 1) * (share or 1)
	Library.sparks(at, Color3.fromHex(spark.color), {
		key = spark.key,
		dir = dir,
		count = math.max(1, math.floor(count + 0.5)),
		simple = simple,
		speed = spark.speed,
		life = spark.life,
		gravity = spark.gravity,
	})
	if crit then
		-- walka-wk: the critical star with radial streaks and a ring facing the attacker (Vfx/WkFx.crit)
		WkFx.crit(at, from, TINT.WORLD_GOLD_BRIGHT, simple)
	elseif spark.flash then
		Library.impactFlash(at, HitFx.flashSize, Color3.new(1, 1, 1), { simple = simple })
	end
	if spark.puff and not simple then
		Library.smokePuff(at, HitFx.puffSize, Color3.fromHex(spark.color))
	end
	hitMark(attacker, middle, d, crit, simple)
	return true
end

-- Telegraphs -----------------------------------------------------------------------------------------------------
-- S117 (telegraphs 2.0, Vfx/GroundTelegraph + Logic/Telegraph): the area fills from its edge to its centre in step with
-- the caster's gather (both start in this frame with the same clamped windup), flashes at the blow and fades; the
-- warning sounds once per attack (the areas of one attack share its id `a`), the blow plays the attack's sound and
-- effect on every area (an Elite II by its shape and element, a boss by Data/BossMotions) and shakes the camera of
-- players near a boss (Config.Telegraph.shakeRange).

local TELE_GROUP = 0.1 -- seconds: telegraphs of one caster and attack within this are one attack (count, "all")
local BOSS_DEATH_SHAKE = 0.5 -- the camera shake when a boss dies (E7)
local METEOR_FALL = 0.45 -- seconds a boss meteor falls (it lands at the hit)
local BOLT_FLIGHT = 0.25 -- seconds a boss bolt flies from the hand (it arrives at the hit)

-- The last start of each caster's attack (sound and pose once per attack).
local teleGroups: { [string]: number } = {}

local function groupKey(event: { [string]: any }): string
	return `{tostring(event.e)}:{tostring(event.a)}`
end

-- The simple version of a boss's effect: low quality, or an area far from the camera.
local function farOrLow(at: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return lowQuality() or (camera ~= nil and (at - camera.CFrame.Position).Magnitude > Config.Vfx.simpleBeyond * 2)
end

-- True for the first telegraph of an attack, false for its other areas.
local function firstOfGroup(event: { [string]: any }): boolean
	local key = groupKey(event)
	local now = Clock.now()
	local last = teleGroups[key]
	if last and now - last < TELE_GROUP then
		return false
	end
	teleGroups[key] = now
	for other, at in teleGroups do
		if now - at >= TELE_GROUP then
			teleGroups[other] = nil
		end
	end
	return true
end

-- What the event's attack is: the boss motion (nil for Elite II), the boss id, the magic kind.
local function attackInfo(event: { [string]: any }, caster: Model?): (BossMotions.BossAttackMotion?, string?, boolean)
	local a = if type(event.a) == "string" then event.a else nil
	local bossId: string? = nil
	if caster then
		local id = caster:GetAttribute("MonsterId") or caster:GetAttribute("PreviewMonsterId")
		if type(id) == "string" and Bosses.get(id) then
			bossId = id
		end
	end
	if bossId and a then
		local boss = Bosses.get(bossId)
		local magic = false
		if boss then
			for _, attack in boss.attacks do
				if attack.id == a then
					magic = attack.damageKind == "magic"
				end
			end
		end
		return BossMotions.attack(bossId, a), bossId, magic
	end
	local ability = if a then MonsterAbilities.get(a) else nil
	if ability then
		return nil, nil, ability.damageKind == "magic"
	end
	-- without an id (an old server): an element on a round area reads as a spell
	return nil, nil, false
end

local function playerRoot(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- A boss's camera shake: `strength` at the point, fading to nothing at Config.Telegraph.shakeRange studs.
local function shakeNear(at: Vector3, strength: number)
	local root = playerRoot()
	if not root or strength <= 0 then
		return
	end
	local d = (root.Position - at).Magnitude
	local k = 1 - d / Config.Telegraph.shakeRange
	if k > 0 then
		shake(strength * k)
	end
end

-- The effect of a boss attack on one area at the blow (Data/BossMotions impact).
-- `own`: the boss's animation draws the release itself (Vfx/MotionFx: a breath's stream), the extra burst is left out.
local function bossImpact(
	motion: BossMotions.BossAttackMotion,
	event: { [string]: any },
	color: Color3,
	simple: boolean,
	own: boolean?
)
	local area = event.cf :: CFrame
	local at = area.Position
	local r = tonumber(event.r) or 8
	local impact = motion.impact or "none"
	if impact == "slash" then
		if event.sh == "cone" then
			Library.cone(area, r, tonumber(event.an) or 90, color, simple)
		elseif event.sh == "line" then
			local l = tonumber(event.l) or 15
			Library.dash(at + Vector3.new(0, 1, 0), (area * CFrame.new(0, 1, -l)).Position, color, simple)
		else
			Library.slash(area * CFrame.new(0, 1, 0), r, 60, -60, color, 0, simple)
		end
	elseif impact == "shockwave" then
		Library.impactFlash(at + Vector3.new(0, 1, 0), 4, color, { simple = simple })
		Library.shockwave(at, r, color, 0.45, simple)
	elseif impact == "cracks" then
		Library.cracks(at, r * 0.7, color, 1.4, simple)
	elseif impact == "ringWave" then
		Library.ringWave(at, r, color, { simple = simple })
	elseif impact == "pillar" then
		if event.sh == "line" then
			local l = tonumber(event.l) or 15
			local count = if simple then 2 else 4
			for i = 1, count do
				Library.pillar((area * CFrame.new(0, 0, -l * (i - 0.5) / count)).Position, 2, 8, color, 0.6)
			end
		else
			Library.pillar(at, math.min(r, 4), 9, color, 0.6)
		end
	elseif impact == "breath" then
		Library.cone(area, r, tonumber(event.an) or 60, color, simple)
		if not simple and not own then
			Library.sparks(at + area.LookVector * (r * 0.5) + Vector3.new(0, 1, 0), color, {
				key = "iceShard",
				dir = area.LookVector,
				count = 10,
			})
		end
	elseif impact == "rune" then
		Library.magicCircle(at, r, color, 0.8, { simple = simple })
	end
	-- meteor and bolt start before the blow (scheduleBossImpact); they land / arrive at it
	if motion.cracks then
		Library.cracks(at, r * 0.6, color, 1.6, simple)
	end
end

-- A caster killed in its windup (Dead, or its model gone) lands no blow: the server drops the cast. A caster that has not
-- streamed in (nil) still gets its effects.
local function casterGone(caster: Model?): boolean
	return caster ~= nil and (caster.Parent == nil or caster:GetAttribute("Dead") == true)
end

-- Meteors and bolts of a boss: they must land at the server's hit, so they start before the end of the windup.
local function scheduleBossImpact(
	motion: BossMotions.BossAttackMotion,
	event: { [string]: any },
	caster: Model?,
	windup: number,
	color: Color3,
	simple: boolean
)
	local area = event.cf :: CFrame
	local at = area.Position
	local r = tonumber(event.r) or 8
	if motion.impact == "meteor" then
		local fall = math.min(METEOR_FALL, windup)
		local tint = if event.el == "ice" then Color3.fromHex("#BDE9FF") else color
		Clock.after(windup - fall, function()
			if casterGone(caster) then
				return
			end
			Library.meteor(at, r, fall, tint, simple)
		end)
	elseif motion.impact == "bolt" and caster then
		local flight = math.min(BOLT_FLIGHT, windup)
		Clock.after(windup - flight, function()
			if casterGone(caster) then
				return
			end
			local from = centre(caster) + Vector3.new(0, 1.5, 0)
			Library.projectile(from, at + Vector3.new(0, 1, 0), "orb", color, {
				simple = simple,
				time = flight,
				onArrive = function(point: Vector3)
					Library.impactFlash(point, 3, color, { simple = simple })
				end,
			})
		end)
	end
end

-- Owner 2026-10-21: the size of a caster for its charge-up (1 a man, up to 3 a big boss); a monster by its look, not
-- its blocker column (Util/MonsterBox, owner 2026-11-10).
local function casterSize(caster: Model): number
	local ok, size = pcall(function()
		local _, s = MonsterBox.of(caster)
		return s
	end)
	if not ok or typeof(size) ~= "Vector3" then
		return 1
	end
	return math.clamp(math.max(size.X, size.Y, size.Z) / 5, 0.8, 4.5)
end

-- The effect of an Elite II ability at the blow (D5): by shape, in the element's colour, a flash in the middle.
local function eliteImpact(event: { [string]: any }, color: Color3, simple: boolean)
	local area = event.cf :: CFrame
	local at = area.Position
	local r = tonumber(event.r) or 8
	if event.sh == "cone" then
		Library.cone(area, r, tonumber(event.an) or 90, color, simple)
	elseif event.sh == "line" then
		local l = tonumber(event.l) or 15
		Library.dash(at + Vector3.new(0, 1, 0), (area * CFrame.new(0, 1, -l)).Position, color, simple)
	elseif event.sh == "ring" then
		Library.ringWave(at, r, color, { simple = simple })
	else
		Library.shockwave(at, r, color, 0.45, simple)
		Library.impactFlash(at + Vector3.new(0, 1, 0), math.clamp(r * 0.4, 2, 5), color, { simple = simple })
	end
end

-- S111 / S117: the warning at the area (louder when we stand in it) once per attack.
local function warnSound(event: { [string]: any }, area: CFrame)
	local who: SfxRules.Who = "other"
	local root = playerRoot()
	if root then
		local localPos = area:PointToObjectSpace(root.Position)
		local inside = Telegraph.contains(event.sh, {
			r = tonumber(event.r),
			ir = tonumber(event.ir),
			an = tonumber(event.an),
			l = tonumber(event.l),
			w = tonumber(event.w),
		}, localPos.X, localPos.Z, localPos.Y)
		if inside then
			who = "party"
		end
	end
	SfxController.Play("telegraph.warn", area.Position, who, if type(event.e) == "string" then event.e else nil)
end

-- S134 (bosses 2.0): the boss mechanics of a "tele" event (field `m`) -----------------------------------------------

local MECHANIC_COLORS: { [string]: Color3 } = {
	split = Color3.fromHex(Config.Telegraph.mechanicColors.split),
	mark = Color3.fromHex(Config.Telegraph.mechanicColors.mark),
}
-- The marked players' purple glow: a few pooled Highlights (Roblox draws 31 at once).
local MARK_GLOWS = 4
local markGlows: { { highlight: Highlight, untilAt: number } } = {}

local function markGlow(model: Model, seconds: number)
	local root = playerRoot()
	local own = model == player.Character
	local markRoot = model:FindFirstChild("HumanoidRootPart")
	if not own then
		if not root or not markRoot or not markRoot:IsA("BasePart") then
			return
		end
		if (markRoot.Position - root.Position).Magnitude > Config.Telegraph.markRange then
			return
		end
	end
	local now = Clock.now()
	local slot: { highlight: Highlight, untilAt: number }? = nil
	for _, glow in markGlows do
		if glow.highlight.Adornee == model or glow.untilAt <= now then
			slot = glow
			break
		end
	end
	if not slot then
		if #markGlows >= MARK_GLOWS then
			return
		end
		local created = Instance.new("Highlight")
		created.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
		created.Parent = guiFolder
		local fresh = { highlight = created, untilAt = 0 }
		table.insert(markGlows, fresh)
		slot = fresh
	end
	local glow = slot :: { highlight: Highlight, untilAt: number }
	local h = glow.highlight
	h.Adornee = model
	h.FillColor = MECHANIC_COLORS.mark
	h.OutlineColor = MECHANIC_COLORS.mark
	h.FillTransparency = 0.6
	h.OutlineTransparency = 0.1
	h.Enabled = true
	glow.untilAt = now + seconds
	Clock.after(seconds, function()
		if glow.untilAt <= Clock.now() + 0.01 and h.Adornee == model then
			h.Enabled = false
			h.Adornee = nil
		end
	end)
end

-- A cancelled mark: its glow goes at once.
local function markUnglow(model: Model)
	for _, glow in markGlows do
		if glow.highlight.Adornee == model then
			glow.untilAt = 0
			glow.highlight.Enabled = false
			glow.highlight.Adornee = nil
		end
	end
end

-- The key of a mark's telegraph (its caster, attack and marked entity; the server's "teleCancel" names the same
-- three). S149: with the marked entity in the key, one cancelled mark of a multi-mark attack leaves the others.
local function markKey(event: { [string]: any }): string?
	if type(event.e) == "string" and type(event.a) == "string" then
		return if type(event.f) == "string" then `{event.e}|{event.a}|{event.f}` else `{event.e}|{event.a}`
	end
	return nil
end

-- Audit lochy R01 (P2): the cue's one symbol over the area for its windup (small; the split circle also says
-- "Together" in gold). `at`: the area's middle (a cone's or a line's halfway out); `follow`: over a marked character.
local function cueTag(at: CFrame, windup: number, cue: TelegraphCue.Cue, follow: Model?)
	local anchor = Instance.new("Part")
	anchor.Name = "CueTag"
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	anchor.CFrame = at * CFrame.new(0, Config.Telegraph.tagHeight, 0)
	local together = cue == "together"
	local gui = Instance.new("BillboardGui")
	gui.Size = if together then UDim2.fromOffset(220, 48) else UDim2.fromOffset(48, 48)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 250
	local root = follow and follow:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		gui.Adornee = root
		gui.StudsOffsetWorldSpace = Vector3.new(0, Config.Telegraph.tagHeight + 1, 0)
	end
	gui.Parent = anchor
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	local icon = TelegraphCue.icon(cue)
	label.Text = if together then Text.now("boss.mechanic.split.tag") else icon
	label.FontFace = Theme.Fonts.Display
	label.TextScaled = true
	label.TextColor3 = Color3.fromHex(TelegraphCue.color(cue))
	label.TextStrokeTransparency = 0.2
	label.Parent = gui
	-- 2026-12-24: the cue's picture over its sign ("stand together": the picture, then the words)
	local art = TelegraphCue.art(cue)
	local sign = label
	if together then
		label.Position = UDim2.fromOffset(48, 0)
		label.Size = UDim2.new(1, -48, 1, 0)
		sign = label:Clone()
		sign.Position = UDim2.new()
		sign.Size = UDim2.fromOffset(44, 44)
		sign.Text = icon
		sign.Parent = gui
	end
	if art then
		UiArtState.decorate(sign, UiArt.hudIcon(art))
	end
	anchor.Parent = guiFolder
	Clock.after(windup + 0.3, function()
		anchor:Destroy()
	end)
end

-- The area's middle for its cue tag: a cone's and a line's halfway along their reach.
local function tagAt(shape: string, area: CFrame, event: { [string]: any }): CFrame
	if shape == "line" then
		return area * CFrame.new(0, 0, -(tonumber(event.l) or 15) / 2)
	elseif shape == "cone" then
		return area * CFrame.new(0, 0, -(tonumber(event.r) or 10) / 2)
	end
	return area
end

-- S160 (owner 2026-10-21: "boss abilities are barely visible"): the cast bar over the caster with the ability's name
-- and, for a big attack near this player, the warning banner with a short alarm (Vfx/BossCastBar, Logic/BossCast).
local bannerAt: { [string]: number } = {}
local stillTold = false -- audit lochy R01 (P5): the standing-still circle's banner once a session

local function castName(bossId: string?, attackId: string?, patternId: string?): string?
	for _, key in BossCast.nameKeys(bossId, attackId, patternId) do
		if Locale.has(key) then
			return Text.now(key)
		end
	end
	return nil
end

-- walka-telegrafy P5 (2026-12-15): studs around a telegraph's area in which its warning banner and alarm still play
-- (only the players it endangers hear it; the others see the bar over the caster)
local DANGER_MARGIN = 4

local function announceCast(
	caster: Model?,
	casterId: string?,
	name: string?,
	seconds: number,
	color: Color3,
	info: BossCast.Info,
	at: Vector3,
	reach: number?,
	interruptible: boolean?
)
	-- audit lochy R01: the command's colour and symbol (Logic/TelegraphCue) on the bar and the banner
	local cue: TelegraphCue.Cue = TelegraphCue.of(info)
	local icon = TelegraphCue.icon(cue)
	local bannerKey = BossCast.banner(info)
	if cue == "still" then
		if stillTold then
			bannerKey = nil
		end
		stillTold = true
	end
	if caster and name then
		-- the bar stands over the name plate, so it measures the top the plate does (MonsterView.top)
		local top = if MonsterView then MonsterView.top(caster) else nil
		BossCastBar.cast(
			caster,
			name,
			seconds,
			color,
			bannerKey ~= nil,
			top,
			icon,
			interruptible,
			TelegraphCue.art(cue)
		)
	end
	if not bannerKey or not name then
		return
	end
	local root = playerRoot()
	if reach then
		-- walka-telegrafy P5: a ground area warns only whoever stands in it (or near its edge)
		if not root or Library.flat(root.Position - at).Magnitude > reach + DANGER_MARGIN then
			return
		end
	end
	local near = root ~= nil and (root.Position - at).Magnitude <= Config.BossCast.bannerRange
	if not near and caster then
		local casterRoot = caster:FindFirstChild("HumanoidRootPart")
		near = root ~= nil
			and casterRoot ~= nil
			and casterRoot:IsA("BasePart")
			and (root.Position - casterRoot.Position).Magnitude <= Config.BossCast.bannerRange
	end
	if not near then
		return
	end
	local now = Clock.now()
	local key = casterId or "?"
	if not BossCast.allowBanner(bannerAt[key], now) then
		return
	end
	bannerAt[key] = now
	for other, last in bannerAt do
		if now - last > 30 then
			bannerAt[other] = nil
		end
	end
	local art = TelegraphCue.art(cue)
	BossCastBar.banner(
		Text.now(bannerKey, { name = name }),
		color,
		seconds,
		icon,
		if art then UiArt.hudIcon(art) else nil
	)
	SfxController.Ui("ui.boss.danger")
end

-- One "tele" event (or an AnimLab preview): the ground telegraph, the warning, the blow's sound, effect and shake.
local function telegraph(event: { [string]: any }, caster: Model?)
	local area = event.cf
	if typeof(area) ~= "CFrame" or type(event.sh) ~= "string" then
		return
	end
	local shape = event.sh :: string
	if shape ~= "circle" and shape ~= "cone" and shape ~= "line" and shape ~= "ring" then
		return
	end
	-- audit lochy R01 (P3): the event left the server `lag` s ago; the area starts that far into its windup and every
	-- other timer (the bar, the pose, the blow) runs on what is left, so all of it lands with the server's hit
	local full = Telegraph.windup(tonumber(event.t))
	local now = Workspace:GetServerTimeNow()
	local lag = math.clamp(
		now - (tonumber(event.t0) or now),
		0,
		math.min(Config.Telegraph.pingMax, full - Telegraph.WINDUP_MIN)
	)
	local windup = full - lag
	-- the inside: the element (a physical blow: the "get out" orange)
	local color = ELEMENT_COLORS[event.el or ""] or TINT.TELEGRAPH_COLOR
	local motion, bossId, magic = attackInfo(event, caster)
	-- S134: the boss mechanics: a channel has no area (the boss only poses), a split is golden with its label, a mark
	-- is purple, follows the marked character and makes it glow, a big blow to dodge has a thicker rim
	local mechanic = if type(event.m) == "string" then event.m else nil
	local attackId = if type(event.a) == "string" then event.a else nil
	local casterId = if type(event.e) == "string" then event.e else nil
	if mechanic == "channel" then
		SfxController.Play("boss.mechanic.channel", area.Position, "party")
		-- S160: the spell to break shows its bar over the boss
		if firstOfGroup(event) then
			local seconds = (tonumber(event.t) or windup) - lag
			announceCast(
				caster,
				casterId,
				castName(bossId, attackId, nil),
				seconds,
				Color3.fromHex(TelegraphCue.color("interrupt")),
				{ mechanic = mechanic },
				area.Position
			)
			local spell = BossFx.of(event, bossId)
			if spell then
				BossFx.wind(spell, groupKey(event), BossFx.ctx(event, seconds, caster, farOrLow(area.Position)))
			end
		end
		return
	end
	if mechanic == "heal" then
		-- 2026-12-25 (Data/PartyGrounds.MEND): no area, the breakable cast over the healer in the heal's green
		announceCast(caster, casterId, castName(nil, attackId, nil), windup, Theme.Resource.Heal, {
			mechanic = "channel", -- the "interrupt it" sign on the bar, no banner
			regular = true,
		}, area.Position, nil, event.ip == true)
		if caster then
			Library.charge(caster, Theme.Resource.Heal, windup, casterSize(caster), farOrLow(area.Position))
		end
		return
	end
	local follow: Model? = nil
	-- walka-telegrafy P1: a cast a stun can break is keyed by its caster and attack (its "teleCancel" `ip` drops it)
	local interruptible = event.ip == true
	local key: string? = if interruptible and casterId and attackId then `{casterId}|{attackId}` else nil
	-- S134e: a lethal blow (an Elite II's Crushing Blow, field `x`): dark crimson, the thick rim, a faster pulse
	local lethal = event.x == true
	if lethal then
		color = TINT.LETHAL_COLOR
	end
	-- audit lochy R01 (P1, P2): the command of the cast: the rim's colour, its symbol on the ground and on the bar
	local cueInfo: BossCast.Info = {
		mechanic = mechanic,
		lethal = lethal,
		shape = shape,
		tank = bossId ~= nil and TelegraphCue.isTank(Bosses.get(bossId), attackId),
		still = attackId == "stillQuake",
	}
	local cue: TelegraphCue.Cue = TelegraphCue.of(cueInfo)
	local rimHex = TelegraphCue.rim(cue)
	if mechanic == "split" then
		color = MECHANIC_COLORS.split
		SfxController.Play("boss.mechanic.split", area.Position, "party")
	elseif mechanic == "mark" then
		color = MECHANIC_COLORS.mark
		follow = findModel(if type(event.f) == "string" then event.f else nil)
		key = markKey(event)
		if follow then
			markGlow(follow, windup)
		end
		SfxController.Play("boss.mechanic.mark", if follow then follow else area.Position, "party")
	end
	local first = firstOfGroup(event)
	if first then
		local reach = (tonumber(event.r) or 0) + (tonumber(event.l) or 0)
		announceCast(
			caster,
			casterId,
			castName(bossId, attackId, nil),
			windup,
			Color3.fromHex(TelegraphCue.color(cue)),
			cueInfo,
			area.Position,
			if follow or reach <= 0 then nil else reach,
			interruptible
		)
		-- the symbol over the area: every party mechanic and every big blow, a plain area of a boss or an Elite II
		if cue ~= "run" or mechanic == "avoid" or bossId ~= nil then
			cueTag(tagAt(shape, area, event), windup, cue, follow)
		end
	end
	local low = lowQuality()
	local simpleFx = farOrLow(area.Position)
	if first then
		warnSound(event, area)
	end
	local fxName, fxShake = BossFx.of(event, bossId)
	if fxName and first then
		BossFx.wind(fxName, groupKey(event), BossFx.ctx(event, windup, caster, simpleFx))
	end
	if motion and not fxName then
		scheduleBossImpact(motion, event, caster, windup, color, simpleFx)
	end
	-- owner 2026-10-21: the blow gathers on the caster, the danger area comes alive and a spell or a thrown blow flies
	-- in as a volley that lands with the flash
	-- template animation: a monster whose action draws its own gather (the breath's glow in the throat) and release
	-- (the stream, the nova, the slam's dust) keeps the ground telegraph and its blow ring, not the generic ones
	local ownGather, ownRelease = MotionFx.claims(caster, attackId)
	if first and caster and mechanic ~= "split" and not ownGather and not fxName then
		Library.charge(caster, color, windup, casterSize(caster), simpleFx)
	end
	local reach = tonumber(event.r) or tonumber(event.l) or 6
	if not fxName then
		Library.dangerMotes(
			area.Position,
			if shape == "line" then math.min(reach, 8) else reach,
			color,
			windup,
			simpleFx
		)
	end
	local impactKind = if motion then motion.impact else nil
	local flies = impactKind ~= "meteor" and impactKind ~= "bolt" and impactKind ~= "breath" and impactKind ~= "slash"
	if caster and flies and not fxName and (shape == "circle" or shape == "ring") and windup >= 0.6 and reach >= 4 then
		local from = centre(caster) + Vector3.new(0, 2, 0)
		local far = (Vector3.new(area.Position.X, from.Y, area.Position.Z) - from).Magnitude
		if magic or far > reach + 2 then
			local count = math.clamp(math.floor(reach / 2.5), 3, if motion then 8 else 5)
			Library.volley(from, area.Position, reach, count, windup, color, if magic then "orb" else "rock", simpleFx)
		end
	end
	GroundTelegraph.start({
		shape = shape :: any,
		dims = {
			r = tonumber(event.r),
			ir = tonumber(event.ir),
			an = tonumber(event.an),
			l = tonumber(event.l),
			w = tonumber(event.w),
		},
		area = area,
		windup = full,
		lag = lag,
		color = color,
		rim = if rimHex then Color3.fromHex(rimHex) else nil,
		stripes = cue == "lethal",
		dashed = cue == "spread",
		magic = magic,
		low = low,
		follow = follow,
		rimWidth = if mechanic == "avoid" or lethal then Config.Telegraph.rimWidthAvoid else nil,
		key = key,
		pulseFast = if lethal then Config.Telegraph.pulseLethal else nil,
		onBlow = function()
			if casterGone(caster) then
				return
			end
			-- S134: a mark blasts where the marked character stands now
			local blow = event
			local followRoot = follow and follow:FindFirstChild("HumanoidRootPart")
			if followRoot and followRoot:IsA("BasePart") then
				blow = table.clone(event)
				local p = followRoot.Position
				blow.cf = CFrame.new(p.X, area.Position.Y, p.Z)
			end
			if fxName then
				-- (every area of the attack is its own blow; the wind belongs to the first)
				BossFx.blow(fxName, groupKey(event), BossFx.ctx(blow, 0, caster, simpleFx))
			elseif motion then
				bossImpact(motion, blow, color, simpleFx, ownRelease)
			else
				eliteImpact(event, color, simpleFx)
			end
			-- owner 2026-10-21: every blow throws something up: debris and dust for a physical one, the element's blast
			-- for a spell (not at the caster's own feet when its animation releases the blow itself)
			local blowAt = (blow.cf :: CFrame).Position
			local atCaster = ownRelease
				and caster ~= nil
				and Library.flat(blowAt - centre(caster)).Magnitude <= 3 + casterSize(caster)
			if not simpleFx and not atCaster and not fxName then
				local big = math.clamp((tonumber(event.r) or 6) / 6, 0.6, 1.8)
				if magic then
					local el = event.el
					if el == "fire" then
						Library.fireBlast(blowAt + Vector3.new(0, 1, 0), 2.5 * big, color, {})
					elseif el == "ice" then
						Library.frostBlast(blowAt + Vector3.new(0, 1, 0), 2.5 * big, color, {})
					elseif el == "lightning" then
						Library.arcBurst(blowAt + Vector3.new(0, 1, 0), 2.5 * big, color, {})
					else
						Library.holyBurst(blowAt + Vector3.new(0, 1, 0), 2.2 * big, color, {})
					end
				else
					Library.rockBurst(blowAt, math.min(tonumber(event.r) or 6, 8), big, color, {})
				end
				Library.dust(blowAt, 2 * big, false)
			end
			if not first then
				return
			end
			if fxName or motion then
				shakeNear(area.Position, if fxName then fxShake else (motion and motion.shake) or 0)
			end
			local info = if caster then SfxController.Mob(caster) else nil
			if caster and info then
				local key = if motion and motion.sound
					then motion.sound
					elseif bossId then `boss.{bossId}.attack`
					else `mob.{info.family}.attack`
				SfxController.Play(key, caster, SfxController.WhoOf(caster), sourceOf(caster))
			end
		end,
	})
end

-- walka-telegrafy P1 (2026-12-15): a monster's cast broken by a stun ("teleCancel" with `ip`): its circle shatters
-- (pale shards instead of the blow), "Interrupted!" over it, a glass sound, a flinch, and its cast bar flashes.
-- One word and one sound: with a cast bar the bar's "Interrupted" stands alone (no word over the monster), and the
-- stun callout of that moment stays quiet (StatusAuraController asks InterruptedRecently).
local INTERRUPT_QUIET = 0.6 -- seconds around an interrupt in which the stun callout of its caster stays quiet
local interruptedAt: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any
local function interruptCast(event: { [string]: any })
	if type(event.e) == "string" and type(event.a) == "string" then
		GroundTelegraph.cancel(`{event.e}|{event.a}`, true)
	end
	local caster = findModel(if type(event.e) == "string" then event.e else nil)
	local area = event.cf
	if typeof(area) == "CFrame" and not lowQuality() then
		local radius = math.clamp(tonumber(event.r) or 6, 3, 12)
		Library.rockBurst(area.Position, radius, 0.6, TINT.SHARD_COLOR, {})
	end
	if caster then
		interruptedAt[caster] = os.clock()
		if not BossCastBar.interrupt(caster) then
			MonsterCue.interrupt(caster)
		end
		SfxController.Play("combat.interrupt", caster, "party", sourceOf(caster))
		AnimationController.MonsterHit(caster, nil)
	end
end

-- S134: a boss mark gone before its blast ("teleCancel"): its circle and glow stop, no blow.
local function cancelMark(event: { [string]: any })
	local key = markKey(event)
	if key then
		-- without the marked entity (gone already) every mark of this caster and attack goes, as before S149
		GroundTelegraph.cancel(key, type(event.f) ~= "string")
	end
	local follow = findModel(if type(event.f) == "string" then event.f else nil)
	if follow then
		markUnglow(follow)
	end
	-- bossy.walka: a channel broken or faded before its time: its bar over the boss breaks instead of filling on
	local caster = if type(event.f) ~= "string" then findModel(event.e) else nil
	local _, bossId = attackInfo(event, caster)
	local boss = if bossId then Bosses.get(bossId) else nil
	if type(event.f) ~= "string" then
		BossFx.cancel(groupKey(event))
	end
	if caster and boss then
		for _, attack in boss.attacks do
			if attack.id == event.a and attack.mechanic == "channel" then
				BossCastBar.interrupt(caster)
			end
		end
	end
end

-- S134: an unbroken channel lands on everyone ("blow", no ground telegraph): the attack's effect and shake at the
-- boss and its sound.
local function channelBlow(event: { [string]: any })
	if typeof(event.cf) ~= "CFrame" then
		return
	end
	local caster = findModel(event.e)
	if casterGone(caster) then
		return
	end
	local motion, bossId = attackInfo(event, caster)
	-- bossy.efekty: the fury too (it is no attack of Data/Bosses, so it showed nothing before)
	local fxName, fxShake = BossFx.of(event, bossId)
	if not motion and not fxName then
		return
	end
	local area = event.cf :: CFrame
	local simple = farOrLow(area.Position)
	if fxName then
		BossFx.blow(fxName, groupKey(event), BossFx.ctx(event, 0, caster, simple))
		shakeNear(area.Position, fxShake)
	elseif motion then
		bossImpact(motion, event, ELEMENT_COLORS[event.el or ""] or TINT.TELEGRAPH_COLOR, simple)
		shakeNear(area.Position, motion.shake or 0)
	end
	if caster and bossId then
		local key = (motion and motion.sound) or `boss.{bossId}.attack`
		SfxController.Play(key, caster, SfxController.WhoOf(caster), sourceOf(caster))
	end
end

-- S117 (E4): a boss's new phase: the camera of players near it shakes (Data/BossMotions roar), its aura flashes in the
-- look's glow for Config.MonsterLook.phaseLight s. S159a: the intro roar at the first aggro shakes half as hard; the
-- roar's own sound plays while the boss's roar key has no sound yet (SfxController plays that one).
local function onRoar(model: Model, bossId: string?, intro: boolean?)
	local def = if bossId then BossMotions.get(bossId) else nil
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	if def then
		shakeNear(root.Position, def.roar.shake * (if intro then 0.5 else 1))
		local sound = def.roar.sound
		if sound and not Sfx.playable(`boss.{bossId}.roar`) then
			SfxController.Play(sound, model, SfxController.WhoOf(model), sourceOf(model))
		end
	end
	if lowQuality() or not Pool.takeLight() then
		return
	end
	local lookId = model:GetAttribute("Look") or bossId
	local look = if type(lookId) == "string" then MonsterLooks.get(lookId) else nil
	local boss = if bossId then Bosses.get(bossId) else nil
	local hex = (look and look.glow) or (boss and boss.look.aura) or "#FFD27A"
	local light = Instance.new("PointLight")
	light.Color = Color3.fromHex(hex)
	light.Range = 24
	light.Brightness = 0
	light.Parent = root
	local seconds = Config.MonsterLook.phaseLight
	Clock.tween(light, TweenInfo.new(seconds * 0.3), { Brightness = 5 })
	Clock.after(seconds * 0.3, function()
		Clock.tween(light, TweenInfo.new(seconds * 0.7), { Brightness = 0 })
	end)
	Clock.after(seconds + 0.05, function()
		light:Destroy()
		Pool.dropLight()
	end)
end

-- Dispatcher ---------------------------------------------------------------------------------------------

-- S28: the name of a skill shows once per cast (its first hit within NAME_EVERY seconds).
local NAME_EVERY = 1.2
local namedAt: { [string]: number } = {}

-- S111: the sound of a hit: the target's material (monster family / look; S113: players HitFx.player; a material
-- without a sound falls back to hit.flesh) plus hit.crit on a
-- critical, the pain of a monster that survived (bosses roar only on phases); blocked -> block, a dodge or a miss ->
-- miss, absorbed / immune -> a quieter block. DoT ticks and heals are silent. The priority is the higher of the
-- target's and the attacker's (a hit on us is ours).
local ABSORBED_VOLUME = 0.6

-- Owner 2026-12-08: the hit of the attacker's held weapon over the material (nil: weaponless). 2026-12-23
-- (docs/zespol/animacje/E00 P5): a Warrior's blow and a Hunter's shot sound like the weapon too (Logic/SfxRules.weaponUse);
-- spells, traps and the falcon do not, and a skill's killing blow keeps its two sounds (the material and the chop).
local function weaponHitKey(attacker: Model?, event: { [string]: any }, tier: string?): string?
	local weapon = if attacker then weaponOf(attacker) else nil
	local kind = weapon and weapon:GetAttribute("WeaponType")
	local weaponType = if type(kind) == "string" then kind else nil
	if event.sk == nil then
		return SfxRules.weaponKey(weaponType, "hit", Sfx.playable)
	end
	local skill = if type(event.sk) == "string" then SkillData.get(event.sk) else nil
	if not skill or tier == "kill" then
		return nil
	end
	return SfxRules.skillWeaponKey(skill, weaponType, "hit", Sfx.playable)
end

local function hitSounds(model: Model, event: { [string]: any }, result: DamageText.Result)
	local attackerId = if type(event.s) == "string" then event.s elseif type(event.by) == "string" then event.by else nil
	local attacker = findModel(attackerId)
	local who = SfxController.Higher(SfxController.WhoOf(model), SfxController.WhoOf(attacker))
	if result.amount > 0 and not event.dot then
		local info = SfxController.Mob(model)
		-- walka-B (P7): others' hits play at most two layers (the material and the weapon or the recipe's sound)
		local other = who == "other"
		SfxController.Play(SfxRules.hitKey(materialOf(model), Sfx.playable), model, who)
		-- walka-B: the recipe's own sound (a critical's boom, the killing blow's finishing chop), attacks and skills alike
		local tier = HitFeel.tierOf(event, result.amount, model == player.Character)
		local extra = HitFeel.recipe(tier).sound
		if not extra and event.c then
			extra = "hit.crit" -- a critical on us keeps its boom
		end
		if extra then
			SfxController.Play(extra, model, who)
		end
		-- owner 2026-12-08: a hit also sounds like its weapon (a blade's cut, a mace's thud, an arrow's thunk)
		local weaponHit = weaponHitKey(attacker, event, tier)
		if weaponHit and not (other and extra) then
			SfxController.Play(weaponHit, model, who)
		end
		if info and not info.boss and not other and event.kb ~= true and model:GetAttribute("Dead") ~= true then
			SfxController.Play(`mob.{info.family}.hurt`, model, who, sourceOf(model))
		end
	elseif result.style == "blocked" then
		SfxController.Play("block", model, who)
	elseif result.style == "dodge" then
		SfxController.Play("miss", model, who)
	elseif result.style == "absorbed" or result.style == "immune" then
		SfxController.Play("block", model, who, nil, ABSORBED_VOLUME)
	end
end

-- 2026-12-23: this block and the next one keep their helpers to themselves: Luau allows 200 locals at the top level of a
-- script and this one had more, so it did not compile (tests/data.spec compiles every client file).
local hurtFlash: () -> ()
local hurtEdge: (edge: HitFeel.Edge, from: Vector3?) -> ()
do
	-- S159: a short red flash over the screen when a heavy blow hits us (edge bands, no image; low quality: one frame).
	local hurtGui: ScreenGui? = nil
	local hurtFrame: Frame? = nil
	-- the one ScreenGui of the pain layer (the heavy blow's flash and walka-B's warm edges)
	local function hurtGuiOf(): ScreenGui
		if hurtGui then
			return hurtGui
		end
		local gui = Instance.new("ScreenGui")
		gui.Name = "Vaelthorn_HurtFlash"
		gui.IgnoreGuiInset = true
		-- owner 2026-11-10 ("things covering each other"; UI plan package A): over the HUD (UIController's Screens
		-- layer, 1) and under the windows (its Windows layer, 5) and the tutorial's guide pointer (4). It stood at 5,
		-- the Windows layer's own order, so an open window could be tinted red by a blow.
		gui.DisplayOrder = 3
		gui.ResetOnSpawn = false
		gui.Parent = guiFolder
		hurtGui = gui
		return gui
	end

	function hurtFlash()
		-- walka-E (SPOJNE 9): under 25 % HP the low health vignette is the one pain layer (Hud/LowHpVignette)
		if Players.LocalPlayer:GetAttribute("LowHpPain") == true then
			return
		end
		if not hurtFrame then
			local gui = hurtGuiOf()
			local frame = Instance.new("Frame")
			frame.Size = UDim2.fromScale(1, 1)
			frame.BackgroundColor3 = Color3.fromHex("#C8281E")
			frame.BackgroundTransparency = 1
			frame.BorderSizePixel = 0
			frame.Active = false
			local gradient = Instance.new("UIGradient")
			-- clear in the middle, red at the edges
			gradient.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0),
				NumberSequenceKeypoint.new(0.3, 0.75),
				NumberSequenceKeypoint.new(0.7, 0.75),
				NumberSequenceKeypoint.new(1, 0),
			})
			gradient.Parent = frame
			frame.Parent = gui
			hurtFrame = frame
		end
		local frame = hurtFrame :: Frame
		frame.BackgroundTransparency = 0.45
		TweenService:Create(
			frame,
			TweenInfo.new(if lowQuality() then 0.15 else 0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ BackgroundTransparency = 1 }
		):Play()
	end

	-- walka-B (audit walka-trafienia P4, SPOJNE 9): a blow on us of at least HitFx.hurt.minPct of max HP glows the screen's
	-- edges warm orange, strongest on the side the blow came from (no red, no drops; Logic/HitFeel.hurtEdge). Four edge
	-- bands made once and reused; under the low-HP vignette's line only a short capped flash.
	local edgeBands: { [string]: Frame } = {}
	type EdgeSide = { name: string, anchor: Vector2, position: UDim2, size: UDim2, rotation: number }
	-- each band is transparent towards the middle of the screen
	local EDGE_SIDES: { EdgeSide } = {
		{
			name = "left",
			anchor = Vector2.zero,
			position = UDim2.fromScale(0, 0),
			size = UDim2.fromScale(0.22, 1),
			rotation = 0,
		},
		{
			name = "right",
			anchor = Vector2.new(1, 0),
			position = UDim2.fromScale(1, 0),
			size = UDim2.fromScale(0.22, 1),
			rotation = 180,
		},
		{
			name = "top",
			anchor = Vector2.zero,
			position = UDim2.fromScale(0, 0),
			size = UDim2.fromScale(1, 0.22),
			rotation = 90,
		},
		{
			name = "bottom",
			anchor = Vector2.new(0, 1),
			position = UDim2.fromScale(0, 1),
			size = UDim2.fromScale(1, 0.22),
			rotation = 270,
		},
	}
	local EDGE_BASE = 0.3 -- every side glows at least this share of the blow's edge

	local function edgeBandsReady()
		if next(edgeBands) then
			return
		end
		local gui = hurtGuiOf()
		local color = Color3.fromHex(HitFx.hurt.color)
		for _, side in EDGE_SIDES do
			local frame = Instance.new("Frame")
			frame.Name = side.name
			frame.AnchorPoint = side.anchor
			frame.Position = side.position
			frame.Size = side.size
			frame.BackgroundColor3 = color
			frame.BackgroundTransparency = 1
			frame.BorderSizePixel = 0
			frame.Active = false
			local gradient = Instance.new("UIGradient")
			gradient.Rotation = side.rotation
			gradient.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0),
				NumberSequenceKeypoint.new(1, 1),
			})
			gradient.Parent = frame
			frame.Parent = gui
			edgeBands[side.name] = frame
		end
	end

	function hurtEdge(edge: HitFeel.Edge, from: Vector3?)
		-- under 25 % HP the low health vignette is the one pain layer (Hud/LowHpVignette): no edges on top of it
		if player:GetAttribute("LowHpPain") == true then
			return
		end
		edgeBandsReady()
		-- the blow's side on the screen: the attacker in the camera's frame (right / left, in front = top, behind = bottom)
		local weights = { left = 0, right = 0, top = 0, bottom = 0 }
		local camera = Workspace.CurrentCamera
		local character = player.Character
		if from and camera and character then
			local into = camera.CFrame:VectorToObjectSpace(from - centre(character))
			local flat = Vector2.new(into.X, -into.Z)
			if flat.Magnitude > 0.05 then
				flat = flat.Unit
				weights.right, weights.left = math.max(0, flat.X), math.max(0, -flat.X)
				weights.top, weights.bottom = math.max(0, flat.Y), math.max(0, -flat.Y)
			end
		end
		local info = TweenInfo.new(edge.seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		for name, frame in edgeBands do
			local alpha = edge.alpha * (EDGE_BASE + (1 - EDGE_BASE) * (weights[name] or 0))
			-- a new blow never adds up over a running glow: the stronger of the two
			frame.BackgroundTransparency = math.min(frame.BackgroundTransparency, 1 - alpha)
			TweenService:Create(frame, info, { BackgroundTransparency = 1 }):Play()
		end
	end
end

-- S159a: the draw before a regular ranged blow ("aw" `st` "arrow" / "bolt" / "throw"): the plan's own style
-- (MonsterMotions.rangedFor), a spell plays the "cast" clip of a real model and gathers like a telegraphed attack;
-- nil for a melee blow (the basic style as before).
local function rangedDraw(attacker: Model, shot: any): any
	if shot ~= "arrow" and shot ~= "bolt" and shot ~= "throw" then
		return nil
	end
	local lookId = attacker:GetAttribute("Look")
	local look = if type(lookId) == "string" then MonsterLooks.get(lookId) else nil
	if not look then
		return nil
	end
	return {
		style = MonsterMotions.rangedFor(look.plan, look.weapon, shot),
		slot = BasicBlow.slot(shot),
		charged = true,
	}
end

-- S159: monsters whose basic attack is drawn back by "aw" until this os.clock() (their "atk" then strikes at once).
local windUntil: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any

-- 2026-12-23: when each struck body last stood still (HitFeel.mayStop) and last flashed twice (HitFx.twiceEvery).
local stoppedAt: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any
local twiceAt: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any

-- A film scene (/film <number>, FilmController): who takes the blows meant for the owner's hidden, immortal character, and
-- the number shown there (owner 2027-01-01: the heroes took no damage). Nil: nobody does.
function CombatFxController.StandIn(fn: StandIn?)
	film.standIn = fn
	film.on = fn ~= nil
end

local function onDamage(event: { [string]: any })
	local model = findModel(event.e)
	if not model then
		return
	end
	local isMe = model == player.Character
	local me = myEntityId()
	if isMe and model:GetAttribute("FilmHidden") == true then
		-- never "Immune" over an empty spot: a hero of the scene takes the blow
		local pick = film.standIn
		if not pick or event.dot or event.d or event.mi or event.bl then
			return
		end
		local hero, amount = pick(findModel(if type(event.s) == "string" then event.s else nil))
		if not hero then
			return
		end
		event = { k = "dmg", e = film.ID, s = event.s, a = amount, c = event.c, d = false }
		model, isMe, me = hero, false, film.ID -- the red numbers of a blow taken
	elseif film.on and (tonumber(event.a) or 0) < film.LEAST then
		return -- the hidden owner's own stings (thorns, a pet): a lone "7" over the boss
	end
	local result = DamageText.format(event, me, nil, partyAllies())
	local amount = result.amount
	local skill = if type(event.sk) == "string" then SkillData.get(event.sk) else nil
	hitSounds(model, event, result)
	-- DoT ticks get no flash or hit reaction, just the small number.
	if amount > 0 and not event.dot then
		-- walka-B (audits walka-trafienia P1-P4, P7, walka-reakcje P1, P4, P5): one hit recipe (Data/HitFx.tiers,
		-- Logic/HitFeel) for attacks and skills alike: an ordinary hit, a strong one (a critical), the killing blow, a
		-- blow on us; the "Hit feel" option scales the flash, the sparks, the freeze and the jolt.
		local feel = HitFeel.feel(State.Get({ "account", "settings", "shake" }))
		local tier = HitFeel.tierOf(event, amount, isMe)
		local row = HitFeel.recipe(tier)
		local attacker = findModel(if type(event.s) == "string" then event.s else nil)
		local from = if attacker then centre(attacker) else nil
		local mine = attacker ~= nil and attacker == player.Character
		local camera = Workspace.CurrentCamera
		local distance = if camera then (centre(model) - camera.CFrame.Position).Magnitude else 0
		local near = distance <= Config.EffectRadius
		-- a killing blow while Auto Hunt runs, or another player's, feels half
		local grind = State.Get({ "autoGrind" })
		local quiet = tier == "kill" and (not mine or (type(grind) == "table" and grind.active == true))
		local share = if quiet then HitFx.quietKill else 1
		-- players never flash white like a monster: the warm row of a blow on a player
		local isPlayer = model:GetAttribute("MonsterId") == nil
		-- 2026-12-23 (docs/zespol/animacje/E00/uderzenie-i-dzwiek.md P1, P4): what the skill's weight and element make
		-- of the blow, the one source of its stop, lean and flash (Logic/SkillJuice.answer)
		local info = if isPlayer then nil else SfxController.Mob(model)
		local boss = info ~= nil and info.boss ~= nil
		local answer = if skill and tier ~= "hurt" then SkillJuice.answer(skill, boss) else nil
		local strong = tier == "strong" or tier == "kill"
		local flashRow = if isPlayer then HitFx.tiers.hurt else row
		local function flashBody()
			local color, alpha, seconds = flashRow.flashColor, flashRow.flash, flashRow.flashSeconds
			if not answer or isPlayer or strong then
				flash(model, Color3.fromHex(color), alpha * feel * share, seconds)
				return
			end
			local element = answer.flash
			if element then
				color, alpha, seconds = element.color, element.flash, element.seconds
			end
			-- a boss does not stand still: a big blow glows on it longer
			local last = if boss and answer.bossFlash then math.max(seconds, answer.bossFlash) else seconds
			local tint, now = Color3.fromHex(color), os.clock()
			if element and element.twice and now - (twiceAt[model] or -math.huge) >= HitFx.twiceEvery then
				twiceAt[model] = now
				flash(model, tint, alpha * feel * share, seconds)
				Clock.after(HitFx.twiceGap, function()
					if model.Parent then
						flash(model, tint, alpha * feel * share, last)
					end
				end)
			else
				flash(model, tint, alpha * feel * share, last)
			end
		end
		-- S113: the attacker's position turns the reaction away from the blow and aims the sparks of a basic hit;
		-- P7: others' hits spark only close by and with half the sparks
		local others = not mine and not isMe
		local sparkNear = near and (not others or distance <= HitFx.otherSparkRadius)
		local sparked = false
		if event.sk == nil and sparkNear and feel > 0 then
			local sparkShare = feel * (if others then HitFx.otherSparkShare else 1)
			sparked = hitSparks(model, from, materialOf(model), strong, attacker, sparkShare)
		elseif event.sk ~= nil and row.star and sparkNear and from and not lowQuality() then
			-- a skill's critical shows the same gold star as an attack's (P1: one look)
			WkFx.crit(centre(model), from, TINT.WORLD_GOLD_BRIGHT, false)
			sparked = true
		end
		if not sparked and sparkNear then
			impact(model, strong)
		end
		-- the freeze of both bodies (at least two frames; a heavy weapon's ordinary hit longer, a skill's by its weight);
		-- the struck one at most once in HitFx.stopEvery s, a skill's caster once a cast and only with a blow close by
		-- (AnimationController.CasterStop: never for a shot or a spell that lands later)
		local function stopBodies()
			if not attacker or not near or tier == "hurt" then
				return
			end
			local weapon = weaponOf(attacker)
			local kind = if event.sk == nil and weapon then weapon:GetAttribute("WeaponType") else nil
			local seconds = HitFeel.hitstop(
				tier,
				if type(kind) == "string" then kind else nil,
				1,
				share,
				if event.sk == nil then nil elseif answer then answer.stop else 0,
				AnimationController.FrameSeconds()
			)
			if seconds <= 0 then
				return
			end
			if event.sk == nil then
				AnimationController.Hitstop(attacker, seconds)
			elseif skill and answer then
				local gap = centre(model) - centre(attacker)
				if Vector3.new(gap.X, 0, gap.Z).Magnitude <= HitFx.casterReach then
					AnimationController.CasterStop(attacker, skill.id, SkillJuice.casterStop(skill, seconds))
				end
			end
			local now = os.clock()
			if HitFeel.mayStop(stoppedAt[model], now, strong) then
				stoppedAt[model] = now
				AnimationController.Hitstop(model, seconds)
			end
		end
		local function react()
			if not model.Parent then
				return
			end
			flashBody()
			stopBodies()
			AnimationController.MonsterHit(
				model,
				from,
				if answer then math.max(row.lean, answer.lean) else row.lean,
				answer ~= nil and answer.pull
			)
			if isPlayer then
				AnimationController.CharacterHit(model, from, event.c == true)
			end
		end
		-- the body answers the picture: Judgement's sword is still falling when its damage arrives (the kill never waits:
		-- the fall takes the side of the last blow)
		local entry = if skill then SkillVfx[skill.id] else nil
		local wait = if skill and answer and tier ~= "kill" then SkillJuice.answerDelay(skill, entry) else 0
		if wait > 0 then
			Clock.after(wait, react)
		else
			react()
		end
		-- our camera: a jolt the way the blow travels; on top of a skill's own kick only what it lacks (the larger of the
		-- two, never both)
		if mine and strong and row.shake > 0 then
			local toward = if from then centre(model) - from else nil
			local own = if skill and answer then SkillJuice.plan(skill, entry, nil).shake else 0
			shake(math.max(0, row.shake * share - own), toward)
			-- walka-reakcje P5: an Elite II killed by us nudges the camera a little more
			if tier == "kill" and model:GetAttribute("Variant") == "elite2" then
				shake(HitFx.elite2Shake * share, toward)
			end
		end
		if isMe then
			local toward = if from then centre(model) - from else nil
			if event.bg then
				-- S159: a heavy blow (a boss pattern, a lethal or avoidable attack) on us
				hurtFlash()
				shake(0.55, toward)
			else
				local hp = State.Get({ "character", "hp" })
				local maxHp = State.Get({ "derived", "values", "maxHp" })
				local edge = if type(hp) == "number" and type(maxHp) == "number"
					then HitFeel.hurtEdge(amount, maxHp, hp, feel, Config.LowHp.onPct)
					else nil
				if edge then
					hurtEdge(edge, from)
					shake(edge.shake, toward)
				elseif event.c then
					shake(row.shake, toward)
				end
			end
		end
	elseif event.ab or event.im or event.ev then
		flash(model, TINT.SHIELD_FLASH)
	end
	if result.style == "none" or type(event.e) ~= "string" then
		return
	end
	if not DamageText.visible(event, me, numberMode()) then
		return
	end
	-- walka-C (P6, P3): my skill hit keeps its white glyphs with an outline in the skill's colour; the skill's name
	-- takes that colour too (gold is the loot's)
	local skillColor = if skill and VfxController then VfxController.SkillColor(skill.id) else nil
	local mineStyle = result.style == "mine" or result.style == "mineCrit"
	showNumber(model, event.e, result, skill ~= nil, if mineStyle and not event.dot then skillColor else nil)
	if skill and amount > 0 and not isMe and not film.on then -- (a film has no words in one language)
		local key = `{event.s or event.by or "?"}:{skill.id}`
		local now = os.clock()
		if now - (namedAt[key] or 0) > NAME_EVERY then
			namedAt[key] = now
			floatText(
				headPosition(model) + Vector3.new(0, 1.2, 0),
				Text.now(skill.nameKey),
				skillColor or STYLE_COLORS.other,
				numberSize(DamageNumbers.skillNameSize),
				{ base = DamageNumbers.maxPerTarget * DamageNumbers.stackStep * 0.5, rise = 3.5 }
			)
		end
	end
end

local function onHeal(event: { [string]: any })
	local model = findModel(event.e)
	if not model or type(event.e) ~= "string" then
		return
	end
	local me = myEntityId()
	local result = DamageText.format(event, me, nil, partyAllies())
	if result.style == "none" or not DamageText.visible(event, me, numberMode()) then
		return
	end
	showNumber(model, event.e, result, false)
end

local traitFx: (event: { [string]: any }) -> ()
local venomFx: (event: { [string]: any }) -> ()
do
	-- S65: flashes of item traits: "arc" (Elemental Spark jump) and "runThrough" (Run Through streak), s -> t.
	local RUN_THROUGH_COLOR = Color3.fromHex("#E8E4D8")
	local STUN_SPREAD_COLOR = Color3.fromHex("#F2E85A") -- Kapłan A (pakiet C): Wave, the stun colour of skill bursts
	local HEX_COLOR = Color3.fromHex("#9B6FD6") -- Kapłan A (pakiet J): Black Cat and Ill Omen, the Misfortune violet
	-- Hunter A P6c: the Trapper's venom (the poison element's green, a lighter haze, a moss ring; no red)
	local VENOM_COLOR = Color3.fromHex("#7ACB3A")
	local VENOM_LIGHT = Color3.fromHex("#B5E36A")
	local VENOM_MOSS = Color3.fromHex("#5E8C3A")

	local function modelCentre(model: Model): Vector3?
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		return if root then root.Position else nil
	end

	function traitFx(event: { [string]: any })
		local from = findModel(event.s)
		local to = findModel(event.t)
		local a = from and modelCentre(from)
		local b = to and modelCentre(to)
		if not a or not b then
			return
		end
		local simple = State.Get({ "account", "settings", "quality" }) == "low"
		if event.v == "arc" then
			Library.lightning(a, b, ELEMENT_COLORS.lightning, 0.3, simple)
		elseif event.v == "runThrough" then
			Library.lineBeam(a, b, RUN_THROUGH_COLOR, simple)
		elseif event.v == "stunSpread" then
			-- Kapłan A (pakiet C, Wave): the stun jumps to the enemies around the stunned one
			Library.lightning(a, b, STUN_SPREAD_COLOR, 0.3, simple)
		elseif event.v == "blackCat" then
			-- Kapłan A (pakiet J, Black Cat): a Misfortune stack jumps from the missing enemy to the next one
			Library.lineBeam(a, b, HEX_COLOR, simple)
		elseif event.v == "illOmen" then
			-- Kapłan A (pakiet J, Ill Omen): full Misfortune trips the enemy
			Library.impactFlash(b, 2.4, HEX_COLOR, { simple = simple })
			Library.sparks(b, HEX_COLOR, { simple = simple, count = 8 })
		elseif event.v == "venomJump" then
			-- Hunter A P6c (Plague): the tip poison jumps on by itself, a green thread
			Library.lineBeam(a, b, VENOM_COLOR, simple)
		end
	end

	-- Hunter A P6c (Services/HunterVenomService): the Trapper's venom. "cloud" = a green haze on the ground (p, r, d s),
	-- "ground" = the moss ring of Hunting Ground (p, r, d s), "burst" = Venom Burst's green puff on the target (e).
	local function flatDisc(name: string, at: Vector3, radius: number, color: Color3, transparency: number): Part
		local disc = effectPart(name, Vector3.new(0.2, radius * 2, radius * 2), color, Enum.PartType.Cylinder)
		disc.CFrame = CFrame.new(at + Vector3.new(0, 0.15, 0)) * CFrame.Angles(0, 0, math.rad(90))
		disc.Transparency = transparency
		return disc
	end

	function venomFx(event: { [string]: any })
		local radius = tonumber(event.r) or 0
		local life = math.clamp(tonumber(event.d) or 1, 0.2, 10)
		local at = if typeof(event.p) == "Vector3" then event.p else nil
		if event.v == "cloud" and at and radius > 0 then
			local disc = flatDisc("VenomCloud", at, radius, VENOM_COLOR, 0.55)
			TweenService:Create(disc, TweenInfo.new(life, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
				Transparency = 1,
			}):Play()
			destroyLater(disc, life + 0.1)
			if not lowQuality() then
				local haze = effectPart("VenomHaze", Vector3.one * radius, VENOM_LIGHT, Enum.PartType.Ball)
				haze.CFrame = CFrame.new(at + Vector3.new(0, radius * 0.25, 0))
				haze.Transparency = 0.8
				TweenService:Create(haze, TweenInfo.new(life, Enum.EasingStyle.Sine, Enum.EasingDirection.Out), {
					Size = Vector3.new(radius * 2, radius * 0.9, radius * 2),
					Transparency = 1,
				}):Play()
				destroyLater(haze, life + 0.1)
			end
		elseif event.v == "ground" and at and radius > 0 then
			local ring = flatDisc("HuntingGround", at, radius, VENOM_MOSS, 0.7)
			TweenService:Create(ring, TweenInfo.new(life, Enum.EasingStyle.Linear), { Transparency = 1 }):Play()
			destroyLater(ring, life + 0.1)
		elseif event.v == "burst" then
			local model = findModel(if type(event.e) == "string" then event.e else nil)
			if not model then
				return
			end
			local ball = effectPart("VenomBurst", Vector3.one * 0.6, VENOM_LIGHT, Enum.PartType.Ball)
			ball.CFrame = CFrame.new(centre(model))
			ball.Transparency = 0.3
			local size = math.clamp(2 + (tonumber(event.n) or 1) * 0.5, 2, 6)
			TweenService:Create(ball, TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
				Size = Vector3.one * size,
				Transparency = 1,
			}):Play()
			destroyLater(ball, 0.35)
		end
	end
end

-- S159: a hazard cast: HazardFx draws it; the caster gathers over its warning, a regular shot already drew back with
-- its "aw". S159a: a boss pattern plays its gesture (Data/BossMotions.patterns, timed by Logic/HazardGesture against
-- the server clock): the anticipation and the charge glow over the warning with its wind sound, the blow at the
-- release with its sound and shake, a channel held to its last shot, the body turning with a breath or a spiral. A
-- pattern added to an attack (`rides`) leaves all of it to the attack's own telegraph.
local function hazardCast(event: { [string]: any })
	local insts = HazardFx.spawn(event)
	local caster = findModel(if type(event.e) == "string" then event.e else nil)
	local patternId = if type(event.p) == "string" then event.p else nil
	local pattern = if patternId then HazardPatterns.get(patternId) else nil
	if not caster or not patternId or not pattern or pattern.regular then
		return
	end
	local info = SfxController.Mob(caster)
	local bossId = info and info.boss
	local gesture = if bossId then BossMotions.gesture(bossId, patternId) else nil
	if gesture and gesture.rides then
		return
	end
	local warn = tonumber(event.d) or tonumber(event.w) or Hazards.MIN_WARN
	local timing = HazardGesture.timing(pattern, warn)
	-- the event left the server a moment ago: the blow still lands at the server's release
	local lag = math.clamp(Workspace:GetServerTimeNow() - (tonumber(event.t0) or Workspace:GetServerTimeNow()), 0, 0.3)
	local windup = math.max(0.2, timing.windup - lag)
	-- S160: the cast bar (the attack's or the pattern's name) and the banner of a big pattern; audit lochy R01: what
	-- to do by its emitters (a wave or a wall: off the lane, a low ring: jump, bombs: get out, bolts: dodge)
	local kinds, low = TelegraphCue.kindsOf(pattern)
	local hazardInfo: BossCast.Info = { big = pattern.big, regular = pattern.regular, kinds = kinds, low = low }
	local origin = if typeof(event.o) == "Vector3" then event.o else Vector3.zero
	announceCast(
		caster,
		if type(event.e) == "string" then event.e else nil,
		castName(bossId, if type(event.a) == "string" then event.a else nil, patternId),
		windup,
		Color3.fromHex(TelegraphCue.color(TelegraphCue.of(hazardInfo))),
		hazardInfo,
		origin
	)
	local style = gesture and gesture.style
	if style then
		local root = caster:FindFirstChild("HumanoidRootPart")
		local look = if root and root:IsA("BasePart") then root.CFrame.LookVector else Vector3.new(0, 0, -1)
		local from, to = HazardGesture.turnOf(pattern, insts or {}, HazardGesture.facing(look.X, look.Z))
		AnimationController.MonsterAttack(caster, windup, false, patternId, nil, {
			style = style,
			hold = timing.hold,
			turnFrom = from,
			turnTo = to,
			procedural = true,
		})
	else
		-- no gesture of its own: a replaced attack poses as itself
		local a = if type(event.a) == "string" then event.a else nil
		if bossId and a and BossMotions.attack(bossId, a) then
			AnimationController.MonsterAttack(caster, windup, false, a)
		end
	end
	local ownGather = MotionFx.claims(caster, style)
	if not lowQuality() and not ownGather then
		Library.charge(caster, Color3.fromHex(pattern.color), windup, 2.5, false)
	end
	SfxController.Play((gesture and gesture.windSound) or "telegraph.warn", caster, "other")
	local releaseSound = (gesture and gesture.sound) or (if bossId then `boss.{bossId}.attack` else nil)
	local shakeAt = gesture and gesture.shake or 0
	Clock.after(windup, function()
		if not caster.Parent then
			return
		end
		if releaseSound then
			SfxController.Play(releaseSound, caster, "other")
		end
		if shakeAt > 0 then
			local root = caster:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") then
				shakeNear(root.Position, shakeAt)
			end
		end
	end)
end

local function handle(event: { [string]: any })
	local kind = event.k
	if kind == "dmg" then
		onDamage(event)
	elseif kind == "heal" then
		onHeal(event)
	elseif kind == "atk" then
		local attacker = findModel(event.s)
		local target = findModel(event.t)
		if attacker and target then
			if attacker:GetAttribute("MonsterId") ~= nil then
				local wound = windUntil[attacker]
				if wound and os.clock() <= wound + 0.35 then
					windUntil[attacker] = nil -- S159: drawn back by "aw": the pose strikes on its own
				else
					AnimationController.MonsterAttack(attacker, nil, true)
				end
				if event.st == "melee" then
					monsterMelee(attacker, target)
				else
					monsterShot(attacker, target, event.st)
				end
				-- S111: the family's attack sound at once (a basic monster attack lands with the event)
				local info = SfxController.Mob(attacker)
				if info then
					local who = SfxController.Higher(SfxController.WhoOf(attacker), SfxController.WhoOf(target))
					SfxController.Play(`mob.{info.family}.attack`, attacker, who, sourceOf(attacker))
				end
			else
				playerAttack(attacker, target, event)
			end
		end
	elseif kind == "trait" then
		traitFx(event)
	elseif kind == "venom" then
		venomFx(event) -- Hunter A P6c
	elseif kind == "tele" then
		-- S117: the telegraph and the caster's gather start in this frame with the same windup (pose by the id `a`)
		local caster = findModel(event.e)
		telegraph(event, caster)
		if caster then
			AnimationController.MonsterAttack(
				caster,
				tonumber(event.cw) or tonumber(event.t), -- S134: a mark's gesture is shorter than its circle
				false,
				if type(event.a) == "string" then event.a else nil,
				if typeof(event.cf) == "CFrame" then event.cf else nil
			)
		end
	elseif kind == "hz" then
		hazardCast(event) -- S159
	elseif kind == "hzx" then
		HazardFx.hit(event)
	elseif kind == "hzc" then
		HazardFx.clear(event)
	elseif kind == "aw" then
		local attacker = findModel(event.s)
		local w = tonumber(event.w)
		if attacker and w then
			windUntil[attacker] = os.clock() + w
			-- studio review 2026-10-21: a melee draw plays the slot of Logic/BasicBlow too (AnimLab shows the same)
			local draw = rangedDraw(attacker, event.st) or { slot = BasicBlow.slot("melee") }
			draw.shot = if type(event.st) == "string" then event.st else nil -- template animation: a biped's thrown blow
			AnimationController.MonsterAttack(attacker, w, false, nil, nil, draw)
		end
	elseif kind == "aura" then
		auraRing(event) -- audyt-spolecznosc 2026-12-15 (P6)
	elseif kind == "teleCancel" then
		if event.ip == true then
			interruptCast(event) -- walka-telegrafy P1
		else
			cancelMark(event) -- S134
		end
	elseif kind == "alert" then
		MonsterCue.alert(findModel(if type(event.e) == "string" then event.e else nil)) -- walka-ai P5
	elseif kind == "slip" then
		MonsterCue.slip() -- walka-telegrafy P3
		SfxController.Ui("ui.slip")
	elseif kind == "blow" then
		channelBlow(event) -- S134
	elseif kind == "reward" then
		local character = player.Character
		-- S111: the gold of the reward clinks once
		if (tonumber(event.gold) or 0) > 0 then
			SfxController.Ui("ui.coin")
		end
		if character then
			-- S109: a reward without EXP (contracts 1-3, firstSpring) shows the gold alone
			-- owner 2026-12-10: a frozen character gains no EXP (the Monk of Oblivion), so the reward shows the gold alone
			local frozen = ExpFreeze.isFrozen(
				State.Get({ "character", "expFrozen" }),
				State.Get({ "character", "expFrozenUntil" }),
				WallClock.now()
			)
			-- walka-C (P1): close kills add up into one line over the skill bar (Hud/RewardTicker), zero parts left out;
			-- S134k: the Hunter's Marks of handed in hunting contracts count there too
			RewardTicker.push(if frozen then 0 else event.exp, event.gold, event.marks, event.quest)
		end
		-- Boss kill (S30): the reward card with the personal roll and the grind progress.
		if type(event.boss) == "string" then
			DungeonController.ShowReward({
				boss = event.boss,
				exp = tonumber(event.exp),
				gold = tonumber(event.gold),
				gotLeg = event.gotLeg == true,
				gotMyth = event.gotMyth == true,
				leg = tonumber(event.leg),
				myth = tonumber(event.myth),
				runs = tonumber(event.runs),
				dailyRuns = tonumber(event.dailyRuns),
				luckMul = tonumber(event.luckMul),
				luckFrom = if type(event.luckFrom) == "string" then event.luckFrom else nil,
				upgraded = event.upgraded == true,
				extra = event.extra == true,
				summary = FightView.rows(event.sum),
				fight = FightView.header(event.fs), -- S134f: time, deaths, dodged blows
				drop = FightView.drop(event.drop), -- S134f: the party loot
				-- S97: the personal mount roll (ids checked against the data)
				mount = if type(event.mount) == "string" and MountData.get(event.mount) then event.mount else nil,
				mountSkin = if type(event.mountSkin) == "string" and Cosmetics.get(event.mountSkin)
					then event.mountSkin
					else nil,
			})
		end
	end
end

function CombatFxController.Init(registry)
	DungeonController = registry.Get("DungeonController")
	MonsterView = registry.Get("MonsterViewController")
	AnimationController = registry.Get("AnimationController")
	SfxController = registry.Get("SfxController")
	VfxController = registry.Get("VfxController")
	VfxController.SetShake(shake)
	AnimationController.OnRoar(onRoar) -- S117
	-- S117 (E7): a boss's death shakes the camera of players near it
	MonsterView.OnBossDeath(function(model: Model)
		local root = model:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			shakeNear(root.Position, BOSS_DEATH_SHAKE)
		end
	end)
	fxFolder = Instance.new("Folder")
	fxFolder.Name = "Vaelthorn_CombatFx"
	fxFolder.Parent = Workspace
	guiFolder = Instance.new("Folder")
	guiFolder.Name = "Vaelthorn_CombatGui"
	guiFolder.Parent = player:WaitForChild("PlayerGui")
	for _ = 1, 12 do
		table.insert(pool, newBillboard())
	end
	-- S159: the hazards' drawing
	HazardFx.init({
		findModel = findModel,
		low = lowQuality,
		play = function(key: string, at: Vector3)
			SfxController.Play(key, at, "other")
		end,
		near = function(at: Vector3): boolean
			local camera = Workspace.CurrentCamera
			return not camera or (camera.CFrame.Position - at).Magnitude <= Config.EffectRadius + 40
		end,
	})
end

-- walka-C (audit walka-statusy P4): a short word over `model` as a hard control begins ("Zamrożony!",
-- StatusAuraController), with its sound; the word follows the damage numbers' setting (none while they are off).
function CombatFxController.Callout(model: Model, text: string, color: Color3, sound: string?)
	if sound then
		SfxController.Play(sound, model, SfxController.WhoOf(model))
	end
	if numberMode() == "off" or not model.Parent then
		return
	end
	floatText(
		headPosition(model) + Vector3.new(0, 1.6, 0),
		text,
		color,
		numberSize(DamageNumbers.calloutSize),
		{ rise = 2, pop = 1.3, heavy = true, sheen = true }
	)
end

-- Whether a stun broke `model`'s cast just now ("teleCancel" with `ip`): its stun callout stays quiet then.
function CombatFxController.InterruptedRecently(model: Model): boolean
	local at = interruptedAt[model]
	return at ~= nil and os.clock() - at <= INTERRUPT_QUIET
end

-- Admin /anim (S22): plays a weapon's attack on our own character (no target, no damage). S110: `model` (an AnimLab
-- mannequin) instead of our character. S113: calls within AttackMotions.COMBO_WINDOW play the combo; `step` forces a
-- step (AnimLab `attack <type> <step>`); `target` (the AnimLab target) gets the hit's effects and the shot.
function CombatFxController.PreviewAttack(weaponType: string?, model: Model?, step: number?, target: Model?)
	local character = model or player.Character
	if not character then
		return
	end
	local motion = AttackPose.motionFor(weaponType)
	attackFx(character, target, weaponType, AttackPose.projectile(motion) == nil, nil, step)
end

-- S113 AnimLab `hit <material> [crit]`: the sparks, the sound and the reaction of a basic hit on `target` struck from
-- `from`, as if a dmg event arrived (no number).
function CombatFxController.PreviewHit(target: Model, from: Vector3, material: string, crit: boolean)
	local who = SfxController.WhoOf(target)
	SfxController.Play(SfxRules.hitKey(material, Sfx.playable), target, who)
	if crit then
		SfxController.Play("hit.crit", target, who)
	end
	flash(target, nil)
	if not hitSparks(target, from, material, crit) then
		impact(target, crit)
	end
	AnimationController.MonsterHit(target, from)
	if target:GetAttribute("MonsterId") == nil then
		AnimationController.CharacterHit(target, from, crit)
	end
end

-- S110 AnimLab: the ground telegraph of a "tele" event (boss / Elite II attacks) without the server. S111: with its
-- sounds (`caster`: the stage's boss, attribute PreviewMonsterId).
function CombatFxController.PreviewTelegraph(event: { [string]: any }, caster: Model?)
	telegraph(event, caster)
end

-- /film, the heroes' last picture of a boss scene: nothing of the fight is drawn any more (what is there fades out).
local quiet = false
function CombatFxController.Quiet(on: boolean)
	quiet = on
end

local WARN_EVERY = 2
local warnedAt = -math.huge

function CombatFxController.Start()
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(function()
			stepFlights()
		end)
		if not ok then
			warn(`[CombatFxController] {err}`)
			table.clear(flights)
		end
	end)
	Net.On("CombatFx", function(batch: any)
		if type(batch) ~= "table" then
			return
		end
		for _, event in batch do
			if type(event) == "table" and (not quiet or event.k == "teleCancel" or event.k == "hzc") then
				local ok, err = pcall(function()
					handle(event)
				end)
				if not ok then
					-- S29: never silent; at most one warning per WARN_EVERY seconds so a broken event cannot flood.
					local now = os.clock()
					if now - warnedAt >= WARN_EVERY then
						warnedAt = now
						warn(`[CombatFxController] {tostring(event.k)} event failed: {err}`)
					end
				end
			end
		end
	end)
end

return CombatFxController
