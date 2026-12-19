-- Pure swipe classification. No Defold APIs are used here, so this module
-- can be unit-tested with a plain Lua interpreter.
local M = {}

M.DEFAULT_THRESHOLD = 56

-- dx/dy are in logical display pixels. Defold input y grows upwards,
-- therefore a positive dy is an upward swipe.
function M.classify(dx, dy, threshold)
    if type(dx) ~= "number" or type(dy) ~= "number" or dx ~= dx or dy ~= dy then
        return "tap"
    end
    threshold = threshold or M.DEFAULT_THRESHOLD
    if type(threshold) ~= "number" or threshold ~= threshold or threshold < 0 then
        threshold = M.DEFAULT_THRESHOLD
    end
    local abs_dx = math.abs(dx)
    local abs_dy = math.abs(dy)
    if math.max(abs_dx, abs_dy) < threshold then
        return "tap"
    end
    if abs_dx > abs_dy then
        return dx > 0 and "right" or "left"
    end
    return dy > 0 and "up" or "down"
end

return M
