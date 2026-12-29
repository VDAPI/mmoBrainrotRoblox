--!strict
-- In-game HUD skeleton (DESIGN §23): portrait with name/level and HP/Mana/Energy bars (top left), menu
-- buttons and map name (top right), skill + potion slots and the EXP bar (bottom).
-- Also hosts the zone banner, PvP toggle and death screen (sub-modules of this folder).
-- UI plan phase 1 (owner 2026-10-31, "too much information and too many options on one screen"): the menu is one row
-- of six buttons (Logic/HudMenu.BAR; the other windows are tiles of the game menu), the login reward and the season
-- pass show only while a reward waits, the achievements button and the emote slot left the HUD (N, T and the menu's
-- tiles open them).
-- UI plan phase 2: "something waits" in one row under the minimap (Hud/WaitingRow), the buffs in one row under the
-- portrait (the blessing, the elixirs and the effects), the cloak and the auto services behind one "Auto" button
-- (Hud/AutoGroup), the dot on the portrait is the PvP switch on PC, the menu bar, the tracker and the minimap's labels
-- step out of sight under an open window (UI/HudCover) and the EXP bar shows its percentage on hover only.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"; UI plan package A): on PC and a
-- tablet the portrait, the effects row, the menu, the cast line, the action bar and the EXP bar stand at the places of
-- the zone map (Logic/HudZones through UI/HudSlots.Zones; no offsets of their own here), the column's '+N' chip
-- (Hud/StackChip) lists what the column has no room for; a phone has one grid (Logic/PhoneHud): the Auto button and
-- the blessing, elixirs and effects in one row under the portrait, the drawer opening left of its button (never over
-- the PvP toggle).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaBanner = require(script.AreaBanner)
local Elite2Banner = require(script.Elite2Banner)
local AutoGroup = require(script.AutoGroup)
local AttackButton = require(script.AttackButton)
local DeathScreen = require(script.DeathScreen)
local PremiumShop = require(script.Parent.PremiumShop)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.HudSlots)
local LowHpVignette = require(script.LowHpVignette) -- S134f
local MailButton = require(script.MailButton) -- owner 2026-10-21
local MenuBelt = require(script.MenuBelt) -- HUD R02 uklad
local Portrait = require(script.Portrait) -- HUD R02 uklad
local ExpBar = require(script.ExpBar) -- HUD R02 uklad
local EffectsRow = require(script.EffectsRow) -- HUD R02 uklad
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local PotionBar = require(script.PotionBar)
local SkillBar = require(script.SkillBar)
local SprintButton = require(script.SprintButton)
local LureTouchButton = require(script.LureTouchButton)
local MountButton = require(script.MountButton)
local NavBar = require(script.NavBar)
local NavTarget = require(script.Parent.Parent.NavTarget)
local CastBar = require(script.CastBar)
local ChatDock = require(script.ChatDock)
local ChatPanel = require(script.ChatPanel) -- HUD R02 czat
local HunterMeter = require(script.HunterMeter) -- Hunter A: Focus / Momentum (P0 seed, P1 owns it)
local RewardTicker = require(script.RewardTicker) -- walka-C
local MobileSkills = require(script.MobileSkills)
local TouchControl = require(script.TouchControl)
local PoolLabel = require(script.PoolLabel)
local WalkPill = require(script.WalkPill)
local PvpToggle = require(script.PvpToggle)
local StackChip = require(script.StackChip) -- UI plan package A
local Theme = require(script.Parent.Parent.Theme)
local TargetFrame = require(script.TargetFrame)
local ZoneBanner = require(script.ZoneBanner)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type MenuEntry = MenuBelt.MenuEntry

