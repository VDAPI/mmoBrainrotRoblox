--!strict
-- Founding a guild at the Guild Master (DESIGN §19): name and tag with live validation (Logic/Guild), the
-- cost and level requirement shown red when unmet. The server re-checks everything, filters the text and
-- reserves the name and tag.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's window parts: the form
-- scrolls in the window (Window.Parts `Scroll`) and "Found the guild" is its pinned footer, so the button stays in
-- reach on a short screen.
-- 2026-12-15 (audyt-spolecznosc guild members P7): the banner is picked here already (the emblems and colours open at
-- guild level 1, a row each) and the preview shows the tag as it stands over the head, "[emblem TAG] Name" in the
-- banner's colour.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Window = require(script.Parent.Parent.Components.Window)

type Scope = Fusion.Scope<typeof(Fusion)>

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

local Rules = GuildSkills.Rules

local INPUT_ROW = 74 -- the box and the error line under it
local TAG_WIDTH = 170
local PREVIEW_WIDTH = 240
local PREVIEW_HEIGHT, PREVIEW_HEIGHT_PHONE = 262, 220
local BANNER, BANNER_PHONE = 150, 110
local TILE = 60 -- PC: an emblem or a colour (a phone: Theme.Size.MinTouch)
local FOUND = 240 -- the button

