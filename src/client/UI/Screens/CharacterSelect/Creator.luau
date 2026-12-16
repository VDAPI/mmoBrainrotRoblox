--!strict
-- Character creator. Start-R02 "kreator" (audit start-R01, owner 2026-12-15) rebuilt it as one screen with nothing of
-- the page scrolling (Logic/WorldLayout.characterSelect `creator`):
--   * PC / tablet: the four class portraits on the left (no veil over them; a line of how the class plays, the full
--     description and statistics behind the (i)), the class scene in the middle (ClassScene: the hero with the
--     starting weapon, breathing, "▶ Show attack") with a strip under it: one sentence of how it plays and three bars
--     (damage, survival, difficulty, Data/ClassIntro), the look panel on the right (Components/LookPicker on wood,
--     scrolling inside), the footer row under all three;
--   * phone (landscape): the scene pinned on the left at full height, on the right the class icons (the class's name,
--     its (i) with the sentence and the bars, "Back") over the look panel, the footer row under the panel.
-- The footer: the field's name and its status (checking, free, the error) over the name field, 🎲 (a free name rolled
-- by the server, CharacterService "SuggestName"), "Back" (PC) and "Create and play" (the new character enters the
-- world at once: props.OnCreated). Over the scene "Game outfit | My avatar" (owner 2026-12-11's switch, the account's
-- setting robloxAvatar; the scene shows the avatar as the server dresses it). Each class starts in its own look
-- (Data/ClassIntro.look; a look the player has not touched follows the class picked), "Default" in the picker brings
-- it back. A paid look choice at "Create" asks "Remove the paid options and create?" [Yes] [Buy] (Buy shows the
-- choice's tab, where the picker's buy row is).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassIntro = require(ReplicatedStorage.Shared.Data.ClassIntro)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local ClassScene = require(script.Parent.ClassScene)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LookPicker = require(script.Parent.Parent.Parent.Components.LookPicker)
local NameRules = require(ReplicatedStorage.Shared.Logic.NameRules)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local Wood = require(script.Parent.Parent.Parent.Wood)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Rect = WorldLayout.Rect

export type Props = {
	Slot: number,
	-- after a successful creation: the new character's name (the screen enters the world with it)
	OnCreated: (name: string) -> (),
	OnBack: () -> (),
	-- the screen's layout (its `creator` part)
	Layout: Fusion.UsedAs<WorldLayout.CharacterSelect>,
	ShowModal: (spec: any) -> (),
	Preview: ((model: Model, skillId: string) -> ())?,
}

local CHECK_DELAY = 0.45
local AVATAR_FOLDER = "VaelCreatorAvatars" -- CharacterService's figures of the players' own avatars
local AVATAR_WAIT = 10 -- seconds the figure may take to replicate after the server built it
local TOGGLE = Vector2.new(130, 36) -- one half of "Game outfit | My avatar"
local SEGMENTS = ClassIntro.BAR_MAX

-- Name error messages carry the configured limits.
local NAME_ARGS = { min = Config.CharacterName.MinLength, max = Config.CharacterName.MaxLength }

-- The picker's tab of a look field (P7: "Buy" opens the tab of the paid choice).
local TAB_OF: { [string]: string } = {
	face = "face",
	eyes = "face",
	brows = "face",
	beard = "face",
	detail = "face",
	hair = "hair",
	hairColor = "hair",
	skin = "body",
	build = "body",
	body = "body",
	paint = "paint",
	paintColor = "paint",
}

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

local function sameLook(a: any, b: any): boolean
	for _, field in CharacterLook.FIELDS do
		if a[field.key] ~= b[field.key] then
			return false
		end
	end
	return true
end

local function size(rect: Rect): UDim2
	return UDim2.fromOffset(rect.right - rect.left, rect.bottom - rect.top)
end

local function at(rect: Rect): UDim2
	return UDim2.fromOffset(rect.left, rect.top)
end

-- "■■■□□" for the (i) on a phone
local function barText(value: number): string
	return string.rep("■", value) .. string.rep("□", SEGMENTS - value)
end

