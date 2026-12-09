--!strict
-- W29 (docs/wyglad/STAN-W.md, W01 "Niedokończone"): the graphics level a device gets until the player picks one in the
-- menu (settings.qualityPicked). A touch-only device with a short side under Config.Graphics.phoneShortSide pixels is a
-- phone (low), a larger touch-only screen a tablet (medium); anything with a keyboard keeps the level, back to the
-- default when the level came from this pick on another device (settings.qualityByDevice; 2026-12-09: one session on a
-- phone or in Studio's phone emulator left the account on low for good, so the PC played without skill ribbons and
-- with a third of the particles). Pure.

local Config = require("../Config")

local AutoQuality = {}

-- The level to switch to, or nil to keep the current one (`current` = settings.quality, `byDevice` = it came from this
-- pick).
function AutoQuality.pick(touchOnly: boolean, shortSide: number, current: string?, byDevice: boolean?): string?
	local want = if not touchOnly
		then (if byDevice then Config.Graphics.default else nil)
		elseif shortSide < Config.Graphics.phoneShortSide then "low"
		else "medium"
	if want == nil or want == current then
		return nil
	end
	return want
end

return AutoQuality
