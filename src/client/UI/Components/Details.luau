--!strict
-- Shared collapsible section (2026-10-21, owner: too many detailed descriptions make the game hard to read). A window
-- keeps its short text visible and puts the rest under a "More ›" header; a click / tap shows it and the header turns
-- into "Less ▼". Closed by default. With `Key` the open state is remembered for the session (Details.isOpen(key)), so a
-- window that is rebuilt (language, tab, reopening) keeps it. Full width, grows with its content (AutomaticSize Y).
--
--   Details.new(scope, { Key = "craft.rules", Children = { ...labels... }, LayoutOrder = 5 })
--   Details.new(scope, { Build = function(s) return { ...built only while open... } end })
--
-- Recipe "short line + (i)": docs/JAK-DODAC.md.
-- UI plan 2026-11-10 (package C): the header always reads "Więcej ›" / "Mniej ▼" (ui.details.more / less), the one
-- word for "the rest of this text" in every window and modal; MoreText / LessText stay only for the windows that still
-- pass their own words until they move to the standard header (packages D and E).
-- HUD R02 kontrolki (family A, "Znaki strzałek"): the header's arrow is Components/Chevron (the atlas' brass chevron,
-- turned open) after the word; the word drops its own trailing › / ▼ (the texts keep them for the places that
-- still print them). Hover turns the word amber (Theme.Accent).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Chevron = require(script.Parent.Chevron)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Key: string?, -- remembers the open state for the session under this key (nil: closed whenever built)
	Open: Fusion.Value<boolean>?, -- the caller's own state (wins over Key)
	Children: { Instance }?, -- the hidden content (built at once, shown while open)
	Build: ((Scope) -> any)?, -- or the content built on opening and destroyed on closing (long texts, many rows)
	MoreText: UsedAs<string>?, -- legacy: header while closed (default "Więcej ›", ui.details.more)
	LessText: UsedAs<string>?, -- legacy: header while open (default "Mniej ▼", ui.details.less)
	Surface: Theme.SurfaceName?, -- "paper" (default) or "iron"
	Padding: number?, -- space between the content rows (default 4)
	LayoutOrder: UsedAs<number>?,
	Position: UsedAs<UDim2>?,
	Size: UsedAs<UDim2>?, -- default full width, height from the content
	Visible: UsedAs<boolean>?,
	Name: string?,
}

local HEADER_PC = 26
local CHEVRON = 14

-- "Więcej ›" -> "Więcej": the header draws its own chevron.
local MARKS = { "›", "▼", "▶", "▲" }
local function bare(text: string): string
	for _, mark in MARKS do
		if #text > #mark and string.sub(text, -#mark) == mark then
			return (string.gsub(string.sub(text, 1, -#mark - 1), "%s+$", ""))
		end
	end
	return text
end

local Details = {}

-- Open states of the keyed sections for this session.
local remembered: { [string]: boolean } = {}

function Details.isOpen(key: string): boolean
	return remembered[key] == true
end

function Details.setOpen(key: string, open: boolean)
	if open then
		remembered[key] = true
	else
		remembered[key] = nil
	end
end

function Details.new(scope: Scope, props: Props): Instance
	local key = props.Key
	local open: Fusion.Value<boolean> = props.Open
		or scope:Value(if key then Details.isOpen(key) else false) :: Fusion.Value<boolean>
	if key then
		scope:Observer(open):onChange(function()
			Details.setOpen(key, Fusion.peek(open))
		end)
	end
	local roles = Theme.surface(props.Surface)
	local hovered = scope:Value(false)
	local word = scope:Computed(function(use): string
		if use(open) then
			return bare(if props.LessText then use(props.LessText) else Text.get(use, "ui.details.less"))
		end
		return bare(if props.MoreText then use(props.MoreText) else Text.get(use, "ui.details.more"))
	end)
	local tint = scope:Computed(function(use): Color3
		return if use(hovered) then Theme.Accent.Top else roles.Link
	end)

	local body: any
	if props.Build then
		local build = props.Build
		body = scope:Computed(function(use, s: Scope): any
			return if use(open) then build(s) else {}
		end)
	else
		body = props.Children or {}
	end

	return scope:New("Frame")({
		Name = props.Name or "Details",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		Visible = props.Visible,
		Size = props.Size or UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 2),
			}),
			scope:New("TextButton")({
				Name = "Header",
				LayoutOrder = 1,
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				-- touch: a full row of at least Theme.Size.MinTouch; PC: a slim line
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, if use(Device.Touch) then Theme.Size.MinTouch else HEADER_PC)
				end),
				Text = "",
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					open:set(not Fusion.peek(open))
				end,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Tiny),
					}),
					scope:New("TextLabel")({
						Name = "Word",
						LayoutOrder = 1,
						BackgroundTransparency = 1,
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(
								0,
								TextMeasure.width(use, use(word), Theme.Fonts.BodyBold, Theme.TextSize.Small),
								1,
								0
							)
						end),
						Text = word,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = tint,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					Chevron(scope, {
						LayoutOrder = 2,
						Open = open,
						Size = CHEVRON,
						Color = tint,
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Body",
				LayoutOrder = 2,
				Visible = open,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, props.Padding or 4),
					}),
					body,
				},
			}),
		},
	})
end

return Details
