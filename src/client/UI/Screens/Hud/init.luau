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
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AreaBanner = require(script.AreaBanner)
local Elite2Banner = require(script.Elite2Banner)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local AutoGroup = require(script.AutoGroup)
local AttackButton = require(script.AttackButton)
local Bar = require(script.Parent.Parent.Components.Bar)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local DeathScreen = require(script.DeathScreen)
local DrinkPop = require(script.DrinkPop) -- walka-E
local PremiumShop = require(script.Parent.PremiumShop)
local Device = require(script.Parent.Parent.Device)
local Exp = require(ReplicatedStorage.Shared.Logic.Exp)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.HudSlots)
local HudBar = require(ReplicatedStorage.Shared.Logic.HudBar)
local HudMenu = require(ReplicatedStorage.Shared.Logic.HudMenu)
local IconButton = require(script.Parent.Parent.Components.IconButton)
local Keybinds = require(script.Parent.Parent.Keybinds)
local LoginButton = require(script.LoginButton)
local HudIntro = require(script.Parent.Parent.HudIntro)
local LongPress = require(script.Parent.Parent.LongPress)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local LowHpVignette = require(script.LowHpVignette) -- S134f
local MailButton = require(script.MailButton) -- owner 2026-10-21
local PetRing = require(script.PetRing) -- owner 2026-12-15: the pet out and its PD on the portrait
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local PotionBar = require(script.PotionBar)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local PvpDot = require(script.Parent.Parent.Components.PvpDot)
local NoviceShield = require(script.Parent.Parent.NoviceShield)
local PvpState = require(script.Parent.Parent.PvpState)
local PvpSwitch = require(script.Parent.Parent.PvpSwitch)
local RestMark = require(script.RestMark) -- walka-E
local SkillBar = require(script.SkillBar)
local JumpButton = require(script.JumpButton)
local SprintButton = require(script.SprintButton)
local BlessingBadge = require(script.BlessingBadge)
local BlessingIcon = require(script.BlessingIcon)
local Minimap = require(script.Minimap)
local LureTouchButton = require(script.LureTouchButton)
local MountButton = require(script.MountButton)
local Net = require(ReplicatedStorage.Shared.Net)
local NavBar = require(script.NavBar)
local CastBar = require(script.CastBar)
local ChatDock = require(script.ChatDock)
local EffectIcons = require(script.EffectIcons)
local HunterMeter = require(script.HunterMeter) -- Hunter A: Focus / Momentum (P0 seed, P1 owns it)
local GuildBadge = require(script.GuildBadge)
local RewardTicker = require(script.RewardTicker) -- walka-C
local MobileSkills = require(script.MobileSkills)
local PoolLabel = require(script.PoolLabel)
local WalkPill = require(script.WalkPill)
local PvpToggle = require(script.PvpToggle)
local SeasonButton = require(script.SeasonButton) -- S152b
local StackChip = require(script.StackChip) -- UI plan package A
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Toast = require(script.Parent.Parent.Components.Toast)
local WeeklyClock = require(script.Parent.Parent.WeeklyClock)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Unlocks = require(ReplicatedStorage.Shared.Logic.Unlocks)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local TargetFrame = require(script.TargetFrame)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WaitingRow = require(script.WaitingRow)
local ZoneBanner = require(script.ZoneBanner)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type MenuEntry = {
	id: string, -- window id
	icon: string,
	hotkey: string?, -- label shown on the button
	tooltipKey: string,
	badge: ((scope: Scope) -> Fusion.UsedAs<boolean>)?, -- S59: "!" on the button (skills window)
	badgeText: ((scope: Scope) -> Fusion.UsedAs<string>)?, -- audit R01 P2: the badge's text ("+3"; nil: "!")
	visible: ((use: Fusion.Use) -> boolean)?, -- S97: the button shows only while this is true (nil: always)
	art: string?, -- owner 2026-12-07: the picture (Logic/UiArt key; nil: UiArt.menu(id))
	open: (() -> ())?, -- owner 2026-12-07: what a click does (nil: opens the window `id`)
	-- start-R02 (Logic/HudReveal.view): the level the view waits for while it stands grey with a padlock (nil: usable)
	locked: ((use: Fusion.Use) -> number?)?,
}

-- start-R02: the glyph, picture and name of a view that may stand locked (grey, 🔒, "Arena · poz. 20").
local LOCK_GLYPH = "🔒"
local function lockedLevel(scope: Scope, entry: MenuEntry): Fusion.UsedAs<number?>
	local locked = entry.locked
	if locked == nil then
		return nil
	end
	return scope:Computed(function(use): number?
		return locked(use)
	end)
end

export type Props = {
	Menu: { MenuEntry },
	OpenWindow: (id: string) -> (),
	ShowWindow: (id: string) -> (), -- S25: opens (never toggles) a window
	StopGuide: () -> (), -- S25: clears the guide target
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
local EFFECT_ICON = 30 -- UI plan phase 2: the effects row's icons (Hud/EffectIcons' default), the elixirs too
-- package A: a phone's effects row (220 wide after the Auto button) holds the blessing, the elixirs and this many
-- effect icons before '+N'
local EFFECTS_PHONE = 4 -- walka-C (audit walka-statusy P1): 4 on a phone; a control effect never hides behind +N
-- UI plan phase 4: the portrait is 340 x 110 (Logic/HudStack.PORTRAIT; it was 400 x 136): the emblem (68) with the
-- level on its lower edge, the PvP dot and the name in the top row, the bars under the name. walka-E: two bars, a
-- thicker HP (26) and the class resource only (20; mana or energy), 4 apart; the ⚔ / 🌙 mark after the name.
local PORTRAIT = HudStack.PORTRAIT
local P = table.freeze({
	pad = 10,
	emblem = 68,
	level = { x = 44, y = 88, w = 56, h = 22 },
	dot = { x = 96, y = 18 },
	name = { x = 114, y = 4, h = 28 },
	bars = { x = 88, y = 36, h = 20, hp = 26, gap = 4 },
})

