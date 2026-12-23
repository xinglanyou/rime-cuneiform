-- 楔形转写：ASCII -> Unicode 亚述学转写
-- sz=š, s,=ṣ, t,=ṭ, j=ŋ, h=ḫ, ss=ś, '=ʾ, *=×, 0-9=₀-₉
-- 用 ~ 转义下一个字符（如 ~2 输出普通数字 2）。

local SUBSCRIPT = {
    ["0"] = "₀", ["1"] = "₁", ["2"] = "₂", ["3"] = "₃", ["4"] = "₄",
    ["5"] = "₅", ["6"] = "₆", ["7"] = "₇", ["8"] = "₈", ["9"] = "₉",
}

local function is_upper(c)
    return c >= "A" and c <= "Z"
end

local function convert(input)
    local out = {}
    local i = 1
    local n = #input

    while i <= n do
        local c = input:sub(i, i)
        local next_c = input:sub(i + 1, i + 1)

        if c == "~" then
            if i < n then
                out[#out + 1] = next_c
                i = i + 2
            else
                out[#out + 1] = "~"
                i = i + 1
            end
        elseif c == "s" or c == "S" then
            if next_c == "," then
                out[#out + 1] = is_upper(c) and "Ṣ" or "ṣ"
                i = i + 2
            elseif next_c == "z" or next_c == "Z" then
                out[#out + 1] = is_upper(c) and "Š" or "š"
                i = i + 2
            elseif next_c == "s" or next_c == "S" then
                out[#out + 1] = is_upper(c) and "Ś" or "ś"
                i = i + 2
            else
                out[#out + 1] = c
                i = i + 1
            end
        elseif c == "t" or c == "T" then
            if next_c == "," then
                out[#out + 1] = is_upper(c) and "Ṭ" or "ṭ"
                i = i + 2
            else
                out[#out + 1] = c
                i = i + 1
            end
        elseif c == "j" or c == "J" then
            out[#out + 1] = is_upper(c) and "Ŋ" or "ŋ"
            i = i + 1
        elseif c == "h" or c == "H" then
            out[#out + 1] = is_upper(c) and "Ḫ" or "ḫ"
            i = i + 1
        elseif c == "'" then
            out[#out + 1] = "ʾ"
            i = i + 1
        elseif c == "*" then
            out[#out + 1] = "×"
            i = i + 1
        elseif SUBSCRIPT[c] then
            out[#out + 1] = SUBSCRIPT[c]
            i = i + 1
        else
            out[#out + 1] = c
            i = i + 1
        end
    end

    return table.concat(out)
end

local function translator(input, seg, env)
    if input == "" or input:sub(1, 1) == "#" then
        return
    end

    local converted = convert(input)
    local comment = converted == input and "原文" or "转写"
    yield(Candidate("translit", seg.start, seg._end, converted, comment))
end

return translator
