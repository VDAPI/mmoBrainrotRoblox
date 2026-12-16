--!strict
-- Derived statistics grouped as Offense / Defense / Resources / Other, with a tooltip explaining where
-- each value comes from. While stat points are pending, values are previewed with Logic/StatCalc and the
-- difference is shown in green. Owner 2026-11-10: as tall as its rows (the statistics section of the backpack window
-- scrolls with its column, UI/Components/Section).
-- Owner 2026-11-10 (UI plan: 37 rows, 11 names cut): one Section per group next to the statistics' section (one fold
-- level), "Ofensywa" open, the rest folded (charOffense / charDefense / charResources / charOther in Data/Folds/Gear);
-- a name never cut: it wraps to a second line beside its value.
-- Audyt R01 postac-okno (owner 2026-12-15, Logic/StatInsight):
--   P2 every row says what it does now: the tooltip (PC) starts with one sentence ("Ciosy potworów 34. poz. słabsze o
--      21%."), then the sources and the cap; a click or a tap opens the same under the row (no long press on touch);
--   P3 rows at 0 and the other class's resource hide, a group with nothing to show hides, "Pokaż wszystkie (n
--      ukrytych)" brings them back; a folded group names its two numbers ("Pancerz −21% · Magia −9%");
--   names start at the row's left edge, values end at its right edge (owner: "nazwy równo do lewej, liczby do prawej").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CharacterSections = require(ReplicatedStorage.Shared.Logic.CharacterSections)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Damage = require(ReplicatedStorage.Shared.Logic.Damage)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local StatInsight = require(ReplicatedStorage.Shared.Logic.StatInsight)
local StatPreview = require(script.Parent.StatPreview)
local State = require(script.Parent.Parent.Parent.State)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Values = { [string]: number }
type ClassInfo = { kind: StatInsight.Kind, resource: StatInsight.Resource? }

export type Props = {
	Preview: StatPreview.Preview,
	ShowAll: Fusion.Value<boolean>, -- P3: the hidden rows shown too (the window keeps it across a layout rebuild)
	Touch: boolean?, -- a tap opens the row's effect (no tooltip by long press)
	LayoutOrder: number?, -- the sections take LayoutOrder + 1 .. + 4, "Pokaż wszystkie" + 5
}

local ROW_HEIGHT = 30 -- one line of Small text; a long name takes a second line
local VALUE_WIDTH = 84
local ROW_PAD = 6

-- Owner 2026-11-10 (UI plan): each group of Data/Stats folds on its own (Data/Folds/Gear).
local SECTIONS: { [string]: string } = {
	offense = "charOffense",
	defense = "charDefense",
	resources = "charResources",
	other = "charOther",
}

-- The sources of a value and its cap ("Broń: +62", "Siła: +94", "Limit: 60%").
-- walka-E: the armour adds its share against monsters of the own `level` (Logic/Damage.armorShare).
local function sources(use: Fusion.Use, def: Stats.StatDef, d: any, mark: string, level: number): { string }
	local lines: { string } = {}
	local parts = if type(d) == "table" then d.breakdown[def.id] else nil
	if parts then
		for _, part in parts do
			if part.value ~= 0 then
				local amount = CharacterSections.statPart(part.value, part.pct, mark)
				table.insert(lines, `{Text.get(use, part.key)}: {amount}`)
			end
		end
	end
	if def.cap then
		local cap = CharacterSections.statValue(def, def.cap, mark)
		table.insert(lines, Text.get(use, "character.cap", { cap = cap }))
	end
	if def.id == "armor" then
		local values = if type(d) == "table" and type(d.values) == "table" then d.values else {}
		local share = Damage.armorShare(values.armor or 0, level)
		table.insert(lines, Text.get(use, "character.armorShare", { pct = math.round(share * 100) }))
	end
	return lines
end

