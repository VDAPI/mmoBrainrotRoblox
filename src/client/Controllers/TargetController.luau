--!strict
-- Targeting and attack input (DESIGN §24, reworked in S16):
--   LMB / tap on an enemy  = select it and attack (the character walks into range, faces it, the server
--                            runs the auto-attack). Picking is forgiving: when the ray misses the model,
--                            the enemy drawn closest to the cursor within PICK_RADIUS pixels is used.
--   holding LMB            = keep fighting: when the target dies the next enemy near the cursor is picked.
--   auto target (option)   = after a kill, the nearest monster that is fighting us becomes the next target.
--                            S134d: also a character standing without an attack (no target, a dead / friendly
--                            one, or one stopped by moving) takes the nearest monster hitting it and fights it back
--                            IN PLACE (no walking, `Retaliate`); after that kill the next attacker, again in place.
--                            Monsters only (players never carry AggroUserId), so it never starts PvP. Any click,
--                            skill, Tab or movement gives the control back (the S16 / S18 behaviour).
--   Tab (optional)         = next nearest target in front of the camera. Q (rebindable) / click on the
--                            ground = clear.
-- The hovered enemy gets a faint outline so the player sees what a click will hit. The selected model gets
-- a Highlight and the server is told with SetTarget(entityId, attack). S18: attacks start on mouse DOWN,
-- every click on an enemy resends SetTarget (the server may have dropped it), and any manual movement
-- (WASD / joystick) stops both the approach and the server auto-attack: the target stays selected but is not
-- attacked until it is clicked again or a skill is used on it, so the player can run away. For 1.5 s after
-- manual movement there is no auto retarget and no turning towards the target.
-- S134d Auto Hunt: while the server picks the targets (SetServerDriven) the client shows its target
-- (ShowServerTarget) and sends nothing by itself (no retarget, no fight back, no clear on death); a click, Tab, a skill
-- or the mobile attack button is the player taking over (the `manual` callback stops the hunt first).
-- Review 2026-11-10: another player is an enemy (hover, engage on click, IsEnemy for tapped skills) only when
-- PvpService.CanAttack would let us hit them (Logic/PvpRules.hostile): party members and guild members under the
-- guild's protection never are outside our own duel (DuelId) or arena match, whatever PvP flag or zone they show. A
-- click or tap straight on such a teammate (or a fighter of our side in a match) selects them without attacking, even
-- with an enemy drawn right next to them (the tank in front of the boss), and the hover outline shows that pick.
-- Owner 2026-12-07 ("un-clicking the run to a monster does not work; it blocks on trees"): every end of the run (a click
-- on the ground, Esc, Q, movement, the HUD pill's ×) cancels the last MoveTo too (`Halt`: also once the movement keys
-- are released, so the character never walks on to the old spot), and a click on the ground tells the guide's walk
-- (`OnGroundClick`). While the run goes on, NavTarget.Approach names the enemy for the HUD pill (Hud/WalkPill). When
-- something collides between the character and the enemy (Util/PathAgent.clear) the run follows a path round it, and a
-- stalled run gets out of it (Logic/WalkStall: jump, new path, step aside, new path, give up with a short note).
-- walka-A (audits walka-cel and walka-autoatak, SPOJNE pkt 1-3; owner 2026-12-15):
--   * the target's outline is bright and shows through trees and rocks (AlwaysOnTop, a faint fill), never red; the
--     ground ring is TargetRingController's (solid and pulsing while `Engaged`, dashed while only selected);
--   * Tab / Shift+Tab walk one list (Logic/TargetCycle: those hitting us first, then the nearest; only visible enemies,
--     players only where we may fight them); `CycleTarget` is the same for the phone's "Target" button. Roblox's player
--     list is switched off, so Tab no longer folds it;
--   * auto picks (Tab, auto target after a kill, fighting back, a tapped skill's nearest enemy) take only enemies in
--     line of sight (one raycast per candidate, remembered VISIBLE_CACHE s); a click picks anything as before;
--   * the attack comes back by itself RESUME_DELAY s after the player stops moving, on the same living target in reach;
--     "Attack target" (attack_target) attacks the selected enemy; a click on the ground while fighting keeps the target
--     (only Q / Esc clear it); a melee character fights back a monster hitting it from afar by walking up to it;
--   * F1 selects yourself, F2-F5 the party members (healers).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Combat = require(ReplicatedStorage.Shared.Data.Combat)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GroundWalk = require(ReplicatedStorage.Shared.Logic.GroundWalk)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local LevelLock = require(ReplicatedStorage.Shared.Logic.LevelLock)
local MonsterBox = require(script.Parent.Parent.Util.MonsterBox)
local NavPath = require(ReplicatedStorage.Shared.Logic.NavPath)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local PathAgent = require(script.Parent.Parent.Util.PathAgent)
local Net = require(ReplicatedStorage.Shared.Net)
local PartyState = require(ReplicatedStorage.Shared.Logic.PartyState)
local PvpRules = require(ReplicatedStorage.Shared.Logic.PvpRules)
local State = require(script.Parent.Parent.UI.State)
local TargetCycle = require(ReplicatedStorage.Shared.Logic.TargetCycle)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local WalkStall = require(ReplicatedStorage.Shared.Logic.WalkStall)

local TargetController = {
	Name = "TargetController",
	Deps = { "WindowManager" },
}

local scope = Fusion.scoped(Fusion)
-- Currently selected model (monster or player character), observable by the UI.
TargetController.Target = scope:Value(nil :: Model?)
-- Enemy under the mouse cursor (PC only), observable by the UI.
TargetController.Hover = scope:Value(nil :: Model?)
-- walka-A: whether the character attacks the target (the server auto-attacks it), observable by the ring and the HUD.
TargetController.Engaged = scope:Value(false)

local PICK_RADIUS = 70 -- pixels around the cursor that still count as clicking an enemy
local PICK_MARGIN = 30
local TAB_RANGE = 60
local FRIEND_PENALTY = 1000 -- Tab: a player we cannot fight comes after every enemy in range
local TARGET_LOST = 250 -- studs: a target this far is dropped, as the server does (a teleport, another map)
local RETARGET_RANGE = 35 -- studs: auto target only picks monsters this close
local RETALIATE_RANGE = RETARGET_RANGE -- S134d: fight back only monsters this close
local HOLD_PICK_RANGE = 30 -- studs from the character for "hold LMB" picks
local APPROACH_INTERVAL = 0.1
local FACE_SPEED = 14 -- turn rate toward the target while standing (higher = snappier)
local MANUAL_GRACE = 1.5 -- seconds after manual movement without auto retarget / facing
local RESUME_DELAY = 0.3 -- walka-A: seconds standing still before the attack on the same target comes back
local VISIBLE_CACHE = 0.2 -- walka-A: seconds a line-of-sight answer is reused
local CYCLE_KEEP = 2 -- walka-A: seconds the Tab list keeps its order between presses
local PARTY_KEYS = { "target_party1", "target_party2", "target_party3", "target_party4" }

local player = Players.LocalPlayer
local highlight: Highlight
local hoverHighlight: Highlight
local approaching = false
local attacking = false -- the server is told to auto-attack the target
local movedAt = -math.huge -- os.clock() of the last manual movement
local holding = false
local resumeFor: Model? = nil -- walka-A: the target whose attack stopped because the player moved
local cycleList: { Model } = {} -- walka-A: the Tab order (Logic/TargetCycle)
local cycleAt = -math.huge
local visibleSeen: { [Model]: { at: number, ok: boolean } } = setmetatable({}, { __mode = "k" }) :: any
local controls: any = nil
local retaliating = false -- S134d: fighting back in place (no approach), also for the next attacker
local serverDriven = false -- S134d: Auto Hunt picks the targets on the server
local onManual: (() -> ())? = nil -- S134d: called when the player takes over during Auto Hunt
-- Owner 2026-12-07: stopping and the path round obstacles
local NAV = Config.Nav
local STALL: WalkStall.Params = { window = NAV.stallTime, gain = NAV.stallGain, recover = NAV.stallRecover }
-- Owner 2026-12-25: the engine keeps a MoveTo while the player steers and walks on to it once the input ends
local walkPending = false -- the character may still have a MoveTo to finish
local walkPoint: Vector3? = nil -- Humanoid.WalkToPoint seen last (every MoveTo changes it)
local steering = false -- the movement keys / the joystick were held on the last frame
local groundWalk = false -- owner 2026-12-29: ClickMoveController walks to a clicked spot
local groundListeners: { (screenPosition: Vector2, touch: boolean) -> () } = {}
local detour: { NavPath.Point }? = nil -- path round an obstacle to the enemy
local detourIndex = 2
local detourFor: Vector3? = nil -- the spot the detour leads to
local detourComputing = false
local detourAt = -math.huge
local detourToken = 0
local detourVersion = 0
local approachStall = WalkStall.new()
local approachMoved = 0 -- studs walked by the run (progress of a run without a detour)
local approachLast: Vector3? = nil
local approachSideUntil = -math.huge
local approachFlip = false

-- Forgets the run's detour and stall watch (a new target, a new run, the end of a run).
local function resetApproach()
	detourToken += 1
	detour = nil
	detourFor = nil
	detourComputing = false
	detourAt = -math.huge
	WalkStall.reset(approachStall)
	approachMoved = 0
	approachLast = nil
	approachSideUntil = -math.huge
	NavTarget.Approach:set(nil)
end

local function entityModel(instance: Instance?): Model?
	local node = instance
	while node and node ~= Workspace do
		if node:IsA("Model") and node:GetAttribute("EntityId") ~= nil then
			return node
		end
		node = node.Parent
	end
	return nil
end

local function isAlive(model: Model): boolean
	if model.Parent == nil or model:GetAttribute("Dead") == true then
		return false
	end
	-- Studio test 2026-12-14: only monsters carry `Dead`; a defeated player stayed the target and the killer ran after
	-- them, after a teleport even across maps
	local humanoid = if Players:GetPlayerFromCharacter(model) then model:FindFirstChildOfClass("Humanoid") else nil
	return humanoid == nil or humanoid.Health > 0
end

local function isMonster(model: Model): boolean
	return model:GetAttribute("MonsterId") ~= nil
end

-- S157 (Logic/LevelLock): the cap of a monster the local player is over (an Elite, an Elite II, a dungeon boss and its
-- helpers Config.LevelLock.gap or more levels below); nil = may fight it.
local function overCap(model: Model): number?
	local cap = model:GetAttribute("CapLevel")
	local level = State.Get({ "character", "level" })
	if type(cap) ~= "number" or type(level) ~= "number" then
		return nil
	end
	return if LevelLock.over(level, cap) then cap else nil
end

-- Whether `userId` is in our party (state branch `party`, PartyService).
local function inParty(userId: number): boolean
	local party = State.Get({ "party" })
	if type(party) ~= "table" or type(party.members) ~= "table" then
		return false
	end
	for _, member in party.members do
		if type(member) == "table" and member.id == userId then
			return true
		end
	end
	return false
end

-- Our side in an arena match we fight in and the side of the fighter named `name` (state arenaLive.match: the names
-- of each side; character names are unique). nil: we fight in no match; 0: `name` is not a fighter of it.
local function matchSides(name: any): (number?, number)
	local live = State.Get({ "arenaLive" })
	local match = if type(live) == "table" then live.match else nil
	if type(match) ~= "table" or type(match.side) ~= "number" or match.side <= 0 or type(match.names) ~= "table" then
		return nil, 0
	end
	for side, names in match.names do
		if type(side) == "number" and type(names) == "table" and table.find(names, name) ~= nil then
			return match.side, side
		end
	end
	return match.side, 0
end

-- A string attribute of a model (nil when missing or of another type).
local function numberAttribute(model: Model?, name: string): number?
	local value = if model then model:GetAttribute(name) else nil
	return if type(value) == "number" then value else nil
end

local function stringAttribute(model: Model?, name: string): string?
	local value = if model then model:GetAttribute(name) else nil
	return if type(value) == "string" then value else nil
end

-- Review 2026-11-10: another player as PvpRules.hostile reads them, from the same facts PvpService.CanAttack uses on
-- the server: the attributes the server puts on every character (PvpZone, PvpEnabled, GuildTag: guild tags are unique;
-- DuelId on both duelists while a duel runs) and our own state (party roster, guild tag and its protection setting,
-- arena match).

-- 2026-12-15 pvp_ochrona (P1): whether `other` hit us recently enough to answer whatever the level gap (PvpService
-- publishes `pvp.provokers`: UserId -> server time the provocation ends).
local function provokedBy(other: Player?): boolean
	local pvp = State.Get({ "pvp" })
	local list = if other and type(pvp) == "table" then pvp.provokers else nil
	local ends = if type(list) == "table" then list[tostring((other :: Player).UserId)] else nil
	return type(ends) == "number" and ends > Workspace:GetServerTimeNow()
end

local function seen(model: Model): PvpRules.Seen
	local other = Players:GetPlayerFromCharacter(model)
	local mine = player.Character
	local guild = State.Get({ "guild" })
	local myTag = if type(guild) == "table" then guild.tag else nil
	local settings = if type(guild) == "table" then guild.settings else nil
	local mySide, side = matchSides(model:GetAttribute("CharName"))
	return {
		zone = stringAttribute(model, "PvpZone"),
		myZone = stringAttribute(mine, "PvpZone"),
		pvpEnabled = model:GetAttribute("PvpEnabled") == true,
		myPvp = mine ~= nil and mine:GetAttribute("PvpEnabled") == true,
		sameParty = other ~= nil and inParty(other.UserId),
		sameGuild = type(myTag) == "string" and model:GetAttribute("GuildTag") == myTag,
		guildProtection = not (type(settings) == "table" and settings.guildPvpProtection == false),
		myDuel = stringAttribute(mine, "DuelId"),
		duel = stringAttribute(model, "DuelId"),
		mySide = mySide,
		side = side,
		-- 2026-12-15 pvp_ochrona (P1, P2): levels, novice shields, provocation
		level = numberAttribute(model, "Level"),
		myLevel = numberAttribute(mine, "Level"),
		novice = model:GetAttribute("Novice") == true,
		myNovice = mine ~= nil and mine:GetAttribute("Novice") == true,
		provoked = provokedBy(other),
	}
end

-- Monsters always (S22: also those going home, they can be hit and turn back); other players only when the server
-- would let us hit them (review 2026-11-10: never a party member or a protected guild member).
local function isHostile(model: Model): boolean
	if isMonster(model) then
		return true
	end
	return PvpRules.hostile(seen(model))
end

-- Owner 2026-11-10: a living model we may fight (SkillController aims a tapped skill at it).
function TargetController.IsEnemy(model: Model): boolean
	return isAlive(model) and isHostile(model)
end

local function myRoot(): BasePart?
	local character = player.Character
	return if character then character:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

local function myHumanoid(): Humanoid?
	local character = player.Character
	return if character then character:FindFirstChildOfClass("Humanoid") else nil
end

local function attackRange(): number
	local derived = State.Get({ "derived" })
	local classId = State.Get({ "character", "class" })
	local class = Classes.get(classId or "")
	local ranged = if derived and derived.weapon
		then derived.weapon.ranged
		elseif class then class.basicAttack.ranged
		else false
	return if ranged then Combat.rangedRange else Combat.meleeRange
end

local function radiusOf(model: Model): number
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then math.max(root.Size.X, root.Size.Z) / 2 else 1
end

local function flatOffset(from: Vector3, to: Vector3): Vector3
	return Vector3.new(to.X - from.X, 0, to.Z - from.Z)
end

local function autoTargetEnabled(): boolean
	return State.Get({ "account", "settings", "autoTarget" }) ~= false
end

-- S134d: during Auto Hunt every own choice of the player stops the hunt first (the server would stop it anyway).
local function manualTakeover()
	local callback = onManual
	if serverDriven and callback then
		callback()
	end
end

local function setAttacking(on: boolean)
	attacking = on
	if Fusion.peek(TargetController.Engaged) ~= on then
		TargetController.Engaged:set(on)
	end
end

-- Selects `model` (highlight), sets the attack flags and, with `send`, tells the server.
local function apply(model: Model?, engage: boolean, approach: boolean, send: boolean)
	local changed = Fusion.peek(TargetController.Target) ~= model
	if changed then
		TargetController.Target:set(model)
		highlight.Adornee = model
		highlight.Enabled = model ~= nil
		if model then
			-- walka-A: bright and neutral for every target (red on the world is a threat), greyed out over the cap
			highlight.OutlineColor = if overCap(model) then Theme.Iron.TextMuted else Theme.Brass.Bright
		end
	end
	if changed or engage then
		resumeFor = nil
	end
	local wasApproaching = approaching
	approaching = engage and approach
	setAttacking(engage)
	if approaching ~= wasApproaching or changed then
		resetApproach()
	end
	if wasApproaching and not approaching and not serverDriven then
		TargetController.Halt()
	end
	if send then
		-- Always resend: the server may have dropped the target (death, distance, a previous stop).
		Net.Send("SetTarget", if model then model:GetAttribute("EntityId") else nil, engage)
	end
end

-- `engage` (default: when the target is hostile) makes the character walk into range.
function TargetController.SetTarget(model: Model?, engage: boolean?)
	if model == player.Character then
		model = nil
	end
	if model and not isAlive(model) then
		model = nil
	end
	local shouldEngage = if model == nil then false elseif engage == nil then isHostile(model) else engage
	-- S157: a monster over the level cap is only selected (greyed out); trying to attack it says why
	local cap = if model then overCap(model) else nil
	if cap and shouldEngage then
		shouldEngage = false
		Toast.push(Text.now("combat.overLevel", { max = cap }), "info", 2)
	end
	retaliating = false
	apply(model, shouldEngage, true, true)
end

-- S134d: fight back `model` (a monster hitting us) where we stand: attack without walking into range. The server
-- attacks whenever it is in reach (melee 7 / ranged 35). walka-A (audit walka-autoatak P3): a melee character walks up
-- to it (it stood still and read "Too far from the target" every 2 s).
function TargetController.Retaliate(model: Model)
	if not isAlive(model) or not isHostile(model) or overCap(model) then
		return
	end
	apply(model, true, attackRange() < Combat.rangedRange, true)
	retaliating = true
end

-- S134d (Auto Hunt): whether the server picks the targets; `manual` runs when the player takes over. Switching it off
-- forgets the attack flags (the server has no target any more) and the shown target.
function TargetController.SetServerDriven(on: boolean, manual: (() -> ())?)
	serverDriven = on
	onManual = if on then manual else nil
	retaliating = false
	if not on then
		apply(nil, false, false, false)
	end
end

function TargetController.IsServerDriven(): boolean
	return serverDriven
end

-- S134d (Auto Hunt): shows the target the server chose (nil = none) without telling the server anything; the
-- character faces it (faceStep) while AutoGrindController walks.
function TargetController.ShowServerTarget(model: Model?)
	if not serverDriven then
		return
	end
	if model and not isAlive(model) then
		model = nil
	end
	apply(model, model ~= nil, false, false)
end

-- Resumes attacking the selected target (a skill was used on it). walka-A (audit walka-autoatak P4): during Auto Hunt a
-- skill helps the hunt and never ends it (the server keeps attacking its own target).
function TargetController.Resume()
	if serverDriven then
		return
	end
	local model = Fusion.peek(TargetController.Target)
	if model and isAlive(model) and isHostile(model) and not attacking then
		TargetController.SetTarget(model, true)
	end
end

-- True while the server auto-attacks the selected target.
function TargetController.IsAttacking(): boolean
	return attacking
end

-- Stops approaching and attacking but keeps the selection (manual movement, mobile stop).
function TargetController.Stop()
	if not attacking and not approaching then
		return
	end
	local model = Fusion.peek(TargetController.Target)
	local wasApproaching = approaching
	approaching = false
	setAttacking(false)
	retaliating = false
	resetApproach()
	if wasApproaching then
		TargetController.Halt()
	end
	Net.Send("SetTarget", if model then model:GetAttribute("EntityId") else nil, false)
end

function TargetController.Clear()
	TargetController.SetTarget(nil)
end

-- walka-A: Stop for the player's own movement; the attack on this target comes back once they stand still in reach.
local function stopForMovement()
	local model = Fusion.peek(TargetController.Target)
	local resume = attacking and model ~= nil and not serverDriven
	TargetController.Stop()
	if resume then
		resumeFor = model
	end
end

local function candidates(includePlayers: boolean): { Model }
	local list = {}
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		for _, child in monsters:GetChildren() do
			if child:IsA("Model") and child:GetAttribute("EntityId") and isAlive(child) then
				table.insert(list, child)
			end
		end
	end
	if includePlayers then
		for _, other in Players:GetPlayers() do
			local character = other.Character
			if other ~= player and character and character:GetAttribute("EntityId") and isAlive(character) then
				table.insert(list, character)
			end
		end
	end
	return list
end

-- Box of a model for the forgiving pick. S96: a rider's box would hold the mount too, so a rider is measured
-- from the root up to the top of the head (the same idea as CombatFxController.headPosition). A monster is measured by
-- its look, never its blocker column (Util/MonsterBox, owner 2026-11-10): a click in the empty air over it misses.
local function pickBox(model: Model): (CFrame, Vector3)
	local root = model:FindFirstChild("HumanoidRootPart")
	local head = model:FindFirstChild("Head")
	if model:FindFirstChild("VaelthornMount") and root and root:IsA("BasePart") and head and head:IsA("BasePart") then
		local half = math.max(head.Position.Y + head.Size.Y / 2 - root.Position.Y, 1)
		return root.CFrame, Vector3.new(root.Size.X, half * 2, root.Size.Z)
	end
	return MonsterBox.of(model)
end

-- walka-A (audit walka-cel P3): whether nothing solid stands between our eyes and the model's middle (terrain, walls,
-- rocks, trunks; characters, monsters, effects and parts that do not collide are seen through). One raycast, the answer
-- kept VISIBLE_CACHE s. Auto picks only; a click picks anything.
local sightParams = RaycastParams.new()
sightParams.FilterType = Enum.RaycastFilterType.Exclude
sightParams.RespectCanCollide = true

