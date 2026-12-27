--!strict
-- The HUD's menu belt (cut out of Hud/init, HUD R02 uklad): the bar's model (Logic/HudBar: the pinned views, the room,
-- the list of the rest), the belt over the minimap, the minimap, the guide bar and the waiting row, the second row, a
-- phone's drawer and its button. One Folder, so its parts keep their places in the HUD's layer (UI/HudSlots,
-- Logic/PhoneHud) as before.
-- HUD R02 (owner question 6, hud.minimapa P1/P2/P6): one forged iron belt: the pinned views (six by default), a
-- separator, the ☰ (every other view, grouped: character, social, rivalry, rewards; a pin in each row) and the gear
-- (the settings) always last, so neither wanders into a second row or a dropdown. The hotkey moved into the tooltip;
-- something new inside a window is an amber spark on its button, the ☰ counts its rows that hold one, red only where
-- something is lost (UI/MenuAttention). The belt and the minimap are HUD elements of their own ("menuBar", "minimap":
-- UI/HudSlots.bind, so the player's layout moves, scales or hides them); the menu's list keeps their room, so the guide
-- bar and the waiting row stay where they were.
-- Owner 2026-12-16: up to HudBar.BELT_MAX pins in two rows (the second left of the minimap), four by default, a bar
-- saved before read as the default once (HudBar.read); the fold chevron in the separator's place folds the belt to
-- itself, the ☰ and the gear, and the fold is saved with the pins.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local BackpackSlots = require(script.Parent.BackpackSlots)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Device = require(script.Parent.Parent.Parent.Device)
local HudEditor = require(script.Parent.Parent.HudEditor) -- HUD R02
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudIntro = require(script.Parent.Parent.Parent.HudIntro)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudBar = require(ReplicatedStorage.Shared.Logic.HudBar)
local HudMenu = require(ReplicatedStorage.Shared.Logic.HudMenu)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local LoginButton = require(script.Parent.LoginButton)
local LongPress = require(script.Parent.Parent.Parent.LongPress)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local SeasonState = require(script.Parent.Parent.Parent.SeasonState)
local SeasonView = require(ReplicatedStorage.Shared.Logic.SeasonView)
local Minimap = require(script.Parent.Minimap)
local Net = require(ReplicatedStorage.Shared.Net)
local NavBar = require(script.Parent.NavBar)
local SeasonButton = require(script.Parent.SeasonButton) -- S152b
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WaitingRow = require(script.Parent.WaitingRow)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local FULL_DOT = 11 -- a full backpack's red dot

export type MenuEntry = {
	id: string, -- window id
	icon: string,
	hotkey: string?, -- label shown on the button
	tooltipKey: string,
	badge: ((scope: Scope) -> Fusion.UsedAs<boolean>)?, -- S59: a mark on the button (HUD R02: the amber spark)
	-- audit R01 okno-umiejetnosci P2: a number on the button's amber badge (points waiting; nil / 0: the badge's spark)
	count: ((scope: Scope) -> Fusion.UsedAs<number?>)?,
	visible: ((use: Fusion.Use) -> boolean)?, -- S97: the button shows only while this is true (nil: always)
	art: string?, -- owner 2026-12-07: the picture (Logic/UiArt key; nil: UiArt.menu(id))
	open: (() -> ())?, -- owner 2026-12-07: what a click does (nil: opens the window `id`)
	-- start-R02 (Logic/HudReveal.view): the level the view waits for while it stands grey with a padlock (nil: usable)
	locked: ((use: Fusion.Use) -> number?)?,
}

