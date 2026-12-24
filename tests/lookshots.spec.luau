--!strict
-- Logic/LookShots: the camera of the look preview on every tab (docs/zespol/kreator/okno/OKNO.md, "Kamera").

local BodyLooks = require("../src/shared/Data/BodyLooks")
local LookShots = require("../src/shared/Logic/LookShots")
local T = require("./Test")

-- the standard figure: 5.46 studs, the soles 3 under the root, a head of 1.2 with 0.25 of hair over it
local STANDARD: LookShots.Figure = { head = 1.6, ground = -3, top = 2.46, scale = 1 }

T.describe("LookShots", function()
	T.it("has a shot for every tab, an unknown one falls back to the face", function()
		for _, tab in LookShots.CREATOR_TABS do
			T.expect({ tab, LookShots.SHOTS[tab] ~= nil }).toEqual({ tab, true })
		end
		T.expect(LookShots.get(nil)).toBe(LookShots.SHOTS.face)
		T.expect(LookShots.get("paint")).toBe(LookShots.SHOTS.face)
	end)

	T.it("shows what the table of OKNO.md says", function()
		for tab, height in { face = 2.4, hair = 2.8, beard = 2.6, extras = 2.6, body = 6.9 } do
			T.expect(LookShots.shown(LookShots.get(tab).distance)).toBeNear(height, 0.07)
		end
		T.expect(LookShots.yaw("face")).toBeNear(math.pi - math.rad(12), 1e-9)
	end)

	T.it("takes the outfit's headwear off on every tab but the whole figure's", function()
		for tab, bare in { face = true, hair = true, beard = true, extras = true, body = false, outfit = false } do
			T.expect({ tab, LookShots.bareHead(tab) }).toEqual({ tab, bare })
		end
	end)

	T.it("keeps the whole head in every head shot and the figure with its dais in the body shot", function()
		for _, tab in LookShots.CREATOR_TABS do
			local y, distance = LookShots.view(tab, STANDARD, 1)
			local half = LookShots.shown(distance) / 2
			T.expect({ tab, STANDARD.top + 0.02 <= y + half }).toEqual({ tab, true })
			if LookShots.get(tab).whole then
				T.expect(y - half).toBeNear(STANDARD.ground - LookShots.FLOOR, 1e-6)
			else
				T.expect({ tab, STANDARD.head - 0.6 > y - half }).toEqual({ tab, true })
			end
		end
	end)

	T.it("follows the head: higher with a taller figure, farther with a larger head or a narrow frame", function()
		local y, distance = LookShots.view("hair", STANDARD, 1)
		local tall = table.clone(STANDARD)
		tall.head += 0.5
		T.expect((LookShots.view("hair", tall, 1))).toBeNear(y + 0.5, 1e-9)
		local large = table.clone(STANDARD)
		large.scale = 1.15
		local _, back = LookShots.view("hair", large, 1)
		T.expect(back).toBeNear(distance * 1.15, 1e-9)
		local _, narrow = LookShots.view("hair", STANDARD, 0.7)
		T.expect(narrow).toBeNear(distance * LookShots.ASPECT / 0.7, 1e-9)
	end)

	T.it("the tallest figure still fits; a shorter one shows shorter", function()
		local top = 1 + BodyLooks.sliders[1].range
		local tall: LookShots.Figure = { head = 2.1, ground = -3.45, top = -3.45 + 5.46 * top + 0.2, scale = 1 }
		local y, distance = LookShots.view("body", tall, 1)
		T.expect(tall.top < y + LookShots.shown(distance) / 2).toBe(true)
		local short = table.clone(STANDARD)
		short.top -= 0.8
		local _, same = LookShots.view("body", short, 1)
		T.expect(same).toBe(LookShots.get("body").distance)
	end)

	T.it("keeps the hair and the soles clear of what stands over the frame (the phone's switch and buttons)", function()
		local cover: LookShots.Cover = { top = 0.21, bottom = 0.21 }
		for _, tab in LookShots.CREATOR_TABS do
			local y, distance = LookShots.view(tab, STANDARD, 1, cover)
			local shown = LookShots.shown(distance)
			T.expect({ tab, STANDARD.top <= y + shown / 2 - cover.top * shown + 1e-6 }).toEqual({ tab, true })
			if LookShots.get(tab).whole then
				T.expect(STANDARD.ground >= y - shown / 2 + cover.bottom * shown - 1e-6).toBe(true)
			end
		end
		-- the PC's buttons are lower than the dais: nothing changes
		local y, distance = LookShots.view("body", STANDARD, 1)
		local same, there = LookShots.view("body", STANDARD, 1, { top = 0, bottom = 0.09 })
		T.expect({ same, there }).toEqual({ y, distance })
	end)

	T.it("eases for 0.35 s and turns the short way round", function()
		T.expect(LookShots.ease(0)).toBe(0)
		T.expect(LookShots.ease(LookShots.TIME)).toBe(1)
		T.expect(LookShots.ease(10)).toBe(1)
		T.expect(LookShots.ease(LookShots.TIME / 2)).toBeNear(0.5, 1e-9)
		T.expect(LookShots.ease(LookShots.TIME / 10) < 0.05).toBe(true)
		T.expect(LookShots.turn(0.1, 2 * math.pi - 0.1, 1)).toBeNear(-0.1, 1e-9)
		T.expect(LookShots.turn(1, 2, 0.5)).toBeNear(1.5, 1e-9)
	end)
end)
