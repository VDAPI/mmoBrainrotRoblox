--!strict
-- Wiki data exporter (S34, docs/WIKI.md §5): build(opts) -> { files = { [path]: text }, stats }. Pure: no file
-- system here (the CLI tools/wikidump.luau reads and writes, tests call build directly). Paths are relative to the
-- repository root: wiki/src/data/<file>.json, wiki/src/data/types.ts, wiki/src/styles/tokens.data.css,
-- docs/PRZEDMIOTY.md and (S82) wiki/test-fixtures/planner.json (the planner test paths, never in wiki/src/data).
--
-- opts.rolls     Monte Carlo rolls per monster variant (loot) and per pool and rarity (bonus frequency)
-- opts.only      { file names }: build only these JSON files (+ what they need), no derived files
-- opts.exists    path -> boolean (feature detection)
-- opts.readText  path -> text? (S37: server layouts and UI/MapSketch.luau read as text, never required)
-- opts.git       { commit, date } of the data (the CLI asks git; "unknown" without it)

local Activities = require("@self/Activities")
local ArenaWiki = require("@self/Arena")
local Basics = require("@self/Basics")
local Bosses = require("@self/Bosses")
local ClassLooks = require("@self/ClassLooks")
local Clean = require("@self/Clean")
local Crafting = require("@self/Crafting")
local Features = require("@self/Features")
local Items = require("@self/Items")
local ItemsMd = require("@self/ItemsMd")
local Json = require("@self/Json")
local Leak = require("@self/Leak")
local Monsters = require("@self/Monsters")
local Mounts = require("@self/Mounts")
local Names = require("@self/Names")
local Places = require("@self/Places")
local Premium = require("@self/Premium")
local Quests = require("@self/Quests")
local Rankings = require("@self/Rankings")
local Schema = require("@self/Schema")
local Search = require("@self/Search")
local Skills = require("@self/Skills")
local TokensCss = require("@self/TokensCss")
local Travel = require("@self/Travel")
local TypesTs = require("@self/TypesTs")
local Upgrade = require("@self/Upgrade")
local Visibility = require("@self/Visibility")
local World = require("@self/World")

local WikiDump = {}

Schema.file(
	"meta",
	Schema.rec("MetaFile", {
		schemaVersion = "int",
		dataCommit = "string",
		dataDate = "string",
		dataHash = "string",
		features = Schema.map("bool"),
		counts = Schema.map("int"),
		rolls = "int",
	})
)

WikiDump.SCHEMA_VERSION = 1
WikiDump.DEFAULT_ROLLS = 100000
WikiDump.DATA_DIR = "wiki/src/data"
WikiDump.TYPES_PATH = "wiki/src/data/types.ts"
WikiDump.TOKENS_PATH = "wiki/src/styles/tokens.data.css"
WikiDump.ITEMS_MD_PATH = "docs/PRZEDMIOTY.md"
WikiDump.PLANNER_FIXTURE_PATH = "wiki/test-fixtures/planner.json"

export type Opts = {
	rolls: number?,
	only: { string }?,
	exists: ((path: string) -> boolean)?,
	readText: ((path: string) -> string?)?,
	git: { commit: string, date: string }?,
}

export type Result = {
	files: { [string]: string },
	stats: { { file: string, bytes: number, records: number } },
	missing: { string },
	warnings: { string },
	data: { [string]: any },
}

