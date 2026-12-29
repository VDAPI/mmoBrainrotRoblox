--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md problem 3, proposals 5 and 7): a hand-in away from the
-- conversation window (a daily or weekly notice paid where it got done, the week's boss contract, a story or side
-- quest handed in while the window was closed) shows its reward instead of a plain 5 s toast: an iron plaque in the
-- banner's place (UI/Notify class "banner", 5 s) with the same card as the conversation window (Components/RewardCard,
-- owner 2026-12-29). A phone shows one line: the name and the share. A hand-in inside the conversation window shows its
-- reward there (Q-dialogi): QuestController does not call this then.

local Fusion = require(game:GetService("ReplicatedStorage").Packages.Fusion)
local IconLabel = require(script.Parent.Components.IconLabel)
local Notify = require(script.Parent.Notify)
local RewardSummary = require(script.Parent.Components.RewardSummary)
local RewardCard = require(script.Parent.Components.RewardCard)
local StoryRewards = require(game:GetService("ReplicatedStorage").Shared.Logic.StoryRewards)
local Theme = require(script.Parent.Theme)
local UiArt = require(game:GetService("ReplicatedStorage").Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local QuestRewardBanner = {}

QuestRewardBanner.W = 480
QuestRewardBanner.H = 196
QuestRewardBanner.PHONE_H = 58
local SLOT = 44
local PHONE_ICON = 26

local count = 0

-- Shows the banner of a hand-in: `title` = the resolved quest name (or the notice's line), `reward` its summary.
function QuestRewardBanner.show(title: string, reward: StoryRewards.Summary)
	count += 1
	local key = `banner{count}`
	Notify.push({
		class = "banner",
		text = title,
		tone = "quest",
		seconds = 5,
		windowWaits = true, -- 2026-12-28: it lay over an open window's tabs; it comes once the window closes
		wait = math.huge,
		w = QuestRewardBanner.W,
		height = function(phone: boolean): number
			return if phone then QuestRewardBanner.PHONE_H else QuestRewardBanner.H
		end,
		build = function(s: Scope, live: Notify.Live): Instance
			local scale = s:New("UIScale")({ Scale = 0.9 })
			task.defer(function()
				if scale.Parent then
					game:GetService("TweenService")
						:Create(
							scale,
							TweenInfo.new(0.3, Enum.EasingStyle.Back, Enum.EasingDirection.Out),
							{ Scale = 1 }
						)
						:Play()
				end
			end)
			if live.phone then
				local share = RewardSummary.shareText(reward.pct)
				return s:New("Frame")({
					Name = "QuestReward",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Iron.Surface,
					BackgroundTransparency = Theme.HudAlpha,
					[Children] = {
						scale,
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({ Color = Theme.Brass.Bright, Thickness = Theme.Stroke.Normal }),
						s:New("UIPadding")({
							PaddingLeft = UDim.new(0, Theme.Padding.Small),
							PaddingRight = UDim.new(0, Theme.Padding.Small),
						}),
						IconLabel(s, {
							Size = UDim2.fromScale(1, 1),
							Key = UiArt.hudIcon("quests"),
							Glyph = "✓",
							Icon = PHONE_ICON,
							Gap = 6,
							RichText = true,
							Text = if share then `{title}  <b>{share}</b>` else title,
							Font = Theme.Fonts.BodyBold,
							Color = Theme.Iron.Text,
						}),
					},
				})
			end
			local rows: { any } =
				RewardCard.rows(s, { Key = key, Title = title, Summary = reward, Slot = SLOT, Big = false })
			table.insert(
				rows,
				s:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					Padding = UDim.new(0, 2),
				})
			)
			return s:New("Frame")({
				Name = "QuestReward",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Active = true,
				[Children] = {
					scale,
					s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Mark.Story,
						Thickness = Theme.Stroke.Thick,
					}),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					rows :: any,
				},
			})
		end,
	})
end

return QuestRewardBanner
