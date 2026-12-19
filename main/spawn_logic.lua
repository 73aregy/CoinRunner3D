-- Pure pattern generation. The controller injects a rand() function that
-- returns a number in [0, 1), which makes patterns deterministic in tests.
-- Every generated pattern is also accepted by M.is_fair(); the validator is
-- intentionally strict so malformed patterns can never reach gameplay.
local config = require "main.config"

local M = {}

M.MAX_COINS_PER_PATTERN = 7
M.MAX_OBSTACLES_PER_PATTERN = 3

local VALID_OBSTACLE_KINDS = {
    barrier = true,
    overhead = true,
    block = true,
}

local function is_finite_number(value)
    return type(value) == "number" and value == value
        and value ~= math.huge and value ~= -math.huge
end

local function clamp(value, minimum, maximum)
    if not is_finite_number(value) then
        value = minimum
    end
    return math.max(minimum, math.min(maximum, value))
end

local function random_unit(rand)
    local value = rand()
    if not is_finite_number(value) then
        return 0
    end
    -- Clamp defensively: a rand() returning exactly 1 must not create lane 4
    -- or an out-of-range table index.
    return clamp(value, 0, 0.999999999)
end

local function random_lane(rand)
    return 1 + math.floor(random_unit(rand) * 3)
end

local function shuffled_lanes(rand)
    local lanes = { 1, 2, 3 }
    for i = 3, 2, -1 do
        local j = 1 + math.floor(random_unit(rand) * i)
        lanes[i], lanes[j] = lanes[j], lanes[i]
    end
    return lanes
end

local function is_integer(value)
    return is_finite_number(value) and math.floor(value) == value
end

local function is_valid_lane(value)
    return is_integer(value) and value >= 1 and value <= 3
end

function M.speed_for_distance(distance)
    if not is_finite_number(distance) or distance < 0 then
        distance = 0
    end
    return math.min(config.MAX_SPEED, config.BASE_SPEED + distance * config.SPEED_PER_METER)
end

function M.score_for(distance, coins)
    if not is_finite_number(distance) or distance < 0 then
        distance = 0
    end
    if not is_finite_number(coins) or coins < 0 then
        coins = 0
    end
    return math.floor(distance) + math.floor(coins) * config.COIN_SCORE
end

function M.difficulty_for_distance(distance)
    if not is_finite_number(distance) or distance < 0 then
        distance = 0
    end
    return clamp(distance / 1400.0, 0.0, 1.0)
end

function M.minimum_gap(speed, difficulty)
    local base = clamp((is_finite_number(speed) and speed or config.BASE_SPEED) * 0.78, 11.5, 24.0)
    difficulty = clamp(difficulty or 0, 0, 1)
    return base * (0.92 - difficulty * 0.06)
end

function M.gap(rand, speed, difficulty)
    local base = clamp((is_finite_number(speed) and speed or config.BASE_SPEED) * 0.78, 11.5, 24.0)
    difficulty = clamp(difficulty or 0, 0, 1)
    local factor = clamp(0.92 + random_unit(rand) * 0.34 - difficulty * 0.06, 0.86, 1.26)
    return base * factor
end

local function coin_pattern(rand, arc)
    return {
        kind = "coins",
        lane = random_lane(rand),
        count = arc and 7 or 6,
        arc = arc == true,
        obstacles = {},
        coin_count = 0,
    }
end

