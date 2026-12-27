--!strict
-- Mail window (DESIGN §18). audyt-spolecznosc 2026-12-15 (P4-P7, owner "accept everything"; mock-up
-- zespol/audyt/R01/poczta/makieta_1):
--   * three tabs over the list: Rewards (the game, admins) · Auction · Letters (from players), each with its count and
--     a dot while something in it is new (Logic/Mail.tab, `read`); the window opens on the first tab with news;
--   * a row: the short subject (Logic/Mail.shortKey; the full one under "More ▸") with the dot of a new parcel, and
--     "sender · when", or the term in red when it is near (Logic/Mail.term: a letter with contents goes back to its
--     sender, an empty one vanishes; rewards and auction parcels wait for good);
--   * the preview: "From · when · term", the letter's text, the contents as one grid of tiles (gold, Dragon Shards,
--     Arena Tokens, a title, cosmetics, items), one big "Collect" with "Guide ▸" to the nearest mailbox when away;
--     "Delete" of an empty letter waits 5 s with "Undo"; a letter that talks like the game warns it is a player's;
--     "More ▸" holds the full subject and details, "Ignore" and "Report";
--   * opening a parcel marks it read (MailRead; the HUD envelope counts only the new ones);
--   * "Collect rewards (N)" takes everything with contents except letters from players.
-- Collecting works at any mailbox (Data/Mailboxes, the Auctioneer); the list can be read anywhere.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local Leaderboard = require(ReplicatedStorage.Shared.Logic.Leaderboard)
local Mail = require(ReplicatedStorage.Shared.Logic.Mail)
local Mailboxes = require(ReplicatedStorage.Shared.Data.Mailboxes)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	-- Resolves "@key" / "#item:" message arguments (NotificationController.ResolveArgs).
	ResolveArgs: (args: any) -> { [string]: any }?,
	AtMailbox: Fusion.UsedAs<boolean>,
	-- S133: "Write a letter" (empty recipient) and "Reply" (the sender), ignoring a letter's sender
	Compose: (to: string) -> (),
	IgnoreName: (name: string) -> (),
	-- P3: the path to the nearest mailbox, and which one it is (distance on the same map)
	Guide: () -> (),
	Nearest: () -> (Mailboxes.Mailbox?, number?),
}

local UNDO_SECONDS = 5
local TILE = 66
local BAR_H = 48
local BUTTON_ROOM = 7 -- over the parcel's button (12 px with the list's gap)

-- The subject: a player's own (filtered) one, else the key with its arguments; `short` = the list's version.
local function subject(use: Fusion.Use, parcel: any, resolve: (args: any) -> { [string]: any }?, short: boolean): string
	if parcel.from == "player" then
		if type(parcel.subject) == "string" and parcel.subject ~= "" then
			return parcel.subject
		end
		return Text.get(use, parcel.subjectKey, { name = parcel.fromName or "?" })
	end
	local key = if short then (Mail.shortKey(parcel.subjectKey)) else parcel.subjectKey
	return Text.get(use, key, resolve(parcel.args))
end

local function sender(use: Fusion.Use, parcel: any): string
	if parcel.from == "player" and type(parcel.fromName) == "string" then
		return parcel.fromName
	end
	return Text.get(use, `mail.from.{parcel.from}`)
end

-- "today" / "yesterday" / "N days ago".
local function ago(use: Fusion.Use, createdAt: number, now: number): string
	local days = math.max(0, math.floor((now - (tonumber(createdAt) or now)) / 86400))
	if days == 0 then
		return Text.get(use, "mail.ago.today")
	elseif days == 1 then
		return Text.get(use, "mail.ago.yesterday")
	end
	return Text.get(use, "mail.ago.days", { n = days })
end

-- The term (Logic/Mail.term) as text, and whether it is near (red); "" for a parcel that waits for good.
local function term(use: Fusion.Use, parcel: any, now: number): (string, boolean)
	local kind, days, near = Mail.term(parcel, now)
	if kind == "keeps" then
		return "", false
	end
	if days <= 1 then
		return Text.get(use, `mail.term.{kind}Today`), true
	end
	return Text.get(use, `mail.term.{kind}`, { n = days }), near
end

