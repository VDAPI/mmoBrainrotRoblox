--!strict
-- 2026-12-16 (Studio Play: "[Fusion] 'UIStroke.Color' expected a 'Color3' type, but got a 'nil' type"): the colour
-- tables of UI/Theme built by `hexes` have Capitalised keys (Theme.Accent.Base), so a lower-case key
-- (Theme.Accent.base) is nil at run time and luau-lsp does not see it (the tables are typed { [string]: Color3 }).

local fs = require("@lune/fs")

local T = require("./Test")

local describe, it, expect = T.describe, T.it, T.expect

local TABLES = {
	"Paper",
	"Iron",
	"Brass",
	"Resource",
	"Zone",
	"ZoneText",
	"FishBoard",
	"Medal",
	"Plate",
	"Chat",
	"Glyph",
	"Mark",
	"Announce",
	"Pvp",
	"ItemTip",
	"Wood",
	"Stone",
	"Accent",
	"ItemTipDelta",
	"Upgrade",
	"Badge",
	"Glow",
	"Slot",
	"Neutral",
}

local function walk(dir: string, out: { string })
	for _, name in fs.readDir(dir) do
		local full = dir .. "/" .. name
		if fs.isDir(full) then
			walk(full, out)
		elseif string.sub(name, -5) == ".luau" then
			table.insert(out, full)
		end
	end
end

describe("Theme colour keys", function()
	it("no Theme.<colour table>.<lower-case key> in src/client", function()
		local files = {}
		walk("src/client", files)
		local bad = {}
		for _, file in files do
			local source = fs.readFile(file)
			for _, name in TABLES do
				for key in string.gmatch(source, "Theme%." .. name .. "%.(%l%w*)") do
					table.insert(bad, `{file}: Theme.{name}.{key}`)
				end
			end
		end
		expect(table.concat(bad, "\n")).toBe("")
	end)
end)
