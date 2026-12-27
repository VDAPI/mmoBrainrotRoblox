--!nocheck
-- Roblox's 2D layout (UDim2, padding, lists, grids, flex, automatic size, scale, constraints, text) for the instances of
-- Fake.luau. `Layout.run` sets AbsolutePosition / AbsoluteSize / TextBounds and fires their signals; `Layout.dump`
-- returns the picture as plain tables for paint.mjs and the problems it can see by itself (cut texts, tiny texts, ...).
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local fs = require("@lune/fs")
local V2, C3 = roblox.Vector2, roblox.Color3

return function(Fake, screen)
	local Layout = { screen = screen }
	local fonts = serde.decode("json", fs.readFile("/tmp/fonts.json"))
	local game = Fake.game
	local floor, max, min, huge = math.floor, math.max, math.min, math.huge

	-- fonts ------------------------------------------------------------------------------------------------------------
	local BODY_WIDTH = 0.89 -- Inter's advances against Builder Sans, measured on Studio pictures
	local advance = {}
	for face, map in fonts do
		local t = {}
		for cp, w in map do
			t[tonumber(cp)] = w / 1000 * (if face == "display" then 1 else BODY_WIDTH)
		end
		advance[face] = t
	end
	local function faceOf(font)
		if string.find(font.Family, "Merriweather") then
			return "display"
		end
		local w = font.Weight.Value
		return if w >= 600 then "body700" elseif w >= 500 then "body500" else "body400"
	end
	local LINE = { display = 1.257, body400 = 1, body500 = 1, body700 = 1 }

	local function kid(inst, class)
		for _, c in rawget(inst, "_children") do
			if rawget(c, "_info").name == class then
				return c
			end
		end
		return nil
	end
	local function isGui(c)
		return rawget(c, "_info").is.GuiObject
	end

	-- rich text ----------------------------------------------------------------------------------------------------------
	local ENT = { lt = "<", gt = ">", amp = "&", quot = '"', apos = "'" }
	local function parse(text, rich, base)
		-- list of glyphs: { cp, style }
		local out = {}
		local function add(s, style)
			local ok = pcall(function()
				for _, cp in utf8.codes(s) do
					table.insert(out, { cp, style })
				end
			end)
			if not ok then
				for i = 1, #s do
					table.insert(out, { string.byte(s, i), style })
				end
			end
		end
		if not rich then
			add(text, base)
			return out
		end
		local stack, style = {}, base
		local i = 1
		while i <= #text do
			local a, b = string.find(text, "<[^<>]+>", i)
			local plain = string.sub(text, i, (a or #text + 1) - 1)
			plain = string.gsub(plain, "&(%w+);", ENT)
			add(plain, style)
			if not a then
				break
			end
			local tag = string.sub(text, a + 1, b - 1)
			i = b + 1
			if string.sub(tag, 1, 1) == "/" then
				style = table.remove(stack) or base
			elseif string.find(tag, "^br") then
				add("\n", style)
			else
				table.insert(stack, style)
				style = table.clone(style)
				local name = string.match(tag, "^(%w+)")
				if name == "b" then
					style.face = if style.face == "display" then "display" else "body700"
				elseif name == "font" then
					local color = string.match(tag, 'color%s*=%s*["\'](.-)["\']')
					if color then
						local r, g, bl = string.match(color, "rgb%((%d+),%s*(%d+),%s*(%d+)%)")
						if r then
							style.color = string.format("#%02X%02X%02X", tonumber(r), tonumber(g), tonumber(bl))
						else
							style.color = color
						end
					end
					local size = string.match(tag, 'size%s*=%s*["\'](%d+)["\']')
					if size then
						style.size = tonumber(size)
					end
					local w = string.match(tag, 'weight%s*=%s*["\'](.-)["\']')
					if w and style.face ~= "display" then
						local n = tonumber(w) or (string.lower(w) == "bold" and 700) or (string.lower(w) == "medium" and 500) or 700
						style.face = if n >= 600 then "body700" elseif n >= 500 then "body500" else "body400"
					end
					local tr = string.match(tag, 'transparency%s*=%s*["\'](.-)["\']')
					if tr then
						style.alpha = 1 - (tonumber(tr) or 0)
					end
				elseif name == "s" then
					style.strike = true
				elseif name == "u" then
					style.under = true
				elseif name == "i" then
					style.italic = true
				end
			end
		end
		return out
	end

	local textCache, textCount = {}, 0
	-- Lines of a text: { { w, runs = { { x, text, style } } } }, width, height, truncated
	local function shape(text, rich, face, size, width, height, wrap, truncate, lineHeight)
		local key = `{face}|{size}|{floor((width or 1e6) * 4)}|{if truncate then floor(height * 4) else ""}|{wrap}|{truncate}|{rich}|{lineHeight}|{text}`
		local hit = textCache[key]
		if hit then
			return hit
		end
		local base = { face = face }
		local glyphs = parse(text, rich, base)
		local function w(g)
			local st = g[2]
			local px = st.size or size
			if g[1] == 10 then
				return 0
			end
			return (advance[st.face][g[1]] or (if g[1] > 0x2000 then 0.95 else 0.6)) * px
		end
		local limit = if width then width + 0.51 else huge
		local lines, line, lw, lastSpace = {}, {}, 0, nil
		local function push(upto)
			local rest = {}
			if upto then
				for k = upto + 1, #line do
					table.insert(rest, line[k])
				end
				for k = #line, upto, -1 do
					line[k] = nil
				end
			end
			while #line > 0 and line[#line][1] == 32 do
				line[#line] = nil
			end
			table.insert(lines, line)
			line, lw, lastSpace = rest, 0, nil
			for k, g in rest do
				lw += w(g)
				if g[1] == 32 then
					lastSpace = k
				end
			end
		end
		local broke = false
		for _, g in glyphs do
			if g[1] == 10 then
				push()
				continue
			end
			local gw = w(g)
			if wrap and lw + gw > limit and #line > 0 and g[1] ~= 32 then
				if lastSpace then
					push(lastSpace)
				else
					broke = true
					push()
				end
			end
			table.insert(line, g)
			lw += gw
			if g[1] == 32 then
				lastSpace = #line
			end
		end
		push()
		local lh = size * LINE[face] * lineHeight
		local cut = false
		if truncate then
			local maxLines = if wrap then max(1, floor((height + 1) / lh)) else 1
			local dots = 0.7 * size
			local function shorten(l)
				local total = 0
				for k, g in l do
					total += w(g)
					if total + dots > limit then
						for j = #l, k, -1 do
							l[j] = nil
						end
						break
					end
				end
				while #l > 0 and l[#l][1] == 32 do
					l[#l] = nil
				end
				table.insert(l, { 0x2026, if #l > 0 then l[#l][2] else base })
			end
			if #lines > maxLines then
				cut = true
				for k = #lines, maxLines + 1, -1 do
					lines[k] = nil
				end
				shorten(lines[maxLines])
			end
			for _, l in lines do
				local total = 0
				for _, g in l do
					total += w(g)
				end
				if total > limit then
					cut = true
					shorten(l)
				end
			end
		end
		local out, widest = {}, 0
		for _, l in lines do
			local x, runs, cur = 0, {}, nil
			for _, g in l do
				if not cur or cur.style ~= g[2] then
					cur = { x = x, style = g[2], t = {} }
					table.insert(runs, cur)
				end
				table.insert(cur.t, utf8.char(g[1]))
				x += w(g)
			end
			for _, r in runs do
				r.t = table.concat(r.t)
			end
			widest = max(widest, x)
			table.insert(out, { w = x, runs = runs })
		end
		hit = { lines = out, w = widest, h = #out * lh, lh = lh, cut = cut, broke = broke }
		textCount += 1
		if textCount > 60000 then
			textCache, textCount = {}, 0
		end
		textCache[key] = hit
		return hit
	end
	Layout.shape = shape

	Fake.serviceMethods = Fake.serviceMethods or {}
	local ts = game:GetService("TextService")
	rawset(ts, "_methods", {
		GetTextBoundsAsync = function(_, p)
			local r = shape(p.Text, p.RichText, faceOf(p.Font), p.Size, p.Width, 1e6, true, false, 1)
			return V2.new(math.ceil(r.w), math.ceil(r.h))
		end,
		GetTextSize = function(_, t, size, _font, frame)
			local r = shape(t, false, "body400", size, frame.X, 1e6, true, false, 1)
			return V2.new(math.ceil(r.w), math.ceil(r.h))
		end,
		GetFamilyInfoAsync = function()
			return { Faces = {} }
		end,
	})

	local function textOf(n)
		local info = rawget(n, "_info")
		if info.is.TextBox then
			if n.Text == "" then
				return n.PlaceholderText, n.PlaceholderColor3
			end
		end
		return n.Text, n.TextColor3
	end
	local function hasText(n)
		local is = rawget(n, "_info").is
		return is.TextLabel or is.TextButton or is.TextBox
	end
	-- shape of a text object in a box (real px)
	local function shapeIn(n, w, h, s, wrapWidth)
		local text = textOf(n)
		if text == "" then
			return nil
		end
		local face = faceOf(n.FontFace)
		local rich = n.RichText and not rawget(n, "_info").is.TextBox
		local wrap = n.TextWrapped or n.TextScaled
		if n.TextScaled then
			local c = kid(n, "UITextSizeConstraint")
			local hi = if c then c.MaxTextSize * s else 100
			local lo = if c then c.MinTextSize * s else 1
			local best
			for size = floor(hi), max(1, floor(lo)), -1 do
				local r = shape(text, rich, face, size, w, h, true, false, n.LineHeight)
				if r.w <= w + 1 and r.h <= h + 1 and not r.broke then
					return r, size
				end
				best = r
				if size <= max(1, floor(lo)) then
					return r, size
				end
			end
			return best, lo
		end
		local size = n.TextSize * s
		local trunc = n.TextTruncate.Name ~= "None" and not wrapWidth
		return shape(text, rich, face, size, wrapWidth or w, h, wrap, trunc, n.LineHeight), size
	end

	-- layout --------------------------------------------------------------------------------------------------------------
	local changedList
	local function setAbs(n, x, y, w, h)
		local p = rawget(n, "_props")
		local pos, size = p.AbsolutePosition, p.AbsoluteSize
		if not pos or pos.X ~= x or pos.Y ~= y then
			p.AbsolutePosition = V2.new(x, y)
			table.insert(changedList, { n, "AbsolutePosition" })
		end
		if not size or size.X ~= w or size.Y ~= h then
			p.AbsoluteSize = V2.new(w, h)
			table.insert(changedList, { n, "AbsoluteSize" })
		end
	end
	local function setProp(n, k, v)
		local p = rawget(n, "_props")
		if p[k] ~= v then
			p[k] = v
			table.insert(changedList, { n, k })
		end
	end

	local measureCache
	local computeSize, contentOf

	local function pads(n, w, h, s)
		local p = kid(n, "UIPadding")
		if not p then
			return 0, 0, 0, 0
		end
		local l, r, t, b = p.PaddingLeft, p.PaddingRight, p.PaddingTop, p.PaddingBottom
		return l.Scale * w + l.Offset * s, r.Scale * w + r.Offset * s, t.Scale * h + t.Offset * s, b.Scale * h + b.Offset * s
	end
	local function ownScale(n)
		local u = kid(n, "UIScale")
		return if u then u.Scale else 1
	end
	local function guiKids(n)
		local out = {}
		for i, c in rawget(n, "_children") do
			if isGui(c) and c.Visible then
				table.insert(out, { c = c, i = i, o = c.LayoutOrder })
			end
		end
		return out
	end
	-- the interface inside plain Folders: drawn and placed against the nearest interface ancestor, outside its layout
	local function inFolders(n, out, from)
		out = out or {}
		for i, c in rawget(n, "_children") do
			if isGui(c) then
				if from and c.Visible then
					table.insert(out, { c = c, i = from + i / 1000 })
				end
			elseif rawget(c, "_info").name == "Folder" then
				inFolders(c, out, from or i)
			end
		end
		return out
	end
	local function sorted(list, layout)
		if layout.SortOrder.Name == "Name" then
			table.sort(list, function(a, b)
				local x, y = a.c.Name, b.c.Name
				return if x == y then a.i < b.i else x < y
			end)
		else
			table.sort(list, function(a, b)
				return if a.o == b.o then a.i < b.i else a.o < b.o
			end)
		end
		return list
	end

	-- arranges children in a content box; returns placements { c, x, y, w, h } relative to it, and the content size
	local function arrange(n, w, h, s, autoX, autoY)
		local list = guiKids(n)
		local ll, gl = kid(n, "UIListLayout"), kid(n, "UIGridLayout")
		local out = {}
		if gl then
			sorted(list, gl)
			local cs, cp = gl.CellSize, gl.CellPadding
			local cw, ch = cs.X.Scale * w + cs.X.Offset * s, cs.Y.Scale * h + cs.Y.Offset * s
			local px, py = cp.X.Scale * w + cp.X.Offset * s, cp.Y.Scale * h + cp.Y.Offset * s
			local ar = kid(gl, "UIAspectRatioConstraint")
			if ar then
				local r = ar.AspectRatio
				if ar.DominantAxis.Name == "Height" then
					cw = ch * r
				else
					ch = cw / r
				end
			end
			local horiz = gl.FillDirection.Name == "Horizontal"
			local per
			if horiz then
				per = max(1, floor((w + px + 0.5) / (cw + px)))
			else
				per = max(1, floor((h + py + 0.5) / (ch + py)))
			end
			if gl.FillDirectionMaxCells > 0 then
				per = min(per, gl.FillDirectionMaxCells)
			end
			local count = #list
			local cols = if horiz then min(per, count) else math.ceil(count / per)
			local rows = if horiz then math.ceil(count / per) else min(per, count)
			local tw, th = max(0, cols * (cw + px) - px), max(0, rows * (ch + py) - py)
			local ha, va = gl.HorizontalAlignment.Name, gl.VerticalAlignment.Name
			local oy = if va == "Center" then (h - th) / 2 elseif va == "Bottom" then h - th else 0
			if autoY then
				oy = 0
			end
			for i, e in list do
				local k = i - 1
				local col = if horiz then k % per else floor(k / per)
				local row = if horiz then floor(k / per) else k % per
				local lineW = tw
				local ox = if ha == "Center" then (w - lineW) / 2 elseif ha == "Right" then w - lineW else 0
				if autoX then
					ox = 0
				end
				table.insert(out, { c = e.c, x = ox + col * (cw + px), y = oy + row * (ch + py), w = cw, h = ch })
			end
			setProp(gl, "AbsoluteContentSize", V2.new(tw, th))
			setProp(gl, "AbsoluteCellSize", V2.new(cw, ch))
			setProp(gl, "AbsoluteCellCount", V2.new(cols, rows))
			return out, tw, th
		elseif ll then
			sorted(list, ll)
			local horiz = ll.FillDirection.Name == "Horizontal"
			local main, cross = if horiz then w else h, if horiz then h else w
			local autoMain = if horiz then autoX else autoY
			local pad = ll.Padding.Scale * main + ll.Padding.Offset * s
			local sizes = {}
			for _, e in list do
				local cw, ch = computeSize(e.c, w, h, s)
				table.insert(sizes, { c = e.c, m = if horiz then cw else ch, x = if horiz then ch else cw })
			end
			local lines = {}
			if ll.Wraps and not autoMain then
				local cur, used = {}, 0
				for _, z in sizes do
					if #cur > 0 and used + pad + z.m > main + 0.5 then
						table.insert(lines, cur)
						cur, used = {}, 0
					end
					used += (if #cur > 0 then pad else 0) + z.m
					table.insert(cur, z)
				end
				if #cur > 0 then
					table.insert(lines, cur)
				end
			else
				lines = { sizes }
			end
			local flexMain = (if horiz then ll.HorizontalFlex else ll.VerticalFlex).Name
			local flexCross = (if horiz then ll.VerticalFlex else ll.HorizontalFlex).Name
			local mAlign = (if horiz then ll.HorizontalAlignment else ll.VerticalAlignment).Name
			local cAlign = (if horiz then ll.VerticalAlignment else ll.HorizontalAlignment).Name
			local widest, crossTotal = 0, 0
			local info = {}
			for _, line in lines do
				local total, big = 0, 0
				for i, z in line do
					total += z.m + (if i > 1 then pad else 0)
					big = max(big, z.x)
				end
				-- flex
				if not autoMain then
					local free = main - total
					local sum, weights = 0, {}
					for i, z in line do
						local fi = kid(z.c, "UIFlexItem")
						local mode = if fi then fi.FlexMode.Name else "None"
						local g, sh = 0, 0
						if mode == "Grow" then
							g = 1
						elseif mode == "Shrink" then
							sh = 1
						elseif mode == "Fill" then
							g, sh = 1, 1
						elseif mode == "Custom" then
							g, sh = fi.GrowRatio, fi.ShrinkRatio
						elseif flexMain == "Fill" then
							g, sh = 1, 1
						end
						local k = if free >= 0 then g else sh * z.m
						weights[i] = k
						sum += k
					end
					if sum > 0 then
						for i, z in line do
							z.m = max(0, z.m + free * weights[i] / sum)
							local c = kid(z.c, "UISizeConstraint")
							if c then
								local mn, mx = c.MinSize, c.MaxSize
								local lo, hi = (if horiz then mn.X else mn.Y) * s, (if horiz then mx.X else mx.Y) * s
								z.m = math.clamp(z.m, lo, max(lo, hi))
							end
							if weights[i] > 0 then
								z.flexed = true
							end
						end
						total = 0
						for i, z in line do
							total += z.m + (if i > 1 then pad else 0)
						end
						-- a flexed item with an automatic cross size measures again at its new length
						big = 0
						for _, z in line do
							if z.flexed then
								local a = z.c.AutomaticSize.Name
								if horiz and (a == "Y" or a == "XY") then
									local _, ch = computeSize(z.c, w, h, s, z.m, nil)
									z.x = ch
								end
							end
							big = max(big, z.x)
						end
					end
				end
				widest = max(widest, total)
				table.insert(info, { line = line, total = total, big = big })
				crossTotal += big
			end
			crossTotal += pad * max(0, #lines - 1)
			local single = #lines == 1 and not ll.Wraps
			local cy = 0
			if not single then
				if cAlign == "Center" then
					cy = (cross - crossTotal) / 2
				elseif cAlign == "Bottom" or cAlign == "Right" then
					cy = cross - crossTotal
				end
				if if horiz then autoY else autoX then
					cy = 0
				end
			end
			for _, li in info do
				local free = main - li.total
				local at, gap = 0, pad
				if not autoMain then
					if mAlign == "Center" then
						at = free / 2
					elseif mAlign == "Right" or mAlign == "Bottom" then
						at = free
					end
					local count = #li.line
					if free > 0 then
						if flexMain == "SpaceBetween" and count > 1 then
							at, gap = 0, pad + free / (count - 1)
						elseif flexMain == "SpaceAround" then
							gap = pad + free / count
							at = free / count / 2
						elseif flexMain == "SpaceEvenly" then
							gap = pad + free / (count + 1)
							at = free / (count + 1)
						end
					end
				end
				local band = if single then (if (if horiz then autoY else autoX) then li.big else cross) else li.big
				for _, z in li.line do
					local cx = z.x
					local align = ll.ItemLineAlignment.Name
					local fi = kid(z.c, "UIFlexItem")
					if fi and fi.ItemLineAlignment.Name ~= "Automatic" then
						align = fi.ItemLineAlignment.Name
					end
					if align == "Stretch" or (align == "Automatic" and flexCross == "Fill") then
						cx = band
					end
					local off
					if align == "Start" then
						off = 0
					elseif align == "Center" then
						off = (band - cx) / 2
					elseif align == "End" then
						off = band - cx
					elseif cAlign == "Center" then
						off = (band - cx) / 2
					elseif cAlign == "Bottom" or cAlign == "Right" then
						off = band - cx
					else
						off = 0
					end
					if horiz then
						table.insert(out, { c = z.c, x = at, y = cy + off, w = z.m, h = cx })
					else
						table.insert(out, { c = z.c, x = cy + off, y = at, w = cx, h = z.m })
					end
					at += z.m + gap
				end
				cy += li.big + pad
			end
			local tw, th = if horiz then widest else crossTotal, if horiz then crossTotal else widest
			setProp(ll, "AbsoluteContentSize", V2.new(tw, th))
			return out, tw, th
		end
		local ex, ey = 0, 0
		for _, e in list do
			local c = e.c
			local cw, ch = computeSize(c, w, h, s)
			local p, a = c.Position, c.AnchorPoint
			local x = p.X.Scale * w + p.X.Offset * s - a.X * cw
			local y = p.Y.Scale * h + p.Y.Offset * s - a.Y * ch
			table.insert(out, { c = c, x = x, y = y, w = cw, h = ch })
			ex = max(ex, x + cw)
			ey = max(ey, y + ch)
		end
		return out, ex, ey
	end

	-- places a folder's interface in the parent's box
	local place
	local function placeFolders(n, x, y, w, h, s)
		for _, e in inFolders(n) do
			local c = e.c
			local cw, ch = computeSize(c, w, h, s)
			local p, a = c.Position, c.AnchorPoint
			place(
				c,
				x + p.X.Scale * w + p.X.Offset * s - a.X * cw,
				y + p.Y.Scale * h + p.Y.Offset * s - a.Y * ch,
				cw,
				ch,
				s
			)
		end
	end

	-- size of an instance in its parent's content box (forceW / forceH: a length the parent's flex gave it)
	function computeSize(n, pw, ph, s, forceW, forceH)
		local key = `{pw}|{ph}|{s}|{forceW}|{forceH}`
		local cache = measureCache[n]
		if cache and cache[key] then
			return cache[key][1], cache[key][2]
		end
		local sz = n.Size
		local own = ownScale(n)
		local rw, rh = pw, ph
		local sc = n.SizeConstraint.Name
		if sc == "RelativeXX" then
			rh = pw
		elseif sc == "RelativeYY" then
			rw = ph
		end
		local w = sz.X.Scale * rw + sz.X.Offset * s
		local h = sz.Y.Scale * rh + sz.Y.Offset * s
		if forceW then
			w = forceW / own
		end
		if forceH then
			h = forceH / own
		end
		local s2 = s * own
		local auto = n.AutomaticSize.Name
		local ax = (auto == "X" or auto == "XY") and not forceW
		local ay = (auto == "Y" or auto == "XY") and not forceH
		local limit = kid(n, "UISizeConstraint")
		if limit then
			w = math.clamp(w, limit.MinSize.X * s, max(limit.MinSize.X, limit.MaxSize.X) * s)
			h = math.clamp(h, limit.MinSize.Y * s, max(limit.MinSize.Y, limit.MaxSize.Y) * s)
		end
		if ax or ay then
			-- measured at scale s2, as the content is drawn; the box itself is multiplied by `own` below
			local bw, bh = w * own, h * own
			local l, r, t, b = pads(n, bw, bh, s2)
			local cw, ch = max(0, bw - l - r), max(0, bh - t - b)
			local maxW = if limit then limit.MaxSize.X * s2 - l - r else huge
			local needW, needH = 0, 0
			if hasText(n) then
				local wrapW = if ax then (if n.TextWrapped then min(maxW, 1e6) else 1e6) else cw
				local r2 = shapeIn(n, wrapW, 1e6, s2, wrapW)
				if r2 then
					needW, needH = math.ceil(r2.w), math.ceil(r2.h)
				end
			end
			if rawget(n, "_info").is.ScrollingFrame then
				-- its automatic size follows the canvas content too
			end
			local _, kw, kh = arrange(n, cw, ch, s2, ax, ay)
			if ax and kw > cw then
				-- the height depends on the width children get
				local w2 = min(max(cw, kw, needW), maxW)
				_, kw, kh = arrange(n, w2, ch, s2, false, ay)
				kw = max(kw, w2)
			end
			needW, needH = max(needW, kw), max(needH, kh)
			if ax then
				w = max(w, (needW + l + r) / own)
			end
			if ay then
				h = max(h, (needH + t + b) / own)
			end
			if limit then
				w = math.clamp(w, limit.MinSize.X * s, max(limit.MinSize.X, limit.MaxSize.X) * s)
				h = math.clamp(h, limit.MinSize.Y * s, max(limit.MinSize.Y, limit.MaxSize.Y) * s)
			end
		end
		local ar = kid(n, "UIAspectRatioConstraint")
		if ar and ar.AspectRatio > 0 then
			local r = ar.AspectRatio
			if ar.AspectType.Name == "ScaleWithParentSize" then
				w, h = pw, ph
				if w / h > r then
					w = h * r
				else
					h = w / r
				end
			elseif w / max(h, 0.001) > r then
				w = h * r
			else
				h = w / r
			end
		end
		w, h = w * own, h * own
		if not cache then
			cache = {}
			measureCache[n] = cache
		end
		cache[key] = { w, h }
		return w, h
	end

	function place(n, x, y, w, h, s)
		local s2 = s * ownScale(n)
		rawset(n, "_s", s2)
		setAbs(n, x, y, w, h)
		local l, r, t, b = pads(n, w, h, s2)
		local cx, cy, cw, ch = x + l, y + t, max(0, w - l - r), max(0, h - t - b)
		if hasText(n) then
			local sh, size = shapeIn(n, cw, ch, s2)
			rawset(n, "_shape", sh)
			rawset(n, "_tsize", size)
			rawset(n, "_tbox", { cx, cy, cw, ch })
			setProp(n, "TextBounds", if sh then V2.new(sh.w, sh.h) else V2.new(0, 0))
			setProp(n, "TextFits", not sh or (sh.w <= cw + 1 and sh.h <= ch + 1 and not sh.cut))
		end
		if rawget(n, "_info").is.ScrollingFrame then
			local cs = n.CanvasSize
			local bar = n.ScrollBarThickness * 1
			local dir = n.ScrollingDirection.Name
			local acs = n.AutomaticCanvasSize.Name
			local vw, vh = w, h
			local function canvas(ww, hh)
				return cs.X.Scale * ww + cs.X.Offset * s2, cs.Y.Scale * hh + cs.Y.Offset * s2
			end
			local kw, kh = canvas(w, h)
			if n.VerticalScrollBarInset.Name == "Always" or (n.VerticalScrollBarInset.Name == "ScrollBar" and (kh > h or acs == "Y")) then
				vw = w - bar
			end
			local function pass(vw2)
				local baseW, baseH = canvas(vw2, vh)
				baseW, baseH = max(baseW, vw2), max(baseH, vh)
				local l2, r2, t2, b2 = pads(n, baseW, baseH, s2)
				local list, ew, eh = arrange(n, max(0, baseW - l2 - r2), max(0, baseH - t2 - b2), s2, false, false)
				if acs == "X" or acs == "XY" then
					baseW = max(baseW, ew + l2 + r2)
				end
				if acs == "Y" or acs == "XY" then
					baseH = max(baseH, eh + t2 + b2)
				end
				return list, baseW, baseH, l2, t2
			end
			local list, canW, canH, l2, t2 = pass(vw)
			local cp = n.CanvasPosition
			local px, py = math.clamp(cp.X, 0, max(0, canW - vw)), math.clamp(cp.Y, 0, max(0, canH - vh))
			if dir == "Y" then
				px = 0
			elseif dir == "X" then
				py = 0
			end
			setProp(n, "AbsoluteCanvasSize", V2.new(canW, canH))
			setProp(n, "AbsoluteWindowSize", V2.new(vw, vh))
			rawset(n, "_scroll", { px, py, canW, canH, vw, vh })
			for _, p in list do
				place(p.c, x + l2 + p.x - px, y + t2 + p.y - py, p.w, p.h, s2)
			end
			return
		end
		local list = arrange(n, cw, ch, s2, false, false)
		for _, p in list do
			place(p.c, cx + p.x, cy + p.y, p.w, p.h, s2)
		end
		placeFolders(n, cx, cy, cw, ch, s2)
	end

	local function guis()
		local pg = game:GetService("Players").LocalPlayer.PlayerGui
		local out = {}
		for i, g in rawget(pg, "_children") do
			if rawget(g, "_info").is.ScreenGui then
				table.insert(out, { g = g, i = i })
			end
		end
		table.sort(out, function(a, b)
			return if a.g.DisplayOrder == b.g.DisplayOrder then a.i < b.i else a.g.DisplayOrder < b.g.DisplayOrder
		end)
		return out
	end

	local lastDirty = -1
	function Layout.run(force)
		for _ = 1, 6 do
			if lastDirty == Fake.dirty.v and not force then
				return
			end
			force = false
			lastDirty = Fake.dirty.v
			changedList = {}
			measureCache = {}
			for _, e in guis() do
				local g = e.g
				if not g.Enabled then
					continue
				end
				local top, side = 0, 0
				local inset = g.ScreenInsets.Name
				if g.IgnoreGuiInset and rawget(g, "_props").ScreenInsets == nil then
					inset = "DeviceSafeInsets" -- the engine switches it with IgnoreGuiInset
				end
				if inset == "CoreUISafeInsets" then
					top, side = screen.top, screen.side or 0
				elseif inset == "DeviceSafeInsets" then
					side = screen.side or 0
				end
				local w, h = screen.w - side * 2, screen.h - top
				setAbs(g, side, top, w, h)
				for _, p in arrange(g, w, h, 1, false, false) do
					place(p.c, side + p.x, top + p.y, p.w, p.h, 1)
				end
				placeFolders(g, side, top, w, h, 1)
			end
			local list = changedList
			for _, e in list do
				Fake.changed(e[1], e[2])
			end
			Fake.flush()
		end
	end

	-- dump ----------------------------------------------------------------------------------------------------------------
	local function hex(c)
		return string.format("#%02x%02x%02x", floor(c.R * 255 + 0.5), floor(c.G * 255 + 0.5), floor(c.B * 255 + 0.5))
	end
	local function gradient(n)
		local g = kid(n, "UIGradient")
		if not g or not g.Enabled then
			return nil
		end
		local cs, ts2 = {}, {}
		for _, k in g.Color.Keypoints do
			table.insert(cs, { k.Time, hex(k.Value) })
		end
		for _, k in g.Transparency.Keypoints do
			table.insert(ts2, { k.Time, 1 - k.Value })
		end
		return { c = cs, a = ts2, r = g.Rotation, ox = g.Offset.X, oy = g.Offset.Y }
	end
	local function round(v)
		return floor(v * 100 + 0.5) / 100
	end

	function Layout.dump()
		local problems = {}
		local function path(n)
			local parts = {}
			local p = n
			while p and #parts < 7 and not rawget(p, "_info").is.ScreenGui do
				table.insert(parts, 1, p.Name)
				p = p.Parent
			end
			return table.concat(parts, "/")
		end
		local function note(kind, n, text)
			table.insert(problems, `{kind}: {path(n)}: {text}`)
		end
		local function visit(n, clip, alpha)
			if not n.Visible then
				return nil
			end
			local pos, size = n.AbsolutePosition, n.AbsoluteSize
			local info = rawget(n, "_info")
			local s = rawget(n, "_s") or 1
			local o = { x = round(pos.X), y = round(pos.Y), w = round(size.X), h = round(size.Y) }
			if n.Rotation ~= 0 then
				o.rot = n.Rotation
			end
			local bg = n.BackgroundTransparency
			local corner = kid(n, "UICorner")
			if corner then
				local r = corner.CornerRadius
				o.r = round(min(r.Scale * min(size.X, size.Y) + r.Offset * s, min(size.X, size.Y) / 2))
			end
			if bg < 1 and size.X > 0 and size.Y > 0 then
				o.bg, o.ba = hex(n.BackgroundColor3), round(1 - bg)
				if n.BorderSizePixel > 0 and not corner then
					o.border = { n.BorderSizePixel, hex(n.BorderColor3) }
				end
			end
			o.grad = gradient(n)
			local strokes = {}
			local textStroke
			for _, st in rawget(n, "_children") do
				if rawget(st, "_info").name == "UIStroke" and st.Enabled and st.Transparency < 1 and st.Thickness > 0 then
					local d = { t = round(max(0.7, st.Thickness * s)), c = hex(st.Color), a = round(1 - st.Transparency), grad = gradient(st) }
					if hasText(n) and st.ApplyStrokeMode.Name == "Contextual" then
						textStroke = d
					else
						local ok, posn = pcall(function()
							return st.BorderStrokePosition.Name
						end)
						d.p = if ok then posn else "Outer"
						table.insert(strokes, d)
					end
				end
			end
			if #strokes > 0 then
				o.st = strokes
			end
			if info.is.ImageLabel or info.is.ImageButton then
				local img = n.Image
				if img ~= "" and n.ImageTransparency < 1 then
					local ro, rs = n.ImageRectOffset, n.ImageRectSize
					o.img = {
						id = img,
						a = round(1 - n.ImageTransparency),
						c = hex(n.ImageColor3),
						m = n.ScaleType.Name,
						rx = ro.X,
						ry = ro.Y,
						rw = rs.X,
						rh = rs.Y,
					}
					if n.ScaleType.Name == "Slice" then
						local c = n.SliceCenter
						o.img.sl = { c.Min.X, c.Min.Y, c.Max.X, c.Max.Y, n.SliceScale * s }
					elseif n.ScaleType.Name == "Tile" then
						local t = n.TileSize
						o.img.tile = { t.X.Scale * size.X + t.X.Offset * s, t.Y.Scale * size.Y + t.Y.Offset * s }
					end
				end
			end
			if info.is.ViewportFrame then
				o.vp = #rawget(n, "_children") > 0
			end
			if hasText(n) then
				local sh = rawget(n, "_shape")
				local ta = n.TextTransparency
				if sh and ta < 1 then
					local box = rawget(n, "_tbox")
					local _, color = textOf(n)
					local lines = {}
					local xa, ya = n.TextXAlignment.Name, n.TextYAlignment.Name
					local y0 = if ya == "Top" then box[2] elseif ya == "Bottom" then box[2] + box[4] - sh.h else box[2] + (box[4] - sh.h) / 2
					for i, l in sh.lines do
						local lx = if xa == "Left" then box[1] elseif xa == "Right" then box[1] + box[3] - l.w else box[1] + (box[3] - l.w) / 2
						for _, r in l.runs do
							table.insert(lines, {
								x = round(lx + r.x),
								y = round(y0 + (i - 0.5) * sh.lh),
								t = r.t,
								f = r.style.face,
								z = round(r.style.size and r.style.size * s or rawget(n, "_tsize")),
								c = r.style.color or hex(color),
								a = r.style.alpha,
								s = r.style.strike,
								u = r.style.under,
								i = r.style.italic,
							})
						end
					end
					o.tx = { l = lines, a = round(1 - ta), st = textStroke }
					if not textStroke and n.TextStrokeTransparency < 1 then
						o.tx.st = { t = 1, c = hex(n.TextStrokeColor3), a = round(1 - n.TextStrokeTransparency) }
					end
					local shown = pos.X < clip[3] and pos.Y < clip[4] and pos.X + size.X > clip[1] and pos.Y + size.Y > clip[2]
					if shown and alpha * (1 - ta) > 0.05 and sh.w > 0 then
						local plain = textOf(n)
						local px = rawget(n, "_tsize")
						if sh.cut then
							note("CUT", n, plain)
						elseif sh.w > box[3] + 2 then
							note("WIDE", n, `{plain} ({floor(sh.w)} in {floor(box[3])})`)
						elseif sh.h > box[4] + 3 and n.TextWrapped then
							note("TALL", n, `{plain} ({floor(sh.h)} in {floor(box[4])})`)
						end
						if px < (screen.minText or 9) then
							note("TINY", n, `{plain} ({string.format("%.1f", px)} px)`)
						end
						if string.find(plain, "^%l[%w_]*%.[%w_%.]+$") or string.find(plain, "{%w+}") then
							note("KEY", n, plain)
						end
					end
				end
			end
			local childClip = clip
			if n.ClipsDescendants or info.is.ScrollingFrame then
				o.clip = true
				childClip = {
					max(clip[1], pos.X),
					max(clip[2], pos.Y),
					min(clip[3], pos.X + size.X),
					min(clip[4], pos.Y + size.Y),
				}
			end
			if info.is.CanvasGroup then
				o.group = round(1 - n.GroupTransparency)
				o.clip = true
				alpha *= 1 - n.GroupTransparency
			end
			if info.is.ScrollingFrame then
				local sc = rawget(n, "_scroll")
				if sc and n.ScrollBarThickness > 0 and n.ScrollBarImageTransparency < 1 then
					if sc[4] > sc[6] + 1 and n.ScrollingDirection.Name ~= "X" then
						o.bar = { n.ScrollBarThickness, sc[2] / sc[4], sc[6] / sc[4], hex(n.ScrollBarImageColor3), round(1 - n.ScrollBarImageTransparency) }
					end
				end
				if sc and sc[4] > sc[6] + 1 then
					note("SCROLL", n, `{floor(sc[4])} in {floor(sc[6])}`)
				end
			end
			-- touch targets
			if screen.touch and (info.is.GuiButton) and n.Active and size.X > 0 then
				if (size.X < 40 or size.Y < 36) and pos.X >= clip[1] and pos.Y >= clip[2] and pos.Y < clip[4] then
					note("TOUCH", n, `{floor(size.X)}x{floor(size.Y)}`)
				end
			end
			local kids = {}
			for i, c in rawget(n, "_children") do
				if isGui(c) and c.Visible then
					table.insert(kids, { c = c, z = c.ZIndex, i = i })
				end
			end
			for _, e in inFolders(n) do
				table.insert(kids, { c = e.c, z = e.c.ZIndex, i = e.i })
			end
			table.sort(kids, function(a, b)
				return if a.z == b.z then a.i < b.i else a.z < b.z
			end)
			local list = {}
			for _, k in kids do
				local d = visit(k.c, childClip, alpha)
				if d then
					table.insert(list, d)
				end
			end
			if #list > 0 then
				o.k = list
			end
			return o
		end
		local out = {}
		for _, e in guis() do
			local g = e.g
			if g.Enabled then
				local kids = {}
				for i, c in rawget(g, "_children") do
					if isGui(c) then
						table.insert(kids, { c = c, z = c.ZIndex, i = i })
					end
				end
				for _, e in inFolders(g) do
					table.insert(kids, { c = e.c, z = e.c.ZIndex, i = e.i })
				end
				table.sort(kids, function(a, b)
					return if a.z == b.z then a.i < b.i else a.z < b.z
				end)
				for _, k in kids do
					local d = visit(k.c, { 0, 0, screen.w, screen.h }, 1)
					if d then
						table.insert(out, d)
					end
				end
			end
		end
		return out, problems
	end

	return Layout
end