local function difficultyKey(value: number): string
	if value <= 2 then
		return "charSelect.create.difficulty.easy"
	end
	return if value == 3 then "charSelect.create.difficulty.medium" else "charSelect.create.difficulty.hard"
end

-- The (i) of a class: how it plays, the three bars (on a phone; PC shows them under the scene) and the description.
local function infoText(use: Fusion.Use, class: Classes.ClassDef, bars: boolean): string
	local lines = { Text.get(use, `class.{class.id}.play`) }
	local intro = ClassIntro.get(class.id)
	if bars and intro then
		for _, bar in ClassIntro.BARS do
			local value = (intro.bars :: any)[bar] :: number
			table.insert(lines, `{Text.get(use, `charSelect.create.bar.{bar}`)} {barText(value)}`)
		end
	end
	table.insert(lines, Text.get(use, class.descKey))
	return table.concat(lines, "\n")
end

-- PC: one class portrait (the picture whole, a shade only under the texts at its bottom).
local function classCard(
	scope: Scope,
	class: Classes.ClassDef,
	index: number,
	selected: Fusion.Value<string>,
	height: Fusion.Computed<number>,
	gap: Fusion.Computed<number>
): Instance
	local isSelected = scope:Computed(function(use): boolean
		return use(selected) == class.id
	end)
	local hovered = scope:Value(false)
	local color = Theme.tint(class.color)
	local portrait = UiArt.classPortrait(class.id)
	UiArtState.ensureKey(portrait)
	return scope:New("TextButton")({
		Name = class.id,
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, (index - 1) * (use(height) + use(gap)))
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(height))
		end),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = Theme.mix(Theme.Iron.Sunken, color, 0.45),
		ClipsDescendants = true,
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
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(isSelected) then Theme.Stroke.Thick + 1 else Theme.Stroke.Normal
				end),
				Color = scope:Computed(function(use): Color3
					if use(isSelected) then
						return Theme.Brass.Bright
					end
					return if use(hovered) then Theme.Brass.Frame else Theme.Wood.Edge
				end),
			}),
			ArtIcon.Image(scope, {
				Name = "Portrait",
				Key = portrait,
				ScaleType = Enum.ScaleType.Crop,
				Corner = Theme.Corner.Medium, -- P1: no veil, the picked one shows by its frame
			}),
			-- the emblem when the portrait is missing
			ArtIcon(scope, {
				Name = "Emblem",
				Key = UiArt.classEmblem(class.id),
				Glyph = class.icon,
				GlyphColor = Theme.readable(class.color, "iron"),
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 8),
				Size = UDim2.fromOffset(44, 44),
				Visible = scope:Computed(function(use): boolean
					return not UiArtState.ready(use, use(portrait))
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
			}),
			-- the shade under the texts only (the picture stays clear above it)
			scope:New("Frame")({
				Name = "TextShade",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 64),
				BackgroundColor3 = Theme.Shade,
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UIGradient")({
						Rotation = 90,
						Transparency = NumberSequence.new({
							NumberSequenceKeypoint.new(0, 1),
							NumberSequenceKeypoint.new(0.45, 0.35),
							NumberSequenceKeypoint.new(1, 0.15),
						}),
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "ClassName",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 12, 1, -26),
				Size = UDim2.new(1, -24, 0, 28),
				BackgroundTransparency = 1,
				Text = Text.T(scope, class.nameKey),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large + 2,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.4,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			scope:New("TextLabel")({
				Name = "Short",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 12, 1, -6),
				Size = UDim2.new(1, -24, 0, 20),
				BackgroundTransparency = 1,
				Text = Text.T(scope, `class.{class.id}.short`),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			InfoTip.new(scope, {
				Name = "Info",
				Surface = "iron",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -8, 0, 8),
				Title = Text.T(scope, class.nameKey),
				Text = scope:Computed(function(use): string
					return infoText(use, class, false)
				end),
			}),
		},
	})
end