-- Builders in dependency order: monsters and bosses fill ctx.drops / ctx.bossDrops before items.
local ORDER: { { name: string, fn: (ctx: any) -> any } } = {
	{ name = "rarities", fn = Basics.rarities },
	{ name = "elements", fn = Basics.elements },
	{ name = "classes", fn = Basics.classes },
	{ name = "stats", fn = Basics.stats },
	{ name = "progression", fn = Basics.progression },
	{ name = "mechanics", fn = Basics.mechanics },
	{ name = "titles", fn = Basics.titles },
	{ name = "blessings", fn = Basics.blessings },
	{ name = "cosmetics", fn = Basics.cosmetics },
	{ name = "classlooks", fn = ClassLooks.build }, -- S132: class looks (after classes and cosmetics)
	{ name = "fish", fn = Basics.fish },
	{ name = "gather", fn = Basics.gather },
	{ name = "recipes", fn = Basics.recipes },
	{ name = "monsters", fn = Monsters.build },
	{ name = "bosses", fn = Bosses.build },
	{ name = "maps", fn = World.maps },
	{ name = "areas", fn = World.areas },
	{ name = "caves", fn = World.caves },
	{ name = "portals", fn = World.portals },
	{ name = "npcs", fn = World.npcs },
	{ name = "shops", fn = World.shops },
	{ name = "quests", fn = Quests.build },
	{ name = "mounts", fn = Mounts.build }, -- S97 (after bosses and quests)
	{ name = "pets", fn = Activities.pets }, -- 2026-12-27: levels, bonuses, treats
	{ name = "cauldron", fn = Activities.cauldron }, -- 2026-12-27: the Cauldron of Experiments, no recipe
	{ name = "grounds", fn = Activities.grounds }, -- 2026-12-27: party grounds and wild herds
	{ name = "travel", fn = Travel.travel }, -- 2026-12-28: wagon stops and teleport stones
	{ name = "calendar", fn = Travel.calendar }, -- 2026-12-28: the Wanderer's Calendar
	{ name = "clock", fn = Travel.clock }, -- 2026-12-28: starts of the world events and the world boss
	{ name = "bounty", fn = Travel.bounty }, -- 2026-12-28: the killer's brand and the wanted poster
	{ name = "skills", fn = Skills.build },
	{ name = "upgrade", fn = Upgrade.build },
	{ name = "crafting", fn = Crafting.build },
	{ name = "bonuses", fn = Items.bonuses },
	{ name = "items", fn = Items.build },
	{ name = "icons", fn = Items.icons },
	{ name = "search", fn = Search.build },
	{ name = "mapsearch", fn = Places.mapsearch },
	{ name = "premium", fn = Premium.build },
	{ name = "arena", fn = ArenaWiki.build }, -- S131: the arena and the PvP events (Data/Arena, Data/ScheduledEvents)
	{ name = "rankings", fn = Rankings.build }, -- S125: the placeholder (tools/rankings_fetch fills it in the workflow)
}

-- Files a file needs built first (for opts.only).
local NEEDS: { [string]: { string } } = {
	items = { "monsters", "bosses", "shops", "quests", "crafting" },
	search = { "items", "monsters", "bosses", "maps", "areas", "caves", "npcs", "quests", "skills", "classes" },
}

local function recordsOf(v: any): number
	if type(v) ~= "table" then
		return 0
	end
	local best = 0
	for _, value in v do
		if type(value) == "table" then
			local n = #value
			if n == 0 then
				for _ in value do
					n += 1
				end
			end
			best = math.max(best, n)
		end
	end
	return best
end

-- FNV-1a 32-bit of a text as 8 hex digits (deterministic fingerprint, not security).
function WikiDump.hash(text: string): string
	local h = 2166136261
	for i = 1, #text do
		h = bit32.bxor(h, string.byte(text, i))
		-- h x 16777619 (= 2^24 + 403) mod 2^32 without losing precision.
		h = (bit32.lshift(h, 24) + h * 403) % 4294967296
	end
	return string.format("%08x", h)
end

-- meta.json without the commit and date (what --check compares: the commit of the data cannot be in itself).
function WikiDump.comparable(path: string, text: string): string
	if string.sub(path, -9) ~= "meta.json" then
		return text
	end
	local out = string.gsub(text, '"dataCommit": "[^"]*"', '"dataCommit": ""')
	out = string.gsub(out, '"dataDate": "[^"]*"', '"dataDate": ""')
	return out
end

