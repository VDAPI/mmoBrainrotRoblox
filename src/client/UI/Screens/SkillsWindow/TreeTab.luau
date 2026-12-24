--!strict
-- The directions tab for a class on the tree 2.0 (drzewka 2.0, 2026-12-15; docs/zespol/drzewka/KONTRAKT.md §6): drawn
-- only from Logic/PathView.tree through Logic/TreeLayout; a class still on the old paths keeps PathTab.
-- Before the choice: a card per direction (its colour, name, role, one line, (i) with its description, a padlock
-- below Progression's choose level); a click previews its tree under the cards (the first point in its trunk picks it).
-- After the choice: one line of state (direction, main branch, touch), the trunk (rows with their level on the left),
-- the fork, the 2-3 branch columns in the direction's colour (the main one marked, a side one faded from its row
-- limit, keystone / polish rows faded outside the main branch, "Choose branch" when the class picks it explicitly and
-- the server has ChooseBranch), then the other directions as bars ("Touch: rows 1-2", "Bridge") that unfold their
-- trunk. A narrow window (TreeLayout.NARROW) shows one branch column with a segment switch. A node: its tile (picture
-- or glyph, "+" while buyable, padlock while locked, red frame while bought but not working), "x/y · N pkt" under it,
-- its short name, a gold frame for a keystone (its drawback is the red line of the details), the inactive reason in red,
-- "Wkrótce" under a node whose effect has no code yet (KONTRAKT `soon`). A click selects it
-- (the details panel / phone sheet show its text with Buy / Refund). "Refund all nodes" at the end.
-- Ikony drzewek R01: a node that is not a skill draws UiArt.treeNode, a branch head (column, phone segment) and a
-- direction (card, bar of another direction) a small UiArt.treeHead picture before its name, each only while that
-- picture is loaded; until then everything looks as before (the glyph text).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Actions = require(script.Parent.Actions)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Context = require(script.Parent.Context)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Scale = require(script.Parent.Parent.Parent.Scale)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tile = require(script.Parent.Tile)
local TreeLayout = require(ReplicatedStorage.Shared.Logic.TreeLayout)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

local TreeTab = {}

local PC_WINDOW = 920 -- the registered PC width of the skills window
local LEVEL_W = 44
local LINE = 3
local DIAMOND = 12
local NAME_H = 20
local REASON_H = 18
local ROW_HEAD = 18
local GAP = 6
local HEAD_ART = 18 -- side of a head's picture (Ikony drzewek R01)

-- The colour of a direction (by its role; a view may name its own `color`).
local function colorHex(dirView: any, def: any): string
	if type(dirView) == "table" and type(dirView.color) == "string" then
		return dirView.color
	end
	local role = (if type(dirView) == "table" then dirView.role else nil) or (if def then def.role else nil)
	local palette = UiPalette.direction :: { [string]: string }
	return palette[role or ""] or palette.default
end

-- Names and keys of a direction / branch: the view's own fields, else Data/Paths.
local function dirInfo(tree: any, id: string): (any, any)
	local dirView: any = nil
	for _, d in tree.directions or {} do
		if d.id == id then
			dirView = d
		end
	end
	return dirView, (PathData :: any).get(id)
end

local function branchInfo(dirView: any, def: any, branchId: string): any
	local out: any = {}
	if def and type(def.branches) == "table" then
		for _, b in def.branches do
			if b.id == branchId then
				out = b
			end
		end
	end
	if dirView then
		for _, b in dirView.branches or {} do
			if b.id == branchId then
				return {
					nameKey = b.nameKey or out.nameKey,
					descKey = b.descKey or out.descKey,
					glyph = b.glyph or out.glyph,
					weaponLabel = b.weaponLabel or out.weaponLabel,
				}
			end
		end
	end
	return out
end

local LOCK = 18 -- the padlock before a reason and on a closed direction

local function textOr(use: Use, key: string?, fallback: string): string
	if key and Locale.has(key) then
		return Text.get(use, key)
	end
	return fallback
end