local function obstacle_pattern(rand, difficulty)
    local lanes = shuffled_lanes(rand)
    local blocked_count = 1
    if difficulty > 0.18 and random_unit(rand) < 0.35 + difficulty * 0.45 then
        blocked_count = 2
    end

    local kinds = { "barrier", "overhead", "block" }
    local obstacles = {}
    for i = 1, blocked_count do
        local kind = kinds[1 + math.floor(random_unit(rand) * #kinds)]
        -- A full block is the harshest obstacle, so keep it rarer early.
        if kind == "block" and difficulty < 0.25 and random_unit(rand) < 0.65 then
            kind = "barrier"
        end
        obstacles[#obstacles + 1] = { lane = lanes[i], kind = kind }
    end

    return {
        kind = "obstacles",
        obstacles = obstacles,
        coin_lane = lanes[blocked_count + 1],
        coin_count = random_unit(rand) < 0.72 and 5 or 0,
    }
end

function M.next_pattern(rand, difficulty, distance)
    difficulty = clamp(difficulty or 0, 0, 1)
    if not is_finite_number(distance) or distance < 0 then
        distance = 0
    end

    -- Give the player a readable, safe opening.
    if distance < 58 then
        return coin_pattern(rand, false)
    end
    if distance < 105 and random_unit(rand) < 0.55 then
        return coin_pattern(rand, random_unit(rand) < 0.35)
    end

    local roll = random_unit(rand)
    local row_chance = 0.10 + difficulty * 0.10
    if roll < row_chance then
        local obstacle_kind = random_unit(rand) < 0.5 and "barrier" or "overhead"
        return {
            kind = obstacle_kind .. "_row",
            obstacles = {
                { lane = 1, kind = obstacle_kind },
                { lane = 2, kind = obstacle_kind },
                { lane = 3, kind = obstacle_kind },
            },
            coin_count = 0,
        }
    elseif roll < row_chance + 0.24 then
        return coin_pattern(rand, random_unit(rand) < 0.42)
    end
    return obstacle_pattern(rand, difficulty)
end

function M.pattern_counts(pattern)
    if type(pattern) ~= "table" then
        return 0, 0
    end
    local coins = 0
    if pattern.kind == "coins" and is_integer(pattern.count) then
        coins = clamp(pattern.count, 0, M.MAX_COINS_PER_PATTERN)
    elseif is_integer(pattern.coin_count) then
        coins = clamp(pattern.coin_count, 0, M.MAX_COINS_PER_PATTERN)
    end
    local obstacles = 0
    if type(pattern.obstacles) == "table" then
        obstacles = clamp(#pattern.obstacles, 0, M.MAX_OBSTACLES_PER_PATTERN)
    end
    return coins, obstacles
end

-- How far behind the pattern origin its last coin reaches. Scheduling must
-- clear this extent; otherwise a coin tail can overlap the next obstacle
-- row and visually guide the player into it.
function M.pattern_extent(pattern)
    if type(pattern) ~= "table" then
        return 0
    end
    if pattern.kind == "coins" and is_integer(pattern.count) then
        local count = clamp(pattern.count, 0, M.MAX_COINS_PER_PATTERN)
        return math.max(0, count - 1) * config.COIN_SPACING
    end
    if is_integer(pattern.coin_count) and pattern.coin_count > 0 then
        local count = clamp(pattern.coin_count, 0, M.MAX_COINS_PER_PATTERN)
        return math.max(0, (count - 1) * config.COIN_SPACING
            - config.OBSTACLE_COIN_LEAD)
    end
    return 0
end

function M.next_gap(rand, speed, difficulty, pattern)
    return math.max(
        M.gap(rand, speed, difficulty),
        M.pattern_extent(pattern) + config.PATTERN_CLEARANCE)
end

-- A pattern is fair when its structure is exact and either at least one lane
-- is passable by moving, or every lane uses the same jump/slide obstacle.
function M.is_fair(pattern)
    if type(pattern) ~= "table" or type(pattern.kind) ~= "string" then
        return false
    end

    if pattern.kind == "coins" then
        return is_valid_lane(pattern.lane)
            and is_integer(pattern.count)
            and pattern.count >= 1
            and pattern.count <= M.MAX_COINS_PER_PATTERN
            and type(pattern.arc) == "boolean"
            and type(pattern.obstacles) == "table"
            and #pattern.obstacles == 0
    end

    if type(pattern.obstacles) ~= "table" then
        return false
    end
    if not is_integer(pattern.coin_count)
        or pattern.coin_count < 0
        or pattern.coin_count > M.MAX_COINS_PER_PATTERN then
        return false
    end

    local seen_lanes = {}
    for _, obstacle in ipairs(pattern.obstacles) do
        if type(obstacle) ~= "table"
            or not is_valid_lane(obstacle.lane)
            or seen_lanes[obstacle.lane]
            or not VALID_OBSTACLE_KINDS[obstacle.kind] then
            return false
        end
        seen_lanes[obstacle.lane] = obstacle.kind
    end

    if pattern.kind == "barrier_row" or pattern.kind == "overhead_row" then
        local row_kind = pattern.kind == "barrier_row" and "barrier" or "overhead"
        return pattern.coin_count == 0
            and #pattern.obstacles == 3
            and seen_lanes[1] == row_kind
            and seen_lanes[2] == row_kind
            and seen_lanes[3] == row_kind
    end

    if pattern.kind ~= "obstacles" then
        return false
    end
    if #pattern.obstacles < 1 or #pattern.obstacles > 2 then
        return false
    end
    if pattern.coin_count > 0 then
        -- Coins must guide the player through a genuinely free lane.
        return is_valid_lane(pattern.coin_lane) and seen_lanes[pattern.coin_lane] == nil
    end
    return pattern.coin_lane == nil or (is_valid_lane(pattern.coin_lane)
        and seen_lanes[pattern.coin_lane] == nil)
end

return M