-- start-R02 (merged 2026-12-16): the glyph, picture and name of a view that may stand locked (grey, 🔒, "Arena ·
-- poz. 20"); a click only says when it opens; a button that just appeared pulses with one sentence (UI/HudIntro).
local LOCK_GLYPH = "■" -- R02b: plain glyph until hudicons st_locked loads
local function lockedLevel(scope: Scope, entry: MenuEntry): Fusion.Computed<number?>?
	local locked = entry.locked
	if locked == nil then
		return nil
	end
	return scope:Computed(function(use): number?
		return locked(use)
	end)
end

-- What of Hud's props the belt reads (Hud.Props holds them all).
export type Props = {
	Menu: { MenuEntry },
	OpenWindow: (id: string) -> (),
	ShowWindow: (id: string) -> (),
	StopGuide: () -> (),
	IsOpen: (id: string) -> Fusion.Value<boolean>,
	LoginStatus: Fusion.UsedAs<LoginReward.Status?>,
	LoginBadge: Fusion.UsedAs<boolean>,
	OpenLogin: () -> (),
}

-- HUD R02 (P1, ~85% of the mock-up): the belt's icons (the touch size), their gap, the plate's padding round them and
-- the separator before the ☰; the belt is HudStack.ICON (52) tall like the zone that holds it.
-- Owner 2026-12-16 after testing R02 ("I want them bigger"): 48 (was MinTouch 44) inside the 52-tall belt.
-- Owner 2026-12-16: the metrics live in Logic/HudZones.BELT (its rows' room counts them); the separator gave its
-- place to the fold chevron.
local BELT = HudZones.BELT
local FIXED_CELLS = 2 -- the ☰ and the gear (a phone's drawer)
local ORDER_FOLD, ORDER_LIST, ORDER_GEAR = 900, 901, 902
local RIVET = 4
-- the minimap's room in the menu's list (Hud/Minimap's frame: the zone's width, the height HudStack.RIGHT_TOP counts)
local MINIMAP_H = HudStack.RIGHT_TOP - HudStack.MARGIN - HudStack.ICON - 2 * HudStack.GAP

-- Owner 2026-12-07 (Logic/HudBar): the bar's model, one per HUD. `pinned` is the account's bar (the click shows at once
-- and holds until the save comes back), `layout` what stands on the belt now (the pinned views the room holds, in
-- order), what the ☰ list holds (`rows`, in group order: `order`) and whether a phone's drawer shows its list button
-- (`more`); the room is the belt's on PC and a tablet (Logic/HudZones.menuSpace: never into the target band, the boss
-- bar or the minimap) and the drawer's cells on a phone. Owner 2026-12-09: `onBar2` is the second row's (under the
-- first, left of the minimap).
-- Owner 2026-12-16: `listed` is every view the ☰ list shows (the belt's too, each row with its "show on the belt"
-- switch), `rows` only the ones without a cell on the belt (the ☰'s count and a phone drawer's list button).
-- Owner 2026-12-16 (more pins, the fold): `cap` is how many pins the screen's rows hold (HudBar.limit of it is the
-- most a player may pin here), `hidden` the pinned views without a cell now (no room, or the belt is folded: the ☰
-- list dims their switch) and `folded` the saved fold (PC and a tablet; a phone's drawer is its own fold).
type BarLayout = {
	onBar: { [string]: number },
	onBar2: { [string]: number },
	rows: { string },
	listed: { string },
	pins: number,
	cap: number,
	hidden: { [string]: boolean },
	folded: boolean,
	order: { [string]: number },
	more: boolean,
}
type BarModel = {
	entries: { [string]: MenuEntry },
	pinned: Fusion.Computed<{ string }>,
	folded: Fusion.Computed<boolean>,
	layout: Fusion.Computed<BarLayout>,
	badges: { [string]: Fusion.UsedAs<boolean> },
	open: Fusion.Value<boolean>,
	listAt: Fusion.Value<UDim2?>,
	toggle: (id: string) -> (),
	fold: () -> (),
	activate: (entry: MenuEntry) -> (),
}

-- The ☰ list's order of a view: its group, then its place in HudBar.VIEWS.
local VIEW_INDEX: { [string]: number } = {}
for i, id in HudBar.VIEWS do
	VIEW_INDEX[id] = i
end
local function listOrder(id: string): number
	local group = HudBar.GROUP_OF[id]
	local g = if group then table.find(HudBar.GROUPS :: { string }, group) or #HudBar.GROUPS else #HudBar.GROUPS
	return g * 100 + (VIEW_INDEX[id] or 99)
end

local function barModel(scope: Scope, props: Props): BarModel
	local entries: { [string]: MenuEntry } = {}
	local badges: { [string]: Fusion.UsedAs<boolean> } = {}
	for _, entry in props.Menu do
		entries[entry.id] = entry
		if entry.badge then
			badges[entry.id] = entry.badge(scope)
		end
	end
	-- owner 2026-12-16: the saved record (HudBar.read: a bar saved before it reads as the default, once)
	local saved = State.Value({ "account", "settings", "hudBar" })
	local live = scope:Value(nil :: HudBar.Saved?)
	scope:Observer(saved):onChange(function()
		local now = Fusion.peek(live)
		if now and HudBar.sameSaved(now, Fusion.peek(saved)) then
			live:set(nil)
		end
	end)
	local record = scope:Computed(function(use): any
		local now = use(live)
		return if now then now else use(saved)
	end)
	local pinned = scope:Computed(function(use): { string }
		local list = HudBar.read(use(record))
		return list
	end)
	local folded = scope:Computed(function(use): boolean
		local _, isFolded = HudBar.read(use(record))
		return isFolded
	end)
	local function shown(use: Fusion.Use, id: string): boolean
		local entry = entries[id]
		if not entry or id == HudBar.GEAR then
			return false
		end
		local visible = entry.visible
		return visible == nil or visible(use)
	end
	local layout = scope:Computed(function(use): BarLayout
		local pins = HudBar.beltPins(use(pinned))
		local shownPins: { string } = {}
		for _, id in pins do
			if shown(use, id) then
				table.insert(shownPins, id)
			end
		end
		local size: Vector2 = use(Scale.HudSize)
		local phone = use(PhoneLayout.Compact)
		-- HUD R02: a tablet keeps its wider target band
		local touch = use(Device.Touch) == true
		local isFolded = use(folded)
		local row1, row2, rest, cap
		if phone then
			-- a phone's drawer: one grid of PHONE_SLOTS cells (the list button and the gear among them); the drawer
			-- is its own fold
			cap = HudBar.limit(HudBar.PHONE_SLOTS - FIXED_CELLS)
			isFolded = false
			row1, row2, rest = HudBar.split(shownPins, cap, 0)
		else
			-- owner 2026-12-16: up to BELT_MAX pins in the two rows the screen holds (HudZones.beltRows, the zones
			-- count the same), none while folded
			local cap1, cap2 = HudZones.beltRows(size.X, touch, nil, false)
			cap = cap1 + cap2
			if isFolded then
				cap1, cap2 = 0, 0
			end
			row1, row2, rest = HudBar.split(shownPins, cap1, cap2)
		end
		local hidden: { [string]: boolean } = {}
		for _, id in rest do
			hidden[id] = true
		end
		local onBar: { [string]: number } = {}
		for i, id in row1 do
			onBar[id] = i
		end
		local onBar2: { [string]: number } = {}
		for i, id in row2 do
			onBar2[id] = i
		end
		local rows = HudBar.dropdown(rest, pins, function(id: string): boolean
			return shown(use, id)
		end)
		local listed: { string } = {}
		local order: { [string]: number } = {}
		for _, id in HudBar.VIEWS do
			if shown(use, id) then
				table.insert(listed, id)
				order[id] = listOrder(id)
			end
		end
		return {
			onBar = onBar,
			onBar2 = onBar2,
			rows = rows,
			listed = listed,
			pins = #pins,
			cap = cap,
			hidden = hidden,
			folded = isFolded,
			order = order,
			more = #rows > 0,
		}
	end)
	-- owner 2026-12-16: the zones (UI/HudSlots: the belt's places) follow the shown pins and the fold
	scope:Observer(layout):onBind(function()
		local now = Fusion.peek(layout)
		HudSlots.Belt:set({ pins = now.pins, folded = now.folded })
	end)
	local open = scope:Value(false)
	local function save(nextBar: HudBar.Saved)
		live:set(nextBar)
		Net.Send("SetSetting", "hudBar", nextBar)
	end
	local function toggle(id: string)
		if id == HudBar.GEAR then
			return
		end
		local now = Fusion.peek(pinned)
		local cap = Fusion.peek(layout).cap
		local adding = not table.find(now, id)
		if adding and HudBar.full(now, cap) then
			-- owner 2026-12-16: the belt holds HudBar.BELT_MAX views (fewer where the screen's rows hold fewer)
			Toast.push(Text.now("hud.bar.full", { max = HudBar.limit(cap) }), "info", 4)
			return
		end
		-- a view put on a folded belt unfolds it, so the switch shows what it did
		save(HudBar.record(HudBar.toggle(now, id, cap), if adding then false else Fusion.peek(folded)))
	end
	local function fold()
		save(HudBar.record(Fusion.peek(pinned), not Fusion.peek(folded)))
	end
	local function activate(entry: MenuEntry)
		open:set(false)
		local locked = entry.locked
		local need = if locked then locked(Fusion.peek :: any) else nil
		if need then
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
		folded = folded,
		layout = layout,
		badges = badges,
		open = open,
		listAt = scope:Value(nil :: UDim2?),
		toggle = toggle,
		fold = fold,
		activate = activate,
	}
end

-- HUD R02 P2: the marks of the ☰ list's rows (how many hold something new).
local function listCount(scope: Scope, model: BarModel): Fusion.Computed<number>
	return scope:Computed(function(use): number
		local n = 0
		for _, id in use(model.layout).rows do
			local badge = model.badges[id]
			if badge and use(badge) == true then
				n += 1
			end
		end
		return n
	end)
end

-- HUD R02 (P1): a view's tooltip without the key its text names ("Backpack (B)" -> "Backpack"): IconButton's KeyInTip
-- adds the player's own key.
local function tipOf(scope: Scope, key: string): Fusion.Computed<string>
	return scope:Computed(function(use): string
		local text = Text.get(use, key)
		return (string.gsub(text, "%s*%([^()]*%)%s*$", ""))
	end)
end

local function openLayout()
	HudEditor.open()
end

-- Owner 2026-12-16: the belt's fold chevron, a narrow brass tab as tall as the icons; its tooltip says what it does.
local function foldButton(scope: Scope, model: BarModel): Instance
	local hovered = scope:Value(false)
	local button = scope:New("TextButton")({
		Name = "Fold",
		LayoutOrder = ORDER_FOLD,
		AutoButtonColor = false,
		Size = UDim2.fromOffset(BELT.fold, BELT.icon),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then 0.2 else 1
		end),
		Text = scope:Computed(function(use): string
			return if use(model.folded) then "‹" else "›"
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(hovered) then Theme.Brass.Bright else Theme.Brass.Light
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			model.fold()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- the separator's line, now the tab's edge towards the pins
			scope:New("Frame")({
				Name = "Line",
				Size = UDim2.new(0, 1, 1, -12),
				Position = UDim2.fromOffset(0, 6),
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Brass.Line,
				BackgroundTransparency = 0.3,
				Visible = scope:Computed(function(use): boolean
					return not use(model.folded)
				end),
			}),
		},
	}) :: TextButton
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			return Text.get(use, if use(model.folded) then "hud.bar.unfold" else "hud.bar.fold")
		end)
	)
	return button