local function GuildFound(scope: Scope, onDone: () -> ()): Window.Parts
	local name = scope:Value("")
	local tag = scope:Value("")
	local busy = scope:Value(false)
	local compact = Fusion.peek(PhoneLayout.Compact)
	local tile = if compact then Theme.Size.MinTouch else TILE
	local banner = if compact then BANNER_PHONE else BANNER
	local emblem = scope:Value(GuildBanners.DEFAULT_EMBLEM)
	local colour = scope:Value(GuildBanners.DEFAULT_COLOUR)
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })

	local nameError = scope:Computed(function(use): string?
		local text = use(name)
		if text == "" then
			return nil
		end
		local ok, err = Guild.validateName(text)
		return if ok then nil else Text.get(use, err :: string, { min = Rules.nameMin, max = Rules.nameMax })
	end)
	local tagError = scope:Computed(function(use): string?
		local text = use(tag)
		if text == "" then
			return nil
		end
		local ok, err = Guild.validateTag(string.upper(text))
		return if ok then nil else Text.get(use, err :: string, { min = Rules.tagMin, max = Rules.tagMax })
	end)
	local levelOk = scope:Computed(function(use): boolean
		return (use(level) or 0) >= Rules.createLevel
	end)
	local goldOk = scope:Computed(function(use): boolean
		return (use(gold) or 0) >= Rules.createCost
	end)
	local canFound = scope:Computed(function(use): boolean
		return not use(busy)
			and use(name) ~= ""
			and use(tag) ~= ""
			and use(nameError) == nil
			and use(tagError) == nil
			and use(levelOk)
			and use(goldOk)
	end)

	-- why "Found the guild" is grey when the level and the gold are there (those stand at the left)
	local missing = scope:Computed(function(use): string
		if not (use(levelOk) and use(goldOk)) then
			return ""
		elseif use(name) == "" then
			return Text.get(use, "guild.found.needName")
		elseif use(nameError) then
			return use(nameError) :: string
		elseif use(tag) == "" then
			return Text.get(use, "guild.found.needTag")
		end
		return use(tagError) or ""
	end)

	local function requirement(
		order: number,
		key: string,
		args: { [string]: any },
		ok: Fusion.Computed<boolean>
	): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 24),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				return `{if use(ok) then "✓" else "×"}  {Text.get(use, key, args)}`
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Body,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(ok) then Theme.Paper.Success else Theme.Paper.Danger
			end),
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end

	local function found()
		if not Fusion.peek(canFound) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke(
				"GuildCreate",
				Fusion.peek(name),
				string.upper(Fusion.peek(tag)),
				Fusion.peek(emblem),
				Fusion.peek(colour)
			)
			busy:set(false)
			if ok then
				Sounds.play("success")
				Toast.push(Text.now("guild.founded.toast", { name = Fusion.peek(name) }), "success")
				onDone()
			else
				NetCall.fail(err)
			end
		end)
	end

	-- one row of choices (emblems or colours open at guild level 1)
	local function choices(order: number, list: { any }, selected: Fusion.Value<string>, isColour: boolean): Instance
		local buttons = {}
		for i, item in list do
			if item.level > 1 then
				continue
			end
			table.insert(
				buttons,
				scope:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.fromOffset(tile, tile),
					AutoButtonColor = false,
					BackgroundColor3 = if isColour then Theme.tint(item.hex) else Theme.Paper.Raised,
					Text = "",
					[OnEvent("Activated")] = function()
						selected:set(item.id)
					end,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						scope:New("UIStroke")({
							-- the button's border, not its (empty) text's: without it the mark never showed
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Thickness = 3,
							Color = Theme.Paper.Text,
							Transparency = scope:Computed(function(use): number
								return if use(selected) == item.id then 0 else 1
							end),
						}),
						(if isColour
							then nil
							else ArtIcon(scope, {
								AnchorPoint = Vector2.new(0.5, 0.5),
								Position = UDim2.fromScale(0.5, 0.5),
								Size = UDim2.fromScale(0.75, 0.75),
								Key = UiArt.banner(item.id),
								Glyph = "◆",
								GlyphColor = Theme.Paper.Heading,
								Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
							})) :: any,
					},
				})
			)
		end
		return scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, tile + 6),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 8),
				}),
				buttons :: any,
			},
		})
	end

	-- UI review 2: the banner and the name as others will see them, live on the right
	local bannerColour = scope:Computed(function(use): Color3
		return Theme.tint(GuildBanners.colour(use(colour)).hex)
	end)
	local preview = scope:New("Frame")({
		Name = "Preview",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(PREVIEW_WIDTH, if compact then PREVIEW_HEIGHT_PHONE else PREVIEW_HEIGHT),
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.35,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Paper.Rule,
				Thickness = 1,
			}),
			scope:New("Frame")({
				Name = "Banner",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 22),
				Size = UDim2.fromOffset(banner, banner),
				BackgroundColor3 = bannerColour,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					ArtIcon(scope, {
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.75, 0.75),
						Key = scope:Computed(function(use): string?
							return UiArt.banner(use(emblem))
						end),
						Glyph = "◆",
						GlyphColor = Theme.Paper.Surface,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Tag",
				Position = UDim2.fromOffset(10, 22 + banner + 10),
				Size = UDim2.new(1, -20, 0, 56),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local t = string.upper(use(tag))
					local n = use(name)
					return Text.get(use, "guild.found.preview", {
						tag = if t ~= "" then t else "TAG",
						name = if n ~= "" then n else Text.get(use, "guild.found.sample"),
					})
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body, -- the longest name fits a line
				TextColor3 = scope:Computed(function(use): Color3
					return Theme.mix(use(bannerColour), Theme.Paper.Text, 0.35) -- red and blue stay readable on the navy
				end),
				TextWrapped = true,
				TextYAlignment = Enum.TextYAlignment.Top,
			}),
		},
	})

	local form = {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
		-- 2026-10-21: one short line, where the tag shows behind the "i"
		InfoLine.new(scope, {
			LayoutOrder = 1,
			Text = Text.T(scope, "guild.found.intro"),
			Info = Text.T(scope, "guild.found.intro.info"),
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.TextMuted,
		}),
		scope:New("Frame")({
			Name = "Names",
			LayoutOrder = 2,
			Size = UDim2.new(1, 0, 0, INPUT_ROW),
			BackgroundTransparency = 1,
			[Children] = {
				TextInput(scope, {
					Size = UDim2.new(1, -(TAG_WIDTH + 8), 0, INPUT_ROW),
					Text = name,
					MaxLength = Rules.nameMax,
					Placeholder = Text.T(scope, "guild.found.name"),
					Error = nameError,
				}),
				TextInput(scope, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(TAG_WIDTH, INPUT_ROW),
					Text = tag,
					MaxLength = Rules.tagMax,
					Placeholder = Text.T(scope, "guild.found.tag"),
					Error = tagError,
				}),
			},
		}),
		scope:New("TextLabel")({
			LayoutOrder = 5,
			Size = UDim2.new(1, 0, 0, 22),
			BackgroundTransparency = 1,
			Text = Text.T(scope, "guild.found.banner"),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		choices(6, GuildBanners.EMBLEMS, emblem, false),
		choices(7, GuildBanners.COLOURS, colour, true),
	}
	local content = {
		scope:New("Frame")({
			Name = "Form",
			Size = UDim2.new(1, -(PREVIEW_WIDTH + 24), 0, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = form,
		}),
		preview,
	}
	return {
		Content = content,
		Scroll = true,
		-- UI review 2: what it takes stands beside the button, in sight on a phone too
		Footer = scope:New("Frame")({
			Name = "Actions",
			Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("Frame")({
					Name = "Needs",
					Size = UDim2.new(0.4, -Theme.Padding.Medium, 1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							VerticalAlignment = Enum.VerticalAlignment.Center,
						}),
						requirement(1, "guild.found.level", { level = Rules.createLevel }, levelOk),
						requirement(2, "guild.found.cost", { cost = Format.number(Rules.createCost) }, goldOk),
					},
				}),
				scope:New("TextLabel")({
					Name = "Missing",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -(FOUND + Theme.Padding.Medium), 0, 0),
					Size = UDim2.new(0.6, -(FOUND + Theme.Padding.Medium), 1, 0),
					BackgroundTransparency = 1,
					Text = missing,
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
				Button(scope, {
					Name = "Found",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(FOUND, Theme.Size.ButtonHeight),
					Variant = "primary",
					Text = Text.T(scope, "guild.found.button"),
					Disabled = scope:Computed(function(use): boolean
						return not use(canFound)
					end),
					OnClick = found,
				}),
			},
		}),
	}
end

return GuildFound
