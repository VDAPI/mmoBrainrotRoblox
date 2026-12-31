--!strict
-- S151 (docs/DESIGN.md §20b): the achievement toast (layer Toasts, iron with a brass edge): a header, the name in the
-- display face, the category and the points, and the reward lines (title, cosmetic, Dragon Shards, gold). The catch-up
-- of old progress uses it with a summary line. It stays Config.Achievements.toastSeconds and goes on a click / touch.
-- Owner 2026-12-31 ("they pop up in the middle, nobody knows what is going on"): a small news (class `note` of
-- UI/Notify's queue, AchievementController pushes it) at the screen's side, one look on every device: the picture, the
-- name and one quiet line; a click opens the achievements window on it. Several of a kind at once are one entry (the
-- view changes in place).
-- 2026-12-24 (owner: "a default emoji, not an icon in our style"): it draws `art` (a colour
-- icon, or a silhouette in the rank's colour) on dark iron; `glyph` only stands in for a picture that failed.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- What the entry shows (texts already in the viewer's language): `meta` is its second line.
-- powroty-kronika: `edge` = the deed rank's colour (the frame and the seal's sign), `art` = the seal's picture (a
-- Logic/UiArt key), `glyph` = its plain stand-in.
export type View = {
	name: string,
	meta: string,
	id: string?,
	edge: Color3?,
	art: string?,
	glyph: string?,
}

local AchievementToast = {}

AchievementToast.W = TopBand.NOTE.w
AchievementToast.H = TopBand.NOTE.h

local MEDAL = 34
local MEDAL_ART = 26 -- the picture inside it
local TEXT_LEFT = MEDAL + 16

-- The look of the entry in the place UI/Notify gives it; `onView(id)`: a click ("" = the book's first page).
function AchievementToast.build(view: Fusion.Value<View>, onView: (id: string) -> ()): (Scope, Notify.Live) -> Instance
	return function(scope: Scope, live: Notify.Live): Instance
		local function edge(fallback: Color3): any
			return scope:Computed(function(use): Color3
				return use(view).edge or fallback
			end)
		end
		local function line(name: string, y: number, h: number, font: Font, size: number, color: Color3): Instance
			return scope:New("TextLabel")({
				Name = name,
				-- one without a second line stands in the middle
				Position = if name == "Name"
					then scope:Computed(function(use): UDim2
						return UDim2.new(0, TEXT_LEFT, 0.5, if use(view).meta == "" then -h / 2 else y)
					end)
					else UDim2.new(0, TEXT_LEFT, 0.5, y),
				Size = UDim2.new(1, -(TEXT_LEFT + Theme.Padding.Small), 0, h),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local v = use(view)
					return if name == "Name" then v.name else v.meta
				end),
				FontFace = font,
				TextSize = size,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		end
		return scope:New("TextButton")({
			Name = "AchievementToast",
			Size = UDim2.fromScale(1, 1),
			AutoButtonColor = false,
			Text = "",
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = Theme.HudAlpha,
			[OnEvent("Activated")] = function()
				local id = Fusion.peek(view).id
				live.close()
				onView(id or "")
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = edge(Theme.Brass.Line),
					Thickness = Theme.Stroke.Thin,
					Transparency = 0.35,
				}),
				scope:New("Frame")({
					Name = "Medal",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, 7, 0.5, 0),
					Size = UDim2.fromOffset(MEDAL, MEDAL),
					BackgroundColor3 = Theme.Iron.Sunken,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						scope:New("UIStroke")({ Color = edge(Theme.Brass.Light), Thickness = Theme.Stroke.Thin }),
						scope:Computed(function(use, inner: any): Instance
							local v = use(view)
							return ArtIcon(inner, {
								Name = "Icon",
								Key = v.art,
								Glyph = v.glyph or "❖",
								GlyphColor = v.edge or Theme.Brass.Bright,
								AnchorPoint = Vector2.new(0.5, 0.5),
								Position = UDim2.fromScale(0.5, 0.5),
								Size = UDim2.fromOffset(MEDAL_ART, MEDAL_ART),
								Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Body },
							})
						end) :: any,
					},
				}),
				line("Name", -22, 22, Theme.Fonts.BodyBold, Theme.TextSize.Body, Theme.Iron.Heading),
				line("Meta", 1, 19, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Iron.TextMuted),
			},
		})
	end
end

return AchievementToast
