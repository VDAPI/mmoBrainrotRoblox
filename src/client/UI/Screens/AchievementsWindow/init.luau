--!strict
-- The achievements window (N, the game menu and the HUD menu; S151b), since owner 2026-12-09 a book of statistics
-- ("Do przebudowy jest mechanizm achievementów, na razie zakładamy że nic się nie dostaje, pokazywać ma statystyki
-- ogólne ... po lewo mamy te 5 zakładek i wybierając jedną na środku pojawia się wybrana (po lewo nadal widoczne są
-- zakładki) ... tak żeby bestiary wyglądało, reszta z zakładek nie będzie miała tego prawego okienka"): the five tabs of
-- Logic/StatsBook in a stone column on the left (UI/Components/SideTabs), the chosen page in the middle (Stats: the
-- numbers; BestiaryTab: the creatures by map) and, on the bestiary only, the chosen creature on the right (PC and a
-- tablet; a phone opens it as a sheet over the window). The sizes come from Logic/WorldLayout.statsBook.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AtlasTab = require(script.AtlasTab)
local BestiaryTab = require(script.BestiaryTab)
local Chronicle = require(script.Chronicle)
local Context = require(script.Context)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local SideTabs = require(script.Parent.Parent.Components.SideTabs)
local Stats = require(script.Stats)
local StatsBook = require(ReplicatedStorage.Shared.Logic.StatsBook)
local Text = require(script.Parent.Parent.Text)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = Context.Props

local function book(scope: Scope, ctx: Context.Ctx, atlas: AtlasTab.Atlas, device: WorldLayout.Device): Instance
	local B = WorldLayout.STATS_BOOK
	local phone = device == "phone"
	local side = if phone then B.sidePhone else B.side
	local panel = if phone then 0 else B.panel
	-- powroty/kronika: the Kronika first, then the statistics book's tabs
	local tabs: { SideTabs.Tab } = {
		{
			id = Chronicle.TAB,
			label = Text.T(scope, "ach.tab"),
			art = UiArt.hudIcon("achievements"),
			glyph = Chronicle.GLYPH,
		},
	}
	for _, id in StatsBook.TABS do
		table.insert(tabs, {
			id = id,
			label = Text.T(scope, `stats.tab.{id}`),
			art = Context.TAB_ART[id],
			glyph = Context.TAB_GLYPH[id],
		})
		-- lowienie-R02: the Fish Atlas right after the bestiary
		if id == StatsBook.BESTIARY then
			table.insert(tabs, {
				id = AtlasTab.TAB,
				label = Text.T(scope, "stats.tab.fish"),
				art = UiArt.hudIcon("fishing"),
				glyph = AtlasTab.GLYPH,
			})
		end
	end
	local bestiary = scope:Computed(function(use): boolean
		local tab = use(ctx.tab)
		return tab == StatsBook.BESTIARY or tab == AtlasTab.TAB
	end)
	return scope:New("Frame")({
		Name = "Book",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Tabs",
				Size = UDim2.new(0, side, 1, 0),
				BackgroundTransparency = 1,
				[Children] = SideTabs(scope, { Tabs = tabs, Selected = ctx.tab, Size = UDim2.fromScale(1, 1) }),
			}),
			scope:New("Frame")({
				Name = "Page",
				Position = UDim2.fromOffset(side + B.gap, 0),
				Size = scope:Computed(function(use): UDim2
					local right = if use(bestiary) and panel > 0 then panel + B.gap else 0
					return UDim2.new(1, -(side + B.gap + right), 1, 0)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					-- powroty/kronika: the numbers' page stays out of the Kronika tab
					scope:New("Frame")({
						Name = "StatsHolder",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Visible = scope:Computed(function(use): boolean
							local tab = use(ctx.tab)
							return tab ~= Chronicle.TAB and tab ~= AtlasTab.TAB
						end),
						[Children] = Stats.page(scope, ctx, device),
					}),
					Chronicle.page(scope, ctx, device),
					BestiaryTab.list(scope, ctx, device),
					AtlasTab.list(scope, ctx, atlas, device),
				},
			}),
			if panel > 0 then BestiaryTab.panel(scope, ctx, panel) else BestiaryTab.sheet(scope, ctx),
			if panel > 0 then AtlasTab.panel(scope, ctx, atlas, panel) else AtlasTab.sheet(scope, ctx, atlas),
		},
	})
end

local function AchievementsWindow(scope: Scope, props: Props): Fusion.Child
	local ctx = Context.new(scope, props)
	local atlas = AtlasTab.state(scope)
	-- the layout follows the input device (touch = full-screen window, the skills window pattern; a phone compact)
	local layout = scope:Computed(function(use, s: Scope): Instance
		return book(s, ctx, atlas, WorldLayout.device(use(Device.Touch), use(PhoneLayout.Compact)))
	end)
	return layout :: any
end

return AchievementsWindow