local function DerivedList(scope: Scope, props: Props): { Instance }
	local derived = State.Value({ "derived" })
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local preview = props.Preview
	local showAll = props.ShowAll
	local touch = props.Touch == true
	local expanded = scope:Value(nil :: string?)

	local values = scope:Computed(function(use): Values
		local d = use(derived)
		return if type(d) == "table" and type(d.values) == "table" then d.values else {}
	end)
	local levelNow = scope:Computed(function(use): number
		local L = use(level)
		return if type(L) == "number" then L else 1
	end)
	local classInfo = scope:Computed(function(use): ClassInfo
		local class = Classes.get(use(classId) or "")
		return {
			kind = if class and class.basicAttack.kind == "magic" then "magic" else "phys",
			resource = if class then class.resource :: any else nil,
		}
	end)
	-- P3: which rows show (all of them with "Pokaż wszystkie")
	local shown = scope:Computed(function(use): { [string]: boolean }
		local v, all, info = use(values), use(showAll), use(classInfo)
		local out: { [string]: boolean } = {}
		for _, def in Stats.list do
			out[def.id] = all or not StatInsight.hidden(def.id, v[def.id] or 0, info.resource)
		end
		return out
	end)
	-- a shown row's place in its group, for the alternating parchment
	local place = scope:Computed(function(use): { [string]: number }
		local s = use(shown)
		local counts: { [string]: number } = {}
		local out: { [string]: number } = {}
		for _, def in Stats.list do
			if s[def.id] then
				counts[def.group] = (counts[def.group] or 0) + 1
				out[def.id] = counts[def.group]
			end
		end
		return out
	end)

	-- one sentence of what the stat does now (Logic/StatInsight.effect)
	local function effect(use: Fusion.Use, def: Stats.StatDef, mark: string): string
		return Text.get(use, `stat.{def.id}.effect`, StatInsight.effect(def.id, use(values), use(levelNow), mark))
	end

	-- owner 2026-11-10: one section per group, the attack ones open, the rest folded to their header
	local sections: { Instance } = {}
	for index, group in Stats.groups do
		local rows: { Instance } = {}
		for _, def in Stats.list do
			if def.group ~= group then
				continue
			end
			local value = scope:Computed(function(use): number
				return use(values)[def.id] or 0
			end)
			local isOpen = scope:Computed(function(use): boolean
				return use(expanded) == def.id
			end)
			local line = scope:New("TextButton")({
				Name = "Line",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, ROW_HEIGHT),
				AutomaticSize = Enum.AutomaticSize.Y,
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				Text = "",
				[OnEvent("Activated")] = function()
					expanded:set(if Fusion.peek(expanded) == def.id then nil else def.id)
					Sounds.play("click")
				end,
				[Children] = {
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, ROW_PAD),
						PaddingRight = UDim.new(0, ROW_PAD),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
					-- the name wraps to a second line instead of being cut ("Regeneracja energii w walce (na s)")
					scope:New("TextLabel")({
						Name = "Name",
						Size = UDim2.new(1, -VALUE_WIDTH, 0, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						Text = Text.T(scope, def.nameKey),
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					scope:New("TextLabel")({
						Name = "Value",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.fromOffset(VALUE_WIDTH, ROW_HEIGHT - 8),
						BackgroundTransparency = 1,
						RichText = true,
						Text = scope:Computed(function(use): string
							local current = use(value)
							local p = use(preview)
							local mark = Text.get(use, "format.decimal") -- "5,3%" in Polish
							local text = CharacterSections.statValue(def, current, mark)
							if p and p[def.id] and math.abs(p[def.id] - current) > 1e-6 then
								local after = CharacterSections.statValue(def, p[def.id], mark)
								return `<font color="{Theme.hex(Theme.Paper.Success)}">{after}</font>`
							end
							return text
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
				},
			})
			-- P2: the effect and where the number comes from, under the row after a click or a tap
			local detail = scope:New("TextLabel")({
				Name = "Detail",
				LayoutOrder = 2,
				Visible = isOpen,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Paper.Sunken,
				BackgroundTransparency = 0.3,
				RichText = true,
				TextWrapped = true,
				Text = scope:Computed(function(use): string
					if not use(isOpen) then
						return ""
					end
					local mark = Text.get(use, "format.decimal")
					local rest = sources(use, def, use(derived), mark, use(levelNow))
					local head = `<b>{effect(use, def, mark)}</b>`
					return if #rest > 0 then `{head} {table.concat(rest, " · ")}` else head
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Paper.Rule,
					}),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 8),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
				},
			})
			local row = scope:New("Frame")({
				Name = def.id,
				LayoutOrder = def.order,
				Visible = scope:Computed(function(use): boolean
					return use(shown)[def.id] == true
				end),
				Size = UDim2.new(1, 0, 0, ROW_HEIGHT),
				AutomaticSize = Enum.AutomaticSize.Y,
				-- alternating parchment, as the dense list rows had (S135), counted over the shown rows
				BackgroundColor3 = Theme.Paper.Raised,
				BackgroundTransparency = scope:Computed(function(use): number
					return if (use(place)[def.id] or 1) % 2 == 0 then 0.5 else 1
				end),
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					line,
					detail,
				},
			})
			-- PC: the same in the tooltip, the effect first (touch: the tap above, no long press)
			if not touch then
				Tooltip.attach(
					scope,
					line :: GuiObject,
					scope:Computed(function(use): string
						local mark = Text.get(use, "format.decimal")
						local lines = { Text.get(use, def.nameKey), effect(use, def, mark) }
						for _, text in sources(use, def, use(derived), mark, use(levelNow)) do
							table.insert(lines, text)
						end
						return table.concat(lines, "\n")
					end)
				)
			end
			table.insert(rows, row)
		end
		table.insert(
			sections,
			Section.new(scope, {
				Id = SECTIONS[group] or "charOther",
				Name = `Group_{group}`,
				LayoutOrder = (props.LayoutOrder or 0) + index,
				Visible = scope:Computed(function(use): boolean
					local s = use(shown)
					for _, def in Stats.list do
						if def.group == group and s[def.id] then
							return true
						end
					end
					return false
				end),
				Title = Text.T(scope, `statGroup.{group}`),
				-- P3: a folded group names its two numbers
				Summary = scope:Computed(function(use): string?
					local v, info = use(values), use(classInfo)
					local mark = Text.get(use, "format.decimal")
					local out: { string } = {}
					for _, id in StatInsight.summaryIds(group, info.kind, info.resource, v) do
						local def = Stats.get(id)
						if def == nil then
							continue
						end
						if id == "armor" or id == "mres" then
							local args = StatInsight.effect(id, v, use(levelNow), mark)
							table.insert(out, Text.get(use, `stat.{id}.cut`, { pct = args.pct }))
						else
							local text = CharacterSections.statValue(def, v[id] or 0, mark)
							table.insert(out, `{Text.get(use, def.nameKey)} {text}`)
						end
					end
					return if #out > 0 then table.concat(out, " · ") else nil
				end),
				Padding = 0,
				Children = rows,
			})
		)
	end

	-- P3: "Pokaż wszystkie (19 ukrytych) ▸" / "Ukryj puste ▴"
	local hiddenCount = scope:Computed(function(use): number
		return StatInsight.hiddenCount(use(values), use(classInfo).resource)
	end)
	table.insert(
		sections,
		scope:New("TextButton")({
			Name = "ShowAll",
			LayoutOrder = (props.LayoutOrder or 0) + #Stats.groups + 1,
			Visible = scope:Computed(function(use): boolean
				return use(showAll) or use(hiddenCount) > 0
			end),
			Size = UDim2.new(1, 0, 0, if touch then Theme.Size.MinTouch else ROW_HEIGHT),
			AutoButtonColor = false,
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				if use(showAll) then
					return Text.get(use, "character.showLess")
				end
				return Text.get(use, "character.showAll", { n = use(hiddenCount) })
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Link,
			[OnEvent("Activated")] = function()
				showAll:set(not Fusion.peek(showAll))
				Sounds.play("click")
			end,
		})
	)
	return sections
end

return DerivedList
