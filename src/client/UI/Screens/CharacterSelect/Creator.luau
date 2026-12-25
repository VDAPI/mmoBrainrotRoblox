--!strict
-- "Nowy bohater": the character creator (2026-12-23, docs/zespol/kreator/okno/OKNO.md, accepted by the owner). A
-- wooden window with two boards, the same on PC, a tablet and a phone (only tighter there; owner 2026-12-23); every
-- part stands where Logic/LookLayout puts it.
--   * the left board: the four classes (a picture and a name; a phone shows the picked one's name over the figure),
--     their (i) with how the class plays, its three bars and the description; "Strój gry | Mój awatar" (owner
--     2026-12-11's switch, the account's setting robloxAvatar); the hero with the class's starting weapon
--     (Components/LookPreview) with "Losuj", "Cofnij", the attack and the half turn over it;
--   * the right board: five simple outfits of the class (owner 2026-12-24, Data/StarterOutfits), the face, the hair, the
--     beard, the extras and the body (Components/LookPicker);
--   * the wood under them: the name with its status inside the field (checking, free, the error), the dice (a free
--     name rolled by the server, CharacterService "SuggestName") and "Utwórz i graj" (the new character enters the
--     world at once: props.OnCreated). "‹ Wróć" stands in the title band.
-- Each class starts in its own look (Data/ClassIntro.look; a look the player has not touched follows the class picked)
-- and in the outfit the account wears on that class. A paid look choice at "Utwórz i graj" asks "Remove the paid options and create?" [Yes] [Buy] (Buy shows the choice's tab, where
-- its price stands).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassIntro = require(ReplicatedStorage.Shared.Data.ClassIntro)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookPicker = require(script.Parent.Parent.Parent.Components.LookPicker)
local LookPreview = require(script.Parent.Parent.Parent.Components.LookPreview)
local NameRules = require(ReplicatedStorage.Shared.Logic.NameRules)
local Net = require(ReplicatedStorage.Shared.Net)
local RectPlace = require(script.Parent.Parent.Parent.RectPlace)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local StarterOutfits = require(ReplicatedStorage.Shared.Data.StarterOutfits)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Window = require(script.Parent.Parent.Parent.Components.Window)
local Wood = require(script.Parent.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Rect = LookLayout.Rect

export type Props = {
	Slot: number,
	-- after a successful creation: the new character's name (the screen enters the world with it)
	OnCreated: (name: string) -> (),
	OnBack: () -> (),
	ShowModal: (spec: any) -> (),
	Preview: ((model: Model, skillId: string) -> ())?,
}

local CHECK_DELAY = 0.45
local AVATAR_FOLDER = "VaelCreatorAvatars" -- CharacterService's figures of the players' own avatars
local AVATAR_WAIT = 10 -- seconds the figure may take to replicate after the server built it
local EMBLEM, EMBLEM_COMPACT = 40, 42
local SWITCH, SWITCH_ON = 36, 30 -- the drawn switch and its lit half; the target is the layout's `hit`

-- Name error messages carry the configured limits.
local NAME_ARGS = { min = Config.CharacterName.MinLength, max = Config.CharacterName.MaxLength }

-- P9: the class's starting look (Data/ClassIntro over ClassLooks.DEFAULT_LOOK); a hairstyle the place cannot show
-- falls back to the default one.
local function classLook(classId: string): any
	local intro = ClassIntro.get(classId)
	local merged = table.clone(ClassLooks.DEFAULT_LOOK) :: any
	if intro then
		for field, id in intro.look do
			merged[field] = id
		end
	end
	if not AvatarBuild.hairAvailable(merged.hair) then
		merged.hair = (ClassLooks.DEFAULT_LOOK :: any).hair
	end
	return CharacterLook.normalize(merged)
end

-- "■■■□□"
local function barText(value: number): string
	return string.rep("■", value) .. string.rep("□", ClassIntro.BAR_MAX - value)
end

-- The (i) beside the classes: how the picked one plays, the three bars and the description.
local function infoText(use: Fusion.Use, class: Classes.ClassDef): string
	local lines = { Text.get(use, `class.{class.id}.play`) }
	local intro = ClassIntro.get(class.id)
	if intro then
		for _, bar in ClassIntro.BARS do
			local value = (intro.bars :: any)[bar] :: number
			table.insert(lines, `{Text.get(use, `charSelect.create.bar.{bar}`)} {barText(value)}`)
		end
	end
	table.insert(lines, Text.get(use, class.descKey))
	return table.concat(lines, "\n")
end

local function classButton(
	scope: Scope,
	class: Classes.ClassDef,
	index: number,
	selected: Fusion.Value<string>,
	layout: Fusion.StateObject<LookLayout.Window>
): Instance
	local isSelected = scope:Computed(function(use): boolean
		return use(selected) == class.id
	end)
	local hovered = scope:Value(false)
	local named = scope:Computed(function(use): boolean
		return use(layout).classNames
	end)
	local at, extent = RectPlace.new(scope, function(use): Rect
		return use(layout).classes[index]
	end)
	local button = scope:New("TextButton")({
		Name = class.id,
		Position = at,
		Size = extent,
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(isSelected) then
				return Theme.mix(Theme.Paper.Raised, Theme.Paper.Border, 0.3)
			end
			return if use(hovered) then Theme.Paper.Raised else Theme.Paper.Surface
		end),
		ZIndex = 3,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			selected:set(class.id)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = scope:Computed(function(use): Color3
					return if use(isSelected) then Theme.Accent.Top else Theme.Paper.Rule
				end),
			}),
			Wood.stoneLight(scope),
			ArtIcon(scope, {
				Key = UiArt.classEmblem(class.id),
				Glyph = class.icon,
				GlyphColor = Theme.readable(class.color, "iron"),
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 5),
				Size = scope:Computed(function(use): UDim2
					local side = if use(named) then EMBLEM else EMBLEM_COMPACT
					return UDim2.fromOffset(side, side)
				end),
				Transparency = scope:Computed(function(use): number
					return if use(isSelected) or use(hovered) then 0 else 0.35
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
			}) :: any,
			scope:New("TextLabel")({
				Name = "ClassName",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 2, 1, -4),
				Size = UDim2.new(1, -4, 0, 20),
				BackgroundTransparency = 1,
				Visible = named,
				Text = Text.T(scope, class.nameKey),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(isSelected) then Theme.Paper.Heading else Theme.Paper.TextMuted
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			-- the picked one's amber edge
			scope:New("Frame")({
				Name = "Mark",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 3),
				BackgroundColor3 = Wood.Tokens.Amber,
				BorderSizePixel = 0,
				Visible = isSelected,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
			}),
		},
	}) :: GuiObject
	Tooltip.attach(scope, button, Text.T(scope, class.nameKey))
	return button
