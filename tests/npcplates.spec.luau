--!strict
-- Owner 2026-10-21 (Studio): the Portal Master stood with his back to the east gate and the city guard behind him showed
-- its plate over his head. Every NPC faces where its data says, and no other NPC's plate lines up behind it seen from
-- where a player talks to it (Logic/Nameplate.npcDistance: the guards' plates show only close by).

local Nameplate = require("../src/shared/Logic/Nameplate")
local Npcs = require("../src/shared/Data/Npcs")
local Town = require("../src/shared/Data/Town")
local TownGeom = require("../src/shared/Logic/TownGeom")
local T = require("./Test")

-- Where the camera looks from while a player talks to an NPC: the player a few studs in front, the camera behind.
local VIEW = 14
-- Two plates closer than this (degrees, seen from the camera) cover each other (a 280 px plate is ~15 degrees wide).
local APART = 10

local function angle(ax: number, az: number, bx: number, bz: number): number
	local la, lb = math.sqrt(ax * ax + az * az), math.sqrt(bx * bx + bz * bz)
	return math.deg(math.acos(math.clamp((ax * bx + az * bz) / (la * lb), -1, 1)))
end

T.describe("NPC places and plates (owner 2026-10-21)", function()
	T.it("puts the Portal Master in the Ring of the Waystones on the Rynek (owner 2026-12-17)", function()
		local def = assert(Npcs.get("portalmaster"))
		local rynek
		for _, q in Town.city.squares do
			if q.id == "rynek" then
				rynek = q
			end
		end
		assert(rynek, "no Rynek")
		T.expect(TownGeom.inPoly(rynek.poly, def.position.x, def.position.z)).toBe(true)
		T.expect((Town.npcSpot("portalmaster") :: any).at).toBe("kamienie")
	end)

	T.it("shows a guard's plate only close by", function()
		T.expect(Nameplate.npcDistance(true) < Nameplate.npcDistance(false)).toBe(true)
		T.expect(Nameplate.npcDistance(nil)).toBe(Nameplate.NPC_DISTANCE)
	end)

	T.it("lines up no plate behind an NPC seen from where a player talks to it", function()
		local bad: { string } = {}
		for _, a in Npcs.list do
			if a.decoration or a.body == "board" then
				continue
			end
			local fx, fz = TownGeom.front(a.facing)
			local vx, vz = a.position.x + fx * VIEW, a.position.z + fz * VIEW
			local ax, az = a.position.x - vx, a.position.z - vz
			local near = math.sqrt(ax * ax + az * az)
			for _, b in Npcs.list do
				if b == a or b.map ~= a.map or b.body == "board" then
					continue
				end
				local bx, bz = b.position.x - vx, b.position.z - vz
				local far = math.sqrt(bx * bx + bz * bz)
				if far > near and far <= Nameplate.npcDistance(b.decoration) and angle(ax, az, bx, bz) < APART then
					table.insert(bad, `{a.id} / {b.id}`)
				end
			end
		end
		T.expect(bad).toEqual({})
	end)

	T.it("keeps the guards off the line from the town street to the Portal Master", function()
		local def = assert(Npcs.get("portalmaster"))
		-- a player walking east to the gate along the street, the camera a dozen studs behind (R06, plan B: Ulica
		-- Kupiecka at z 57 from x 340 to the stone circle)
		local Z = 57
		for x = 340, 380, 4 do
			local ax, az = def.position.x - x, def.position.z - Z
			for _, id in { "guard1", "guard2" } do
				local guard = assert(Npcs.get(id))
				local gx, gz = guard.position.x - x, guard.position.z - Z
				T.expect({ id, x, angle(ax, az, gx, gz) >= 5 }).toEqual({ id, x, true })
			end
		end
	end)
end)

return nil