local function number(scope: Scope, path: { string }): Fusion.Computed<number>
	local value = State.Value(path)
	return scope:Computed(function(use): number
		local v = use(value)
		return if type(v) == "number" then v else 0
	end)
end

-- W28: the HP bar breathes on low health, on and off with the red vignette (Logic/LowHp, the same hysteresis and
-- the same setting `lowHpWarn`)
local function lowHpPulse(
	scope: Scope,
	hp: Fusion.Computed<number>,
	maxHp: Fusion.Computed<number>
): Fusion.Computed<boolean>
	local on = scope:Value(false)
	local function update()
		on:set((LowHp.state(Fusion.peek(hp), Fusion.peek(maxHp), Fusion.peek(on), Config.LowHp)))
	end
	update()
	scope:Observer(hp):onChange(update)
	scope:Observer(maxHp):onChange(update)
	local enabled = State.Value({ "account", "settings", "lowHpWarn" })
	return scope:Computed(function(use): boolean
		return use(on) and use(enabled) ~= false
	end)
end

-- UI plan phase 2 (plan §3 #2): the PvP dot on the portrait is the switch (a click in a yellow zone; UI/PvpSwitch, the
-- same request as the touch screens' toggle). Owner 2026-11-10 ("too much text"; UI plan package A): its tooltip is one
-- line, the state or the countdown ("Switching PvP: 7 s"); the zone's rules and, in a yellow zone, that the dot is the
-- switch are its details (the details key or a longer press). Package A review: a touch held for that tooltip
-- (Logic/PotionPress.TIP_HOLD) was reading it, so its release does not start a switch.
-- 2026-12-15 pvp_ochrona (P2): while the novice shield holds the dot is a shield; a click asks to take it off for good.
local function pvpSwitch(scope: Scope, showModal: ((spec: any) -> ())?): Instance
	local state = PvpState.indicator(scope)
	local zone = State.Value({ "zone" })
	local pvp = State.Value({ "pvp" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 0.25 and Fusion.peek(state) == "switching" then
				accumulator = 0
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	local zoneType = scope:Computed(function(use): string
		local z = use(zone)
		return if type(z) == "table" and type(z.pvp) == "string" then z.pvp else "green"
	end)
	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "PvpSwitch",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.dot.x, P.dot.y),
		Size = UDim2.fromOffset(28, 28),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 2,
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if heldFor >= PotionPress.TIP_HOLD then
				return
			end
			if Fusion.peek(state) == "novice" then
				NoviceShield.confirm(showModal)
			elseif Fusion.peek(zoneType) == "yellow" then
				PvpSwitch.request()
			end
		end,
		[Children] = PvpDot(scope, {
			State = state,
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
			Size = 14,
			Tooltip = false,
		}),
	})
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local p = use(pvp)
			if type(p) == "table" and type(p.switchAt) == "number" and p.pendingTarget ~= nil then
				local left = math.ceil(math.max(0, p.switchAt - use(now)))
				return Text.get(use, "pvp.dot.switchingIn", { seconds = left })
			end
			return Text.get(use, `pvp.dot.{use(state)}`, { level = Config.PvpProtection.noviceLevel })
		end),
		scope:Computed(function(use): string
			local z = use(zoneType)
			if use(state) == "novice" then
				return Text.get(use, "pvp.novice.info")
			elseif z == "yellow" then
				return `{Text.get(use, "pvp.rules.yellow")}\n{Text.get(use, "pvp.dot.toggle")}`
			end
			return Text.get(use, `pvp.rules.{z}`)
		end)
	)
	return button
end

