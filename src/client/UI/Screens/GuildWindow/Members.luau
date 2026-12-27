--!strict
-- Guild window, "Members" tab. 2026-12-15 (audyt-spolecznosc guild members P1/P3/P4, window P4): one readable row per
-- member (class emblem, name and level, rank in its colour, one status: "Here" / "Other server" / "3 days ago", the
-- mark after Config.GuildRecruit.claimDays) and every action behind a click on the row ("⋯": whisper, party, rank up /
-- down, hand over leadership with a confirmation, kick); contributions and the week's guild EXP stand in that menu's
-- title. On top: "Online 7 / 23 · 30 places", a search box, one sort button (rank / level / last seen) and "+ Invite"
-- (any server, by name). Above the list: the take-over line when the leader is away and this member is the candidate,
-- and for members with the invite right the recruitment line (mode, minimum level, the board ad) and the requests with
-- accept / decline.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Common = require(script.Parent.Common)
local Config = require(ReplicatedStorage.Shared.Config)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- What the window's controller lends the tab (GuildController): the social actions and the action sheet.
export type Actions = {
	Sheet: (title: string, options: { { label: string, variant: string?, run: () -> () } }) -> (),
	Whisper: (userId: number, name: string) -> (),
	InviteParty: (userId: number, name: string, here: boolean) -> (),
	Profile: ((userId: number) -> ())?, -- AUD-postac2 (P6)
}

local RANK_COLORS = Common.RANK_COLORS
local R = Config.GuildRecruit

-- S159g: the rank one step up / down (leader excluded: only through the hand-over).
local UP: { [string]: string } = { member = "veteran", veteran = "officer" }
local DOWN: { [string]: string } = { officer = "veteran", veteran = "member" }
local RANK_ORDER: { [string]: number } = { leader = 4, officer = 3, veteran = 2, member = 1 }
local SORTS = { "rank", "level", "seen" }
local MODES = { "open", "ask", "closed" }

local ROW = 60
local STATUS_W = 170

local function hex(color: Color3): string
	return color:ToHex()
end

