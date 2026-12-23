--!strict
-- The wardrobe's shelf (mock-up R03): the row of the department's kinds with what goes with the open one at its right
-- end (the outfits' class filter, the mount picker, "Change appearance"), and under it the tiles (Components/LookTile)
-- in Logic/WardrobeShelf's order. Only the tiles near the view exist, so a hundred outfits cost what a dozen do, and a
-- tile keeps its instances while its thing stays on the shelf. On a phone the shelf turns into the five sets (Sets).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local LookTile = require(script.Parent.Parent.Parent.Components.LookTile)
local Model = require(script.Parent.Model)
local Pills = require(script.Parent.Pills)
local Sets = require(script.Parent.Sets)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local ViewSize = require(script.Parent.Parent.Parent.ViewSize)
local WardrobeShelf = require(ReplicatedStorage.Shared.Logic.WardrobeShelf)
local WardrobeTransmog = require(script.Parent.Parent.WardrobeTransmog)
local Wood = require(script.Parent.Parent.Parent.Wood)

local Children, Out = Fusion.Children, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	Model: Model.Model,
	Layout: Fusion.StateObject<GearLayout.Wardrobe>,
}

local TITLE = 34 -- "Older outfits" and its gap
local PICKER_NAME = 150

local function tileLook(use: Use, item: Model.Item?): LookTile.Look?
	if not item then
		return nil
	end
	local state = item.state
	return {
		name = item.name,
		line = if state == "on"
			then Text.get(use, "wardrobe.state.on")
			elseif state == "owned" then Text.get(use, "wardrobe.state.owned")
			else item.from or "",
		lineColor = if state == "on" then "worn" elseif state == "owned" then "owned" else "plain",
		sign = if state == "on"
			then "worn"
			elseif state == "owned" then "owned"
			elseif state == "earned" then "locked"
			else nil,
		price = item.price,
		percent = if item.full and item.price then WardrobeShelf.percent(item.full, item.price) else nil,
		art = item.art,
		icon = item.icon,
		color = item.color,
		swatch = item.swatch,
	}
end

-- ◀ the shown mount, whether it is the player's, 2/6 ▶
local function mountPicker(scope: Scope, m: Model.Model, hit: Fusion.StateObject<number>, visible: any): Instance
	local function arrow(name: string, glyph: string, x: number, by: number): Instance
		return Button(scope, {
			Name = name,
			Text = glyph,
			AnchorPoint = Vector2.new(x, 0),
			Position = UDim2.fromScale(x, 0),
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(use(hit), use(hit))
			end),
			OnClick = function()
				m.stepMount(by)
			end,
		})
	end
	return scope:New("Frame")({
		Name = "MountPick",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(0, 2 * use(hit) + PICKER_NAME, 1, 0)
		end),
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			arrow("Prev", "◀", 0, -1),
			arrow("Next", "▶", 1, 1),
			scope:New("TextLabel")({
				Name = "MountName",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 3),
				Size = UDim2.fromOffset(PICKER_NAME - 8, 22),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local info = use(m.mountInfo)
					return if info.owned then `✓ {info.name}` else info.name
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = scope:Computed(function(use): number
					local info = use(m.mountInfo)
					local name = if info.owned then `✓ {info.name}` else info.name
					return TextMeasure.fitSize(
						use,
						name,
						Theme.Fonts.BodyBold,
						Theme.TextSize.Small,
						Theme.TextSize.Tiny,
						PICKER_NAME - 8
					)
				end),
				TextColor3 = scope:Computed(function(use): Color3
					return if use(m.mountInfo).owned then Theme.Paper.Heading else Theme.Paper.TextMuted
				end),
			}),
			scope:New("TextLabel")({
				Name = "MountAt",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -1),
				Size = UDim2.fromOffset(PICKER_NAME - 8, 18),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return use(m.mountInfo).at
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
			}),
		},
	})
end

