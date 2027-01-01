--!strict
-- The hands-on tutorial, client side (S155, docs/DESIGN.md §20 "Samouczek"; rules in Logic/Tutorial). It replaced the
-- S14 HUD guide (GuideController and its nine bubbles): one hint of the current step at a time (UI/Screens/Hud/
-- TutorialHint on the HUD layer, iron with a brass edge), placed next to the real HUD element of the step
-- (UI/HudAnchors; the thumbstick zone on a phone) with a pulsing outline over it, re-placed every TICK so a resize or a
-- rotation moves it with the HUD. Texts name the player's own keys on PC (Tutorial.keyArgs) and buttons on a phone.
-- It reports only the client steps (Tutorial.clientAllowed): "move" once the player walked Data/Tutorial.MOVE_STUDS
-- steering (Tutorial.walk: the spawn pivot and teleports never count) and turned the camera; the server counts the
-- rest itself. The hint hides while a modal, a cutscene (the HUD layer is hidden), death or a dialog window (NPC,
-- quest, login reward, "What has changed") is up (powroty 2026-12-15: the entry greetings wait for the end of the
-- tutorial, EntryController, so the hint never waits for them). W28: while the hint shows, every step
-- with a world target (Logic/Tutorial.guide) drives the golden world guide (GuidePointerController: an arrow over the
-- head, chevrons on the ground, a diamond over the target, an arrow at the screen's edge): the captain, the player's target
-- or the nearest monster (else the story quest's target), the first valuable drop's bag. The texts saying "follow the
-- golden arrow" mean that guide (the owner saw no arrow before: the only one was the tracker's small glyph). When the
-- server finishes the tutorial the closing hint stays Data/Tutorial.DONE_SECONDS (a touch closes it), and when the
-- level reward arrives a toast lists it.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): where the tile stands is Logic/TutorialTile.place
-- (pure, tested in tests/tutorial.spec): next to its element and, besides, off the message zone on PC and a tablet
-- (toasts and banners stand there) and off the attack button's skill arc on a phone. On a phone in landscape a step
-- reads its `.phone` text when there is one (Logic/Tutorial.text: the backpack sits in the drawer behind "Menu").
-- Final UI review 2026-11-10: on a phone in landscape the tile stands in the left column, off the thumbstick zone, the
-- buttons round the attack button and the target's band (Logic/TutorialTile, `compact`), and its skip is a "×" in the
-- caption row (Hud/TutorialHint, Compact).
-- start-R02 (audit "pierwsza godzina" P1-P9, owner 2026-12-15): the steps are move and camera, the captain, attack,
-- skill, the first valuable drop's bag ("loot": the golden guide points at the bag, LootController.FirstBag) and
-- putting it on ("equip"). Step 1 waits for the arrival scene (player attribute VaelIntroDone, at most
-- Data/Tutorial.INTRO_WAIT s). "move" also wants the camera turned Data/Tutorial.LOOK_DEGREES. The potion hint
-- (Tutorial.POTION) stands over the step while HP is under Data/Tutorial.POTION_HP until the first drink. One guide
-- only: the golden world guide (no NavController path besides it, P6); where its arrow leads elsewhere than the step's
-- own target the text names the place (Tutorial.FOLLOW, P4). The closing card says "✓", plays a fanfare and names the
-- next goal (P8).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudAnchors = require(script.Parent.Parent.UI.HudAnchors)
local HudCover = require(script.Parent.Parent.UI.HudCover)
local HudSlots = require(script.Parent.Parent.UI.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local GuidePointer = require(script.Parent.GuidePointerController)
local LootController = require(script.Parent.LootController)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Net = require(ReplicatedStorage.Shared.Net)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneLayout = require(script.Parent.Parent.UI.PhoneLayout)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local Scale = require(script.Parent.Parent.UI.Scale)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local TopBandState = require(script.Parent.Parent.UI.TopBandState)
local Tutorial = require(ReplicatedStorage.Shared.Logic.Tutorial)
local TutorialData = require(ReplicatedStorage.Shared.Data.Tutorial)
local TutorialHint = require(script.Parent.Parent.UI.Screens.Hud.TutorialHint)
local TutorialTile = require(ReplicatedStorage.Shared.Logic.TutorialTile)

local TutorialController = {
	Name = "TutorialController",
	Deps = {
		"UIController",
		"WindowManager",
		"LootController",
		"SfxController",
		"CutsceneController",
		"GuidePointerController",
		"TargetController",
	},
}

local UIController: any
local WindowManager: any
local SfxController: any
local CutsceneController: any
local GuidePointerController: any
local TargetController: any

local TICK = 0.2 -- seconds between two placements of the hint
local RESEND = 3 -- seconds before a client step is reported again (the state did not count it yet)
-- Windows that are a conversation or a letter: the hint waits until they close.
local BLOCKING = { "npc", "login", "whatsnew" }

local scope = Fusion.scoped(Fusion)
local phase = State.Value({ "session", "phase" })

local view = scope:Value(nil :: TutorialHint.View?)
local visible = scope:Value(false)
local position = scope:Value(UDim2.new())
local arrow = scope:Value(nil :: TutorialHint.Arrow?)
local outline = scope:Value(nil :: HudAnchors.Rect?)
local width = scope:Computed(function(use): number
	return TutorialTile.width(use(Device.Touch) == true, use(PhoneLayout.Compact))
end)

local root: Frame
local hint: TutorialHint.Api

local current: Tutorial.State? = nil -- the state of the character in the world now
local currentId: string? = nil -- its character id (a character switch is no transition)
local finaleUntil = 0 -- os.clock() until which the closing hint shows
local skipSent = false -- hides the hint between TutorialSkip and the server's answer
local waited = false -- the hidden tile skipped one tick to take its new text's height
local sentAt: { [string]: number } = {} -- client step -> os.clock() of the last report
local lastAt: Vector3? = nil -- the root's position at the last sample
local lastModel: Model? = nil
local walked = 0 -- studs the player walked steering (Tutorial.walk)
local hunted: Model? = nil -- the monster the world guide points at in the "attack" step (kept while alive and near)
local BAG_RANGE = 60 -- studs within which the "loot" step points at the first bag; farther the story quest leads
local HUNT_RANGE = 220 -- studs within which the "attack" step points at a monster
local turned = 0 -- degrees the camera turned (Tutorial.turn)
local lastYaw: number? = nil
local playingSince = 0 -- os.clock() of entering the world (the arrival scene's safety, Data/Tutorial.INTRO_WAIT)
local INTRO_ATTRIBUTE = "VaelIntroDone" -- set by the arrival scene when it ends or is skipped

local function counted(state: Tutorial.State, id: string): boolean
	local index = Tutorial.indexOf[id]
	return state.done or state.step > index or (state.pending ~= nil and state.pending[id] == true)
end

local function report(id: string)
	local last = sentAt[id]
	if last and os.clock() - last < RESEND then
		return
	end
	sentAt[id] = os.clock()
	Net.Send("TutorialEvent", id)
end

local function rewardToast()
	local parts: { string } = {}
	local title = Cosmetics.get(TutorialData.REWARD.title)
	if title then
		table.insert(parts, Text.now(title.nameKey))
	end
	for _, entry in TutorialData.REWARD.items do
		table.insert(parts, `{entry.n}× {ItemText.name(entry.id)}`)
	end
	Toast.push(
		Text.now("tutorial.reward"),
		"success",
		8,
		Text.now("tutorial.reward.info", { items = table.concat(parts, ", ") })
	)
end

-- start-R02 (P8): the closing card's next goal: the level reward while it waits ("At level 5: a title and 10
-- potions"), else nothing.
local function goalLine(state: Tutorial.State): string?
	if state.reward then
		return nil
	end
	local parts: { string } = {}
	local title = Cosmetics.get(TutorialData.REWARD.title)
	if title then
		table.insert(parts, Text.now("tutorial.goalTitle"))
	end
	for _, entry in TutorialData.REWARD.items do
		table.insert(parts, `{entry.n}× {ItemText.name(entry.id)}`)
	end
	return Text.now("tutorial.goal", { level = TutorialData.REWARD_LEVEL, reward = table.concat(parts, ", ") })
end

local function onState()
	local raw = State.Get({ "character", "tutorial" })
	local id = State.Get({ "character", "id" })
	if raw == nil then
		current, currentId = nil, nil
		return
	end
	local state = Tutorial.sanitize(raw)
	local before = if id == currentId then current else nil
	current, currentId = state, id
	skipSent = false
	if before and Fusion.peek(phase) == "playing" then
		if not before.done and Tutorial.finale(state) then
			finaleUntil = os.clock() + TutorialData.DONE_SECONDS
			SfxController.Ui("ui.achievement") -- start-R02 (P8): the closing card's fanfare
		end
		if not before.reward and state.reward then
			rewardToast()
		end
	end
end

-- Whether something the hint must not cover is up now.
local function blocked(): boolean
	if WindowManager.HasModal() or CutsceneController.IsPlaying() or State.Get({ "death" }) ~= nil then
		return true
	end
	for _, id in BLOCKING do
		if Fusion.peek(WindowManager.IsOpen(id)) then
			return true
		end
	end
	return false
end

-- The client step: walking (only while the player steers, never the spawn pivot) and turning the camera.
local function watchClientSteps(state: Tutorial.State)
	if not counted(state, "move") then
		local model = Players.LocalPlayer.Character
		local part = model and model:FindFirstChild("HumanoidRootPart")
		local humanoid = model and model:FindFirstChildOfClass("Humanoid")
		if model and part and part:IsA("BasePart") and humanoid then
			local at = part.Position
			if lastModel ~= model or not lastAt or part.Anchored then
				lastModel = model -- a new model or a root held by the placement: start from here
			else
				local from = lastAt :: Vector3
				local steering = humanoid.MoveDirection.Magnitude > 0
				walked = Tutorial.walk(walked, at.X - from.X, at.Z - from.Z, steering)
			end
			lastAt = at
		end
		local camera = Workspace.CurrentCamera
		if camera then
			local look = camera.CFrame.LookVector
			local yaw = math.deg(math.atan2(look.X, look.Z))
			if lastYaw then
				turned = Tutorial.turn(turned, yaw - (lastYaw :: number))
			end
			lastYaw = yaw
		end
		if Tutorial.moved(walked) and Tutorial.looked(turned, walked) then
			report("move")
		end
	end
end

-- start-R02: whether step 1 still waits for the arrival scene (VaelIntroDone, at most Data/Tutorial.INTRO_WAIT s).
local function introWaits(state: Tutorial.State): boolean
	if state.step ~= 1 or state.done or Players.LocalPlayer:GetAttribute(INTRO_ATTRIBUTE) == true then
		return false
	end
	return os.clock() - playingSince < TutorialData.INTRO_WAIT
end

-- start-R02 (P2): the character's HP as a share of its maximum (1 when unknown).
local function hpShare(): number
	local hp = tonumber(State.Get({ "character", "hp" }))
	local max = tonumber(State.Get({ "derived", "values", "maxHp" }))
	if not hp or not max or max <= 0 then
		return 1
	end
	return hp / max
end

-- Whether a text key exists in the UI's language (a step's `.phone` text is optional).
local function hasText(key: string): boolean
	return Locale.has(key, Fusion.peek(Text.Lang))
end

-- The first key label of a step on PC (the plaque), nil without keys.
local function plaque(args: { [string]: string }): string?
	local names: { string } = {}
	for name in args do
		table.insert(names, name)
	end
	table.sort(names)
	return if #names > 0 then args[names[1]] else nil
end

local function sameView(a: TutorialHint.View?, b: TutorialHint.View?): boolean
	if a == nil or b == nil then
		return a == b
	end
	return a.caption == b.caption
		and a.text == b.text
		and a.key == b.key
		and a.finale == b.finale
		and a.veteran == b.veteran
		and a.goal == b.goal
end

local function sameRect(a: HudAnchors.Rect?, b: HudAnchors.Rect?): boolean
	if a == nil or b == nil then
		return a == b
	end
	return a.x == b.x and a.y == b.y and a.w == b.w and a.h == b.h
end

local function sameArrow(a: TutorialHint.Arrow?, b: TutorialHint.Arrow?): boolean
	if a == nil or b == nil then
		return a == b
	end
	return a.glyph == b.glyph and a.position == b.position
end

local function hide()
	GuidePointerController.Set("tutorial", nil)
	visible:set(false)
	TopBandState.keep(nil)
	if Fusion.peek(outline) ~= nil then
		outline:set(nil)
	end
end

local function alive(model: Model?): boolean
	return model ~= nil and model.Parent ~= nil and model:GetAttribute("Dead") ~= true
end

-- The monster the "attack" step points at: the player's own target, else the one already shown while alive and
-- near, else the nearest living monster within HUNT_RANGE.
local function huntTarget(): Model?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local picked = Fusion.peek(TargetController.Target)
	if typeof(picked) == "Instance" and picked:IsA("Model") and picked:GetAttribute("MonsterId") ~= nil then
		if alive(picked) then
			return picked
		end
	end
	local function near(model: Model): number
		return (model:GetPivot().Position - root.Position).Magnitude
	end
	local kept = hunted
	if kept and alive(kept) and near(kept) <= HUNT_RANGE then
		return kept
	end
	local best: Model? = nil
	local bestDistance = HUNT_RANGE
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		for _, child in monsters:GetChildren() do
			if child:IsA("Model") and child:GetAttribute("MonsterId") ~= nil and alive(child) then
				local d = near(child)
				if d < bestDistance then
					best, bestDistance = child, d
				end
			end
		end
	end
	hunted = best
	return best
end

-- The world guide of a step (Logic/Tutorial.guide) as a GuidePointer spec, nil = none, and the locale key of the place
-- it leads to when that is not the step's own target (the text then names it, Tutorial.FOLLOW).
local function guideSpec(step: Tutorial.Step): (GuidePointer.Spec?, string?)
	local quests = State.Get({ "character", "quests" })
	local mainTaken = type(quests) == "table" and quests.main ~= nil
	local guide = Tutorial.guide(step, mainTaken)
	if not guide then
		return nil, nil
	end
	if guide.kind == "npc" and guide.id then
		local def = Npcs.get(guide.id)
		return if def then { map = def.map, npc = def.id } else nil, nil
	end
	if guide.kind == "bag" then
		local bag = LootController.FirstBag()
		local character = Players.LocalPlayer.Character
		if bag and character then
			if (bag:GetPivot().Position - character:GetPivot().Position).Magnitude <= BAG_RANGE then
				return { model = bag }, nil
			end
		end
	end
	if guide.kind == "monster" then
		local model = huntTarget()
		if model then
			return { model = model }, nil
		end
	end
	local target = Fusion.peek(QuestTrack.Target)
	if target then
		-- a monster step with no monster near (the bag's: walked away from it) follows the story quest: the text says where (P4)
		local follow = if guide.kind == "monster" or guide.kind == "bag" then Tutorial.followName(target) else nil
		return { map = target.map, x = target.x, z = target.z, npc = target.npc }, follow
	end
	return nil, nil
end

local function tick()
	local state = current
	if not state or Fusion.peek(phase) ~= "playing" or not ServerModeView.isWorld() then
		hide()
		return
	end
	if introWaits(state) or Fusion.peek(HudCover.Film) then
		hide() -- the arrival scene first (start-R02)
		return
	end
	watchClientSteps(state)
	local step = Tutorial.current(state)
	local finale = false
	if not step and finaleUntil > os.clock() then
		step = Tutorial.finale(state)
		finale = step ~= nil
	end
	-- start-R02 (P2): the potion hint over the step (or after the tutorial) while HP is low and nothing was drunk yet
	local potion = not finale and Tutorial.potionHint(state, hpShare())
	if potion then
		step = Tutorial.POTION
	end
	if not step or skipSent then
		hide()
		return
	end
	if blocked() then
		hide()
		return
	end

	local touch = Fusion.peek(Device.Touch) == true
	local compact = Fusion.peek(PhoneLayout.Compact) == true
	local spec: GuidePointer.Spec?, followKey: string? = nil, nil
	if not finale then
		spec, followKey = guideSpec(step)
	end
	local follow = followKey ~= nil
	local binds = State.Get({ "account", "settings", "keys" })
	local args = if touch then {} else Tutorial.keyArgs(step, if type(binds) == "table" then binds else nil)
	if followKey then
		args = { target = Text.now(followKey) }
	end
	local index = Tutorial.indexOf[step.id]
	local title = Text.now("tutorial.title")
	local caption = if finale
		then Text.now("tutorial.captionDone", { title = title, total = Tutorial.ACTIONS })
		elseif potion then title
		else Text.now("tutorial.caption", { title = title, n = index, total = Tutorial.ACTIONS })
	local nextView: TutorialHint.View = {
		caption = caption,
		text = Text.now(Tutorial.text(step, touch, follow, compact, hasText), args),
		key = if touch or follow then nil else plaque(args),
		finale = finale,
		veteran = Tutorial.veteran(State.Get({ "slots" })),
		goal = if finale then goalLine(state) else nil,
	}
	local fresh = not sameView(Fusion.peek(view), nextView)
	if fresh then
		view:set(nextView)
	end
	-- Studio check of phase 4 (the closing tile stood ~100 px too high for a tick, placed by the height of the step
	-- before it): a hidden tile with new text waits one tick, so it shows placed by its own height
	if fresh and not Fusion.peek(visible) and not waited then
		waited = true
		return
	end
	waited = false

	local factor = Scale.get()
	local size = Fusion.peek(Scale.HudSize) -- the HUD's area (the layer's part on the screen)
	local bw = Fusion.peek(width)
	local tall = hint.box.AbsoluteSize.Y / factor
	local bh = math.max(tall, 120)
	local rect = if finale then nil else HudAnchors.find(root, Tutorial.anchorOf(step, follow), touch, factor)
	local avoid = table.clone(TutorialTile.avoid(size.X, size.Y, touch, compact))
	local guideBar = if compact then nil else Fusion.peek(HudSlots.Zones).guide -- the Stop / Go bar over the skills
	if guideBar then
		table.insert(avoid, guideBar)
	end
	local x, y, pointer = TutorialTile.place(
		rect,
		{ w = bw, h = bh, tall = math.max(tall, 1) },
		{ w = size.X, h = size.Y },
		touch,
		Fusion.peek(HudSlots.Menu),
		avoid,
		compact
	)
	local a: TutorialHint.Arrow? = if pointer
		then { glyph = pointer.glyph, position = UDim2.fromOffset(pointer.x, pointer.y) }
		else nil
	local at = UDim2.fromOffset(math.floor(x), math.floor(y))
	if Fusion.peek(position) ~= at then
		position:set(at)
	end
	-- Studio check of phase 4: the toasts keep clear of the tile (UI/TopBandState.Keep, in screen pixels)
	local origin = root.AbsolutePosition
	local tile = {
		left = origin.X + math.floor(x) * factor,
		top = origin.Y + math.floor(y) * factor,
		right = origin.X + (math.floor(x) + bw) * factor,
		bottom = origin.Y + (math.floor(y) + bh) * factor,
	}
	-- UI review 2, round 4: the tile lies under the windows: one that covers a part of it hides it whole
	local covered = false
	for _, window in Fusion.peek(HudCover.Rects) do
		covered = covered or HudStack.covers(tile, window, 0)
	end
	TopBandState.keep(if covered then nil else tile)
	if not sameArrow(Fusion.peek(arrow), a) then
		arrow:set(a)
	end
	if not sameRect(Fusion.peek(outline), rect) then
		outline:set(rect)
	end
	GuidePointerController.Set("tutorial", spec)
	visible:set(not covered)
end

function TutorialController.Init(registry)
	UIController = registry.Get("UIController")
	WindowManager = registry.Get("WindowManager")
	SfxController = registry.Get("SfxController")
	CutsceneController = registry.Get("CutsceneController")
	GuidePointerController = registry.Get("GuidePointerController")
	TargetController = registry.Get("TargetController")
	root = UIController.GetLayer("Screens")
	hint = TutorialHint(scope, {
		View = view,
		Visible = visible,
		Position = position,
		Width = width,
		Arrow = arrow,
		Outline = outline,
		Compact = PhoneLayout.Compact,
		OnSkip = function()
			skipSent = true
			hide()
			Net.Send("TutorialSkip")
		end,
		OnClose = function()
			finaleUntil = 0
			hide()
		end,
	})
	hint.frame.Parent = root
end

function TutorialController.Start()
	scope:Observer(State.Value({ "character", "tutorial" })):onBind(onState)
	scope:Observer(phase):onBind(function()
		if Fusion.peek(phase) ~= "playing" then
			finaleUntil = 0
			lastAt, lastModel, walked = nil, nil, 0
			turned, lastYaw = 0, nil
			table.clear(sentAt)
		else
			playingSince = os.clock()
		end
	end)
	local acc = 0
	RunService.Heartbeat:Connect(function(dt: number)
		acc += dt
		if acc >= TICK then
			acc = 0
			tick()
		end
	end)
end

return TutorialController
