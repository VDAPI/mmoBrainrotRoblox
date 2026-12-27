--!strict
-- The five saved sets of the wardrobe (S121, Wardrobe+; mock-up R03). PC and tablet: a row under the preview, the set's
-- outfit as its picture, "+" for an empty one, a lock for one of Wardrobe+, and "Save" beside them, always in view.
-- A phone: the button "Sets" turns the shelf into five tiles, "Save" stands in the card. A click shows the set on the
-- preview and in the card, where "Put on" wears it; a locked one opens the Passes tab.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local LookTile = require(script.Parent.Parent.Parent.Components.LookTile)
local Model = require(script.Parent.Model)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

local Sets = {}

local GAP = 6
local SAVE = 76

-- The picture of a saved set: its outfit's, else the class emblem.
local function pictureOf(use: Use, m: Model.Model, i: number): { art: string?, icon: string, color: string }?
	local entry = Model.setAt(use(m.saved), i)
	if not entry then
		return nil
	end
	local def = if type(entry.equipped.outfit) == "string" then Cosmetics.get(entry.equipped.outfit) else nil
	local mine = use(m.classId)
	if def and CharacterLook.allowed(def, mine, use(m.sex)) then
		return { art = UiArtState.cosmetic(use, def.id), icon = def.icon, color = def.color }
	end
	local class = if type(mine) == "string" then Classes.get(mine) else nil
	return {
		art = if class then UiArt.classEmblem(class.id) else nil,
		icon = if class then class.icon else "",
		color = UiPalette.paper.border,
	}
end

local function small(scope: Scope, m: Model.Model, i: number, hit: Fusion.StateObject<number>): Instance
	local picture = scope:Computed(function(use)
		return pictureOf(use, m, i)
	end)
	local locked = scope:Computed(function(use): boolean
		return i > use(m.slots)
	end)
	local chosen = scope:Computed(function(use): boolean
		return use(m.set) == i
	end)
	local worn = scope:Computed(function(use): boolean
		return not use(locked) and m.setWorn(use, i)
	end)
	return scope:New("TextButton")({
		Name = `Set{i}`,
		LayoutOrder = i,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(hit), use(hit))
		end),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			local p = use(picture)
			return if p and not use(locked)
				then Theme.mix(Theme.tint(p.color), Theme.Paper.Sunken, 0.5)
				else Theme.Paper.Sunken
		end),
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			m.pickSet(i)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = scope:Computed(function(use): Color3
					return if use(chosen) or use(worn) then Theme.Accent.Top else Theme.Paper.Rule
				end),
				Thickness = scope:Computed(function(use): number
					return if use(chosen) then Theme.Stroke.Thick else Theme.Stroke.Thin
				end),
			}),
			ArtIcon(scope, {
				Key = scope:Computed(function(use): string?
					local p = use(picture)
					return if use(locked) then UiArt.hud("lock") elseif p then p.art else nil
				end),
				Glyph = scope:Computed(function(use): string
					local p = use(picture)
					return if use(locked) then "■" elseif p then p.icon else "+"
				end),
				GlyphColor = scope:Computed(function(use): Color3
					return if use(picture) and not use(locked) then Theme.Paper.Text else Theme.Paper.Label
				end),
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					return if use(locked) then UDim2.fromScale(0.5, 0.5) else UDim2.new(1, -4, 1, -4)
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
			ArtIcon(scope, {
				Name = "Worn",
				Position = UDim2.fromOffset(2, 1),
				Size = UDim2.fromOffset(16, 16),
				Visible = worn,
				Key = UiArt.hudIcon("star"),
				Glyph = "★",
				GlyphColor = Theme.Accent.Top,
				GlyphStroke = 0,
				ZIndex = 2,
				Label = {
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Tiny,
					TextStrokeColor3 = Theme.Shade,
				},
			}),
		},
	})
end

