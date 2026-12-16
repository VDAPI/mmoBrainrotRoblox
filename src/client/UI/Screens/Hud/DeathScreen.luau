--!strict
-- Death screen (DESIGN §3.4): dimmed world, "You died", respawn countdown and "Respawn now" for Dragon
-- Shards (W28: only shards, cheap; "Top up" opens the shop when the balance is short). Visible while the state branch `death` exists. S22: once the countdown ends (or after a
-- paid skip) two choices replace it: "Respawn in the city" [1] and "Respawn here" [2] (in a dungeon: at its
-- entrance); without a choice the server picks the city at `deadline`. Keys 1 and 2 are local to this screen.
-- FIX 2026-10-15: "Respawn here" shows its gold price (`death.hereCost`) and is disabled without enough gold.
-- S121: "VIP respawn (free)" above the paid buttons while counting, only with VIP and a free respawn left today.
-- 2026-10-21 (owner: too many descriptions): every note is one short line; what the respawn protection does sits behind
-- an "i" (Components/InfoLine on iron).
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): the content stands in the middle of the HUD's
-- layer and shrinks to fit a short one (a phone's layer is ~436 high; at 45 % its 440 px ran over the top bar).
-- Owner 2026-11-10 ("too much text"; UI plan package A, a button at most 18 characters): the choices answer "Where do you
-- want to respawn?" by the place ("City (free)", "Here (◉ 120)", "Dungeon entrance"), the skip says "Now for 5 ◆";
-- the keys 1 and 2 stand in front of the choices only where a keyboard is (the code adds them, not the texts).
-- Final UI review 2026-11-10: the content's size is Logic/HudZones.DEATH, and while the player is dead it is handed to
-- UI/HudCover (SetDeath): the message band keeps its alert line, toasts and a phone's M line off it, and what waits
-- comes after the screen closes (the killer's toast of a PvP death among them).
-- walka-F (audyt walka-smierc): the screen comes Config.DeathRecap.screenDelay s after death (the body falls first) with
-- the world greying (a ColorCorrectionEffect of its own in Lighting) and the low bell (Sfx ui.death). The "Defeated
-- by..." card (`death.recap`, Logic/DeathRecap): who with level and rank, the finishing blow, one tip, the last blows
-- under an (i). One step: the places show from the start, the picked one (`death.chosen`) acts when the countdown ends;
-- the skip for ◆ (or the VIP one instead) is a small button below. "Here" says where you really stand up
-- (`death.place`); a party Cleric near the body (`death.cleric`) shows "can resurrect you" with "Wait" (DeathWait).
-- Audit lochy-R01 P1 (owner 2026-12-15): in a running boss fight with comebacks left the dungeon choice reads "Back to
-- the fight (2)" (the comebacks left, the live count of the boss branch); without any, the entrance as before.
-- 2026-12-15 pvp_list_gonczy (audit pvp_strefy P7): after a PvP death the "Defeated by a player" card (Hud/KillerCard,
-- state `pvpDeath`) stands in the recap card's place; the content is HudZones.DEATH.card taller while it shows
-- ("Ignore" hides it).

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local CurrencyIcon = require(script.Parent.Parent.Parent.Components.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local KillerCard = require(script.Parent.KillerCard)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local Net = require(ReplicatedStorage.Shared.Net)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Vip = require(ReplicatedStorage.Shared.Logic.Vip)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local RECAP = Config.DeathRecap

local function label(scope: Scope, props: { [string]: any }): Instance
	local base = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Iron.Text,
		ZIndex = 52,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

-- package A: "[1] " / "[2] " in front of a choice where a keyboard is (the keys of this screen; no use on a phone).
local function keyHint(key: number): string
	return if UserInputService.KeyboardEnabled then `[{key}] ` else ""
end

local function escape(text: string): string
	return (string.gsub(string.gsub(string.gsub(text, "&", "&amp;"), "<", "&lt;"), ">", "&gt;"))
end

local function hex(color: Color3): string
	return "#" .. color:ToHex()
end

-- W28: the Dragon Currency icon at the left end of the paid respawn button (the text stays centred).
local function withCurrency(scope: Scope, button: Instance): Instance
	local icon = CurrencyIcon(scope, {
		Currency = "dragon",
		Surface = "iron",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 8, 0.5, 0),
		Size = UDim2.fromOffset(22, 22),
		ZIndex = 2,
	})
	icon.Parent = button
	return button
end

-- walka-F: the world greys while dead (a grade of its own; WorldController keeps the map's grade).
local GREY_NAME = "DeathGrey"
local function greyWorld(on: boolean)
	local grade = Lighting:FindFirstChild(GREY_NAME) :: ColorCorrectionEffect?
	if on and not grade then
		local fresh = Instance.new("ColorCorrectionEffect")
		fresh.Name = GREY_NAME
		fresh.Parent = Lighting
		grade = fresh
	end
	if not grade then
		return
	end
	local tween = TweenService:Create(
		grade,
		TweenInfo.new(if on then 0.6 else 0.4, Enum.EasingStyle.Quad),
		{ Saturation = if on then -0.85 else 0, Brightness = if on then -0.06 else 0 }
	)
	tween:Play()
	if not on then
		local done = grade
		tween.Completed:Once(function()
			if done.Saturation > -0.01 then
				done:Destroy()
			end
		end)
	end
end

export type Props = {
	OpenShop: (() -> ())?, -- W28: the Dragon Shop on the currency tab (the skip without enough shards)
}

local function DeathScreen(scope: Scope, props: Props?): Instance
	local openShop = props and props.OpenShop
	local death = State.Value({ "death" })
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local boss = State.Value({ "boss" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local busy = scope:Value(false)
	-- P7: the killer's card, until "Ignore" (a new PvP death shows it again)
	local pvpDeath = State.Value({ "pvpDeath" })
	local ignored = scope:Value(false)
	scope:Observer(pvpDeath):onChange(function()
		local killer = Fusion.peek(pvpDeath)
		if killer == nil or killer.remembered ~= true then
			ignored:set(false)
		end
	end)
	local hasCard = scope:Computed(function(use): boolean
		return use(death) ~= nil and use(pvpDeath) ~= nil and not use(ignored)
	end)

	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			if Fusion.peek(death) ~= nil then
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)

	local remaining = scope:Computed(function(use): number
		local d = use(death)
		return if d then math.max(0, d.respawnAt - use(now)) else 0
	end)
	local choosing = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and use(now) >= d.respawnAt
	end)
	local untilCity = scope:Computed(function(use): number
		local d = use(death)
		return if d and d.deadline then math.max(0, d.deadline - use(now)) else 0
	end)
	-- walka-F: the screen waits for the fall (screenDelay after death)
	local shown = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and use(now) >= (d.diedAt or 0) + RECAP.screenDelay
	end)
	local cost = scope:Computed(function(use): number
		local d = use(death)
		return if d then d.cost else 0
	end)
	local hereCost = scope:Computed(function(use): number
		local d = use(death)
		return if d and type(d.hereCost) == "number" then d.hereCost else 0
	end)
	local place = scope:Computed(function(use): string
		local d = use(death)
		return if d and type(d.place) == "string" then d.place else "here"
	end)
	local chosen = scope:Computed(function(use): string?
		local d = use(death)
		return if d and type(d.chosen) == "string" then d.chosen else nil
	end)
	local recap = scope:Computed(function(use): any
		local d = use(death)
		return if d then d.recap else nil
	end)
	local counting = scope:Computed(function(use): boolean
		return not use(choosing)
	end)
	-- S129: a death on a Blood Moon map during the event: no paid or VIP skip (a hint instead of the button)
	local moonBlocked = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and d.bloodMoon == true
	end)
	local canSkip = scope:Computed(function(use): boolean
		return use(counting) and not use(moonBlocked)
	end)

	local function invoke(name: string, ...: any)
		if Fusion.peek(busy) then
			return
		end
		busy:set(true)
		local args = { ... }
		task.spawn(function()
			local ok, err = Net.Invoke(name, table.unpack(args))
			busy:set(false)
			if not ok then
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- walka-F (one step): a place can be picked during the countdown too; it acts when the countdown ends.
	local function choose(choice: string)
		if Fusion.peek(shown) then
			invoke("RespawnChoice", choice)
		end
	end

	-- Keys 1 / 2 once the choice phase begins (local to this screen, not Keybinds actions); during the countdown only
	-- a click picks a place, so a skill key pressed in the fight a moment before death never picks one.
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			if processed or not Fusion.peek(shown) or not Fusion.peek(choosing) then
				return
			end
			if input.KeyCode == Enum.KeyCode.One or input.KeyCode == Enum.KeyCode.KeypadOne then
				choose("city")
			elseif input.KeyCode == Enum.KeyCode.Two or input.KeyCode == Enum.KeyCode.KeypadTwo then
				choose("here")
			end
		end)
	)

	-- W28 (owner): the skip costs Dragon Shards only (cheap, Config.RespawnNowCost); short = a refusal and the shop.
	local short = scope:Computed(function(use): boolean
		local owned = use(shards)
		return type(owned) ~= "number" or owned < use(cost)
	end)

	-- S121: the free VIP respawn (VipService; once per UTC day); walka-F: it replaces the paid skip, never beside it.
	local vipActive = State.Value({ "vip", "active" })
	local vipState = State.Value({ "account", "vip" })
	local vipReady = scope:Computed(function(use): boolean
		use(now) -- re-read every tick: the day may change while dead
		return use(canSkip) and use(vipActive) == true and Vip.respawnLeft(use(vipState), Clock.now()) > 0
	end)

	-- The card ----------------------------------------------------------------------------------------------
	local hasRecap = scope:Computed(function(use): boolean
		local r = use(recap)
		return r ~= nil and (r.kind == "fall" or r.nameKey ~= nil or r.name ~= nil or r.blowKey ~= nil)
	end)
	local hasHits = scope:Computed(function(use): boolean
		local r = use(recap)
		return r ~= nil and type(r.hits) == "table" and #r.hits > 0
	end)
	local whoText = scope:Computed(function(use): string
		local r = use(recap)
		if not r then
			return ""
		end
		if r.kind == "fall" then
			return `<b>{escape(Text.get(use, "death.cause.fall"))}</b>`
		end
		local name = if r.nameKey
			then Text.get(use, r.nameKey)
			elseif r.name then r.name
			else Text.get(use, "death.cause.effect")
		local line = `<b>{escape(name)}</b>`
		-- elites audit 2026-12-15: the one mark of a rank (★ / ★★ / 👑, Logic/Nameplate.badge)
		local star = if r.rank then Nameplate.badge(r.rank) else nil
		if star then
			line ..= ` <font color="{hex(Theme.Brass.Bright)}">{star}</font>`
		end
		local parts: { string } = {}
		if r.rank and r.rank ~= "normal" then
			table.insert(parts, Text.get(use, `death.rank.{r.rank}`))
		end
		if type(r.level) == "number" then
			local level = Text.get(use, "death.whoLevel", { level = r.level })
			if type(r.gap) == "number" and r.gap > 0 then
				level ..= ` (+{r.gap})`
			end
			table.insert(parts, level)
		end
		if #parts > 0 then
			local color = if type(r.gap) == "number" and r.gap > 0 then Theme.Iron.Warning else Theme.Iron.TextMuted
			line ..= ` <font color="{hex(color)}">· {escape(table.concat(parts, ", "))}</font>`
		end
		return line
	end)
	local blowText = scope:Computed(function(use): string
		local r = use(recap)
		if not r or r.kind == "fall" then
			return ""
		end
		local head = if r.blowKey
			then Text.get(use, "death.finisher", { blow = Text.get(use, r.blowKey) })
			else Text.get(use, "death.finisherPlain")
		return `{escape(head)} <font color="{hex(Theme.Iron.Danger)}"><b>{Format.number(r.amount or 0)}</b></font>`
	end)
	local hitsText = scope:Computed(function(use): string
		local r = use(recap)
		if not r or type(r.hits) ~= "table" then
			return ""
		end
		local rows: { string } = {}
		for i = #r.hits, 1, -1 do
			local hit = r.hits[i]
			local who = if hit.k
				then Text.get(use, hit.k)
				elseif hit.n then hit.n
				else Text.get(use, "death.lastHits.unknown")
			table.insert(
				rows,
				escape(Text.get(use, "death.lastHits.row", {
					s = (string.gsub(string.format("%.1f", hit.s or 0), "%.", Text.get(use, "format.decimal"))),
					who = who,
					amount = Format.number(hit.a or 0),
				}))
			)
		end
		return table.concat(rows, "\n")
	end)

	local card = scope:New("Frame")({
		Name = "Recap",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, 58),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = 0.15,
		Visible = scope:Computed(function(use): boolean
			return use(hasRecap) and not use(hasCard) -- the killer's card names a player killer itself
		end),
		ZIndex = 51,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Frame, Transparency = 0.4, Thickness = 1 }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Small),
				PaddingRight = UDim.new(0, Theme.Padding.Small),
				PaddingTop = UDim.new(0, 5),
				PaddingBottom = UDim.new(0, 5),
			}),
			label(scope, {
				Name = "Who",
				Size = UDim2.new(1, 0, 0, 26),
				RichText = true,
				Text = whoText,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			label(scope, {
				Name = "Blow",
				Position = UDim2.fromOffset(0, 27),
				Size = UDim2.new(1, 0, 0, 22),
				RichText = true,
				Text = blowText,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})

	local tip = scope:New("Frame")({
		Name = "Tip",
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, 40),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.2,
		Visible = scope:Computed(function(use): boolean
			local r = use(recap)
			return r ~= nil and r.tip ~= nil and r.tip ~= "" and (use(hasHits) or r.kind == "fall")
		end),
		ZIndex = 51,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("Frame")({
				Name = "Accent",
				Size = UDim2.new(0, 3, 1, 0),
				BackgroundColor3 = Theme.Iron.Link,
				BorderSizePixel = 0,
				ZIndex = 52,
			}),
			label(scope, {
				Name = "Text",
				Position = UDim2.fromOffset(Theme.Padding.Small + 3, 0),
				Size = UDim2.new(1, -(Theme.Padding.Small * 2 + 3), 1, 0),
				TextWrapped = true,
				TextSize = Theme.TextSize.Small,
				TextXAlignment = Enum.TextXAlignment.Left,
				Text = scope:Computed(function(use): string
					local r = use(recap)
					return if r and type(r.tip) == "string" and r.tip ~= "" then Text.get(use, r.tip, r.tipArgs) else ""
				end),
			}),
		},
	})

	-- The Cleric ------------------------------------------------------------------------------------------------
	local waiting = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and d.waiting == true
	end)
	local clericRow = scope:New("Frame")({
		Name = "Cleric",
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, 42),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = 0.15,
		Visible = scope:Computed(function(use): boolean
			local d = use(death)
			return d ~= nil and type(d.cleric) == "string"
		end),
		ZIndex = 51,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Iron.Success, Transparency = 0.3, Thickness = 1 }),
			label(scope, {
				Name = "Name",
				Position = UDim2.fromOffset(Theme.Padding.Small, 2),
				Size = UDim2.new(1, -(Theme.Padding.Small * 2 + 104), 0, 20),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = scope:Computed(function(use): string
					local d = use(death)
					return if d and type(d.cleric) == "string" then d.cleric else ""
				end),
			}),
			label(scope, {
				Name = "Text",
				Position = UDim2.fromOffset(Theme.Padding.Small, 21),
				Size = UDim2.new(1, -(Theme.Padding.Small * 2 + 104), 0, 18),
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = Text.T(scope, "death.cleric"),
			}),
			Button(scope, {
				Surface = "iron",
				Name = "Wait",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -5, 0.5, 0),
				Size = UDim2.fromOffset(100, 32),
				TextSize = Theme.TextSize.Small,
				Variant = "secondary",
				Disabled = scope:Computed(function(use): boolean
					return use(busy) or use(waiting)
				end),
				Text = Text.T(scope, "death.wait"),
				OnClick = function()
					invoke("DeathWait")
				end,
			}),
		},
	})

	-- The places ------------------------------------------------------------------------------------------------
	local function variantOf(choice: string): any
		return scope:Computed(function(use): string
			local picked = use(chosen)
			if picked then
				return if picked == choice then "primary" else "secondary"
			end
			return if choice == "city" then "primary" else "secondary"
		end)
	end

	local DEATH = HudZones.DEATH

	local content = scope:New("Frame")({
		Name = "Content",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		-- phones: 92% of the width, at most DEATH.w; P7: taller by the killer's card
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(DEATH.share, 0, 0, HudZones.deathHeight(use(hasCard)))
		end),
		BackgroundTransparency = 1,
		ZIndex = 51,
		[Children] = {
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(DEATH.w, math.huge) }),
			-- package A: inside the layer, 8 px from its edges
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					local size: Vector2 = use(Scale.HudSize)
					return HudZones.deathScale(size.Y, use(hasCard))
				end),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, 5),
			}),
			label(scope, {
				Name = "Title",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, 62),
				Text = Text.T(scope, "death.title"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Hero,
				TextColor3 = Theme.Iron.Danger,
				TextStrokeTransparency = 0.4,
			}),
			card,
			KillerCard(scope, {
				LayoutOrder = 1,
				Card = pvpDeath,
				Shown = hasCard,
				OnIgnore = function()
					ignored:set(true)
				end,
			}),
			tip,
			InfoLine.new(scope, {
				Name = "LastHits",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 20),
				Center = true,
				Visible = hasHits,
				Text = Text.T(scope, "death.lastHits"),
				InfoTitle = Text.T(scope, "death.lastHits"),
				Info = hitsText,
				Surface = "iron",
				Color = Theme.Iron.TextMuted,
				ZIndex = 52,
			}),
			clericRow,
			label(scope, {
				Name = "Countdown",
				LayoutOrder = 5,
				Size = UDim2.new(1, 0, 0, 24),
				Text = scope:Computed(function(use): string
					if use(waiting) then
						return Text.get(use, "death.waiting", { time = Format.time(math.ceil(use(untilCity))) })
					end
					if use(choosing) then
						return Text.get(use, "death.autoCity", { time = Format.time(math.ceil(use(untilCity))) })
					end
					return Text.get(use, "death.countdown", { time = Format.time(math.ceil(use(remaining))) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
			}),
			Button(scope, {
				Surface = "iron", -- S135: on a dark HUD / overlay surface
				Name = "RespawnCity",
				LayoutOrder = 6,
				Size = UDim2.new(1, 0, 0, 46),
				Variant = variantOf("city"),
				Disabled = busy,
				Text = scope:Computed(function(use): string
					return `{keyHint(1)}{Text.get(use, "death.respawnCity")}`
				end),
				OnClick = function()
					choose("city")
				end,
			}),
			Button(scope, {
				Surface = "iron", -- S135: on a dark HUD / overlay surface
				Name = "RespawnHere",
				LayoutOrder = 7,
				Size = UDim2.new(1, 0, 0, 46),
				Variant = variantOf("here"),
				Disabled = scope:Computed(function(use): boolean
					local owned = use(gold)
					return use(busy) or (use(hereCost) > 0 and (type(owned) ~= "number" or owned < use(hereCost)))
				end),
				Text = scope:Computed(function(use): string
					local where = use(place)
					if where == "entrance" then
						-- P1: the party's comebacks left (live while the fight runs)
						local b = use(boss)
						local left = if type(b) == "table" and type(b.returns) == "number" then b.returns else nil
						if left and left > 0 then
							return `{keyHint(2)}{Text.get(use, "death.backToFight", { n = left })}`
						end
						return `{keyHint(2)}{Text.get(use, "death.respawnEntrance")}`
					elseif where == "spawnPoint" then
						return `{keyHint(2)}{Text.get(use, "death.respawnNearest")}`
					end
					local price = use(hereCost)
					if price > 0 then
						return `{keyHint(2)}{Text.get(use, "death.respawnHereCost", { gold = Format.number(price) })}`
					end
					return `{keyHint(2)}{Text.get(use, "death.respawnHere")}`
				end),
				OnClick = function()
					choose("here")
				end,
			}),
			InfoLine.new(scope, {
				Name = "Protection",
				LayoutOrder = 8,
				Size = UDim2.new(1, 0, 0, 20),
				Center = true,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(place) == "here" then "death.hpSplit" else "death.hpFull")
				end),
				Info = Text.T(scope, "death.protectionNote.info"),
				InfoTitle = Text.T(scope, "death.protectionNote"),
				Surface = "iron",
				Color = Theme.Iron.TextMuted,
				ZIndex = 52,
			}),
			label(scope, {
				Name = "BloodMoonHint",
				LayoutOrder = 9,
				Size = UDim2.new(1, 0, 0, 24),
				Visible = scope:Computed(function(use): boolean
					return use(counting) and use(moonBlocked)
				end),
				TextWrapped = true,
				Text = Text.T(scope, "death.bloodMoonHint"),
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Danger,
			}),
			-- walka-F: one small skip button: the VIP one when it is ready, else the paid one (W28: shards only).
			Button(scope, {
				Surface = "iron",
				Name = "VipRespawn",
				LayoutOrder = 10,
				Size = UDim2.new(0.6, 0, 0, 36),
				TextSize = Theme.TextSize.Small,
				Variant = "secondary",
				Visible = vipReady,
				Disabled = busy,
				Text = Text.T(scope, "death.vipRespawn"),
				OnClick = function()
					invoke("VipRespawn")
				end,
			}),
			withCurrency(
				scope,
				Button(scope, {
					Surface = "iron",
					Name = "RespawnNow",
					LayoutOrder = 11,
					Size = UDim2.new(0.6, 0, 0, 36),
					TextSize = Theme.TextSize.Small,
					Variant = "ghost",
					Visible = scope:Computed(function(use): boolean
						return use(canSkip) and not use(vipReady)
					end),
					Text = scope:Computed(function(use): string
						return Text.get(use, if use(short) and openShop then "death.topUp" else "death.respawnNow", {
							cost = Format.number(use(cost)),
						})
					end),
					Disabled = busy,
					OnClick = function()
						if Fusion.peek(short) then
							-- a clear refusal at once (the server says the same), and the shop to top up
							Sounds.play("error")
							Toast.push(Text.now("death.error.noShards"), "error")
							if openShop then
								openShop()
							end
							return
						end
						invoke("RespawnNow")
					end,
				})
			),
		},
	}) :: Frame

	-- final UI review 2026-11-10: the band's messages keep off the content while it shows (UI/HudCover.SetDeath)
	scope:Observer(death):onBind(function()
		if Fusion.peek(death) ~= nil then
			HudCover.SetDeath(content)
		else
			HudCover.ClearDeath(content)
		end
	end)
	-- walka-F: the grey world and the bell come with the screen (after the fall), and leave with it
	local greyed = false
	scope:Observer(shown):onBind(function()
		local on = Fusion.peek(shown)
		if on ~= greyed then
			greyed = on
			greyWorld(on)
			if on then
				Sounds.key("ui.death")
			end
		end
	end)
	table.insert(scope, function()
		HudCover.ClearDeath(content)
		if greyed then
			greyWorld(false)
		end
	end)

	return scope:New("Frame")({
		Name = "DeathScreen",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = shown,
		ZIndex = 50,
		[Children] = {
			scope:New("Frame")({
				Name = "Shade",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = Scale.CoverSize,
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.45,
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UIGradient")({
						Color = ColorSequence.new(Theme.Announce.DeathGlow, Theme.Shade),
						Rotation = 90,
					}),
				},
			}),
			content,
		},
	})
end

return DeathScreen