end

-- "Strój gry | Mój awatar": one pill, a touch target round each half.
local function avatarSwitch(
	scope: Scope,
	layout: Fusion.StateObject<LookLayout.Window>,
	avatarOn: Fusion.Value<boolean>,
	set: (on: boolean) -> ()
): Instance
	local at, extent = RectPlace.new(scope, function(use): Rect
		return use(layout).switch :: Rect
	end)
	local keys = { "charSelect.create.outfitGame", "charSelect.create.outfitAvatar" }
	local half = scope:Computed(function(use): number
		local widest = 0
		for _, key in keys do
			local words = Text.get(use, key)
			widest = math.max(widest, TextMeasure.width(use, words, Theme.Fonts.BodyBold, Theme.TextSize.Small))
		end
		return math.min(widest + 38, math.floor(use(extent).X.Offset / 2))
	end)
	local halves: { Instance } = {}
	for i, key in keys do
		local lit = scope:Computed(function(use): boolean
			return use(avatarOn) == (i == 2)
		end)
		table.insert(
			halves,
			scope:New("TextButton")({
				Name = if i == 1 then "GameOutfit" else "MyAvatar",
				AnchorPoint = Vector2.new(if i == 1 then 1 else 0, 0),
				Position = UDim2.fromScale(0.5, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(half), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = "",
				ZIndex = 2,
				[OnEvent("Activated")] = function()
					set(i == 2)
				end,
				[Children] = {
					scope:New("TextLabel")({
						Name = "Label",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.new(1, -6, 0, SWITCH_ON),
						BackgroundColor3 = Theme.mix(Theme.Paper.Raised, Theme.Paper.Border, 0.3),
						BackgroundTransparency = scope:Computed(function(use): number
							return if use(lit) then 0 else 1
						end),
						Text = Text.T(scope, key),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(lit) then Theme.Paper.Heading else Theme.Paper.TextMuted
						end),
						TextTruncate = Enum.TextTruncate.AtEnd,
						ZIndex = 2,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = Theme.Accent.Top,
								Transparency = scope:Computed(function(use): number
									return if use(lit) then 0.4 else 1
								end),
							}),
						},
					}),
				},
			})
		)
	end
	return scope:New("Frame")({
		Name = "AvatarSwitch",
		Position = at,
		Size = extent,
		BackgroundTransparency = 1,
		ZIndex = 5,
		[Children] = {
			scope:New("Frame")({
				Name = "Groove",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(2 * use(half), SWITCH)
				end),
				BackgroundColor3 = Theme.Paper.Sunken,
				ZIndex = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
				},
			}),
			halves :: any,
		},
	})