-- The row under the preview (PC, tablet) and the phone's button.
function Sets.row(scope: Scope, m: Model.Model, layout: Fusion.StateObject<GearLayout.Wardrobe>): { Instance }
	local hit = scope:Computed(function(use): number
		return use(layout).hit
	end)
	local caption = scope:Computed(function(use): string
		return Text.get(use, "wardrobe.outfits")
	end)
	local tiles: { Instance } = {}
	for i = 1, Model.SETS do
		table.insert(tiles, small(scope, m, i, hit))
	end
	return {
		scope:New("Frame")({
			Name = "Sets",
			Position = scope:Computed(function(use): UDim2
				local r = use(layout).sets
				return if r then UDim2.fromOffset(r.left, r.top) else UDim2.new()
			end),
			Size = scope:Computed(function(use): UDim2
				local r = use(layout).sets
				return if r then UDim2.fromOffset(r.right - r.left, r.bottom - r.top) else UDim2.new()
			end),
			Visible = scope:Computed(function(use): boolean
				return use(layout).sets ~= nil
			end),
			BackgroundTransparency = 1,
			ZIndex = 5,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GAP),
				}),
				scope:New("TextLabel")({
					Name = "Caption",
					LayoutOrder = 0,
					-- a tablet's bigger tiles take its room
					Visible = scope:Computed(function(use): boolean
						return use(hit) <= GearLayout.TOUCH
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(
							0,
							TextMeasure.width(use, use(caption), Theme.Fonts.BodyBold, Theme.TextSize.Caption),
							1,
							0
						)
					end),
					BackgroundTransparency = 1,
					Text = caption,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.Label,
				}),
				tiles :: any,
				Button(scope, {
					Name = "SaveSet",
					LayoutOrder = Model.SETS + 1,
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(SAVE, use(hit))
					end),
					TextSize = Theme.TextSize.Small,
					Text = Text.T(scope, "wardrobe.outfit.save"),
					OnClick = function()
						m.saveSet(Fusion.peek(m.saveTo))
					end,
				}),
			},
		}),
		Button(scope, {
			Name = "OpenSets",
			Position = scope:Computed(function(use): UDim2
				local r = use(layout).setsButton
				return if r then UDim2.fromOffset(r.left, r.top) else UDim2.new()
			end),
			Size = scope:Computed(function(use): UDim2
				local r = use(layout).setsButton
				return if r then UDim2.fromOffset(r.right - r.left, r.bottom - r.top) else UDim2.new()
			end),
			Visible = scope:Computed(function(use): boolean
				return use(layout).setsButton ~= nil
			end),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, "wardrobe.outfits"),
			OnClick = function()
				local open = not Fusion.peek(m.setsOpen)
				m.set:set(nil)
				m.setsOpen:set(open)
			end,
		}),
	}
end

-- A phone: the five sets in the shelf's place.
function Sets.shelf(scope: Scope, m: Model.Model, layout: Fusion.StateObject<GearLayout.Wardrobe>): Instance
	local W = GearLayout.WARDROBE
	local grid = scope:Computed(function(use): { columns: number, w: number, gap: number, h: number, picture: number }
		local l = use(layout)
		local gap = l.tile.gapX
		local columns, w = GearLayout.wardrobeColumns(l.shelf.right - l.shelf.left, Model.SETS, W.setMin, gap)
		-- one row takes the shelf's height, up to the mock-up's tall tile
		local room = l.shelf.bottom - l.shelf.top - 2 * W.room
		local h = if columns == Model.SETS then GearLayout.wardrobeSetHeight(room, l.tile.h) else l.tile.h
		return { columns = columns, w = w, gap = gap, h = h, picture = h - (l.tile.h - l.tile.picture) }
	end)
	local tiles: { Instance } = {}
	for i = 1, Model.SETS do
		table.insert(
			tiles,
			LookTile(scope, {
				Name = `Set{i}`,
				Look = scope:Computed(function(use): LookTile.Look?
					local locked = i > use(m.slots)
					local p = pictureOf(use, m, i)
					local worn = m.setWorn(use, i)
					return {
						name = Text.get(use, "wardrobe.set.name", { n = i }),
						line = if locked
							then Text.get(use, "wardrobe.set.plus")
							elseif worn then Text.get(use, "wardrobe.state.on")
							elseif p then Text.get(use, "wardrobe.state.owned")
							else Text.get(use, "wardrobe.set.vacant"),
						lineColor = if locked or not p then "plain" elseif worn then "worn" else "owned",
						sign = if locked then "locked" elseif worn then "worn" elseif p then "owned" else nil,
						art = if locked then UiArt.hud("lock") elseif p then p.art else nil,
						artScale = if locked then 0.45 else nil,
						icon = if locked then "■" elseif p then p.icon else "+",
						color = if p and not locked then p.color else UiPalette.paper.border,
					}
				end),
				Selected = scope:Computed(function(use): boolean
					return use(m.set) == i
				end),
				Position = scope:Computed(function(use): UDim2
					local g = use(grid)
					local column, row = (i - 1) % g.columns, (i - 1) // g.columns
					return UDim2.fromOffset(W.room + column * (g.w + g.gap), W.room + row * (g.h + g.gap))
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(grid).w, use(grid).h)
				end),
				Picture = scope:Computed(function(use): number
					return use(grid).picture
				end),
				Width = scope:Computed(function(use): number
					return use(grid).w
				end),
				OnClick = function()
					m.pickSet(i)
				end,
			})
		)
	end
	return scope:New("ScrollingFrame")({
		Name = "SetShelf",
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).shelf
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(layout).shelf
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		CanvasSize = scope:Computed(function(use): UDim2
			local g = use(grid)
			local rows = math.ceil(Model.SETS / g.columns)
			return UDim2.fromOffset(0, 2 * W.room + rows * g.h + (rows - 1) * g.gap)
		end),
		Visible = m.setsOpen,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = tiles :: any,
	})
end

return Sets
