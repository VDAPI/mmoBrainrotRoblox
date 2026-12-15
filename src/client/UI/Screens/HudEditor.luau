--!strict
-- HUD R02 (owner 2026-12-15: "elementy przesuwne, da się różne rzeczy usuwać, zmniejszać, zwiększać"): the
-- "Układ HUD" mode where the player moves, hides and scales every HUD element (package `dostosowanie`,
-- docs/zespol/hud/R02-PLAN.md §5). Entry points (the ☰ menu, Settings) call `HudEditor.open()`.
-- This file is the shared entry; the editor itself is filled in by the package.

local HudEditor = {}

local opened = false
local listeners: { (boolean) -> () } = {}

local function emit()
	for _, fn in listeners do
		task.spawn(fn, opened)
	end
end

-- Opens the layout mode (does nothing while it is already open).
function HudEditor.open()
	if opened then
		return
	end
	opened = true
	emit()
end

function HudEditor.close()
	if not opened then
		return
	end
	opened = false
	emit()
end

function HudEditor.isOpen(): boolean
	return opened
end

-- `fn(open)` after every change; returns a function that stops listening.
function HudEditor.onChanged(fn: (boolean) -> ()): () -> ()
	table.insert(listeners, fn)
	return function()
		local i = table.find(listeners, fn)
		if i then
			table.remove(listeners, i)
		end
	end
end

return HudEditor
