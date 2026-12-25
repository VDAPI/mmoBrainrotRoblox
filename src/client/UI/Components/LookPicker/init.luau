--!strict
-- The look picker (2026-12-23, docs/zespol/kreator/okno/OKNO.md): the right board of the character creator and of the
-- appearance window. Tabs with a picture and a name in the wood over it (Face, Hair, Beard, Extras, Body; in the
-- creator the class's starting outfits before them, owner 2026-12-24; a woman has no beards, owner 2026-12-25); under them
-- the picked choice's name (with "Buy" while it costs something), the choices as pictures in a shelf that scrolls
-- (LookPicker/Tile) and the colours (LookPicker/Swatches); the body has silhouettes and three sliders
-- (LookPicker/Body). "Losuj" and "Cofnij" stand over the preview (LookPicker/Tools). Everything lies where
-- Logic/LookLayout puts it; the look, the undo and the purchases are LookPicker/Model.
--
--   local frame = LookPicker.frame(scope, true)        the window both share: its layout, boards and scale
--   local model = LookPicker.model(scope, { Look = look, Tab = tab })
--   frame.scene.Switch = LookPicker.sexSwitch(scope, model)  "Mężczyzna | Kobieta" in the title band
--   LookPicker.new(scope, { Model = model, Window = frame.layout }) -> the parts, children of the window's content

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Body = require(script.Body)
local Button = require(script.Parent.Button)
local Device = require(script.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookTiles = require(ReplicatedStorage.Shared.Data.LookTiles)
local Model = require(script.Model)
local PillSwitch = require(script.Parent.PillSwitch)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local RectPlace = require(script.Parent.Parent.RectPlace)
local Scale = require(script.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Sounds)
local StarterOutfits = require(ReplicatedStorage.Shared.Data.StarterOutfits)
local Swatches = require(script.Swatches)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Tile = require(script.Tile)
local Tools = require(script.Tools)
local UiArtState = require(script.Parent.Parent.UiArtState)
local ViewSize = require(script.Parent.Parent.ViewSize)
local Window = require(script.Parent.Window)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
export type Model = Model.Model
export type ModelProps = Model.Props

export type Props = {
	Model: Model.Model,
	Window: Fusion.StateObject<LookLayout.Window>,
}

local LookPicker = {}

LookPicker.model = Model.new

-- What both look windows need of Components/Window: the boards on the wood, the window's own scale on a small PC
-- screen, and the layout from the content's measured size (`view`: its ruler goes into the content, `watch` it).
export type Frame = {
	layout: Fusion.Computed<LookLayout.Window>,
	view: ViewSize.View,
	scene: Window.Scene,
	zoom: Fusion.Computed<number>,
}

function LookPicker.frame(scope: Scope, creator: boolean): Frame
	local pc = if creator then LookLayout.CREATOR else LookLayout.GAME
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): LookLayout.Window
		local touch, compact = use(Device.Touch), use(PhoneLayout.Compact)
		local size = use(view.size)
		if not size then
			-- the first frame, before the content is measured
			local header = if compact then WindowFrame.HEADER_COMPACT else WindowFrame.HEADER
			local screen = use(Scale.HudSize)
			size = if touch then { w = screen.X, h = screen.Y - header } else { w = pc.w, h = pc.h - header }
		end
		return LookLayout.window(size :: LookLayout.Size, { touch = touch, compact = compact, creator = creator })
	end)
	return {
		layout = layout,
		view = view,
		scene = {
			Band = scope:Computed(function(use): number
				return use(layout).band
			end),
			Boards = scope:Computed(function(use): { LookLayout.Rect }
				local l = use(layout)
				return { l.left, l.right }
			end),
			Foot = scope:Computed(function(use): number
				return use(layout).foot
			end),
		},
		zoom = scope:Computed(function(use): number
			local screen = use(Scale.Viewport)
			return WindowFrame.zoom(screen.X, screen.Y, use(Scale.Value), pc)
		end),
	}
end