function WikiDump.build(opts: Opts?): Result
	local o: Opts = opts or {}
	Names.reset()
	Basics.registerEnums()
	Items.registerEnums()
	local features = Features.detect(o.exists or function(_path: string): boolean
		return false
	end)
	local ctx: any = {
		rolls = o.rolls or WikiDump.DEFAULT_ROLLS,
		features = features,
		readText = o.readText,
		warnings = {},
		data = {},
		drops = {},
		bossDrops = {},
	}
	ctx.hidden = Visibility.collect()
	ctx.hiddenPaths = Visibility.collectPaths() -- S82: path ids only (they may equal NPC, shop or quest ids)

	local wanted: { [string]: boolean }? = nil
	if o.only then
		local set: { [string]: boolean } = {}
		local function want(name: string)
			if set[name] then
				return
			end
			set[name] = true
			for _, dep in NEEDS[name] or {} do
				want(dep)
			end
		end
		for _, name in o.only do
			want(name)
		end
		wanted = set
	end

	for _, step in ORDER do
		if not wanted or wanted[step.name] then
			local value = step.fn(ctx)
			if value ~= nil then
				ctx.data[step.name] = Clean.clean(value, step.name)
			end
		end
	end

	-- meta.json: commit of the data, features, counts. No "now" timestamp (two runs give the same bytes).
	local counts = {}
	for name, value in ctx.data do
		counts[name] = recordsOf(value)
	end
	local featureNames = {}
	for _, name in Clean.keys(features) do
		featureNames[name] = features[name]
	end
	-- Fingerprint of every other data file (the commit cannot name itself: see docs/WIKI.md "Decyzje").
	local hashInput = {}
	for _, name in Clean.keys(ctx.data) do
		table.insert(hashInput, name .. "\n" .. Json.file(Clean.clean(ctx.data[name], name)))
	end
	ctx.data.meta = {
		schemaVersion = WikiDump.SCHEMA_VERSION,
		dataHash = WikiDump.hash(table.concat(hashInput, "\n")),
		dataCommit = if o.git then o.git.commit else "unknown",
		dataDate = if o.git then o.git.date else "unknown",
		features = featureNames,
		counts = counts,
		rolls = ctx.rolls,
	}

	local files: { [string]: string } = {}
	local stats = {}
	local errors = {}
	for _, name in Clean.keys(ctx.data) do
		local root = Schema.files[name]
		assert(root, `WikiDump: no schema for {name}`)
		for _, e in Schema.check(ctx.data[name], root, name) do
			table.insert(errors, e)
		end
		local path = `{WikiDump.DATA_DIR}/{name}.json`
		files[path] = Json.file(ctx.data[name])
		table.insert(stats, { file = path, bytes = #files[path], records = counts[name] or 1 })
	end
	if #errors > 0 then
		error("WikiDump: output does not match the schema:\n  " .. table.concat(errors, "\n  "), 0)
	end
	local leaks = Leak.scanKeys(files)
	if #leaks > 0 then
		error("WikiDump: forbidden keys in the output:\n  " .. table.concat(leaks, "\n  "), 0)
	end

	if not o.only then
		files[WikiDump.TYPES_PATH] = TypesTs.generate()
		files[WikiDump.TOKENS_PATH] = TokensCss.generate(ctx)
		files[WikiDump.ITEMS_MD_PATH] = ItemsMd.generate(ctx)
		-- S82: the planner test file (tests/fixtures/paths.luau through the skills export's own records)
		local fixture = Clean.clean(Skills.plannerFixture(), "planner")
		local fixtureErrors = Schema.check(fixture, Skills.PlannerFixture, "planner")
		if #fixtureErrors > 0 then
			error("WikiDump: planner fixture does not match the schema:\n  " .. table.concat(fixtureErrors, "\n  "), 0)
		end
		files[WikiDump.PLANNER_FIXTURE_PATH] = Json.file(fixture)
		for _, path in
			{ WikiDump.TYPES_PATH, WikiDump.TOKENS_PATH, WikiDump.ITEMS_MD_PATH, WikiDump.PLANNER_FIXTURE_PATH }
		do
			table.insert(stats, { file = path, bytes = #files[path], records = 0 })
		end
		local fixtureLeaks = Leak.scanKeys({ [WikiDump.PLANNER_FIXTURE_PATH] = files[WikiDump.PLANNER_FIXTURE_PATH] })
		if #fixtureLeaks > 0 then
			error("WikiDump: forbidden keys in the planner fixture:\n  " .. table.concat(fixtureLeaks, "\n  "), 0)
		end
	end
	table.sort(stats, function(a, b)
		return a.file < b.file
	end)
	return { files = files, stats = stats, missing = Names.missingList(), warnings = ctx.warnings, data = ctx.data }
end

return WikiDump
