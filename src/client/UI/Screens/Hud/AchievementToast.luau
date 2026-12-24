--!strict
-- S151 (docs/DESIGN.md §20b): the achievement toast (layer Toasts, iron with a brass edge): a header, the name in the
-- display face, the category and the points, and the reward lines (title, cosmetic, Dragon Shards, gold). The catch-up
-- of old progress uses it with a summary line. It stays Config.Achievements.toastSeconds and goes on a click / touch.
-- PC: 440 x 104; phone (Device.Touch): 340 x 96. S151b: "View" (for a single achievement) opens the achievements
-- window on it.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): it is a banner of
-- UI/Notify's queue (AchievementController pushes it): the banner's place in the band under the target, one banner at a
-- time (so it waits for the zone, the area and the server's banners); it waits while a window is open, and a window
-- that opens while it shows puts it under the window's title bar (docs/UI-ZASADY.md §6). This file keeps its look.
-- Review 2026-11-10: the header and "View" are Small (Caption is for capitals only, UI-ZASADY §8).
-- HUD R02 komunikaty P6 (the VOICE volume; audit problem 6: 440 x 104 with reward lines was heavy): a ribbon
-- TopBand.RIBBON (360 x 64 on PC and touch) with a round medal, the header, the name and the category with the points;
-- the rewards wait in the achievements window (the whole ribbon opens it on the achievement, "›" says so; one without
-- a window entry closes on a click). A phone keeps its one row.
-- 2026-12-24 (owner: "a default emoji, not an icon in our style"): the medal and the phone's row draw `art` (a colour
-- icon, or a silhouette in the rank's colour) on dark iron; `glyph` only stands in for a picture that failed.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- What the toast shows (texts already in the viewer's language).
-- powroty-kronika: `edge` = the deed rank's colour (the frame and the seal's sign), `art` = the seal's picture (a
-- Logic/UiArt key), `glyph` = its plain stand-in.
export type View = {
	header: string,
	name: string,
	meta: string,
	reward: string,
	id: string?,
	edge: Color3?,
	art: string?,
	glyph: string?,
}

local AchievementToast = {}

-- Its size on PC and on a touch screen; a phone shows one row of HudLine height in its M zone (the name and "View").
AchievementToast.SIZE = table.freeze({
	pc = Vector2.new(TopBand.RIBBON.w, TopBand.RIBBON.h),
	touch = Vector2.new(TopBand.RIBBON.w, TopBand.RIBBON.h),
})
AchievementToast.PHONE_H = Theme.Size.HudLine

local VIEW_WIDTH = 96
local MEDAL = 44 -- HUD R02: the ribbon's medal
local MEDAL_ART = 34 -- the picture inside it
local PHONE_ICON = 26 -- the picture of the phone's row
local ARROW = 18 -- the "›" at the ribbon's right end

-- The look of `view` in the place UI/Notify gives it; `onView(id)`: the "View" button of a single achievement (S151b).
function AchievementToast.build(view: View, onView: ((id: string) -> ())?): (Scope, Notify.Live) -> Instance
	return function(scope: Scope, live: Notify.Live): Instance
		local viewable = onView ~= nil and view.id ~= nil
		local function openView()
			live.close()
			if onView and view.id then
				onView(view.id)
			end
		end
		if live.phone then
			-- one row in the M zone: the picture, the name, "View"; a tap elsewhere closes it
			return scope:New("Frame")({
				Name = "AchievementToast",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = view.edge or Theme.Brass.Bright, Thickness = Theme.Stroke.Normal }),
					ArtIcon(scope, {
						Name = "Icon",
						Key = view.art,
						Glyph = view.glyph or "❖",
						GlyphColor = view.edge or Theme.Brass.Bright,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(0, 6, 0.5, 0),
						Size = UDim2.fromOffset(PHONE_ICON, PHONE_ICON),
						Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Body },
					}),
					scope:New("TextLabel")({
						Name = "Name",
						Position = UDim2.fromOffset(PHONE_ICON + 12, 0),
						Size = UDim2.new(
							1,
							-(PHONE_ICON + 12 + Theme.Padding.Small + (if viewable then VIEW_WIDTH else 0)),
							1,
							0
						),
						BackgroundTransparency = 1,
						Text = view.name,
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Brass.Bright,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextButton")({
						Name = "Dismiss",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = "",
						ZIndex = 5,
						[OnEvent("Activated")] = live.close,
					}),
					scope:New("TextButton")({
						Name = "View",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -4, 0.5, 0),
						Size = UDim2.fromOffset(VIEW_WIDTH, Theme.Size.MinTouch),
						AutoButtonColor = false,
						BackgroundColor3 = Theme.Iron.Raised,
						Text = Text.T(scope, "ach.toast.view"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Brass.Bright,
						ZIndex = 6,
						Visible = viewable,
						[OnEvent("Activated")] = openView,
						[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
				},
			})
		end
		-- PC and touch: the ribbon (HUD R02 P6); a click opens the window on it, else closes the ribbon
		local textLeft = MEDAL + 22
		local function line(name: string, y: number, h: number, font: Font, size: number, color: Color3, text: string)
			return scope:New("TextLabel")({
				Name = name,
				Position = UDim2.fromOffset(textLeft, y),
				Size = UDim2.new(1, -(textLeft + ARROW + 12), 0, h),
				BackgroundTransparency = 1,
				Text = text,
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
			BackgroundTransparency = 0.08,
			[OnEvent("Activated")] = if viewable then openView else live.close,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = view.edge or Theme.Brass.Frame,
					Thickness = Theme.Stroke.Normal,
				}),
				-- a brass rule along the top: the ribbon's lit edge
				scope:New("Frame")({
					Name = "Lit",
					Position = UDim2.fromOffset(6, 2),
					Size = UDim2.new(1, -12, 0, 1),
					BorderSizePixel = 0,
					BackgroundColor3 = view.edge or Theme.Brass.Bright,
					BackgroundTransparency = 0.4,
				}),
				scope:New("Frame")({
					Name = "Medal",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, 10, 0.5, 0),
					Size = UDim2.fromOffset(MEDAL, MEDAL),
					BackgroundColor3 = Theme.Iron.Sunken,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						scope:New("UIStroke")({
							Color = view.edge or Theme.Brass.Light,
							Thickness = Theme.Stroke.Normal,
						}),
						ArtIcon(scope, {
							Name = "Icon",
							Key = view.art,
							Glyph = view.glyph or "❖",
							GlyphColor = view.edge or Theme.Brass.Bright,
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Size = UDim2.fromOffset(MEDAL_ART, MEDAL_ART),
							Label = { FontFace = Theme.Fonts.Display, TextSize = Theme.TextSize.Large },
						}),
					},
				}),
				line("Header", 6, 16, Theme.Fonts.BodyBold, Theme.TextSize.Tiny, Theme.Brass.Bright, view.header),
				line("Name", 21, 24, Theme.Fonts.Display, Theme.TextSize.Body, Theme.Iron.Heading, view.name),
				line("Meta", 45, 15, Theme.Fonts.Body, Theme.TextSize.Tiny, Theme.Iron.TextMuted, view.meta),
				scope:New("TextLabel")({
					Name = "Open",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -8, 0.5, 0),
					Size = UDim2.fromOffset(ARROW, ARROW),
					BackgroundTransparency = 1,
					Visible = viewable,
					Text = "›",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Brass.Bright,
				}),
			},
		})
	end
end

return AchievementToast