function TreeTab.new(scope: Scope, ctx: Context.Ctx, actions: Actions.Actions, touch: boolean): Fusion.Computed<any>
	local tileSize = if touch then Tile.SIZE_TOUCH else Tile.SIZE
	local nodeW = tileSize + (if touch then 24 else 20)
	local tapH = if touch then Theme.Size.MinTouch else 36
	local buttonH = if touch then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall

	return scope:Computed(function(use, s: Scope): { Instance }
		local tree = use(ctx.tree)
		if use(ctx.activeTab) ~= Context.DIRECTIONS or not tree then
			return {}
		end
		local character = use(ctx.character)
		local width = if touch then use(Scale.VirtualSize).X else PC_WINDOW
		local model = TreeLayout.build(tree, {
			width = width,
			preview = use(ctx.treePreview),
			tab = use(ctx.treeTab),
			expanded = use(ctx.treeOpen),
		})
		local out: { Instance } = {}
		local function add(item: Instance)
			(item :: any).LayoutOrder = #out + 1
			table.insert(out, item)
		end
		local function label(text: string, color: Color3?, font: Font?, rich: boolean?): Instance
			return s:New("TextLabel")({
				BackgroundTransparency = 1,
				Size = UDim2.new(1, -8, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				Text = text,
				RichText = rich == true,
				TextWrapped = true,
				FontFace = font or Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color or Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		end
		local function lockIcon(position: UDim2, anchor: Vector2): Instance
			return ArtIcon(s, {
				Name = "Lock",
				Key = UiArt.hudIcon("st_locked"),
				Glyph = "■",
				GlyphColor = Theme.Paper.TextMuted,
				Position = position,
				AnchorPoint = anchor,
				Size = UDim2.fromOffset(LOCK, LOCK),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			})
		end
		local function selectItem(kind: "node" | "path", id: string)
			ctx.selected:set({ kind = kind, id = id })
			if touch then
				ctx.previewOpen:set(false)
				ctx.sheet:set(true)
			end
		end

		-- Ikony drzewek R01: the Text and the extra children of a head label. While the picture of `key` is loaded it sits
		-- in the label's left padding and the text is `withArt` (no glyph); otherwise the padding is 0, the picture hidden
		-- and the text `plain`, exactly as before.
		local function headArt(key: string, plain: string, withArt: string): (Fusion.Computed<string>, { Instance })
			local shown = ArtIcon.Shown(s, key)
			local text = s:Computed(function(use2): string
				return if use2(shown) then withArt else plain
			end)
			return text,
				{
					s:New("UIPadding")({
						PaddingLeft = s:Computed(function(use2): UDim
							return UDim.new(0, if use2(shown) then HEAD_ART + 6 else 0)
						end),
					}),
					ArtIcon.Image(s, {
						Name = "HeadArt",
						Key = key,
						Size = UDim2.fromOffset(HEAD_ART, HEAD_ART),
						Position = UDim2.new(0, -(HEAD_ART + 4), 0.5, 0),
						AnchorPoint = Vector2.new(0, 0.5),
						Corner = UDim.new(0, 4),
					}),
				}
		end
		local function classOf(def: any): string
			return (if def then def.class else nil) or (if character then character.class else "") or ""
		end

		-- One node: tile, "x/y · N pkt", short name, keystone frame, inactive reason.
		local function nodeWidget(n: TreeLayout.NodeModel, rowDim: boolean, accent: Color3, order: number): Instance
			local def = Paths.findNode(n.id)
			local view = TreeLayout.findNode(tree, n.id) or {}
			-- the view's own keys first (PathView.tree, KONTRAKT §5a2), the node data as the fallback
			local nameKey = view.nameKey or (def and def.nameKey)
			local name = if nameKey then Text.get(use, nameKey) else n.id
			local glyph = view.glyph or (def and def.glyph) or "•"
			local skillId = if def and def.kind == "skill" then def.skill else nil
			local bought = n.rank > 0
			local dragId: string? = nil
			if skillId and bought and character then
				local skill = SkillData.get(skillId)
				if skill and skill.type ~= "passive" and Paths.skillRank(character, skill.id) > 0 then
					dragId = `skill:{skill.id}`
				end
			end
			local tip = name
			if n.soon then
				tip ..= `\n{Text.get(use, "paths.error.soon")}`
			elseif n.inactiveKey then
				tip ..= `\n{Text.get(use, n.inactiveKey)}`
			elseif n.reasonKey and n.rank < n.maxRank then
				tip ..= `\n{Text.get(use, n.reasonKey)}`
			end
			local caption = `{n.rank}/{n.maxRank} · {Text.get(use, "skills.tree2.cost", { n = n.cost })}`
			local tile = Tile.new(s, {
				Name = "Tile",
				Size = tileSize,
				Width = nodeW,
				Position = UDim2.fromScale(0.5, 0),
				ArtKey = if skillId then UiArt.skill(skillId) else UiArt.treeNode(n.id),
				Glyph = glyph,
				Lit = bought,
				Dim = rowDim or n.state == "locked" or n.state == "inactive",
				Broken = n.state == "inactive",
				Accent = accent,
				Selected = s:Computed(function(use2): boolean
					local sel = use2(ctx.selected)
					return sel ~= nil and sel.kind == "node" and sel.id == n.id
				end),
				Plus = n.plus,
				Lock = if n.state == "locked" then "" else nil,
				Caption = caption,
				Tooltip = tip,
				Touch = touch,
				OnClick = function()
					selectItem("node", n.id)
				end,
				DragId = dragId,
			})
			local parts: { Instance } = { tile }
			if n.kind == "keystone" then
				-- the keystone's gold frame behind the tile
				table.insert(
					parts,
					s:New("Frame")({
						Name = "KeystoneFrame",
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.new(0.5, 0, 0, -3),
						Size = UDim2.fromOffset(tileSize + 6, tileSize + 6),
						BackgroundTransparency = 1,
						ZIndex = 2,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
							s:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = Theme.Stroke.Normal,
								Color = Theme.Brass.Bright,
							}),
						},
					})
				)
			end
			local nameY = tileSize + Tile.CAPTION
			table.insert(
				parts,
				s:New("TextLabel")({
					Name = "Name",
					Position = UDim2.fromOffset(0, nameY),
					Size = UDim2.new(1, 0, 0, NAME_H),
					BackgroundTransparency = 1,
					Text = if n.kind == "keystone" then `★ {name}` else name,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if n.kind == "keystone"
						then Theme.Brass.Bright
						elseif bought then Theme.Paper.Heading
						else Theme.Paper.TextMuted,
					TextTransparency = if rowDim then 0.4 else 0,
					TextTruncate = Enum.TextTruncate.AtEnd,
				})
			)
			local h = nameY + NAME_H
			if n.soon then
				-- owner 2026-12-16: a node whose effect has no code yet says so on the tree ("Wkrótce")
				table.insert(
					parts,
					s:New("TextLabel")({
						Name = "Soon",
						Position = UDim2.fromOffset(0, h),
						Size = UDim2.new(1, 0, 0, REASON_H),
						BackgroundTransparency = 1,
						Text = Text.get(use, "paths.error.soon"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Warning,
						TextTransparency = if rowDim then 0.4 else 0,
						TextTruncate = Enum.TextTruncate.AtEnd,
					})
				)
				h += REASON_H
			elseif n.inactiveKey then
				table.insert(
					parts,
					s:New("TextLabel")({
						Name = "Inactive",
						Position = UDim2.fromOffset(0, h),
						Size = UDim2.new(1, 0, 0, REASON_H),
						BackgroundTransparency = 1,
						Text = Text.get(use, n.inactiveKey),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Danger,
						TextTruncate = Enum.TextTruncate.AtEnd,
					})
				)
				h += REASON_H
			end
			return s:New("Frame")({
				Name = n.id,
				LayoutOrder = order,
				Size = UDim2.fromOffset(nodeW, h),
				BackgroundTransparency = 1,
				[Children] = parts,
			})
		end

		-- One row: an optional level column on the left (the trunk) or a level line above (a branch), the line through
		-- the middle, the nodes (a diamond between the two of a choice row), the keystone's drawback under it.
		local function rowWidget(row: TreeLayout.RowModel, accent: Color3, levelLeft: boolean, order: number): Instance
			local lit = false
			local items: { Instance } = {}
			for j, n in row.nodes do
				lit = lit or n.rank > 0
				if row.choice and j > 1 then
					table.insert(
						items,
						s:New("Frame")({
							Name = "Diamond",
							LayoutOrder = j * 2 - 1,
							Size = UDim2.fromOffset(DIAMOND, DIAMOND),
							Rotation = 45,
							BackgroundColor3 = accent,
							BackgroundTransparency = if row.dim then 0.6 else 0,
							BorderSizePixel = 0,
							ZIndex = 3,
						})
					)
				end
				table.insert(items, nodeWidget(n, row.dim, accent, j * 2))
			end
			local hasInactive = false
			for _, n in row.nodes do
				hasInactive = hasInactive or n.inactiveKey ~= nil or n.soon
			end
			local nodesH = tileSize + Tile.CAPTION + NAME_H + (if hasInactive then REASON_H else 0)
			local head = if levelLeft then 0 else ROW_HEAD
			local leftW = if levelLeft then LEVEL_W else 0
			local parts: { Instance } = {
				-- the line through the row (the trunk or the branch)
				s:New("Frame")({
					Name = "Line",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.new(0.5, leftW / 2, 0, 0),
					Size = UDim2.new(0, LINE, 1, 0),
					BackgroundColor3 = if lit then accent else Theme.Paper.Rule,
					BackgroundTransparency = if row.dim then 0.7 elseif lit then 0 else 0.35,
					BorderSizePixel = 0,
					ZIndex = 1,
				}),
				s:New("Frame")({
					Name = "Nodes",
					Position = UDim2.fromOffset(leftW, head),
					Size = UDim2.new(1, -leftW, 0, nodesH),
					BackgroundTransparency = 1,
					ZIndex = 2,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Center,
							VerticalAlignment = Enum.VerticalAlignment.Top,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 2),
						}),
						items :: any,
					},
				}),
			}
			local levelText = Text.get(use, "skills.tree2.lv", { level = row.level })
			if row.choice then
				levelText ..= " ◆"
			end
			if levelLeft then
				table.insert(
					parts,
					s:New("TextLabel")({
						Name = "Level",
						Position = UDim2.fromOffset(0, tileSize / 2 - 12),
						Size = UDim2.fromOffset(LEVEL_W, 24),
						BackgroundColor3 = Theme.Paper.Sunken,
						BackgroundTransparency = 0.3,
						Text = tostring(row.level),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if row.dim then Theme.Paper.TextMuted else Theme.Paper.Text,
						ZIndex = 2,
						[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					})
				)
			else
				table.insert(
					parts,
					s:New("TextLabel")({
						Name = "Level",
						Size = UDim2.new(1, 0, 0, ROW_HEAD),
						BackgroundTransparency = 1,
						Text = levelText,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextTransparency = if row.dim then 0.4 else 0,
						TextXAlignment = Enum.TextXAlignment.Left,
						ZIndex = 2,
					})
				)
			end
			local frame = s:New("Frame")({
				Name = `Row{row.index}`,
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, head + nodesH + GAP),
				BackgroundTransparency = 1,
				[Children] = parts,
			})
			-- the row's reason (muted) under the row; owner 2026-12-16 (little text on top): the keystone's drawback is
			-- the red line of its details, the tree shows only its gold frame
			local under: { Instance } = { frame }
			if row.reasonKey and not lit then
				local line = label(Text.get(use, row.reasonKey), Theme.Paper.TextMuted);
				(line :: any).Size = UDim2.fromScale(1, 0)
				table.insert(under, line)
			end
			if #under == 1 then
				return frame
			end
			for i, item in under do
				(item :: any).LayoutOrder = i
			end
			return s:New("Frame")({
				Name = `RowBlock{row.index}`,
				LayoutOrder = order,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
					under :: any,
				},
			})
		end

		local function stack(name: string, children: { Instance }, size: UDim2, extra: { [any]: any }?): Instance
			local props: { [any]: any } = {
				Name = name,
				Size = size,
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 0) }),
					children :: any,
				},
			}
			for k, v in (extra or {}) :: { [any]: any } do
				props[k] = v
			end
			return s:New("Frame")(props)
		end

		-- One branch column: its head (glyph, name, state, (i), "Choose branch") and its rows.
		local function column(
			dirView: any,
			def: any,
			c: TreeLayout.ColumnModel,
			accentHex: string,
			size: UDim2,
			order: number
		): Instance
			local accent = Theme.tint(accentHex)
			local info = branchInfo(dirView, def, c.id)
			local name = textOr(use, info.nameKey, c.id)
			local dirId = (if dirView then dirView.id else nil) or (if def then def.id else "")
			local headText, headChildren =
				headArt(UiArt.treeHead(classOf(def), dirId, c.id), `{info.glyph or "◆"} {name}`, name)
			local stateText = if c.main
				then Text.get(use, "skills.tree2.main")
				elseif c.state == "side" then Text.get(use, "skills.tree2.side")
				elseif c.state == "locked" then Text.get(use, "skills.tree2.locked")
				else nil
			local headParts: { Instance } = {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
				s:New("TextLabel")({
					Name = "Name",
					LayoutOrder = 1,
					BackgroundTransparency = 1,
					Size = UDim2.new(1, -26, 0, Theme.TextSize.Small + 4),
					Text = headText,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if c.main then Theme.readable(accentHex) else Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = headChildren :: any,
				}),
			}
			if stateText then
				table.insert(
					headParts,
					s:New("TextLabel")({
						Name = "State",
						LayoutOrder = 2,
						BackgroundTransparency = 1,
						Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 2),
						Text = stateText,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if c.main then Theme.Paper.Success else Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					})
				)
			end
			if c.pickable and Actions.HAS_CHOOSE_BRANCH then
				table.insert(
					headParts,
					Button(s, {
						LayoutOrder = 3,
						Size = UDim2.new(1, 0, 0, buttonH),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, "skills.tree2.choose"),
						OnClick = function()
							actions.chooseBranch(dirView.id, c.id)
						end,
					})
				)
			end
			local head = s:New("Frame")({
				Name = "Head",
				LayoutOrder = 0,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("Frame")({
						Name = "Lines",
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = headParts,
					}),
					if info.descKey and Locale.has(info.descKey)
						then InfoTip.new(s, {
							Text = Text.get(use, info.descKey),
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
						}) :: any
						else nil,
				} :: any,
			})
			local items: { Instance } = { head }
			for i, row in c.rows do
				table.insert(items, rowWidget(row, accent, false, i))
			end
			return stack(`Branch_{c.id}`, items, size, {
				LayoutOrder = order,
				BackgroundTransparency = if c.main then 0.85 else 0.6,
				BackgroundColor3 = if c.main then accent else Theme.Paper.Sunken,
				[Children] = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 0) }),
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = if c.main then Theme.Stroke.Normal else Theme.Stroke.Thin,
						Color = if c.main then accent else Theme.Paper.Border,
					}),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, 4),
						PaddingRight = UDim.new(0, 4),
					}),
					items :: any,
				},
			})
		end

		-- The whole tree of a direction: trunk, fork, branch columns (or one column with segments).
		local function treeOf(focus: TreeLayout.DirectionModel)
			local dirView, def = dirInfo(tree, focus.id)
			local accentHex = colorHex(dirView, def)
			local accent = Theme.tint(accentHex)
			local trunk: { Instance } = {}
			for i, row in focus.trunk do
				table.insert(trunk, rowWidget(row, accent, true, i))
			end
			add(stack("Trunk", trunk, UDim2.new(1, -8, 0, 0)))
			local cols = focus.columns
			if #cols == 0 then
				return
			end
			-- the fork: the trunk's line down into a bar over the columns' centres
			local shown: { TreeLayout.ColumnModel } = {}
			if model.narrow then
				for _, c in cols do
					if c.id == model.shownColumn then
						table.insert(shown, c)
					end
				end
			else
				shown = cols
			end
			local n = #shown
			local forkParts: { Instance } = {
				s:New("Frame")({
					Name = "Down",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.new(0.5, LEVEL_W / 2, 0, 0),
					Size = UDim2.fromOffset(LINE, 8),
					BackgroundColor3 = accent,
					BorderSizePixel = 0,
				}),
			}
			if n > 1 then
				table.insert(
					forkParts,
					s:New("Frame")({
						Name = "Bar",
						Position = UDim2.new(0.5 / n, 0, 0, 8),
						Size = UDim2.new(1 - 1 / n, 0, 0, LINE),
						BackgroundColor3 = accent,
						BorderSizePixel = 0,
					})
				)
			end
			for i = 1, n do
				table.insert(
					forkParts,
					s:New("Frame")({
						Name = `Stub{i}`,
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.new((i - 0.5) / n, 0, 0, 8),
						Size = UDim2.fromOffset(LINE, 10),
						BackgroundColor3 = accent,
						BorderSizePixel = 0,
					})
				)
			end
			add(s:New("Frame")({
				Name = "Fork",
				Size = UDim2.new(1, -8, 0, 18),
				BackgroundTransparency = 1,
				[Children] = forkParts,
			}))
			if model.narrow and #cols > 1 then
				-- the segment switch of the branches (touch targets of MinTouch)
				local segs: { Instance } = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 4),
					}),
				}
				for i, c in cols do
					local info = branchInfo(dirView, def, c.id)
					local on = c.id == model.shownColumn
					local segName = textOr(use, info.nameKey, c.id)
					local segText, segArt = headArt(
						UiArt.treeHead(classOf(def), focus.id, c.id),
						`{info.glyph or "◆"} {segName}`,
						segName
					)
					table.insert(
						segs,
						s:New("TextButton")({
							Name = `Seg_{c.id}`,
							LayoutOrder = i,
							Size = UDim2.new(1 / #cols, -4, 0, Theme.Size.MinTouch),
							AutoButtonColor = false,
							BackgroundColor3 = if on then Theme.Stone.Selected else Theme.Paper.Sunken,
							Text = segText,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if c.main
								then Theme.readable(accentHex)
								elseif on then Theme.Paper.Heading
								else Theme.Paper.TextMuted,
							TextTruncate = Enum.TextTruncate.AtEnd,
							[OnEvent("Activated")] = function()
								ctx.treeTab:set(c.id)
							end,
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								s:New("UIStroke")({
									ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
									Thickness = if on then Theme.Stroke.Normal else Theme.Stroke.Thin,
									Color = if c.main then accent else Theme.Paper.Border,
								}),
								segArt :: any,
							},
						})
					)
				end
				add(s:New("Frame")({
					Name = "Segments",
					Size = UDim2.new(1, -8, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					[Children] = segs,
				}))
			end
			local colItems: { Instance } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GAP),
				}),
			}
			for i, c in shown do
				table.insert(
					colItems,
					column(dirView, def, c, accentHex, UDim2.new(1 / n, -GAP * (n - 1) / n, 0, 0), i)
				)
			end
			add(s:New("Frame")({
				Name = "Branches",
				Size = UDim2.new(1, -8, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = colItems,
			}))
		end

		if model.mode == "pick" then
			-- the direction cards
			add(label(Text.get(use, "skills.tree2.pick"), Theme.Paper.Heading, Theme.Fonts.BodyBold))
			local cards: { Instance } = {
				s:New("UIListLayout")({
					FillDirection = if model.narrow then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GAP),
				}),
			}
			local count = math.max(1, #model.cards)
			local preview = use(ctx.treePreview)
			local chooseLevel = if type(tree.layout) == "table" and type(tree.layout.chooseLevel) == "number"
				then tree.layout.chooseLevel
				else 10
			for i, card in model.cards do
				local dirView, def = dirInfo(tree, card.id)
				local accentHex = colorHex(dirView, def)
				local nameKey = (dirView and dirView.nameKey) or (def and def.nameKey)
				local descKey = (dirView and dirView.descKey) or (def and def.descKey)
				local role = (dirView and dirView.role) or (def and def.role)
				local shortKey = if descKey then `{descKey}.short` else nil
				local on = preview == card.id
				local cardName = textOr(use, nameKey, card.id)
				local cardText, cardArt = headArt(UiArt.treeHead(classOf(def), card.id), cardName, cardName)
				local lines: { Instance } = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 8),
						PaddingBottom = UDim.new(0, 8),
						PaddingLeft = UDim.new(0, 10),
						PaddingRight = UDim.new(0, 28),
					}),
					s:New("TextLabel")({
						LayoutOrder = 1,
						BackgroundTransparency = 1,
						Size = UDim2.new(1, 0, 0, Theme.TextSize.Body + 4),
						Text = cardText,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.readable(accentHex),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = cardArt :: any,
					}),
				}
				if role then
					table.insert(
						lines,
						s:New("TextLabel")({
							LayoutOrder = 2,
							BackgroundTransparency = 1,
							Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 2),
							Text = textOr(use, `paths.role.{role}`, role),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.Label,
							TextXAlignment = Enum.TextXAlignment.Left,
						})
					)
				end
				if shortKey and Locale.has(shortKey) then
					local l = label(Text.get(use, shortKey), Theme.Paper.Text);
					(l :: any).LayoutOrder = 3
					(l :: any).Size = UDim2.fromScale(1, 0)
					table.insert(lines, l)
				end
				if card.locked then
					local l = label(
						if card.reasonKey
							then Text.get(use, card.reasonKey, { level = chooseLevel })
							else Text.get(use, "skills.tree2.fromLevel", { level = chooseLevel }),
						Theme.Paper.TextMuted,
						Theme.Fonts.BodyMedium
					);
					(l :: any).LayoutOrder = 4
					(l :: any).Size = UDim2.fromScale(1, 0)
					if card.reasonKey then
						-- the padlock left of the (wrapping) reason
						s:New("UIPadding")({ Parent = l, PaddingLeft = UDim.new(0, LOCK + 4) })
						lockIcon(UDim2.fromOffset(-(LOCK + 4), 0), Vector2.zero).Parent = l
					end
					table.insert(lines, l)
				end
				table.insert(
					cards,
					s:New("TextButton")({
						Name = card.id,
						LayoutOrder = i,
						Size = if model.narrow
							then UDim2.fromScale(1, 0)
							else UDim2.new(1 / count, -GAP * (count - 1) / count, 0, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						AutoButtonColor = false,
						BackgroundColor3 = if on then Theme.Paper.Raised else Theme.Paper.Sunken,
						Text = "",
						[OnEvent("Activated")] = function()
							ctx.treePreview:set(card.id)
							ctx.selected:set({ kind = "path", id = card.id })
						end,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							s:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = if on then Theme.Stroke.Thick else Theme.Stroke.Normal,
								Color = Theme.tint(accentHex),
								Transparency = if card.locked then 0.5 else 0,
							}),
							s:New("Frame")({
								Name = "Lines",
								Size = UDim2.fromScale(1, 0),
								AutomaticSize = Enum.AutomaticSize.Y,
								BackgroundTransparency = 1,
								[Children] = lines,
							}),
							if descKey and Locale.has(descKey)
								then InfoTip.new(s, {
									Text = Text.get(use, descKey),
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.new(1, -4, 0, 6),
								}) :: any
								else nil,
						} :: any,
					})
				)
			end
			add(s:New("Frame")({
				Name = "Cards",
				Size = UDim2.new(1, -8, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = cards,
			}))
			if model.focus then
				add(label(Text.get(use, "skills.tree2.firstPoint"), Theme.Paper.TextMuted, Theme.Fonts.BodyMedium))
				treeOf(model.focus)
			end
			return out
		end

		-- tree mode: the state line (direction, main branch, touch)
		local mainView, mainDef = dirInfo(tree, model.dir or "")
		local mainHex = colorHex(mainView, mainDef)
		local parts: { string } = {}
		local mainKey = (mainView and mainView.nameKey) or (mainDef and mainDef.nameKey)
		table.insert(
			parts,
			Text.get(use, "skills.tree2.dir", {
				name = `<font color="{Theme.readableHex(mainHex)}">{textOr(use, mainKey, model.dir or "")}</font>`,
			})
		)
		if model.branch then
			local info = branchInfo(mainView, mainDef, model.branch)
			table.insert(
				parts,
				Text.get(use, "skills.tree2.branch", { name = textOr(use, info.nameKey, model.branch) })
			)
		end
		if model.touch then
			local tView, tDef = dirInfo(tree, model.touch)
			local key = (tView and tView.nameKey) or (tDef and tDef.nameKey)
			table.insert(parts, Text.get(use, "skills.tree2.touch", { name = textOr(use, key, model.touch) }))
		end
		local stateLine = label(table.concat(parts, " · "), Theme.Paper.Heading, Theme.Fonts.BodyBold, true)
		add(s:New("Frame")({
			Name = "State",
			Size = UDim2.new(1, -8, 0, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				stateLine,
				InfoTip.new(s, {
					Text = Text.get(use, "skills.tree2.rules"),
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
				}),
			},
		}));
		(stateLine :: any).Size = UDim2.new(1, -30, 0, 0)
		if model.focus then
			treeOf(model.focus)
		end

		-- the other directions: bars that unfold their trunk
		for _, other in model.others do
			local dirView, def = dirInfo(tree, other.id)
			local hex = colorHex(dirView, def)
			local accent = Theme.tint(hex)
			local nameKey = (dirView and dirView.nameKey) or (def and def.nameKey)
			local tags: { string } = {}
			if other.touchRows and other.touchRows > 0 then
				local from = if type(tree.layout) == "table"
						and type(tree.layout.touch) == "table"
						and type(tree.layout.touch.fromRow) == "number"
					then tree.layout.touch.fromRow
					else 1
				table.insert(
					tags,
					Text.get(use, "skills.tree2.touchRows", { from = from, to = from + other.touchRows - 1 })
				)
			end
			if other.bridge then
				table.insert(tags, Text.get(use, "skills.tree2.bridge"))
			end
			local lockRoom = if other.locked then LOCK + 6 else 0
			local open = other.trunk ~= nil
			local id = other.id
			local barName = `{if open then "▼" else "▶"} {textOr(use, nameKey, id)}`
			local barText, barArt = headArt(UiArt.treeHead(classOf(def), id), barName, barName)
			add(s:New("TextButton")({
				Name = `Other_{id}`,
				Size = UDim2.new(1, -8, 0, tapH),
				AutoButtonColor = false,
				BackgroundColor3 = Theme.Paper.Sunken,
				BackgroundTransparency = 0.2,
				Text = "",
				[OnEvent("Activated")] = function()
					local now = table.clone(Fusion.peek(ctx.treeOpen))
					now[id] = not now[id]
					ctx.treeOpen:set(now)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("Frame")({
						Name = "Stripe",
						Size = UDim2.new(0, 6, 1, 0),
						BackgroundColor3 = accent,
						BackgroundTransparency = if other.locked then 0.5 else 0,
						BorderSizePixel = 0,
						[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
					s:New("TextLabel")({
						Name = "Name",
						Position = UDim2.fromOffset(14, 0),
						Size = UDim2.new(0.5, -14, 1, 0),
						BackgroundTransparency = 1,
						Text = barText,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if other.locked then Theme.Paper.TextMuted else Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = barArt :: any,
					}),
					s:New("TextLabel")({
						Name = "Tags",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -8 - lockRoom, 0, 0),
						Size = UDim2.new(0.5, -8 - lockRoom, 1, 0),
						BackgroundTransparency = 1,
						Text = table.concat(tags, " · "),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Success,
						TextXAlignment = Enum.TextXAlignment.Right,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					if other.locked then lockIcon(UDim2.new(1, -8, 0.5, 0), Vector2.new(1, 0.5)) else nil :: any,
				},
			}))
			if other.trunk then
				local rows: { Instance } = {}
				for i, row in other.trunk do
					table.insert(rows, rowWidget(row, accent, true, i))
				end
				add(stack(`OtherTrunk_{id}`, rows, UDim2.new(1, -8, 0, 0)))
			end
		end

		add(Button(s, {
			Size = UDim2.fromOffset(260, buttonH),
			TextSize = Theme.TextSize.Small,
			Variant = "ghost",
			Text = Text.get(use, "paths.resetAll"),
			OnClick = actions.resetAll,
		}))
		return out
	end)
end

return TreeTab