-- The man / woman switch (owner 2026-12-25) for the title band over the tabs (Frame.scene.Switch).
function LookPicker.sexSwitch(scope: Scope, model: Model.Model): Instance
	return PillSwitch(scope, {
		Name = "SexSwitch",
		LayoutOrder = 1,
		Height = LookLayout.SEX.height,
		Pad = scope:Computed(function(use): number
			return if use(PhoneLayout.Compact) then LookLayout.SEX.padCompact else LookLayout.SEX.pad
		end),
		Options = { { name = "Man", key = "look.sex.m" }, { name = "Woman", key = "look.sex.f" } },
		Second = scope:Computed(function(use): boolean
			return use(model.sex) == "f"
		end),
		OnPick = function(second: boolean)
			local sex = if second then "f" else nil
			if peek(model.sex) ~= sex then
				Sounds.play("click")
				model.setSex(sex)
			end
		end,
		ZIndex = 4,
	})
end

local TAB_TEXT = Theme.TextSize.Small
local BUY = 190 -- "Kup ◆ 450" on PC

-- The tabs in the wood over the board.
local function tabs(scope: Scope, props: Props): Instance
	local m = props.Model
	local layers: { [string]: LookTiles.Layer } = table.clone(LookTiles.tabs)
	layers.outfit = StarterOutfits.TAB
	local loaded = scope:Computed(function(use): { boolean }
		local out: { boolean } = {}
		for i, tab in m.tabs do
			local layer = layers[tab]
			out[i] = layer ~= nil and UiArtState.sheet(use, layer.sheet) ~= nil
		end
		return out
	end)
	-- by the tab's place in m.tabs; a tab this sex lacks (a woman's beard) is left out
	local fit = scope:Computed(function(use): { widths: { number }, pad: number, art: { boolean } }
		local words: { number }, art: { boolean }, places: { number } = {}, {}, {}
		for i, tab in m.tabs do
			if m.has(use, tab) then
				table.insert(places, i)
				table.insert(
					words,
					TextMeasure.width(use, Text.get(use, `look.tab.{tab}`), Theme.Fonts.BodyBold, TAB_TEXT)
				)
				table.insert(art, use(loaded)[i])
			end
		end
		local r = use(props.Window).tabs
		local found, pad, drawn = LookLayout.tabWidths(r.right - r.left, words, art, use(PhoneLayout.Compact))
		local widths: { number } = table.create(#m.tabs, 0)
		for n, i in places do
			widths[i] = found[n]
		end
		return { widths = widths, pad = pad, art = if drawn then use(loaded) else {} }
	end)
	local buttons: { Instance } = {}
	for i, tab in m.tabs do
		local chosen = scope:Computed(function(use): boolean
			return use(m.tab) == tab
		end)
		local hovered = scope:Value(false)
		local layer = layers[tab]
		local art = scope:Computed(function(use): boolean
			return use(fit).art[i] == true
		end)
		local icon = scope:Computed(function(use): number
			if not use(art) then
				return 0
			end
			return if use(PhoneLayout.Compact) then LookLayout.TAB.iconCompact else LookLayout.TAB.icon
		end)
		table.insert(
			buttons,
			scope:New("TextButton")({
				Name = tab,
				LayoutOrder = i,
				Visible = scope:Computed(function(use): boolean
					return m.has(use, tab)
				end),
				Size = scope:Computed(function(use): UDim2
					local l = use(props.Window)
					-- the chosen one reaches over the others (a phone has no room for that)
					return UDim2.fromOffset(use(fit).widths[i], if use(chosen) then l.band else l.hit)
				end),
				AutoButtonColor = false,
				Text = "",
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(chosen) then Wood.Tokens.Raised else Wood.stoneFace(false, use(hovered))
				end),
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					m.tab:set(tab)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Stone.Edge,
					}),
					Wood.stoneLight(scope),
					(if layer
						then scope:New("ImageLabel")({
							Name = "Icon",
							AnchorPoint = Vector2.new(0, 0.5),
							Position = scope:Computed(function(use): UDim2
								return UDim2.new(0, use(fit).pad, 0.5, 0)
							end),
							Size = scope:Computed(function(use): UDim2
								return UDim2.fromOffset(use(icon), use(icon))
							end),
							BackgroundTransparency = 1,
							Visible = art,
							Image = scope:Computed(function(use): string
								return UiArtState.sheet(use, layer.sheet) or ""
							end),
							ImageRectOffset = Vector2.new(layer.x, layer.y),
							ImageRectSize = Vector2.new(layer.w, layer.h),
							ImageTransparency = scope:Computed(function(use): number
								return if use(chosen) or use(hovered) then 0 else 0.2
							end),
						})
						else nil) :: any,
					scope:New("TextLabel")({
						Name = "Label",
						AnchorPoint = Vector2.new(1, 0),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(1, -use(fit).pad, 0, 0)
						end),
						Size = scope:Computed(function(use): UDim2
							local f = use(fit)
							local side = use(icon)
							local space = if use(PhoneLayout.Compact)
								then LookLayout.TAB.spaceCompact
								else LookLayout.TAB.space
							return UDim2.new(1, -(2 * f.pad + (if side > 0 then side + space else 0)), 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = Text.T(scope, `look.tab.{tab}`),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = TAB_TEXT,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(chosen) then Wood.Tokens.Heading else Theme.Stone.TextMuted
						end),
					}),
					scope:New("Frame")({
						Name = "Mark",
						Size = UDim2.new(1, 0, 0, 3),
						BackgroundColor3 = Wood.Tokens.Amber,
						BorderSizePixel = 0,
						Visible = chosen,
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
					}),
				},
			})
		)
	end
	local at, extent = RectPlace.new(scope, function(use)
		return use(props.Window).tabs
	end)
	return scope:New("Frame")({
		Name = "Tabs",
		Position = at,
		Size = extent,
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Bottom,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, LookLayout.TAB.gap),
			}),
			buttons :: any,
		},
	})
