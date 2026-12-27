--!strict
-- Forge window (DESIGN §6–§8): Crafting / Upgrading / Dismantling tabs; S134j: Transmute (bonus reroll, §6a); S160k:
-- Effect ("Change effect" of a Legendary / Mythic skill effect, §6a).
-- Adoption stage (UI package D after C, 2026-11-10; owner 2026-11-10: "too much text, things covering each other,
-- nothing folds"): every tab's main actions stand in the window's Footer, pinned under the content outside its scroll
-- ("Ulepsz" under the anvil, the dismantle buttons, the craft filters, the transmute / effect buttons), so on a
-- phone they never sit under the comparison, the chance and the Scroll of Protection. A tab gives its view and its
-- footer row (View); the content starts under the scrolling tab strip (Logic/GearLayout.tabsTop(true)).
-- Owner 2026-12-15: the forge is four NPCs, one window each built here by `Mode`: "smith" (Dorgan: Upgrading,
-- Transmute, Effect, Dismantling) or a crafter of Data/Crafting.CRAFTERS ("weaponsmith", "armorer",
-- "jeweler": Crafting of its slots, Dismantling).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Craft = require(script.Craft)
local Dismantle = require(script.Dismantle)
local Effect = require(script.Effect)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Reroll = require(script.Reroll)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Upgrade = require(script.Upgrade)
local Window = require(script.Parent.Parent.Components.Window)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	UpgradeTarget: Fusion.Value<Upgrade.Target?>,
	-- S134j: the Transmute tab's item (its own target; dropping on that tab's anvil sets it)
	RerollTarget: Fusion.Value<Upgrade.Target?>,
	-- S160k: the Effect tab's item (its own target; dropping on that tab's anvil sets it)
	EffectTarget: Fusion.Value<Upgrade.Target?>,
	ShowModal: (spec: any) -> (),
	-- Tab to open ("upgrade" after dropping an item on the anvil).
	Tab: Fusion.Value<string>,
	-- "smith" or a crafter id (Data/Crafting.CRAFTERS)
	Mode: string,
}

local SMITH_TABS: { string } = { "upgrade", "reroll", "effect", "dismantle" }
local CRAFTER_TABS: { string } = { "craft", "dismantle" }
local TAB = 240 -- a tab's width (Components/Tabs)

-- A tab's view and the row it puts in the window's footer.
-- `Head`: a small switch at the right end of the tab row.
export type View = { View: Instance, Footer: Fusion.Child, Head: Instance? }

local function BlacksmithWindow(scope: Scope, props: Props): Window.Parts
	local smith = props.Mode == "smith"
	local ids: { string } = if smith then SMITH_TABS else CRAFTER_TABS
	local view = scope:Computed(function(use, s: Scope): View
		local tab = use(props.Tab)
		if not table.find(ids, tab) then
			tab = ids[1]
		end
		if tab == "upgrade" then
			return Upgrade(s, { Target = props.UpgradeTarget }) :: any
		elseif tab == "reroll" then
			return Reroll(s, { Target = props.RerollTarget, ShowModal = props.ShowModal }) :: any
		elseif tab == "effect" then
			return Effect(s, { Target = props.EffectTarget, ShowModal = props.ShowModal }) :: any
		elseif tab == "dismantle" then
			return Dismantle(s, props.ShowModal) :: any
		end
		return Craft(s, props.Mode)
	end)
	local tabs = {}
	for _, id in ids do
		table.insert(tabs, { id = id, label = Text.T(scope, `smith.tab.{id}`) })
	end
	local top = GearLayout.tabsTop(true)
	local content = {
		Tabs(scope, {
			Selected = props.Tab,
			Scroll = smith, -- four tabs (a phone scrolls them sideways)
			Tabs = tabs,
		}),
		scope:New("Frame")({
			Name = "Head",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = UDim2.new(1, -(2 * TAB + 3 * GearLayout.GAP), 0, Theme.Size.TabHeight),
			BackgroundTransparency = 1,
			Visible = not smith,
			[Children] = scope:Computed(function(use): Instance?
				return use(view).Head
			end) :: any,
		}),
		scope:New("Frame")({
			Name = "Content",
			Position = UDim2.fromOffset(0, top),
			Size = UDim2.new(1, 0, 1, -top),
			BackgroundTransparency = 1,
			[Children] = scope:Computed(function(use): Instance
				return use(view).View
			end),
		}),
	}
	return {
		Content = content,
		Footer = scope:Computed(function(use): Fusion.Child
			return use(view).Footer
		end),
	}
end

return BlacksmithWindow
