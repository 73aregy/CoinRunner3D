-- Pure save-data normalization.
-- Old saves ({ best_score = n }) and current saves
-- ({ version = 2, best_score = n }) both load through this module.
-- Corrupt, negative, NaN, infinite or absurd values can never poison
-- the HUD or a later save.
local config = require "main.config"

local M = {}

function M.sanitize_best_score(value)
    if type(value) ~= "number" or value ~= value then
        return 0
    end
    if value == math.huge then
        return config.MAX_BEST_SCORE
    end
    if value == -math.huge or value <= 0 then
        return 0
    end
    return math.min(config.MAX_BEST_SCORE, math.floor(value))
end

function M.normalize(data)
    local best_score = 0
    if type(data) == "table" then
        -- Only best_score is part of the save contract. Reading it from an
        -- older or newer table is safe; unknown fields are deliberately not
        -- copied forward, so a corrupt table cannot grow the save file.
        best_score = M.sanitize_best_score(data.best_score)
    end
    return {
        version = config.SAVE_VERSION,
        best_score = best_score,
    }
end

function M.best_score_from(data)
    return M.normalize(data).best_score
end

return M