export type Props = {
	Menu: { MenuEntry },
	OpenWindow: (id: string) -> (),
	ShowWindow: (id: string) -> (), -- S25: opens (never toggles) a window
	StopGuide: () -> (), -- S25: clears the guide target
	ToggleWalk: () -> (), -- owner 2026-12-29: stops the walk to the guide's target, or starts it again
	StopWalk: (() -> ())?, -- owner 2026-12-07: stops the automatic walk (the guide's walk, the run to an enemy)
	IsOpen: (id: string) -> Fusion.Value<boolean>,
	Target: Fusion.Value<Model?>,
	OnAttack: () -> (),
	Sprinting: Fusion.Value<boolean>,
	OnSprint: () -> (),
	-- S96: mounts (MountController): riding now, owns a mount, ride / dismount
	Riding: Fusion.UsedAs<any>,
	HasMount: Fusion.UsedAs<boolean>,
	OnMount: () -> (),
	-- S100: the login reward (LoginRewardController): today's streak status, a reward waits, open the window
	LoginStatus: Fusion.UsedAs<LoginReward.Status?>,
	LoginBadge: Fusion.UsedAs<boolean>,
	OpenLogin: () -> (),
	UsePotion: (kind: string) -> (),
	AssignPotion: (kind: string, itemId: string?) -> (),
	CastSlot: (slot: number) -> (),
	-- S28 touch aiming
	AimStart: ((slot: number) -> boolean)?,
	AimMove: ((slot: number, drag: Vector2) -> boolean)?,
	AimEnd: ((slot: number, cast: boolean) -> ())?,
	ClearSlot: (slot: number) -> (),
	SkillUsable: (skillId: string) -> (boolean, boolean, boolean),
	SkillColor: (skillId: string) -> Color3,
	SkillCost: ((skillId: string) -> (number, string?))?, -- owner 2026-10-21: the cost badge of a slot
	SelectTarget: () -> (),
	OnPlayerMenu: ((player: Player, at: Vector2) -> ())?,
	-- 2026-12-15 pvp_ochrona (P2): the confirmation dialog of taking the novice shield off (WindowManager.ShowModal)
	ShowModal: ((spec: any) -> ())?,
}

local SKILL_SLOTS = 10
local SLOT_SIZE = 56

local function actionBar(scope: Scope, props: Props): Instance
	-- W29: on a phone in landscape the skill arc (MobileSkills) holds the same slots: only the potions stay
	local onBar = PhoneLayout.Pick(scope, false, true)
	local slots: { Instance } = {
		scope:New("Frame")({
			Name = "Skills",
			LayoutOrder = 1,
			Size = UDim2.fromOffset(0, SLOT_SIZE),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Visible = onBar,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				SkillBar(scope, {
					Cast = props.CastSlot,
					Clear = props.ClearSlot,
					Usable = props.SkillUsable,
					Color = props.SkillColor,
					Cost = props.SkillCost,
					SlotSize = SLOT_SIZE,
				}) :: any,
			},
		}),
	}
	table.insert(
		slots,
		scope:New("Frame")({
			Name = "Gap",
			LayoutOrder = SKILL_SLOTS + 1,
			Size = UDim2.fromOffset(Theme.Padding.Large, SLOT_SIZE),
			BackgroundTransparency = 1,
			Visible = onBar,
		})
	)
	table.insert(
		slots,
		PotionBar(scope, {
			LayoutOrder = SKILL_SLOTS + 2,
			Use = props.UsePotion,
			Assign = props.AssignPotion,
		})
	)
	-- S96: the mount slot after the potions (PC only, once the character owns a mount)
	table.insert(
		slots,
		scope:New("Frame")({
			Name = "MountGap",
			LayoutOrder = SKILL_SLOTS + 3,
			Size = UDim2.fromOffset(Theme.Padding.Large, SLOT_SIZE),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(props.HasMount) == true and use(Device.Touch) ~= true
			end),
		})
	)
	table.insert(
		slots,
		MountButton.Slot(scope, {
			Riding = props.Riding,
			Has = props.HasMount,
			OnToggle = props.OnMount,
			LayoutOrder = SKILL_SLOTS + 4,
			SlotSize = SLOT_SIZE,
		})
	)
	-- UI plan phase 1: the S123 emote wheel slot left the bar (T and the game menu's tile open the wheel)

	local bar = scope:New("Frame")({
		Name = "ActionBar",
		AnchorPoint = PhoneLayout.Anchor(scope, "potions", Vector2.new(0.5, 1)),
		Position = PhoneLayout.Position(scope, "potions", HudSlots.point(scope, "actionBar", 0.5, 1)),
		Size = UDim2.fromOffset(0, SLOT_SIZE),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			slots :: any,
		},
	})
	-- HUD R02 pasek: move and scale, never hide; telefon: off a phone only (a phone's "actionBar" is the skill arc)
	TouchControl.bindWhile(scope, "actionBar", bar :: GuiObject, PhoneLayout.Pick(scope, false, true), { hide = false })
	ChatDock(scope, bar :: GuiObject) -- UI plan phase 1: the chat in the lower left corner on PC, clear of the bar
	return bar
end

-- UI review 2, round 3: the thumb zone's buttons in one frame: a phone's death screen puts them all away.
local function thumbZone(scope: Scope, buttons: { Instance }): Instance
	return scope:New("Frame")({
		Name = "ThumbZone",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return not (use(HudCover.Dead) and use(PhoneLayout.Compact))
		end),
		[Children] = buttons :: any,
	})
end

