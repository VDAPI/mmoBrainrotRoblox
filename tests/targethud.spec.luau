--!strict
-- HUD R02 hud.cel: the target frame's rows, the boss bar's parts, ranks, phase marks, the enrage clock and the cast
-- line's fill (Logic/TargetHud), checked against the zones they stand in (Logic/HudZones, Logic/PhoneHud).

local Bosses = require("../src/shared/Data/Bosses")
local HudZones = require("../src/shared/Logic/HudZones")
local PhoneHud = require("../src/shared/Logic/PhoneHud")
local T = require("./Test")
local TargetHud = require("../src/shared/Logic/TargetHud")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

type Box = TargetHud.Box

local function inside(b: Box, w: number, h: number)
	T.expect(b.x >= 0).toBe(true)
	T.expect(b.y >= 0).toBe(true)
	T.expect(b.x + b.w <= w).toBe(true)
	T.expect(b.y + b.h <= h).toBe(true)
end

local function apart(a: Box, b: Box)
	local overlap = a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h
	T.expect(overlap).toBe(false)
end

T.describe("TargetHud", function()
	T.it("lays a full frame's rows inside PC's target place and the tablet's and phone's frames", function()
		local sizes = {
			{ w = HudZones.FRAME_PC.target.w, h = HudZones.FRAME_PC.target.h },
			{ w = HudZones.TARGET.w, h = HudZones.TARGET.h },
			{ w = PhoneHud.TARGET_WIDTH, h = 68 },
		}
		for _, size in sizes do
			local f = TargetHud.frame(size.w, size.h)
			T.expect(f.low).toBe(false)
			for _, part in { f.medal, f.name, f.bar, f.cast } do
				inside(part, size.w, size.h)
			end
			apart(f.medal, f.name)
			apart(f.name, f.bar)
			apart(f.bar, f.cast)
			-- text rows tall enough for 13 px text (>= 12 px at 1080p)
			T.expect(f.cast.h >= 15).toBe(true)
			T.expect(f.bar.h >= 15).toBe(true)
		end
	end)

	T.it("keeps an Elite's More off the HP bar and the fought one's name (PC, tablet, phone)", function()
		for _, size in
			{
				{ w = HudZones.FRAME_PC.target.w, h = HudZones.FRAME_PC.target.h },
				{ w = HudZones.TARGET.w, h = HudZones.TARGET.h },
				{ w = PhoneHud.TARGET_WIDTH, h = 68 },
			}
		do
			local f = TargetHud.frame(size.w, size.h)
			local more = TargetHud.more(f, 56) -- "Więcej ›"
			inside(more, size.w, size.h)
			apart(more, f.bar)
			apart(more, f.name)
			local aggroW = TargetHud.aggroMax(f, more)
			apart(more, { x = f.cast.x + f.cast.w - aggroW, y = f.cast.y, w = aggroW, h = f.cast.h })
			T.expect(aggroW >= 40).toBe(true) -- the swords and "You"
			T.expect(TargetHud.aggroMax(f, TargetHud.more(f, 0))).toBe(f.cast.w)
		end
		local add = TargetHud.frame(HudZones.ADD_FRAME.w, HudZones.ADD_FRAME.h)
		T.expect(TargetHud.more(add, 56).w).toBe(0) -- no free row in the low frame
	end)

	T.it("draws the add frame under the boss bar as a low frame with the cast over its name row", function()
		local a = HudZones.ADD_FRAME
		local f = TargetHud.frame(a.w, a.h)
		T.expect(f.low).toBe(true)
		T.expect(f.plaque).toBe(false)
		inside(f.medal, a.w, a.h)
		inside(f.bar, a.w, a.h)
		apart(f.name, f.bar)
		T.expect(f.cast.y).toBe(f.name.y)
	end)

	T.it("draws a phone's line under the boss strip as one row, the name beside the bar", function()
		for _, w in { 220, 296, 400 } do
			local h = PhoneHud.BOSS.target
			local f = TargetHud.frame(w, h)
			T.expect(f.low).toBe(true)
			inside(f.name, w, h)
			inside(f.bar, w, h)
			T.expect(f.name.x + f.name.w <= f.bar.x).toBe(true)
			local level = assert(f.level, "no level disc")
			inside(level, w, h)
			apart(f.medal, level)
			apart(level, f.name)
			if f.share then
				inside(f.share, w, h)
				apart(f.share, f.bar)
			end
		end
	end)

	T.it("keeps the boss bar's parts inside its 612 x 96 place", function()
		local b = HudZones.BOSS_BAR
		local l = TargetHud.bossBar(b.w, b.h)
		for _, part in { l.medal, l.clock, l.plate, l.name, l.bar, l.cast, l.limit } do
			inside(part, b.w, b.h)
		end
		apart(l.medal, l.name)
		apart(l.clock, l.bar)
		apart(l.name, l.bar)
		apart(l.bar, l.cast)
		apart(l.clock, l.limit)
	end)

	T.it("gives a frame its rank from the variant, PvP and the level cap", function()
		T.expect(TargetHud.rank("normal", false, false, false)).toBe("normal")
		T.expect(TargetHud.rank("elite", false, false, false)).toBe("elite")
		T.expect(TargetHud.rank("elite2", false, false, false)).toBe("elite2")
		T.expect(TargetHud.rank("boss", false, false, false)).toBe("boss")
		T.expect(TargetHud.rank("elite", false, false, true)).toBe("locked")
		T.expect(TargetHud.rank(nil, true, true, false)).toBe("pvp")
		T.expect(TargetHud.rank(nil, true, false, false)).toBe("normal")
		T.expect(TargetHud.tagKey("normal")).toBeNil()
		for _, rank in { "elite", "elite2", "boss", "pvp" } do
			local key = TargetHud.tagKey(rank :: any) :: string
			T.expect(pl[key] ~= nil and en[key] ~= nil).toBe(true)
		end
	end)

	T.it("writes the distance only past the longest basic attack", function()
		T.expect(TargetHud.far(10)).toBe(false)
		T.expect(TargetHud.far(TargetHud.FAR)).toBe(false)
		T.expect(TargetHud.far(TargetHud.FAR + 1)).toBe(true)
	end)

	T.it("marks the passed phase thresholds dark and the next one bright", function()
		local marks = TargetHud.phaseMarks({ 0.7, 0.35 }, 0.5)
		T.expect(marks[1].passed).toBe(true)
		T.expect(marks[1].next).toBe(false)
		T.expect(marks[2].passed).toBe(false)
		T.expect(marks[2].next).toBe(true)
		local full = TargetHud.phaseMarks({ 0.7, 0.35 }, 1)
		T.expect(full[1].next).toBe(true)
		T.expect(full[2].next).toBe(false)
		local low = TargetHud.phaseMarks({ 0.7, 0.35 }, 0.1)
		T.expect(low[1].next or low[2].next).toBe(false)
		-- every dungeon boss has thresholds the bar can draw
		for _, def in Bosses.list do
			for _, at in def.phases do
				T.expect(at).toBeBetween(0.01, 0.99)
			end
		end
	end)

	T.it("counts the enrage, then the first fury pulse, then the pulses", function()
		local now = 1000
		local before = TargetHud.clock({ enrageAt = 1072, enraged = false, furyPulses = 0, nextFury = 1132 }, now)
		T.expect(before.mode).toBe("enrage")
		T.expect(before.seconds).toBe(72)
		local enraged = TargetHud.clock({ enrageAt = 990, enraged = true, furyPulses = 0, nextFury = 1042 }, now)
		T.expect(enraged.mode).toBe("fury")
		T.expect(enraged.seconds).toBe(42)
		local pulse = TargetHud.clock({ enraged = true, furyPulses = 3, nextFury = 1004 }, now)
		T.expect(pulse.mode).toBe("pulse")
		T.expect(pulse.pulses).toBe(3)
		T.expect(pulse.seconds).toBe(4)
		T.expect(TargetHud.clock(nil, now).mode).toBe("none")
		-- a world boss (no fury): nothing after the enrage
		T.expect(TargetHud.clock({ enraged = true, furyPulses = 0 }, now).mode).toBe("none")
		T.expect(TargetHud.clock({ enrageAt = 900, enraged = false }, now).seconds).toBe(0)
	end)

	T.it("colours a running-out time", function()
		T.expect(TargetHud.warn(30)).toBe("danger")
		T.expect(TargetHud.warn(60)).toBe("danger")
		T.expect(TargetHud.warn(120)).toBe("warn")
		T.expect(TargetHud.warn(600)).toBe("none")
	end)

	T.it("fills a cast by its time and a channel by the damage dealt", function()
		local share, left = TargetHud.castShare({ start = 10, seconds = 4 }, 11)
		T.expect(share).toBeNear(0.25)
		T.expect(left).toBeNear(3)
		share, left = TargetHud.castShare({ start = 10, seconds = 4 }, 20)
		T.expect(share).toBe(1)
		T.expect(left).toBe(0)
		share, left = TargetHud.castShare({ endsAt = 105, need = 0.1, done = 0.05 }, 100)
		T.expect(share).toBeNear(0.5)
		T.expect(left).toBeNear(5)
		share, left = TargetHud.castShare(nil, 0)
		T.expect(share).toBe(0)
		T.expect(left).toBe(0)
	end)
end)
