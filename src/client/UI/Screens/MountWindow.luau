--!strict
-- Mounts window (S97, docs/DESIGN-15.md §2): the owned mounts (level, speed, the active one), "To obtain" (boss and
-- quest mounts the character lacks; a premium one only while it is on sale), the details of the selected mount with a
-- preview in the account's mount skin (2026-12-09: turned by the player's hand, Components/PreviewTurn), choosing the
-- active mount and the upgrade panel (character level, gold, monster parts). "Upgrade" works only next to the
-- stablemaster (`Near`); the server checks everything again. Owner 2026-12-15 (tiers): one short line of level, speed
-- and Condition with the details behind an "i", the Feed button (oats for gold, anywhere) and the Condition the
-- shoeing needs.
-- Reads narrow state branches only (mounts, level, gold, inventory, the mount skin), never the whole character.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaProfileText = require(script.Parent.Parent.AreaProfileText)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local MountData = require(ReplicatedStorage.Shared.Data.Mounts)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local Mounts = require(ReplicatedStorage.Shared.Logic.Mounts)
local Net = require(ReplicatedStorage.Shared.Net)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewTurn = require(script.Parent.Parent.Components.PreviewTurn)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local ViewSize = require(script.Parent.Parent.ViewSize)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Near: Fusion.UsedAs<boolean>, -- next to the stablemaster (upgrades)
	-- leads to where a mount comes from and closes the window (nil: nowhere to lead)
	Guide: (def: MountData.MountDef) -> (() -> ())?,
	OpenWardrobe: () -> (), -- the wardrobe on its mount skin tab
}

local LIST_WIDTH = 320
local ROW = 64
local PREVIEW = 210
local UNDER = 134 -- a mount not owned yet: its name, numbers and "Guide me" under the preview
-- the preview's camera: 13 studs out and 2.4 above the point it looks at (the hooves on the ground at y 0)
local MOUNT_LOOK_AT = Vector3.new(0, 2.6, 0)
local MOUNT_PITCH = math.atan(2.4 / 13)
local MOUNT_DISTANCE = math.sqrt(13 * 13 + 2.4 * 2.4)

local function invoke(name: string, arg: string)
	task.spawn(function()
		local ok, err = Net.Invoke(name, arg)
		if ok then
			Sounds.play("success")
		else
			Sounds.play("error")
			Toast.push(Text.now(err or "error.internal", { level = Config.Mount.minLevel }), "error")
		end
	end)
end

-- Owned mounts sorted by level (highest first), then by id.
local function ownedList(state: any): { { id: string, lvl: number } }
	local out: { { id: string, lvl: number } } = {}
	if type(state) ~= "table" or type(state.owned) ~= "table" then
		return out
	end
	for id, entry in state.owned do
		if MountData.get(id) then
			table.insert(out, { id = id, lvl = math.clamp(tonumber(entry.lvl) or 1, 1, Config.Mount.maxLevel) })
		end
	end
	table.sort(out, function(a, b)
		if a.lvl ~= b.lvl then
			return a.lvl > b.lvl
		end
		return a.id < b.id
	end)
	return out
end

local function premiumOnSale(id: string): boolean
	for _, offer in Premium.mountOffers() do
		if offer.mount == id then
			return true
		end
	end
	return false
end

-- "Rare loot: Grimrok" / "The stablemaster's quest" / the premium shop.
local function sourceText(use: Fusion.Use, def: MountData.MountDef): string
	if def.source == "boss" and def.boss then
		local boss = Bosses.get(def.boss)
		-- the boss's first name ("Grimrok, Wódz Goblinów" was cut on every row)
		local name = if boss then Text.get(use, boss.nameKey) else def.boss
		return Text.get(use, "mount.source.boss", { boss = string.match(name, "^[^,]+") or name })
	elseif def.source == "quest" then
		return Text.get(use, "mount.source.quest")
	elseif def.source == "premium" then
		return Text.get(use, "premium.mounts.title")
	end
	return ""
end

-- Each kind of mount's picture on the shop sheet (its plainest mount skin): a warg, a lion and a dragon under one horse
-- head read as the same animal. A mount without one keeps the horse head.
local PICTURE: { [string]: string } = {
	mount_horse = "mountskin_meadow",
	mount_grimrok = "mountskin_warg_raider",
	mount_morvane = "mountskin_shade",
	mount_azgor = "mountskin_lion_war",
	mount_vaelgrath = "mountskin_drake_rider",
	mount_royal = "mountskin_griffin_wild",
}

