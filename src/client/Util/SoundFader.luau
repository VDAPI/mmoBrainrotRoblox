--!strict
-- A looped sound whose volume is walked towards a target frame by frame (AmbienceController, MusicController). A tween
-- runs on while the file is still loading, so a loop heard for the first time used to break in at full volume; here
-- the fade waits for the sound. Silent = paused, so a loop that comes back goes on from where it was.

local SoundFader = {}

export type Fader = {
	sound: Sound,
	gain: number,
	target: number,
	speed: number, -- volume per second of the running fade
	left: number, -- seconds the running fade still has
	begun: boolean,
	anywhere: boolean, -- starts at a random place of the loop (its first bird or drip is not heard at every start)
	silentAt: number?, -- os.clock() when it fell silent (nil while heard)
}

function SoundFader.new(sound: Sound, anywhere: boolean): Fader
	sound.Looped = true
	sound.Volume = 0
	return {
		sound = sound,
		gain = 0,
		target = 0,
		speed = 0,
		left = 0,
		begun = false,
		anywhere = anywhere,
		silentAt = os.clock(),
	}
end

-- Fades to `target` over `seconds`. A longer fade already on its way keeps its time: small corrections of the target
-- (a step further along a passage) do not cut it short.
function SoundFader.to(f: Fader, target: number, seconds: number)
	if math.abs(target - f.target) < 0.001 then
		return
	end
	f.target = target
	f.left = math.max(seconds, f.left, 0.05)
	f.speed = math.abs(target - f.gain) / f.left
	if target > 0 then
		f.silentAt = nil
	end
end

function SoundFader.step(f: Fader, dt: number)
	local sound = f.sound
	if f.target > 0 and not sound.IsPlaying then
		if not sound.IsLoaded then
			return
		end
		if f.begun then
			sound:Resume()
		else
			f.begun = true
			if f.anywhere then
				sound.TimePosition = math.random() * sound.TimeLength
			end
			sound:Play()
		end
	end
	if f.gain ~= f.target then
		f.left = math.max(f.left - dt, 0)
		local by = f.speed * dt
		local gap = f.target - f.gain
		f.gain = if math.abs(gap) <= by or f.left <= 0 then f.target else f.gain + math.sign(gap) * by
		sound.Volume = f.gain
	end
	if f.gain <= 0 and f.target <= 0 and not f.silentAt then
		f.silentAt = os.clock()
		sound:Pause()
	end
end

return SoundFader
