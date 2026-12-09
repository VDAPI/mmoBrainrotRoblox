--!strict
-- S23: admin command metadata (Data/AdminCommands), argument validation (Logic/AdminArgs) and the test gear set
-- (Logic/DevPreset).

local AdminArgs = require("../src/shared/Logic/AdminArgs")
local AdminCommands = require("../src/shared/Data/AdminCommands")
local DevPreset = require("../src/shared/Logic/DevPreset")
local Items = require("../src/shared/Data/Items")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SPEC: { AdminArgs.Arg } = {
	{ name = "level", kind = "integer", min = 1, max = 100 },
	{ name = "mode", kind = "enum", options = { "on", "off" }, optional = true, default = "on" },
	{ name = "item", kind = "item", optional = true },
}

local function resolver(kind: string, value: string): boolean
	return kind == "item" and Items.get(value) ~= nil
end

describe("AdminArgs", function()
	it("accepts valid arguments and fills defaults", function()
		local ok, values = AdminArgs.validate(SPEC, { "50" }, resolver)
		expect(ok).toBe(true)
		expect(values).toEqual({ "50", "on" })
		ok, values = AdminArgs.validate(SPEC, { "1", "off", "sword1h_1" }, resolver)
		expect(ok).toBe(true)
		expect(values).toEqual({ "1", "off", "sword1h_1" })
	end)

	it("rejects bad numbers, ranges and options", function()
		local cases: { { args: { string }, key: string } } = {
			{ args = { "abc" }, key = "admin.args.number" },
			{ args = { "2.5" }, key = "admin.args.integer" },
			{ args = { "0" }, key = "admin.args.range" },
			{ args = { "101" }, key = "admin.args.range" },
			{ args = { "nan" }, key = "admin.args.number" },
			{ args = { "inf" }, key = "admin.args.number" },
			{ args = { "5", "maybe" }, key = "admin.args.option" },
			{ args = {}, key = "admin.args.missing" },
			{ args = { "5", "on", "sword1h_1", "x" }, key = "admin.args.tooMany" },
			{ args = { "5", "on", "no_such_item" }, key = "admin.args.unknown" },
			{ args = { string.rep("9", 65) }, key = "admin.args.tooLong" },
		}
		for _, case in cases do
			local ok, _, key = AdminArgs.validate(SPEC, case.args, resolver)
			expect(ok).toBe(false)
			expect(key).toBe(case.key)
		end
	end)

	it("sanitizes remote arguments", function()
		expect(AdminArgs.sanitize({ "a", 5, "c" })).toEqual({ "a", "5", "c" })
		expect(AdminArgs.sanitize("nope")).toBeNil()
		expect(AdminArgs.sanitize({ 1, 2, 3, 4, 5, 6, 7, 8, 9 })).toBeNil()
		expect(AdminArgs.sanitize({ { "nested" } })).toBeNil()
		expect(AdminArgs.sanitize({ string.rep("x", 65) })).toBeNil()
		expect(AdminArgs.sanitize({ [2] = "gap" })).toBeNil()
		expect(AdminArgs.sanitize({ 0 / 0 })).toBeNil()
	end)

	it("parses console lines", function()
		local name, args = AdminArgs.parseLine("/LVL  50 ")
		expect(name).toBe("lvl")
		expect(args).toEqual({ "50" })
		name, args = AdminArgs.parseLine("give sword1h_1 3")
		expect(name).toBe("give")
		expect(args).toEqual({ "sword1h_1", "3" })
		expect((AdminArgs.parseLine("   "))).toBeNil()
	end)
end)

