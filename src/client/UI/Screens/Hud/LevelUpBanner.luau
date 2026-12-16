--!strict
-- HUD R02 komunikaty P2 (owner question 10 accepted, audit problem 1: a level-up was an ordinary toast, followed by
-- up to two more): the level-up fanfare, the SHOUT volume. One message of UI/Notify's queue (class `levelUp`, a banner
-- that goes before every other banner, Logic/NoticeQueue.SECONDS.levelUp, never held in combat): on PC and a tablet a
-- medal with the new level (80 px, about 85% of the mock-up's 96) over soft rays (the hudfx "rays" piece at 40%, drawn
-- in code while the sheet has no id), the amber ribbon "Level up!" and up to three reward chips ("+5 stats", "+1 path"
-- with a red dot while there is something to spend, "+1 skills"); a phone's M zone one line (a small medal, the level
-- and the rewards). Controllers/EffectsController pushes it once instead of three toasts. It is a message, not a HUD
-- element of the player's layout (Logic/HudLayout): UI/Notify places it in the band.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local LevelUpBanner = {}

-- What the fanfare says: the new level and the points it gave (0: no chip); `pathDot`: the path points can be spent
-- now (a class with paths), so their chip carries the red dot.
export type Gains = { level: number, stats: number, path: number, skills: number, pathDot: boolean }

local MEDAL = 80
local RIBBON = Vector2.new(236, 36)
local RIBBON_OVERLAP = 12 -- the ribbon sits this far over the medal's bottom
local CHIP_H = 26
local CHIP_SIZE = Theme.TextSize.Tiny
local CHIP_GAP = 8
local NUMBER = 22 -- the chip's round "+N"
local DOT = 7
-- UI/Notify's message group clips 8 px outside its place: the rays (centred on the medal, MEDAL_TOP down) stay in it
local MEDAL_TOP = 4
local RAYS = MEDAL + 2 * (MEDAL_TOP + 8) - 4
local POP = TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out)

-- The reward chips' texts in order: "+N" and its word, and whether it has the dot.
type Chip = { n: number, word: string, dot: boolean }
local function chipsOf(g: Gains): { Chip }
	local out: { Chip } = {}
	if g.stats > 0 then
		table.insert(out, { n = g.stats, word = Text.now("hud.levelUp.stats"), dot = false })
	end
	if g.path > 0 then
		table.insert(out, { n = g.path, word = Text.now("hud.levelUp.path"), dot = g.pathDot })
	end
	if g.skills > 0 then
		table.insert(out, { n = g.skills, word = Text.now("hud.levelUp.skills"), dot = false })
	end
	return out
end

-- The rays behind the medal: the atlas piece, else eight soft beams drawn in code; both turn slowly.
local function rays(s: Scope, spin: Fusion.Value<number>): Instance
	local id, r = UiArt.regionArt(UiArt.hudFx("rays"))
	if id and r then
		return s:New("ImageLabel")({
			Name = "Rays",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(0.5, 0, 0, MEDAL_TOP + MEDAL / 2),
			Size = UDim2.fromOffset(RAYS, RAYS),
			BackgroundTransparency = 1,
			Image = id,
			ImageRectOffset = Vector2.new(r.x, r.y),
			ImageRectSize = Vector2.new(r.w, r.h),
			ImageColor3 = Theme.Accent.Glow,
			ImageTransparency = 0.6,
			Rotation = spin,
		})
	end
	local beams: { Instance } = {}
	for i = 0, 7 do
		table.insert(
			beams,
			s:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, 0, 0, if i % 2 == 0 then 6 else 3),
				Rotation = i * 22.5,
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Accent.Glow,
				[Children] = s:New("UIGradient")({
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 1),
						NumberSequenceKeypoint.new(0.5, 0.55),
						NumberSequenceKeypoint.new(1, 1),
					}),
				}),
			})
		)
	end
	return s:New("Frame")({
		Name = "Rays",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 0, 0, MEDAL_TOP + MEDAL / 2),
		Size = UDim2.fromOffset(RAYS, RAYS),
		BackgroundTransparency = 1,
		Rotation = spin,
		[Children] = beams,
	})
