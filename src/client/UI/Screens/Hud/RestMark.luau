--!strict
-- walka-E (SPOJNE 12): the small mark by the name on the portrait: ⚔ while the character is in combat (the server's
-- "InCombat" attribute, ResourceService: Config.CombatTimeout after the last hit), 🌙 while it rests and HP or the
-- class resource is not full yet (health and mana come back 3 % a second); nothing when everything is full. The tooltip
-- says why health does or does not come back. Reads the attribute's change signal only (no loop).
-- R02b (2026-12-16, owner: no colour emoji): the marks are hudicons pictures (attack, rest) with plain glyphs (⚔, ◐)
-- until their sheets load.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local State = require(script.Parent.Parent.Parent.State)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

type Scope = Fusion.Scope<typeof(Fusion)>

local FIGHT = "×"
local REST = "◐"
local REST_COLOR = Theme.Iron.Link -- pale moonlight, apart from the mana bar's blue

local function numberOf(v: any): number
	return if type(v) == "number" then v else 0
end

export type Props = { LayoutOrder: number?, Size: number }

local function RestMark(scope: Scope, props: Props): Instance
	local player = Players.LocalPlayer
	local inCombat = scope:Value(player:GetAttribute("InCombat") == true)
	table.insert(
		scope,
		player:GetAttributeChangedSignal("InCombat"):Connect(function()
			inCombat:set(player:GetAttribute("InCombat") == true)
		end)
	)
	local hp = State.Value({ "character", "hp" })
	local mana = State.Value({ "character", "mana" })
	local energy = State.Value({ "character", "energy" })
	local values = State.Value({ "derived", "values" })
	local classId = State.Value({ "character", "class" })
	local resting = scope:Computed(function(use): boolean
		local v = use(values)
		if type(v) ~= "table" then
			return false
		end
		local def = Classes.get(use(classId) or "")
		local energyClass = def ~= nil and def.resource == "energy"
		local res = if energyClass then numberOf(use(energy)) else numberOf(use(mana))
		local resMax = if energyClass then numberOf(v.maxEnergy) else numberOf(v.maxMana)
		return numberOf(use(hp)) < numberOf(v.maxHp) - 0.5 or res < resMax - 0.5
	end)
	local mark = scope:Computed(function(use): string
		if use(inCombat) then
			return FIGHT
		end
		return if use(resting) then REST else ""
	end)
	local label = ArtIcon(scope, {
		Name = "RestMark",
		Key = scope:Computed(function(use): string?
			local m = use(mark)
			return if m == FIGHT then UiArt.hudIcon("attack") elseif m == REST then UiArt.hudIcon("rest") else nil
		end),
		Glyph = mark,
		GlyphColor = scope:Computed(function(use): Color3
			return if use(inCombat) then Theme.Brass.Bright else REST_COLOR
		end),
		GlyphStroke = 0.4,
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(props.Size, props.Size),
		Visible = scope:Computed(function(use): boolean
			return use(mark) ~= ""
		end),
		Label = {
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
		},
	})
	Tooltip.attach(
		scope,
		label :: GuiObject,
		scope:Computed(function(use): string
			return Text.get(use, if use(inCombat) then "hud.combat.fight" else "hud.combat.rest")
		end),
		scope:Computed(function(use): string
			if use(inCombat) then
				return Text.get(use, "hud.combat.fight.more", { seconds = Config.CombatTimeout })
			end
			return Text.get(use, "hud.combat.rest.more", { pct = Stats.Formula.hpRegenPct })
		end)
	)
	return label
end

return RestMark
