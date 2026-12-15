--!strict
-- Founding a guild at the Guild Master (DESIGN §19): name and tag with live validation (Logic/Guild), the
-- cost and level requirement shown red when unmet. The server re-checks everything, filters the text and
-- reserves the name and tag.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's window parts: the form
-- scrolls in the window (Window.Parts `Scroll`) and "Found the guild" is its pinned footer, so the button stays in
-- reach on a short screen.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local Window = require(script.Parent.Parent.Components.Window)

type Scope = Fusion.Scope<typeof(Fusion)>

local Rules = GuildSkills.Rules

local function GuildFound(scope: Scope, onDone: () -> ()): Window.Parts
	local name = scope:Value("")
	local tag = scope:Value("")
	local busy = scope:Value(false)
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

	local function requirement(
		order: number,
		key: string,
		args: { [string]: any },
		ok: Fusion.Computed<boolean>
	): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
<<<<<<< HEAD
				return `{if use(ok) then "✓" else "×"}  {Text.get(use, key, args)}`
=======
				return `{if use(ok) then "✔" else "×"}  {Text.get(use, key, args)}`
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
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
			local ok, err = Net.Invoke("GuildCreate", Fusion.peek(name), string.upper(Fusion.peek(tag)))
			busy:set(false)
			if ok then
				Sounds.play("levelUp")
				Toast.push(Text.now("guild.founded.toast", { name = Fusion.peek(name) }), "success")
				onDone()
			else
				NetCall.fail(err)
			end
		end)
	end

	local content = {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
		-- 2026-10-21: one short line, where the tag shows behind the "i"
		InfoLine.new(scope, {
			LayoutOrder = 1,
			Text = Text.T(scope, "guild.found.intro"),
			Info = Text.T(scope, "guild.found.intro.info"),
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.TextMuted,
		}),
		TextInput(scope, {
			LayoutOrder = 2,
			Size = UDim2.new(1, 0, 0, 74),
			Text = name,
			MaxLength = Rules.nameMax,
			Placeholder = Text.T(scope, "guild.found.name"),
			Error = nameError,
		}),
		TextInput(scope, {
			LayoutOrder = 3,
			Size = UDim2.new(0.5, 0, 0, 74),
			Text = tag,
			MaxLength = Rules.tagMax,
			Placeholder = Text.T(scope, "guild.found.tag"),
			Error = tagError,
		}),
		scope:New("TextLabel")({
			LayoutOrder = 4,
			Size = UDim2.new(1, 0, 0, 30),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local t = string.upper(use(tag))
				local n = use(name)
				return if t ~= "" and n ~= "" then Text.get(use, "guild.found.preview", { tag = t, name = n }) else ""
			end),
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		requirement(5, "guild.found.level", { level = Rules.createLevel }, levelOk),
		requirement(6, "guild.found.cost", { cost = Format.number(Rules.createCost) }, goldOk),
	}
	return {
		Content = content,
		Scroll = true,
		Footer = Button(scope, {
			Name = "Found",
			Size = UDim2.fromOffset(240, Theme.Size.ButtonHeight),
			Variant = "primary",
			Text = Text.T(scope, "guild.found.button"),
			Disabled = scope:Computed(function(use): boolean
				return not use(canFound)
			end),
			OnClick = found,
		}),
	}
end

return GuildFound