end

-- The medal: a round amber disc in a brass ring, "LEVEL" in small capitals over the number.
local function medal(s: Scope, level: number, size: number, small: boolean): Instance
	local parts: { Instance } = {
		s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
		s:New("UIStroke")({ Color = Theme.Brass.Light, Thickness = if small then 2 else 3 }),
		s:New("UIGradient")({
			Rotation = 90,
			Color = ColorSequence.new(Theme.Iron.Raised, Theme.Iron.Sunken),
		}),
		s:New("TextLabel")({
			Name = "Level",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, if small then 0.5 else 0.58),
			Size = UDim2.fromScale(1, 0.6),
			BackgroundTransparency = 1,
			Text = tostring(level),
			FontFace = Theme.Fonts.Numbers,
			TextSize = if small then Theme.TextSize.Body else Theme.TextSize.Title + 4,
			TextColor3 = Theme.Iron.Heading,
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = 0.4,
		}),
	}
	if not small then
		table.insert(
			parts,
			s:New("TextLabel")({
				Name = "Caption",
				Position = UDim2.fromScale(0, 0.16),
				Size = UDim2.new(1, 0, 0, 14),
				BackgroundTransparency = 1,
				Text = Text.T(s, "hud.levelUp.medal"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Brass.Bright,
			})
		)
	end
	return s:New("Frame")({
		Name = "Medal",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, if small then 0 else MEDAL_TOP),
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = Theme.Plain,
		ZIndex = 2,
		[Children] = parts,
	})
end

-- The amber ribbon with its title, notched by two dark wedges at its ends.
local function ribbon(s: Scope): Instance
	local title = Text.now("hud.levelUp.title")
	local function tail(x: number): Instance
		return s:New("Frame")({
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(x, 0.5),
			Size = UDim2.fromOffset(RIBBON.Y * 0.7, RIBBON.Y * 0.7),
			Rotation = 45,
			BorderSizePixel = 0,
			BackgroundColor3 = Theme.Accent.Deep,
			ZIndex = 2,
			[Children] = s:New("UIStroke")({ Color = Theme.Accent.EdgeDark, Thickness = 1 }),
		})
	end
	return s:New("Frame")({
		Name = "Ribbon",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, MEDAL_TOP + MEDAL - RIBBON_OVERLAP),
		Size = UDim2.fromOffset(RIBBON.X, RIBBON.Y),
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			tail(0.02),
			tail(0.98),
			s:New("Frame")({
				Name = "Band",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, -RIBBON.Y * 0.5, 1, 0),
				BackgroundColor3 = Theme.Plain,
				ZIndex = 3,
				[Children] = {
					s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					s:New("UIStroke")({ Color = Theme.Accent.EdgeDark, Thickness = Theme.Stroke.Normal }),
					s:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Accent.Hot, Theme.Accent.Base),
					}),
					s:New("TextLabel")({
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = title,
						FontFace = Theme.Fonts.Display,
						TextSize = s:Computed(function(use): number
							return TextMeasure.fitSize(
								use,
								title,
								Theme.Fonts.Display,
								Theme.TextSize.Large,
								Theme.TextSize.Small,
								RIBBON.X - RIBBON.Y
							)
						end),
						TextColor3 = Theme.Accent.Text,
						ZIndex = 4,
					}),
				},
			}),
		},
	})
end

