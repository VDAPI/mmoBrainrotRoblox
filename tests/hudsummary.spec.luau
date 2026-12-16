--!strict
-- HUD R02 uklad-2 (owner 2026-12-15, R02-PLAN §5): one summary of the default HUD on the screens the owner plays on.
-- PC 1920 x 1080, 1280 x 720 (at its own UI scale and at the 0.6 floor) and 1024 x 600, under Roblox's top bar 0, 36
-- and 58 px; phones 667 x 375 and 844 x 390 (Logic/PhoneHud.DEVICES). In each fight state nothing of the default HUD
-- meets anything else (the Auto button in the portrait's medallion by design, Logic/HudZones.INSIDE; overlays the
-- player opens are left out), the centre of the screen is empty and on PC the places add up to at most 30% of the
-- screen (the column's lane, the card slot, the bark and Roblox's chat estimate are not counted: they are empty
-- rooms, not drawn boxes). On a phone the M zone's transient lines (the target's effects, the cast line and the guide
-- while it has room) stand under the target frame by design and are left out of the centre check.

local HudBar = require("../src/shared/Logic/HudBar")
local HudStack = require("../src/shared/Logic/HudStack")
local HudZones = require("../src/shared/Logic/HudZones")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")

type Rect = HudZones.Rect

local PC = {
	{ name = "1920x1080", w = 1920, h = 1080 },
	{ name = "1280x720", w = 1280, h = 720 },
	{ name = "1280x720 at 0.6", w = 1280, h = 720, scale = 0.6 },
	{ name = "1024x600", w = 1024, h = 600 },
}
local BARS = { 0, 36, 58 }
local PHONES = { "667x375", "844x390" }

local FIGHTS: { HudZones.State } = {
	{ target = "monster", party = 4, column = { 200 } },
	{ bossBar = true, add = true, target = "monster", party = 4, column = { 200 } },
	{ target = "player", arena = "match", party = 2, column = { 140, 200 } },
	-- owner 2026-12-16: a full belt, its second row left of the minimap
	{ target = "monster", party = 4, column = { 200 }, pins = HudBar.BELT_MAX },
	{ target = "elite", party = 0, column = { 120, 160, 260 }, guide = true, waiting = 2 },
}

-- Places that are empty rooms or estimates, not drawn boxes: the column's lane (its elements are `stack.*`), the card
-- slot (one card at a time, bottom-aligned), the bark's slot and Roblox's chat estimate.
local ROOMS = table.freeze({ column = true, card = true, bark = true, chatEstimate = true } :: { [string]: boolean })

local function show(r: Rect): string
	return string.format("(%.0f,%.0f)-(%.0f,%.0f)", r.left, r.top, r.right, r.bottom)
end

local function layer(screen: { w: number, h: number, scale: number? }, bar: number): (number, number, number)
	if screen.scale then
		return screen.w / screen.scale, (screen.h - bar) / screen.scale, screen.scale
	end
	return HudZones.layer(screen.w, screen.h, false, bar)
end

T.describe("HUD R02 summary: the default HUD on the owner's screens (uklad-2)", function()
	T.it("PC: nothing meets, the centre is empty, a fight takes at most 30% of the screen", function()
		for _, screen in PC do
			for _, bar in BARS do
				local w, h, k = layer(screen, bar)
				local centre = { left = w * 0.3, top = h * 0.2, right = w * 0.7, bottom = h * 0.7 }
				for i, fight in FIGHTS do
					local state = table.clone(fight)
					state.scale = k
					local where = `{screen.name} bar {bar}, fight {i}`
					local list = HudZones.list(HudZones.pc(w, h, state))
					local area = 0
					for a = 1, #list do
						local p = list[a]
						if p.overlay then
							continue
						end
						local r = p.rect
						if r.left < -1e-6 or r.top < -1e-6 or r.right > w + 1e-6 or r.bottom > h + 1e-6 then
							error(`{where}: {p.name} {show(r)} leaves the layer`)
						end
						if HudStack.overlaps(r, centre) and p.name ~= "chatEstimate" then
							error(`{where}: {p.name} {show(r)} stands in the centre`)
						end
						if not ROOMS[p.name] then
							area += (r.right - r.left) * (r.bottom - r.top)
						end
						for b = a + 1, #list do
							local q = list[b]
							local inside = HudZones.INSIDE[p.name] == q.name or HudZones.INSIDE[q.name] == p.name
							local lane = (p.name == "column" and string.sub(q.name, 1, 6) == "stack.")
								or (q.name == "column" and string.sub(p.name, 1, 6) == "stack.")
							if not q.overlay and not inside and not lane and HudStack.overlaps(r, q.rect) then
								error(`{where}: {p.name} {show(r)} meets {q.name} {show(q.rect)}`)
							end
						end
					end
					T.expect({ where, area / (w * h) <= 0.3 }).toEqual({ where, true })
				end
			end
		end
	end)

	T.it("phones: nothing meets, nothing leaves the layer, the centre stays empty", function()
		local transient = table.freeze({ targetEffects = true, castBar = true, navBar = true } :: { [string]: boolean })
		for _, device in PhoneHud.DEVICES do
			if not table.find(PHONES, device.name) then
				continue
			end
			for _, bar in BARS do
				local w, h = PhoneHud.area(device, bar)
				local where = `{device.name} bar {bar}`
				local clashes, outside, faults = PhoneHud.problems(w, h)
				T.expect({ where, clashes, outside, faults }).toEqual({ where, {}, {}, {} })
				-- a phone's centre is narrower: the left column (portrait, effects row) and the right thumb take the sides
				local centre = { left = w * 0.38, top = h * 0.28, right = w * 0.62, bottom = h * 0.55 }
				for name, place in PhoneHud.places(w, h) do
					if not transient[name] and not place.stack then
						local r = PhoneHud.rect(place, w, h)
						if HudStack.overlaps(r, centre) then
							error(`{where}: {name} {show(r)} stands in the centre`)
						end
					end
				end
			end
		end
	end)
end)
