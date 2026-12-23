--!strict
-- "Cofnij" of the look picker (UI/Components/LookPicker; docs/zespol/kreator/okno/OKNO.md): the looks before the last
-- changes, newest last, at most LIMIT of them. A drag of a slider is one step: its changes carry the same `drag` name
-- and only the first one is kept until the drag ends (`release`) or another change comes. Pure.

local LookHistory = {}

LookHistory.LIMIT = 20

export type History<T> = {
	past: { T },
	drag: string?, -- the slider being dragged: its first value is in `past` already
}

function LookHistory.new<T>(): History<T>
	return { past = {}, drag = nil }
end

-- Keeps `before`, the value a change is about to replace.
function LookHistory.keep<T>(h: History<T>, before: T, drag: string?)
	if drag and h.drag == drag then
		return
	end
	h.drag = drag
	table.insert(h.past, before)
	if #h.past > LookHistory.LIMIT then
		table.remove(h.past, 1)
	end
end

-- The drag ended: the next one is a step of its own.
function LookHistory.release<T>(h: History<T>)
	h.drag = nil
end

-- The value before the last change (nil: nothing to undo).
function LookHistory.undo<T>(h: History<T>): T?
	h.drag = nil
	return table.remove(h.past)
end

return table.freeze(LookHistory)