-- Phone: one class icon in the row over the panel.
local function classIcon(scope: Scope, class: Classes.ClassDef, index: number, selected: Fusion.Value<string>): Instance
	local isSelected = scope:Computed(function(use): boolean
		return use(selected) == class.id
	end)
	local icon = WorldLayout.CREATOR.classIcon
	return scope:New("TextButton")({
		Name = class.id,
		LayoutOrder = index,
		Size = UDim2.fromOffset(icon, icon),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = Theme.mix(Theme.Iron.Sunken, Theme.tint(class.color), 0.35),
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			selected:set(class.id)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(isSelected) then Theme.Stroke.Thick else Theme.Stroke.Thin
				end),
				Color = scope:Computed(function(use): Color3
					return if use(isSelected) then Theme.Brass.Bright else Theme.Wood.Edge
				end),
			}),
			ArtIcon(scope, {
				Key = UiArt.classEmblem(class.id),
				Glyph = class.icon,
				GlyphColor = Theme.readable(class.color, "iron"),
				ImageScale = 0.8,
				Size = UDim2.fromScale(1, 1),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
			}),
		},
	})
end

-- PC: the strip under the scene: how the class plays and its three bars.
local function infoStrip(scope: Scope, selected: Fusion.Value<string>): { Instance }
	local intro = scope:Computed(function(use): ClassIntro.Intro?
		return ClassIntro.get(use(selected))
	end)
	local rows: { Instance } = {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 4),
		}),
		scope:New("UIPadding")({
			PaddingTop = UDim.new(0, 8),
			PaddingBottom = UDim.new(0, 8),
			PaddingLeft = UDim.new(0, 14),
			PaddingRight = UDim.new(0, 14),
		}),
		scope:New("TextLabel")({
			Name = "Play",
			LayoutOrder = 0,
			Size = UDim2.new(1, 0, 0, 24),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				return `„{Text.get(use, `class.{use(selected)}.play`)}”`
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
	}
	for i, bar in ClassIntro.BARS do
		local value = scope:Computed(function(use): number
			local it = use(intro)
			return if it then (it.bars :: any)[bar] else 0
		end)
		local segments: { Instance } = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 4),
			}),
		}
		for n = 1, SEGMENTS do
			table.insert(
				segments,
				scope:New("Frame")({
					Name = `Segment{n}`,
					LayoutOrder = n,
					Size = UDim2.fromOffset(34, 12),
					BorderSizePixel = 0,
					BackgroundColor3 = scope:Computed(function(use): Color3
						return if use(value) >= n then Theme.Brass.Bright else Theme.Paper.Rule
					end),
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
				})
			)
		end
		if bar == "difficulty" then
			table.insert(
				segments,
				scope:New("TextLabel")({
					Name = "Word",
					LayoutOrder = SEGMENTS + 1,
					Size = UDim2.fromOffset(90, 22),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return "  " .. Text.get(use, difficultyKey(use(value)))
					end),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		table.insert(
			rows,
			scope:New("Frame")({
				Name = bar,
				LayoutOrder = i,
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Size = UDim2.new(0, 130, 1, 0),
						BackgroundTransparency = 1,
						Text = Text.T(scope, `charSelect.create.bar.{bar}`),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					scope:New("Frame")({
						Position = UDim2.fromOffset(130, 0),
						Size = UDim2.new(1, -130, 1, 0),
						BackgroundTransparency = 1,
						[Children] = segments,
					}),
				},
			})
		)
	end
	return rows
end

local function Creator(scope: Scope, props: Props): Instance
	local creatorLayout = scope:Computed(function(use): WorldLayout.Creator
		return use(props.Layout).creator
	end)
	local phone = scope:Computed(function(use): boolean
		return use(creatorLayout).phone
	end)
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
	scope:Observer(defaultLook):onChange(function()
		local now = Fusion.peek(defaultLook)
		if sameLook(Fusion.peek(look), shownDefault) then
			look:set(now)
		end
		shownDefault = now
	end)
	local tab = scope:Value("face")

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
	-- R02b (owner: no colour emoji): the dice button's picture, "⁂" until it loads
	local DICE_ART = UiArt.hudIcon("dice")
	local diceShown = ArtIcon.Shown(scope, DICE_ART)
	local function withDice(button: Instance): Instance
		local picture = ArtIcon.Image(scope, {
			Key = DICE_ART,
			Size = UDim2.fromScale(0.7, 0.7),
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
			ScaleType = Enum.ScaleType.Fit,
		})
		picture.Parent = button
		return button
	end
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
			local wire = CharacterLook.toWire(picked)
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
				local where = first and TAB_OF[first.field]
				if where then
					tab:set(where)
				end
			end,
		})
	end

	-- the classes ------------------------------------------------------------------------------------------------
	local cardGap = scope:Computed(function(use): number
		return use(creatorLayout).gap
	end)
	local cardHeight = scope:Computed(function(use): number
		local c = use(creatorLayout)
		return math.max(0, (c.classes.bottom - c.classes.top - 3 * c.gap) / 4)
	end)
	local cards: { Instance } = {}
	local icons: { Instance } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			Padding = UDim.new(0, 6),
		}),
	}
	for index, classId: Types.ClassId in Classes.order do
		local class = Classes.get(classId)
		if class then
			table.insert(cards, classCard(scope, class, index, selected, cardHeight, cardGap))
			table.insert(icons, classIcon(scope, class, index, selected))
		end
	end
	local selectedClass = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(selected))
	end)
	table.insert(
		icons,
		scope:New("TextLabel")({
			Name = "ClassName",
			LayoutOrder = #Classes.order + 1,
			Size = UDim2.fromOffset(0, 44),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local class = use(selectedClass)
				return if class then "  " .. Text.get(use, class.nameKey) else ""
			end),
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Brass.Bright,
		})
	)
	table.insert(
		icons,
		InfoTip.new(scope, {
			Name = "Info",
			LayoutOrder = #Classes.order + 2,
			Surface = "iron",
			Title = scope:Computed(function(use): string
				local class = use(selectedClass)
				return if class then Text.get(use, class.nameKey) else ""
			end),
			Text = scope:Computed(function(use): string
				local class = use(selectedClass)
				return if class then infoText(use, class, true) else ""
			end),
		})
	)

	local classesFrame = scope:New("Frame")({
		Name = "Classes",
		Position = scope:Computed(function(use): UDim2
			return at(use(creatorLayout).classes)
		end),
		Size = scope:Computed(function(use): UDim2
			return size(use(creatorLayout).classes)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			-- PC: the portraits
			scope:New("Frame")({
				Name = "Cards",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(phone)
				end),
				[Children] = cards,
			}),
			-- phone: the icons, the class's name and (i), "Back" at the right end
			scope:New("Frame")({
				Name = "Icons",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(creatorLayout).classBack + 6), 1, 0)
				end),
				BackgroundTransparency = 1,
				Visible = phone,
				[Children] = icons,
			}),
			Button(scope, {
				Name = "BackPhone",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(creatorLayout).classBack, 1, 0)
				end),
				Visible = phone,
				Variant = "ghost",
				Surface = "iron",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "charSelect.create.back"),
				Disabled = busy,
				OnClick = props.OnBack,
			}),
		},
	})

	-- the scene ----------------------------------------------------------------------------------------------------
	local sceneFrame = ClassScene(scope, {
		ClassId = selected,
		Look = look,
		Avatar = avatarOn,
		AvatarFigure = avatarFigure,
		Focus = scope:Computed(function(use): string?
			local t = use(tab)
			return if (t == "face" or t == "paint") and not use(avatarOn) then "face" else nil
		end),
		Preview = props.Preview,
		Phone = phone,
		Position = scope:Computed(function(use): UDim2
			return at(use(creatorLayout).preview)
		end),
		Size = scope:Computed(function(use): UDim2
			return size(use(creatorLayout).preview)
		end),
	})
	-- "Game outfit | My avatar" over the scene
	local toggleWidth = scope:Computed(function(use): number
		local p = use(creatorLayout).preview
		return math.min(TOGGLE.X, (p.right - p.left - 16) / 2)
	end)
	local toggle = scope:New("Frame")({
		Name = "AvatarSwitch",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = scope:Computed(function(use): UDim2
			local p = use(creatorLayout).preview
			return UDim2.fromOffset((p.left + p.right) / 2, p.top + 8)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(2 * use(toggleWidth), TOGGLE.Y)
		end),
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			Button(scope, {
				Name = "GameOutfit",
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(toggleWidth), TOGGLE.Y)
				end),
				Variant = scope:Computed(function(use): Button.Variant
					return if use(avatarOn) then "secondary" else "primary"
				end) :: any,
				Surface = "iron",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "charSelect.create.outfitGame"),
				OnClick = function()
					setAvatar(false)
				end,
			}),
			Button(scope, {
				Name = "MyAvatar",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(toggleWidth), TOGGLE.Y)
				end),
				Variant = scope:Computed(function(use): Button.Variant
					return if use(avatarOn) then "primary" else "secondary"
				end) :: any,
				Surface = "iron",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "charSelect.create.outfitAvatar"),
				OnClick = function()
					setAvatar(true)
				end,
			}),
		},
	})
	local strip = scope:New("Frame")({
		Name = "HowItPlays",
		Position = scope:Computed(function(use): UDim2
			local c = use(creatorLayout)
			return UDim2.fromOffset(c.preview.left, c.preview.bottom + c.gap)
		end),
		Size = scope:Computed(function(use): UDim2
			local c = use(creatorLayout)
			return UDim2.fromOffset(c.preview.right - c.preview.left, c.info)
		end),
		Visible = scope:Computed(function(use): boolean
			return use(creatorLayout).info > 0
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Wood.Edge, Thickness = Theme.Stroke.Normal }),
			infoStrip(scope, selected) :: any,
		},
	})

	-- the look panel (wood, scrolling inside) ---------------------------------------------------------------------------
	local panel = scope:New("Frame")({
		Name = "LookPanel",
		Position = scope:Computed(function(use): UDim2
			return at(use(creatorLayout).panel)
		end),
		Size = scope:Computed(function(use): UDim2
			return size(use(creatorLayout).panel)
		end),
		BackgroundColor3 = Theme.Wood.Base, -- R02: flat wood (the grain gradient left Wood with family A)
		BorderSizePixel = 0,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Wood.Edge, Thickness = Theme.Stroke.Normal }),
			Wood.board(scope, { Top = Wood.INSET, Inset = Wood.INSET, Bottom = Wood.INSET }),
			scope:New("ScrollingFrame")({
				Name = "Scroll",
				Position = UDim2.fromOffset(Wood.INSET, Wood.INSET),
				Size = UDim2.new(1, -2 * Wood.INSET, 1, -2 * Wood.INSET),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollingDirection = Enum.ScrollingDirection.Y,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Paper.Rule,
				ZIndex = 2,
				[Children] = {
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Stroke.Room + 6),
						PaddingBottom = UDim.new(0, 10),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room + 6),
						PaddingRight = UDim.new(0, 14),
					}),
					LookPicker(scope, {
						Look = look,
						Tab = tab,
						Default = defaultLook,
						-- owner 2026-12-11: the body editor is off while the account shows its Roblox avatar
						BodyLocked = avatarOn,
						Size = UDim2.fromScale(1, 0),
					}),
				},
			}),
		},
	})

	-- the footer ---------------------------------------------------------------------------------------------------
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

	local footer = scope:New("Frame")({
		Name = "Footer",
		Position = scope:Computed(function(use): UDim2
			return at(use(creatorLayout).footer)
		end),
		Size = scope:Computed(function(use): UDim2
			return size(use(creatorLayout).footer)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			-- the field's name on the left, its status on the right
			scope:New("Frame")({
				Name = "StatusLine",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(creatorLayout).statusTop)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(creatorLayout).status)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Name = "NameLabel",
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = Text.T(scope, "charSelect.create.name"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						TextStrokeColor3 = Theme.Shade,
						TextStrokeTransparency = 0.5,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					scope:New("TextLabel")({
						Name = "Status",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = statusText,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							if use(errorKey) then
								return Theme.Iron.Danger
							end
							return if use(checking) then Theme.Iron.TextMuted else Theme.Iron.Success
						end),
						TextStrokeColor3 = Theme.Shade,
						TextStrokeTransparency = 0.5,
						TextXAlignment = Enum.TextXAlignment.Right,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			}),
			-- the name field, 🎲, "Wróć" (PC) and "Utwórz i graj" in one row
			scope:New("Frame")({
				Name = "Row",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(creatorLayout).rowTop)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(creatorLayout).row)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = scope:Computed(function(use): UDim
							return UDim.new(0, use(creatorLayout).gap)
						end),
					}),
					TextInput(scope, {
						Name = "NameInput",
						LayoutOrder = 1,
						Size = scope:Computed(function(use): UDim2
							local c = use(creatorLayout)
							return UDim2.fromOffset(c.input, c.row)
						end),
						Text = name,
						MaxLength = Config.CharacterName.MaxLength,
						Placeholder = Text.T(scope, "charSelect.create.namePlaceholder", NAME_ARGS),
						-- the error shows on the status line over the row; the box's stroke turns red
						Error = scope:Computed(function(use): string?
							local key = use(errorKey)
							return if key then Text.get(use, key, NAME_ARGS) else nil
						end),
						ErrorLine = false,
						OnSubmit = function()
							create()
						end,
					}),
					withDice(Button(scope, {
						Name = "Roll",
						LayoutOrder = 2,
						Text = scope:Computed(function(use): string
							return if use(diceShown) then "" else "⁂"
						end),
						Variant = "secondary",
						Surface = "iron",
						Size = scope:Computed(function(use): UDim2
							local c = use(creatorLayout)
							return UDim2.fromOffset(c.dice, c.row)
						end),
						Disabled = scope:Computed(function(use): boolean
							return use(rolling) or use(busy)
						end),
						OnClick = roll,
					})),
					Button(scope, {
						Name = "Back",
						LayoutOrder = 3,
						Text = Text.T(scope, "charSelect.create.back"),
						Variant = "ghost",
						Surface = "iron",
						Visible = scope:Computed(function(use): boolean
							return use(creatorLayout).back > 0
						end),
						Size = scope:Computed(function(use): UDim2
							local c = use(creatorLayout)
							return UDim2.fromOffset(c.back, c.row)
						end),
						Disabled = busy,
						OnClick = props.OnBack,
					}),
					Button(scope, {
						Name = "Create",
						LayoutOrder = 4,
						Text = Text.T(scope, "charSelect.create.submit"),
						Variant = "primary",
						Surface = "iron",
						Size = scope:Computed(function(use): UDim2
							local c = use(creatorLayout)
							return UDim2.fromOffset(c.submit, c.row)
						end),
						Disabled = scope:Computed(function(use): boolean
							return not use(canCreate)
						end),
						OnClick = create,
					}),
				},
			}),
		},
	})

	-- PC: the heading over the classes ("Nowy bohater")
	local heading = scope:New("TextLabel")({
		Name = "Heading",
		Position = scope:Computed(function(use): UDim2
			local c = use(creatorLayout)
			return UDim2.fromOffset(0, c.headingTop - c.top)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(0.5, 0, 0, use(creatorLayout).heading)
		end),
		Visible = scope:Computed(function(use): boolean
			return use(creatorLayout).heading > 0
		end),
		BackgroundTransparency = 1,
		Text = Text.T(scope, "charSelect.create.heading"),
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Title,
		TextColor3 = Theme.Brass.Bright,
		TextStrokeColor3 = Theme.Shade,
		TextStrokeTransparency = 0.4,
		TextXAlignment = Enum.TextXAlignment.Left,
	})

	return scope:New("Frame")({
		Name = "Creator",
		Position = scope:Computed(function(use): UDim2
			local c = use(creatorLayout)
			return UDim2.fromOffset(c.left, c.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local c = use(creatorLayout)
			return UDim2.fromOffset(c.width, c.height)
		end),
		BackgroundTransparency = 1,
		[Children] = { heading, classesFrame, sceneFrame, toggle, strip, panel, footer },
	})
end

return Creator
