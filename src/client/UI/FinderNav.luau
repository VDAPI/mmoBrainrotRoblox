--!strict
-- Audit 2026-12-15 (party finder, P1/P3): the ways into the board. Any screen (the dungeon gate, a map card, the
-- Invasion and world boss panels) calls FinderNav.open(kind?, targetId?): the party window opens on its "Parties" tab
-- with that target in the form. `Badge` is the "!" on the party button after a matching listing (FinderController);
-- opening the board clears it. FinderController sets the opener (WindowManager).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local scope = Fusion.scoped(Fusion)

local FinderNav = {}

export type Preset = { kind: string, id: string }

-- "!" on the party button: a listing for the player's level appeared.
FinderNav.Badge = scope:Value(false)
-- The tab the party window should show next (set by `open`, read and cleared by PartyWindow).
FinderNav.Tab = scope:Value(nil :: string?)
-- The target the form should start with (read and cleared by the board).
FinderNav.Preset = scope:Value(nil :: Preset?)

local opener: () -> () = function() end

function FinderNav.setOpener(fn: () -> ())
	opener = fn
end

-- Opens the party window on the board, optionally with a target for "Looking for a party here".
function FinderNav.open(kind: string?, targetId: string?)
	FinderNav.Preset:set(if kind and targetId then { kind = kind, id = targetId } else nil)
	FinderNav.Tab:set("finder")
	FinderNav.Badge:set(false)
	opener()
end

return FinderNav