local function sightExclude(): { Instance }
	local exclude: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(exclude, other.Character)
		end
	end
	for _, name in
		{ "Monsters", "Vaelthorn_Effects", "Vaelthorn_CombatFx", "Vaelthorn_TownDetail", "Vaelthorn_ClientDecor" }
	do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(exclude, folder)
		end
	end
	return exclude
end

local function inSight(model: Model): boolean
	local now = os.clock()
	local seen = visibleSeen[model]
	if seen and now - seen.at < VISIBLE_CACHE then
		return seen.ok
	end
	local root = myRoot()
	if not root then
		return true
	end
	local from = root.Position + Vector3.new(0, 1.5, 0)
	local to = model:GetPivot().Position + Vector3.new(0, 1, 0)
	sightParams.FilterDescendantsInstances = sightExclude()
	local hit = Workspace:Raycast(from, to - from, sightParams)
	local ok = hit == nil or hit.Instance:IsDescendantOf(model)
	visibleSeen[model] = { at = now, ok = ok }
	return ok
end

-- Nearest living monster (players only when `includePlayers`) within `range`, preferring what the camera faces.
-- walka-A: only one in line of sight.
function TargetController.FindNearest(range: number, includePlayers: boolean, inFront: boolean): Model?
	local root = myRoot()
	local camera = Workspace.CurrentCamera
	if not root or not camera then
		return nil
	end
	local current = Fusion.peek(TargetController.Target)
	local best: Model? = nil
	local bestScore = math.huge
	for _, model in candidates(includePlayers) do
		-- S157: auto targeting never picks a monster over the level cap
		if model ~= current and (isMonster(model) or includePlayers) and not overCap(model) then
			local offset = model:GetPivot().Position - root.Position
			local distance = offset.Magnitude
			if distance <= range and distance > 0 then
				local facing = camera.CFrame.LookVector:Dot(offset.Unit)
				if not inFront or facing > 0.2 then
					local score = distance * (2 - facing)
					if not isMonster(model) and not isHostile(model) then
						score += FRIEND_PENALTY -- enemies first, also in a 3v3 with the team in front
					end
					if score < bestScore and inSight(model) then
						best = model
						bestScore = score
					end
				end
			end
		end
	end
	return best
