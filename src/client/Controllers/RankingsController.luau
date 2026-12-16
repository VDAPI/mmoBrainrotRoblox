--!strict
-- Rankings (S124, DESIGN-17 §5): registers the Rankings window (UI/Screens/RankingsWindow) for the HUD menu entry, the
-- key win_rankings (Data/Keybinds, default R) and the Hall of Fame board in the city (FameBoardController).

local RankingsWindow = require(script.Parent.Parent.UI.Screens.RankingsWindow)

local RankingsController = {
	Name = "RankingsController",
	Deps = { "WindowManager" },
}

local WindowManager: any
local Registry: any

function RankingsController.Open()
	WindowManager.Open("rankings")
end

function RankingsController.Init(registry)
	Registry = registry
	WindowManager = registry.Get("WindowManager")
	WindowManager.Register({
		id = "rankings",
		titleKey = "window.rankings.title",
		-- review 2026-11-10: 720 tall, so the board shows 5 rows under the podium PC opens (WorldLayout.rankings);
		-- powroty/rankingi: the week's card on the right (asked 960 x 720)
		size = WindowManager.Size("L"), -- HUD R02: was 900 x 720
		hotkey = Enum.KeyCode.R, -- a fallback: WindowManager follows the win_rankings action
		build = function(scope: any)
			-- AUD-postac2 (audyt postac-okno P6): a row opens the character's profile (PartyController, taken on use)
			return RankingsWindow(scope, {
				OpenProfile = function(userId: number, slot: string?)
					Registry.Get("PartyController").OpenProfile(userId, slot)
				end,
			})
		end,
	})
end

return RankingsController