-- S125: "Title: <name> (until <date>)", or "(expired)" after the term.
local function titleLine(use: Fusion.Use, timed: any): string
	if type(timed) ~= "table" or type(timed.id) ~= "string" then
		return ""
	end
	local def = TitleData.get(timed.id)
	local name = if def then Text.get(use, def.nameKey) else timed.id
	local untilTs = tonumber(timed.untilTs) or 0
	if untilTs <= Clock.now() then
		return Text.get(use, "mail.titleExpired", { title = name })
	end
	return Text.get(use, "mail.title", {
		title = name,
		["until"] = Text.get(use, "leaderboard.date", Leaderboard.dateParts(untilTs)),
	})
end

-- S129: "Cosmetic: <name>" for each cosmetic of a parcel (event rewards).
local function cosmeticsLine(use: Fusion.Use, ids: any): string
	if type(ids) ~= "table" then
		return ""
	end
	local lines = {}
	for _, id in ids do
		local def = if type(id) == "string" then Cosmetics.get(id) else nil
		table.insert(lines, Text.get(use, "mail.cosmetics", { name = if def then Text.get(use, def.nameKey) else id }))
	end
	return table.concat(lines, "\n")
end

-- A tile of the contents: an icon (a currency or a glyph) over a short caption.
local function tile(s: Scope, order: number, icon: Instance, caption: string): Instance
	return s:New("Frame")({
		LayoutOrder = order,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.1,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
			icon,
			s:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -4),
				Size = UDim2.new(1, -6, 0, 20),
				BackgroundTransparency = 1,
				Text = caption,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

local function currencyTile(s: Scope, order: number, currency: CurrencyIcon.Currency, n: number): Instance
	return tile(
		s,
		order,
		CurrencyIcon(s, {
			Currency = currency,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, 0, 8),
			Size = UDim2.fromOffset(32, 32),
		}),
		Format.number(n)
	)
end

local function artTile(s: Scope, order: number, art: string, glyph: string, caption: string): Instance
	return tile(
		s,
		order,
		ArtIcon(s, {
			Key = art,
			Glyph = glyph,
			GlyphColor = Theme.Paper.Heading,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, 0, 6),
			Size = UDim2.fromOffset(36, 36),
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
		}),
		caption
	)
end