end

-- The picked choice's name; "Buy" with the price of the week while it is a paid one the account does not own.
local function nameRow(scope: Scope, props: Props, tab: string, page: Fusion.StateObject<LookLayout.Page>): Instance
	local m = props.Model
	local compact = PhoneLayout.Compact
	local locked = scope:Computed(function(use)
		return m.locked(use, tab)
	end)
	local def = scope:Computed(function(use)
		local lock = use(locked)
		return if lock then m.lockOf(use, lock.field, lock.choice) else nil
	end)
	local note = scope:Computed(function(use): boolean
		return tab == "body" and use(m.bodyLocked)
	end)
	local words = scope:Computed(function(use): string
		if use(note) then
			return Text.get(use, "look.bodyLocked")
		end
		local lock = use(locked)
		if lock then
			return m.nameOf(use, lock.field, lock.choice)
		end
		local field = m.shown(use, tab)
		local id = m.value(use, field)
		if field == "outfit" and id == "" then
			return Text.get(use, "look.outfitOwn")
		elseif field ~= "body" then
			return m.nameOf(use, field, id)
		elseif id == "" then
			return Text.get(use, "look.bodyOwn")
		end
		return Text.get(use, "look.bodyPicked", { name = m.nameOf(use, field, id) })
	end)
	local font = scope:Computed(function(use): Font
		return if use(note) then Theme.Fonts.BodyMedium else Theme.Fonts.Display
	end)
	-- a phone's name beside its colours stands in two lines
	local two = scope:Computed(function(use): boolean
		return use(compact) and use(page).pinned ~= nil
	end)
	local buy = scope:Computed(function(use): number
		if not use(def) then
			return 0
		end
		return if use(compact) then LookLayout.K.buyCompact else BUY
	end)
	local info = if tab == "body" then LookLayout.K.info else 0
	local at, extent = RectPlace.new(scope, function(use)
		return use(page).name
	end)
	local room = scope:Computed(function(use): number
		local taken = use(buy)
		return use(extent).X.Offset - (if taken > 0 then taken + 6 else 0) - info
	end)
	local textSize = scope:Computed(function(use): number
		if use(note) or use(two) then
			return Theme.TextSize.Small
		end
		local size = if use(compact) then Theme.TextSize.Body else Theme.TextSize.Large
		return TextMeasure.fitSize(use, use(words), use(font), size, Theme.TextSize.Small, use(room))
	end)
	return scope:New("Frame")({
		Name = "Picked",
		Visible = scope:Computed(function(use): boolean
			return use(extent).Y.Offset > 0
		end),
		Position = at,
		Size = extent,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Name = "Name",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(room), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = words,
				FontFace = font,
				TextSize = textSize,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(note) then Theme.Paper.TextMuted else Theme.Paper.Heading
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextWrapped = scope:Computed(function(use): boolean
					return use(two) or use(note)
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			(if tab == "body"
				then InfoTip.new(scope, {
					Text = Text.T(scope, "look.bodyInfo"),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = scope:Computed(function(use): UDim2
						local w = TextMeasure.width(use, use(words), use(font), use(textSize))
						return UDim2.new(0, math.min(w, use(room)) + info / 2, 0.5, 0)
					end),
				})
				else nil) :: any,
			scope:Computed(function(use, inner: Scope): Instance?
				local paid = use(def)
				if not paid then
					return nil
				end
				return Button(inner, {
					Name = "Buy",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.new(0, use(buy), 1, 0),
					Variant = "price",
					TextSize = Theme.TextSize.Small,
					Text = Text.T(inner, "wardrobe.buy"),
					Price = inner:Computed(function(use2): string
						return Format.number(m.priceOf(use2, paid))
					end),
					PriceCurrency = "dragon",
					OnClick = function()
						m.buy(paid)
					end,
				})
			end) :: any,
		},
	})