end

-- Review 2026-11-10: the living enemy, a monster or a player we may attack, whose body's edge is nearest on the ground
-- and within `range` studs, by distance alone (a tapped Blink jumps away from it; a monster over the level cap still
-- hits us), and its body radius. The edge, not the centre: a big boss's body reaches far nearer than its centre.
function TargetController.NearestEnemy(range: number): (Model?, number)
	local root = myRoot()
	if not root then
		return nil, 0
	end
	local best: Model? = nil
	local bestRadius = 0
	local bestEdge = range
	for _, model in candidates(true) do
		if isAlive(model) and isHostile(model) then
			local radius = radiusOf(model)
			local edge = flatOffset(root.Position, model:GetPivot().Position).Magnitude - radius
			if edge <= bestEdge then
				best = model
				bestRadius = radius
				bestEdge = edge
			end
		end
	end
	return best, bestRadius
end

-- Hunter A (Logic/HunterSnare.clusterPoint): the ground offsets from our root of every living enemy (a monster within
-- the level cap, a player we may attack) within `range` studs, for a skill that aims at a group by itself.
function TargetController.EnemyOffsets(range: number): { { x: number, z: number } }
	local root = myRoot()
	local out: { { x: number, z: number } } = {}
	if not root then
		return out
	end
	for _, model in candidates(true) do
		if isAlive(model) and isHostile(model) and not overCap(model) then
			local offset = flatOffset(root.Position, model:GetPivot().Position)
			if offset.Magnitude <= range then
				table.insert(out, { x = offset.X, z = offset.Z })
			end
		end
	end
	return out
