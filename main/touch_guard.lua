-- Tracks fingers from Defold's TOUCH_MULTI action.
-- A second finger cancels the current swipe/tap. The guard stays armed through
-- the final release so that the tail-end single-touch event cannot be read as
-- a tap; the next independent press safely re-arms normal input.
local M = {}

function M.new()
    return {
        active = {},
        count = 0,
        blocked = false,
        rearm_pending = false,
    }
end

function M.update(state, touches)
    if type(state) ~= "table" then
        state = M.new()
    end
    if type(state.active) ~= "table" then
        state.active = {}
    end
    if type(touches) == "table" then
        local has_new_press = false
        for _, touch in ipairs(touches) do
            if type(touch) == "table" and type(touch.id) == "number" then
                if touch.released then
                    state.active[touch.id] = nil
                else
                    state.active[touch.id] = true
                    if touch.pressed then
                        has_new_press = true
                    end
                end
            end
        end
        local count = 0
        for _ in pairs(state.active) do
            count = count + 1
        end
        state.count = count

        if count > 1 then
            state.blocked = true
            state.rearm_pending = false
        elseif count == 0 and state.blocked then
            state.rearm_pending = true
        elseif count == 1 and state.blocked and state.rearm_pending and has_new_press then
            -- A new finger arrived only after all cancelled fingers were up.
            state.blocked = false
            state.rearm_pending = false
        end
    end
    return state, state.count, state.blocked
end

function M.accept_single(state, action)
    if type(state) ~= "table" or not state.blocked then
        return true
    end
    -- Event ordering can differ by platform: a new single-touch press may be
    -- dispatched before the corresponding TOUCH_MULTI press. Re-arm here too.
    if type(action) == "table" and action.pressed
        and state.count == 0 and state.rearm_pending then
        state.blocked = false
        state.rearm_pending = false
        return true
    end
    return false
end

return M