end

-- The menu's buttons (one set on the belt, W29: another in the phone drawer; `after` runs after a click: the drawer
-- closes). Owner 2026-12-07: every view of Logic/HudBar, shown while it stands on the belt, in the bar's order; a right
-- click or a held touch pins or unpins. HUD R02: then the separator, the list button (☰ on the belt, ⋯ in a drawer)
-- and the gear, last and fixed.
local function menuButtons(
	scope: Scope,
	props: Props,
	model: BarModel,
	after: (() -> ())?,
	second: boolean?
): { Instance }
	-- the first row's buttons, or with `second` the second row's (owner 2026-12-09)
	local function placeOf(layout: BarLayout): { [string]: number }
		return if second then layout.onBar2 else layout.onBar
	end
	local inDrawer = after ~= nil
	local function activeOf(id: string): Fusion.UsedAs<boolean>
		-- FIX 2026-10-14: B's button stays lit for the backpack window itself (window id "character").
		if id == "inventory" then
			return scope:Computed(function(use): boolean
				return use(props.IsOpen("inventory")) or use(props.IsOpen("character"))
			end)
		elseif id == HudBar.GEAR then
			-- owner 2026-12-09: the gear ("menu") opens the settings window
			return props.IsOpen("settings")
		end
		return props.IsOpen(id)
	end
	local buttons = {}
	for _, entry in props.Menu do
		if entry.id == HudBar.GEAR then
			continue
		end
		local action = HudMenu.KEYS[entry.id]
		local need = lockedLevel(scope, entry)
		local tip = tipOf(scope, entry.tooltipKey)
		local countOf = if entry.count then entry.count(scope) else nil
		local urgent: Fusion.UsedAs<boolean>? = nil
		if entry.id == "inventory" then
			-- UI review 2, round 3: the backpack's own icon says how full it is (it was a second icon under the minimap)
			local free = BackpackSlots.free(scope)
			local name = tip
			countOf = scope:Computed(function(use): number?
				local n = use(free)
				return if BackpackSlots.shows(n) then n else nil
			end)
			urgent = scope:Computed(function(use): boolean
				return use(free) == 0
			end)
			tip = scope:Computed(function(use): string
				local n = use(free)
				if n == nil or not BackpackSlots.shows(n) then
					return use(name)
				end
				local line = if n == 0 then Text.get(use, "loot.slots.full") else Text.get(use, "loot.slots", { n = n })
				return `{use(name)}\n{line}`
			end)
		end
		local button = (
			IconButton(scope, {
				Name = entry.id,
				LayoutOrder = scope:Computed(function(use): number
					return placeOf(use(model.layout))[entry.id] or 0
				end),
				Size = if inDrawer then nil else UDim2.fromOffset(BELT.icon, BELT.icon),
				Icon = if need
					then scope:Computed(function(use): string
						return if use(need) then LOCK_GLYPH else entry.icon
					end)
					else entry.icon,
				ArtKey = if need
					then scope:Computed(function(use): string?
						return if use(need) then UiArt.hudIcon("st_locked") else entry.art or UiArt.menu(entry.id)
					end)
					else entry.art or UiArt.menu(entry.id), -- S119
				Hotkey = if action then Keybinds.Label(scope, action) else nil,
				KeyInTip = true,
				Tooltip = if need
					then scope:Computed(function(use): string
						local level = use(need)
						return if level
							then Text.get(use, "hud.locked", { name = use(tip), level = level })
							else use(tip)
					end)
					else tip,
				Active = activeOf(entry.id),
				Spark = model.badges[entry.id],
				Count = countOf,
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
		)
		if urgent then
			-- UI review 2, round 4: the belt's marks are a number or a dot; a full backpack's dot is red (its tooltip says so)
			scope:New("Frame")({
				Name = "FullDot",
				Parent = button,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(1, -3, 0, 3),
				Size = UDim2.fromOffset(FULL_DOT, FULL_DOT),
				BackgroundColor3 = Theme.Badge.Urgent,
				Visible = urgent,
				ZIndex = 6,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Iron.Surface, Thickness = Theme.Stroke.Thin }),
				},
			})
		end
		HudIntro.attach(scope, button, entry.id) -- start-R02
		table.insert(buttons, button)
	end
	if second then
		return buttons
	end
	if not inDrawer then
		-- owner 2026-12-16: the fold chevron between the pins and the fixed cells (it took the separator's place): "›"
		-- folds the belt to the chevron, the ☰ and the gear, "‹" unfolds it; the windows' keys work either way
		table.insert(buttons, foldButton(scope, model))
	end
	local count = listCount(scope, model)
	table.insert(
		buttons,
		IconButton(scope, {
			Name = "More",
			LayoutOrder = ORDER_LIST,
			Size = if inDrawer then nil else UDim2.fromOffset(BELT.icon, BELT.icon),
			Icon = if inDrawer then "⋯" else "≡",
			ArtKey = UiArt.hudIcon(if inDrawer then "more" else "drawer"),
			Tooltip = Text.T(scope, "hud.bar.more"),
			Active = model.open,
			-- UI review 2: a dot, the number stays with the skills' free points alone
			Spark = scope:Computed(function(use): boolean
				return use(count) > 0
			end),
			-- on the belt always (the gear's neighbour); in a drawer while its list holds anything
			Visible = if inDrawer
				then scope:Computed(function(use): boolean
					return use(model.layout).more
				end)
				else nil,
			OnClick = function()
				local wasOpen = Fusion.peek(model.open)
				if after then
					after()
				end
				model.open:set(not wasOpen)
			end,
		})
	)
	local gear = model.entries[HudBar.GEAR]
	if gear then
		local action = HudMenu.KEYS[gear.id]
		table.insert(
			buttons,
			IconButton(scope, {
				Name = gear.id,
				LayoutOrder = ORDER_GEAR,
				Size = if inDrawer then nil else UDim2.fromOffset(BELT.icon, BELT.icon),
				Icon = gear.icon,
				ArtKey = gear.art or UiArt.menu(gear.id),
				Hotkey = if action then Keybinds.Label(scope, action) else nil,
				KeyInTip = true,
				Tooltip = Text.T(scope, gear.tooltipKey),
				Active = activeOf(gear.id),
				OnClick = function()
					model.activate(gear)
					if after then
						after()
					end
				end,
			})
		)
	end
	return buttons
end

-- Owner 2026-12-07: the list of the views without a cell on the belt (HUD R02: under the ☰, grouped with a heading per
-- group; icon, name, key, an amber spark for something new and a pin): a click opens the view, a right click, a held
-- touch or the pin pins or unpins it. Under the belt's right end on PC and a tablet, left of the drawer's button on a
-- phone; it scrolls where the screen is short.
-- Owner 2026-12-16: the row's "show on the belt" switch (`pin` wide, a `track` x `knob` toggle) instead of a rivet.
local DROPDOWN = table.freeze({ w = 280, row = 36, head = 22, pad = 6, hint = 24, pin = 46, track = 36, knob = 14 })
-- HUD R02 (R02-PLAN §5): the "HUD layout" entry (UI/Screens/HudEditor), the dropdown's last row and a drawer cell
local LAYOUT_ORDER = 1000
local LAYOUT_GLYPH = "▣"

-- The dropdown's "HUD layout" row: icon and name like the views' rows, a click opens the layout mode.
local function layoutRow(scope: Scope, model: BarModel): Instance
	local hovered = scope:Value(false)
	return scope:New("TextButton")({
		Name = "HudLayout",
		AutoButtonColor = false,
		Text = "",
		Size = UDim2.new(1, 0, 0, DROPDOWN.row),
		LayoutOrder = LAYOUT_ORDER,
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then 0 else 1
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			model.open:set(false)
			openLayout()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			ArtIcon(scope, {
				Key = UiArt.hudIcon("layout"),
				Glyph = LAYOUT_GLYPH,
				GlyphColor = Theme.Iron.Heading,
				ImageScale = 0.8,
				Position = UDim2.fromOffset(4, 4),
				Size = UDim2.fromOffset(DROPDOWN.row - 8, DROPDOWN.row - 8),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
			scope:New("TextLabel")({
				Name = "Label",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.row + 2, 0),
				Size = UDim2.new(1, -DROPDOWN.row - 8, 1, 0),
				Text = Text.T(scope, "menu.hudLayout"),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- HUD R02: a group's heading in the list, shown while any of its views is listed.
local function groupHead(scope: Scope, model: BarModel, group: string, index: number): Instance
	return scope:New("TextLabel")({
		Name = `Group_{group}`,
		LayoutOrder = index * 100,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, DROPDOWN.head),
		Text = Text.T(scope, `hud.bar.group.{group}`),
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Tiny,
		TextColor3 = Theme.Brass.Light,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Bottom,
		Visible = scope:Computed(function(use): boolean
			for _, id in use(model.layout).listed do
				if HudBar.GROUP_OF[id] == group then
					return true
				end
			end
			return false
		end),
		[Children] = scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingBottom = UDim.new(0, 2) }),
	})
end

local function dropdownRow(scope: Scope, model: BarModel, entry: MenuEntry): Instance
	local action = HudMenu.KEYS[entry.id]
	local need = lockedLevel(scope, entry)
	local isLocked = scope:Computed(function(use): boolean
		return need ~= nil and use(need) ~= nil
	end)
	local rowTip = tipOf(scope, entry.tooltipKey)
	local hovered = scope:Value(false)
	local pinnedNow = scope:Computed(function(use): boolean
		return table.find(use(model.pinned), entry.id) ~= nil
	end)
	local swallow: (() -> boolean)? = nil
	local pin = scope:New("TextButton")({
		Name = "Pin",
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -2, 0.5, 0),
		Size = UDim2.fromOffset(DROPDOWN.pin, DROPDOWN.row),
		BackgroundTransparency = 1,
		Text = "",
		[OnEvent("Activated")] = function()
			model.toggle(entry.id)
		end,
		-- owner 2026-12-16: a switch "show on the belt": amber with the knob right while pinned, iron with the knob left
		-- while not, dimmed while the belt is full
		[Children] = scope:New("Frame")({
			Name = "Track",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromOffset(DROPDOWN.track, DROPDOWN.knob + 6),
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(pinnedNow) then Theme.Accent.Base else Theme.Iron.Sunken
			end),
			BackgroundTransparency = scope:Computed(function(use): number
				-- owner 2026-12-16: dimmed too while pinned without a cell now (no room here, or the belt folded)
				local layout = use(model.layout)
				if use(pinnedNow) then
					return if layout.hidden[entry.id] then 0.5 else 0
				end
				return if layout.pins >= HudBar.limit(layout.cap) then 0.6 else 0
			end),
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = 1,
					Color = scope:Computed(function(use): Color3
						return if use(pinnedNow) then Theme.Brass.Bright else Theme.Iron.Border
					end),
				}),
				scope:New("Frame")({
					Name = "Knob",
					AnchorPoint = scope:Computed(function(use): Vector2
						return if use(pinnedNow) then Vector2.new(1, 0.5) else Vector2.new(0, 0.5)
					end),
					Position = scope:Computed(function(use): UDim2
						return if use(pinnedNow) then UDim2.new(1, -3, 0.5, 0) else UDim2.new(0, 3, 0.5, 0)
					end),
					Size = UDim2.fromOffset(DROPDOWN.knob, DROPDOWN.knob),
					BackgroundColor3 = scope:Computed(function(use): Color3
						return if use(pinnedNow) then Theme.Brass.Bright else Theme.Iron.TextMuted
					end),
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}),
			},
		}),
	}) :: TextButton
	Tooltip.attach(
		scope,
		pin :: GuiObject,
		scope:Computed(function(use): string
			local layout = use(model.layout)
			if use(pinnedNow) and layout.hidden[entry.id] and not layout.folded then
				return Text.get(use, "hud.bar.noRoom")
			end
			return Text.get(use, if use(pinnedNow) then "hud.bar.unpin" else "hud.bar.pin")
		end)
	)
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
			return use(model.layout).order[entry.id] or 0
		end),
		Visible = scope:Computed(function(use): boolean
			return use(model.layout).order[entry.id] ~= nil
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
					return if use(isLocked) then UiArt.hudIcon("st_locked") else entry.art or UiArt.menu(entry.id)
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
				Size = UDim2.new(1, -DROPDOWN.row - 2 - DROPDOWN.pin - 56, 1, 0),
				Text = scope:Computed(function(use): string
					local name = use(rowTip)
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
			-- HUD R02 P2: something new inside: an amber spark (no red "!")
			ArtIcon(scope, {
				Name = "Badge",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -DROPDOWN.pin - 40, 0.5, 0),
				Size = UDim2.fromOffset(16, 16),
				Key = UiArt.hudIcon("fx_sparkle"),
				Glyph = "✽",
				GlyphColor = Theme.Badge.New,
				GlyphStroke = 0.2,
				Label = {
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					TextStrokeColor3 = Theme.Shade,
				},
				Visible = model.badges[entry.id] or false,
			}),
			scope:New("TextLabel")({
				Name = "Key",
				BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -DROPDOWN.pin - 4, 0, 0),
				Size = UDim2.fromOffset(34, DROPDOWN.row),
				Text = if action then Keybinds.Label(scope, action) else "",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			pin,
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
		if entry.id ~= HudBar.GEAR then
			table.insert(rows, dropdownRow(scope, model, entry))
		end
	end
	for i, group in HudBar.GROUPS do
		table.insert(rows, groupHead(scope, model, group, i))
	end
	local compact = PhoneLayout.Compact
	local barRight = HudSlots.point(scope, "menuBar", 1, 0)
	-- PC and a tablet: under the belt's right end (where the player put it: model.listAt, measured on opening); a
	-- phone: left of the drawer's button, top-aligned with it
	local position = scope:Computed(function(use): UDim2
		if use(compact) then
			local place = use(PhoneLayout.Places).menuToggle
			local xs, xo, ys, yo = PhoneHud.udim(place)
			return UDim2.new(xs, xo - place.w - Theme.Padding.Small, ys, yo)
		end
		local at = use(model.listAt)
		if at then
			return at
		end
		local right: UDim2 = use(barRight)
		return UDim2.fromOffset(right.X.Offset, HudStack.MARGIN + HudStack.ICON + Theme.Padding.Tiny)
	end)
	local height = scope:Computed(function(use): number
		local size: Vector2 = use(Scale.HudSize)
		local layout = use(model.layout)
		local groups: { [string]: boolean } = {}
		local heads = 0
		for _, id in layout.listed do
			local group = HudBar.GROUP_OF[id]
			if group and not groups[group] then
				groups[group] = true
				heads += 1
			end
		end
		local want = DROPDOWN.hint + heads * DROPDOWN.head + (#layout.listed + 1) * DROPDOWN.row + 2 * DROPDOWN.pad
		local top: UDim2 = use(position)
		return math.max(DROPDOWN.row * 2, math.min(want, size.Y - math.max(0, top.Y.Offset) - HudStack.MARGIN))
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
			return use(model.open) and (use(compact) or use(covered) ~= true)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Thin }),
			scope:New("TextLabel")({
				Name = "Hint",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.pad + 4, DROPDOWN.pad),
				Size = UDim2.new(1, -2 * DROPDOWN.pad - 8, 0, DROPDOWN.hint - 4),
				-- owner 2026-12-16: what the switch does and how many places the belt has left
				Text = scope:Computed(function(use): string
					local layout = use(model.layout)
					local args = { n = layout.pins, max = HudBar.limit(layout.cap) }
					return Text.get(use, if layout.folded then "hud.bar.hintFolded" else "hud.bar.hint", args)
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Tiny,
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
					layoutRow(scope, model),
				},
			}),
		},
	})