end

local function sectionLabel(scope: Scope, field: string, rect: (use: Fusion.Use) -> LookLayout.Rect?): Instance
	local at, extent = RectPlace.new(scope, function(use)
		return rect(use) or { left = 0, top = 0, right = 0, bottom = 0 }
	end)
	return scope:New("TextLabel")({
		Name = `Label_{field}`,
		Position = at,
		Size = extent,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return rect(use) ~= nil
		end),
		Text = Text.T(scope, `look.row.{field}`),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Label,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- One tab's page. It is built when the tab opens and keeps its parts while the look or the window changes.
local function page(scope: Scope, props: Props, tab: string): { Instance }
	local m = props.Model
	local layout = scope:Computed(function(use): LookLayout.Page
		local r = use(props.Window).picker
		return LookLayout.page({ w = r.right - r.left, h = r.bottom - r.top }, tab, {
			touch = use(Device.Touch),
			compact = use(PhoneLayout.Compact),
			buy = m.locked(use, tab) ~= nil,
			counts = m.counts(use),
		})
	end)
	local parts: { Instance } = {}
	for i, section in peek(layout).sections do
		local field = section.field
		local function now(use: Fusion.Use): LookLayout.Section
			return use(layout).sections[i]
		end
		table.insert(
			parts,
			sectionLabel(scope, field, function(use)
				return now(use).label
			end)
		)
		if section.kind == "swatches" then
			for _, cell in Swatches(scope, { Model = m, Section = now }) do
				table.insert(parts, cell)
			end
		else
			for n, entry in m.list(peek :: any, field) do
				local at, extent = RectPlace.new(scope, function(use)
					return LookLayout.cell(now(use), n)
				end)
				table.insert(
					parts,
					Tile(scope, {
						Model = m,
						Field = field,
						Id = entry.id,
						Caption = field == "outfit",
						Position = at,
						Size = extent,
						Disabled = if field == "body" then m.bodyLocked else nil,
					})
				)
			end
		end
	end
	local shelfAt, shelfSize = RectPlace.new(scope, function(use)
		return use(layout).shelf
	end)
	local sideways = scope:Computed(function(use): boolean
		return use(layout).canvas.w > use(shelfSize).X.Offset + 0.5
	end)
	local shelf = scope:New("ScrollingFrame")({
		Name = "Shelf",
		Position = shelfAt,
		Size = shelfSize,
		CanvasSize = scope:Computed(function(use): UDim2
			local c = use(layout).canvas
			return UDim2.fromOffset(if use(sideways) then c.w else 0, if use(sideways) then 0 else c.h)
		end),
		ScrollingDirection = scope:Computed(function(use)
			return if use(sideways) then Enum.ScrollingDirection.X else Enum.ScrollingDirection.Y
		end),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Wood.Tokens.BrassMid,
		[Children] = parts :: any,
	}) :: ScrollingFrame

	-- the shelf opens on the picked choice, and shows it after "Losuj" and "Cofnij"
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local function reveal()
		task.defer(function()
			if not alive then
				return
			end
			local l = peek(layout)
			local field = m.shown(peek :: any, tab)
			local id = m.value(peek :: any, field)
			local index: number? = nil
			for i, entry in m.list(peek :: any, field) do
				if entry.id == id then
					index = i
				end
			end
			for _, section in l.sections do
				if section.field == field and index then
					local r = LookLayout.cell(section, index)
					local s = l.shelf
					shelf.CanvasPosition = if peek(sideways)
						then Vector2.new(LookLayout.scrollTo(r.left, r.right, s.right - s.left, l.canvas.w), 0)
						else Vector2.new(0, LookLayout.scrollTo(r.top, r.bottom, s.bottom - s.top, l.canvas.h))
				end
			end
		end)
	end
	reveal()
	scope:Observer(m.moved):onChange(reveal)
	scope:Observer(props.Window):onChange(reveal)

	local out: { Instance } = { nameRow(scope, props, tab, layout), shelf }
	local pinned = peek(layout).pinned
	if pinned then
		local field = pinned.field
		table.insert(
			out,
			sectionLabel(scope, field, function(use)
				local s = use(layout).pinned
				return if s then s.label else nil
			end)
		)
		-- the row in a frame of its own: on a phone it scrolls sideways
		table.insert(
			out,
			scope:New("ScrollingFrame")({
				Name = "Colours",
				Position = scope:Computed(function(use): UDim2
					local s = use(layout).pinned :: LookLayout.Section
					return UDim2.fromOffset(s.left, s.top)
				end),
				Size = scope:Computed(function(use): UDim2
					local s = use(layout).pinned :: LookLayout.Section
					return UDim2.new(1, -s.left, 0, s.h)
				end),
				CanvasSize = scope:Computed(function(use): UDim2
					local s = use(layout).pinned :: LookLayout.Section
					return UDim2.fromOffset(s.count * s.w, 0)
				end),
				ScrollingDirection = Enum.ScrollingDirection.X,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 0,
				[Children] = Swatches(scope, {
					Model = m,
					Section = function(use): LookLayout.Section
						local s = table.clone(use(layout).pinned :: LookLayout.Section)
						s.left, s.top = 0, 0
						return s
					end,
				}) :: any,
			})
		)
	end
	if tab == "outfit" then
		local hintAt, hintSize = RectPlace.new(scope, function(use)
			return use(layout).hint or { left = 0, top = 0, right = 0, bottom = 0 }
		end)
		table.insert(
			out,
			scope:New("TextLabel")({
				Name = "Hint",
				Position = hintAt,
				Size = hintSize,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(layout).hint ~= nil
				end),
				Text = Text.T(scope, "look.outfitHint"),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		)
	end
	if tab == "body" then
		for _, slider in Body(scope, { Model = m, Page = layout }) do
			table.insert(out, slider)
		end
	end
	return out
end

function LookPicker.new(scope: Scope, props: Props): { Instance }
	local at, extent = RectPlace.new(scope, function(use)
		return use(props.Window).picker
	end)
	local toolsAt = RectPlace.new(scope, function(use)
		return use(props.Window).tools
	end)
	return {
		tabs(scope, props),
		scope:New("Frame")({
			Name = "Choices",
			Position = at,
			Size = extent,
			BackgroundTransparency = 1,
			ZIndex = 2,
			[Children] = scope:Computed(function(use, inner: Scope): { Instance }
				local tab = use(props.Model.tab)
				if tab == "outfit" then
					props.Model.list(use, tab) -- another class: its own outfits
				else
					use(props.Model.sex) -- the other sex: its own choices
				end
				return page(inner, props, tab)
			end) :: any,
		}),
		Tools(scope, {
			Model = props.Model,
			Position = toolsAt,
			Height = scope:Computed(function(use): number
				return use(props.Window).hit
			end),
			Compact = PhoneLayout.Compact,
		}),
	}
end

return LookPicker