local function swatch(s: Scope, def: MountData.MountDef, dim: boolean): Instance
	local picture = PICTURE[def.id]
	return s:New("Frame")({
		Position = UDim2.fromOffset(8, 8),
		Size = UDim2.fromOffset(ROW - 16, ROW - 16),
		BackgroundColor3 = if picture then Theme.Paper.Hover else Theme.tint(def.look.colors.base),
		BackgroundTransparency = if dim and not picture then 0.5 else 0,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Color = Theme.tint(def.look.colors.accent), Thickness = Theme.Stroke.Thick }),
			-- R02b: the mount picture of the HUD sheet ("»" until it loads), no colour emoji
			ArtIcon(s, {
				Key = if picture then UiArt.cosmetic(picture) else UiArt.hudIcon("mount"),
				Glyph = "»",
				GlyphColor = Theme.readable(def.look.colors.accent, "paper"),
				GlyphStroke = 0.4,
				ImageScale = if picture then 1.15 else 0.8,
				Size = UDim2.fromScale(1, 1),
				Label = { TextScaled = true, FontFace = Theme.Fonts.BodyBold },
			}),
		},
	})
end

-- The chosen row's brass frame.
local function pickedFrame(s: Scope, on: boolean): Instance
	return s:New("UIStroke")({
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		Color = Theme.Brass.Frame,
		Thickness = Theme.Stroke.Normal,
		Enabled = on,
	})
end

local function line(
	s: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	color: Fusion.UsedAs<Color3>?,
	size: number?
): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = text,
		TextWrapped = true,
		FontFace = Theme.Fonts.Body,
		TextSize = size or Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