end

-- Nearest monster that is currently fighting us (AggroUserId), for auto target after a kill. walka-A: in sight only.
local function nearestAttacker(range: number): Model?
	local root = myRoot()
	if not root then
		return nil
	end
	local best: Model? = nil
	local bestDistance = range
	for _, model in candidates(false) do
		if model:GetAttribute("AggroUserId") == player.UserId and isHostile(model) and not overCap(model) then
			local distance = (model:GetPivot().Position - root.Position).Magnitude
			if distance <= bestDistance and inSight(model) then
				best = model
				bestDistance = distance
			end
		end
	end
	return best
end

-- Whether a monster near us is after this player (it may not have hit yet).
function TargetController.IsHunted(): boolean
	local root = myRoot()
	if root then
		for _, model in candidates(false) do
			if
				model:GetAttribute("AggroUserId") == player.UserId
				and (model:GetPivot().Position - root.Position).Magnitude <= RETARGET_RANGE
			then
				return true
			end
		end
	end
	return false
end

-- walka-A (audit walka-cel P2, SPOJNE pkt 2): the shared list of targets: living enemies within TAB_RANGE in line of
-- sight (players only where we may fight them, never over the level cap), those hitting us first, then the nearest.
function TargetController.TargetList(): { Model }
	local root = myRoot()
	if not root then
		return {}
	end
	local list: { TargetCycle.Candidate } = {}
	for _, model in candidates(true) do
		if isHostile(model) and not overCap(model) then
			local distance = (model:GetPivot().Position - root.Position).Magnitude
			if distance <= TAB_RANGE and inSight(model) then
				table.insert(list, {
					ref = model,
					distance = distance,
					attacksMe = model:GetAttribute("AggroUserId") == player.UserId,
				})
			end
		end
	end
	return TargetCycle.order(list)
end

-- walka-A: Tab (Shift+Tab with `backward`) and the phone's "Target" button: the next enemy on the shared list. While the
-- player keeps pressing (within CYCLE_KEEP s) the order stays, so every enemy comes round; then the list is built
-- anew. Selects it (and attacks, as a click does); returns it (nil: nobody in sight).
function TargetController.CycleTarget(backward: boolean?): Model?
	local fresh = TargetController.TargetList()
	local now = os.clock()
	cycleList = if now - cycleAt <= CYCLE_KEEP then TargetCycle.keep(cycleList, fresh) else fresh
	cycleAt = now
	local found = TargetCycle.step(cycleList, Fusion.peek(TargetController.Target), backward)
	if found then
		manualTakeover()
		TargetController.SetTarget(found)
	end
	return found
end