end

local function Creator(scope: Scope, props: Props): Instance
	local frame = LookPicker.frame(scope, true)
	local layout = frame.layout
	local selected = scope:Value(Classes.order[1] :: string)
	local name = scope:Value("")
	local errorKey = scope:Value(nil :: string?)
	local checking = scope:Value(false)
	local busy = scope:Value(false)
	local rolling = scope:Value(false)
	local checkToken = 0
	-- P9: the class's own starting look; it follows the class picked until the player changes it
	local defaultLook = scope:Computed(function(use): any
		return classLook(use(selected))
	end)
	local look = scope:Value(Fusion.peek(defaultLook))
	local shownDefault = Fusion.peek(defaultLook)
	-- owner 2026-12-24: the outfit. An outfit is worn by the account's whole class (CosmeticService), so it starts as what that
	-- class wears now; "" = one that is not a starting outfit, left alone until the player picks another
	local account = State.Value({ "account", "cosmetics" })
	local function wornOutfit(classId: string): string?
		local sex = CharacterLook.fitOf(Fusion.peek(look))
		return CharacterLook.outfitOf({ cosmetics = Fusion.peek(account) }, classId, sex)
	end
	local function startOutfit(classId: string): string
		local starter = StarterOutfits.byCosmetic(classId, wornOutfit(classId))
		return if starter then starter.id else ""
	end
	local outfit = scope:Value(startOutfit(Fusion.peek(selected)))
	scope:Observer(selected):onChange(function()
		outfit:set(startOutfit(Fusion.peek(selected)))
	end)
	scope:Observer(defaultLook):onChange(function()
		local now = Fusion.peek(defaultLook)
		if CharacterLook.same(Fusion.peek(look), shownDefault) then
			look:set(now)
		end
		shownDefault = now
	end)
	local tab = scope:Value("outfit")

	-- P6 (owner 2026-12-11): the account's switch "my Roblox avatar / the game's outfit", shown at once (the server
	-- confirms through the replicated setting)
	local avatarSetting = State.Value({ "account", "settings", "robloxAvatar" })
	local avatarOn = scope:Value(Fusion.peek(avatarSetting) == true)
	scope:Observer(avatarSetting):onChange(function()
		avatarOn:set(Fusion.peek(avatarSetting) == true)
	end)
	local avatarFigure = scope:Value(nil :: Model?)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local asking = false
	local function fetchAvatar()
		if asking or Fusion.peek(avatarFigure) then
			return
		end
		asking = true
		task.spawn(function()
			local ok, err = Net.Invoke("AvatarPreview")
			local figure: Model? = nil
			if ok then
				local folder = ReplicatedStorage:WaitForChild(AVATAR_FOLDER, AVATAR_WAIT)
				local found = folder and folder:WaitForChild(tostring(Players.LocalPlayer.UserId), AVATAR_WAIT)
				figure = if found and found:IsA("Model") then found else nil
			end
			asking = false
			if not alive then
				return
			end
			if figure then
				avatarFigure:set(figure)
			elseif Fusion.peek(avatarOn) then
				Toast.push(Text.now(if ok then "charSelect.create.avatarFailed" else err or "error.internal"), "error")
			end
		end)
	end
	if Fusion.peek(avatarOn) then
		fetchAvatar()
	end
	local function setAvatar(on: boolean)
		if Fusion.peek(avatarOn) == on then
			return
		end
		Sounds.play("click")
		avatarOn:set(on)
		Net.Send("SetSetting", "robloxAvatar", on)
		if on then
			fetchAvatar()
		end
	end

	local localValid = scope:Computed(function(use): boolean
		return (NameRules.validate(use(name)))
	end)

	-- Live validation: shape errors right away, availability from the server after a pause.
	scope:Observer(name):onChange(function()
		checkToken += 1
		local token = checkToken
		local text = Fusion.peek(name)
		if text == "" then
			errorKey:set(nil)
			checking:set(false)
			return
		end
		local ok, reason = NameRules.validate(text)
		if not ok then
			errorKey:set(NameRules.errorKey(reason :: string))
			checking:set(false)
			return
		end
		errorKey:set(nil)
		checking:set(true)
		task.delay(CHECK_DELAY, function()
			if token ~= checkToken then
				return
			end
			local available, err = Net.Invoke("CheckName", text)
			if token ~= checkToken then
				return
			end
			checking:set(false)
			errorKey:set(if available then nil else err)
		end)
	end)

	-- P4: a free name rolled by the server
	local function roll()
		if Fusion.peek(rolling) or Fusion.peek(busy) then
			return
		end
		Sounds.play("click")
		rolling:set(true)
		task.spawn(function()
			local ok, err, result = Net.Invoke("SuggestName")
			if not alive then
				return
			end
			rolling:set(false)
			if ok and type(result) == "string" then
				name:set(result)
			else
				Sounds.play("error")
				Toast.push(Text.now(if type(err) == "string" then err else "error.internal"), "error")
			end
		end)
	end

	local owned = State.Value({ "account", "cosmetics", "owned" })
	local canCreate = scope:Computed(function(use): boolean
		return use(localValid) and not use(busy) and use(errorKey) == nil
	end)

	local function send()
		local text = Fusion.peek(name)
		busy:set(true)
		task.spawn(function()
			local picked = CharacterLook.normalize(Fusion.peek(look)) :: any
			local wire = CharacterLook.toWire(picked) :: any
			local starter = StarterOutfits.get(Fusion.peek(outfit))
			wire.n += 1
			wire[wire.n] = if starter then starter.id else nil
			local ok, err =
				Net.Invoke("CreateCharacter", props.Slot, Fusion.peek(selected), text, table.unpack(wire, 1, wire.n))
			if not alive then
				return
			end
			if ok then
				props.OnCreated(text) -- stays busy: the screen enters the world now
			else
				busy:set(false)
				Sounds.play("error")
				errorKey:set(err or "error.internal")
			end
		end)
	end

	local function create()
		if not Fusion.peek(canCreate) then
			return
		end
		-- P7 (owner 2026-12-07: paid choices stay): a paid choice not owned asks to take it off or to buy it
		local locked = CharacterLook.locked(Fusion.peek(look), Fusion.peek(owned) or {})
		if #locked == 0 then
			send()
			return
		end
		Sounds.play("error")
		props.ShowModal({
			Title = Text.now("charSelect.create.paid.title"),
			Message = Text.now("charSelect.create.paid.message"),
			ConfirmText = Text.now("charSelect.create.paid.yes"),
			CancelText = Text.now("charSelect.create.paid.buy"),
			OnConfirm = function(_text: string): (boolean, string?)
				local stripped = table.clone(CharacterLook.normalize(Fusion.peek(look))) :: any
				local base = Fusion.peek(defaultLook) :: any
				local fallback = ClassLooks.DEFAULT_LOOK :: any
				for _, lock in CharacterLook.locked(stripped, Fusion.peek(owned) or {}) do
					stripped[lock.field] = base[lock.field] or fallback[lock.field]
				end
				stripped.hairColor = CharacterLook.fitHairColor(stripped.hair, stripped.hairColor)
				look:set(CharacterLook.normalize(stripped))
				if Fusion.peek(canCreate) then
					send()
				end
				return true, nil
			end,
			-- "Buy": the paid choice's tab, where the picker's buy row names it with its price
			OnCancel = function()
				local first = locked[1]
				if first then
					tab:set(LookLayout.tabOf(first.field))
				end
			end,
		})
	end

	-- the left board ---------------------------------------------------------------------------------------------------
	local parts: { Instance } = {}
	for index, classId: Types.ClassId in Classes.order do
		local class = Classes.get(classId)
		if class then
			table.insert(parts, classButton(scope, class, index, selected, layout))
		end
	end
	local selectedClass = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(selected))
	end)
	local className = scope:Computed(function(use): string
		local class = use(selectedClass)
		return if class then Text.get(use, class.nameKey) else ""
	end)
	table.insert(
		parts,
		InfoTip.new(scope, {
			Name = "Info",
			Size = 24,
			ZIndex = 3,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local r = use(layout).info :: Rect
				return UDim2.fromOffset((r.left + r.right) / 2, (r.top + r.bottom) / 2)
			end),
			Title = className,
			Text = scope:Computed(function(use): string
				local class = use(selectedClass)
				return if class then infoText(use, class) else ""
			end),
		})
	)
	table.insert(parts, avatarSwitch(scope, layout, avatarOn, setAvatar))
	-- a phone's class buttons are pictures only: the picked one's name stands over the figure
	table.insert(
		parts,
		scope:New("TextLabel")({
			Name = "PickedClass",
			Position = scope:Computed(function(use): UDim2
				local l = use(layout)
				return UDim2.fromOffset(l.preview.left + 6, (l.switch :: Rect).bottom - 2)
			end),
			Size = UDim2.fromOffset(120, 22),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return not use(layout).classNames
			end),
			Text = className,
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Heading,
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = 0.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			ZIndex = 4,
		})
	)
	table.insert(
		parts,
		LookPreview(scope, {
			Window = layout,
			Tab = tab,
			ClassId = selected,
			Look = look,
			OutfitId = scope:Computed(function(use): string?
				local starter = StarterOutfits.get(use(outfit))
				return if starter then starter.cosmetic else wornOutfit(use(selected))
			end),
			Hero = { Avatar = avatarOn, AvatarFigure = avatarFigure, Preview = props.Preview },
		})
	)

	-- the right board ----------------------------------------------------------------------------------------------------
	local model = LookPicker.model(scope, {
		Look = look,
		Tab = tab,
		ClassId = selected,
		Outfit = outfit,
		-- owner 2026-12-11: the body's choices are off while the account shows its Roblox avatar
		BodyLocked = avatarOn,
	})
	for _, part in LookPicker.new(scope, { Model = model, Window = layout }) do
		table.insert(parts, part)
	end

	-- the name row --------------------------------------------------------------------------------------------------------
	local nameLabel = Text.T(scope, "charSelect.create.name")
	local row = scope:Computed(function(use): LookLayout.NameRow
		local l = use(layout)
		local words = TextMeasure.width(use, use(nameLabel), Theme.Fonts.BodyBold, Theme.TextSize.Small)
		return LookLayout.nameRow(l.row.right - l.row.left, l, words)
	end)
	local rowAt, rowSize = RectPlace.new(scope, function(use): Rect
		return use(layout).row
	end)
	local labelAt, labelSize = RectPlace.new(scope, function(use): Rect
		return use(row).label
	end)
	local fieldAt, fieldSize = RectPlace.new(scope, function(use): Rect
		return use(row).field
	end)
	local diceAt, diceSize = RectPlace.new(scope, function(use): Rect
		return use(row).dice
	end)
	local createAt, createSize = RectPlace.new(scope, function(use): Rect
		return use(row).button
	end)
	local statusText = scope:Computed(function(use): string
		local key = use(errorKey)
		if key then
			return Text.get(use, key, NAME_ARGS)
		elseif use(checking) then
			return Text.get(use, "charSelect.create.checking")
		elseif use(localValid) then
			return Text.get(use, "charSelect.create.available")
		end
		return ""
	end)
	-- one line beside the typed name, a longer error in two small ones
	local statusLong = scope:Computed(function(use): boolean
		return TextMeasure.width(use, use(statusText), Theme.Fonts.BodyMedium, Theme.TextSize.Small) > use(row).status
	end)
	-- R02b (owner: no colour emoji): the dice button's picture, "⁂" until it loads
	local DICE_ART = UiArt.hudIcon("dice")
	local diceShown = ArtIcon.Shown(scope, DICE_ART)
	local dice = Button(scope, {
		Name = "Roll",
		Position = diceAt,
		Size = diceSize,
		Text = scope:Computed(function(use): string
			return if use(diceShown) then "" else "⁂"
		end),
		Variant = "secondary",
		Disabled = scope:Computed(function(use): boolean
			return use(rolling) or use(busy)
		end),
		OnClick = roll,
	}) :: GuiObject
	ArtIcon.Image(scope, {
		Key = DICE_ART,
		Size = UDim2.fromScale(0.7, 0.7),
		Position = UDim2.fromScale(0.5, 0.5),
		AnchorPoint = Vector2.new(0.5, 0.5),
		ScaleType = Enum.ScaleType.Fit,
	}).Parent =
		dice
	Tooltip.attach(scope, dice, Text.T(scope, "charSelect.create.roll"))
	table.insert(
		parts,
		scope:New("Frame")({
			Name = "NameRow",
			Position = rowAt,
			Size = rowSize,
			BackgroundTransparency = 1,
			ZIndex = 3,
			[Children] = {
				scope:New("TextLabel")({
					Name = "NameLabel",
					Position = labelAt,
					Size = labelSize,
					BackgroundTransparency = 1,
					Visible = scope:Computed(function(use): boolean
						return use(labelSize).X.Offset > 0
					end),
					Text = nameLabel,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.Text,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.5,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				TextInput(scope, {
					Name = "NameInput",
					Position = fieldAt,
					Size = fieldSize,
					Text = name,
					MaxLength = Config.CharacterName.MaxLength,
					Placeholder = Text.T(scope, "charSelect.create.namePlaceholder", NAME_ARGS),
					-- the error stands inside the field at its right; the box's stroke turns red
					Error = scope:Computed(function(use): string?
						local key = use(errorKey)
						return if key then Text.get(use, key, NAME_ARGS) else nil
					end),
					ErrorLine = false,
					OnSubmit = function()
						create()
					end,
				}),
				scope:New("TextLabel")({
					Name = "Status",
					AnchorPoint = Vector2.new(1, 0),
					Position = scope:Computed(function(use): UDim2
						local f = use(row).field
						return UDim2.fromOffset(f.right - LookLayout.NAME.pad, f.top)
					end),
					Size = scope:Computed(function(use): UDim2
						local r = use(row)
						return UDim2.fromOffset(r.status, r.field.bottom - r.field.top)
					end),
					BackgroundTransparency = 1,
					Text = statusText,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = scope:Computed(function(use): number
						return if use(statusLong) then Theme.TextSize.Caption else Theme.TextSize.Small
					end),
					TextWrapped = statusLong,
					TextColor3 = scope:Computed(function(use): Color3
						if use(errorKey) then
							return Theme.Paper.Danger
						end
						return if use(checking) then Theme.Paper.TextMuted else Theme.Paper.Success
					end),
					TextXAlignment = Enum.TextXAlignment.Right,
					ZIndex = 5,
				}),
				dice :: any,
				Button(scope, {
					Name = "Create",
					Position = createAt,
					Size = createSize,
					Text = Text.T(scope, "charSelect.create.submit"),
					Variant = "primary",
					Disabled = scope:Computed(function(use): boolean
						return not use(canCreate)
					end),
					OnClick = create,
				}),
			},
		})
	)

	local content = scope:New("Frame")({
		Name = "Creator",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { frame.view.ruler, parts :: any },
	})
	frame.view.watch(content)
	return Window(scope, {
		Name = "CreatorWindow",
		Title = Text.T(scope, "charSelect.create.heading"),
		Size = Vector2.new(LookLayout.CREATOR.w, LookLayout.CREATOR.h),
		Scene = frame.scene,
		Zoom = frame.zoom,
		HeaderAction = {
			Name = "Back",
			Text = scope:Computed(function(use): string
				return `‹ {Text.get(use, "charSelect.create.back")}`
			end),
			OnClick = function()
				if not Fusion.peek(busy) then
					props.OnBack()
				end
			end,
		},
		[Children] = content,
	})
end

return Creator