local function control(scope: Scope, m: Model.Model, layout: Fusion.StateObject<GearLayout.Wardrobe>): Instance
	local hit = scope:Computed(function(use): number
		return use(layout).hit
	end)
	local shelfShown = scope:Computed(function(use): boolean
		return not use(m.setsOpen)
	end)
	local kinds = scope:Computed(function(use): { Pills.Pill }
		local out: { Pills.Pill } = {}
		for _, k in use(m.kinds) do
			table.insert(out, { id = k, label = Text.get(use, `wardrobe.pill.{k}`) })
		end
		return out
	end)
	local filters = scope:Computed(function(use): { Pills.Pill }
		return {
			{ id = "mine", label = Text.get(use, "wardrobe.filter.mine") },
			{ id = "all", label = Text.get(use, "wardrobe.filter.all") },
		}
	end)
	local changeText = scope:Computed(function(use): string
		return Text.get(use, if use(m.lookFree) == true then "wardrobe.changeLookFree" else "wardrobe.changeLook")
	end)
	local changeWidth = scope:Computed(function(use): number
		return TextMeasure.width(use, use(changeText), Theme.Fonts.BodyBold, Theme.TextSize.Small)
			+ 2 * Theme.Padding.Medium
	end)
	-- what the right end takes from the row of kinds
	local rightWidth = scope:Computed(function(use): number
		local k = use(m.kind)
		if k == "outfit" then
			return Pills.width(use, use(filters), use(hit), true) + 10
		elseif k == "mountskin" then
			return 2 * use(hit) + PICKER_NAME + 10
		elseif k == "look" and m.props.OpenLook then
			return use(changeWidth) + 10
		end
		return 0
	end)
	local function on(k: string): Fusion.Computed<boolean>
		return scope:Computed(function(use): boolean
			return use(shelfShown) and use(m.kind) == k
		end)
	end
	return scope:New("Frame")({
		Name = "Control",
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).control
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(layout).control
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			Pills.new(scope, {
				Name = "Kinds",
				Items = kinds,
				Selected = m.kind,
				OnPick = m.setKind,
				Height = hit,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -use(rightWidth), 1, 0)
				end),
				-- one kind alone needs no choice: its name as a caption
				Visible = scope:Computed(function(use): boolean
					return use(shelfShown) and #use(m.kinds) > 1
				end),
			}),
			scope:New("TextLabel")({
				Name = "OnlyKind",
				Position = UDim2.fromOffset(4, 0),
				Size = UDim2.new(1, -4, 1, 0),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(shelfShown) and #use(m.kinds) == 1
				end),
				Text = Text.T(
					scope,
					scope:Computed(function(use): string
						return `wardrobe.pill.{use(m.kind)}`
					end)
				),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			Pills.new(scope, {
				Name = "ClassFilter",
				Items = filters,
				Selected = m.filter,
				OnPick = function(id: string)
					m.filter:set(id)
				end,
				Height = hit,
				Joined = true,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, Pills.width(use, use(filters), use(hit), true), 1, 0)
				end),
				Visible = on("outfit"),
			}),
			mountPicker(scope, m, hit, on("mountskin")),
			Button(scope, {
				Name = "ChangeLook",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(changeWidth), 1, 0)
				end),
				TextSize = Theme.TextSize.Small,
				Text = changeText,
				Visible = scope:Computed(function(use): boolean
					return m.props.OpenLook ~= nil and use(shelfShown) and use(m.kind) == "look"
				end),
				OnClick = function()
					local open = m.props.OpenLook
					if open then
						open()
					end
				end,
			}),
			Button(scope, {
				Name = "Back",
				Size = UDim2.new(0, 110, 1, 0),
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return `◀ {Text.get(use, "wardrobe.back")}`
				end),
				Visible = m.setsOpen,
				OnClick = function()
					m.setsOpen:set(false)
					m.set:set(nil)
				end,
			}),
		},
	})
end