local function portrait(scope: Scope, showModal: ((spec: any) -> ())?, openPet: () -> ()): Instance
	local name = State.Value({ "character", "name" })
	local hp = number(scope, { "character", "hp" })
	local maxHp = number(scope, { "derived", "values", "maxHp" })
	local level = number(scope, { "character", "level" })
	local classId = State.Value({ "character", "class" })
	local class = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(classId) or "")
	end)
	-- walka-E: only the class's own resource (a class has mana or energy, never both)
	local energyClass = scope:Computed(function(use): boolean
		local c = use(class)
		return c ~= nil and c.resource == "energy"
	end)
	local mana = number(scope, { "character", "mana" })
	local maxMana = number(scope, { "derived", "values", "maxMana" })
	local energy = number(scope, { "character", "energy" })
	local maxEnergy = number(scope, { "derived", "values", "maxEnergy" })
	local resRect = { y = P.bars.hp + P.bars.gap, h = P.bars.h }

	return scope:New("Frame")({
		Name = "Portrait",
		-- W29: scaled down in the corner on a phone in landscape (Logic/PhoneHud)
		Position = PhoneLayout.Position(scope, "portrait", HudSlots.at(scope, "portrait")),
		Size = UDim2.fromOffset(PORTRAIT.w, PORTRAIT.h),
		-- S136: an iron HUD tile with a 1 px brass edge
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		[Children] = {
			PhoneLayout.UIScale(scope, "portrait"),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			-- S123: the portrait frame cosmetic (UI/Components/PortraitFrame; the class stroke without one)
			PortraitFrame(scope, {
				Name = "Emblem",
				Position = UDim2.fromOffset(P.pad, P.pad),
				Size = P.emblem,
				FrameId = State.Value({ "account", "cosmetics", "equipped", "frame" }),
				ClassColor = scope:Computed(function(use): Color3
					local c = use(class)
					return if c then Theme.tint(c.color) else Theme.Brass.Bright
				end),
				-- S119: the class emblem (medallion) once loaded, the glyph otherwise.
				Content = ArtIcon(scope, {
					Key = scope:Computed(function(use): string?
						local c = use(class)
						return if c then UiArt.classEmblem(c.id) else nil
					end),
					Glyph = scope:Computed(function(use): string
						local c = use(class)
						return if c then c.icon else ""
					end),
					GlyphColor = scope:Computed(function(use): Color3
						local c = use(class)
						return if c then Theme.tint(c.color) else Theme.Brass.Bright
					end),
					ImageScale = 0.8,
					Size = UDim2.fromScale(1, 1),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
				}),
			}),
			scope:New("TextLabel")({
				Name = "Level",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(P.level.x, P.level.y),
				Size = UDim2.fromOffset(P.level.w, P.level.h),
				BackgroundColor3 = Theme.Iron.Raised,
				Text = Text.T(scope, "hud.level", { level = level }),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Line,
					}),
				},
			}),
			pvpSwitch(scope, showModal),
			-- owner 2026-12-15 (pets variant A): the pet's PD ring at the right end of the name row (the name stops at 170)
			PetRing(scope, {
				Position = UDim2.fromOffset(PORTRAIT.w - P.pad - 15, P.name.y + P.name.h / 2),
				Open = openPet,
			}),
			-- Name row (S29): the name, then the active blessing's ★ with its countdown.
			scope:New("Frame")({
				Name = "NameRow",
				Position = UDim2.fromOffset(P.name.x, P.name.y),
				Size = UDim2.new(1, -P.name.x - P.pad, 0, P.name.h),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					scope:New("TextLabel")({
						Name = "CharName",
						LayoutOrder = 1,
						-- measured (UI/TextMeasure): AutomaticSize rounded it short under the UI scale ("…")
						Size = scope:Computed(function(use): UDim2
							local width =
								TextMeasure.width(use, use(name) or "", Theme.Fonts.Display, Theme.TextSize.Large)
							return UDim2.new(0, width, 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return use(name) or ""
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Large,
						TextColor3 = Theme.Iron.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = scope:New("UISizeConstraint")({ MaxSize = Vector2.new(170, 28) }),
					}),
					-- UI plan package A: a phone too shows the blessing first in the effects row (no slot by the name)
					RestMark(scope, { LayoutOrder = 2, Size = 22 }), -- walka-E
				},
			}),
			scope:New("Frame")({
				Name = "Bars",
				Position = UDim2.fromOffset(P.bars.x, P.bars.y),
				Size = UDim2.new(1, -P.bars.x - P.pad, 0, P.bars.hp + P.bars.h + P.bars.gap),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, P.bars.gap),
					}),
					Bar(scope, {
						Name = "Hp",
						Size = UDim2.new(1, 0, 0, P.bars.hp),
						LayoutOrder = 1,
						Value = hp,
						Max = maxHp,
						Color = Theme.Resource.Hp,
						Label = Text.T(scope, "hud.hp"),
						ShowNumbers = true,
						Ghost = true, -- W28
						Pulse = lowHpPulse(scope, hp, maxHp),
					}),
					-- walka-E: the class resource bar (mana or energy), the other one is never used by the class
					Bar(scope, {
						Name = "Resource",
						Size = UDim2.new(1, 0, 0, P.bars.h),
						LayoutOrder = 2,
						Value = scope:Computed(function(use): number
							return if use(energyClass) then use(energy) else use(mana)
						end),
						Max = scope:Computed(function(use): number
							return if use(energyClass) then use(maxEnergy) else use(maxMana)
						end),
						Color = scope:Computed(function(use): Color3
							return if use(energyClass) then Theme.Resource.Energy else Theme.Resource.Mana
						end),
						Label = scope:Computed(function(use): string
							return Text.get(use, if use(energyClass) then "hud.energy" else "hud.mana")
						end),
						ShowNumbers = true,
					}),
				},
			}),
			-- walka-E: a potion's flash and "+N" over the bars
			DrinkPop(scope, {
				Position = UDim2.fromOffset(P.bars.x, P.bars.y),
				Size = UDim2.new(1, -P.bars.x - P.pad, 0, P.bars.hp + P.bars.h + P.bars.gap),
				HpRect = { y = 0, h = P.bars.hp },
				ResRect = resRect,
			}),
		},
	})
end

-- Owner 2026-12-07 (Logic/HudBar): the bar's model, one per HUD. `pinned` is the account's bar (the click shows at once
-- and holds until the save comes back), `layout` what stands on the bar now (the pinned views the room holds, in
-- order), what the "⋯" dropdown lists and whether the "⋯" shows; the room is the bar's on PC and a tablet
-- (Logic/HudZones.menuSpace: never into the target band, the boss bar or the minimap) and the drawer's cells on a phone.
-- Owner 2026-12-09: `onBar2` is the second row's (under the first, left of the minimap; Logic/HudBar.rows).
type BarLayout = { onBar: { [string]: number }, onBar2: { [string]: number }, rows: { string }, more: boolean }
type BarModel = {
	entries: { [string]: MenuEntry },
	pinned: Fusion.Computed<{ string }>,
	layout: Fusion.Computed<BarLayout>,
	badges: { [string]: Fusion.UsedAs<boolean> },
	open: Fusion.Value<boolean>,
	toggle: (id: string) -> (),
	activate: (entry: MenuEntry) -> (),
}