end

-- Owner 2026-12-09: the bar's second row, under the first and left of the minimap (Logic/HudZones.menuSpace2), on PC
-- and a tablet, only while the player pinned more than the belt holds; like the first it steps out of sight under an
-- open window.
local function secondRow(scope: Scope, props: Props, model: BarModel): Instance
	local minimapAt = HudSlots.point(scope, "minimap", 0, 0)
	local row2 = scope:New("Frame")({
		Name = "Row2",
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			local at: UDim2 = use(minimapAt)
			return UDim2.fromOffset(at.X.Offset - Theme.Padding.Small, at.Y.Offset)
		end),
		Size = UDim2.fromOffset(0, BELT.icon),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, BELT.gap),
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

-- HUD R02 (P1): a brass rivet in a corner of the belt's plate.
local function rivet(scope: Scope, x: number, y: number): Instance
	return scope:New("Frame")({
		Name = "Rivet",
		AnchorPoint = Vector2.new(x, y),
		Position = UDim2.new(x, if x == 0 then 2 else -2, y, if y == 0 then 2 else -2),
		Size = UDim2.fromOffset(RIVET, RIVET),
		BackgroundColor3 = Theme.Brass.Frame,
		ZIndex = 2,
		[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
	})
end

-- A full-layer holder (no input of its own): a HUD element bound to the player's layout stands in a GuiObject of the
-- layer (UI/HudSlots.bind measures its parent), not in the belt's Folder.
local function holder(scope: Scope, name: string, child: Instance): Instance
	return scope:New("Frame")({
		Name = name,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Active = false,
		[Children] = child,
	})
end

local function menu(scope: Scope, props: Props, model: BarModel): (Instance, Instance, Instance, Instance, Instance)
	local buttons = menuButtons(scope, props, model)
	-- HUD R02 (P1): the forged belt: the buttons on an iron plate with a brass rim and corner rivets; the rivets stand
	-- outside the list (a list lays out every child)
	local row = scope:New("Frame")({
		Name = "Row",
		Size = UDim2.fromScale(0, 1),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, BELT.gap),
			}),
			-- the rivets sit in the padding's corners
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, BELT.pad),
				PaddingRight = UDim.new(0, BELT.pad),
			}),
			buttons :: any,
		},
	})
	local belt = scope:New("Frame")({
		Name = "Belt",
		AnchorPoint = Vector2.new(1, 0),
		Position = HudSlots.point(scope, "menuBar", 1, 0),
		Size = UDim2.fromOffset(0, HudStack.ICON),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Frame,
				Transparency = 0.2,
			}),
			scope:New("UIGradient")({
				Rotation = 90,
				Transparency = NumberSequence.new(0, 0.15),
			}),
			row,
			rivet(scope, 0, 0),
			rivet(scope, 1, 0),
			rivet(scope, 0, 1),
			rivet(scope, 1, 1),
		},
	}) :: Frame
	-- UI plan phase 2: the belt steps out of sight under an open window (UI/HudCover); the menu's list keeps its room
	local covered = HudCover.covered(scope, belt)
	local function refreshBelt()
		belt.Visible = not Fusion.peek(PhoneLayout.Compact) and not Fusion.peek(covered)
	end
	scope:Observer(covered):onBind(function()
		refreshBelt()
		-- owner 2026-12-07: a window over the belt closes its list (a phone's drawer keeps it)
		if Fusion.peek(covered) and not Fusion.peek(PhoneLayout.Compact) then
			model.open:set(false)
		end
	end)
	scope:Observer(PhoneLayout.Compact):onBind(refreshBelt)
	-- the list opens under the belt where it stands now (the player may have moved it)
	scope:Observer(model.open):onChange(function()
		if not Fusion.peek(model.open) or Fusion.peek(PhoneLayout.Compact) then
			return
		end
		local rect = HudSlots.rectOf(belt)
		model.listAt:set(if rect then UDim2.fromOffset(rect.right, rect.bottom + Theme.Padding.Tiny) else nil)
	end)
	HudSlots.bind(scope, "menuBar", belt)

	-- the minimap on its own (HUD element "minimap"), where the menu's list keeps its room
	local minimap = Minimap(scope, {
		ShowWindow = props.ShowWindow,
		Position = PhoneLayout.Position(scope, "minimap", HudSlots.point(scope, "minimap", 1, 0)),
		AnchorPoint = PhoneLayout.Anchor(scope, "minimap", Vector2.new(1, 0)),
	})
	HudSlots.bind(scope, "minimap", minimap :: GuiObject)

	local root = scope:New("Frame")({
		Name = "Menu",
		AnchorPoint = Vector2.new(1, 0),
		-- W29: on a phone in landscape only the scaled minimap's room and the guide bar (the buttons are in the drawer)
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
			-- the belt's room (HudStack.RIGHT_TOP counts one row), none on a phone
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 1,
				Visible = PhoneLayout.Pick(scope, false, true),
				Size = UDim2.fromOffset(HudZones.MINIMAP_W, HudStack.ICON),
				BackgroundTransparency = 1,
			}),
			-- the minimap's room (scaled like it on a phone)
			scope:New("Frame")({
				Name = "MinimapRoom",
				LayoutOrder = 2,
				Size = UDim2.fromOffset(HudZones.MINIMAP_W, MINIMAP_H),
				BackgroundTransparency = 1,
				[Children] = PhoneLayout.UIScale(scope, "minimap"),
			}),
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
				BackpackShown = scope:Computed(function(use): boolean
					local layout = use(model.layout)
					return layout.onBar.inventory ~= nil or layout.onBar2.inventory ~= nil
				end),
			}),
		},
	}) :: Frame
	-- Studio check 2026-10-31: the PC column starts under the menu's real bottom edge (UI/HudSlots.MenuBottom)
	HudSlots.SetMenu(scope, root)
	return root,
		holder(scope, "BeltLayer", belt),
		holder(scope, "MinimapLayer", minimap),
		dropdown(scope, props, model, covered),
		secondRow(scope, props, model)