describe("AdminCommands", function()
	it("have unique names, known categories and usage texts in both languages", function()
		local seen: { [string]: boolean } = {}
		for _, def in AdminCommands.list do
			expect(seen[def.name]).toBeNil()
			seen[def.name] = true
			expect(table.find(AdminCommands.CATEGORIES, def.category) ~= nil).toBe(true)
			expect(def.usageKey).toBe(`admin.usage.{def.name}`)
			expect(type((pl :: any)[def.usageKey])).toBe("string")
			expect(type((en :: any)[def.usageKey])).toBe("string")
		end
	end)

	it("have well-formed argument schemas", function()
		for _, def in AdminCommands.list do
			local optionalSeen = false
			expect(#def.args <= AdminArgs.MAX_ARGS).toBe(true)
			for _, arg in def.args do
				expect(table.find(AdminCommands.KINDS, arg.kind) ~= nil).toBe(true)
				if arg.kind == "enum" then
					expect(arg.options ~= nil and #(arg.options :: { string }) > 0).toBe(true)
					if arg.default then
						expect(table.find(arg.options :: { string }, arg.default) ~= nil).toBe(true)
					end
				end
				if arg.min and arg.max then
					expect(arg.min <= arg.max).toBe(true)
				end
				-- required arguments never follow optional ones
				if arg.optional or arg.default then
					optionalSeen = true
				else
					expect(optionalSeen).toBe(false)
				end
			end
		end
	end)

	it("mark destructive commands as dangerous", function()
		for _, name in { "wipe", "killall", "rebuild" } do
			expect(assert(AdminCommands.get(name), name).danger).toBe(true)
		end
		local guild = assert(AdminCommands.get("guild"), "guild")
		expect(AdminCommands.isDangerous(guild, { "disband" })).toBe(true)
		expect(AdminCommands.isDangerous(guild, { "info" })).toBe(false)
		local auction = assert(AdminCommands.get("auction"), "auction")
		expect(AdminCommands.isDangerous(auction, { "expireall" })).toBe(true)
		expect(AdminCommands.isDangerous(auction, { "list" })).toBe(false)
	end)

	it("keep every command of the old chat list", function()
		for _, name in
			{
				"help",
				"gold",
				"shards",
				"wipe",
				"lvl",
				"exp",
				"give",
				"tp",
				"spawn",
				"quest",
				"guild",
				"perf",
				"town",
				"daytime",
				"leash",
				"die",
				"arrive",
				"anim",
			}
		do
			expect(AdminCommands.get(name) ~= nil).toBe(true)
		end
	end)
end)

describe("S138 path commands", function()
	it("/path is gone with the main path; /node, /pathmax, /resetskills and /skillreset stay", function()
		local pl = require("../src/shared/Data/Localization/pl") :: any
		local en = require("../src/shared/Data/Localization/en") :: any
		expect(AdminCommands.get("path")).toBeNil()
		expect(pl["admin.usage.path"]).toBeNil()
		expect(en["admin.usage.path"]).toBeNil()
		for _, name in { "node", "pathmax", "resetskills", "skillreset", "bp", "buildset" } do
			expect(AdminCommands.get(name) ~= nil).toBe(true)
		end
	end)
end)

-- 2026-12-09: the owner gives a tester VIP, shards or a pass in Roblox Player: the economy grants end with an optional
-- player of this server (the caller without one); /vip takes the player in its second argument ("month" keeps YYYYMM).
describe("Economy grants for another player (2026-12-09)", function()
	it("end with an optional player argument and say so in both languages", function()
		for _, name in { "gold", "shards", "setgold", "setshards", "premium" } do
			local def = assert(AdminCommands.get(name), name)
			local last = def.args[#def.args]
			expect({ name, last.kind, last.optional }).toEqual({ name, "player", true })
		end
		local vip = assert(AdminCommands.get("vip"), "vip")
		expect({ vip.args[2].name, vip.args[2].optional }).toEqual({ "value", true })
		for _, name in { "gold", "shards", "setgold", "setshards", "premium", "vip" } do
			local key = `admin.usage.{name}`
			expect({ key, string.find((pl :: any)[key], "[gracz]", 1, true) ~= nil }).toEqual({ key, true })
			expect({ key, string.find((en :: any)[key], "[player]", 1, true) ~= nil }).toEqual({ key, true })
		end
	end)
end)

describe("S101b /companion", function()
	it("has its entry, its usage in both languages and its implementation", function()
		local def = assert(AdminCommands.get("companion"), "companion")
		expect(def.category).toBe("quests")
		expect(def.args[1].options).toEqual({ "info", "reset" })
		expect(def.args[2].kind).toBe("player")
		expect(type((pl :: any)["admin.usage.companion"])).toBe("string")
		expect(type((en :: any)["admin.usage.companion"])).toBe("string")
		local fs = require("@lune/fs")
		local source = fs.readFile("src/server/Admin/Quests.luau")
		expect(string.find(source, "commands.companion = function", 1, true) ~= nil).toBe(true)
	end)
end)

describe("Studio review 2026-10-21: /ui", function()
	it("opens windows and shows an item's tooltip on the admin's client, nothing for players", function()
		local def = assert(AdminCommands.get("ui"), "ui")
		expect(def.category).toBe("perf")
		expect(def.args[1].options).toEqual({ "list", "open", "close", "tooltip" })
		for _, key in { "admin.usage.ui", "admin.ui.list", "admin.ui.ok", "admin.ui.unknown" } do
			expect(type((pl :: any)[key])).toBe("string")
			expect(type((en :: any)[key])).toBe("string")
		end
		local fs = require("@lune/fs")
		local server = fs.readFile("src/server/Admin/Perf.luau")
		expect(string.find(server, "commands.ui = function", 1, true) ~= nil).toBe(true)
		expect(string.find(server, 'Net.Fire(player, "AdminClient", "ui"', 1, true) ~= nil).toBe(true)
		local client = fs.readFile("src/client/Controllers/UiDevController.luau")
		expect(string.find(client, 'action ~= "ui"', 1, true) ~= nil).toBe(true)
		-- the Studio MCP call is installed for admins only
		expect(string.find(client, 'player:GetAttribute("Admin") == true', 1, true) ~= nil).toBe(true)
		expect(string.find(client, 'fn.Name = "UiCall"', 1, true) ~= nil).toBe(true)
		local windows = fs.readFile("src/client/Controllers/WindowManager.luau")
		expect(string.find(windows, "function WindowManager.Ids()", 1, true) ~= nil).toBe(true)
	end)
end)

describe("S102 /scene and /quest info", function()
	it("has its entries, the usage in both languages and the implementation", function()
		local scene = assert(AdminCommands.get("scene"), "scene")
		expect(scene.category).toBe("quests")
		expect(scene.args[1].options).toEqual({ "play", "list", "reset" })
		local quest = assert(AdminCommands.get("quest"), "quest")
		expect(table.find(quest.args[1].options, "info") ~= nil).toBe(true)
		for _, key in
			{ "admin.usage.scene", "admin.quest.info", "admin.scene.line", "admin.scene.done", "admin.scene.unknown" }
		do
			expect(type((pl :: any)[key])).toBe("string")
			expect(type((en :: any)[key])).toBe("string")
		end
		local fs = require("@lune/fs")
		local source = fs.readFile("src/server/Admin/Quests.luau")
		expect(string.find(source, "commands.scene = function", 1, true) ~= nil).toBe(true)
		expect(string.find(source, 'args[1] == "info"', 1, true) ~= nil).toBe(true)
	end)
end)

describe("S119 /icons ui and /icongrid ui", function()
	it("has the new values, the texts in both languages and the implementation", function()
		local icons = assert(AdminCommands.get("icons"), "icons")
		expect(table.find(icons.args[1].options, "ui") ~= nil).toBe(true)
		local grid = assert(AdminCommands.get("icongrid"), "icongrid")
		expect(table.find(grid.args[1].options, "ui") ~= nil).toBe(true)
		for _, key in { "admin.icons.ui", "admin.icons.uiClient", "admin.usage.icons", "admin.usage.icongrid" } do
			expect(type((pl :: any)[key])).toBe("string")
			expect(type((en :: any)[key])).toBe("string")
		end
		expect(string.find((pl :: any)["admin.usage.icongrid"], "ui <atlas>", 1, true) ~= nil).toBe(true)
		local fs = require("@lune/fs")
		local source = fs.readFile("src/server/Admin/Items.luau")
		expect(string.find(source, 'mode == "ui"', 1, true) ~= nil).toBe(true)
		local client = fs.readFile("src/client/Controllers/IconController.luau")
		expect(string.find(client, "openUiGrid", 1, true) ~= nil).toBe(true)
	end)
end)

describe("DevPreset", function()
	it("gives every class a full usable set at several levels", function()
		for _, class in { "Warrior", "Hunter", "Mage", "Cleric" } do
			for _, level in { 1, 7, 50, 100 } do
				local set = DevPreset.pick(class, level)
				local slots: { [string]: boolean } = {}
				for _, piece in set do
					local def = assert(Items.get(piece.id), piece.id)
					expect(def.level <= level).toBe(true)
					expect(def.classes == nil or table.find(def.classes, class) ~= nil).toBe(true)
					slots[piece.slot] = true
				end
				for _, slot in { "weapon", "helmet", "armor", "gloves", "boots", "necklace", "ring1", "ring2" } do
					expect(slots[slot]).toBe(true)
				end
			end
		end
	end)
end)