local function MountWindow(scope: Scope, props: Props): Fusion.Child
	local mounts = State.Value({ "character", "mounts" })
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local inventory = State.Value({ "character", "inventory" })
	-- owner 2026-12-13: one look per mount (account.cosmetics.mountSkins)
	local skins = State.Value({ "account", "cosmetics", "mountSkins" })
	local function skinOf(map: any, id: string?): string?
		local worn = if id and type(map) == "table" then map[id] else nil
		return if type(worn) == "string" then worn else nil
	end
	local picked = scope:Value(nil :: string?)

	-- The mount shown on the right: the picked one, else the active one, else the first of the list.
	local selected = scope:Computed(function(use): string?
		local id = use(picked)
		if id and MountData.get(id) then
			return id
		end
		local state = use(mounts)
		local first = Mounts.activeOf(state) or (ownedList(state)[1] or {} :: any).id
		if first then
			return first
		end
		for _, def in MountData.list do
			if Mounts.isObtainable(def, premiumOnSale) then
				return def.id
			end
		end
		return nil
	end)
	local ownedLevel = scope:Computed(function(use): number?
		local id = use(selected)
		local state = use(mounts)
		local entry = id and type(state) == "table" and state.owned and state.owned[id]
		return if entry then math.clamp(tonumber(entry.lvl) or 1, 1, Config.Mount.maxLevel) else nil
	end)

	-- List ----------------------------------------------------------------------------------------------------------
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local state = use(mounts)
		local lvl = tonumber(use(level)) or 1
		local owned = ownedList(state)
		local active = Mounts.activeOf(state)
		local current = use(selected)
		local order = 0
		local function add(child: Instance)
			order += 1
			(child :: any).LayoutOrder = order
			table.insert(out, child)
		end
		if #owned == 0 then
			local key = if lvl >= Config.Mount.minLevel then "mount.empty" else "mount.error.level"
			add(line(s, 0, Text.get(use, key, { level = Config.Mount.minLevel }), Theme.Paper.TextMuted))
		end
		for _, item in owned do
			local def = MountData.get(item.id) :: MountData.MountDef
			add(s:New("TextButton")({
				Size = UDim2.new(1, 0, 0, ROW),
				AutoButtonColor = false,
				Text = "",
				BackgroundColor3 = if current == item.id then Theme.Paper.Hover else Theme.Paper.Raised,
				BackgroundTransparency = 0.2,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					picked:set(item.id)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					pickedFrame(s, current == item.id),
					swatch(s, def, false),
					s:New("TextLabel")({
						Position = UDim2.fromOffset(ROW + 2, 6),
						Size = UDim2.new(1, -(ROW + 8), 0, 26),
						BackgroundTransparency = 1,
						Text = Text.get(use, def.nameKey),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = if active == item.id then Theme.Paper.Heading else Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					s:New("TextLabel")({
						Position = UDim2.fromOffset(ROW + 2, 34),
						Size = UDim2.new(1, -(ROW + 8), 0, 22),
						BackgroundTransparency = 1,
						Text = `{Text.get(use, "mount.level", { lvl = item.lvl, max = Config.Mount.maxLevel })} · ×{AreaProfileText.mul(
							use,
							Mounts.speedMul(item.id, item.lvl)
						)}{if active == item.id then ` · {Text.get(use, "mount.active")}` else ""}`,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if active == item.id then Theme.Paper.Heading else Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			}))
		end
		-- To obtain: mounts the character lacks (a premium one only while on sale).
		local toGet: { MountData.MountDef } = {}
		local have = if type(state) == "table" and type(state.owned) == "table" then state.owned else {}
		for _, def in MountData.list do
			if have[def.id] == nil and Mounts.isObtainable(def, premiumOnSale) then
				table.insert(toGet, def)
			end
		end
		if #toGet > 0 then
			add(s:New("TextLabel")({
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundTransparency = 1,
				Text = Text.get(use, "mount.toGet"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Bottom,
			}))
		end
		for _, def in toGet do
			add(s:New("TextButton")({
				Size = UDim2.new(1, 0, 0, ROW),
				AutoButtonColor = false,
				Text = "",
				BackgroundColor3 = if current == def.id then Theme.Paper.Hover else Theme.Paper.Surface,
				BackgroundTransparency = 0.3,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					picked:set(def.id)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					pickedFrame(s, current == def.id),
					swatch(s, def, true),
					s:New("TextLabel")({
						Position = UDim2.fromOffset(ROW + 2, 6),
						Size = UDim2.new(1, -(ROW + 8), 0, 26),
						BackgroundTransparency = 1,
						Text = Text.get(use, def.nameKey),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					s:New("TextLabel")({
						Position = UDim2.fromOffset(ROW + 2, 34),
						Size = UDim2.new(1, -(ROW + 8), 0, 22),
						BackgroundTransparency = 1,
						Text = `×{AreaProfileText.mul(use, Mounts.speedMul(def.id, 1))} · {sourceText(use, def)}`,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			}))
		end
		return out
	end)

	local view = ViewSize.new(scope)
	-- Preview ---------------------------------------------------------------------------------------------------------
	local viewport = scope:New("ViewportFrame")({
		LayoutOrder = 1,
		-- a mount not owned yet has little under it: the preview takes the room
		Size = scope:Computed(function(use): UDim2
			local area = use(view.size)
			local free = if area and use(ownedLevel) == nil then area.h - UNDER else PREVIEW
			return UDim2.new(1, 0, 0, math.max(150, free))
		end),
		Visible = scope:Computed(function(use): boolean
			return use(selected) ~= nil
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		Ambient = Color3.fromRGB(160, 150, 140),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1, -1),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
		},
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)

	local model: Model? = nil
	local shown = scope:Computed(function(use): string
		local id = use(selected)
		return `{id or ""}|{skinOf(use(skins), id) or ""}`
	end)
	local function rebuild()
		if model then
			model:Destroy()
			model = nil
		end
		local id = Fusion.peek(selected)
		if not id then
			return
		end
		model = MountLook.preview(id, skinOf(Fusion.peek(skins), id))
		if model then
			model.Parent = viewport
		end
	end
	rebuild()
	scope:Observer(shown):onChange(rebuild)
	table.insert(scope, function()
		if model then
			model:Destroy()
		end
	end)
	-- owner 2026-12-09 (the wardrobe: "it turns by itself and I can do nothing"): the mount turns only by the player's
	-- hand, starting from its side; the preview sits in the details' scrolling list (drags only turn, the wheel
	-- scrolls)
	PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Yaw = PreviewOrbit.SIDE,
		Pitch = MOUNT_PITCH,
		Scrolling = true,
		Aim = function(): (Vector3, number)
			return MOUNT_LOOK_AT, MOUNT_DISTANCE
		end,
	})

	-- Details and upgrade -----------------------------------------------------------------------------------------
	local details = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local chosen = use(selected)
		local def = chosen and MountData.get(chosen)
		if not chosen or not def then
			table.insert(out, line(s, 2, Text.get(use, "mount.pick"), Theme.Paper.TextMuted, Theme.TextSize.Body))
			return out
		end
		local id: string = chosen
		local owned = use(ownedLevel)
		local lvl = owned or 1
		local state = use(mounts)
		local active = Mounts.activeOf(state)
		-- 2026-10-21 (owner: too many detailed descriptions): its story behind the one "i" (after the numbers)
		table.insert(out, line(s, 2, Text.get(use, def.nameKey), Theme.Paper.Heading, Theme.TextSize.Large))
		-- 2026-12-15: level · speed · Condition in one line, the rest behind the "i"
		local entry = if owned and type(state) == "table" and state.owned then state.owned[id] else nil
		local need = if owned then Mounts.condNeed(owned) else nil
		local cond = Mounts.condOf(entry)
		local day = Time.dayNumber(Clock.now())
		local daily = Mounts.dailyOf(if type(state) == "table" then state else nil, day)
		local parts = {
			Text.get(use, "mount.level", { lvl = lvl, max = Config.Mount.maxLevel }),
			`×{AreaProfileText.mul(use, Mounts.speedMul(id, lvl))}`,
		}
		if need then
			table.insert(parts, Text.get(use, "mount.cond", { cur = cond, need = need }))
		end
		local stats = line(s, 1, table.concat(parts, " · ")) :: TextLabel
		stats.Size = UDim2.new()
		stats.AutomaticSize = Enum.AutomaticSize.XY
		s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink, Parent = stats })
		local info = Text.get(use, "mount.info", {
			min = AreaProfileText.mul(use, Mounts.speedMul(id, 1)),
			max = AreaProfileText.mul(use, Mounts.maxMulOf(id)),
			tier = Mounts.tierOf(id),
			studs = MountData.CONDITION.ridePerStuds,
			ride = daily.ride,
			rideMax = MountData.CONDITION.rideDaily,
			oats = MountData.OATS.cond,
			fed = daily.oats,
			fedMax = MountData.OATS.perDay,
			s = AreaProfileText.mul(use, Mounts.mountTime(lvl)),
		})
		table.insert(
			out,
			s:New("Frame")({
				LayoutOrder = 3,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					stats,
					InfoTip.new(s, { Text = `{Text.get(use, `mount.{def.id}.desc`)}\n\n{info}`, LayoutOrder = 2 }),
				},
			})
		)
		if owned and need then
			local charLevel = tonumber(use(level)) or 1
			local fedOk, fedErr, cost =
				Mounts.canFeed({ level = charLevel, gold = tonumber(use(gold)) or 0, mounts = state }, id, day)
			table.insert(
				out,
				Button(s, {
					LayoutOrder = 4,
					Size = UDim2.new(1, 0, 0, 44),
					Variant = "secondary",
					TextSize = Theme.TextSize.Small,
					Text = Text.get(use, "mount.feed", { gold = Format.number(cost) }),
					Disabled = not fedOk,
					OnClick = function()
						invoke("MountFeed", id)
					end,
				})
			)
			if fedErr and fedErr ~= "mount.error.condFull" then
				table.insert(out, line(s, 5, Text.get(use, fedErr), Theme.Paper.TextMuted))
			end
		end
		if not owned then
			-- where it comes from stands on its row in the list
			local guide = props.Guide(def)
			if guide then
				table.insert(
					out,
					Button(s, {
						LayoutOrder = 7,
						Size = UDim2.fromOffset(220, 44),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, "shop.vendor.guide"),
						OnClick = guide,
					})
				)
			end
			return out
		end
		-- Look (the account's mount skin) and the wardrobe.
		local skinId = skinOf(use(skins), def.id)
		local skinDef = if type(skinId) == "string" then Cosmetics.get(skinId) else nil
		table.insert(
			out,
			s:New("Frame")({
				LayoutOrder = 6,
				Size = UDim2.new(1, 0, 0, 44),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("TextLabel")({
						Size = UDim2.new(1, -170, 1, 0),
						BackgroundTransparency = 1,
						Text = if skinDef
							then Text.get(use, "mount.skin", { skin = Text.get(use, skinDef.nameKey) })
							else Text.get(use, "mount.skin.none"),
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					Button(s, {
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.fromOffset(160, 44),
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(s, "mount.openWardrobe"),
						OnClick = props.OpenWardrobe,
					}),
				},
			})
		)
		local isActive = active == id
		table.insert(
			out,
			Button(s, {
				LayoutOrder = 7,
				Size = UDim2.new(1, 0, 0, 44),
				Variant = if isActive then "secondary" else "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(s, if isActive then "mount.active" else "mount.choose"),
				Disabled = isActive,
				OnClick = function()
					invoke("MountSetActive", id)
				end,
			})
		)
		-- Upgrade panel.
		if owned >= Config.Mount.maxLevel then
			table.insert(out, line(s, 8, Text.get(use, "mount.upgrade.max"), Theme.Paper.Success, Theme.TextSize.Body))
			return out
		end
		local step = Mounts.upgradeCost(id, owned + 1)
		if not step then
			return out
		end
		local charLevel = tonumber(use(level)) or 1
		local money = tonumber(use(gold)) or 0
		local inv = use(inventory)
		local counts: { [string]: number } = {}
		for _, m in step.materials do
			counts[m.id] = if type(inv) == "table" then Inventory.count(inv :: any, m.id) else 0
		end
		local ok, err = Mounts.canUpgrade({ level = charLevel, gold = money, mounts = state }, id, counts)
		local near = use(props.Near)
		table.insert(
			out,
			line(
				s,
				8,
				Text.get(use, "mount.upgrade.title", { lvl = owned + 1 }),
				Theme.Paper.Heading,
				Theme.TextSize.Body
			)
		)
		table.insert(
			out,
			line(
				s,
				9,
				Text.get(use, "mount.upgrade.speed", {
					from = AreaProfileText.mul(use, Mounts.speedMul(id, owned)),
					to = AreaProfileText.mul(use, Mounts.speedMul(id, owned + 1)),
				})
			)
		)
		if Mounts.mountTime(owned) ~= Mounts.mountTime(owned + 1) then
			table.insert(
				out,
				line(
					s,
					10,
					Text.get(use, "mount.upgrade.mountTime", {
						from = AreaProfileText.mul(use, Mounts.mountTime(owned)),
						to = AreaProfileText.mul(use, Mounts.mountTime(owned + 1)),
					})
				)
			)
		end
		table.insert(
			out,
			line(
				s,
				11,
				Text.get(use, "mount.upgrade.needLevel", { level = step.level }),
				if charLevel >= step.level then Theme.Paper.Text else Theme.Paper.Danger
			)
		)
		table.insert(
			out,
			line(
				s,
				12,
				Text.get(use, "mount.upgrade.cond", { have = cond, need = need or 0 }),
				if cond >= (need or 0) then Theme.Paper.Text else Theme.Paper.Danger
			)
		)
		table.insert(
			out,
			line(
				s,
				13,
				Text.get(use, "mount.upgrade.gold", { have = Format.number(money), cost = Format.number(step.gold) }),
				if money >= step.gold then Theme.Paper.Heading else Theme.Paper.Danger
			)
		)
		local mats: { Instance } = {}
		for i, m in step.materials do
			local item = Items.get(m.id)
			local have = counts[m.id] or 0
			table.insert(
				mats,
				s:New("Frame")({
					LayoutOrder = i,
					Size = UDim2.fromOffset(150, 48),
					BackgroundTransparency = 1,
					[Children] = {
						-- at the left end, beside its name (ItemIcon's default centre stood under the label)
						ItemIcon(s, {
							Def = item,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.fromScale(0, 0.5),
							Size = UDim2.fromOffset(44, 44),
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(50, 0),
							Size = UDim2.new(1, -50, 1, 0),
							BackgroundTransparency = 1,
							Text = `{have}/{m.n}\n{Text.get(use, `item.{m.id}.name`)}`,
							TextWrapped = true,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if have >= m.n then Theme.Paper.Text else Theme.Paper.Danger,
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
					},
				})
			)
		end
		table.insert(
			out,
			s:New("Frame")({
				LayoutOrder = 14,
				Size = UDim2.new(1, 0, 0, 48),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					mats :: any,
				},
			})
		)
		local reason = if not near then "mount.upgrade.atStable" elseif not ok then err else nil
		table.insert(
			out,
			Button(s, {
				LayoutOrder = 15,
				Size = UDim2.new(1, 0, 0, 44),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(s, "mount.upgrade"),
				Disabled = reason ~= nil,
				OnClick = function()
					invoke("MountUpgrade", id)
				end,
			})
		)
		if reason then
			table.insert(out, line(s, 16, Text.get(use, reason, { level = step.level }), Theme.Paper.Warning))
		end
		return out
	end)

	local area = scope:New("Frame")({
		Name = "Area",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = view.ruler,
	})
	view.watch(area)
	return {
		area,
		scope:New("ScrollingFrame")({
			Size = UDim2.new(0, LIST_WIDTH, 1, 0),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 14),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				rows :: any,
			},
		}),
		scope:New("ScrollingFrame")({
			Position = UDim2.fromOffset(LIST_WIDTH + 16, 0),
			Size = UDim2.new(1, -(LIST_WIDTH + 16), 1, 0),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 14),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				viewport :: Instance,
				details :: any,
			},
		}),
	}
end

return MountWindow