end

-- W29: the menu on a phone in landscape: a button left of the minimap opens the menu's buttons (and the login reward
-- and the season pass, which have no room on the HUD there) as a drawer under it. UI plan phase 1: the same six
-- buttons as the PC bar (the other windows are tiles behind its ≡), the login reward and the season pass only while a
-- reward waits; the drawer's button shows "!" while any of its buttons does. HUD R02 P2: the drawer's button counts
-- what waits inside (sparks of its views and of its list, the login reward, the season pass's rewards).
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
	table.insert(
		cells,
		IconButton(scope, {
			Name = "HudLayout",
			LayoutOrder = DRAWER_EXTRA + 2,
			Icon = LAYOUT_GLYPH,
			ArtKey = UiArt.hudIcon("layout"), -- R02 ikony: its own sign (it was a second gear beside the settings')
			Tooltip = Text.T(scope, "menu.hudLayout"),
			OnClick = function()
				close()
				openLayout()
			end,
		})
	)
	-- what waits behind the drawer's button (owner 2026-12-07: the views in the drawer and in its list)
	local hidden = listCount(scope, model)
	local seasonCount = scope:Computed(function(use): number
		return SeasonView.claimCount(use(SeasonState.View))
	end)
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
			ArtKey = UiArt.hudIcon("menu"), -- R02 ikony: the three bars (drawer = the list with dots, in the belt)
			Tooltip = Text.T(scope, "hud.menuDrawer"),
			Position = PhoneLayout.Position(scope, "menuToggle", UDim2.new()),
			AnchorPoint = PhoneLayout.Anchor(scope, "menuToggle", Vector2.zero),
			Size = UDim2.fromOffset(toggle.w, toggle.h),
			Active = open,
			Count = scope:Computed(function(use): number
				local n = use(hidden) + use(seasonCount)
				if use(props.LoginBadge) == true then
					n += 1
				end
				for id in use(model.layout).onBar do
					local badge = model.badges[id]
					if badge and use(badge) == true then
						n += 1
					end
				end
				return n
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

local function MenuBelt(scope: Scope, props: Props): Instance
	-- owner 2026-12-07: the HUD bar's pinned views and its "⋯" dropdown (Logic/HudBar)
	local model = barModel(scope, props)
	local menuRoot, beltLayer, minimapLayer, barDropdown, barRow2 = menu(scope, props, model)
	return scope:New("Folder")({
		Name = "MenuBelt",
		[Children] = {
			menuRoot,
			minimapLayer,
			beltLayer,
			barRow2,
			drawer(scope, props, model) :: any,
			barDropdown,
		},
	})
end

return MenuBelt
