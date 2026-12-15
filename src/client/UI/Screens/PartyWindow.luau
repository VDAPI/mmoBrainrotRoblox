--!strict
-- Party window (P): members with class, level, HP/mana, leader crown; invite by name; leave; the leader can
-- kick and promote; party chat toggle; the loot rules (DESIGN §17). S134f: a second tab with the party finder board
-- (UI/Screens/PartyFinder) and "Recent fights" (the fight log window).
-- 2026-10-21 (owner: too many descriptions): the loot rules are no longer a block of text under the list; they sit
-- behind the "i" of the bonus lines (Components/InfoTip), the bonus lines are short, "not in a party" is one line.
-- Owner 2026-11-10 ("bardzo dużo napisów, niektóre rzeczy zasłaniają inne"; UI plan E, Logic/WorldLayout.party): the
-- bonus is one line (the pool, the variety while it pays) with the variety rule, Fortune and the loot rules behind its
-- (i); the tabs, the invite row and the rows come from WorldLayout. A phone puts the invite, the chat and "Leave" into
-- one row on top and its rows are 48 tall, so at least three members show.
-- UI package C (same owner note): the tabs and "Recent fights" are Theme.Size.TabHeight (44) high, a whole touch target
-- (they were 40); the member rows are ListRow's heights, RowHeight on a phone (the bars moved up to fit) and
-- RowHeightTall on PC.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Device = require(script.Parent.Parent.Device)
local FightLogWindow = require(script.Parent.FightLogWindow)
local FinderNav = require(script.Parent.Parent.FinderNav)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GroupLuck = require(script.Parent.Parent.GroupLuck)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PartyBonus = require(ReplicatedStorage.Shared.Logic.PartyBonus)
local PartyLoot = require(ReplicatedStorage.Shared.Logic.PartyLoot)
local PartyView = require(ReplicatedStorage.Shared.Logic.PartyView)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local PartyFinder = require(script.Parent.PartyFinder)
local PathBadge = require(script.Parent.Parent.Components.PathBadge)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Progression = require(ReplicatedStorage.Shared.Data.Progression)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local invoke = NetCall.invoke

