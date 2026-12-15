--!strict
-- Contract board on the plaza (DESIGN §20). S99 (§3.3) / S134k: over everything the hunting contracts' block (the
-- counts to take, active and finished, the Hunter's Marks, "Accept all" / "Hand in all"); owner 2026-11-10 (UI plan E,
-- Logic/WorldLayout.questBoard): a Section (boardHunt: open on PC, folded on a phone) with the board's rule and the
-- "next contract from level N" line behind its (i).
-- Powroty 2026-12-15 (audit "3 z 5 + Skrzynia dnia"): under it the same "Zlecenia dnia" body as the window
-- (UI/Screens/DailyWindow, tabs Dzień / Tydzień, the streak and the chest), with the board's second swap of the day
-- (`Board`). The contracts pay at once and the chest opens anywhere, so nothing here has to be collected any more.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ContractActions = require(script.Parent.Parent.ContractActions)
local DailyWindow = require(script.Parent.DailyWindow)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local NpcPresence = require(script.Parent.Parent.NpcPresence)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local Button = require(script.Parent.Parent.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local QuestText = require(script.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local Section = require(script.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)
local Device = require(script.Parent.Parent.Device)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- S99: "Track" on the board (QuestController.Track). S134k: tracking moved to the journal's rows (kept for the caller).
export type Props = {
	Tracked: Fusion.Value<boolean>?,
	Focus: Fusion.Value<QuestTrack.Focus>?,
	Track: ((focus: QuestTrack.Focus) -> ())?,
	DailyTab: Fusion.Value<string>?, -- powroty: the "Zlecenia dnia" tab (Dzień / Tydzień), shared with the window
	ShowOnMap: ((target: QuestText.Target) -> ())?, -- powroty: a contract's "◎"
}

local HUNT_ID = "boardHunt"

-- Whether the hunting block shows (every contract done or an empty list: nothing to show).
local function hasContracts(quests: any): boolean
	return not Contracts.allDone(Contracts.stateOf(quests)) and #Quests.Contracts.list > 0
end

-- S99: the hunting contract section (nil when every contract is done or the list is empty). S134k: the counts of the
-- contracts to take, active and finished, the Hunter's Marks and "Accept all" / "Hand in all" at this NPC.
local function contractSection(s: Scope, use: Fusion.Use, quests: any, lvl: number, _props: Props): Instance?
	local state = Contracts.stateOf(quests)
	if Contracts.allDone(state) or #Quests.Contracts.list == 0 then
		return nil
	end
	-- S134k: the NPC the player talks to (the board; the Huntmaster's "quests" opens the journal instead)
	local npcId = use(NpcPresence.Current) or Contracts.BOARD
	local canTake = #Contracts.acceptable(state, lvl, npcId)
	local canHand = #Contracts.ready(state, npcId)
	-- owner 2026-11-10: the Section's title is the name with the progress ("Zlecenia łowieckie 12/99", at most 24), the
	-- Hunter's Marks join the counts line
	local name = Text.get(use, "contract.board.title")
	local header = `{name} {Contracts.doneCount(state)}/{Quests.Contracts.MAX_LEVEL}`
	-- Review 2026-11-10 (UI-ZASADY §1, the state and the action on top): folded (a phone's default), the title says what
	-- waits here instead of the progress, "Zlecenia łowieckie · Gotowe: 2 · Do przyjęcia: 3" (the buttons' counts above
	-- zero; one line in PC's 640 window too), so the fold hides no action. In the header row, not a summary line: a
	-- phone keeps its two cards (Logic/WorldLayout.questBoard).
	local waiting: { string } = {}
	if canHand > 0 then
		table.insert(waiting, Text.get(use, "contract.board.ready", { n = canHand }))
	end
	if canTake > 0 then
		table.insert(waiting, Text.get(use, "contract.board.take", { n = canTake }))
	end
	local folded = if #waiting > 0 then `{name} · {table.concat(waiting, " · ")}` else header
	local open = Section.Open(HUNT_ID)
	local counts = Text.get(use, "contract.boardCounts", {
		available = #Contracts.eligible(state, lvl),
		active = #state.active,
		ready = #Contracts.complete(state),
	}) .. `  ·  {Text.get(use, "contract.marks", { n = state.marks })}`
	local nextOne = Contracts.upcoming(state, lvl, 1)[1]
	-- owner 2026-10-21: the board's rule (contract.boardHint) moved behind the "i" at the title; owner 2026-11-10: the
	-- "next contract from level N" line joins it there
	local info = Text.get(use, "contract.boardHint")
	if canTake == 0 and canHand == 0 and nextOne then
		info ..= `\n\n{Text.get(use, "contract.waiting", { level = nextOne.level })}`
	end
	local function button(order: number, key: string, n: number, act: () -> ()): Instance
		return Button(s, {
			LayoutOrder = order,
			Size = UDim2.fromOffset(200, 44),
			Variant = "primary",
			Disabled = n == 0,
			Text = Text.get(use, key, { n = n }),
			OnClick = act,
		})
	end
	return Section.new(s, {
		Id = "boardHunt",
		Title = s:Computed(function(use2): string
			return if use2(open) then header else folded
		end),
		Info = info,
		Children = {
			s:New("Frame")({
				Name = "Hunt",
				Size = UDim2.new(1, 0, 0, WorldLayout.HUNT_CARD),
				BackgroundColor3 = Theme.Paper.Raised,
				BackgroundTransparency = 0.35,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, 12),
						PaddingRight = UDim.new(0, 12),
						PaddingTop = UDim.new(0, 8),
					}),
					s:New("TextLabel")({
						Size = UDim2.new(1, 0, 0, 24),
						BackgroundTransparency = 1,
						Text = counts,
						TextScaled = true,
						FontFace = Theme.Fonts.BodyBold,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						[Children] = s:New("UITextSizeConstraint")({
							MaxTextSize = Theme.TextSize.Body,
							MinTextSize = Theme.TextSize.Small,
						}),
					}),
					s:New("Frame")({
						Position = UDim2.fromOffset(0, 30),
						Size = UDim2.new(1, 0, 0, 48),
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 10),
							}),
							button(1, "contract.acceptAll", canTake, function()
								ContractActions.acceptAll(npcId)
							end),
							button(2, "contract.turnInAll", canHand, function()
								ContractActions.turnInAll(npcId)
							end),
						},
					}),
				},
			}),
		},
	})
end

local function QuestBoard(scope: Scope, props: Props?): Fusion.Child
	local p: Props = props or {}
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	-- Logic/WorldLayout.questBoard: the hunting block's height on this device (the daily contracts fill the rest)
	local open = Section.Open(HUNT_ID)
	local layout = scope:Computed(function(use): WorldLayout.QuestBoard
		local device: WorldLayout.Device = WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact))
		return WorldLayout.questBoard(WorldLayout.CHROME, device, hasContracts(use(quests)), use(open))
	end)

	-- S99: the hunting contract over the daily contracts
	local contract = scope:Computed(function(use, s: Scope): Instance?
		return contractSection(s, use, use(quests), use(level) or 1, p)
	end)
	local top = scope:Computed(function(use): number
		-- the hunting block's height (open or folded) and the gap under it
		return use(layout).hunt
	end)

	return {
		contract :: any,
		scope:New("Frame")({
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(top))
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 1, -use(top))
			end),
			BackgroundTransparency = 1,
			-- powroty 2026-12-15: the same "Zlecenia dnia" body as the window, with the board's second swap
			[Children] = DailyWindow(scope, { Board = true, Tab = p.DailyTab, ShowOnMap = p.ShowOnMap }),
		}),
	}
end

return QuestBoard
