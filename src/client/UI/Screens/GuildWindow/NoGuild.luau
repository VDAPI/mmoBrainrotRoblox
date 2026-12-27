--!strict
-- Guild window without a guild (2026-12-15, audyt-spolecznosc guild members P1/P8 and window P3): what to do now
-- instead of one sentence. "Found your own" (the level and the gold with ✓/×, the way to the Guild Master), under it
-- "Invitations" (the ones kept from this session with "Accept"; UI review 2: no card without any), then the
-- guild board: the guilds that take members (GuildBoardGet, Guild/Board on the server) with their banner, tag, name,
-- ad line, level, minimum level, members and online, and one button: "Join" (open guild), "Ask" (an officer
-- answers, offline too), "✓ Sent" (takes the request back), or a disabled reason (level, full). A search box filters by
-- name or tag.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Common = require(script.Parent.Common)
local Config = require(ReplicatedStorage.Shared.Config)
local EmptyState = require(script.Parent.Parent.Parent.Components.EmptyState)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	ShowModal: (spec: any) -> (),
	GuideToGuildmaster: (() -> ())?,
}

local Rules = GuildSkills.Rules

local FOUND_H = 78 -- one row: the title over the two requirements, the button right
local INVITE_MAX = 2
local GUIDE_W = 212 -- the button right in the found card, with a gap
local ROW_H = 72

local function card(scope: Scope, props: { [any]: any }, children: { any }): Instance
	local base: { [any]: any } = {
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.25,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 8),
			}),
			children :: any,
		},
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("Frame")(base)
end

local function label(scope: Scope, order: number, text: Fusion.UsedAs<string>, props: { [string]: any }?): Instance
	local p: any = props or {}
	return scope:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.new(1, -(p.room or 0), 0, p.height or 24),
		BackgroundTransparency = 1,
		RichText = true,
		Text = text,
		FontFace = p.font or Theme.Fonts.Body,
		TextSize = p.size or Theme.TextSize.Small,
		TextColor3 = p.color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