-- Points the chat input at the party channel (or back to the general one).
local function setChat(party: boolean): boolean
	local config = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	if not config then
		return false
	end
	if party then
		-- 2026-12-15: only the party channel this player is in (every party has one; the first one found could be
		-- another party's)
		local me = Players.LocalPlayer.UserId
		for _, channel in TextChatService:GetDescendants() do
			if channel:IsA("TextChannel") and channel:GetAttribute("VaelthornChannel") == "party" then
				for _, source in channel:GetChildren() do
					if source:IsA("TextSource") and source.UserId == me then
						config.TargetTextChannel = channel
						return true
					end
				end
			end
		end
		return false
	end
	local channels = TextChatService:FindFirstChild("TextChannels")
	local general = channels and channels:FindFirstChild("RBXGeneral")
	if general and general:IsA("TextChannel") then
		config.TargetTextChannel = general
	end
	return true
end

-- S134f: what the party controller passes (the fight log's list for its tab, the guide to a finder listing).
-- audyt-spolecznosc 2026-12-15: GoTo guides along the road to a member (P7, no teleport), ShowModal asks before
-- "Kick" and "Hand over the lead" (P8).
export type Options = {
	FightLog: FightLogWindow.Props?,
	Guide: ((place: any, labelKey: string) -> ())?,
	-- audit lochy-R01 P3: open on the finder tab with this target picked ("Find a party" at a boss gate)
	Preset: { kind: string, id: string }?,
	GoTo: ((member: any) -> ())?,
	ShowModal: ((spec: Modal.Spec) -> ())?,
}

local NEARBY_MAX = 5 -- P7: players nearby offered with "+"

-- P6: the class auras behind the bonus line's (i), from Data/Paths.CLASS_AURAS.
local function auraLine(use: Fusion.Use): string
	local a = PathData.CLASS_AURAS
	return Text.get(use, "party.auras", {
		radius = a.Warrior.radius,
		hp = a.Warrior.stats.maxHp,
		guard = a.Cleric.stats.value,
		atk = a.Mage.stats.magAtk,
		crit = a.Hunter.stats.critChance,
	})
end

local function PartyWindow(scope: Scope, options: Options): Fusion.Child
	local party = State.Value({ "party" })
	local myId = game:GetService("Players").LocalPlayer.UserId
	local inviteName = scope:Value("")
	local partyChat = scope:Value(false)
	-- Logic/WorldLayout.party: the tabs (S134f), the invite row, the rows, the bonus line and the footer of this device
	local layout = scope:Computed(function(use): WorldLayout.Party
		local device: WorldLayout.Device = WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact))
		return WorldLayout.party(WorldLayout.CHROME, device)
	end)
	local function sized(build: (l: WorldLayout.Party) -> UDim2): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			return build(use(layout))
		end)
	end

	local amLeader = scope:Computed(function(use): boolean
		local p = use(party)
		return type(p) ~= "table" or p.leader == myId
	end)

	-- audyt-spolecznosc 2026-12-15 (druzyna P4): the local character's place for "here and now" (Logic/PartyView)
	local myMap = State.Value({ "character", "location", "map" })
	local function myPlace(use: Fusion.Use): PartyView.Place
		local model = Players.LocalPlayer.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		return {
			map = use(myMap),
			x = if root then root.Position.X else nil,
			z = if root then root.Position.Z else nil,
		}
	end
	-- a second's clock for the countdown of a kept place (P5) and the players nearby (P7)
	local clock = scope:Value(0)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(2)
			clock:set(Fusion.peek(clock) + 1)
		end
	end)

	-- P8: a modal before "Kick" and "Hand over the lead" (a 48-px row is easy to mistap)
	local function confirm(titleKey: string, name: string, remote: string, userId: number, danger: boolean)
		local show = options.ShowModal
		if not show then
			task.spawn(invoke, remote, userId)
			return
		end
		show({
			Title = Text.now(titleKey, { name = name }),
			ConfirmText = Text.now(if danger then "party.kick" else "party.promote"),
			CancelText = Text.now("common.cancel"),
			Variant = if danger then "danger" else "primary",
			OnConfirm = function(): (boolean, string?)
				local ok, err = Net.Invoke(remote, userId)
				if ok then
					return true, nil
				end
				return false, Text.now(err or "error.internal")
			end,
		})
	end

	local function statusLine(use: Fusion.Use, member: any, status: string): (string, Color3)
		if status == "dead" then
			return `☠ {Text.get(use, "party.status.dead")}`, Theme.Paper.Danger
		elseif status == "away" then
			use(clock)
			local left = PartyView.awayLeft(member.back, Workspace:GetServerTimeNow())
			return Text.get(use, "party.status.away", { time = string.format("%d:%02d", left // 60, left % 60) }),
				Theme.Paper.TextMuted
		elseif status == "near" or status == "outOfHeal" then
			return `✓ {Text.get(use, "party.status.near")}`, Theme.Paper.Success
		end
		local map = Maps.get(member.map or "")
		local mine = use(myMap)
		if map and map.id ~= mine then
			return Text.get(use, map.nameKey), Theme.Paper.Warning
		end
		return Text.get(use, "party.far"), Theme.Paper.Warning
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local p = use(party)
		local l = use(layout)
		local avatar = l.avatar
		local inset = (l.row - avatar) / 2
		local left = avatar + inset + 14
		local compact = l.row < 64
		-- review 2026-11-11 ("Lider" and "Wyrzuć" 40 high in a phone's 48-px row): touch targets on touch
		local touch = use(Device.Touch) == true
		local action = if touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
		local list = {}
		if type(p) ~= "table" then
			table.insert(
				list,
				InfoLine.new(s, {
					Size = UDim2.new(1, 0, 0, 60),
					Center = true,
					Text = Text.get(use, "party.none.short"),
					-- P8: no "right-click" on a touch screen
					Info = Text.get(use, if touch then "party.none.touch" else "party.none"),
					TextSize = Theme.TextSize.Body,
					Color = Theme.Paper.TextMuted,
				})
			)
			return list
		end
		local place = myPlace(use)
		local leader = use(amLeader)
		local entries: { { member: any, away: boolean } } = {}
		for _, member in p.members do
			table.insert(entries, { member = member, away = false })
		end
		for _, member in (if type(p.away) == "table" then p.away else {}) :: { any } do
			table.insert(entries, { member = member, away = true })
		end
		for i, entry in entries do
			local member = entry.member
			local mine = member.id == myId
			local class = Classes.get(member.class)
			local isLeader = member.id == p.leader
			local status = PartyView.status(place, member, entry.away) :: PartyView.Status
			local line, lineColor = statusLine(use, member, status)
			-- the buttons from the right: Kick, Hand over the lead (leader), Go (P7, another online member)
			local buttons: { Instance } = {}
			local right = 6
			local function add(width: number, props: { [string]: any })
				props.AnchorPoint = Vector2.new(1, 0.5)
				props.Position = UDim2.new(1, -right, 0.5, 0)
				props.Size = UDim2.fromOffset(width, action)
				props.TextSize = Theme.TextSize.Small
				table.insert(buttons, Button(s, props :: any))
				right += width + 6
			end
			if leader and not mine then
				add(80, {
					Variant = "danger",
					Text = Text.T(s, "party.kick"),
					OnClick = function()
						confirm("party.kickAsk", member.name, "PartyKick", member.id, true)
					end,
				})
				if not entry.away then
					add(116, {
						Text = Text.T(s, "party.promote"),
						OnClick = function()
							confirm("party.promoteAsk", member.name, "PartyPromote", member.id, false)
						end,
					})
				end
			end
			if not mine and not entry.away and options.GoTo then
				add(if status == "far" then 84 else 48, {
					Text = if status == "far" then Text.T(s, "party.goTo") else "→",
					OnClick = function()
						local goTo = options.GoTo
						if goTo then
							goTo(member)
						end
					end,
				})
			end
			local dim = status == "far" or status == "away"
			table.insert(
				list,
				s:New("Frame")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, l.row),
					BackgroundColor3 = Theme.Paper.Raised,
					BackgroundTransparency = if entry.away then 0.6 else 0.35,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(inset, inset),
							Size = UDim2.fromOffset(avatar, avatar),
							BackgroundColor3 = Theme.Paper.Surface,
							-- S119: class emblem once loaded (glyph otherwise).
							Text = s:Computed(function(use2): string
								if class and UiArtState.ready(use2, UiArt.classEmblem(class.id)) then
									return ""
								end
								return if class then class.icon else "?"
							end),
							TextScaled = true,
							TextColor3 = Theme.Paper.Heading,
							FontFace = Theme.Fonts.BodyBold,
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								ArtIcon.Image(s, {
									Key = if class then UiArt.classEmblem(class.id) else nil,
									Size = UDim2.fromScale(0.9, 0.9),
									Position = UDim2.fromScale(0.5, 0.5),
									AnchorPoint = Vector2.new(0.5, 0.5),
									Transparency = if dim then 0.5 else 0,
								}),
							},
						}),
						PathBadge.new(s, use, member.path, 18, UDim2.fromOffset(avatar - 8, avatar - 8)) :: any,
						s:New("TextLabel")({
							Position = UDim2.fromOffset(left, if compact then 3 else 8),
							Size = UDim2.new(1, -(left + right), 0, if compact then 22 else 24),
							BackgroundTransparency = 1,
							Text = `{if isLeader then "👑 " else ""}{member.name}  ·  {Text.get(use, "hud.level", {
								level = member.level,
							})}`,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = if isLeader then Theme.Paper.Heading else Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						-- P4: where the member is now (nearby, the map, far, dead, offline)
						s:New("TextLabel")({
							Position = UDim2.fromOffset(left, if compact then 25 else 34),
							Size = UDim2.new(1, -(left + right), 0, 20),
							BackgroundTransparency = 1,
							Text = if mine then "" else line,
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = lineColor,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						buttons :: any,
					},
				})
			)
		end
		return list
	end)

	-- P7: up to NEARBY_MAX players nearby who are not in the party, with "+" (invite) for a leader or a lone player
	local nearbyRows = scope:Computed(function(use, s: Scope): { Instance }
		use(clock)
		local p = use(party)
		if type(p) == "table" then
			local count = #p.members + (if type(p.away) == "table" then #p.away else 0)
			if not use(amLeader) or count >= 5 then
				return {}
			end
		end
		local taken: { [number]: boolean } = {}
		if type(p) == "table" then
			for _, member in p.members do
				taken[member.id] = true
			end
		end
		local model = Players.LocalPlayer.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not root then
			return {}
		end
		type Near = { player: Player, distance: number, name: string, level: number? }
		local found: { Near } = {}
		for _, other in Players:GetPlayers() do
			local otherModel = other.Character
			local otherRoot = otherModel and otherModel:FindFirstChild("HumanoidRootPart") :: BasePart?
			if other ~= Players.LocalPlayer and not taken[other.UserId] and otherModel and otherRoot then
				local distance = (otherRoot.Position - root.Position).Magnitude
				if distance <= PartyView.RANGE then
					local name = otherModel:GetAttribute("CharName")
					local level = otherModel:GetAttribute("Level")
					table.insert(found, {
						player = other,
						distance = distance,
						name = if type(name) == "string" then name else other.DisplayName,
						level = if type(level) == "number" then level else nil,
					})
				end
			end
		end
		if #found == 0 then
			return {}
		end
		table.sort(found, function(a, b)
			return a.distance < b.distance
		end)
		local height = if use(Device.Touch) == true then Theme.Size.MinTouch else 36
		local out: { Instance } = {
			s:New("TextLabel")({
				LayoutOrder = 100,
				Size = UDim2.new(1, 0, 0, 24),
				BackgroundTransparency = 1,
				Text = Text.get(use, "party.nearby"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		}
		for i = 1, math.min(NEARBY_MAX, #found) do
			local near = found[i]
			table.insert(
				out,
				s:New("Frame")({
					LayoutOrder = 100 + i,
					Size = UDim2.new(1, 0, 0, height),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("TextLabel")({
							Position = UDim2.fromOffset(8, 0),
							Size = UDim2.new(1, -(height + 16), 1, 0),
							BackgroundTransparency = 1,
							Text = if near.level
								then `{near.name}  ·  {Text.get(use, "hud.level", { level = near.level })}`
								else near.name,
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						Button(s, {
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(1, -6, 0.5, 0),
							Size = UDim2.fromOffset(height, height),
							Variant = "primary",
							Text = "+",
							OnClick = function()
								task.spawn(function()
									if invoke("PartyInviteUser", near.player.UserId) then
										Toast.push(Text.now("party.inviteSent", { name = near.name }), "success")
									end
								end)
							end,
						}),
					},
				})
			)
		end
		return out
	end)

	-- S60: the class variety bonus of the party (potential: the kill counts members within range) and Fortune.
	-- S134b: above it the monster EXP/gold pool. P4 (audyt-spolecznosc): the pool counts the members sharing a kill
	-- now (Logic/PartyView.nearCount), "3 of 5 nearby", so a lower EXP has a reason on screen.
	local bonusLines = scope:Computed(function(use): { string }
		local p = use(party)
		if type(p) ~= "table" then
			return {}
		end
		local classes: { string } = {}
		for _, member in p.members do
			table.insert(classes, if type(member.class) == "string" then member.class else "")
		end
		local near, total =
			PartyView.nearCount(myPlace(use), myId, p.members, if type(p.away) == "table" then #p.away else 0)
		local poolLine = Text.get(use, "party.poolNow", {
			pool = math.floor(PartyLoot.poolMul(math.max(1, near)) * 100 + 0.5),
			near = near,
			total = total,
		})
		local fullLine = if #classes > 1
			then Text.get(use, "party.pool", {
				pool = math.floor(PartyLoot.poolMul(#classes) * 100 + 0.5),
				n = #classes,
				each = math.floor(PartyLoot.poolMul(#classes) * 100 / #classes + 0.5),
			})
			else Text.get(use, "party.poolNone", { per = Progression.partyPoolPerMember })
		local pct = PartyBonus.variety(classes)
		local line = if pct > 0
			then Text.get(use, "party.variety", { pct = pct })
			else Text.get(
				use,
				"party.varietyNone",
				{ per = Progression.varietyPerClass, max = Progression.varietyMax }
			)
		local luckLine = GroupLuck.line(use, GroupLuck.use(use))
		-- the one line: the pool now, and the variety while it pays; the full lines go behind the (i)
		local short = if pct > 0 then `{poolLine}  ·  {line}` else poolLine
		local out = { short, fullLine, line, auraLine(use) }
		if luckLine then
			table.insert(out, luckLine)
		end
		return out
	end)
	local bonusText = scope:Computed(function(use): string
		return use(bonusLines)[1] or ""
	end)
	local bonusInfo = scope:Computed(function(use): string
		local lines = table.clone(use(bonusLines))
		table.remove(lines, 1)
		table.insert(lines, "")
		table.insert(lines, Text.get(use, "party.rules", { gap = Progression.partyCarryGap }))
		return table.concat(lines, "\n")
	end)
	local inParty = scope:Computed(function(use): boolean
		return type(use(party)) == "table"
	end)
	local function chatButton(s: Scope, size: Fusion.UsedAs<UDim2>, position: Fusion.UsedAs<UDim2>?): Instance
		return Button(s, {
			Size = size,
			Position = position,
			TextSize = Theme.TextSize.Small,
			Text = s:Computed(function(use): string
				-- P1: the party chat ends with the party (PartyController points the chat back at the general channel)
				return Text.get(use, if use(partyChat) and use(inParty) then "party.chatParty" else "party.chatGeneral")
			end),
			OnClick = function()
				local want = not (Fusion.peek(partyChat) and Fusion.peek(inParty))
				if setChat(want) then
					partyChat:set(want)
				end
			end,
		})
	end
	local function leaveButton(s: Scope, size: Fusion.UsedAs<UDim2>): Instance
		return Button(s, {
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.fromScale(1, 0),
			Size = size,
			Variant = "danger",
			TextSize = Theme.TextSize.Small,
			Text = Text.T(s, "party.leave"),
			OnClick = function()
				setChat(false)
				partyChat:set(false)
				task.spawn(invoke, "PartyLeave")
			end,
		})
	end
	-- a phone: the chat and "Leave" at the invite row's right (in a party)
	local PHONE_CHAT, PHONE_LEAVE = 150, 130
	local phoneButtons = scope:Computed(function(use, s: Scope): { Instance }
		if use(layout).footer > 0 or not use(inParty) then
			return {}
		end
		return {
			chatButton(
				s,
				UDim2.fromOffset(PHONE_CHAT, Theme.Size.MinTouch),
				UDim2.new(1, -(PHONE_LEAVE + PHONE_CHAT + 8), 0, 0)
			),
			leaveButton(s, UDim2.fromOffset(PHONE_LEAVE, Theme.Size.MinTouch)),
		}
	end)
	-- the invite field and its button: narrower on a phone in a party (the chat and "Leave" beside them)
	local inviteRight = scope:Computed(function(use): number
		return if use(layout).footer == 0 and use(inParty) then PHONE_LEAVE + PHONE_CHAT + 16 else 0
	end)

	local content = {
		scope:New("Frame")({
			Name = "Invite",
			Size = sized(function(l)
				return UDim2.new(1, 0, 0, l.invite)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				TextInput(scope, {
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, -(170 + use(inviteRight)), 0, 44)
					end),
					Text = inviteName,
					Placeholder = Text.T(scope, "party.invitePlaceholder"),
				}),
				phoneButtons :: any,
				Button(scope, {
					AnchorPoint = Vector2.new(1, 0),
					Position = scope:Computed(function(use): UDim2
						return UDim2.new(1, -use(inviteRight), 0, 0)
					end),
					Size = UDim2.fromOffset(160, 44),
					Variant = "primary",
					Text = Text.T(scope, "party.invite"),
					OnClick = function()
						local name = Fusion.peek(inviteName)
						if name == "" then
							return
						end
						task.spawn(function()
							if invoke("PartyInvite", name) then
								Toast.push(Text.now("party.inviteSent", { name = name }), "success")
								inviteName:set("")
							end
						end)
					end,
				}),
			},
		}),
		scope:New("ScrollingFrame")({
			Position = sized(function(l)
				return UDim2.fromOffset(0, l.invite)
			end),
			Size = sized(function(l)
				return UDim2.new(1, 0, 1, -(l.invite + l.bonus + l.footer))
			end),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = scope:Computed(function(use): UDim
						return UDim.new(0, use(layout).list.gap)
					end),
				}),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 8),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				rows :: any,
				nearbyRows :: any,
			},
		}),
		-- the bonus line (the pool, the variety while it pays) with the rest and the loot rules behind the "i"
		scope:New("Frame")({
			Name = "Bonus",
			AnchorPoint = Vector2.new(0, 1),
			Position = sized(function(l)
				return UDim2.new(0, 0, 1, -l.footer)
			end),
			Size = sized(function(l)
				return UDim2.new(1, 0, 0, l.bonus)
			end),
			BackgroundTransparency = 1,
			Visible = inParty,
			[Children] = {
				scope:New("TextLabel")({
					Size = UDim2.new(1, -36, 0, 22),
					Position = UDim2.fromOffset(0, 4),
					BackgroundTransparency = 1,
					Text = bonusText,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Top,
				}),
				InfoTip.new(scope, {
					Name = "Rules",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -6, 0, 2),
					Text = bonusInfo,
				}),
			},
		}),
		-- PC and a tablet: the chat and "Leave" pinned at the bottom
		scope:New("Frame")({
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.new(1, 0, 0, 46),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(inParty) and use(layout).footer > 0
			end),
			[Children] = {
				chatButton(scope, UDim2.fromOffset(220, 46)),
				leaveButton(scope, UDim2.fromOffset(180, 46)),
			},
		}),
	}
	-- S134f: the members (as before) and the party finder board ("Looking for a party") in two tabs. Owner 2026-12-09
	-- ("niech będzie to samo okno cały czas, tylko zmienia się nakładka"): "Recent fights" is the third tab of this
	-- window, no longer a window of its own.
	-- audit 2026-12-15 (party finder P1): a player without a party opens on the board, and UI/FinderNav.open (the
	-- dungeon gate, map cards, event panels) switches to it
	local tab = scope:Value(if Fusion.peek(inParty) then "members" else "finder")
	local function followNav()
		if Fusion.peek(FinderNav.Tab) then
			tab:set("finder")
			FinderNav.Tab:set(nil)
		end
	end
	followNav()
	scope:Observer(FinderNav.Tab):onChange(followNav)
	local members = scope:New("Frame")({
		Name = "Members",
		Position = sized(function(l)
			return UDim2.fromOffset(0, l.tabs)
		end),
		Size = sized(function(l)
			return UDim2.new(1, 0, 1, -l.tabs)
		end),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(tab) == "members"
		end),
		[Children] = content :: any,
	})
	local finder = scope:Computed(function(use, s: Scope): { Instance }
		if use(tab) ~= "finder" then
			return {}
		end
		return {
			s:New("Frame")({
				Name = "Finder",
				Position = UDim2.fromOffset(0, use(layout).tabs),
				Size = UDim2.new(1, 0, 1, -use(layout).tabs),
				BackgroundTransparency = 1,
				[Children] = { PartyFinder(s, { Guide = options.Guide, Preset = options.Preset }) },
			}),
		}
	end)
	local log = options.FightLog
	local fights = scope:Computed(function(use, s: Scope): { Instance }
		if use(tab) ~= "fights" or not log then
			return {}
		end
		return {
			s:New("Frame")({
				Name = "Fights",
				Position = UDim2.fromOffset(0, use(layout).tabs),
				Size = UDim2.new(1, 0, 1, -use(layout).tabs),
				BackgroundTransparency = 1,
				[Children] = FightLogWindow(s, log),
			}),
		}
	end)
	local tabs: { Tabs.Tab } = {
		{ id = "members", label = Text.T(scope, "window.party.title") },
		{ id = "finder", label = Text.T(scope, "finder.tab") },
	}
	if log then
		table.insert(tabs, { id = "fights", label = Text.T(scope, "party.tab.fights") })
	end
	return {
		Tabs(scope, {
			Size = UDim2.new(1, 0, 0, Theme.Size.TabHeight),
			Selected = tab,
			Tabs = tabs,
		}),
		members,
		finder :: any,
		fights :: any,
	}
end

return PartyWindow
