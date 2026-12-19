-- Pure player movement and collision rules.
local config = require "main.config"

local M = {}

function M.new()
    return {
        lane = config.PLAYER_START_LANE,
        x = config.LANES[config.PLAYER_START_LANE],
        y = 0.0,
        vy = 0.0,
        grounded = true,
        sliding = 0.0,
    }
end

function M.reset(state)
    local fresh = M.new()
    for key, value in pairs(fresh) do
        state[key] = value
    end
    return state
end

function M.move(state, direction)
    if type(direction) ~= "number" or direction ~= direction or direction == 0 then
        return false
    end
    direction = direction > 0 and 1 or -1
    local next_lane = math.max(1, math.min(3, state.lane + direction))
    local changed = next_lane ~= state.lane
    state.lane = next_lane
    return changed
end

function M.jump(state)
    if not state.grounded then
        return false
    end
    state.grounded = false
    state.sliding = 0.0
    state.vy = config.JUMP_VELOCITY
    return true
end

function M.slide(state)
    if M.is_sliding(state) then
        return false
    end
    state.sliding = config.SLIDE_DURATION
    if not state.grounded then
        state.vy = math.min(state.vy, config.FAST_FALL_VELOCITY)
    end
    return true
end

function M.is_sliding(state)
    return state.sliding > 0 and state.grounded
end

local MAX_STEP = 1 / 240

local function step(state, dt)
    if state.sliding > 0 then
        state.sliding = math.max(0.0, state.sliding - dt)
    end

    if not state.grounded or state.y > 0 then
        state.vy = state.vy + config.GRAVITY * dt
        state.y = state.y + state.vy * dt
        if state.y <= 0 then
            state.y = 0.0
            state.vy = 0.0
            state.grounded = true
        end
    end

    local target_x = config.LANES[state.lane]
    local max_step = config.LANE_CHANGE_SPEED * dt
    if state.x < target_x then
        state.x = math.min(target_x, state.x + max_step)
    elseif state.x > target_x then
        state.x = math.max(target_x, state.x - max_step)
    end
end

-- Fixed-size substeps keep jump height and landing time effectively
-- identical at 20, 30, 60 and 120 Hz instead of letting semi-implicit
-- Euler drift with the display refresh rate.
function M.update(state, dt)
    if type(dt) ~= "number" or dt ~= dt or dt < 0 then
        dt = 0
    end
    dt = math.min(dt, 0.05)
    while dt > 0 do
        local step_dt = math.min(dt, MAX_STEP)
        step(state, step_dt)
        dt = dt - step_dt
    end
end

-- Lane proximity is checked by the controller. This function only decides
-- whether the player's vertical state clears the obstacle kind.
function M.collides(state, obstacle_kind)
    if obstacle_kind == "barrier" then
        return state.y < 0.85
    elseif obstacle_kind == "overhead" then
        return not M.is_sliding(state)
    elseif obstacle_kind == "block" then
        return true
    end
    return false
end

return M
