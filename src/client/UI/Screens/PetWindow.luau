--!strict
-- The pet window (owner 2026-12-15, pets variant A, docs/zespol/pety/R01/PROJEKT.md "UI"): on top the pet out
-- (its glyph in a round tile), "Lv N · Category", the PD bar, up to three chips of its bonuses now, "Feed" (the first
-- treat in the backpack that today's limits let through: rusk, honey, bone) and "Change pet" (the wardrobe's pet tab).
-- Two short state lines under them: today's PD and the hunt of the day. The rest (how a pet grows, its fight numbers
-- and skills) is behind the (i). Numbers from Logic/PetProgress and Data/PetBonuses, the same as the server.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Bar = require(script.Parent.Parent.Components.Bar)
local Button = require(script.Parent.Parent.Components.Button)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PetBonuses = require(ReplicatedStorage.Shared.Data.PetBonuses)
local PetLevels = require(ReplicatedStorage.Shared.Data.PetLevels)
local PetProgress = require(ReplicatedStorage.Shared.Logic.PetProgress)
local PetTreats = require(ReplicatedStorage.Shared.Data.PetTreats)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	ChangePet: () -> (), -- opens the wardrobe on the pet tab
}

local TILE = 96
local PAD = 16
local CHIPS = 3

-- "3", "2,5" (the language's decimal sign)
local function number(use: Fusion.Use, v: number): string
	if v == math.floor(v) then
		return tostring(v)
	end
	return (string.gsub(string.format("%.1f", v), "%.", Text.get(use, "format.decimal")))
end

-- The treats in the backpack by id.
local function treatCounts(inventory: any): { [string]: number }
	local out: { [string]: number } = {}
	if type(inventory) ~= "table" then
		return out
	end
	for _, item in inventory do
		if type(item) == "table" and PetTreats.get(item.id) then
			out[item.id] = (out[item.id] or 0) + (tonumber(item.n) or 1)
		end
	end
	return out
end

local function PetWindow(scope: Scope, props: Props): Fusion.Child
	local equipped = State.Value({ "account", "pets", "equipped" })
	local levels = State.Value({ "account", "pets", "levels" })
	local dailyState = State.Value({ "account", "pets", "daily" })
	local inventory = State.Value({ "character", "inventory" })
	local charLevel = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local busy = scope:Value(false)

	local petId = scope:Computed(function(use): string?
		local id = use(equipped)
		return if type(id) == "string" and Cosmetics.get(id) then id else nil
	end)
	local entry = scope:Computed(function(use): PetProgress.Entry
		local id = use(petId)
		return if id then PetProgress.entry(use(levels), id) else { lv = 1, xp = 0 }
	end)
	local daily = scope:Computed(function(use): PetProgress.Daily
		return PetProgress.today(use(dailyState), Workspace:GetServerTimeNow())
	end)
	-- the treat "Feed" gives now (nil: none fits today's limits or the backpack has none)
	local nextTreat = scope:Computed(function(use): string?
		local counts = treatCounts(use(inventory))
		local d = use(daily)
		local lv = use(entry).lv
		for _, treat in PetTreats.list do
			if (counts[treat.id] or 0) > 0 then
				local _, _, err = PetProgress.feed(d, treat.id, lv)
				if not err then
					return treat.id
				end
			end
		end
		return nil
	end)

	local function feed()
		local id = Fusion.peek(nextTreat)
		if not id or Fusion.peek(busy) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("PetFeed", id)
			busy:set(false)
			if ok then
				Sounds.play("levelUp")
			else
				NetCall.fail(err)
			end
		end)
	end

	local function line(order: number, text: Fusion.UsedAs<string>, color: Color3?): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 8),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Small,
			TextColor3 = color or Theme.Paper.TextMuted,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		})
	end

	local info = scope:Computed(function(use): string
		local id = use(petId)
		local lvl = tonumber(use(charLevel)) or 1
		local petLv = use(entry).lv
		local cat = PetLevels.categoryOf(id) or "hunt"
		local stats = Text.get(use, "pet.stats", {
			hp = PetProgress.hp(lvl, petLv),
			dmg = PetProgress.basicDamage(lvl, petLv, use(classId)),
		})
		local skills = Text.get(use, "pet.skills", {
			s1 = Text.get(use, `pet.skill.{cat}.1`),
			s2 = Text.get(use, `pet.skill.{cat}.2`),
		})
		local top: { string } = {}
		for _, b in PetBonuses.atLevel(id, PetLevels.MAX_LEVEL) do
			table.insert(top, Text.get(use, `petbonus.{b.stat}`, { v = number(use, b.value) }))
		end
		local atTop = Text.get(use, "pet.top", { list = table.concat(top, " · ") })
		return `{Text.get(use, "pet.info")}\n{atTop}\n{stats}\n{skills}`
	end)

	local content = scope:New("Frame")({
		Name = "PetBody",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(petId) ~= nil
		end),
		[Children] = {
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, PAD),
				PaddingRight = UDim.new(0, PAD),
				PaddingTop = UDim.new(0, PAD),
				PaddingBottom = UDim.new(0, PAD),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 10),
			}),
			scope:New("Frame")({
				Name = "Top",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, TILE),
				BackgroundTransparency = 1,
				[Children] = {
					-- the portrait: the pet's glyph on a round tile of its colour
					scope:New("Frame")({
						Name = "Portrait",
						Size = UDim2.fromOffset(TILE, TILE),
						BackgroundColor3 = Theme.Paper.Sunken,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = 2,
								Color = scope:Computed(function(use): Color3
									local def = Cosmetics.get(use(petId) or "")
									return if def then Theme.tint(def.color) else Theme.Brass.Line
								end),
							}),
							scope:New("TextLabel")({
								Size = UDim2.fromScale(1, 1),
								BackgroundTransparency = 1,
								Text = scope:Computed(function(use): string
									local def = Cosmetics.get(use(petId) or "")
									return if def then def.icon else ""
								end),
								TextScaled = true,
								FontFace = Theme.Fonts.Body,
								TextColor3 = Theme.Paper.Heading,
								[Children] = scope:New("UIPadding")({
									PaddingLeft = UDim.new(0, 14),
									PaddingRight = UDim.new(0, 14),
									PaddingTop = UDim.new(0, 14),
									PaddingBottom = UDim.new(0, 14),
								}),
							}),
						},
					}),
					-- name, level and category, the PD bar
					scope:New("Frame")({
						Name = "Head",
						Position = UDim2.fromOffset(TILE + PAD, 0),
						Size = UDim2.new(1, -(TILE + PAD), 0, TILE),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 4),
							}),
							scope:New("Frame")({
								LayoutOrder = 1,
								Size = UDim2.new(1, 0, 0, Theme.TextSize.Large + 6),
								BackgroundTransparency = 1,
								[Children] = {
									scope:New("TextLabel")({
										Name = "PetName",
										Size = UDim2.new(1, -34, 1, 0),
										BackgroundTransparency = 1,
										Text = scope:Computed(function(use): string
											local def = Cosmetics.get(use(petId) or "")
											return if def then Text.get(use, def.nameKey) else ""
										end),
										FontFace = Theme.Fonts.Display,
										TextSize = Theme.TextSize.Large,
										TextColor3 = Theme.Paper.Heading,
										TextXAlignment = Enum.TextXAlignment.Left,
										TextTruncate = Enum.TextTruncate.AtEnd,
									}),
									InfoTip.new(scope, {
										AnchorPoint = Vector2.new(1, 0.5),
										Position = UDim2.fromScale(1, 0.5),
										Text = info,
									}),
								},
							}),
							line(
								2,
								scope:Computed(function(use): string
									local cat = PetLevels.categoryOf(use(petId)) or "hunt"
									return Text.get(use, "pet.level", {
										n = use(entry).lv,
										cat = Text.get(use, `pet.cat.{cat}`),
									})
								end),
								Theme.Paper.Text
							),
							Bar(scope, {
								Name = "PetExp",
								LayoutOrder = 3,
								Size = UDim2.new(1, 0, 0, Theme.Size.BarHeight),
								Value = scope:Computed(function(use): number
									local e = use(entry)
									return if e.lv >= PetLevels.MAX_LEVEL then 1 else e.xp
								end),
								Max = scope:Computed(function(use): number
									local e = use(entry)
									return if e.lv >= PetLevels.MAX_LEVEL then 1 else PetProgress.toNext(e.lv)
								end),
								Color = Theme.Resource.Exp,
							}),
							line(
								4,
								scope:Computed(function(use): string
									local e = use(entry)
									if e.lv >= PetLevels.MAX_LEVEL then
										return Text.get(use, "pet.exp.max")
									end
									return Text.get(use, "pet.exp", { xp = e.xp, need = PetProgress.toNext(e.lv) })
								end)
							),
						},
					}),
				},
			}),
			-- the bonuses now (at most three chips, wrapped to a second row when long)
			scope:New("Frame")({
				Name = "Chips",
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
						Wraps = true,
					}),
					scope:Computed(function(use, s: Scope): { Instance }
						local out: { Instance } = {}
						local list = PetBonuses.atLevel(use(petId), use(entry).lv)
						for i = 1, math.min(CHIPS, #list) do
							local b = list[i]
							table.insert(
								out,
								s:New("TextLabel")({
									LayoutOrder = i,
									AutomaticSize = Enum.AutomaticSize.X,
									Size = UDim2.fromOffset(0, 32),
									BackgroundColor3 = Theme.Paper.Raised,
									Text = Text.get(use, `petbonus.{b.stat}`, { v = number(use, b.value) }),
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Small,
									TextColor3 = Theme.Paper.Success,
									[Children] = {
										s:New("UICorner")({ CornerRadius = UDim.new(0, 16) }),
										s:New("UIPadding")({
											PaddingLeft = UDim.new(0, 10),
											PaddingRight = UDim.new(0, 10),
										}),
									},
								})
							)
						end
						return out
					end) :: any,
				},
			}),
			-- Feed / Change pet (44+ px targets)
			scope:New("Frame")({
				Name = "Actions",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 10),
					}),
					Button(scope, {
						Name = "Feed",
						LayoutOrder = 1,
						Size = UDim2.new(0.5, -5, 1, 0),
						Text = scope:Computed(function(use): string
							return Text.get(use, if use(nextTreat) then "pet.feed" else "pet.feed.none")
						end),
						Disabled = scope:Computed(function(use): boolean
							return use(nextTreat) == nil or use(busy)
						end),
						OnClick = feed,
					}),
					Button(scope, {
						Name = "Change",
						LayoutOrder = 2,
						Size = UDim2.new(0.5, -5, 1, 0),
						Variant = "secondary",
						Text = Text.T(scope, "pet.change"),
						OnClick = props.ChangePet,
					}),
				},
			}),
			-- today's state: the PD of the day and the hunt of the day
			scope:New("Frame")({
				Name = "Today",
				LayoutOrder = 4,
				Size = UDim2.new(1, 0, 0, 2 * (Theme.TextSize.Small + 8)),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					line(
						1,
						scope:Computed(function(use): string
							local d = use(daily)
							return Text.get(use, "pet.today", {
								fight = d.fight,
								fightMax = PetLevels.DAILY.fight,
								feed = d.feed,
								feedMax = PetLevels.DAILY.feed,
							})
						end)
					),
					line(
						2,
						scope:Computed(function(use): string
							local d = use(daily)
							if d.taskDone then
								return Text.get(use, "pet.task.done.short")
							end
							local task = PetProgress.taskOf(d.day)
							return Text.get(use, "pet.task", {
								task = Text.get(use, `pet.task.{task.id}`),
								n = d.task,
								goal = task.goal,
							})
						end)
					),
				},
			}),
		},
	})

	-- no pet out: one line and the way to the wardrobe
	local empty = scope:New("Frame")({
		Name = "NoPet",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(petId) == nil
		end),
		[Children] = {
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 0.5, -8),
				Size = UDim2.new(1, -2 * PAD, 0, Theme.TextSize.Body + 8),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "pet.none"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0.5, 8),
				Size = UDim2.fromOffset(220, Theme.Size.ButtonHeight),
				Text = Text.T(scope, "pet.change"),
				OnClick = props.ChangePet,
			}),
		},
	})

	return scope:New("Frame")({
		Name = "PetWindow",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { content, empty },
	})
end

return PetWindow