-- walka-A (audit walka-cel P8): F1 = yourself, F2-F5 = the party members in the party window's order (not you).
function TargetController.SelectPartyMember(index: number)
	if index <= 0 then
		local character = player.Character
		if character then
			-- SetTarget never selects yourself: a healer's "me" is a plain selection (the server keeps no target)
			manualTakeover()
			retaliating = false
			apply(character, false, false, true)
		end
		return
	end
	-- HUD R02 merge: the n-th other member in the order of the party frames' rows (Logic/PartyState.nth)
	local member = PartyState.nth(State.Get({ "party" }), player.UserId, index)
	if type(member) == "table" then
		local other = Players:GetPlayerByUserId(member.id)
		local character = other and other.Character
		if character and isAlive(character) then
			manualTakeover()
			TargetController.SetTarget(character, false)
		end
	end
end

-- walka-A (audit walka-autoatak P1): "Attack target": attack the selected living enemy, else the next on the list.
function TargetController.AttackTarget()
	manualTakeover()
	local current = Fusion.peek(TargetController.Target)
	if current and isAlive(current) and isHostile(current) then
		TargetController.SetTarget(current, true)
	else
		TargetController.CycleTarget(false)
	end
end

-- The living model the ray through a viewport position (GetMouseLocation coordinates, top bar included) hits first.
local function rayModel(screenPosition: Vector2): Model?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	local ray = camera:ViewportPointToRay(screenPosition.X, screenPosition.Y)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local exclude: { Instance } = {}
	if player.Character then
		table.insert(exclude, player.Character)
	end
	for _, name in { "Vaelthorn_Effects", "Vaelthorn_CombatFx", "Vaelthorn_TownDetail", "Vaelthorn_ClientDecor" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(exclude, folder)
		end
	end
	params.FilterDescendantsInstances = exclude
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * 500, params)
	local model = entityModel(hit and hit.Instance)
	return if model and isAlive(model) then model else nil
end

-- Forgiving pick: placeholder models are thin, so accept a click near the drawn model. Bigger (and closer) models get a
-- bigger click area: half their on-screen height on top of PICK_RADIUS. The model (an enemy with `hostileOnly`) drawn
-- closest to the viewport position.
local function drawnNear(screenPosition: Vector2, hostileOnly: boolean): Model?
	local camera = Workspace.CurrentCamera
	if not camera then
		return nil
	end
	local best: Model? = nil
	local bestDistance = math.huge
	local eye, look = camera.CFrame.Position, camera.CFrame.LookVector
	for _, candidate in candidates(true) do
		-- 2026-12-24 (lagi): nothing far or behind the camera is worked out (PICK_MARGIN: the largest body's half)
		local ahead = (candidate:GetPivot().Position - eye):Dot(look)
		if ahead < -PICK_MARGIN or ahead > 200 + PICK_MARGIN then
			continue
		end
		if not hostileOnly or isHostile(candidate) then
			local cframe, size = pickBox(candidate)
			local centre = camera:WorldToViewportPoint(cframe.Position)
			if centre.Z > 0 and centre.Z < 200 then
				local top = camera:WorldToViewportPoint(cframe.Position + Vector3.new(0, size.Y / 2, 0))
				local reach = PICK_RADIUS + math.min(math.abs(centre.Y - top.Y), 150)
				local distance = (Vector2.new(centre.X, centre.Y) - screenPosition).Magnitude
				if distance <= reach and distance - reach < bestDistance then
					best = candidate
					bestDistance = distance - reach
				end
			end
		end
	end
	return best
end

-- Enemy at a viewport position (GetMouseLocation coordinates, top bar included; holding LMB picks the next one): the
-- ray hit first, then the enemy drawn closest to the point.
local function enemyAt(screenPosition: Vector2): Model?
	local model = rayModel(screenPosition)
	if model and isHostile(model) then
		return model
	end
	return drawnNear(screenPosition, true)
end

-- Review 2026-11-10: a player we fight beside (Logic/PvpRules.teammate: party, protected guild, our side of an arena
-- match). They are no enemies, so S16's enemies-first pick passed them over and took the boss they stand in front of.
local function teammate(model: Model): boolean
	return not isMonster(model) and Players:GetPlayerFromCharacter(model) ~= nil and PvpRules.teammate(seen(model))
end

-- What a click or a tap at a viewport position selects: what the ray hits when it is an enemy or a teammate (a healer
-- clicks the tank on purpose, right in front of the boss), else the enemy drawn nearest the point (S16: enemies win over
-- other players under the cursor and near misses), else, with `anyone`, whatever living model the ray hits or is drawn
-- nearest. The hover outline shows the same without that last step.
local function pickAt(screenPosition: Vector2, anyone: boolean): Model?
	local hit = rayModel(screenPosition)
	if hit and (isHostile(hit) or teammate(hit)) then
		return hit
	end
	local enemy = drawnNear(screenPosition, true)
	if enemy or not anyone then
		return enemy
	end
	return hit or drawnNear(screenPosition, false)
end

-- Mobile attack button: a second tap while attacking stops; otherwise attack the current target or pick
-- the nearest monster (fighting us first).
function TargetController.AttackNearest()
	manualTakeover()
	local current = Fusion.peek(TargetController.Target)
	if attacking and current then
		TargetController.Stop()
		return
	end
	if current and isAlive(current) and isHostile(current) then
		TargetController.SetTarget(current, true)
		return
	end
	local found = nearestAttacker(RETARGET_RANGE) or TargetController.FindNearest(TAB_RANGE, false, false)
	if found then
		TargetController.SetTarget(found, true)
	else
		Toast.push(Text.now("combat.noTarget"), "info", 2)
	end
end

-- Enemies win over other players under the cursor, except a teammate hit straight on (pickAt); a click on empty ground
-- clears the target.
local function click(screenPosition: Vector2, touch: boolean?)
	local model = pickAt(screenPosition, true)
	if model then
		manualTakeover()
		TargetController.SetTarget(model)
		return
	end
	-- Owner 2026-12-07: the ground ends the guide's walk and the run to the target (apply halts it)
	for _, listener in groundListeners do
		task.spawn(listener, screenPosition, touch == true)
	end
	-- walka-A (audit walka-autoatak P2): while fighting, the ground only moves the character; the target and the attack
	-- stay (Q / Esc clear it). Outside a fight the click clears it as before.
	local current = Fusion.peek(TargetController.Target)
	if current then
		local fighting = isAlive(current)
			and isHostile(current)
			and (attacking or current:GetAttribute("AggroUserId") == player.UserId)
		if fighting and not serverDriven then
			if approaching then
				approaching = false
				resetApproach() -- the walk there is ClickMoveController's now
			end
		else
			TargetController.Clear()
		end
	end
end

-- Owner 2026-12-13 ("jak klikam zakladki chatu to postac mi chodzi"): a click on ANY interface never reaches the
-- world (no walk, no attack, no target cleared). Checked on every click, whether or not Roblox marked it processed:
--   * Roblox's own chat (TextChatService window, channel tabs, input bar) lives in CoreGui, which
--     GetGuiObjectsAtPosition does not see, so its rectangles come from the chat configurations (both inset spaces
--     tried, plus a margin), as does the top bar and the open Roblox menu;
--   * in PlayerGui every shown object counts that draws something there (a background, an image, a text) or takes
--     input (a button, a text box, a scroll list, an Active frame), unless it covers most of the screen (full-screen
--     HUD layers and fades);
--   * an object counts only when its ScreenGui is enabled and every ancestor is visible.
local CHAT_MARGIN = 6
local FULLSCREEN = 0.8 -- an object wider AND taller than this share of the screen is a layer, not a window

local function inRect(point: Vector2, position: Vector2, size: Vector2, margin: number): boolean
	return point.X >= position.X - margin
		and point.Y >= position.Y - margin
		and point.X <= position.X + size.X + margin
		and point.Y <= position.Y + size.Y + margin
end

-- True when the point (GetMouseLocation coordinates) is over Roblox's chat, its top bar or its menu.
local function overCoreGui(screenPosition: Vector2): boolean
	if GuiService.MenuIsOpen then
		return true
	end
	local inset = GuiService:GetGuiInset()
	if inset.Y > 0 and screenPosition.Y < inset.Y then
		return true
	end
	local configs = {
		TextChatService:FindFirstChildOfClass("ChatWindowConfiguration"),
		TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration"),
		TextChatService:FindFirstChildOfClass("ChannelTabsConfiguration"),
	}
	for _, config in configs do
		-- each in its own pcall: an engine without AbsolutePosition on one of them must not skip the others
		local ok, hit = pcall(function(): boolean
			local c = config :: any
			if not c or c.Enabled == false then
				return false
			end
			local position = c.AbsolutePosition :: Vector2
			local size = c.AbsoluteSize :: Vector2
			if size.X <= 0 or size.Y <= 0 then
				return false
			end
			return inRect(screenPosition, position, size, CHAT_MARGIN)
				or inRect(screenPosition - inset, position, size, CHAT_MARGIN)
		end)
		if ok and hit then
			return true
		end
	end
	return false
end

-- Shown on screen: visible itself, every GuiObject ancestor visible, inside an enabled LayerCollector.
local function shown(object: GuiObject): boolean
	local node: Instance? = object
	while node do
		if node:IsA("GuiObject") then
			if not node.Visible then
				return false
			end
		elseif node:IsA("LayerCollector") then
			return node.Enabled
		end
		node = node.Parent
	end
	return false
end

-- Draws something or takes input at its place.
local function solid(object: GuiObject): boolean
	if object:IsA("GuiButton") or object:IsA("TextBox") or object:IsA("ScrollingFrame") then
		return true
	end
	if object.Active then
		return true
	end
	if object.BackgroundTransparency < 0.95 then
		return true
	end
	if object:IsA("ViewportFrame") or object:IsA("VideoFrame") then
		return true
	end
	if object:IsA("ImageLabel") and object.Image ~= "" and object.ImageTransparency < 0.95 then
		return true
	end
	if object:IsA("TextLabel") and object.Text ~= "" and object.TextTransparency < 0.95 then
		return true
	end
	return false
end

-- True when any interface is under the screen point (GetMouseLocation coordinates).
local function overInterface(screenPosition: Vector2): boolean
	if overCoreGui(screenPosition) then
		return true
	end
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return false
	end
	local camera = Workspace.CurrentCamera
	local screen = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	local point = screenPosition - GuiService:GetGuiInset()
	for _, object in playerGui:GetGuiObjectsAtPosition(point.X, point.Y) do
		if not shown(object) or not solid(object) then
			continue
		end
		local size = object.AbsoluteSize
		if size.X >= screen.X * FULLSCREEN and size.Y >= screen.Y * FULLSCREEN and not object:IsA("GuiButton") then
			continue -- a full-screen HUD layer
		end
		return true
	end
	return false
end

local function moveInput(): Vector3
	if controls == nil then
		-- not there yet on a slow start: asked again on the next call (a miss kept for good left every walk unstoppable)
		local scripts = player:FindFirstChild("PlayerScripts")
		local playerModule = scripts and scripts:FindFirstChild("PlayerModule")
		if playerModule then
			local ok, module = pcall(function()
				return (require :: any)(playerModule):GetControls()
			end)
			controls = if ok and module then module else nil
		end
	end
	if controls then
		local ok, vector = pcall(function()
			return controls:GetMoveVector()
		end)
		if ok and typeof(vector) == "Vector3" then
			return vector
		end
	end
	return Vector3.zero
end

-- Movement input of the player (WASD / joystick), also read by the guide's walk (S25).
function TargetController.MoveInput(): Vector3
	return moveInput()
end

-- Owner 2026-12-07: cancels the character's MoveTo (the end of the guide's walk or of the run to a target). While the
-- movement keys are held it is cancelled again on their release (steerStep), so the character does not walk on.
function TargetController.Halt()
	local humanoid = myHumanoid()
	local root = myRoot()
	if humanoid and root then
		humanoid:MoveTo(root.Position)
	end
	walkPending = true