local function barModel(scope: Scope, props: Props): BarModel
	local entries: { [string]: MenuEntry } = {}
	local badges: { [string]: Fusion.UsedAs<boolean> } = {}
	for _, entry in props.Menu do
		entries[entry.id] = entry
		if entry.badge then
			badges[entry.id] = entry.badge(scope)
		end
	end
	local saved = State.Value({ "account", "settings", "hudBar" })
	local live = scope:Value(nil :: { string }?)
	scope:Observer(saved):onChange(function()
		local now = Fusion.peek(live)
		if now and HudBar.same(now, Fusion.peek(saved)) then
			live:set(nil)
		end
	end)
	local pinned = scope:Computed(function(use): { string }
		local now = use(live)
		return HudBar.pinned(if now then now else use(saved))
	end)
	local function shown(use: Fusion.Use, id: string): boolean
		local entry = entries[id]
		if not entry then
			return false
		end
		local visible = entry.visible
		return visible == nil or visible(use)
	end
	local layout = scope:Computed(function(use): BarLayout
		local pins = use(pinned)
		local shownPins: { string } = {}
		for _, id in pins do
			if shown(use, id) then
				table.insert(shownPins, id)
			end
		end
		local others = 0
		for _, entry in props.Menu do
			if not table.find(pins, entry.id) and shown(use, entry.id) then
				others += 1
			end
		end
		local size: Vector2 = use(Scale.HudSize)
		local phone = use(PhoneLayout.Compact)
		local width = if phone
			then HudBar.width(HudBar.PHONE_SLOTS, Theme.Size.IconButton, Theme.Padding.Small)
			else HudZones.menuSpace(size.X)
		-- a phone's drawer has one grid (no second row)
		local width2 = if phone then 0 else HudZones.menuSpace2(size.X)
		local visible, second, overflow, more =
			HudBar.rows(shownPins, width, width2, Theme.Size.IconButton, Theme.Padding.Small, others)
		local onBar: { [string]: number } = {}
		for i, id in visible do
			onBar[id] = i
		end
		local onBar2: { [string]: number } = {}
		for i, id in second do
			onBar2[id] = i
		end
		local rows = HudBar.dropdown(overflow, pins, function(id: string): boolean
			return shown(use, id)
		end)
		return { onBar = onBar, onBar2 = onBar2, rows = rows, more = more }
	end)
	local open = scope:Value(false)
	scope:Observer(layout):onChange(function()
		if not Fusion.peek(layout).more then
			open:set(false)
		end
	end)
	local function toggle(id: string)
		local nextBar = HudBar.toggle(Fusion.peek(pinned), id)
		live:set(nextBar)
		Net.Send("SetSetting", "hudBar", nextBar)
	end
	local function activate(entry: MenuEntry)
		open:set(false)
		local locked = entry.locked
		local need = if locked then locked(Fusion.peek :: any) else nil
		if need then
			-- start-R02: a locked view only says when it opens
			Toast.push(Text.now("hud.locked.toast", { name = Text.now(entry.tooltipKey), level = need }), "info", 4)
			return
		end
		local custom = entry.open
		if custom then
			custom()
		else
			props.OpenWindow(entry.id)
		end
	end
	return {
		entries = entries,
		pinned = pinned,
		layout = layout,
		badges = badges,
		open = open,
		toggle = toggle,
		activate = activate,
	}
end

-- The "!" of the dropdown's rows (the "⋯" shows it while any row has one).
local function dropdownBadge(scope: Scope, model: BarModel): Fusion.Computed<boolean>
	return scope:Computed(function(use): boolean
		for _, id in use(model.layout).rows do
			local badge = model.badges[id]
			if badge and use(badge) == true then
				return true
			end
		end
		return false
	end)
end

-- The menu's buttons (one set in the menu over the minimap, W29: another in the phone drawer; `after` runs after a
-- click: the drawer closes). Owner 2026-12-07: every view of Logic/HudBar, shown while it stands on the bar, in the
-- bar's order, then the "⋯"; a right click or a held touch pins or unpins.
local function menuButtons(
	scope: Scope,
	props: Props,
	model: BarModel,
	after: (() -> ())?,
	second: boolean?
): { Instance }
	-- the first row's buttons (and the "⋯"), or with `second` the second row's (owner 2026-12-09)
	local function placeOf(layout: BarLayout): { [string]: number }
		return if second then layout.onBar2 else layout.onBar
	end
	local buttons = {}
	for _, entry in props.Menu do
		local action = HudMenu.KEYS[entry.id]
		local need = lockedLevel(scope, entry)
		local button = IconButton(scope, {
			Name = entry.id,
			LayoutOrder = scope:Computed(function(use): number
				return placeOf(use(model.layout))[entry.id] or 0
			end),
			Icon = if need
				then scope:Computed(function(use): string
					return if use(need) then LOCK_GLYPH else entry.icon
				end)
				else entry.icon,
			ArtKey = if need
				then scope:Computed(function(use): string?
					return if use(need) then nil else entry.art or UiArt.menu(entry.id)
				end)
				else entry.art or UiArt.menu(entry.id), -- S119
			Hotkey = if action then Keybinds.Label(scope, action) else nil,
			Tooltip = if need
				then scope:Computed(function(use): string
					local name = Text.get(use, entry.tooltipKey)
					local level = use(need)
					return if level then Text.get(use, "hud.locked", { name = name, level = level }) else name
				end)
				else Text.T(scope, entry.tooltipKey),
			-- FIX 2026-10-14: B's button stays lit for the backpack window itself (window id "character").
			Active = if entry.id == "inventory"
				then scope:Computed(function(use): boolean
					return use(props.IsOpen("inventory")) or use(props.IsOpen("character"))
				end) -- owner 2026-12-09: the gear ("menu") opens the settings window

				elseif entry.id == "menu" then props.IsOpen("settings")
				else props.IsOpen(entry.id),
			Badge = model.badges[entry.id],
			BadgeText = if entry.badgeText then entry.badgeText(scope) else nil,
			Visible = scope:Computed(function(use): boolean
				return placeOf(use(model.layout))[entry.id] ~= nil
			end),
			OnSecondary = function()
				model.toggle(entry.id)
			end,
			SecondaryHold = HudBar.HOLD,
			OnClick = function()
				model.activate(entry)
				if after then
					after()
				end
			end,
		})
		HudIntro.attach(scope, button, entry.id) -- start-R02: a button that just appeared pulses with one sentence
		table.insert(buttons, button)
	end
	if second then
		return buttons
	end
	table.insert(
		buttons,
		IconButton(scope, {
			Name = "More",
			LayoutOrder = #HudBar.VIEWS + 1,
			Icon = "⋯",
			Tooltip = Text.T(scope, "hud.bar.more"),
			Active = model.open,
			Badge = dropdownBadge(scope, model),
			Visible = scope:Computed(function(use): boolean
				return use(model.layout).more
			end),
			OnClick = function()
				local wasOpen = Fusion.peek(model.open)
				if after then
					after()
				end
				model.open:set(not wasOpen)
			end,
		})
	)
	return buttons
end

-- Owner 2026-12-07: the "⋯" dropdown: the pinned views without room on the bar, then the unpinned ones (icon, name,
-- key, "!"); a click opens the view, a right click or a held touch pins or unpins it. Under the bar's right end on PC
-- and a tablet, left of the drawer's button on a phone; it scrolls where the screen is short.
local DROPDOWN = table.freeze({ w = 270, row = 40, pad = 6, hint = 26 })