-- A reward chip: the round "+N" and its word, the red dot at its corner while something waits to be spent.
local function chip(s: Scope, order: number, c: Chip): Instance
	local plus = `+{c.n}`
	local parts: { Instance } = {
		s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
		s:New("UIStroke")({
			ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
			Color = Theme.Brass.Frame,
			Thickness = Theme.Stroke.Thin,
		}),
		s:New("Frame")({
			Name = "Number",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(0, 2, 0.5, 0),
			Size = UDim2.fromOffset(NUMBER, NUMBER),
			BackgroundColor3 = Theme.Accent.Base,
			[Children] = {
				s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
				s:New("TextLabel")({
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Text = plus,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = CHIP_SIZE,
					TextColor3 = Theme.Accent.Text,
				}),
			},
		}),
		s:New("TextLabel")({
			Name = "Word",
			Position = UDim2.fromOffset(NUMBER + 8, 0),
			Size = UDim2.new(1, -(NUMBER + 8), 1, 0),
			BackgroundTransparency = 1,
			Text = c.word,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = CHIP_SIZE,
			TextColor3 = Theme.Iron.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
	}
	if c.dot then
		table.insert(
			parts,
			s:New("Frame")({
				Name = "Dot",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(1, -4, 0, 4),
				Size = UDim2.fromOffset(DOT, DOT),
				BackgroundColor3 = Theme.Badge.Urgent,
				[Children] = s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			})
		)
	end
	return s:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = s:Computed(function(use): UDim2
			local word = TextMeasure.width(use, c.word, Theme.Fonts.BodyBold, CHIP_SIZE)
			return UDim2.fromOffset(NUMBER + 8 + word + 8, CHIP_H)
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.1,
		[Children] = parts,
	})
end

-- A phone's one line: the small medal, "Level 38!" and the rewards as "+5 stats · +1 path".
local function phoneLine(s: Scope, g: Gains): Instance
	local said: { string } = {}
	for _, c in chipsOf(g) do
		table.insert(said, `+{c.n} {c.word}`)
	end
	local small = TopBand.LEVEL_UP.phone - 8
	return s:New("Frame")({
		Name = "LevelUpBanner",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.08,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Accent.Base,
				Thickness = Theme.Stroke.Normal,
			}),
			s:New("Frame")({
				Name = "MedalSlot",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 4, 0.5, 0),
				Size = UDim2.fromOffset(small, small),
				BackgroundTransparency = 1,
				[Children] = medal(s, g.level, small, true),
			}),
			s:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(small + 12, 3),
				Size = UDim2.new(1, -(small + 16), 0.55, -3),
				BackgroundTransparency = 1,
				Text = Text.T(s, "hud.levelUp.line", { level = g.level }),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Brass.Bright,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Gains",
				Position = UDim2.new(0, small + 12, 0.55, 0),
				Size = UDim2.new(1, -(small + 16), 0.45, -3),
				BackgroundTransparency = 1,
				Text = table.concat(said, " · "),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- The fanfare's look in the place UI/Notify gives it.
function LevelUpBanner.build(g: Gains): (Scope, Notify.Live) -> Instance
	return function(s: Scope, live: Notify.Live): Instance
		if live.phone then
			return phoneLine(s, g)
		end
		local spin = s:Value(0)
		local clock = 0
		table.insert(
			s,
			RunService.RenderStepped:Connect(function(dt: number)
				clock += dt
				spin:set((clock * 12) % 360)
			end)
		)
		local row: { Instance } = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, CHIP_GAP),
			}),
		}
		for i, c in chipsOf(g) do
			table.insert(row, chip(s, i, c))
		end
		local pop = s:New("UIScale")({ Scale = 0.6 })
		local root = s:New("Frame")({
			Name = "LevelUpBanner",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				pop,
				rays(s, spin),
				medal(s, g.level, MEDAL, false),
				ribbon(s),
				s:New("Frame")({
					Name = "Gains",
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.fromScale(0, 1),
					Size = UDim2.new(1, 0, 0, CHIP_H),
					BackgroundTransparency = 1,
					ZIndex = 3,
					[Children] = row,
				}),
			},
		})
		TweenService:Create(pop, POP, { Scale = 1 }):Play()
		return root
	end
end

-- Pushes the fanfare (Controllers/EffectsController, the local player's LevelUp).
function LevelUpBanner.push(g: Gains): Notify.Handle?
	return Notify.push({
		class = "levelUp",
		text = Text.now("hud.levelUp.line", { level = g.level }),
		w = TopBand.LEVEL_UP.w,
		height = function(phone: boolean): number
			return if phone then TopBand.LEVEL_UP.phone else TopBand.LEVEL_UP.h
		end,
		build = LevelUpBanner.build(g),
	})
end

return LevelUpBanner
