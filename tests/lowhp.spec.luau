--!strict
-- S134f: low health warning (Logic/LowHp).
local Config = require("../src/shared/Config")
local LowHp = require("../src/shared/Logic/LowHp")
local T = require("./Test")

local cfg = Config.LowHp

T.describe("LowHp.state", function()
	T.it("turns on below 30 % and stays off above", function()
		T.expect((LowHp.state(29, 100, false, cfg))).toBe(true)
		T.expect((LowHp.state(31, 100, false, cfg))).toBe(false)
		T.expect((LowHp.state(30, 100, false, cfg))).toBe(false)
	end)

	T.it("does not turn off between 30 and 35 % (hysteresis), turns off above 35 %", function()
		T.expect((LowHp.state(31, 100, true, cfg))).toBe(true)
		T.expect((LowHp.state(35, 100, true, cfg))).toBe(true)
		T.expect((LowHp.state(36, 100, true, cfg))).toBe(false)
	end)

	T.it("intensity grows from 0 at 30 % to 1 at 14 % and below", function()
		local _, at30 = LowHp.state(30, 100, true, cfg)
		local _, at22 = LowHp.state(22, 100, true, cfg)
		local _, at14 = LowHp.state(14, 100, true, cfg)
		local _, at1 = LowHp.state(1, 100, true, cfg)
		T.expect(at30).toBeNear(0)
		T.expect(at22).toBeNear(0.5)
		T.expect(at14).toBeNear(1)
		T.expect(at1).toBe(1)
	end)

	T.it("is off when dead or without max HP", function()
		T.expect((LowHp.state(0, 100, true, cfg))).toBe(false)
		T.expect((LowHp.state(10, 0, true, cfg))).toBe(false)
		T.expect((LowHp.state(nil, 100, false, cfg))).toBe(false)
	end)
end)

T.describe("LowHp.beatInterval", function()
	T.it("stays within [beatFast, beatSlow] and shortens with intensity", function()
		local previous = math.huge
		for step = 0, 10 do
			local interval = LowHp.beatInterval(step / 10, cfg)
			T.expect(interval).toBeBetween(cfg.beatFast, cfg.beatSlow)
			T.expect(interval < previous).toBe(true)
			previous = interval
		end
		T.expect(LowHp.beatInterval(0, cfg)).toBeNear(cfg.beatSlow)
		T.expect(LowHp.beatInterval(1, cfg)).toBeNear(cfg.beatFast)
	end)
end)
