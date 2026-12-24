--!strict
-- A list row that folds out (owner 2026-12-09: "żeby była sama nazwa, a to w opcji rozwijanej, wtedy będzie czytelniej,
-- np. po kliknięciu"). The teleport lists (the portals' and the city gates' "Dokąd?", the Map Stone's places) show a
-- place by its name only. A click on the name folds out what is there: the levels, the monsters, the hunting ground's
-- EXP and drops, the stone's button. A second click folds it back. The caller keeps which row is open (one at a time).
-- The head is a touch target (`Height`, at least Theme.Size.MinTouch). It holds the level band's stripe (optional), the
-- name ("🔒 " before it when locked) and small marks at its right (★, ◈; rich text). Last comes the fold arrow, Builder
-- Sans' ▲ turned as in Components/Section (90° folded, 180° open). A selected row (the portal's choice) has the brass
-- frame. The body is built when the row opens and destroyed when it folds (`Build`); it stands under the head, as tall
-- as its lines.
-- HUD R02 kontrolki (family A): the fold arrow is Components/Chevron (the atlas' brass chevron, ▲ turned as the
-- fallback), the lock a hudicons picture before the name (🔒 while the sheet has no id), hover lights the rim amber
-- (Theme.Accent) and the selected row keeps the brass frame.
--
--   FoldRow.new(scope, { Title = name, Open = isOpen, OnToggle = toggle, Build = function(s) return { lines } end })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Chevron = require(script.Parent.Chevron)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Title: string,
	Open: UsedAs<boolean>,
	OnToggle: () -> (),
	Build: (Scope) -> { Instance }, -- the folded-out lines, top to bottom
	Height: number?, -- the head (default Theme.Size.RowHeight)
	Locked: boolean?, -- "🔒 " before the name, the row dimmed
	Selected: UsedAs<boolean>?, -- the brass frame (the portal's choice)
	Stripe: Color3?, -- the level band's colour at the left
	Marks: string?, -- rich text at the right of the name
	MarkArts: { { art: string, glyph: string } }?, -- 2026-12-24: pictures there instead (Logic/UiArt keys, at most 2)
	LayoutOrder: number?,
	Name: string?,
}

local FoldRow = {}

-- The head's insets: the name's left edge (after the stripe), the arrow's room at the right and the marks' room.
FoldRow.INDENT = 20
local ARROW_ROOM = 34
-- R02: the chevron's square and the lock picture's (Components/Chevron, hudicons st_locked with 🔒 as the fallback)
local ARROW = 18
local LOCK = 18
local MARKS_W = 64
local MARK_ART = 22
-- Under the body's last line.
FoldRow.BOTTOM = 10
-- Between the body's lines.
FoldRow.GAP = 4

function FoldRow.new(scope: Scope, props: Props): Instance
	local height = props.Height or Theme.Size.RowHeight
	local hover = scope:Value(false)
	local selected: UsedAs<boolean> = props.Selected or false
	local marks = props.Marks
	local arts: { { art: string, glyph: string } } = props.MarkArts or {}
	local reserve = ARROW_ROOM
		+ (if marks and marks ~= "" then MARKS_W else 0)
		+ #arts * (MARK_ART + Theme.Padding.Tiny)
	local artIcons: { Instance } = {}
	for i, mark in ipairs(arts) do
		table.insert(
			artIcons,
			ArtIcon(scope, {
				Name = `Mark{i}`,
				Key = mark.art,
				Glyph = mark.glyph,
				GlyphColor = Theme.Paper.Heading,
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -ARROW_ROOM - (#arts - i) * (MARK_ART + Theme.Padding.Tiny), 0.5, 0),
				Size = UDim2.fromOffset(MARK_ART, MARK_ART),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			})
		)
	end
	local lockRoom = if props.Locked then LOCK + Theme.Padding.Tiny else 0
	return scope:New("Frame")({
		Name = props.Name or "FoldRow",
		LayoutOrder = props.LayoutOrder or 0,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(selected) or use(hover) then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		BackgroundTransparency = if props.Locked then 0.45 else 0,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(selected) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = scope:Computed(function(use): Color3
					if use(selected) then
						return Theme.Brass.Frame
					end
					return if use(hover) then Theme.Accent.Top else Theme.Paper.Rule
				end),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:New("TextButton")({
				Name = "Head",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, height),
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				Text = "",
				[OnEvent("MouseEnter")] = function()
					hover:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hover:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					props.OnToggle()
				end,
				[Children] = {
					if props.Stripe
						then scope:New("Frame")({
							Name = "Band",
							Position = UDim2.fromOffset(6, 8),
							Size = UDim2.new(0, 6, 1, -16),
							BackgroundColor3 = props.Stripe,
							BorderSizePixel = 0,
						})
						else nil :: any,
					if props.Locked
						then ArtIcon(scope, {
							Name = "Lock",
							Key = UiArt.hudIcon("st_locked"),
							Glyph = "■",
							GlyphColor = Theme.Paper.TextMuted,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.new(0, FoldRow.INDENT, 0.5, 0),
							Size = UDim2.fromOffset(LOCK, LOCK),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
						}) :: any
						else nil,
					scope:New("TextLabel")({
						Name = "Title",
						Position = UDim2.fromOffset(FoldRow.INDENT + lockRoom, 0),
						Size = UDim2.new(1, -(FoldRow.INDENT + lockRoom + reserve), 1, 0),
						BackgroundTransparency = 1,
						Text = props.Title,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = if props.Locked then Theme.Paper.TextMuted else Theme.Paper.Text,
					}),
					if marks and marks ~= ""
						then scope:New("TextLabel")({
							Name = "Marks",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -ARROW_ROOM, 0, 0),
							Size = UDim2.new(0, MARKS_W, 1, 0),
							BackgroundTransparency = 1,
							RichText = true,
							Text = marks,
							TextXAlignment = Enum.TextXAlignment.Right,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Heading,
						})
						else nil :: any,
					artIcons :: any,
					Chevron(scope, {
						Name = "Arrow",
						Open = props.Open,
						Size = ARROW,
						Color = scope:Computed(function(use): Color3
							return if use(hover) then Theme.Accent.Top else Theme.Paper.TextMuted
						end),
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -10, 0.5, 0),
					}),
				},
			}),
			scope:Computed(function(use, s: Scope): Instance?
				if not use(props.Open) then
					return nil
				end
				return s:New("Frame")({
					Name = "Body",
					LayoutOrder = 2,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, FoldRow.INDENT),
							PaddingRight = UDim.new(0, 12),
							PaddingBottom = UDim.new(0, FoldRow.BOTTOM),
						}),
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, FoldRow.GAP),
						}),
						props.Build(s) :: any,
					},
				})
			end) :: any,
		},
	})
end

-- A line of the body: Small text, wrapped (the whole line shows, on more lines when it must); `reserve` keeps room at
-- its right (an (i) beside it).
function FoldRow.line(
	scope: Scope,
	order: number,
	text: string,
	color: Color3?,
	bold: boolean?,
	rich: boolean?,
	reserve: number?
): Instance
	return scope:New("TextLabel")({
		Name = "Line",
		LayoutOrder = order,
		Size = UDim2.new(1, -(reserve or 0), 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		RichText = rich == true,
		Text = text,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		FontFace = if bold then Theme.Fonts.BodyBold else Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.TextMuted,
	})
end

return FoldRow