end

-- Owner 2026-12-25 ("postac jak sie zatrzyma zacznie isc do miejsca gdzie sie kliknelo"): every release of the keys or
-- the joystick cancels a MoveTo that is still unfinished, whoever gave it. The old one-time cancel was used up by a
-- one-frame gap between two keys (A to D) and missed the walks that ended without Halt. Runs every frame.
local function steerStep(moving: boolean)
	local humanoid = myHumanoid()
	local root = myRoot()
	if not humanoid or not root then
		steering = false
		walkPending = false
		return
	end
	local released = steering and not moving
	steering = moving
	if humanoid.WalkToPoint ~= walkPoint then
		walkPoint = humanoid.WalkToPoint
		walkPending = true
	elseif not moving and not released then
		walkPending = humanoid.MoveDirection.Magnitude > 0.01 -- walking without input; standing still = it is done
	end
	if released and walkPending then
		humanoid:MoveTo(root.Position)
	end
end

-- Whether the character runs to the selected enemy now.
function TargetController.IsApproaching(): boolean
	return approaching
end

-- Owner 2026-12-29: while the character walks to a clicked spot no enemy is picked by itself (Logic/GroundWalk).
function TargetController.SetGroundWalk(on: boolean)
	groundWalk = on
end

-- Owner 2026-12-07: `listener` runs on every click or tap on the ground (no enemy picked there), with the viewport
-- point (GetMouseLocation coordinates) and whether it was a tap. Owner 2026-12-09: ClickMoveController walks there.
function TargetController.OnGroundClick(listener: (screenPosition: Vector2, touch: boolean) -> ())
	table.insert(groundListeners, listener)
end

-- Next target after the current one died: a monster fighting us, or (holding LMB) the one near the cursor.
-- S134d: after a fight back the next attacker is fought back in place too; during Auto Hunt the server picks.
local function retarget()
	if groundWalk and not serverDriven then
		TargetController.Clear() -- the walk goes on; who still attacks is fought back at its end
		return
	end
	if serverDriven then
		apply(nil, false, false, false)
		return
	end
	if holding and not Fusion.peek(Device.Touch) then
		local mouse = UserInputService:GetMouseLocation()
		local found = enemyAt(mouse)
		local root = myRoot()
		if found and root and (found:GetPivot().Position - root.Position).Magnitude <= HOLD_PICK_RANGE + 20 then
			TargetController.SetTarget(found, true)
			return
		end
		found = TargetController.FindNearest(HOLD_PICK_RANGE, false, true)
		if found then
			TargetController.SetTarget(found, true)
			return
		end
	end
	if autoTargetEnabled() and attacking and os.clock() - movedAt > MANUAL_GRACE then
		local found = nearestAttacker(if retaliating then RETALIATE_RANGE else RETARGET_RANGE)
		if found then
			if retaliating then
				TargetController.Retaliate(found)
			else
				TargetController.SetTarget(found, true)
			end
			return
		end
	end
	TargetController.Clear()
