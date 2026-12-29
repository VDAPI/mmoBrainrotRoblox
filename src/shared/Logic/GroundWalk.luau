--!strict
-- What ends a walk to a clicked spot, and what may not take it over (owner 2026-12-29: "if I click somewhere it should
-- go there, but WASD resets it"). Pure: ClickMoveController asks every frame, TargetController before it picks a target
-- by itself.
--   * The movement keys / the joystick end it for good and cancel what is left of the walk ("halt").
--   * A run to an enemy the player chose gives its own MoveTo: the walk ends without a halt ("stop").
--   * A monster that attacks, or the next one after a kill, never takes the walk over: fighting back waits for its end.

local GroundWalk = {}

export type Seen = {
	moving: boolean, -- the movement keys or the joystick are held
	approaching: boolean, -- the character runs to a selected enemy
}

function GroundWalk.ends(seen: Seen): "halt" | "stop" | nil
	if seen.moving then
		return "halt"
	elseif seen.approaching then
		return "stop"
	end
	return nil
end

-- Whether the targeting may pick an enemy by itself now (auto target: fighting back, the next one after a kill).
function GroundWalk.mayPick(walking: boolean, moving: boolean): boolean
	return not walking and not moving
end

return GroundWalk
