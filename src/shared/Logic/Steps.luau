--!strict
-- 2026-12-24 (perf/budowa): long pure work in short steps. A generator or a terrain block runs inside a coroutine of
-- its own and calls `Steps.pause()` in its loops; whoever runs it with a `pace` (World/WorldBuilder: yields a frame when
-- the build's slice is used) gets the turn back every QUANTUM seconds, so nothing of it holds the server for longer.
-- Outside such a run `pause` costs one comparison and does nothing: the client, the tests and the tools are unchanged.
--
--   Steps.run(fn, pace)   fn's results, with `pace()` called between its steps (no pace: fn in one go)
--   Steps.job(body)       a function that works `body` out: a caller that comes while another thread's run of it waits
--                         finishes that same run at once instead of starting a second one over the same tables (a service
--                         asking for a generator's Builds while the background build is half way through them)
--
-- The steps run in the body's own order, so the result does not depend on where it paused. Pure (Lune and Roblox).

local Steps = {}

Steps.QUANTUM = 0.001 -- seconds of work between two turns of a run

type Run = { thread: thread, since: number, paused: boolean, done: boolean, failed: string?, result: any }

local active: Run? = nil -- the run whose coroutine is running now

-- A place where long work may stop for a moment. Never inside a sort's comparison or a gsub's callback.
function Steps.pause()
	local run = active
	-- (the thread check: a module the run requires for the first time has a thread of its own and may not yield)
	if run and os.clock() - run.since >= Steps.QUANTUM and coroutine.running() == run.thread then
		run.paused = true
		coroutine.yield()
	end
end

-- Whether the code that asks runs in steps (tests).
function Steps.stepping(): boolean
	return active ~= nil
end

local function newRun(body: () -> any): Run
	local run: Run = { thread = nil :: any, since = 0, paused = false, done = false, failed = nil, result = nil }
	run.thread = coroutine.create(function()
		run.result = body()
		run.done = true
	end)
	return run
end

-- Runs `run` to its end; between its steps `pace()`, or, inside another run, that one's own pause.
local function drive(run: Run, pace: (() -> ())?): any
	while not run.done do
		local was = active
		-- (a thread the outer run only started, task.spawn or a module's first require, is not that run: it never yields)
		local outer = if was and was.thread == coroutine.running() then was else nil
		active = run
		run.since, run.paused = os.clock(), false
		local ok, value = coroutine.resume(run.thread)
		active = was
		if not ok then
			run.done, run.failed = true, `{value}\n{debug.traceback(run.thread)}`
		elseif run.done then
			break
		elseif not run.paused then
			-- the body waited for the engine by itself (task.wait, an ...Async call), which resumes it on its own: no
			-- step of a build does so today; it then runs to its end in one go while this thread waits for it
			if was or not pace then
				error("Steps: the work waited for the engine inside a nested or unpaced run", 0)
			end
			while coroutine.status(run.thread) ~= "dead" do
				pace()
			end
			if not run.done then
				run.done, run.failed = true, "Steps: the work failed after waiting for the engine"
			end
		elseif outer then
			outer.paused = true
			coroutine.yield() -- the outer run's driver paces
		elseif pace and not was then
			pace()
		end
	end
	local failed = run.failed
	if failed then
		error(failed, 0)
	end
	return run.result
end

-- `fn()` (one result) in steps, `pace()` between them; without `pace` a plain call.
function Steps.run<T>(fn: () -> T, pace: (() -> ())?): T
	if not pace then
		return fn()
	end
	return drive(newRun(fn), pace)
end

function Steps.job<T>(body: () -> T): () -> T
	local current: Run? = nil
	return function(): T
		if not active and not current then
			return body() -- nobody steps it: in one go
		end
		local run = current
		if not run then
			run = newRun(body)
			current = run
		end
		local mine = run :: Run
		local ok, value = pcall(drive, mine, nil)
		if current == mine then
			current = nil
		end
		if not ok then
			error(value, 0)
		end
		return value
	end
end

return Steps