end

-- S134d: fight back while standing. With "Auto target" on, alive, playing, not attacking, not moving (and not for
-- MANUAL_GRACE after moving), outside Auto Hunt: the nearest monster hitting us within RETALIATE_RANGE is fought back
-- in place, whatever was selected (nothing, a dead or friendly target, or one stopped by moving away).
local function retaliateStep()
	if serverDriven or attacking or holding or not autoTargetEnabled() then
		return
	end
	if State.Get({ "session", "phase" }) ~= "playing" or State.Get({ "death" }) ~= nil then
		return
	end
	local humanoid = myHumanoid()
	if not humanoid or humanoid.Health <= 0 then
		return
	end
	if os.clock() - movedAt <= MANUAL_GRACE or not GroundWalk.mayPick(groundWalk, moveInput().Magnitude > 0.1) then
		return
	end
	local found = nearestAttacker(RETALIATE_RANGE)
	if found then
		TargetController.Retaliate(found)
	end
end

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

-- Owner 2026-12-07: a path round what stands between the character and `to` (at most once every
-- Config.Nav.approachRepath seconds unless `now`); the run walks straight on meanwhile.
local function requestDetour(from: Vector3, to: Vector3, force: boolean?)
	if detourComputing or (not force and os.clock() - detourAt < NAV.approachRepath) then
		return
	end
	detourComputing = true
	detourAt = os.clock()
	detourToken += 1
	local mine = detourToken
	task.spawn(function()
		local found = PathAgent.compute(from, to)
		if mine ~= detourToken then
			return
		end
		detourComputing = false
		detourFor = to
		detour = found
		detourIndex = 2
		detourVersion += 1
	end)
end

-- What the run to the target is called on the HUD pill.
local function targetName(model: Model): string
	local key = model:GetAttribute("NameKey")
	if type(key) == "string" then
		return Text.now(key)
	end
	local name = model:GetAttribute("CharName")
	return if type(name) == "string" then name else model.Name
end

local function approachStep()
	local target = Fusion.peek(TargetController.Target)
	if not target then
		return
	end
	if not isAlive(target) then
		retarget()
		return
	end
	local root = myRoot()
	if root and (target:GetPivot().Position - root.Position).Magnitude > TARGET_LOST then
		TargetController.Clear()
		return
	end
	-- a duel or a match ended, or a safe zone: the attack must not go on by itself once PvP is on again
	if attacking and not serverDriven and not isHostile(target) then
		TargetController.Stop()
		return
	end
	if not approaching then
		return
	end
	local humanoid = myHumanoid()
	if not root or not humanoid or humanoid.Health <= 0 then
		return
	end
	local targetPosition = target:GetPivot().Position
	local offset = flatOffset(root.Position, targetPosition)
	local reach = attackRange() + radiusOf(target) - 1
	if offset.Magnitude <= reach then
		NavTarget.Approach:set(nil)
		WalkStall.reset(approachStall)
		approachLast = nil
		detour = nil
		if humanoid.MoveDirection.Magnitude > 0.1 then
			humanoid:MoveTo(root.Position)
		end
		return
	end
	NavTarget.Approach:set(targetName(target))
	local now = os.clock()
	if approachLast then
		approachMoved += flat(root.Position, approachLast)
	end
	approachLast = root.Position
	if now < approachSideUntil then
		return -- stepping aside (stuck); a new path follows
	end
	-- Walk to a point just inside the reach, so a moving target is followed every step.
	local goal = targetPosition - offset.Unit * math.max(1, reach - 1.5)
	local path = detour
	if path and detourFor and flat(detourFor, goal) > NAV.approachMoved then
		path = nil -- the target moved away from the detour's end
		detour = nil
	end
	if not path and not PathAgent.clear(root.Position, targetPosition, target) then
		requestDetour(root.Position, goal)
	end
	local moveTo = goal
	if path then
		while detourIndex < #path do
			local here = path[detourIndex]
			local nextPoint = path[detourIndex + 1]
			local wp = Vector3.new(here.x, here.y, here.z)
			local np = Vector3.new(nextPoint.x, nextPoint.y, nextPoint.z)
			local along = Vector3.new(np.X - wp.X, 0, np.Z - wp.Z)
			local beyond = along.Magnitude > 0.1
				and (root.Position - wp):Dot(along) > 0
				and flat(root.Position, np) < along.Magnitude
			if flat(root.Position, wp) < NAV.waypointReach or beyond then
				detourIndex += 1
			else
				break
			end
		end
		local point = path[detourIndex]
		local at = Vector3.new(point.x, point.y, point.z)
		if detourIndex >= #path and flat(root.Position, at) < NAV.waypointReach then
			detour = nil -- walked it; straight on from here
		else
			moveTo = at
			if point.jump and flat(root.Position, at) < 6 then
				humanoid.Jump = true
			end
		end
	end
	humanoid:MoveTo(moveTo)
	-- the stall watch: a detour's waypoint, else the studs walked (the target may move)
	local action = if detour
		then WalkStall.step(
			approachStall,
			now,
			detourVersion * 10000 + detourIndex,
			flat(root.Position, moveTo),
			offset.Magnitude,
			STALL
		)
		else WalkStall.step(approachStall, now, "direct", -approachMoved, offset.Magnitude, STALL)
	if action == "jump" then
		humanoid.Jump = true
	elseif action == "repath" then
		detourComputing = false
		requestDetour(root.Position, goal, true)
	elseif action == "sidestep" then
		approachFlip = not approachFlip
		local aside = PathAgent.sidestep(root.Position, moveTo, approachFlip)
		if aside then
			approachSideUntil = now + NAV.sidestepTime
			humanoid:MoveTo(aside)
			detour = nil
			task.delay(NAV.sidestepTime, function()
				local r = myRoot()
				if approaching and r then
					detourComputing = false
					requestDetour(r.Position, goal, true)
				end
			end)
		else
			humanoid.Jump = true
			detourComputing = false
			requestDetour(root.Position, goal, true)
		end
	elseif action == "giveup" then
		TargetController.Stop()
		Toast.push(Text.now("nav.stuck"), "warning", 3)
	end
end

-- While standing next to a hostile target, turn the character to face it (attacks read much better).
local function faceStep(dt: number)
	local target = Fusion.peek(TargetController.Target)
	local root = myRoot()
	local humanoid = myHumanoid()
	if not target or not root or not humanoid or humanoid.Health <= 0 or not isAlive(target) then
		return
	end
	if not isHostile(target) or humanoid.MoveDirection.Magnitude > 0.1 or humanoid.Sit then
		return
	end
	if not attacking or os.clock() - movedAt < RESUME_DELAY then
		return
	end
	if UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
		return -- shift lock / first person: the camera already decides where we look
	end
	local offset = flatOffset(root.Position, target:GetPivot().Position)
	if offset.Magnitude < 0.5 or offset.Magnitude > attackRange() + radiusOf(target) + Combat.rangeTolerance then
		return
	end
	local goal = CFrame.lookAt(root.Position, root.Position + offset)
	local alpha = math.clamp(dt * FACE_SPEED, 0, 1)
	root.CFrame = root.CFrame:Lerp(goal, alpha)