local function dropdownRow(scope: Scope, model: BarModel, entry: MenuEntry): Instance
	local action = HudMenu.KEYS[entry.id]
	local need = lockedLevel(scope, entry)
	local isLocked = scope:Computed(function(use): boolean
		return need ~= nil and use(need) ~= nil
	end)
	local hovered = scope:Value(false)
	local pinnedNow = scope:Computed(function(use): boolean
		return table.find(use(model.pinned), entry.id) ~= nil
	end)
	local swallow: (() -> boolean)? = nil
	local row = scope:New("TextButton")({
		Name = entry.id,
		AutoButtonColor = false,
		Text = "",
		Size = UDim2.new(1, 0, 0, DROPDOWN.row),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then 0 else 1
		end),
		LayoutOrder = scope:Computed(function(use): number
			return table.find(use(model.layout).rows, entry.id) or 0
		end),
		Visible = scope:Computed(function(use): boolean
			return table.find(use(model.layout).rows, entry.id) ~= nil
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if swallow and swallow() then
				return
			end
			model.activate(entry)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			ArtIcon(scope, {
				Key = scope:Computed(function(use): string?
					return if use(isLocked) then nil else entry.art or UiArt.menu(entry.id)
				end),
				Glyph = scope:Computed(function(use): string
					return if use(isLocked) then LOCK_GLYPH else entry.icon
				end),
				GlyphColor = scope:Computed(function(use): Color3
					return if use(isLocked) then Theme.Iron.TextMuted else Theme.Iron.Heading
				end),
				ImageScale = 0.8,
				Position = UDim2.fromOffset(4, 4),
				Size = UDim2.fromOffset(DROPDOWN.row - 8, DROPDOWN.row - 8),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
			scope:New("TextLabel")({
				Name = "Label",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.row + 2, 0),
				Size = UDim2.new(1, -DROPDOWN.row - 70, 1, 0),
				Text = scope:Computed(function(use): string
					local name = Text.get(use, entry.tooltipKey)
					local level = if need then use(need) else nil
					return if level then Text.get(use, "hud.locked", { name = name, level = level }) else name
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					if use(isLocked) then
						return Theme.Iron.TextMuted
					end
					return if use(pinnedNow) then Theme.Brass.Bright else Theme.Iron.Text
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Key",
				BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -30, 0, 0),
				Size = UDim2.fromOffset(36, DROPDOWN.row),
				Text = if action then Keybinds.Label(scope, action) else "",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			scope:New("TextLabel")({
				Name = "Badge",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = UDim2.fromOffset(18, 18),
				BackgroundColor3 = Theme.Iron.Danger,
				Text = "!",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.DangerText,
				Visible = model.badges[entry.id] or false,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
		},
	}) :: TextButton
	swallow = LongPress.bind(scope, row, HudBar.HOLD, function()
		model.toggle(entry.id)
	end)
	return row
end

local function dropdown(scope: Scope, props: Props, model: BarModel, covered: Fusion.UsedAs<boolean>): Instance
	local rows: { Instance } = {}
	for _, entry in props.Menu do
		table.insert(rows, dropdownRow(scope, model, entry))
	end
	local compact = PhoneLayout.Compact
	-- PC and a tablet: under the bar's right end; a phone: left of the drawer's button, top-aligned with it
	local top = scope:Computed(function(use): number
		if use(compact) then
			return use(PhoneLayout.Places).menuToggle.y
		end
		return HudStack.MARGIN + Theme.Size.IconButton + Theme.Padding.Small
	end)
	local barRight = HudSlots.point(scope, "menuBar", 1, 0)
	local position = scope:Computed(function(use): UDim2
		if use(compact) then
			local place = use(PhoneLayout.Places).menuToggle
			local xs, xo, ys, yo = PhoneHud.udim(place)
			return UDim2.new(xs, xo - place.w - Theme.Padding.Small, ys, yo)
		end
		local at: UDim2 = use(barRight)
		return UDim2.fromOffset(at.X.Offset, use(top))
	end)
	local height = scope:Computed(function(use): number
		local size: Vector2 = use(Scale.HudSize)
		local want = DROPDOWN.hint + #use(model.layout).rows * DROPDOWN.row + 2 * DROPDOWN.pad
		return math.max(DROPDOWN.row * 2, math.min(want, size.Y - use(top) - HudStack.MARGIN))
	end)
	return scope:New("Frame")({
		Name = "BarDropdown",
		AnchorPoint = Vector2.new(1, 0),
		Position = position,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(DROPDOWN.w, use(height))
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return use(model.open) and use(model.layout).more and (use(compact) or use(covered) ~= true)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("TextLabel")({
				Name = "Hint",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.pad + 4, DROPDOWN.pad),
				Size = UDim2.new(1, -2 * DROPDOWN.pad - 8, 0, DROPDOWN.hint - 4),
				Text = Text.T(scope, "hud.bar.hint"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("ScrollingFrame")({
				Name = "Rows",
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				Position = UDim2.fromOffset(DROPDOWN.pad, DROPDOWN.pad + DROPDOWN.hint),
				Size = UDim2.new(1, -2 * DROPDOWN.pad, 1, -2 * DROPDOWN.pad - DROPDOWN.hint),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollingDirection = Enum.ScrollingDirection.Y,
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Theme.Brass.Line,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					rows :: any,
				},
			}),
		},
	})
end

-- Owner 2026-12-09: the bar's second row, under the first and left of the minimap (Logic/HudZones.menuSpace2), on PC
-- and a tablet; like the first it steps out of sight under an open window.
local function secondRow(scope: Scope, props: Props, model: BarModel): Instance
	local minimapAt = HudSlots.point(scope, "minimap", 0, 0)
	local row2 = scope:New("Frame")({
		Name = "Row2",
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			local at: UDim2 = use(minimapAt)
			return UDim2.fromOffset(at.X.Offset - Theme.Padding.Small, at.Y.Offset)
		end),
		Size = UDim2.fromOffset(0, Theme.Size.IconButton),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			menuButtons(scope, props, model, nil, true) :: any,
		},
	}) :: Frame
	local covered = HudCover.covered(scope, row2)
	local function refresh()
		row2.Visible = not Fusion.peek(PhoneLayout.Compact) and not Fusion.peek(covered)
	end
	scope:Observer(covered):onBind(refresh)
	scope:Observer(PhoneLayout.Compact):onBind(refresh)
	return row2
end

local function menu(scope: Scope, props: Props, model: BarModel): (Instance, Instance, Instance)
	local buttons = menuButtons(scope, props, model)
	-- UI plan phase 2: the buttons step out of sight under an open window (UI/HudCover); their frame keeps its height,
	-- so the minimap under it never moves
	local row = scope:New("Frame")({
		Name = "Row",
		Size = UDim2.fromOffset(0, Theme.Size.IconButton),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			buttons :: any,
		},
	}) :: Frame
	local covered = HudCover.covered(scope, row)
	scope:Observer(covered):onBind(function()
		row.Visible = not Fusion.peek(covered)
		-- owner 2026-12-07: a window over the bar closes its "⋯" dropdown (a phone's drawer keeps it)
		if Fusion.peek(covered) and not Fusion.peek(PhoneLayout.Compact) then
			model.open:set(false)
		end
	end)
	local root = scope:New("Frame")({
		Name = "Menu",
		AnchorPoint = Vector2.new(1, 0),
		-- W29: on a phone in landscape only the scaled minimap and the guide bar (the buttons are in the drawer)
		Position = PhoneLayout.Position(scope, "minimap", HudSlots.point(scope, "menuBar", 1, 0)),
		Size = UDim2.fromOffset(0, 0),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- owner 2026-10-20: one long row of 14 reached the middle of the screen and covered the target's / boss's
			-- health bar, so two rows; UI plan phase 1: six buttons (Logic/HudMenu.BAR) in one row right-aligned over the
			-- minimap (Logic/HudStack.RIGHT_TOP counts one row)
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 1,
				Visible = PhoneLayout.Pick(scope, false, true),
				Size = UDim2.fromOffset(0, Theme.Size.IconButton),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
					}),
					row,
				},
			}),
			Minimap(scope, { ShowWindow = props.ShowWindow }),
			NavBar(scope, { ShowWindow = props.ShowWindow, StopGuide = props.StopGuide }),
			-- UI plan phase 2: "something waits" under the minimap (and the guide bar)
			WaitingRow(scope, {
				LayoutOrder = 4,
				LoginStatus = props.LoginStatus,
				LoginBadge = props.LoginBadge,
				OpenLogin = props.OpenLogin,
				OpenWindow = props.OpenWindow,
				ShowWindow = props.ShowWindow,
				Covered = covered,
			}),
		},
	}) :: Frame
	-- Studio check 2026-10-31: the PC column starts under the menu's real bottom edge (UI/HudSlots.MenuBottom)
	HudSlots.SetMenu(scope, root)
	return root, dropdown(scope, props, model, covered), secondRow(scope, props, model)