local function NoGuild(scope: Scope, props: Props): Instance
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local asks = State.Value({ "character", "guildAsks" })
	local invites = State.Value({ "guildInvites" })
	local board = scope:Value(nil :: { any }?)
	local search = scope:Value("")

	task.spawn(function()
		local ok, list = Net.Invoke("GuildBoardGet")
		board:set(if ok and type(list) == "table" then list else {})
	end)

	local function requirement(
		key: string,
		args: { [string]: any },
		ok: Fusion.Computed<boolean>
	): Fusion.Computed<string>
		return scope:Computed(function(use): string
			local yes = use(ok)
			local color = Theme.hex(if yes then Theme.Paper.Success else Theme.Paper.Danger)
			return `<font color="{color}">{if yes then "✓" else "×"} {Text.get(use, key, args)}</font>`
		end)
	end
	local needLevel = requirement(
		"guild.found.level",
		{ level = Rules.createLevel },
		scope:Computed(function(use): boolean
			return (use(level) or 0) >= Rules.createLevel
		end)
	)
	local needGold = requirement(
		"guild.found.cost",
		{ cost = Format.number(Rules.createCost) },
		scope:Computed(function(use): boolean
			return (use(gold) or 0) >= Rules.createCost
		end)
	)

	local found = card(scope, { Name = "Found", LayoutOrder = 1, Size = UDim2.new(1, 0, 0, FOUND_H) }, {
		scope:New("Frame")({
			Name = "Texts",
			Size = UDim2.new(1, -GUIDE_W, 1, 0),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
				label(scope, 1, Text.T(scope, "guild.none.found"), {
					font = Theme.Fonts.Display,
					size = Theme.TextSize.Large,
					color = Theme.Paper.Heading,
					height = 32,
				}),
				label(
					scope,
					2,
					scope:Computed(function(use): string
						return `{use(needLevel)}     {use(needGold)}`
					end),
					{ font = Theme.Fonts.BodyMedium }
				),
			},
		}),
		Button(scope, {
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.fromScale(1, 0.5),
			Size = UDim2.fromOffset(GUIDE_W - 12, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, "guild.none.showWay"),
			Visible = props.GuideToGuildmaster ~= nil,
			OnClick = function()
				if props.GuideToGuildmaster then
					props.GuideToGuildmaster()
				end
			end,
		}),
	})

	local inviteRows = scope:Computed(function(use, s: Scope): { Instance }
		local list = use(invites)
		local out: { Instance } = {}
		if type(list) ~= "table" or #list == 0 then
			return out
		end
		for i, inv in list do
			if i > INVITE_MAX then
				break
			end
			table.insert(
				out,
				s:New("Frame")({
					LayoutOrder = 1 + i,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					[Children] = {
						label(
							s,
							0,
							Text.get(use, "guild.none.inviteRow", {
								guild = `<b>[{inv.tag}] {inv.n}</b>`,
								name = inv.from,
							}),
							{ height = Theme.Size.MinTouch, room = 128 }
						),
						Button(s, {
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.fromOffset(120, Theme.Size.MinTouch),
							Variant = "primary",
							TextSize = Theme.TextSize.Small,
							Text = Text.T(s, "guild.none.accept"),
							OnClick = function()
								task.spawn(Common.invoke, "GuildRespond", true, inv.g)
							end,
						}),
					},
				})
			)
		end
		return out
	end)
	local invitesCard = card(scope, {
		Name = "Invitations",
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		Visible = scope:Computed(function(use): boolean
			local list = use(invites)
			return type(list) == "table" and #list > 0
		end),
	}, {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
		label(scope, 1, Text.T(scope, "guild.none.invites"), {
			font = Theme.Fonts.Display,
			size = Theme.TextSize.Large,
			color = Theme.Paper.Heading,
			height = 30,
		}),
		inviteRows :: any,
	})

	local function ask(entry: any, cancel: boolean)
		task.spawn(function()
			local ok = Common.invoke("GuildAsk", entry.id, cancel)
			if ok and not cancel and entry.r ~= "open" then
				Toast.push(Text.now("guild.board.sent", { guild = `[{entry.g}] {entry.n}` }), "success")
			end
		end)
	end

	local function boardRow(s: Scope, use: Fusion.Use, entry: any, order: number): Instance
		local emblem = GuildBanners.emblem(entry.e)
		local colour = GuildBanners.colour(entry.c)
		local mine = use(asks)
		local asked = type(mine) == "table" and mine[entry.id] ~= nil
		local myLevel = use(level) or 0
		local text, variant, disabled
		if asked then
			text, variant, disabled = Text.get(use, "guild.board.sentButton"), "secondary", false
		elseif myLevel < (entry.ml or 1) then
			text, variant, disabled = Text.get(use, "guild.board.fromLevel", { level = entry.ml }), "secondary", true
		elseif (entry.m or 0) >= (entry.x or 0) then
			text, variant, disabled = Text.get(use, "guild.board.full"), "secondary", true
		elseif entry.r == "open" then
			text, variant, disabled = Text.get(use, "guild.board.join"), "primary", false
		else
			text, variant, disabled = Text.get(use, "guild.board.ask"), "secondary", false
		end
		local online = if type(entry.on) == "number"
			then `  ·  <font color="#{Theme.Paper.Success:ToHex()}">●</font> {Text.get(
				use,
				"guild.board.online",
				{ n = entry.on }
			)}`
			else ""
		return s:New("Frame")({
			Name = "Guild",
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW_H),
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = 0.3,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("Frame")({
					Position = UDim2.fromOffset(8, 10),
					Size = UDim2.fromOffset(52, 52),
					BackgroundColor3 = Theme.tint(colour.hex),
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						ArtIcon(s, {
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Size = UDim2.fromOffset(40, 40),
							Key = UiArt.banner(emblem.id),
							Glyph = "◆",
							GlyphColor = Theme.Paper.Surface,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
						}),
					},
				}),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(72, 6),
					Size = UDim2.new(1, -(72 + 170), 0, 26),
					BackgroundTransparency = 1,
					RichText = true,
					Text = `<b>[{entry.g}] {entry.n}</b>`,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(72, 30),
					Size = UDim2.new(1, -(72 + 170), 0, 18),
					BackgroundTransparency = 1,
					Text = if (entry.ad or "") ~= "" then `„{entry.ad}”` else "",
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				s:New("TextLabel")({
					Position = UDim2.fromOffset(72, 50),
					Size = UDim2.new(1, -(72 + 170), 0, 18),
					BackgroundTransparency = 1,
					RichText = true,
					Text = `{Text.get(use, "guild.board.stats", {
						level = entry.lv or 1,
						min = entry.ml or 1,
						members = entry.m or 0,
						limit = entry.x or 0,
					})}{online}`,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				Button(s, {
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -8, 0.5, 0),
					Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Variant = variant :: any,
					Disabled = disabled,
					Text = text,
					OnClick = function()
						if asked then
							props.ShowModal({
								Title = Text.now("guild.board.cancelTitle"),
								Message = Text.now("guild.board.cancel", { guild = `[{entry.g}] {entry.n}` }),
								ConfirmText = Text.now("common.confirm"),
								CancelText = Text.now("common.cancel"),
								OnConfirm = function()
									return Common.modalInvoke("GuildAsk", entry.id, true)
								end,
							})
						else
							ask(entry, false)
						end
					end,
				}),
			},
		})
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local list = use(board)
		local out: { Instance } = {}
		if list == nil then
			table.insert(out, Common.paragraph(s, 1, Text.get(use, "guild.loading")))
			return out
		end
		local wanted = string.lower(use(search))
		local shown = 0
		for _, entry in list do
			local hay = string.lower(`{entry.g or ""} {entry.n or ""}`)
			if wanted == "" or string.find(hay, wanted, 1, true) then
				shown += 1
				table.insert(out, boardRow(s, use, entry, shown))
			end
		end
		if shown == 0 then
			table.insert(
				out,
				EmptyState(s, {
					Key = UiArt.hudIcon("guild"),
					Text = Text.get(use, "guild.board.empty"),
					Hint = if #list == 0 then Text.get(use, "guild.board.empty.hint") else nil,
					Size = UDim2.new(1, 0, 0, 160),
				})
			)
		end
		return out
	end)

	return Common.page(scope, 8, {
		found,
		invitesCard,
		scope:New("Frame")({
			Name = "BoardHead",
			LayoutOrder = 3,
			Size = UDim2.new(1, 0, 0, 56),
			BackgroundTransparency = 1,
			[Children] = {
				-- air over the heading, so it belongs to the board under it
				scope:New("UIPadding")({ PaddingTop = UDim.new(0, 12) }),
				scope:New("Frame")({
					Size = UDim2.new(1, -230, 1, 0),
					BackgroundTransparency = 1,
					[Children] = Common.heading(
						scope,
						1,
						Text.T(scope, "guild.board.title"),
						Text.T(scope, "guild.board.info", {
							asks = Config.GuildRecruit.askMax,
							days = Config.GuildRecruit.requestDays,
						})
					),
				}),
				-- UI review 2: nothing to search on an empty board
				scope:New("Frame")({
					Name = "Search",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(220, 44),
					BackgroundTransparency = 1,
					Visible = scope:Computed(function(use): boolean
						local list = use(board)
						return list ~= nil and #list > 0
					end),
					[Children] = TextInput(scope, {
						Size = UDim2.fromOffset(220, 44),
						Text = search,
						MaxLength = 20,
						Placeholder = Text.T(scope, "guild.board.search"),
					}),
				}),
			},
		}),
		scope:New("Frame")({
			Name = "Board",
			LayoutOrder = 4,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				Common.list(scope, 6),
				rows :: any,
			},
		}),
	})
end

return NoGuild
