--!strict
-- Owner 2026-12-09 ("Ucina niektóre napisy i są ... w tytułach menu"): a label that grows with its text
-- (AutomaticSize X) and cuts it at its end (TextTruncate) showed "…" although its text fitted. Roblox sizes such a
-- label from its text at the unscaled size and rounds it, so under the UI scale (UI/Scale) the drawn text can need a
-- pixel more than its box (Roblox's own rounding bug, devforum "UIScale breaks/cuts off text, and still has
-- TextFits = true", reopened by Roblox in 2025), and before a font has loaded it measures with the default font.
-- A label that should show its whole line takes its width from here instead: TextService:GetTextBoundsAsync measures
-- the line in the label's own font (the call waits for the font), once per text, font and size, plus SLACK; until the
-- answer is in, Logic/TextCaps' estimate, which is generous on purpose, times ESTIMATE.
--
--   Size = scope:Computed(function(use) return UDim2.new(0, TextMeasure.width(use, use(text), font, size), 1, 0) end)
--
-- A label in a horizontal row keeps its UIFlexItem Shrink and TextTruncate: only a line that really does not fit its
-- row ends in "…".

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)

local TextMeasure = {}

-- Virtual pixels a measured line gets on top of its width: the rounding under every UI scale and the font's hinting.
TextMeasure.SLACK = 6
-- The estimate (until the measure is in) over TextCaps' width: Merriweather's heavy titles run about 8% wider than it.
TextMeasure.ESTIMATE = 1.15

local scope = Fusion.scoped(Fusion)
local measured: { [string]: Fusion.Value<number?> } = {}

local function keyOf(text: string, font: Font, size: number): string
	return `{font.Family}|{font.Weight.Name}|{font.Style.Name}|{size}|{text}`
end

-- The measured width of the line (nil until TextService answers); asks once per text, font and size.
local function widthValue(text: string, font: Font, size: number): Fusion.Value<number?>
	local key = keyOf(text, font, size)
	local value = measured[key]
	if value then
		return value
	end
	local created: Fusion.Value<number?> = scope:Value(nil :: number?)
	measured[key] = created
	-- deferred: a Computed that asks must not see the value change while it runs
	task.defer(function()
		local params = Instance.new("GetTextBoundsParams")
		params.Text = text
		params.Font = font
		params.Size = size
		params.Width = 100000
		local ok, bounds = pcall(function(): Vector2
			return TextService:GetTextBoundsAsync(params)
		end)
		if ok then
			created:set(bounds.X)
		end
	end)
	return created
end

-- The width (virtual pixels, SLACK included) a one-line label needs to show `text` whole in `font` at `size`.
function TextMeasure.width(use: Fusion.Use, text: string, font: Font, size: number): number
	-- a text not loaded yet (nil from a Computed) measures as empty instead of erroring in GetTextBoundsParams
	if type(text) ~= "string" or text == "" or typeof(font) ~= "Font" or type(size) ~= "number" then
		return 0
	end
	local exact = use(widthValue(text, font, size))
	local width = exact or TextCaps.width(TextCaps.plain(text), size) * TextMeasure.ESTIMATE
	return math.ceil(width) + TextMeasure.SLACK
end

-- The largest text size from `size` down to `min` at which the line fits `room` (virtual pixels), for a title or a
-- button that should rather shrink a little than end in "…"; `min` when even that does not fit.
function TextMeasure.fitSize(use: Fusion.Use, text: string, font: Font, size: number, min: number, room: number): number
	local need = TextMeasure.width(use, text, font, size)
	if need <= room or need <= 0 then
		return size
	end
	return math.max(min, math.floor(size * room / need))
end

return TextMeasure
