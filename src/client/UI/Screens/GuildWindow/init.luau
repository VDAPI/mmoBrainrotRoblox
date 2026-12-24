--!strict
-- Guild window (G, DESIGN §19, §23): Overview / Goals / Members / Bank / Skills / ⚙ Settings tabs (Goals and Bank S159g;
-- audit R01 P6: icons, this order, the settings as the gear).
-- Without a guild it says where to found one (the Guild Master in the capital) and how to join (an invitation);
-- 2026-10-21: two short lines, the level and the price behind an "i" (Components/InfoLine).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's tabs: the strip's frame
-- is WindowFrame.tabStrip(true) high (the tabs 44 and the scroll bar's room; it was 40 around a taller strip) and the
-- tab's page starts under it and the selected tab's frame, read from the same numbers.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Bank = require(script.Bank)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Goals = require(script.Goals)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local MenuAttention = require(script.Parent.Parent.MenuAttention)
local Members = require(script.Members)
local NoGuild = require(script.NoGuild)
local Overview = require(script.Overview)
local Settings = require(script.Settings)
local Skills = require(script.Skills)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- the scrolling tab strip's height (Components/Tabs with Scroll)
local STRIP = WindowFrame.tabStrip(true).height

export type Props = {
	ShowModal: (spec: any) -> (),
	Tab: Fusion.Value<string>,
	-- 2026-12-15 (audyt-spolecznosc guild members): the member menu's actions and "Show the way" (GuildController)
	Actions: Members.Actions?,
	GuideToGuildmaster: (() -> ())?,
}

local function GuildWindow(scope: Scope, props: Props): Fusion.Child
	local guildId = State.Value({ "character", "guildId" })
	local hasGuild = scope:Computed(function(use): boolean
		return use(State.Value({ "guild" })) ~= nil
	end)

	local content = scope:Computed(function(use, s: Scope): Instance?
		if not use(hasGuild) then
			return nil
		end
		local tab = use(props.Tab)
		if tab == "members" then
			return Members(s, props.ShowModal, props.Actions)
		elseif tab == "goals" then
			return Goals(s)
		elseif tab == "bank" then
			return Bank(s)
		elseif tab == "skills" then
			return Skills(s)
		elseif tab == "settings" then
			return Settings(s, props.ShowModal)
		end
		return Overview(s, props.ShowModal, function(id: string)
			props.Tab:set(id)
		end)
	end)

	-- guildId without state = still loading the record from the store.
	local loading = scope:Computed(function(use): boolean
		return use(guildId) ~= nil
	end)
	-- 2026-12-15 (audyt-spolecznosc guild members P1/P8, window P3): without a guild the founding card, the invitations
	-- and the guild board (GuildWindow/NoGuild)
	local noGuild = scope:Computed(function(use, s: Scope): Instance?
		if use(hasGuild) or use(loading) then
			return nil
		end
		return NoGuild(s, { ShowModal = props.ShowModal, GuideToGuildmaster = props.GuideToGuildmaster })
	end)
	return {
		noGuild :: any,
		InfoLine.new(scope, {
			Name = "NoGuild",
			Position = UDim2.fromOffset(0, 100), -- the middle of the old 200 px message
			AnchorPoint = Vector2.new(0, 0.5),
			Center = true,
			Visible = scope:Computed(function(use): boolean
				return not use(hasGuild) and use(loading)
			end),
			Text = scope:Computed(function(use): string
				return Text.get(use, if use(loading) then "guild.loading" else "guild.noneInfo.short")
			end),
			Info = Text.T(scope, "guild.noneInfo", {
				cost = Format.number(GuildSkills.Rules.createCost),
				level = GuildSkills.Rules.createLevel,
			}),
			InfoVisible = scope:Computed(function(use): boolean
				return not use(loading)
			end),
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.TextMuted,
		}),
		scope:New("Frame")({
			Name = "TabStrip",
			Size = UDim2.new(1, 0, 0, STRIP),
			BackgroundTransparency = 1,
			Visible = hasGuild,
			[Children] = Tabs(scope, {
				Selected = props.Tab,
				Scroll = true, -- S159g: six tabs (a phone scrolls the strip)
				-- audit R01 (P6): icons before the names, the goals second, the settings as the gear alone at the end;
				-- (P2) the goals tab's "!" while a goal's Dragon Shards wait (MenuAttention.guild, also the HUD button's)
				Tabs = {
					{
						id = "overview",
						icon = "▲",
						art = UiArt.hudIcon("guild"),
						label = Text.T(scope, "guild.tab.overview"),
					},
					{
						id = "goals",
						icon = "★",
						art = UiArt.hudIcon("star"),
						label = Text.T(scope, "guild.tab.goals"),
						badge = MenuAttention.guild(scope),
					},
					{
						id = "members",
						icon = "∴",
						art = UiArt.hudIcon("party"),
						label = Text.T(scope, "guild.tab.members"),
					},
					{
						id = "bank",
						icon = "◉",
						art = UiArt.hudIcon("coins"),
						label = Text.T(scope, "guild.tab.bank"),
					},
					{
						id = "skills",
						icon = "※",
						art = UiArt.hudIcon("skills"),
						label = Text.T(scope, "guild.tab.skills"),
					},
					{ id = "settings", icon = "≡", art = UiArt.hudIcon("settings"), label = "" },
				},
			}),
		}),
		scope:New("Frame")({
			Name = "Content",
			Position = UDim2.fromOffset(0, STRIP + WindowFrame.TAB_EDGE),
			Size = UDim2.new(1, 0, 1, -(STRIP + WindowFrame.TAB_EDGE)),
			BackgroundTransparency = 1,
			[Children] = content :: any,
		}),
	}
end

return GuildWindow
