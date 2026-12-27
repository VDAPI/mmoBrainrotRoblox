--!strict
-- "What has changed" letter (S153, docs/DESIGN.md §11): the Data/Changelog entries the controller picked (the new ones
-- after the last read, or the latest ones from the game menu), newest first, on parchment: a heading, each entry with
-- its date (SectionLabel), title and text, scrolled, and "To the game" at the bottom. Static: the list is fixed when
-- the window opens (ReturningController).
-- 2026-10-21 (owner: too many descriptions): each entry shows its date and title, its text is folded;
-- only the newest entry opens unfolded.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's window parts: the
-- heading and the entries scroll in the window (Window.Parts `Scroll`) and "To the game" is its pinned footer.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local Changelog = require(ReplicatedStorage.Shared.Data.Changelog)
local Chevron = require(script.Parent.Parent.Components.Chevron)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Window = require(script.Parent.Parent.Components.Window)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Entries: { Changelog.Entry }, -- newest first
	Close: () -> (),
}

local function dateArgs(day: number): { [string]: any }
	local y, m, d = Time.civil(day * 86400)
	return { d = string.format("%02d", d), m = string.format("%02d", m), y = y }
end

-- UI review 2: an entry is one row to click (the title, the date, the arrow); its text folds out under it.
local function entryCard(scope: Scope, order: number, entry: Changelog.Entry, startOpen: boolean): Instance
	local open = scope:Value(startOpen)
	local hovered = scope:Value(false)
	return scope:New("Frame")({
		Name = entry.key,
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:New("TextButton")({
				Name = "Row",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				AutoButtonColor = false,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(hovered) then Theme.Paper.Hover else Theme.Paper.Raised
				end),
				BackgroundTransparency = 0.25,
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
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("TextLabel")({
						Name = "Title",
						Position = UDim2.fromOffset(12, 0),
						Size = UDim2.new(1, -(12 + 130 + 36), 1, 0),
						BackgroundTransparency = 1,
						Text = Text.T(scope, `changelog.{entry.key}.title`),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						Name = "Date",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -36, 0, 0),
						Size = UDim2.new(0, 120, 1, 0),
						BackgroundTransparency = 1,
						Text = Text.T(scope, "changelog.date", dateArgs(entry.day)),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					Chevron(scope, {
						Open = open,
						Size = 14,
						Color = Theme.Paper.TextMuted,
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -12, 0.5, 0),
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Body",
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = open,
				Text = Text.T(scope, `changelog.{entry.key}.body`),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = scope:New("UIPadding")({
					PaddingLeft = UDim.new(0, 12),
					PaddingRight = UDim.new(0, 12),
					PaddingTop = UDim.new(0, 8),
					PaddingBottom = UDim.new(0, 8),
				}),
			}),
		},
	})
end

local function WhatsNew(scope: Scope, props: Props): Window.Parts
	local cards: { Instance } = {}
	for i, entry in props.Entries do
		-- only the newest entry opens unfolded (decision 2026-10-21)
		table.insert(cards, entryCard(scope, i, entry, i == 1))
	end
	return {
		Scroll = true,
		Content = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("TextLabel")({
				Name = "Header",
				LayoutOrder = 0,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = Text.T(scope, "changelog.window.header"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			cards :: any,
		},
		Footer = Button(scope, {
			Name = "ToTheGame",
			Size = UDim2.fromOffset(220, Theme.Size.ButtonHeight),
			Text = Text.T(scope, "changelog.window.close"),
			Variant = "primary",
			OnClick = props.Close,
		}),
	}
end

return WhatsNew