local function Shelf(scope: Scope, props: Props): { Instance }
	local m = props.Model
	local layout = props.Layout
	local W = GearLayout.WARDROBE

	local items = scope:Computed(function(use): { [string]: Model.Item }
		local out = {}
		for _, item in use(m.shelf).items do
			out[item.id] = item
		end
		return out
	end)
	local placed = scope:Computed(function(use)
		local shelf = use(m.shelf)
		local l = use(layout)
		local spots, title, height = WardrobeShelf.place(#shelf.items, shelf.before, {
			columns = l.columns,
			w = l.tile.w,
			h = l.tile.h,
			gapX = l.tile.gapX,
			gapY = l.tile.gapY,
			room = W.room,
			title = TITLE,
		})
		local at: { [string]: WardrobeShelf.Spot } = {}
		for i, item in shelf.items do
			at[item.id] = spots[i]
		end
		return { at = at, title = title, height = height }
	end)

	local view = ViewSize.new(scope)
	local canvas = scope:Value(Vector2.zero)
	-- the tiles worth building: near the view, wherever the bar's place is counted from (screen or virtual pixels: at a
	-- small UI scale the two differ by a third)
	local near = scope:Computed(function(use): { [string]: boolean }
		local out: { [string]: boolean } = {}
		local l = use(layout)
		local size = use(view.size)
		local height = if size then size.h else l.shelf.bottom - l.shelf.top
		local y = use(canvas).Y
		local top, bottom = math.min(y, y / 2.5), math.max(y, y / 0.5)
		for id, spot in use(placed).at do
			if WardrobeShelf.near(spot.y, l.tile.h, top, bottom - top + height) then
				out[id] = true
			end
		end
		return out
	end)
	local tiles = scope:ForPairs(near, function(_use, s: Scope, id: string, _near: boolean): (string, Instance)
		return id,
			LookTile(s, {
				Name = id,
				Look = s:Computed(function(use): LookTile.Look?
					return tileLook(use, use(items)[id])
				end),
				Selected = s:Computed(function(use): boolean
					return use(m.pickedKey) == id
				end),
				Position = s:Computed(function(use): UDim2
					local spot = use(placed).at[id]
					return if spot then UDim2.fromOffset(spot.x, spot.y) else UDim2.fromOffset(0, -1000)
				end),
				Size = s:Computed(function(use): UDim2
					local tile = use(layout).tile
					return UDim2.fromOffset(tile.w, tile.h)
				end),
				Picture = s:Computed(function(use): number
					return use(layout).tile.picture
				end),
				Width = s:Computed(function(use): number
					return use(layout).tile.w
				end),
				OnClick = function()
					m.pick(id)
				end,
			})
	end)

	local function at(): (Fusion.Computed<UDim2>, Fusion.Computed<UDim2>)
		return scope:Computed(function(use): UDim2
			local r = use(layout).shelf
			return UDim2.fromOffset(r.left, r.top)
		end),
			scope:Computed(function(use): UDim2
				local r = use(layout).shelf
				return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
			end)
	end
	local position, size = at()
	local list = scope:New("ScrollingFrame")({
		Name = "Shelf",
		Position = position,
		Size = size,
		Visible = scope:Computed(function(use): boolean
			return use(m.kind) ~= Model.TRANSMOG and not use(m.setsOpen)
		end),
		CanvasSize = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(placed).height)
		end),
		ScrollingDirection = Enum.ScrollingDirection.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Wood.Tokens.BrassMid,
		[Out("CanvasPosition")] = canvas,
		[Children] = {
			view.ruler,
			scope:New("TextLabel")({
				Name = "Older",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(W.room, use(placed).title or 0)
				end),
				Size = UDim2.new(1, -20, 0, TITLE - 8),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(placed).title ~= nil
				end),
				Text = Text.T(scope, "wardrobe.older"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			tiles :: any,
		},
	}) :: ScrollingFrame
	view.watch(list)
	-- another shelf starts at its top
	local function toTop()
		list.CanvasPosition = Vector2.zero
	end
	scope:Observer(m.kind):onChange(toTop)
	scope:Observer(m.filter):onChange(toTop)
	scope:Observer(m.mountShown):onChange(toTop)
	-- a thing tried on from another window stands in view
	local start = Fusion.peek(m.tried)
	if start then
		task.defer(function()
			local spot = Fusion.peek(placed).at[start]
			if spot and list.Parent then
				list.CanvasPosition = Vector2.new(0, math.max(0, spot.y - W.room))
			end
		end)
	end

	return {
		control(scope, m, layout),
		list,
		Sets.shelf(scope, m, layout),
		-- S154: the weapon looks (the collection of item looks) in the place of the shelf and, unless a set is picked,
		-- the card
		WardrobeTransmog(scope, {
			Visible = scope:Computed(function(use): boolean
				return use(m.kind) == Model.TRANSMOG and not use(m.setsOpen)
			end),
			Position = position,
			Size = scope:Computed(function(use): UDim2
				local l = use(layout)
				local bottom = if use(m.set) then l.shelf.bottom else l.card.bottom
				return UDim2.fromOffset(l.shelf.right - l.shelf.left, bottom - l.shelf.top)
			end),
			GuideToSmith = m.props.GuideToSmith,
		}),
	}
end

return Shelf
