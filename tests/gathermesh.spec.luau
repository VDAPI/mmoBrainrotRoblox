--!strict
-- Owner 2026-12-07: Blender meshes of ore veins and herbs take colours and materials from the look by piece role
-- (Logic/GatherMesh).

local GatherLooks = require("../src/shared/Data/GatherLooks")
local GatherMesh = require("../src/shared/Logic/GatherMesh")
local GatherNodes = require("../src/shared/Data/GatherNodes")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local KINDS = {
	"vein_copper",
	"vein_iron",
	"vein_silver",
	"vein_mithril",
	"vein_adamantite",
	"bush_meadowsweet",
	"bush_nightshade",
	"bush_moonpetal",
	"bush_firebloom",
	"bush_frostleaf",
}

local function isHex(v: string): boolean
	return string.match(v, "^#%x%x%x%x%x%x$") ~= nil
end

describe("GatherMesh", function()
	it("parses piece names into role and number", function()
		local role, n = GatherMesh.parse("rock_1")
		expect(role).toBe("rock")
		expect(n).toBe(1)
		role, n = GatherMesh.parse("vein_7.001")
		expect(role).toBe("vein")
		expect(n).toBe(7)
		role, n = GatherMesh.parse("Glint")
		expect(role).toBe("glint")
		expect(n).toBe(0)
	end)

	it("resolves every role of every ore and herb kind", function()
		for _, kindId in KINDS do
			local category = GatherMesh.category(kindId)
			expect(category ~= nil).toBe(true)
			local roles = GatherMesh.ROLES[category :: any]
			for _, role in roles do
				local style = GatherMesh.style(kindId, role)
				expect(style ~= nil).toBe(true)
				local st = style :: GatherMesh.Style
				expect(isHex(st.color)).toBe(true)
				expect(type(st.material)).toBe("string")
				expect(st.transparency >= 0 and st.transparency < 1).toBe(true)
				expect(st.neon).toBe(st.material == "Neon")
				if category == "herb" then
					expect(st.solid).toBe(false)
				end
			end
			-- the primary role is solid on ores
			local primary = GatherMesh.style(kindId, GatherMesh.PRIMARY[category :: any]) :: GatherMesh.Style
			expect(primary.solid).toBe(category == "ore")
		end
	end)

	it("covers every ore and herb node kind", function()
		for _, kind in GatherNodes.list do
			if kind.category ~= "fishing" then
				expect(table.find(KINDS, kind.id) ~= nil).toBe(true)
			end
		end
	end)

	it("drops unknown roles and kinds", function()
		expect(GatherMesh.style("vein_copper", "petal")).toBe(nil)
		expect(GatherMesh.style("bush_frostleaf", "rock")).toBe(nil)
		expect(GatherMesh.style("vein_copper", "")).toBe(nil)
		expect(GatherMesh.style("nope", "rock")).toBe(nil)
		expect(GatherMesh.category("nope")).toBe(nil)
	end)

	it("shades side rocks darker and makes glints neon", function()
		local look = GatherLooks.get("vein_copper")
		assert(look and look.kind == "ore", "copper is an ore")
		local rock = GatherMesh.style("vein_copper", "rock") :: GatherMesh.Style
		local side = GatherMesh.style("vein_copper", "side") :: GatherMesh.Style
		expect(rock.color).toBe(look.ore.rock.color)
		expect(side.color ~= rock.color).toBe(true)
		expect(side.solid).toBe(true)
		expect((GatherMesh.style("vein_copper", "glint") :: GatherMesh.Style).material).toBe("Neon")
	end)
end)