end

-- 2026-12-25 (lagi): with the mouse and the camera at rest the pick is worked out HOVER_REST s apart (a monster may still
-- walk under the cursor), not twenty times a second.
local HOVER_REST = 0.2
local hoverMouse: Vector2? = nil
local hoverCamera: CFrame? = nil
local hoverAt = 0

local function hoverStep()
	if Fusion.peek(Device.Touch) or UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
		if Fusion.peek(TargetController.Hover) then
			TargetController.Hover:set(nil)
			hoverHighlight.Enabled = false
		end
		return
	end
	local mouse = UserInputService:GetMouseLocation()
	local camera = Workspace.CurrentCamera
	local view = if camera then camera.CFrame else nil
	local now = os.clock()
	if mouse == hoverMouse and view == hoverCamera and now - hoverAt < HOVER_REST then
		return
	end
	hoverMouse, hoverCamera, hoverAt = mouse, view, now
	-- what a click here selects (a teammate hit straight on too), short of its fallback to any living model
	local model = pickAt(mouse, false)
	if model == Fusion.peek(TargetController.Target) then
		model = nil
	end
	if model ~= Fusion.peek(TargetController.Hover) then
		TargetController.Hover:set(model)
		hoverHighlight.Adornee = model
		hoverHighlight.Enabled = model ~= nil
	end
end

function TargetController.Init(registry)
	local playerGui = player:WaitForChild("PlayerGui")
	highlight = Instance.new("Highlight")
	highlight.Name = "Vaelthorn_TargetHighlight"
	-- walka-A: seen through trees and rocks, a faint light fill
	highlight.FillColor = Color3.new(1, 1, 1)
	highlight.FillTransparency = 0.9
	highlight.OutlineTransparency = 0
	highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
	highlight.Enabled = false
	highlight.Parent = playerGui

	hoverHighlight = Instance.new("Highlight")
	hoverHighlight.Name = "Vaelthorn_HoverHighlight"
	hoverHighlight.FillTransparency = 0.85
	hoverHighlight.FillColor = Color3.new(1, 1, 1)
	hoverHighlight.OutlineColor = Theme.Brass.Bright
	hoverHighlight.OutlineTransparency = 0.45
	hoverHighlight.DepthMode = Enum.HighlightDepthMode.Occluded
	hoverHighlight.Enabled = false
	hoverHighlight.Parent = playerGui

	registry.Get("WindowManager").AddEscapeHandler(function(): boolean
		if Fusion.peek(TargetController.Target) then
			TargetController.Clear()
			return true
		end
		return false
	end)
end

function TargetController.Start()
	-- walka-A (audit walka-cel P2, owner's answer 2): Tab is the targeting key, so Roblox's player list (which folds on
	-- Tab) is off; friends, party and guild have their own windows. Retried: the core GUI may not be ready yet.
	task.spawn(function()
		for _ = 1, 10 do
			if pcall(StarterGui.SetCoreGuiEnabled, StarterGui, Enum.CoreGuiType.PlayerList, false) then
				return
			end
			task.wait(1)
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			-- `processed` is also set by full-screen HUD layers, so it is not the test: any window, button,
			-- label or Roblox chat under the cursor blocks the click (overInterface), processed or not.
			local mouse = UserInputService:GetMouseLocation()
			if overInterface(mouse) then
				return
			end
			holding = true
			if UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
				-- Shift lock: the crosshair is the screen centre, attack what it points at.
				local camera = Workspace.CurrentCamera
				if camera then
					click(camera.ViewportSize / 2)
				end
			else
				click(mouse)
			end
			return
		end
		if input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end
		-- Studio test 2026-12-14: Roblox's player list folded on Tab and marked every Tab as processed, so the key never
		-- reached the targeting; Tab counts unless the player is typing. The list is off since audit R01 (UIController);
		-- the guard stays for a core GUI that might still take the key.
		local tab = input.KeyCode == Enum.KeyCode.Tab and UserInputService:GetFocusedTextBox() == nil
		if processed and not tab then
			return
		end
		if Keybinds.is(input.KeyCode, "target_next") then
			TargetController.CycleTarget(Keybinds.shiftHeld())
		elseif Keybinds.is(input.KeyCode, "target_clear") then
			TargetController.Clear()
		elseif Keybinds.is(input.KeyCode, "attack_target") then
			TargetController.AttackTarget()
		elseif Keybinds.is(input.KeyCode, "target_self") then
			TargetController.SelectPartyMember(0)
		else
			for i, action in PARTY_KEYS do
				if Keybinds.is(input.KeyCode, action) then
					TargetController.SelectPartyMember(i)
					break
				end
			end
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			holding = false
		end
	end)
	UserInputService.TouchTap:Connect(function(positions: { Vector2 }, processed: boolean)
		if not processed and positions[1] then
			-- Touch positions exclude the top bar inset; rays and WorldToViewportPoint include it.
			local inset = GuiService:GetGuiInset()
			click(positions[1] + inset, true)
		end
	end)

	Net.On("AttackRejected", function(reason: any)
		-- walka-A: "too far" is the target frame's orange distance now, not a toast every 2 s
		if type(reason) == "string" and reason ~= "combat.reject.tooFar" then
			Toast.push(Text.now(reason), "info", 2)
		end
	end)

	-- Leaving the world or dying clears the target.
	State.Changed:Connect(function()
		if State.Get({ "session", "phase" }) ~= "playing" or State.Get({ "death" }) ~= nil then
			if serverDriven then
				apply(nil, false, false, false) -- S134d: the server ends Auto Hunt itself
			elseif Fusion.peek(TargetController.Target) then
				TargetController.Clear()
			end
		end
	end)

	local elapsed = 0
	local hoverElapsed = 0
	RunService.RenderStepped:Connect(function(dt)
		-- Manual movement takes over: stop walking to the target and stop the server auto-attack.
		local moving = moveInput().Magnitude > 0.1
		steerStep(moving)
		if moving then
			movedAt = os.clock()
			if approaching or attacking then
				stopForMovement() -- halts the run (TargetController.Halt)
			end
		elseif resumeFor and os.clock() - movedAt >= RESUME_DELAY then
			-- walka-A: standing still again: the attack on the same living target comes back by itself once it is in
			-- reach (it waits while the target is out of reach; a new target, its death or an attack forget it)
			local model = resumeFor :: Model
			local root = myRoot()
			if
				model ~= Fusion.peek(TargetController.Target)
				or attacking
				or serverDriven
				or not isAlive(model)
				or not isHostile(model)
				or overCap(model)
			then
				resumeFor = nil
			elseif
				root
				and flatOffset(root.Position, model:GetPivot().Position).Magnitude
					<= attackRange() + radiusOf(model) + Combat.rangeTolerance
			then
				apply(model, true, false, true)
			end
		end
		local ok = pcall(faceStep, dt)
		if not ok then
			approaching = false
		end
		hoverElapsed += dt
		if hoverElapsed >= 0.05 then
			hoverElapsed = 0
			pcall(hoverStep)
		end
		elapsed += dt
		if elapsed >= APPROACH_INTERVAL then
			elapsed = 0
			if not pcall(approachStep) then
				approaching = false
			end
			pcall(retaliateStep) -- S134d
		end
	end)
end

return TargetController