local function Hud(scope: Scope, props: Props): Instance
	local localPlayer = game:GetService("Players").LocalPlayer
	local myModel = scope:Value(localPlayer.Character)
	-- package A: the cast line holds the cast bar or the weapon pool's name (the bar wins)
	local cast = CastBar(scope) :: GuiObject
	local casting = scope:Value(cast.Visible)
	table.insert(
		scope,
		cast:GetPropertyChangedSignal("Visible"):Connect(function()
			casting:set(cast.Visible)
		end)
	)
	local phoneCastLine = scope:Computed(function(use): UDim2
		local place = use(PhoneLayout.Places).castBar
		return UDim2.fromOffset(place.x + place.w / 2, place.y + place.h)
	end)
	table.insert(
		scope,
		localPlayer.CharacterAdded:Connect(function(model)
			myModel:set(model)
		end)
	)
	local autoShown = scope:Value(false) -- the Auto button stands in the portrait's row (Hud/AutoGroup, Hud/Portrait)
	return scope:New("Frame")({
		Name = "Hud",
		-- the HUD's own area (UI/Scale.HudSize: the layer's part on the screen), so what stands at its right edge stays
		-- MARGIN inside the screen (Studio check 2026-10-31)
		Size = scope:Computed(function(use): UDim2
			local size: Vector2 = use(Scale.HudSize)
			return UDim2.fromOffset(size.X, size.Y)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			LowHpVignette(scope), -- S134f: under every other HUD element
			Portrait(scope, {
				ShowModal = props.ShowModal,
				OpenPet = function()
					props.OpenWindow("pet")
				end,
				AutoShown = autoShown,
			}),
			-- UI plan phase 2 (one row of effects) under the portrait (Hud/EffectsRow)
			EffectsRow(scope, { Model = myModel, AutoShown = autoShown }),
			-- UI plan phase 2: the Cloak of Luring, Auto Hunt and Auto Potions behind one "Auto" button right of the
			-- portrait (Hud/AutoGroup); package A: a phone has the same button at the start of the row under its
			-- portrait. The login reward and the season pass moved to the row under the minimap (Hud/WaitingRow).
			AutoGroup(scope, autoShown) :: any,
			cast,
			thumbZone(scope, {
				MobileSkills(scope, {
					Cast = props.CastSlot,
					Color = props.SkillColor,
					Cost = props.SkillCost,
					SelectTarget = props.SelectTarget,
					Usable = props.SkillUsable, -- HUD R02 telefon: the PC bar's state channel on the arc
					AimStart = props.AimStart,
					AimMove = props.AimMove,
					AimEnd = props.AimEnd,
				}),
				AttackButton(scope, { OnAttack = props.OnAttack }),
				SprintButton(scope, { Sprinting = props.Sprinting, OnToggle = props.OnSprint, Riding = props.Riding }),
				MountButton.Touch(scope, { Riding = props.Riding, Has = props.HasMount, OnToggle = props.OnMount }),
				LureTouchButton(scope), -- owner 2026-12-11: the Cloak of Luring, one tap
				actionBar(scope, props),
			}) :: any,
			-- the menu over the minimap, its second row, a phone's drawer and the "⋯" dropdown (Hud/MenuBelt)
			MenuBelt(scope, props),
			ChatPanel.new(scope, { OnPlayerMenu = props.OnPlayerMenu }), -- HUD R02 czat: our chat on a PC
			-- S139: the weapon pool's name over the bar for a moment after a weapon change (owner 2026-10-21: over
			-- the slots' cost plates too)
			-- package A: in the cast line with the cast bar, which wins while a cast runs
			PoolLabel(
				scope,
				PhoneLayout.Pick(scope, phoneCastLine, HudSlots.point(scope, "castLine", 0.5, 1)),
				scope:Computed(function(use): boolean
					return use(casting) or use(NavTarget.Approach) ~= nil
				end)
			),
			-- Hunter A: Focus / Momentum stacks over the cast line (draws nothing without them)
			HunterMeter(scope, {
				Model = myModel,
				Position = PhoneLayout.Pick(
					scope,
					scope:Computed(function(use): UDim2
						local place = use(PhoneLayout.Places).castBar
						return UDim2.fromOffset(place.x + place.w / 2, place.y)
					end),
					HudSlots.overCast(scope)
				),
			}),
			-- owner 2026-12-07: "Idź: <enemy> ×" while the character runs to a clicked enemy (the cast bar wins the line)
			WalkPill.new(
				scope,
				PhoneLayout.Pick(scope, phoneCastLine, HudSlots.point(scope, "castLine", 0.5, 1)),
				casting,
				function()
					if props.StopWalk then
						props.StopWalk()
					end
				end
			),
			ExpBar(scope) :: any,
			RewardTicker.new(scope), -- walka-C: the rewards of close kills in one line over the cast line
			TargetFrame(scope, { Target = props.Target, OnPlayerMenu = props.OnPlayerMenu }),
			-- package A: what the HUD column has no room for, behind '+N'
			StackChip(scope),
			-- the guide bar: over the cast line, on a phone the M zone or a line of the stack
			NavBar(scope, {
				ShowWindow = props.ShowWindow,
				StopGuide = props.StopGuide,
				ToggleWalk = props.ToggleWalk,
			}),
			ZoneBanner(scope),
			AreaBanner(scope),
			Elite2Banner(scope), -- elites audit 2026-12-15 (P7): the first contact with an Elite II
			-- owner 2026-10-21: parcels waiting, over the target button on a phone; UI plan phase 2: PC and tablet in the
			-- row under the minimap (Hud/WaitingRow)
			MailButton(scope, {
				Open = function()
					props.ShowWindow("mail")
				end,
			}),
			PvpToggle(scope, { ShowModal = props.ShowModal }),
			DeathScreen(scope, {
				-- W28: "Top up" on the death screen opens the Dragon Shop on the currency tab
				OpenShop = function()
					PremiumShop.select("currency")
					props.OpenWindow("premium")
				end,
			}),
		},
	})
end

return Hud