end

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
	ChatDock(scope, bar :: GuiObject) -- UI plan phase 1: the chat in the lower left corner on PC, clear of the bar
	return bar
end

local function expBar(scope: Scope): { Instance }
	local level = number(scope, { "character", "level" })
	local exp = number(scope, { "character", "exp" })
	local need = scope:Computed(function(use): number
		local l = use(level)
		return if l >= Config.MaxLevel then 0 else Exp.expToNext(math.max(1, l))
	end)
	-- UI plan phase 2 (Studio audit 2026-10-31, too many numbers at rest): the percentage only while the pointer is over
	-- the bar (the tooltip adds the points); a touch screen shows it in the tooltip of a long press
	local hovered = scope:Value(false)
	local barAt = HudSlots.at(scope, "expBar")
	local barSize = HudSlots.sizeOf(scope, "expBar")
	local bar = Bar(scope, {
		Name = "Exp",
		-- UI plan phase 2: thinner and 2 lower (was 16 tall, 4 up): the chat in the lower left corner ends a few pixels
		-- above it (Studio 2026-10-31: they touched); package A: the zone map's EXP line (Logic/HudZones.EXP_BAR)
		Position = HudSlots.at(scope, "expBar"),
		Size = barSize,
		Value = exp,
		Max = need,
		Color = Theme.Resource.Exp,
		ShowNumbers = false,
		Label = scope:Computed(function(use): string
			if not use(hovered) then
				return ""
			end
			if use(level) >= Config.MaxLevel then
				return Text.get(use, "hud.expMax")
			end
			local pct = Exp.progress(use(level), use(exp), Config.MaxLevel) * 100
			local mark = Text.get(use, "format.decimal") -- "45,3" in Polish
			return Text.get(use, "hud.expPct", { pct = (string.gsub(string.format("%.1f", pct), "%.", mark)) })
		end),
	})
	local strip = bar :: GuiObject
	table.insert(
		scope,
		strip.MouseEnter:Connect(function()
			hovered:set(true)
		end)
	)
	table.insert(
		scope,
		strip.MouseLeave:Connect(function()
			hovered:set(false)
		end)
	)
	Tooltip.attach(
		scope,
		bar :: GuiObject,
		scope:Computed(function(use): string
			return Text.get(use, "hud.expTooltip", {
				exp = Format.number(use(exp)),
				need = Format.number(use(need)),
			})
		end)
	)
	-- start-R02 (audit "start_wow" P5): a thin line over the bar's right end names the nearest level that brings
	-- something ("Poz. 5: Poczta"), the full list of that level under its tooltip; not on a touch screen (no room)
	local nextUp = scope:Computed(function(use): Unlocks.Next?
		return Unlocks.nextReward(use(level))
	end)
	local function nextNames(use: Fusion.Use, n: Unlocks.Next): { string }
		local names: { string } = {}
		for _, id in n.ids do
			local e = Unlocks.get(id)
			if e then
				table.insert(names, `{e.icon} {Text.get(use, e.nameKey)}`)
			end
		end
		if n.gift then
			table.insert(names, `🎁 {Text.get(use, "hud.next.gift")}`)
		end
		return names
	end
	local nextLine = scope:New("TextLabel")({
		Name = "NextReward",
		AnchorPoint = Vector2.new(1, 1),
		-- over the bar's right end (the bar clips its children, so the line is its sibling)
		Position = scope:Computed(function(use): UDim2
			local at: UDim2 = use(barAt)
			local size: UDim2 = use(barSize)
			return at + UDim2.new(size.X.Scale, size.X.Offset - 4, 0, -2)
		end),
		Size = UDim2.fromOffset(0, 20),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		Active = true,
		Text = scope:Computed(function(use): string
			local n = use(nextUp)
			if n == nil then
				return ""
			end
			local names = nextNames(use, n)
			return Text.get(use, "hud.next", { level = n.level, what = names[1] or "" })
		end),
		Visible = scope:Computed(function(use): boolean
			return use(nextUp) ~= nil and use(Device.Touch) ~= true
		end),
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Brass.Bright,
		TextStrokeColor3 = Theme.Shade,
		TextStrokeTransparency = 0.5,
		TextXAlignment = Enum.TextXAlignment.Right,
	})
	Tooltip.attach(
		scope,
		nextLine :: GuiObject,
		scope:Computed(function(use): string
			local n = use(nextUp)
			if n == nil then
				return ""
			end
			return `{Text.get(use, "hud.next.info", { level = n.level })}\n{table.concat(nextNames(use, n), "\n")}`
		end)
	)
	-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze shows as an ice cube over the bar's left end, its tooltip says
	-- where to unfreeze (Logic/ExpFreeze)
	-- (owner 2026-12-11: until character.expFrozenUntil, the tooltip shows the time left; WeeklyClock ticks every 20 s)
	local frozenOld = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local frozenLeft = scope:Computed(function(use): number
		return ExpFreeze.left(use(frozenOld), use(frozenUntil), use(WeeklyClock.Now))
	end)
	local badge = scope:New("TextLabel")({
		Name = "ExpFrozen",
		Parent = bar,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromOffset(2, -2),
		Size = UDim2.fromOffset(20, 20),
		BackgroundTransparency = 1,
		Text = "🧊",
		TextSize = Theme.TextSize.Body,
		FontFace = Theme.Fonts.BodyBold,
		ZIndex = 5,
		Visible = scope:Computed(function(use): boolean
			return use(frozenLeft) > 0
		end),
	})
	Tooltip.attach(
		scope,
		badge :: GuiObject,
		scope:Computed(function(use): string
			local key, args = ExpFreeze.leftText(use(frozenLeft))
			return `{Text.get(use, "expfreeze.hud", { left = Text.get(use, key, args) })}\n{Text.get(
				use,
				"expfreeze.hud.info"
			)}`
		end)
	)
	return { bar, nextLine }
