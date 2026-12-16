--!strict
-- HUD R02 (package telefon, audit R01 telefon P1 + P3): the phone's own jump button stands inside the skill arc on
-- every phone under every Roblox top bar, clear of every Logic/PhoneHud place, at the touch minimum and GAP_TOUCH
-- from the attack button; the arc's box holds its five skills; the page button's dots tell the other page's state.
local PhoneControls = require("../src/shared/Logic/PhoneControls")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")

local function centre(r: PhoneHud.Rect): (number, number, number)
	return (r.left + r.right) / 2, (r.top + r.bottom) / 2, (r.right - r.left) / 2
end

T.describe("Phone controls (HUD R02 telefon)", function()
	T.it("the jump button stands inside the arc, clear of everything, on every phone", function()
		for _, d in PhoneHud.DEVICES do
			for _, bar in { 0, 36, 58 } do
				local w, h = PhoneHud.area(d, bar)
				local where = `{d.name} bar {bar}`
				local places = PhoneHud.places(w, h)
				local jump = PhoneControls.jumpPlace(w, h)
				if places.jump then
					T.expect({ where, jump }).toEqual({ where, places.jump })
				end
				local jr = PhoneHud.rect(jump, w, h)
				-- inside the layer, out of the thumb zone, at least the right thumb's control size
				T.expect({ where, jr.left >= 0 and jr.top >= 0 and jr.right <= w and jr.bottom <= h }).toEqual({
					where,
					true,
				})
				T.expect({ where, PhoneHud.overlaps(jr, PhoneHud.thumb(w, h)) }).toEqual({ where, false })
				T.expect({ where, math.min(jump.w, jump.h) >= PhoneHud.CONTROL }).toEqual({ where, true })
				local jx, jy, jrad = centre(jr)
				for name, place in places do
					if name ~= "jump" then
						local r = PhoneHud.rect(place, w, h)
						T.expect({ where, name, PhoneHud.overlaps(jr, r) }).toEqual({ where, name, false })
						if place.round then
							local x, y, rad = centre(r)
							local gap = math.sqrt((x - jx) ^ 2 + (y - jy) ^ 2) - rad - jrad
							-- GAP_TOUCH from the attack button; the short arc's own skills keep 6.7 among themselves
							local least = if name == "attack" then PhoneHud.GAP_TOUCH - 0.01 else 6
							T.expect({ where, name, gap >= least }).toEqual({ where, name, true })
						end
					end
				end
			end
		end
	end)

	T.it("the arc's box holds its five skills from the corner", function()
		for _, d in PhoneHud.DEVICES do
			local w, h = PhoneHud.area(d)
			local bw, bh = PhoneControls.arcBox(w, h)
			local places = PhoneHud.places(w, h)
			for i = 1, PhoneControls.PAGE_SIZE do
				local p = places[`skill{i}`]
				T.expect(p.x + p.w <= bw and p.y + p.h <= bh).toBe(true)
			end
			T.expect(bw > 0 and bw < w / 2 and bh > 0 and bh < h).toBe(true)
		end
	end)

	T.it("the page button's dots show the other page's skills", function()
		local hotbar = { ["1"] = "firebolt", ["6"] = "firebolt", ["8"] = "nope" }
		local cooldowns = { cd = { firebolt = 110 }, gcd = 101 }
		-- page 0 shown: the dots are slots 6-10
		T.expect(PhoneControls.dots(hotbar, cooldowns, 100, 0)).toEqual({ "cooling", "empty", "empty", "empty", "empty" })
		local ready = PhoneControls.dots(hotbar, cooldowns, 120, 0)
		T.expect(ready).toEqual({ "ready", "empty", "empty", "empty", "empty" })
		T.expect(PhoneControls.readyCount(ready)).toBe(1)
		-- page 1 shown: the dots are slots 1-5; the global cooldown alone is no cooldown
		T.expect(PhoneControls.dots(hotbar, { gcd = 101 }, 100, 1)[1]).toBe("ready")
		T.expect(PhoneControls.dots(nil, nil, 0, 0)).toEqual({ "empty", "empty", "empty", "empty", "empty" })
	end)
end)