local function MailWindow(scope: Scope, props: Props): Fusion.Child
	local mail = State.Value({ "mail" })
	local selectedId = scope:Value(nil :: string?)
	local busy = scope:Value(false)
	local more = scope:Value(false)
	-- an empty letter deleted a moment ago (hidden until the undo runs out): parcel id -> true
	local hidden = scope:Value({} :: { [string]: boolean })

	local parcels = scope:Computed(function(use): { any }
		local m = use(mail)
		local list = {}
		local gone = use(hidden)
		if type(m) == "table" and type(m.list) == "table" then
			for _, parcel in m.list do
				if not gone[parcel.id] then
					table.insert(list, parcel)
				end
			end
		end
		return list
	end)

	-- Counts and news per tab; the window opens on the first tab with news, else the first with anything.
	local stats = scope:Computed(function(use): { [string]: { n: number, new: boolean } }
		local out = {}
		for _, id in Mail.TABS do
			out[id] = { n = 0, new = false }
		end
		for _, parcel in use(parcels) do
			local entry = out[Mail.tab(parcel)]
			entry.n += 1
			entry.new = entry.new or parcel.read ~= true
		end
		return out
	end)
	local tab = scope:Value("rewards")
	do
		local initial = Fusion.peek(stats)
		local pick: string? = nil
		for _, id in Mail.TABS do
			if pick == nil and initial[id].new then
				pick = id
			end
		end
		for _, id in Mail.TABS do
			if pick == nil and initial[id].n > 0 then
				pick = id
			end
		end
		tab:set(pick or "rewards")
	end

	local shown = scope:Computed(function(use): { any }
		local list = {}
		local current = use(tab)
		for _, parcel in use(parcels) do
			if Mail.tab(parcel) == current then
				table.insert(list, parcel)
			end
		end
		return list
	end)
	local selected = scope:Computed(function(use): any
		local id = use(selectedId)
		for _, parcel in use(shown) do
			if parcel.id == id then
				return parcel
			end
		end
		return use(shown)[1]
	end)
	-- P4: what is opened is read (the server writes it a moment later, the envelope drops at once)
	local lastId: string? = nil
	scope:Observer(selected):onBind(function()
		local parcel = Fusion.peek(selected)
		if parcel and parcel.read ~= true then
			Net.Send("MailRead", parcel.id)
		end
		local id = if parcel then parcel.id else nil
		if id ~= lastId then
			lastId = id
			more:set(false)
		end
	end)

	local claimable = scope:Computed(function(use): number
		local n = 0
		for _, parcel in use(parcels) do
			if parcel.from ~= "player" and not Mail.isEmpty(parcel) then
				n += 1
			end
		end
		return n
	end)

	local function invoke(name: string, ...: any)
		busy:set(true)
		local args = table.pack(...)
		task.spawn(function()
			local ok, err, count = Net.Invoke(name, table.unpack(args, 1, args.n))
			busy:set(false)
			if ok then
				Sounds.play("reward")
				Toast.push(Text.now("mail.claimed", { n = count or 1 }), "success")
			else
				NetCall.fail(err)
			end
		end)
	end

	-- P6: "Delete" waits UNDO_SECONDS with "Undo" in the list, then removes the letter.
	local undoId = scope:Value(nil :: string?)
	local function delete(id: string)
		local gone = table.clone(Fusion.peek(hidden))
		gone[id] = true
		hidden:set(gone)
		undoId:set(id)
		task.delay(UNDO_SECONDS, function()
			if not Fusion.peek(hidden)[id] then
				return
			end
			task.spawn(function()
				local ok, err = Net.Invoke("MailClaim", id)
				if not ok and err ~= "mail.error.gone" then
					NetCall.fail(err)
				end
				local after = table.clone(Fusion.peek(hidden))
				after[id] = nil
				hidden:set(after)
			end)
			if Fusion.peek(undoId) == id then
				undoId:set(nil)
			end
		end)
	end
	local function undo()
		local id = Fusion.peek(undoId)
		if id then
			local gone = table.clone(Fusion.peek(hidden))
			gone[id] = nil
			hidden:set(gone)
			undoId:set(nil)
			selectedId:set(id)
		end
	end

	local tabs = {}
	for _, id in Mail.TABS do
		table.insert(tabs, {
			id = id,
			label = scope:Computed(function(use): string
				local entry = use(stats)[id]
				local label = Text.get(use, `mail.tab.{id}`)
				if entry.n > 0 then
					label ..= ` {entry.n}`
				end
				return if entry.new then `{label} •` else label
			end),
		})
	end

	local listRows = scope:Computed(function(use, s: Scope): { Instance }
		local list = {}
		local now = Workspace:GetServerTimeNow()
		local current = use(selected)
		for i, parcel in use(shown) do
			local isSelected = current == parcel
			local isNew = parcel.read ~= true
			local termText, near = term(use, parcel, now)
			table.insert(
				list,
				s:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, Theme.Size.RowHeightTall),
					AutoButtonColor = false,
					Text = "",
					BackgroundColor3 = if isSelected then Theme.Paper.Hover else Theme.Paper.Raised,
					BackgroundTransparency = 0.2,
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						selectedId:set(parcel.id)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							Color = Theme.Brass.Frame,
							Thickness = Theme.Stroke.Normal,
							Transparency = if isSelected then 0 else 1,
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(10, 8),
							Size = UDim2.new(1, -36, 0, 26),
							BackgroundTransparency = 1,
							Text = subject(use, parcel, props.ResolveArgs, true),
							FontFace = if isNew then Theme.Fonts.BodyBold else Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						-- P4: the dot of a new parcel
						s:New("Frame")({
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -12, 0, 14),
							Size = UDim2.fromOffset(10, 10),
							BackgroundColor3 = Theme.Paper.Warning,
							Visible = isNew,
							[Children] = s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(10, 34),
							Size = UDim2.new(1, -20, 0, 22),
							BackgroundTransparency = 1,
							-- P2: the term in red when it is near, else who and when
							Text = if near
								then `{sender(use, parcel)} · {termText}`
								else `{sender(use, parcel)} · {ago(use, parcel.createdAt, now)}`,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if near then Theme.Paper.Danger else Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
					} :: any,
				})
			)
		end
		return list
	end)

	-- an empty box: one line in the middle of the window, no empty panes (an undo waiting keeps them)
	local nothing = scope:Computed(function(use): boolean
		return #use(shown) == 0 and use(undoId) == nil
	end)
	local some = scope:Computed(function(use): boolean
		return not use(nothing)
	end)

	local preview = scope:Computed(function(use, s: Scope): Instance?
		local parcel = use(selected)
		if not parcel then
			return nil
		end
		local now = Workspace:GetServerTimeNow()
		local empty = Mail.isEmpty(parcel)
		local isLetter = parcel.from == "player" and type(parcel.fromName) == "string"
		-- P6: the contents as one grid of tiles
		local tiles = {}
		if (parcel.gold or 0) > 0 then
			table.insert(tiles, currencyTile(s, 1, "gold", parcel.gold))
		end
		if (parcel.shards or 0) > 0 then
			table.insert(tiles, currencyTile(s, 2, "dragon", parcel.shards))
		end
		if (parcel.tokens or 0) > 0 then
			table.insert(tiles, currencyTile(s, 3, "token", parcel.tokens))
		end
		if parcel.timedTitle ~= nil then
			local art = UiArt.title(tostring(parcel.timedTitle.id))
			table.insert(
				tiles,
				artTile(
					s,
					4,
					if UiArt.cell(art) then art else UiArt.hudIcon("title"),
					"★",
					Text.get(use, "mail.tile.title")
				)
			)
		end
		if type(parcel.cosmetics) == "table" then
			for i, id in parcel.cosmetics do
				local art = UiArtState.cosmetic(use, tostring(id))
				table.insert(
					tiles,
					artTile(
						s,
						4 + i,
						if UiArt.cell(art) then art else UiArt.hudIcon("wardrobe"),
						"◆",
						Text.get(use, "mail.tile.cosmetic")
					)
				)
			end
		end
		for i, item in parcel.items do
			table.insert(
				tiles,
				ItemSlot(s, { SlotId = `view:mail:{parcel.id}:{i}`, Item = item, Size = TILE, LayoutOrder = 20 + i })
			)
		end
		local termText, near = term(use, parcel, now)
		local meta = Text.get(use, "mail.meta", { from = sender(use, parcel), when = ago(use, parcel.createdAt, now) })
		local fullSubject = subject(use, parcel, props.ResolveArgs, false)
		local _, hasShort = Mail.shortKey(parcel.subjectKey)
		local details = {}
		if hasShort and parcel.from ~= "player" then
			table.insert(details, fullSubject)
		end
		if parcel.timedTitle ~= nil then
			table.insert(details, titleLine(use, parcel.timedTitle))
		end
		if type(parcel.cosmetics) == "table" and #parcel.cosmetics > 0 then
			table.insert(details, cosmeticsLine(use, parcel.cosmetics))
		end
		local hasMore = #details > 0 or isLetter
		local away = not empty and not use(props.AtMailbox)
		local nearestText = ""
		if away then
			local box, distance = props.Nearest()
			if box then
				local map = Maps.get(box.map)
				local where = if map then Text.get(use, map.nameKey) else box.map
				nearestText = if distance
					then Text.get(use, "mail.nearest.here", { where = where, m = math.floor(distance) })
					else Text.get(use, "mail.nearest", { where = where })
			end
		end

		local function line(order: number, text: string, color: Color3, font: Font?, visible: boolean?): Instance
			return s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = text,
				Visible = visible ~= false and text ~= "",
				TextWrapped = true,
				FontFace = font or Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		end

		return s:New("ScrollingFrame")({
			Size = UDim2.fromScale(1, 1),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			BorderSizePixel = 0,
			BackgroundTransparency = 1,
			[Children] = {
				-- close rows: a phone shows "Collect" whole under the parcel
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 5) }),
				s:New("UIPadding")({
					PaddingRight = UDim.new(0, 10),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingBottom = UDim.new(0, Theme.Stroke.Room),
				}),
				s:New("TextLabel")({
					LayoutOrder = 0,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = subject(use, parcel, props.ResolveArgs, true),
					TextWrapped = true,
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				-- P6: "From X · when", and the term under it (red when near)
				line(1, meta, Theme.Paper.TextMuted),
				line(2, termText, if near then Theme.Paper.Danger else Theme.Paper.TextMuted, Theme.Fonts.BodyBold),
				-- P7: a letter that talks like the game
				line(
					3,
					Text.get(use, "mail.warnPlayer"),
					Theme.Paper.Danger,
					Theme.Fonts.BodyBold,
					parcel.from == "player" and Mail.looksOfficial(parcel.subject, parcel.body)
				),
				-- S133: the text of a letter from a player (filtered by Roblox when it was sent)
				s:New("TextLabel")({
					LayoutOrder = 4,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = if type(parcel.body) == "string" then parcel.body else "",
					Visible = type(parcel.body) == "string" and parcel.body ~= "",
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				s:New("Frame")({
					LayoutOrder = 5,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Visible = #tiles > 0,
					[Children] = {
						s:New("UIGridLayout")({
							CellSize = UDim2.fromOffset(TILE, TILE),
							CellPadding = UDim2.fromOffset(6, 6),
							SortOrder = Enum.SortOrder.LayoutOrder,
						}),
						tiles :: any,
					},
				}),
				-- "More ▸": the details, and for a letter "Ignore" and "Report"
				s:New("TextButton")({
					LayoutOrder = 6,
					Size = UDim2.new(1, 0, 0, 26),
					BackgroundTransparency = 1,
					Visible = hasMore,
					Text = Text.get(use, if use(more) then "mail.less" else "mail.more"),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Link,
					TextXAlignment = Enum.TextXAlignment.Left,
					[OnEvent("Activated")] = function()
						Sounds.play("click")
						more:set(not Fusion.peek(more))
					end,
				}),
				line(7, table.concat(details, "\n"), Theme.Paper.Text, nil, use(more)),
				s:New("Frame")({
					LayoutOrder = 8,
					Size = UDim2.new(1, 0, 0, 40),
					BackgroundTransparency = 1,
					Visible = isLetter and use(more),
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						Button(s, {
							LayoutOrder = 1,
							Size = UDim2.new(0.5, -3, 1, 0),
							TextSize = Theme.TextSize.Small,
							Variant = "danger",
							Text = Text.get(use, "mail.ignoreSender"),
							OnClick = function()
								props.IgnoreName(parcel.fromName or "")
							end,
						}),
						Button(s, {
							LayoutOrder = 2,
							Size = UDim2.new(0.5, -3, 1, 0),
							TextSize = Theme.TextSize.Small,
							Variant = "danger",
							Text = Text.get(use, "mail.report"),
							Disabled = busy,
							OnClick = function()
								busy:set(true)
								task.spawn(function()
									local ok, err = Net.Invoke("MailReport", parcel.id)
									busy:set(false)
									if ok then
										Toast.push(Text.now("mail.reported"), "success")
										props.IgnoreName(parcel.fromName or "")
									else
										NetCall.fail(err)
									end
								end)
							end,
						}),
					},
				}),
				-- where the parcel waits, over the button that leads there
				line(9, nearestText, Theme.Paper.TextMuted),
				-- One big "Collect" (or "Delete" with undo), a little apart; away from a mailbox the way to one takes its
				-- place
				s:New("Frame")({
					LayoutOrder = 10,
					Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight + BUTTON_ROOM),
					BackgroundTransparency = 1,
					[Children] = {
						Button(s, {
							Position = UDim2.fromOffset(0, BUTTON_ROOM),
							Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
							Visible = not away,
							Variant = if empty then "secondary" else "primary",
							Text = Text.get(use, if empty then "mail.delete" else "mail.claim"),
							Disabled = s:Computed(function(use2): boolean
								return use2(busy) or (not empty and not use2(props.AtMailbox))
							end),
							OnClick = function()
								if empty then
									delete(parcel.id)
								else
									invoke("MailClaim", parcel.id)
								end
							end,
						}),
						Button(s, {
							Position = UDim2.fromOffset(0, BUTTON_ROOM),
							Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
							Variant = "primary",
							Visible = away,
							Text = Text.get(use, "mail.guide"),
							OnClick = props.Guide,
						}),
					},
				}),
				-- S133: a letter from a player: reply, send it back with its contents
				s:New("Frame")({
					LayoutOrder = 11,
					Size = UDim2.new(1, 0, 0, 44),
					BackgroundTransparency = 1,
					Visible = isLetter,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						Button(s, {
							LayoutOrder = 1,
							Size = UDim2.new(0.5, -3, 1, 0),
							TextSize = Theme.TextSize.Small,
							Text = Text.get(use, "mail.reply"),
							OnClick = function()
								props.Compose(parcel.fromName or "")
							end,
						}),
						Button(s, {
							LayoutOrder = 2,
							Size = UDim2.new(0.5, -3, 1, 0),
							TextSize = Theme.TextSize.Small,
							Text = Text.get(use, "mail.sendBack"),
							Visible = (parcel.gold or 0) > 0 or #parcel.items > 0,
							Disabled = busy,
							OnClick = function()
								busy:set(true)
								task.spawn(function()
									local ok, err = Net.Invoke("MailReturn", parcel.id)
									busy:set(false)
									if ok then
										Toast.push(
											Text.now("mail.sentBack", { name = parcel.fromName or "" }),
											"success"
										)
									else
										NetCall.fail(err)
									end
								end)
							end,
						}),
					},
				}),
			} :: any,
		})
	end)

	local top = Theme.Size.TabHeight + 8
	-- all at once only from two parcels up (one has its own "Collect")
	local bulk = scope:Computed(function(use): boolean
		return use(props.AtMailbox) == true and use(claimable) > 1
	end)
	return {
		scope:New("Frame")({
			Name = "TabStrip",
			Size = UDim2.new(1, 0, 0, Theme.Size.TabHeight),
			BackgroundTransparency = 1,
			[Children] = Tabs(scope, { Selected = tab, Tabs = tabs }),
		}),
		scope:New("TextLabel")({
			Name = "Empty",
			Position = UDim2.fromOffset(0, top),
			Size = UDim2.new(1, 0, 1, -(top + BAR_H + 8)),
			BackgroundTransparency = 1,
			Visible = nothing,
			Text = Text.T(scope, "mail.empty"),
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.TextMuted,
		}),
		scope:New("Frame")({
			Name = "List",
			Visible = some,
			Position = UDim2.fromOffset(0, top),
			Size = UDim2.new(0.42, -6, 1, -(top + BAR_H + 8)),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("ScrollingFrame")({
					Size = scope:Computed(function(use): UDim2
						return if use(undoId) then UDim2.new(1, 0, 1, -(BAR_H + 6)) else UDim2.fromScale(1, 1)
					end),
					CanvasSize = UDim2.new(),
					AutomaticCanvasSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					BorderSizePixel = 0,
					ScrollBarThickness = 6,
					ScrollBarImageColor3 = Theme.Brass.Frame,
					[Children] = {
						scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 5) }),
						scope:New("UIPadding")({
							PaddingRight = UDim.new(0, 8),
							PaddingLeft = UDim.new(0, Theme.Stroke.Room),
							PaddingTop = UDim.new(0, Theme.Stroke.Room),
						}),
						listRows :: any,
					},
				}),
				-- P6: "Deleted · Undo" while the delete waits
				scope:New("Frame")({
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.fromScale(0, 1),
					Size = UDim2.new(1, 0, 0, BAR_H),
					BackgroundColor3 = Theme.Paper.Sunken,
					BackgroundTransparency = 0.1,
					Visible = scope:Computed(function(use): boolean
						return use(undoId) ~= nil
					end),
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						scope:New("TextLabel")({
							Position = UDim2.fromOffset(10, 0),
							Size = UDim2.new(1, -140, 1, 0),
							BackgroundTransparency = 1,
							Text = Text.T(scope, "mail.deleted"),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
						}),
						Button(scope, {
							AnchorPoint = Vector2.new(1, 0.5),
							Position = UDim2.new(1, -6, 0.5, 0),
							Size = UDim2.fromOffset(120, Theme.Size.MinTouch),
							TextSize = Theme.TextSize.Small,
							Text = Text.T(scope, "mail.undo"),
							OnClick = undo,
						}),
					},
				}),
			},
		}),
		scope:New("Frame")({
			Name = "Preview",
			Visible = some,
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, 0, 0, top),
			-- the bottom row is the list's; the parcel stops above it only while it has two buttons
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(0.58, -6, 1, if use(bulk) then -(top + BAR_H + 8) else -top)
			end),
			BackgroundColor3 = Theme.Paper.Surface,
			BackgroundTransparency = 0.3,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, 12),
					PaddingBottom = UDim.new(0, 12),
					PaddingLeft = UDim.new(0, 12),
					PaddingRight = UDim.new(0, 12),
				}),
				preview :: any,
			},
		}),
		Button(scope, {
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.fromOffset(240, BAR_H),
			Visible = bulk,
			Text = scope:Computed(function(use): string
				return Text.get(use, "mail.claimRewards", { n = use(claimable) })
			end),
			Disabled = scope:Computed(function(use): boolean
				return use(busy)
			end),
			OnClick = function()
				invoke("MailClaimAll")
			end,
		}),
		-- S133: a new letter to another player
		Button(scope, {
			AnchorPoint = Vector2.new(0, 1),
			Position = scope:Computed(function(use): UDim2
				return UDim2.new(0, if use(bulk) then 246 else 0, 1, 0)
			end),
			Size = UDim2.fromOffset(200, BAR_H),
			-- the parcel's own button is the gold one while there is a parcel
			Variant = scope:Computed(function(use): any
				return if use(nothing) then "primary" else "secondary"
			end),
			Text = Text.T(scope, "mail.write"),
			OnClick = function()
				props.Compose("")
			end,
		}),
	}
end

return MailWindow
