--!strict
-- HUD R02 hud.cel (P3, P4, P13): the dungeon boss bar, one element (Logic/HudZones.BOSS_BAR, 612 x 96 on PC and a
-- tablet; Logic/TopBand's strip over M on a phone). Parts (Logic/TargetHud.bossBar):
--   medallion  the boss's portrait (UiArt bossowie/boss_<id>, its initial until uploaded) in an orange ring, red in rage
--   plate      iron with a light top edge and rivets: the name, the tags (shield helpers "shield x2", ENRAGED,
--              staggered) and "Phase 2/3" on its row; the HP bar (red, blue while shielded, the pale ghost of a loss,
--              the numbers left, the share right) with the phase thresholds as diamonds on its top edge (the next one
--              bright, the passed ones dark); the cast line under it (the channel to break wins over a blow to dodge)
--   clock      the time to the enrage (yellow under 3 min, red under 1), after it the time to the first fury pulse,
--              then the pulses so far and the seconds to the next one; the fight's hard limit shows under it while the
--              pointer is on the clock or under 3 min are left
-- A phone has a strip at the top of the centre column (Logic/PhoneHud.BOSS): the same portrait, name, phase diamonds
-- and clock on one low plate; the cast line covers its rows while it runs.
-- `Boss` is the state branch `boss` (DungeonService.publish), `Cast` the boss model's running cast
-- (Vfx/BossCastBar.castOf), `Compact` the phone. The clock text ticks at 4 Hz only while the bar shows.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Bar = require(script.Parent.Bar)
local BossCast = require(ReplicatedStorage.Shared.Logic.BossCast)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local CastLine = require(script.Parent.CastLine)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Medallion = require(script.Parent.Medallion)
local Scale = require(script.Parent.Parent.Scale)
local TargetHud = require(ReplicatedStorage.Shared.Logic.TargetHud)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)

local Children = Fusion.Children
local peek = Fusion.peek

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Boss: Fusion.StateObject<any>,
	Cast: Fusion.StateObject<CastLine.Cast?>,
	Compact: Fusion.StateObject<boolean>,
	Position: UsedAs<UDim2>,
	Size: UsedAs<UDim2>,
}

local TICK = 0.25
local TAG_H = 17
local TAG_PAD = 6
local TAG_GAP = 4
local MARK = 10 -- a phase diamond (three drawn: bosses have two thresholds)
-- a phone's strip: the clock's end, the share and the phase right of the name, the rows' heights, a phase diamond
local STRIP_CLOCK = 58
local STRIP_WIDE = 330
local STRIP_SHARE = 40
local STRIP_PHASE = 28
local STRIP_ROW = 20
local STRIP_BAR = 13
local STRIP_MARK = 8

local function warnColor(level: string): Color3
	return if level == "danger"
		then Theme.Iron.Danger
		elseif level == "warn" then Theme.Iron.Warning
		else Theme.Iron.Text
end

-- The channel to break as a cast line (its spell's name from the boss's attacks).
local function channelCast(use: Fusion.Use, b: any): CastLine.Cast?
	local c = b.channel
	if type(c) ~= "table" then
		return nil
	end
	local name = Text.get(use, "hud.cast.channel")
	for _, key in BossCast.nameKeys(b.id, if type(c.id) == "string" then c.id else nil, nil) do
		if Locale.has(key) then
			name = Text.get(use, key)
			break
		end
	end
	return {
		name = name,
		kind = "channel",
		endsAt = tonumber(c.endsAt) or 0,
		need = tonumber(c.need) or 1,
		done = tonumber(c.done) or 0,
	}
end

