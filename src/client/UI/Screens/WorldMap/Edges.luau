--!strict
-- Audit R01 P7 (owner 2026-12-15): party members and the quest goal never vanish from the world map.
-- - On the shown map but outside the view: an arrow on the view's edge (Logic/MapEdge) on the plate of its symbol,
--   with the distance from the player when the player stands on that map. A tap centres the map on it.
-- - On another map: a chip at the top of the view ("● Ania → Mroczny Bór", "★ Cel questa → Łąki"); a tap shows
--   that map centred on it.
-- Built once per window (5 arrows, 5 chips); `step` only moves and retexts them. Parented to the view (not the
-- canvas), so it keeps one size and is clipped by the view.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MapEdge = require(ReplicatedStorage.Shared.Logic.MapEdge)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

type Scope = Fusion.Scope<typeof(Fusion)>

local Edges = {}

local SLOTS = 5 -- up to 4 party members and the quest goal
local PLATE = 30
local GLYPH_ART = 18
local INSET = 26 -- pixels between the arrow's middle and the view's edge
local TIP = 22 -- pixels from the arrow's middle to its tip

-- A thing to keep visible. On the shown map: `pixel` (canvas pixel); elsewhere: `away` (the other map's name).
export type Target = {
	glyph: string, -- the plain sign when `art` did not load
	art: string?, -- its picture (Logic/UiArt key), as on the map
	color: Color3,
	name: string,
	map: string,
	x: number, -- map-relative studs (for centring)
	z: number,
	pixel: Vector2?,
	away: string?,
	distance: number?, -- studs from the player (only when the player is on the shown map)
}

export type Props = {
	View: Frame,
	Top: number, -- pixels from the view's top to the chips (phone: under the icon row)
	OnPick: (map: string, x: number, z: number) -> (),
	Consume: () -> (), -- a button took the press (no ground tap)
}

export type Api = {
	-- Places the arrows and chips. `center`: the canvas pixel in the view's middle, `zoom`: the canvas scale,
	-- `size`: the view's size in unscaled pixels.
	step: (targets: { Target }, center: Vector2, zoom: number, size: Vector2) -> (),
}

type Slot = { button: TextButton, glyph: TextLabel, tip: TextLabel, stroke: UIStroke, distance: TextLabel }
type Chip = { button: TextButton, glyph: TextLabel, label: TextLabel }

function Edges.new(scope: Scope, props: Props): Api
	local frame = Instance.new("Frame")
	frame.Name = "Edges"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundTransparency = 1
	frame.ZIndex = 20
	frame.Parent = props.View
	table.insert(scope, frame)

	local picks: { [Instance]: { map: string, x: number, z: number } } = {}
	local function onTap(button: GuiButton)
		table.insert(
			scope,
			button.Activated:Connect(function()
				props.Consume()
				local pick = picks[button]
				if pick then
					props.OnPick(pick.map, pick.x, pick.z)
				end
			end)
		)
	end

	local slots: { Slot } = {}
	for i = 1, SLOTS do
		local button = Instance.new("TextButton")
		button.Name = `Arrow{i}`
		button.AnchorPoint = Vector2.new(0.5, 0.5)
		button.Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch)
		button.BackgroundTransparency = 1
		button.AutoButtonColor = false
		button.Text = ""
		button.ZIndex = 21
		button.Visible = false
		button.Parent = frame
		local plate = Instance.new("Frame")
		plate.AnchorPoint = Vector2.new(0.5, 0.5)
		plate.Position = UDim2.fromScale(0.5, 0.5)
		plate.Size = UDim2.fromOffset(PLATE, PLATE)
		plate.BackgroundColor3 = Theme.Iron.Surface
		plate.ZIndex = 22
		plate.Parent = button
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = plate
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = 2
		stroke.Parent = plate
		local glyph = Instance.new("TextLabel")
		glyph.AnchorPoint = Vector2.new(0.5, 0.5)
		glyph.Position = UDim2.fromScale(0.5, 0.5)
		glyph.Size = UDim2.fromOffset(PLATE, PLATE)
		glyph.BackgroundTransparency = 1
		glyph.FontFace = Theme.Fonts.BodyBold
		glyph.TextSize = Theme.TextSize.Body
		glyph.ZIndex = 23
		glyph.Parent = button
		UiArtState.decorate(glyph, nil, { size = GLYPH_ART })
		local tip = Instance.new("TextLabel")
		tip.AnchorPoint = Vector2.new(0.5, 0.5)
		tip.Size = UDim2.fromOffset(16, 16)
		tip.BackgroundTransparency = 1
		tip.Text = "▲"
		tip.FontFace = Theme.Fonts.BodyBold
		tip.TextSize = Theme.TextSize.Small
		tip.TextStrokeTransparency = 0.3
		tip.ZIndex = 23
		tip.Parent = button
		local distance = Instance.new("TextLabel")
		distance.AnchorPoint = Vector2.new(0.5, 0.5)
		distance.Size = UDim2.fromOffset(64, 18)
		distance.BackgroundTransparency = 1
		distance.FontFace = Theme.Fonts.BodyBold
		distance.TextSize = Theme.TextSize.Caption
		distance.TextColor3 = Theme.Iron.Text
		distance.TextStrokeTransparency = 0.25
		distance.ZIndex = 23
		distance.Parent = button
		onTap(button)
		slots[i] = { button = button, glyph = glyph, tip = tip, stroke = stroke, distance = distance }
	end

	local list = Instance.new("Frame")
	list.Name = "Away"
	list.AnchorPoint = Vector2.new(0.5, 0)
	list.Position = UDim2.new(0.5, 0, 0, props.Top)
	list.Size = UDim2.fromOffset(0, 0)
	list.AutomaticSize = Enum.AutomaticSize.XY
	list.BackgroundTransparency = 1
	list.ZIndex = 24
	list.Parent = frame
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.Padding = UDim.new(0, 4)
	layout.Parent = list
	local chips: { Chip } = {}
	for i = 1, SLOTS do
		local button = Instance.new("TextButton")
		button.Name = `Away{i}`
		button.LayoutOrder = i
		button.Size = UDim2.fromOffset(0, 30)
		button.AutomaticSize = Enum.AutomaticSize.X
		button.BackgroundColor3 = Theme.Iron.Surface
		button.BackgroundTransparency = 0.1
		button.AutoButtonColor = true
		button.Text = ""
		button.ZIndex = 25
		button.Visible = false
		button.Parent = list
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = button
		local stroke = Instance.new("UIStroke")
		stroke.Color = Theme.Brass.Line
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = button
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 12)
		padding.PaddingRight = UDim.new(0, 12)
		padding.Parent = button
		local row = Instance.new("UIListLayout")
		row.FillDirection = Enum.FillDirection.Horizontal
		row.VerticalAlignment = Enum.VerticalAlignment.Center
		row.SortOrder = Enum.SortOrder.LayoutOrder
		row.Padding = UDim.new(0, 5)
		row.Parent = button
		local glyph = Instance.new("TextLabel")
		glyph.LayoutOrder = 1
		glyph.Size = UDim2.fromOffset(GLYPH_ART, GLYPH_ART)
		glyph.BackgroundTransparency = 1
		glyph.FontFace = Theme.Fonts.BodyBold
		glyph.TextSize = Theme.TextSize.Small
		glyph.ZIndex = 26
		glyph.Parent = button
		UiArtState.decorate(glyph, nil, { size = GLYPH_ART })
		local label = Instance.new("TextLabel")
		label.LayoutOrder = 2
		label.Size = UDim2.fromScale(0, 1)
		label.AutomaticSize = Enum.AutomaticSize.X
		label.BackgroundTransparency = 1
		label.FontFace = Theme.Fonts.BodyBold
		label.TextSize = Theme.TextSize.Small
		label.TextColor3 = Theme.Iron.Text
		label.RichText = true
		label.ZIndex = 26
		label.Parent = button
		onTap(button)
		chips[i] = { button = button, glyph = glyph, label = label }
	end

	local function escape(text: string): string
		return (string.gsub(string.gsub(string.gsub(text, "&", "&amp;"), "<", "&lt;"), ">", "&gt;"))
	end
	local function setText(object: TextLabel, text: string)
		if object.Text ~= text then
			object.Text = text
		end
	end

	return {
		step = function(targets: { Target }, center: Vector2, zoom: number, size: Vector2)
			local used, chipsUsed = 0, 0
			for _, target in targets do
				if target.pixel and used < SLOTS then
					local px, py =
						MapEdge.toView(target.pixel.X, target.pixel.Y, center.X, center.Y, zoom, size.X, size.Y)
					local placed = MapEdge.place(px, py, size.X, size.Y, INSET)
					if not placed.inside then
						used += 1
						local slot = slots[used]
						slot.button.Position = UDim2.fromOffset(placed.x, placed.y)
						setText(slot.glyph, target.glyph)
						slot.glyph.TextColor3 = target.color
						UiArtState.retarget(slot.glyph, target.art, target.color)
						slot.stroke.Color = target.color
						slot.tip.TextColor3 = target.color
						slot.tip.Rotation = placed.angle
						local tip = Vector2.new(placed.dx, placed.dy) * TIP
						slot.tip.Position = UDim2.new(0.5, tip.X, 0.5, tip.Y)
						-- the distance on the inner side of the plate, never against the edge
						local inner = Vector2.new(placed.dx, placed.dy) * -(PLATE / 2 + 14)
						slot.distance.Position = UDim2.new(0.5, inner.X, 0.5, inner.Y)
						slot.distance.Visible = target.distance ~= nil
						if target.distance then
							setText(
								slot.distance,
								Text.now("worldmap.edge.distance", { n = math.floor(target.distance) })
							)
						end
						picks[slot.button] = { map = target.map, x = target.x, z = target.z }
						slot.button.Visible = true
					end
				elseif target.away and chipsUsed < SLOTS then
					chipsUsed += 1
					local chip = chips[chipsUsed]
					setText(chip.glyph, target.glyph)
					chip.glyph.TextColor3 = target.color
					UiArtState.retarget(chip.glyph, target.art, target.color)
					setText(
						chip.label,
						Text.now("worldmap.edge.away", { name = escape(target.name), map = escape(target.away) })
					)
					picks[chip.button] = { map = target.map, x = target.x, z = target.z }
					chip.button.Visible = true
				end
			end
			for i = used + 1, SLOTS do
				slots[i].button.Visible = false
			end
			for i = chipsUsed + 1, SLOTS do
				chips[i].button.Visible = false
			end
		end,
	}
end

return Edges
