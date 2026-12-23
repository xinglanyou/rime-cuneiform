-- 楔形数字：输入 #123 输出六十进制楔形数字。
-- #0 输出零占位符；#e40 / #e50 / #e1/3 / #e2/3 输出埃兰数字。
-- 数字符号采用 Unicode Cuneiform Numbers and Punctuation (U+12400–U+1247F)。

local ZERO = "𒑱"
local DISH = "𒁹"
local U = "𒌋"
local FOUR_U = "𒐏"
local FIVE_U = "𒐐"

local UNITS = {
    [1] = DISH,
    [2] = "𒐀", [3] = "𒐁", [4] = "𒐂", [5] = "𒐃",
    [6] = "𒐄", [7] = "𒐅", [8] = "𒐆", [9] = "𒐇",
}

local TENS = {
    [1] = U,
    [2] = U .. U,
    [3] = U .. U .. U,
    [4] = FOUR_U,
    [5] = FIVE_U,
}

local function sexagesimal_digit(d)
    if d == 0 then
        return ZERO
    end
    local tens = math.floor(d / 10)
    local units = d % 10
    return (TENS[tens] or "") .. (UNITS[units] or "")
end

local function render_number(n)
    if n == 0 then
        return ZERO, "0"
    end

    local places = {}
    while n > 0 do
        places[#places + 1] = n % 60
        n = math.floor(n / 60)
    end

    local signs = {}
    local digits = {}
    for i = #places, 1, -1 do
        signs[#signs + 1] = sexagesimal_digit(places[i])
        digits[#digits + 1] = tostring(places[i])
    end

    return table.concat(signs, " "), table.concat(digits, ",")
end

local ELAMITE = {
    ["#e40"] = { "𒑧", "埃兰数字 40" },
    ["#e50"] = { "𒑨", "埃兰数字 50" },
    ["#e1/3"] = { "𒑥", "埃兰数字 1/3" },
    ["#e2/3"] = { "𒑦", "埃兰数字 2/3" },
    ["#oa1/6"] = { "𒑡", "古亚述数字 1/6" },
    ["#oa1/4"] = { "𒑢", "古亚述数字 1/4" },
}

local function translator(input, seg, env)
    if input:sub(1, 1) ~= "#" then
        return
    end

    local elamite = ELAMITE[input]
    if elamite then
        yield(Candidate("number", seg.start, seg._end, elamite[1], elamite[2]))
        return
    end

    local text = input:match("^#(%d+)$")
    if not text then
        return
    end

    local n = tonumber(text)
    if not n or n > 1000000000000 then
        return
    end

    local signs, digits = render_number(n)
    yield(Candidate("number", seg.start, seg._end, signs,
        "六十进制 " .. digits))
end

return translator
