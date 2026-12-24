--!strict
-- HUD R02 efekty (audit hud.efekty P4, owner's question 1: the capsule): the long buffs that are not a fight's (the
-- 30-minute blessing, the resistance elixirs, the returning bonus) as ONE gold medallion first in the effects row,
-- replacing Hud/BlessingBadge (the star with an "mm:ss" clock ticking every second) and Hud/BlessingIcon (an icon with
-- a caption per elixir). The medallion shows the lead (the blessing, else the one ending first, Logic/EffectRow
-- .longOrder): its picture, a gold ring that empties as its time goes (Hud/CooldownDial), its minutes on a plaque
-- ("24m", the last minute in seconds) and "+N" for the others. In the lead's last 2 minutes the plaque brightens (no
-- size pulse, nothing in the row moves). Hover (PC) or a long press (touch) lists them all with their minutes and the
-- blessing's stats. Built once; the clock only sets a few values every TICK s. Hidden while nothing runs.
-- ALCH-1 (alchemia wariant B, owner 2026-12-15; carried over from the old BlessingIcon in the HUD R02 merge): the
-- weapon oil (character.oil, OilService) is one more long buff here: its flask and minutes when it leads, a line with
-- its name and its bonus against the family in the list.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Blessings = require(ReplicatedStorage.Shared.Data.Blessings)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local CooldownDial = require(script.Parent.CooldownDial)
local EffectRow = require(ReplicatedStorage.Shared.Logic.EffectRow)
local Families = require(ReplicatedStorage.Shared.Data.Families)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconState = require(script.Parent.Parent.Parent.IconState)
local ItemIcon = require(script.Parent.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Returning = require(ReplicatedStorage.Shared.Logic.Returning)
local State = require(script.Parent.Parent.Parent.State)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Long = EffectRow.Long

export type Props = {
	Size: number, -- the medallion's side
	LayoutOrder: number?,
}

local TICK = 0.5
local RIM = 3 -- the gold ring's width round the medallion's face

-- "+12 Strength" / "+3% Critical chance".
local function statLine(use: Fusion.Use, stat: string, value: number): string
	local def = Stats.get(stat)
	local suffix = if def and def.format == "pct" or stat == "atkSpeed" then "%" else ""
	return `+{value}{suffix} {if def then Text.get(use, def.nameKey) else stat}`
end

local function minutesText(use: Fusion.Use, left: number): string
	local amount, unit = EffectRow.longTime(left)
	return Text.get(use, if unit == "m" then "hud.fx.longMin" else "hud.fx.longSec", { n = amount })
end

-- Returns the medallion and whether it shows (the row gives the rest of its width to the effect icons).
local function LongBuffs(scope: Scope, props: Props): (Instance, Fusion.Computed<boolean>)
	local size = props.Size
	local blessing = State.Value({ "character", "blessing" })
	local elixirs = State.Value({ "character", "elixirs" })
	local returning = State.Value({ "account", "returning" })
	local oil = State.Value({ "character", "oil" })
	local now = scope:Value(Clock.now())
	local items = scope:Computed(function(use): { Long }
		-- the clock only wakes this up; it stands while nothing runs, so its value may be old
		use(now)
		local t = Clock.now()
		local list: { Long } = {}
		local saved = use(blessing)
		if type(saved) == "table" and type(saved.expiresAt) == "number" and Blessings.get(saved.id or "") then
			table.insert(list, { id = "blessing", left = saved.expiresAt - t, total = Blessings.DURATION })
		end
		for stat, expiresAt in (use(elixirs) or {}) :: { [string]: number } do
			table.insert(list, { id = `elixir_{stat}`, left = expiresAt - t, total = Blessings.ELIXIR_DURATION })
		end
		local savedOil = use(oil)
		if type(savedOil) == "table" and type(savedOil.expiresAt) == "number" then
			table.insert(list, { id = "oil", left = savedOil.expiresAt - t, total = Blessings.OIL_DURATION })
		end
		local raw = use(returning)
		if raw ~= nil then
			table.insert(
				list,
				{ id = "returning", left = Returning.sanitize(raw).left, total = Config.Returning.seconds }
			)
		end
		return EffectRow.longOrder(list)
	end)
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= TICK then
				accumulator = 0
				-- 2026-12-24 (lagi): a new buff comes with its own state change, so an empty capsule needs no clock
				if #Fusion.peek(items) > 0 then
					now:set(Clock.now())
				end
			end
		end)
	)
	-- primitives of the lead, so the clock touches only what changes
	local leadId = scope:Computed(function(use): string?
		local lead = use(items)[1]
		return if lead then lead.id else nil
	end)
	local elapsed = scope:Computed(function(use): number
		local lead = use(items)[1]
		return if lead then 1 - EffectRow.longRing(lead) else 0
	end)
	local caption = scope:Computed(function(use): string
		local lead = use(items)[1]
		return if lead then minutesText(use, lead.left) else ""
	end)
	local soon = scope:Computed(function(use): boolean
		local lead = use(items)[1]
		return lead ~= nil and lead.left <= EffectRow.LONG_SOON
	end)
	local others = scope:Computed(function(use): number
		return math.max(0, #use(items) - 1)
	end)
	local blessingDef = scope:Computed(function(use): Blessings.BlessingDef?
		local saved = use(blessing)
		return if type(saved) == "table" then Blessings.get(saved.id or "") else nil
	end)
	local elixirDef = scope:Computed(function(use): Items.ItemDef?
		local id = use(leadId)
		if id == "oil" then
			local savedOil = use(oil)
			return if type(savedOil) == "table" then Items.get(`oil_{savedOil.family}`) else nil
		end
		if id == "blessing" then
			local def = use(blessingDef)
			return if def then Items.get(def.itemId) else nil
		end
		return if id and string.sub(id, 1, 7) == "elixir_" then Items.get(id) else nil
	end)
	-- 2026-12-24: what has no item picture: the blessing's star, the returning player's gift
	local leadKey = scope:Computed(function(use): string?
		local id = use(leadId)
		return if id == "blessing"
			then UiArt.hudIcon("star")
			elseif id == "returning" then UiArt.hudIcon("gift")
			else nil
	end)
	local leadArt = ArtIcon.Shown(scope, leadKey)
	local elixirArt = scope:Computed(function(use): boolean
		return IconState.picture(use, use(elixirDef)) ~= nil
	end)
	local leadColor = scope:Computed(function(use): Color3
		local id = use(leadId)
		if id == "blessing" then
			local def = use(blessingDef)
			return if def then ItemText.rarityName(def.rarity, "iron") else Theme.Brass.Bright
		end
		return if id == "returning" then Theme.Brass.Bright else Theme.Iron.Link
	end)

	local shown = scope:Computed(function(use): boolean
		return use(leadId) ~= nil
	end)
	local medallion = scope:New("Frame")({
		Name = "LongBuffs",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = Theme.Glow.Ready,
		Active = true,
		Visible = shown,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Shade,
				Thickness = Theme.Stroke.Thin,
			}),
			-- the ring empties clockwise as the lead's time goes
			CooldownDial(scope, { Fraction = elapsed, Round = true, ZIndex = 2 }),
			scope:New("Frame")({
				Name = "Face",
				Position = UDim2.fromOffset(RIM, RIM),
				Size = UDim2.new(1, -2 * RIM, 1, -2 * RIM),
				BackgroundColor3 = Theme.Iron.Sunken:Lerp(Theme.Brass.Line, 0.25),
				ZIndex = 3,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("TextLabel")({
						Name = "Glyph",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local id = use(leadId)
							if use(elixirArt) or use(leadArt) or UiArtState.waiting(use, use(leadKey)) then
								return ""
							elseif id == "blessing" then
								return "★"
							elseif id == "returning" then
								return "»"
							end
							return if id == "oil" then "◊" else "◆"
						end),
						TextScaled = true,
						FontFace = Theme.Fonts.BodyBold,
						TextColor3 = leadColor,
						ZIndex = 3,
						[Children] = scope:New("UIPadding")({
							PaddingTop = UDim.new(0.18, 0),
							PaddingBottom = UDim.new(0.18, 0),
							PaddingLeft = UDim.new(0.18, 0),
							PaddingRight = UDim.new(0.18, 0),
						}),
					}),
					ArtIcon.Image(scope, {
						Key = leadKey,
						Size = UDim2.fromScale(0.8, 0.8),
						Position = UDim2.fromScale(0.5, 0.5),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Visible = scope:Computed(function(use): boolean
							return not use(elixirArt)
						end),
						ZIndex = 3,
					}),
					ItemIcon(scope, {
						Def = elixirDef,
						Size = UDim2.fromScale(0.7, 0.7),
						Position = UDim2.fromScale(0.15, 0.15),
						Visible = elixirArt,
					}),
				},
			}),
			-- minutes on a dark plaque under the medallion's centre
			scope:New("TextLabel")({
				Name = "Minutes",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, 5),
				Size = UDim2.fromOffset(0, 14),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.15,
				Text = caption,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(soon) then Theme.Glow.Hot else Theme.Iron.Text
				end),
				ZIndex = 5,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Glow.Ready,
						Thickness = Theme.Stroke.Thin,
						Transparency = scope:Computed(function(use): number
							return if use(soon) then 0 else 0.6
						end),
					}),
				},
			}),
			-- "+N": how many more long buffs run
			scope:New("TextLabel")({
				Name = "More",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 6, 0, -5),
				Size = UDim2.fromOffset(0, 14),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.15,
				Text = scope:Computed(function(use): string
					return `+{use(others)}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Glow.Ready,
				Visible = scope:Computed(function(use): boolean
					return use(others) > 0
				end),
				ZIndex = 5,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 7) }),
					scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
				},
			}),
		},
	})

	-- every long buff with its minutes; the blessing's stats under its line
	Tooltip.attach(
		scope,
		medallion :: GuiObject,
		scope:Computed(function(use): string
			local lines = {}
			for _, item in use(items) do
				local time = minutesText(use, item.left)
				if item.id == "blessing" then
					local def = use(blessingDef)
					if def then
						local rarity = Rarities.get(def.rarity)
						local rarityName = if rarity then ` ({Text.get(use, rarity.nameKey)})` else ""
						table.insert(lines, `{Text.get(use, def.nameKey)}{rarityName} · {time}`)
						local keys = {}
						for stat in def.stats do
							table.insert(keys, stat)
						end
						table.sort(keys)
						for _, stat in keys do
							table.insert(lines, `  {statLine(use, stat, def.stats[stat])}`)
						end
					end
				elseif item.id == "returning" then
					table.insert(
						lines,
						`{Text.get(use, "returning.tooltip", { pct = Config.Returning.expBonus })} · {time}`
					)
				elseif item.id == "oil" then
					local savedOil = use(oil)
					if type(savedOil) == "table" then
						local itemId = `oil_{savedOil.family}`
						local def = Items.get(itemId)
						local family = Families.get(savedOil.family)
						local name = if def and def.nameKey then Text.get(use, def.nameKey) else itemId
						table.insert(lines, `{name} · {time}`)
						local effect = Text.get(use, "oil.hud", {
							pct = Blessings.OIL_VALUE,
							family = if family then Text.get(use, family.nameKey) else savedOil.family,
						})
						table.insert(lines, `  {effect}`)
					end
				else
					local stat = string.sub(item.id, 8)
					table.insert(lines, `{Text.get(use, `item.elixir_{stat}.name`)} · {time}`)
					table.insert(lines, `  {statLine(use, stat, Blessings.ELIXIR_VALUE)}`)
				end
			end
			return table.concat(lines, "\n")
		end)
	)

	return medallion, shown
end

return LongBuffs