local function Members(scope: Scope, showModal: (spec: any) -> (), actions: Actions?): Instance
	local guild = State.Value({ "guild" })
	local search = scope:Value("")
	local sortBy = scope:Value("rank")

	local canInvite = scope:Computed(function(use): boolean
		local g = use(guild)
		return type(g) == "table" and Guild.can(g.myRank, "invite", g)
	end)

	local function confirm(
		titleKey: string,
		messageKey: string,
		args: { [string]: any },
		variant: string,
		fn: () -> (boolean, string?)
	)
		showModal({
			Title = Text.now(titleKey),
			Message = Text.now(messageKey, args),
			ConfirmText = Text.now("common.confirm"),
			CancelText = Text.now("common.cancel"),
			Variant = variant,
			OnConfirm = function()
				return fn()
			end,
		})
	end

	local function inviteDialog()
		showModal({
			Title = Text.now("guild.invite"),
			Message = Text.now("guild.invite.message"),
			ConfirmText = Text.now("guild.invite"),
			CancelText = Text.now("common.cancel"),
			Variant = "primary",
			Input = { Placeholder = Text.now("guild.invitePlaceholder"), MaxLength = 20 },
			OnConfirm = function(name: string): (boolean, string?)
				if name == "" then
					return false, nil
				end
				local ok, err = Common.modalInvoke("GuildInviteName", name)
				if ok then
					Toast.push(Text.now("guild.inviteSent", { name = name }), "success")
				end
				return ok, err
			end,
		})
	end

	local function recruitDialog(g: any)
		local recruit = g.recruit or { mode = "ask", minLevel = 1, ad = "" }
		-- mode first (one sheet), then the minimum level and the ad line in one dialog: "10 Daily dungeons at 20:00"
		local function edit(mode: string)
			showModal({
				Title = Text.now("guild.recruit.title"),
				Message = Text.now("guild.recruit.edit", { max = R.adMax }),
				ConfirmText = Text.now("common.confirm"),
				CancelText = Text.now("common.cancel"),
				Variant = "primary",
				Input = {
					Placeholder = Text.now("guild.recruit.placeholder"),
					MaxLength = R.adMax + 4,
					Initial = `{recruit.minLevel} {recruit.ad}`,
				},
				OnConfirm = function(text: string)
					local level, rest = string.match(text, "^%s*(%d+)%s*(.-)%s*$")
					local minLevel = math.clamp(tonumber(level) or 1, 1, Config.MaxLevel)
					local ad = if level then rest or "" else (string.match(text, "^%s*(.-)%s*$") or "")
					return Common.modalInvoke("GuildSetRecruit", mode, minLevel, ad)
				end,
			})
		end
		if not actions then
			edit(recruit.mode)
			return
		end
		local options = {}
		for _, mode in MODES do
			table.insert(options, {
				label = `{if mode == recruit.mode then "✓ " else ""}{Text.now(`guild.recruit.mode.{mode}`)}`,
				variant = if mode == recruit.mode then "primary" else nil,
				run = function()
					if mode == "closed" then
						task.spawn(Common.invoke, "GuildSetRecruit", mode, recruit.minLevel, recruit.ad)
					else
						edit(mode)
					end
				end,
			})
		end
		actions.Sheet(Text.now("guild.recruit.title"), options)
	end

	-- The menu of a member row (window P4: one "⋯" instead of four buttons).
	local function memberMenu(g: any, member: any)
		if not actions then
			return
		end
		local options = {}
		local here = member.server == "here"
		if member.online then
			table.insert(options, {
				label = Text.now("guild.menu.whisper"),
				run = function()
					actions.Whisper(member.userId, member.name)
				end,
			})
			table.insert(options, {
				label = Text.now("guild.menu.party"),
				run = function()
					actions.InviteParty(member.userId, member.name, here)
				end,
			})
		end
		-- AUD-postac2 (audyt postac-okno P6): the profile, online or the last saved state
		local profile = actions.Profile
		if profile and type(member.userId) == "number" then
			table.insert(options, {
				label = Text.now("social.menu.profile"),
				run = function()
					profile(member.userId)
				end,
			})
		end
		local canRank = Guild.can(g.myRank, "promote", g) and Guild.outranks(g.myRank, member.rank)
		local up, down = UP[member.rank], DOWN[member.rank]
		if canRank and up and Guild.outranks(g.myRank, up) then
			table.insert(options, {
				label = Text.now("guild.menu.promote", { rank = Text.now(`guild.rank.{up}`) }),
				run = function()
					task.spawn(Common.invoke, "GuildSetRank", member.key, up)
				end,
			})
		end
		if canRank and down then
			table.insert(options, {
				label = Text.now("guild.menu.demote", { rank = Text.now(`guild.rank.{down}`) }),
				run = function()
					task.spawn(Common.invoke, "GuildSetRank", member.key, down)
				end,
			})
		end
		if g.myRank == "leader" then
			table.insert(options, {
				label = Text.now("guild.menu.transfer"),
				run = function()
					confirm(
						"guild.transfer.title",
						"guild.transfer.confirm",
						{ name = member.name },
						"primary",
						function()
							return Common.modalInvoke("GuildTransfer", member.key)
						end
					)
				end,
			})
		end
		if member.rank == "leader" and g.canClaim then
			table.insert(options, {
				label = Text.now("guild.claim.button"),
				variant = "primary",
				run = function()
					confirm("guild.claim.title", "guild.claim.confirm", { days = R.claimDays }, "primary", function()
						return Common.modalInvoke("GuildClaim")
					end)
				end,
			})
		end
		if Guild.can(g.myRank, "kick", g) and Guild.outranks(g.myRank, member.rank) then
			table.insert(options, {
				label = Text.now("guild.menu.kick"),
				variant = "danger",
				run = function()
					confirm("guild.kick.title", "guild.kick.confirm", { name = member.name }, "danger", function()
						return Common.modalInvoke("GuildKick", member.key)
					end)
				end,
			})
		end
		local title = Text.now("guild.menu.title", {
			name = member.name,
			gold = Format.number(member.contributed or 0),
			week = Format.number(member.week or 0),
		})
		if #options == 0 then
			Toast.push(title, "info", 4)
			return
		end
		actions.Sheet(title, options)
	end

	local function statusOf(use: Fusion.Use, member: any, now: number): (string, Color3, boolean?)
		if member.server == "here" then
			return `● {Text.get(use, "guild.status.here")}`, Theme.Paper.Success
		elseif member.online then
			return `● {Text.get(use, "guild.status.other")}`, Theme.Paper.Link
		end
		local key, days, away = Guild.seenText(tonumber(member.lastSeen) or 0, now)
		local text = Text.get(use, key, { n = days })
		return text, if away then Theme.Paper.Warning else Theme.Paper.TextMuted, away
	end

	local function memberRow(s: Scope, use: Fusion.Use, g: any, member: any, order: number, now: number): Instance
		local class = Classes.get(member.class)
		local isMe = member.key == g.myKey
		local status, statusColor, away = statusOf(use, member, now)
		return s:New("TextButton")({
			Name = "Member",
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			AutoButtonColor = false,
			Text = "",
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = if member.online then 0.2 else 0.6,
			[OnEvent("Activated")] = function()
				if not isMe then
					memberMenu(g, member)
				end
			end,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(6, 6),
					Size = UDim2.fromOffset(48, 48),
					BackgroundColor3 = Theme.Paper.Surface,
					-- S119: class emblem once loaded (glyph otherwise).
					Text = s:Computed(function(use2): string
						if
							class
							and (
								UiArtState.ready(use2, UiArt.classEmblem(class.id))
								or UiArtState.waiting(use2, UiArt.classEmblem(class.id))
							)
						then
							return ""
						end
						return if class then class.icon else "?"
					end),
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.Heading,
					FontFace = Theme.Fonts.BodyBold,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						ArtIcon.Image(s, {
							Key = if class then UiArt.classEmblem(class.id) else nil,
							Size = UDim2.fromScale(0.9, 0.9),
							Position = UDim2.fromScale(0.5, 0.5),
							AnchorPoint = Vector2.new(0.5, 0.5),
						}),
					},
				}),
				LeadIcon(
					s,
					s:New("TextLabel")({
						Position = UDim2.fromOffset(64, 6),
						Size = UDim2.new(1, -(64 + STATUS_W + 40), 0, 26),
						BackgroundTransparency = 1,
						RichText = true,
						Text = `<b>{member.name}</b>  ·  {Text.get(use, "hud.level", { level = member.level })}{if member.patron
							then `  ·  {Text.get(use, "guild.members.patron")}`
							else ""}`,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Body,
						TextColor3 = if isMe then Theme.Paper.Heading else Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					{ Key = if member.rank == "leader" then UiArt.hudIcon("crown") else nil, Glyph = "★" }
				),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(64, 32),
					Size = UDim2.new(1, -(64 + STATUS_W + 40), 0, 22),
					BackgroundTransparency = 1,
					Text = Text.get(use, `guild.rank.{member.rank}`),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = RANK_COLORS[member.rank] or Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				LeadIcon(
					s,
					s:New("TextLabel")({
						Name = "Status",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -40, 0.5, 0),
						Size = UDim2.fromOffset(STATUS_W, 26),
						BackgroundTransparency = 1,
						Text = status,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = statusColor,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					{ Key = if away then UiArt.hudIcon("st_warn") else nil, Glyph = "!", Color = Theme.Paper.Warning }
				),
				s:New("TextLabel")({
					Name = "More",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -8, 0.5, 0),
					Size = UDim2.fromOffset(28, 28),
					BackgroundTransparency = 1,
					Text = if isMe then "" else "⋯",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.TextMuted,
				}),
			},
		})
	end

	local function requestRow(s: Scope, use: Fusion.Use, request: any, order: number, now: number): Instance
		local class = Classes.get(request.class)
		local key, days = Guild.seenText(tonumber(request.t) or now, now)
		return s:New("Frame")({
			Name = "Request",
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 52),
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = 0.35,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				LeadIcon(
					s,
					s:New("TextLabel")({
						Position = UDim2.fromOffset(10, 4),
						Size = UDim2.new(1, -230, 0, 24),
						BackgroundTransparency = 1,
						RichText = true,
						Text = `<b>{request.name}</b>  ·  {Text.get(use, "hud.level", { level = request.level })}`,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					{
						Key = if class then UiArt.classEmblem(class.id) else nil,
						Glyph = if class then class.icon else "◆",
					}
				),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(10, 28),
					Size = UDim2.new(1, -230, 0, 20),
					BackgroundTransparency = 1,
					Text = Text.get(use, "guild.requests.asked", { when = Text.get(use, key, { n = days }) }),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -64, 0.5, 0),
					Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
					Variant = "primary",
					TextSize = Theme.TextSize.Small,
					Text = Text.T(s, "guild.requests.accept"),
					OnClick = function()
						task.spawn(Common.invoke, "GuildAnswer", request.key, true)
					end,
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -8, 0.5, 0),
					Size = UDim2.fromOffset(48, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Text = "×",
					OnClick = function()
						task.spawn(Common.invoke, "GuildAnswer", request.key, false)
					end,
				}),
			},
		})
	end

	local function line(s: Scope, order: number, text: string, button: Instance?, art: string?): Instance
		return s:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 44),
			BackgroundTransparency = 1,
			[Children] = {
				LeadIcon(
					s,
					s:New("TextLabel")({
						Size = UDim2.new(1, if button then -190 else 0, 1, 0),
						BackgroundTransparency = 1,
						RichText = true,
						Text = text,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					{ Key = art, Glyph = "!", Color = Theme.Paper.Warning }
				),
				button :: any,
			},
		})
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local g = use(guild)
		local list = {}
		if type(g) ~= "table" then
			return list
		end
		local now = os.time()
		local order = 0
		local function nextOrder(): number
			order += 1
			return order
		end
		-- the leader has been away: the candidate takes over (P4)
		if g.canClaim then
			table.insert(
				list,
				line(
					s,
					nextOrder(),
					Text.get(use, "guild.claim.line", { days = R.claimDays }),
					Button(s, {
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
						Size = UDim2.fromOffset(180, Theme.Size.MinTouch),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(s, "guild.claim.button"),
						OnClick = function()
							confirm(
								"guild.claim.title",
								"guild.claim.confirm",
								{ days = R.claimDays },
								"primary",
								function()
									return Common.modalInvoke("GuildClaim")
								end
							)
						end,
					}),
					UiArt.hudIcon("st_warn")
				)
			)
		end
		-- recruitment and requests (P1), for those who answer them
		if Guild.can(g.myRank, "invite", g) then
			local recruit = g.recruit or { mode = "ask", minLevel = 1, ad = "" }
			local modeColor = if recruit.mode == "open"
				then Theme.Paper.Success
				elseif recruit.mode == "ask" then Theme.Paper.Link
				else Theme.Paper.TextMuted
			table.insert(
				list,
				line(
					s,
					nextOrder(),
					Text.get(use, "guild.recruit.line", {
						mode = `<font color="#{hex(modeColor)}">{Text.get(use, `guild.recruit.mode.{recruit.mode}`)}</font>`,
						level = recruit.minLevel,
					}),
					Button(s, {
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
						Size = UDim2.fromOffset(180, Theme.Size.MinTouch),
						TextSize = Theme.TextSize.Small,
						Text = Text.T(s, "guild.recruit.change"),
						OnClick = function()
							recruitDialog(g)
						end,
					})
				)
			)
			local requests = if type(g.requests) == "table" then g.requests else {}
			if #requests > 0 then
				table.insert(
					list,
					Common.heading(s, nextOrder(), Text.get(use, "guild.requests.title", { n = #requests }))
				)
				for _, request in requests do
					table.insert(list, requestRow(s, use, request, nextOrder(), now))
				end
			end
		end
		-- members (P3): filter by name, sort by rank / level / last seen (online first)
		local wanted = string.lower(use(search))
		local sort = use(sortBy)
		local members: { any } = {}
		for _, member in g.members do
			if wanted == "" or string.find(string.lower(member.name), wanted, 1, true) then
				table.insert(members, member)
			end
		end
		local function seen(m: any): number
			return if m.online then math.huge else tonumber(m.lastSeen) or 0
		end
		table.sort(members, function(a, b)
			if sort == "level" and a.level ~= b.level then
				return a.level > b.level
			elseif sort == "seen" and seen(a) ~= seen(b) then
				return seen(a) > seen(b)
			end
			if a.rank ~= b.rank then
				return (RANK_ORDER[a.rank] or 0) > (RANK_ORDER[b.rank] or 0)
			end
			if a.online ~= b.online then
				return a.online
			end
			return a.name < b.name
		end)
		for _, member in members do
			table.insert(list, memberRow(s, use, g, member, nextOrder(), now))
		end
		return list
	end)

	local summary = scope:Computed(function(use): string
		local g = use(guild)
		if type(g) ~= "table" then
			return ""
		end
		local online = 0
		for _, member in g.members do
			if member.online then
				online += 1
			end
		end
		return Text.get(use, "guild.members.summary", {
			dot = `<font color="#{hex(Theme.Paper.Success)}">●</font>`,
			online = online,
			total = #g.members,
			limit = g.limit or #g.members,
		})
	end)

	local CONTROLS = 200 + 170 + 140 + 16
	return scope:New("Frame")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Top",
				Size = UDim2.new(1, 0, 0, 44),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Size = UDim2.new(1, -CONTROLS, 1, 0),
						BackgroundTransparency = 1,
						RichText = true,
						Text = summary,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("Frame")({
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0, CONTROLS, 1, 0),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Right,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 8),
							}),
							TextInput(scope, {
								LayoutOrder = 1,
								Size = UDim2.fromOffset(200, 44),
								Text = search,
								MaxLength = 20,
								Placeholder = Text.T(scope, "guild.members.search"),
							}),
							Button(scope, {
								LayoutOrder = 2,
								Size = UDim2.fromOffset(170, 44),
								TextSize = Theme.TextSize.Small,
								Text = scope:Computed(function(use): string
									return Text.get(use, `guild.members.sort.{use(sortBy)}`)
								end),
								OnClick = function()
									local current = table.find(SORTS, Fusion.peek(sortBy)) or 1
									sortBy:set(SORTS[current % #SORTS + 1])
								end,
							}),
							Button(scope, {
								LayoutOrder = 3,
								Size = UDim2.fromOffset(140, 44),
								Variant = "primary",
								TextSize = Theme.TextSize.Small,
								Visible = canInvite,
								Text = Text.T(scope, "guild.members.invite"),
								OnClick = inviteDialog,
							}),
						},
					}),
				},
			}),
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, 52),
				Size = UDim2.new(1, 0, 1, -52),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					Common.list(scope, 6),
					scope:New("UIPadding")({
						PaddingRight = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
					}),
					rows :: any,
				},
			}),
		},
	})
end

return Members