local function BossBar(scope: Scope, props: Props): Instance
	local boss = props.Boss
	local shown = scope:Computed(function(use): boolean
		return type(use(boss)) == "table"
	end)
	local compact = props.Compact
	local full = scope:Computed(function(use): boolean
		return not use(compact)
	end)

	-- the clock (server time), 4 Hz while the bar shows
	local now = scope:Value(Workspace:GetServerTimeNow())
	local connection: RBXScriptConnection? = nil
	local acc = 0
	local function stop()
		if connection then
			connection:Disconnect()
			connection = nil
		end
	end
	table.insert(scope, stop)
	scope:Observer(shown):onBind(function()
		if peek(shown) then
			now:set(Workspace:GetServerTimeNow())
			if not connection then
				connection = RunService.Heartbeat:Connect(function(dt)
					acc += dt
					if acc >= TICK then
						acc = 0
						now:set(Workspace:GetServerTimeNow())
					end
				end)
			end
		else
			stop()
		end
	end)

	local layout = scope:Computed(function(use): TargetHud.BossLayout
		local size: UDim2 = use(props.Size)
		return TargetHud.bossBar(size.X.Offset, size.Y.Offset)
	end)
	local function at(part: string): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local b = (use(layout) :: any)[part] :: TargetHud.Box
			return UDim2.fromOffset(b.x, b.y)
		end)
	end
	local function sized(part: string, dw: number?): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			local b = (use(layout) :: any)[part] :: TargetHud.Box
			return UDim2.fromOffset(b.w + (dw or 0), b.h)
		end)
	end

	local def = scope:Computed(function(use): Bosses.BossDef?
		local b = use(boss)
		return if type(b) == "table" then Bosses.get(b.id) else nil
	end)
	local hp = scope:Computed(function(use): number
		local b = use(boss)
		return if type(b) == "table" then math.max(0, tonumber(b.hp) or 0) else 0
	end)
	local maxHp = scope:Computed(function(use): number
		local b = use(boss)
		return if type(b) == "table" then math.max(1, tonumber(b.maxHp) or 1) else 1
	end)
	local share = scope:Computed(function(use): number
		return math.clamp(use(hp) / use(maxHp), 0, 1)
	end)
	local percent = scope:Computed(function(use): string
		local s = use(share)
		return `{if s > 0 then math.max(1, math.floor(s * 100 + 0.5)) else 0}%`
	end)
	local enraged = scope:Computed(function(use): boolean
		local b = use(boss)
		return type(b) == "table" and b.enraged == true
	end)
	local shielded = scope:Computed(function(use): boolean
		local b = use(boss)
		return type(b) == "table" and b.shielded == true
	end)
	local name = scope:Computed(function(use): string
		local b = use(boss)
		return if type(b) == "table" and type(b.nameKey) == "string" then Text.get(use, b.nameKey) else ""
	end)
	-- round 3: the smallest texts keep about 13 real pixels on a laptop
	local tiny = scope:Computed(function(use): number
		return Scale.text(use, Theme.TextSize.Tiny)
	end)
	local phaseText = scope:Computed(function(use): string
		local b = use(boss)
		return if type(b) == "table" then Text.get(use, "boss.phase", { phase = b.phase or 1 }) else ""
	end)
	local clock = scope:Computed(function(use): TargetHud.Clock
		return TargetHud.clock(use(boss), use(now))
	end)
	local clockSmall = scope:Computed(function(use): string
		local c = use(clock)
		if c.mode == "enrage" then
			return Text.get(use, "hud.boss.toEnrage")
		elseif c.mode == "fury" then
			return Text.get(use, "hud.boss.toFury")
		elseif c.mode == "pulse" then
			return Text.get(use, "hud.boss.fury", { time = math.ceil(c.seconds) })
		end
		return ""
	end)
	local limitLeft = scope:Computed(function(use): number
		local b = use(boss)
		return if type(b) == "table" then Time.remaining(tonumber(b.endsAt) or 0, use(now)) else math.huge
	end)
	-- the clock's big line (a phone's end cap shows the hard limit where the ring is gone)
	local clockBig = scope:Computed(function(use): string
		local c = use(clock)
		if c.mode == "pulse" then
			return Text.get(use, "hud.boss.pulses", { n = c.pulses })
		end
		return Time.format(if c.mode == "none" then use(limitLeft) else c.seconds)
	end)
	local portraitKey = scope:Computed(function(use): string?
		local b = use(boss)
		local own = if type(b) == "table" and type(b.id) == "string" then UiArt.boss(b.id) else nil
		-- round 3: until his portrait is loaded the boss sign stands there, not his initial
		UiArtState.ensureKey(own)
		return if UiArtState.ready(use, own) then own else UiArt.hudIcon("md_boss")
	end)
	local initial = scope:Computed(function(use): string
		return string.sub(use(name), 1, 1)
	end)
	local cast = scope:Computed(function(use): CastLine.Cast?
		local b = use(boss)
		if type(b) ~= "table" then
			return nil
		end
		return channelCast(use, b) or use(props.Cast)
	end)
	local ring = scope:Computed(function(use): Color3
		return if use(enraged) then Theme.Iron.Danger else Theme.Plate.Boss
	end)

	-- the tags on the name row, right to left: phase, enrage, stagger, shield helpers
	type Tag = { text: string, color: Color3, fill: boolean }
	local tags = scope:Computed(function(use): { Tag }
		local b = use(boss)
		if type(b) ~= "table" then
			return {}
		end
		local list: { Tag } = {}
		-- audit lochy R01 P1 (merged 2026-12-16): the world boss (WorldBossService sets this state near him): the crowd
		if b.world and type(b.crowd) == "number" then
			table.insert(
				list,
				{ text = Text.get(use, "boss.crowd", { n = b.crowd }), color = Theme.Iron.Text, fill = false }
			)
		end
		local adds = tonumber(b.shieldAdds) or 0
		if b.shielded and adds > 0 then
			table.insert(
				list,
				{ text = Text.get(use, "hud.boss.adds", { n = adds }), color = Theme.Resource.Shield, fill = false }
			)
		elseif b.shielded then
			table.insert(list, { text = Text.get(use, "boss.shielded"), color = Theme.Resource.Shield, fill = false })
		end
		if b.staggered then
			table.insert(list, { text = Text.get(use, "boss.staggered"), color = Theme.Iron.Warning, fill = false })
		end
		if b.enraged then
			table.insert(list, { text = Text.get(use, "boss.enraged"), color = Theme.Iron.Danger, fill = true })
		end
		return list
	end)
	local function tagWidth(use: Fusion.Use, t: Tag): number
		return TextMeasure.width(use, t.text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 2 * TAG_PAD
	end
	local phaseW = scope:Computed(function(use): number
		return TextMeasure.width(use, use(phaseText), Theme.Fonts.BodyBold, use(tiny)) + 2
	end)
	local tagsW = scope:Computed(function(use): number
		local total = use(phaseW)
		for _, t in use(tags) do
			total += tagWidth(use, t) + TAG_GAP
		end
		return total
	end)

	local function tagLabel(index: number): Instance
		local tag = scope:Computed(function(use): Tag?
			return use(tags)[index]
		end)
		return scope:New("TextLabel")({
			Name = `Tag{index}`,
			LayoutOrder = 10 - index,
			Size = scope:Computed(function(use): UDim2
				local t = use(tag)
				return if t then UDim2.fromOffset(tagWidth(use, t), TAG_H) else UDim2.fromOffset(0, TAG_H)
			end),
			Visible = scope:Computed(function(use): boolean
				return use(tag) ~= nil
			end),
			BackgroundColor3 = scope:Computed(function(use): Color3
				local t = use(tag)
				return if t and t.fill then Theme.mix(t.color, Theme.Shade, 0.55) else Theme.Iron.Sunken
			end),
			Text = scope:Computed(function(use): string
				local t = use(tag)
				return if t then t.text else ""
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Tiny,
			TextColor3 = scope:Computed(function(use): Color3
				local t = use(tag)
				return if t then (if t.fill then Theme.Iron.Text else t.color) else Theme.Iron.Text
			end),
			ZIndex = 3,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = 1,
					Color = scope:Computed(function(use): Color3
						local t = use(tag)
						return if t then t.color else Theme.Brass.Line
					end),
				}),
			},
		})
	end

	local function mark(index: number): Instance
		local info = scope:Computed(function(use): TargetHud.Mark?
			local d = use(def)
			if not d then
				return nil
			end
			return TargetHud.phaseMarks(d.phases, use(share))[index]
		end)
		return scope:New("Frame")({
			Name = `Phase{index}`,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local m = use(info)
				local b = use(layout).bar
				return UDim2.fromOffset(b.x + b.w * (if m then m.at else 0), b.y + 8) -- clear of the name over it
			end),
			Size = UDim2.fromOffset(MARK, MARK),
			Rotation = 45,
			Visible = scope:Computed(function(use): boolean
				return use(info) ~= nil
			end),
			BackgroundColor3 = scope:Computed(function(use): Color3
				local m = use(info)
				return if m and m.next then Theme.Brass.Bright else Theme.Iron.Sunken
			end),
			ZIndex = 5,
			[Children] = scope:New("UIStroke")({
				Thickness = 1,
				Color = scope:Computed(function(use): Color3
					local m = use(info)
					return if m and m.next then Theme.Brass.Dark else Theme.Brass.Line
				end),
			}),
		})
	end

	local hovering = scope:Value(false)
	local clockShown = scope:Computed(function(use): boolean
		return use(clock).mode ~= "none"
	end)
	local clockLevel = scope:Computed(function(use): string
		local c = use(clock)
		if c.mode == "enrage" then
			return TargetHud.warn(c.seconds)
		end
		return if c.mode == "none" then "none" else "danger"
	end)

	local function rivet(x: number, fromRight: boolean): Instance
		return scope:New("Frame")({
			Name = "Rivet",
			AnchorPoint = Vector2.new(if fromRight then 1 else 0, 1),
			Position = UDim2.new(if fromRight then 1 else 0, if fromRight then -x else x, 1, -5),
			Size = UDim2.fromOffset(4, 4),
			BackgroundColor3 = Theme.Brass.Line,
			ZIndex = 2,
			[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
		})
	end

	local fullParts = scope:New("Frame")({
		Name = "Full",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = full,
		[Children] = {
			-- the plate behind the rows (the medallions sit on its ends)
			scope:New("Frame")({
				Name = "Plate",
				Position = at("plate"),
				-- UI review 2: no empty row under the bar while nothing is cast
				Size = scope:Computed(function(use): UDim2
					local b = use(layout).plate
					return UDim2.fromOffset(b.w, if use(cast) then b.h else math.min(b.h, TargetHud.BOSS_PLATE_IDLE))
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				ZIndex = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Normal,
						Color = scope:Computed(function(use): Color3
							return if use(enraged) then Theme.Iron.Danger else Theme.Brass.Line
						end),
					}),
					-- the lit top edge of the iron
					scope:New("Frame")({
						Name = "Edge",
						Position = UDim2.fromOffset(6, 1),
						Size = UDim2.new(1, -12, 0, 1),
						BorderSizePixel = 0,
						BackgroundColor3 = Theme.Brass.Light,
						BackgroundTransparency = 0.45,
						ZIndex = 2,
					}),
					rivet(TargetHud.BOSS_MEDAL / 2 + 6, false),
					rivet(TargetHud.BOSS_CLOCK / 2 + 6, true),
				},
			}),
			scope:New("TextLabel")({
				Name = "Title",
				Position = at("name"),
				Size = scope:Computed(function(use): UDim2
					local b = use(layout).name
					return UDim2.fromOffset(math.max(0, b.w - use(tagsW) - 8), b.h)
				end),
				BackgroundTransparency = 1,
				Text = name,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(enraged) then Theme.Iron.Danger else Theme.Plate.Boss
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 3,
			}),
			-- the tags and the phase, right-aligned on the name row
			scope:New("Frame")({
				Name = "Tags",
				Position = at("name"),
				Size = sized("name"),
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, TAG_GAP),
					}),
					tagLabel(1),
					tagLabel(2),
					tagLabel(3),
					scope:New("TextLabel")({
						Name = "Phase",
						LayoutOrder = 20,
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(use(phaseW), TAG_H)
						end),
						BackgroundTransparency = 1,
						Text = phaseText,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = tiny,
						TextColor3 = Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Right,
						ZIndex = 3,
					}),
				},
			}),
			Bar(scope, {
				Name = "Health",
				Position = at("bar"),
				Size = sized("bar"),
				Value = hp,
				Max = maxHp,
				Color = scope:Computed(function(use): Color3
					return if use(shielded) then Theme.Resource.Shield else Theme.Resource.Hp
				end),
				ShowNumbers = false,
				Ghost = true,
			}),
			scope:New("TextLabel")({
				Name = "Numbers",
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).bar
					return UDim2.fromOffset(b.x + 6, b.y)
				end),
				Size = sized("bar", -60),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{Format.number(math.floor(use(hp)))} / {Format.number(math.floor(use(maxHp)))}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = tiny,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.3,
				TextXAlignment = Enum.TextXAlignment.Left,
				ZIndex = 4,
			}),
			scope:New("TextLabel")({
				Name = "Percent",
				AnchorPoint = Vector2.new(1, 0),
				Position = scope:Computed(function(use): UDim2
					local b = use(layout).bar
					return UDim2.fromOffset(b.x + b.w - 6, b.y)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(60, use(layout).bar.h)
				end),
				BackgroundTransparency = 1,
				Text = percent,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = tiny,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.3,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 4,
			}),
			mark(1),
			mark(2),
			mark(3),
			CastLine(scope, {
				Name = "Cast",
				Cast = cast,
				Position = at("cast"),
				Size = sized("cast"),
				ZIndex = 3,
			}),
			Medallion(scope, {
				Name = "Portrait",
				Position = at("medal"),
				Size = scope:Computed(function(use): number
					return use(layout).medal.w
				end),
				Ring = ring,
				Key = portraitKey,
				Glyph = initial,
				Glow = scope:Computed(function(use): Color3?
					return if use(enraged) then Theme.Iron.Danger else nil
				end),
				ZIndex = 4,
			}),
			-- the enrage clock
			scope:New("Frame")({
				Name = "Clock",
				Position = at("clock"),
				Size = scope:Computed(function(use): UDim2
					local b = use(layout).clock
					return UDim2.fromOffset(b.w, b.h)
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				Visible = clockShown,
				ZIndex = 4,
				[Fusion.OnEvent("MouseEnter")] = function()
					hovering:set(true)
				end,
				[Fusion.OnEvent("MouseLeave")] = function()
					hovering:set(false)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thick,
						Color = scope:Computed(function(use): Color3
							local level = use(clockLevel)
							return if level == "none" then Theme.Brass.Line else warnColor(level)
						end),
					}),
					scope:New("TextLabel")({
						Name = "Big",
						Position = UDim2.new(0, 2, 0.5, -15),
						Size = UDim2.new(1, -4, 0, 20),
						BackgroundTransparency = 1,
						Text = clockBig,
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return warnColor(use(clockLevel))
						end),
						ZIndex = 5,
					}),
					scope:New("TextLabel")({
						Name = "Small",
						Position = UDim2.new(0, 2, 0.5, 3),
						Size = UDim2.new(1, -4, 0, 16),
						BackgroundTransparency = 1,
						Text = clockSmall,
						FontFace = Theme.Fonts.BodyBold,
						-- as large as the ring's inner width lets it
						TextSize = scope:Computed(function(use): number
							local size = use(tiny)
							local room = use(layout).clock.w - 6
							return TextMeasure.fitSize(use, use(clockSmall), Theme.Fonts.BodyBold, size, 11, room)
						end),
						TextColor3 = Theme.Iron.Text,
						ZIndex = 5,
					}),
				},
			}),
			-- the hard limit: on the clock's hover or in its last minutes
			scope:New("TextLabel")({
				Name = "Limit",
				Position = at("limit"),
				Size = sized("limit"),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(hovering) or use(limitLeft) <= TargetHud.WARN or not use(clockShown)
				end),
				Text = scope:Computed(function(use): string
					return Text.get(use, "hud.boss.limit", { time = Time.format(use(limitLeft)) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = scope:Computed(function(use): Color3
					return warnColor(TargetHud.warn(use(limitLeft)))
				end),
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.2,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 5,
			}),
		},
	})

	-- a phone (UI review 2, round 4): the PC bar's parts on one plate: the round portrait on its left end, the name in the
	-- boss's colour over the health with the phase diamonds, the clock its right end
	local animated = scope:Tween(share, TweenInfo.new(0.25))
	local stripLeft = scope:Computed(function(use): number
		local size: UDim2 = use(props.Size)
		return size.Y.Offset + 6
	end)
	local function stripMark(index: number): Instance
		local info = scope:Computed(function(use): TargetHud.Mark?
			local d = use(def)
			return if d then TargetHud.phaseMarks(d.phases, use(share))[index] else nil
		end)
		return scope:New("Frame")({
			Name = `Phase{index}`,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local m = use(info)
				return UDim2.fromScale(if m then m.at else 0, 0.5)
			end),
			Size = UDim2.fromOffset(STRIP_MARK, STRIP_MARK),
			Rotation = 45,
			BorderSizePixel = 0,
			Visible = scope:Computed(function(use): boolean
				return use(info) ~= nil
			end),
			BackgroundColor3 = scope:Computed(function(use): Color3
				local m = use(info)
				return if m and m.next then Theme.Brass.Bright else Theme.Iron.Sunken
			end),
			ZIndex = 4,
			[Children] = scope:New("UIStroke")({
				Thickness = 1,
				Color = scope:Computed(function(use): Color3
					local m = use(info)
					return if m and m.next then Theme.Brass.Dark else Theme.Brass.Line
				end),
			}),
		})
	end
	-- "2/3" beside the share, where the strip has the room (the diamonds say it too)
	local phaseShort = scope:Computed(function(use): string
		local b = use(boss)
		local d = use(def)
		local size: UDim2 = use(props.Size)
		return if d and type(b) == "table" and size.X.Offset >= STRIP_WIDE then `{b.phase or 1}/{#d.phases + 1}` else ""
	end)
	local nameRoom = scope:Computed(function(use): number
		local size: UDim2 = use(props.Size)
		local phaseRoom = if use(phaseShort) ~= "" then STRIP_PHASE else 0
		return size.X.Offset - use(stripLeft) - STRIP_CLOCK - STRIP_SHARE - phaseRoom - 14
	end)
	-- a name too long for the row loses its epithet ("Morvane, Queen of the Crypts" -> "Morvane")
	local stripName = scope:Computed(function(use): string
		local whole = use(name)
		if TextMeasure.width(use, whole, Theme.Fonts.Display, Theme.TextSize.Tiny) <= use(nameRoom) then
			return whole
		end
		return string.match(whole, "^([^,]+),") or whole
	end)
	local function rowText(props2: { [string]: any }): Instance
		local label: { [any]: any } = {
			BackgroundTransparency = 1,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Tiny,
			TextColor3 = Theme.Iron.Text,
			ZIndex = 3,
		}
		for key, value in props2 do
			label[key] = value
		end
		return scope:New("TextLabel")(label)
	end
	local strip = scope:New("Frame")({
		Name = "Strip",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = compact,
		[Children] = {
			scope:New("Frame")({
				Name = "Plate",
				-- under the portrait's middle, so it sits on the plate's end
				Position = scope:Computed(function(use): UDim2
					local size: UDim2 = use(props.Size)
					return UDim2.fromOffset(size.Y.Offset / 2, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					local size: UDim2 = use(props.Size)
					return UDim2.new(1, -size.Y.Offset / 2, 1, 0)
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Normal,
						Color = scope:Computed(function(use): Color3
							return if use(enraged) then Theme.Iron.Danger else Theme.Brass.Line
						end),
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Rows",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(stripLeft), 0)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(stripLeft) + STRIP_CLOCK + 6), 1, 0)
				end),
				BackgroundTransparency = 1,
				ZIndex = 2,
				[Children] = {
					rowText({
						Name = "Title",
						Position = UDim2.fromOffset(0, 2),
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(math.max(0, use(nameRoom)), STRIP_ROW)
						end),
						Text = stripName,
						FontFace = Theme.Fonts.Display,
						TextSize = scope:Computed(function(use): number
							return TextMeasure.fitSize(
								use,
								use(stripName),
								Theme.Fonts.Display,
								Theme.TextSize.Small,
								Theme.TextSize.Tiny,
								use(nameRoom)
							)
						end),
						TextColor3 = scope:Computed(function(use): Color3
							return if use(enraged) then Theme.Iron.Danger else Theme.Plate.Boss
						end),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					rowText({
						Name = "Phase",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -STRIP_SHARE, 0, 2),
						Size = UDim2.fromOffset(STRIP_PHASE, STRIP_ROW),
						Text = phaseShort,
						TextColor3 = Theme.Iron.Heading,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					rowText({
						Name = "Percent",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, 0, 0, 2),
						Size = UDim2.fromOffset(STRIP_SHARE, STRIP_ROW),
						Text = percent,
						TextSize = Theme.TextSize.Caption,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					scope:New("Frame")({
						Name = "Health",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.new(0, 0, 1, -4),
						Size = UDim2.new(1, 0, 0, STRIP_BAR),
						BackgroundColor3 = Theme.Resource.Track,
						ZIndex = 3,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }) :: any,
							scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
							scope:New("Frame")({
								Name = "Fill",
								Size = scope:Computed(function(use): UDim2
									return UDim2.fromScale(use(animated), 1)
								end),
								BackgroundColor3 = scope:Computed(function(use): Color3
									return if use(shielded) then Theme.Resource.Shield else Theme.Resource.Hp
								end),
								ZIndex = 3,
								[Children] = {
									scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
									scope:New("UIGradient")({
										Rotation = 90,
										Color = ColorSequence.new(
											Theme.Plain,
											Theme.mix(Theme.Plain, Theme.Shade, 0.3)
										),
									}),
								},
							}),
							stripMark(1),
							stripMark(2),
							stripMark(3),
						},
					}),
					CastLine(scope, {
						Name = "Cast",
						Cast = cast,
						Position = UDim2.fromOffset(0, 2),
						Size = UDim2.new(1, 0, 1, -4),
						ZIndex = 5,
					}),
				},
			}),
			Medallion(scope, {
				Name = "Portrait",
				Size = scope:Computed(function(use): number
					local size: UDim2 = use(props.Size)
					return size.Y.Offset
				end),
				Ring = ring,
				Thickness = Theme.Stroke.Normal,
				Key = portraitKey,
				Glyph = initial,
				ZIndex = 4,
			}),
			-- the clock: the plate's right end, behind a thin line
			scope:New("Frame")({
				Name = "Clock",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, STRIP_CLOCK, 1, 0),
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = {
					scope:New("Frame")({
						Name = "Line",
						Position = UDim2.fromOffset(0, 6),
						Size = UDim2.new(0, 1, 1, -12),
						BackgroundColor3 = Theme.Brass.Line,
						BorderSizePixel = 0,
						ZIndex = 3,
					}),
					rowText({
						Name = "Big",
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(1, if use(clockSmall) ~= "" then 3 else 10)
						end),
						Size = UDim2.new(1, -1, 0, 20),
						Text = clockBig,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return warnColor(use(clockLevel))
						end),
					}),
					rowText({
						Name = "Small",
						Position = UDim2.fromOffset(1, 21),
						Size = UDim2.new(1, -1, 0, 15),
						Text = clockSmall,
						TextSize = scope:Computed(function(use): number
							return TextMeasure.fitSize(
								use,
								use(clockSmall),
								Theme.Fonts.BodyBold,
								Theme.TextSize.Tiny,
								11,
								STRIP_CLOCK - 6
							)
						end),
					}),
				},
			}),
		},
	})

	return scope:New("Frame")({
		Name = "BossBar",
		Position = props.Position,
		Size = props.Size,
		BackgroundTransparency = 1,
		Visible = shown,
		[Children] = { fullParts, strip },
	})
end

return BossBar
