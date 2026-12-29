--!strict
-- walka-C (owner 2026-12-15, audit walka-liczby P1): the rewards of close kills as one line over the skill bar
-- ("+480 EXP · +42 zł ×4") instead of a gold text over the head per kill. CombatFxController pushes every reward
-- (RewardTicker.push); Logic/RewardTally adds up those within RewardTally.WINDOW s and leaves zero parts out. The
-- line stands above the cast line (PC) or a phone's cast place, pops in when a batch starts, bumps on every kill and
-- fades RewardTally.HOLD s after the last one. Gold text: the colour of loot.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local RewardTally = require(ReplicatedStorage.Shared.Logic.RewardTally)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local NpcQuests = require(script.Parent.Parent.Parent.NpcQuests)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local RewardTicker = {}

local GAP = 6 -- pixels between the line and the cast line under it
local BUMP = 1.12 -- scale of a kill's bump

local moduleScope = Fusion.scoped(Fusion)
local tally = RewardTally.new()
local text = moduleScope:Value("")
local shown = moduleScope:Value(false)
local bump = moduleScope:Value(0) -- counts the kills; the line's scale springs back after each
local generation = 0

-- One kill's reward (exp, gold, marks: anything, junk counts as 0).
-- `questId`: paid by a hand-in; nothing here when the conversation shows it on its reward card.
function RewardTicker.push(exp: any, gold: any, marks: any, questId: any)
	if NpcQuests.paysInWindow(questId) then
		return
	end
	local now = os.clock()
	RewardTally.add(tally, now, exp, gold, marks)
	local line = RewardTally.text(tally, Locale.getLanguage())
	if line == "" then
		return
	end
	text:set(line)
	shown:set(true)
	bump:set(Fusion.peek(bump) + 1)
	generation += 1
	local mine = generation
	task.delay(RewardTally.HOLD, function()
		if generation == mine then
			shown:set(false)
		end
	end)
end

function RewardTicker.new(scope: Scope): Instance
	local phoneLine = scope:Computed(function(use): UDim2
		local place = use(PhoneLayout.Places).castBar
		return UDim2.fromOffset(place.x + place.w / 2, place.y - GAP)
	end)
	local castTop = HudSlots.overCast(scope)
	local pcLine = scope:Computed(function(use): UDim2
		return use(castTop) + UDim2.fromOffset(0, -GAP)
	end)
	local scale = scope:Value(1)
	local spring = scope:Spring(scale, 40, 0.6)
	scope:Observer(bump):onChange(function()
		scale:set(BUMP)
		task.delay(0.08, function()
			scale:set(1)
		end)
	end)
	return scope:New("TextLabel")({
		Name = "RewardTicker",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = PhoneLayout.Pick(scope, phoneLine, pcLine),
		Size = UDim2.fromOffset(0, Theme.TextSize.Body + 12),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Text = text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Brass.Bright,
		Visible = shown,
		[Children] = {
			scope:New("UIScale")({ Scale = spring }),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
		},
	})
end

return RewardTicker