end

-- W29: the menu on a phone in landscape: a button left of the minimap opens the menu's buttons (and the login reward
-- and the season pass, which have no room on the HUD there) as a drawer under it. UI plan phase 1: the same six
-- buttons as the PC bar (the other windows are tiles behind its ≡), the login reward and the season pass only while a
-- reward waits; the drawer's button shows "!" while any of its buttons does.
local DRAWER_PER_ROW = 3
local DRAWER_EXTRA = 100 -- LayoutOrder of the reward buttons: after the bar's

local function drawer(scope: Scope, props: Props, model: BarModel): { Instance }
	local open = scope:Value(false)
	local compact = PhoneLayout.Compact
	scope:Observer(compact):onChange(function()
		if not Fusion.peek(compact) then
			open:set(false)
		end
	end)
	local function close()
		open:set(false)
	end
	local cells: { Instance } = menuButtons(scope, props, model, close)
	local login: any = LoginButton(scope, {
		Status = props.LoginStatus,
		Badge = props.LoginBadge,
		Open = function()
			close()
			props.OpenLogin()
		end,
		Position = UDim2.new(),
	})
	login.LayoutOrder = DRAWER_EXTRA
	table.insert(cells, login)
	local season: any = SeasonButton(scope, {
		Open = function()
			close()
			props.OpenWindow("season")
		end,
		Position = UDim2.new(),
	})
	season.LayoutOrder = DRAWER_EXTRA + 1
	table.insert(cells, season)
	-- the "!" of the drawer's buttons and of its "⋯" dropdown (owner 2026-12-07: the views on the drawer's bar)
	local hidden = dropdownBadge(scope, model)
	local cell = Theme.Size.IconButton
	local toggle = PhoneHud.PLACES.menuToggle
	-- package A: the drawer opens left of its button, top-aligned with it (under it, it covered the PvP toggle)
	local drawerAt = scope:Computed(function(use): UDim2
		local place = use(PhoneLayout.Places).menuToggle
		local xs, xo, ys, yo = PhoneHud.udim(place)
		return UDim2.new(xs, xo - place.w - Theme.Padding.Small, ys, yo)
	end)
	return {
		IconButton(scope, {
			Name = "MenuToggle",
			Icon = "≡",
			Tooltip = Text.T(scope, "hud.menuDrawer"),
			Position = PhoneLayout.Position(scope, "menuToggle", UDim2.new()),
			AnchorPoint = PhoneLayout.Anchor(scope, "menuToggle", Vector2.zero),
			Size = UDim2.fromOffset(toggle.w, toggle.h),
			Active = open,
			Badge = scope:Computed(function(use): boolean
				if use(props.LoginBadge) == true then
					return true
				end
				for id in use(model.layout).onBar do
					local badge = model.badges[id]
					if badge and use(badge) == true then
						return true
					end
				end
				return use(hidden)
			end),
			Visible = compact,
			OnClick = function()
				model.open:set(false)
				open:set(not Fusion.peek(open))
			end,
		}),
		scope:New("Frame")({
			Name = "MenuDrawer",
			AnchorPoint = Vector2.new(1, 0),
			Position = drawerAt,
			Size = UDim2.fromOffset(DRAWER_PER_ROW * (cell + Theme.Padding.Small) + Theme.Padding.Small, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = Theme.HudAlpha,
			ZIndex = 5,
			Visible = scope:Computed(function(use): boolean
				return use(compact) and use(open)
			end),
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Padding.Small),
					PaddingBottom = UDim.new(0, Theme.Padding.Small),
					PaddingLeft = UDim.new(0, Theme.Padding.Small),
					PaddingRight = UDim.new(0, Theme.Padding.Small),
				}),
				scope:New("UIGridLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					FillDirectionMaxCells = DRAWER_PER_ROW,
					HorizontalAlignment = Enum.HorizontalAlignment.Right,
					SortOrder = Enum.SortOrder.LayoutOrder,
					CellSize = UDim2.fromOffset(cell, cell),
					CellPadding = UDim2.fromOffset(Theme.Padding.Small, Theme.Padding.Small),
				}),
				cells :: any,
			},
		}),
	}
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
	local walkLabel = WalkPill.label(scope)
	-- owner 2026-12-07: the HUD bar's pinned views and its "⋯" dropdown (Logic/HudBar)
	local model = barModel(scope, props)
	local menuRoot, barDropdown, barRow2 = menu(scope, props, model)
	-- audit R01 P1: the guild badge takes one of the effect icons' places in the row
	local effectsCap = PhoneLayout.Pick(scope, EFFECTS_PHONE, HudZones.EFFECTS_CAP)
	local guildState = State.Value({ "guild" })
	local effectsMax = scope:Computed(function(use): number
		local cap = use(effectsCap)
		local g = use(guildState)
		return if type(g) == "table" and g.id ~= nil then math.max(1, cap - 1) else cap
	end)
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
			portrait(scope, props.ShowModal, function()
				props.OpenWindow("pet")
			end),
			-- UI plan phase 2 (one row of effects): PC and tablet show the blessing (★ and its time), the elixirs and the
			-- returning bonus first in the effects row under the portrait; a phone keeps the elixirs at their own place and
			-- the blessing by the name
			scope:New("Frame")({
				Name = "EffectsRow",
				Position = PhoneLayout.Position(scope, "effects", HudSlots.at(scope, "effects")),
				Size = UDim2.fromOffset(0, 0),
				AutomaticSize = Enum.AutomaticSize.XY,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					scope:New("Frame")({
						Name = "Blessing",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(0, 26),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						[Children] = BlessingBadge.new(scope, 1),
					}),
					-- audit R01 P1: the guild's emblem (its bonus, gold while a feast runs); it takes one effect icon's room, so
					-- the row stays as long as before
					GuildBadge.new(scope, EFFECT_ICON, 2),
					scope:Hydrate(BlessingIcon(scope, UDim2.new(), EFFECT_ICON))({ LayoutOrder = 3 }),
					-- package A: at most HudZones.EFFECTS_CAP icons (a phone's row fewer), then '+N' with the rest
					scope:Hydrate(EffectIcons(scope, {
						Model = myModel,
						Size = EFFECT_ICON,
						Max = effectsMax,
					}))({ LayoutOrder = 4 }),
				},
			}),
			-- UI plan phase 2: the Cloak of Luring, Auto Hunt and Auto Potions behind one "Auto" button right of the
			-- portrait (Hud/AutoGroup); package A: a phone has the same button at the start of the row under its
			-- portrait. The login reward and the season pass moved to the row under the minimap (Hud/WaitingRow).
			AutoGroup(scope) :: any,
			cast,
			MobileSkills(scope, {
				Cast = props.CastSlot,
				Color = props.SkillColor,
				Cost = props.SkillCost,
				Usable = props.SkillUsable, -- walka-G: the PC bar's states on the arc
				SelectTarget = props.SelectTarget,
				AimStart = props.AimStart,
				AimMove = props.AimMove,
				AimEnd = props.AimEnd,
			}),
			menuRoot,
			barRow2,
			drawer(scope, props, model) :: any,
			barDropdown,
			actionBar(scope, props),
			-- S139: the weapon pool's name over the bar for a moment after a weapon change (owner 2026-10-21: over
			-- the slots' cost plates too)
			-- package A: in the cast line with the cast bar, which wins while a cast runs
			PoolLabel(
				scope,
				PhoneLayout.Pick(scope, phoneCastLine, HudSlots.point(scope, "castLine", 0.5, 1)),
				scope:Computed(function(use): boolean
					return use(casting) or use(walkLabel) ~= nil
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
					HudSlots.point(scope, "castLine", 0.5, 0)
				),
			}),
			-- owner 2026-12-07: "Idź: <target> ×" while the character walks by itself (the cast bar wins the line)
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
			expBar(scope) :: any,
			RewardTicker.new(scope), -- walka-C: the rewards of close kills in one line over the cast line
			TargetFrame(scope, { Target = props.Target, OnPlayerMenu = props.OnPlayerMenu }),
			-- package A: what the HUD column has no room for, behind '+N'
			StackChip(scope),
			-- package A: a phone's guide bar (the M zone or a line of the stack; the menu's bar is PC's)
			NavBar(scope, { ShowWindow = props.ShowWindow, StopGuide = props.StopGuide, Phone = true }),
			ZoneBanner(scope),
			AreaBanner(scope),
			Elite2Banner(scope), -- elites audit 2026-12-15 (P7): the first contact with an Elite II
			AttackButton(scope, { OnAttack = props.OnAttack }),
			-- owner 2026-10-21: parcels waiting, over the target button on a phone; UI plan phase 2: PC and tablet in the
			-- row under the minimap (Hud/WaitingRow)
			MailButton(scope, {
				Open = function()
					props.ShowWindow("mail")
				end,
			}),
			SprintButton(scope, { Sprinting = props.Sprinting, OnToggle = props.OnSprint, Riding = props.Riding }),
			JumpButton(scope), -- walka-G: a phone's jump, out of combat only (Roblox's hidden)
			MountButton.Touch(scope, { Riding = props.Riding, Has = props.HasMount, OnToggle = props.OnMount }),
			LureTouchButton(scope), -- owner 2026-12-11: the Cloak of Luring, one tap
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
