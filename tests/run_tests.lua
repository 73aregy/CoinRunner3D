package.path = "./?.lua;" .. package.path

local config = require "main.config"
local gesture = require "main.gesture_input"
local touch_guard = require "main.touch_guard"
local player_logic = require "main.player_logic"
local spawn = require "main.spawn_logic"
local save_logic = require "main.save_logic"

local passed = 0
local function check(condition, message)
    if not condition then
        error("TEST FAILED: " .. message, 2)
    end
    passed = passed + 1
end

local function approx(a, b, epsilon)
    return math.abs(a - b) <= (epsilon or 0.001)
end

-- Gesture classification
check(gesture.classify(0, 0) == "tap", "small movement is a tap")
check(gesture.classify(90, 10) == "right", "right swipe")
check(gesture.classify(-90, 10) == "left", "left swipe")
check(gesture.classify(10, 90) == "up", "up swipe")
check(gesture.classify(10, -90) == "down", "down swipe")
check(gesture.classify(70, 69) == "right", "dominant axis wins")

-- Multi-touch guard: a second finger blocks the whole gesture until all
-- fingers that participated have been released.
local touch_state = touch_guard.new()
local touch_count, touch_blocked
touch_state, touch_count, touch_blocked = touch_guard.update(touch_state, {
    { id = 10, pressed = true, released = false },
})
check(touch_count == 1 and touch_state.active[10] and not touch_blocked,
    "first finger is tracked")
touch_state, touch_count, touch_blocked = touch_guard.update(touch_state, {
    { id = 10, pressed = false, released = false },
    { id = 11, pressed = true, released = false },
})
check(touch_count == 2 and touch_blocked, "second finger activates multi-touch guard")
check(not touch_guard.accept_single(touch_state, { released = true }),
    "multi-touch blocks the current single-touch gesture")
touch_state, touch_count, touch_blocked = touch_guard.update(touch_state, {
    { id = 10, pressed = false, released = false },
    { id = 11, pressed = false, released = true },
})
check(touch_count == 1 and touch_blocked, "guard remains while first finger stays down")
touch_state, touch_count, touch_blocked = touch_guard.update(touch_state, {
    { id = 10, pressed = false, released = true },
})
check(touch_count == 0 and touch_blocked and touch_state.rearm_pending,
    "guard stays latched through the final release")
check(not touch_guard.accept_single(touch_state, { released = true }),
    "last release cannot become a tap")
touch_state, touch_count, touch_blocked = touch_guard.update(touch_state, {
    { id = 12, pressed = true, released = false },
})
check(touch_count == 1 and not touch_blocked and touch_guard.accept_single(touch_state, { pressed = true }),
    "next independent press re-arms input")
touch_state, touch_count = touch_guard.update(touch_state, {
    { pressed = true, released = false },
})
check(touch_count == 1, "malformed touch entries are ignored")

-- Player movement
local player = player_logic.new()
check(player.lane == 2 and approx(player.x, 0), "player starts in center lane")
check(player_logic.move(player, -1), "move left changes lane")
check(not player_logic.move(player, -1), "lane is clamped at left edge")
for _ = 1, 30 do player_logic.update(player, 1 / 60) end
check(approx(player.x, config.LANES[1], 0.01), "player reaches left lane")

check(player_logic.jump(player), "grounded player can jump")
check(not player_logic.jump(player), "airborne player cannot double jump")
local apex = 0
for _ = 1, 90 do
    player_logic.update(player, 1 / 60)
    apex = math.max(apex, player.y)
end
check(apex > 1.55 and apex < 2.25, "jump apex is high enough for barriers")
check(player.grounded and approx(player.y, 0), "player lands")

player_logic.slide(player)
check(player_logic.is_sliding(player), "slide state is active")
check(not player_logic.collides(player, "overhead"), "slide clears overhead")
for _ = 1, 60 do player_logic.update(player, 1 / 60) end
check(not player_logic.is_sliding(player), "slide expires")

local standing = player_logic.new()
check(player_logic.collides(standing, "barrier"), "standing hits barrier")
check(player_logic.collides(standing, "block"), "standing hits block")
standing.y = 1.2
standing.grounded = false
check(not player_logic.collides(standing, "barrier"), "jump clears barrier")
check(player_logic.collides(standing, "overhead"), "jump does not clear overhead")

-- Speed, score and gaps
check(approx(spawn.speed_for_distance(0), config.BASE_SPEED), "base speed")
check(spawn.speed_for_distance(100000) == config.MAX_SPEED, "speed is capped")
check(spawn.score_for(123.9, 4) == 123 + 4 * config.COIN_SCORE, "score formula")

local seed = 123456789
local function rand()
    seed = (1103515245 * seed + 12345) % 2147483648
    return seed / 2147483648
end

for _ = 1, 500 do
    local gap = spawn.gap(rand, 24, 0.8)
    check(gap >= 9 and gap <= 32, "spawn gap stays in a playable range")
end

-- Pattern fairness across difficulties and distances
for i = 1, 3000 do
    local distance = i * 1.7
    local difficulty = spawn.difficulty_for_distance(distance)
    local pattern = spawn.next_pattern(rand, difficulty, distance)
    check(spawn.is_fair(pattern), "generated pattern is fair")
    if pattern.kind == "overhead_row" then
        for _, obstacle in ipairs(pattern.obstacles) do
            check(obstacle.kind == "overhead", "overhead row uses overhead obstacles")
        end
    end
    if pattern.kind == "barrier_row" then
        for _, obstacle in ipairs(pattern.obstacles) do
            check(obstacle.kind == "barrier", "barrier row uses barrier obstacles")
        end
    end
end

local opening = spawn.next_pattern(rand, 0, 0)
check(opening.kind == "coins", "opening pattern is safe coins")

-- Fast-fall into a slide: sliding in air must become active on landing.
local falling = player_logic.new()
check(player_logic.jump(falling), "fast-fall setup jump")
for _ = 1, 12 do player_logic.update(falling, 1 / 60) end
player_logic.slide(falling)
check(not player_logic.is_sliding(falling), "air slide is not active before landing")
for _ = 1, 30 do
    player_logic.update(falling, 1 / 60)
    if falling.grounded then break end
end
check(falling.grounded, "fast fall lands")
check(player_logic.is_sliding(falling), "slide activates after fast-fall landing")
check(not player_logic.collides(falling, "overhead"), "landed slide clears overhead")

-- Reset restores every gameplay field.
player_logic.reset(falling)
check(falling.lane == config.PLAYER_START_LANE and falling.y == 0 and falling.grounded,
    "reset restores player state")


-- Save normalization: corrupt, legacy and out-of-range data must never
-- produce a negative, fractional, NaN or unbounded best score.
local function eq(actual, expected, message)
    check(actual == expected, message .. " (expected " .. tostring(expected)
        .. ", got " .. tostring(actual) .. ")")
end
eq(save_logic.sanitize_best_score(nil), 0, "nil best score")
eq(save_logic.sanitize_best_score("123"), 0, "string best score")
eq(save_logic.sanitize_best_score(-5), 0, "negative best score")
eq(save_logic.sanitize_best_score(12.9), 12, "fractional best score floors")
eq(save_logic.sanitize_best_score(0 / 0), 0, "NaN best score")
eq(save_logic.sanitize_best_score(math.huge), config.MAX_BEST_SCORE, "infinite best score caps")
eq(save_logic.sanitize_best_score(-math.huge), 0, "negative infinite best score")
eq(save_logic.normalize(nil).best_score, 0, "missing save table")
eq(save_logic.normalize({ best_score = 321 }).best_score, 321, "legacy save migrates")
eq(save_logic.normalize({ version = 99, best_score = 654 }).best_score, 654,
    "newer save best score remains readable")
eq(save_logic.normalize({ version = 2, best_score = 10, extra = "drop" }).extra, nil,
    "unknown save fields are not copied forward")
eq(save_logic.normalize({ best_score = 10 }).version, config.SAVE_VERSION,
    "normalized save carries current version")

-- Pattern extent is the scheduling contract that prevents a coin tail from
-- overlapping the next obstacle row.
check(approx(spawn.pattern_extent({ kind = "coins", count = 7 }),
    6 * config.COIN_SPACING, 1e-9), "coin pattern extent")
check(approx(spawn.pattern_extent({ kind = "barrier_row", coin_count = 5 }),
    4 * config.COIN_SPACING - config.OBSTACLE_COIN_LEAD, 1e-9),
    "obstacle coin-tail extent")
eq(spawn.pattern_extent(nil), 0, "nil pattern extent")
check(approx(spawn.pattern_extent({ kind = "coins", count = 999 }),
    (spawn.MAX_COINS_PER_PATTERN - 1) * config.COIN_SPACING, 1e-9),
    "pattern extent caps corrupt counts")
local tail_pattern = { kind = "coins", count = 7 }
local scheduled_gap = spawn.next_gap(
    function() return 0 end, config.BASE_SPEED, 0, tail_pattern)
check(scheduled_gap >= spawn.pattern_extent(tail_pattern) + config.PATTERN_CLEARANCE,
    "next gap clears the previous coin tail")
local capped_coins, capped_obstacles = spawn.pattern_counts({
    kind = "barrier_row", coin_count = 999,
    obstacles = { {}, {}, {}, {}, {} },
})
eq(capped_coins, spawn.MAX_COINS_PER_PATTERN, "pattern coin count caps")
eq(capped_obstacles, spawn.MAX_OBSTACLES_PER_PATTERN, "pattern obstacle count caps")

-- Sliding cannot be refreshed forever by repeated down inputs.
local slider = player_logic.new()
check(player_logic.slide(slider), "first slide starts")
player_logic.update(slider, 0.2)
local remaining_slide = slider.sliding
check(not player_logic.slide(slider), "active slide does not refresh")
check(approx(slider.sliding, remaining_slide, 1e-9),
    "slide timer unchanged by repeat input")

-- Jump trajectory must be effectively refresh-rate independent.
local function jump_peak(step_dt)
    local jumper = player_logic.new()
    player_logic.jump(jumper)
    local peak = 0
    for _ = 1, math.floor(1.2 / step_dt) do
        player_logic.update(jumper, step_dt)
        peak = math.max(peak, jumper.y)
    end
    return peak
end
local peak_20 = jump_peak(0.05)
local peak_60 = jump_peak(1 / 60)
local peak_120 = jump_peak(1 / 120)
check(approx(peak_20, peak_60, 0.01), "jump peak stable at 20 vs 60 Hz")
check(approx(peak_120, peak_60, 0.01), "jump peak stable at 120 vs 60 Hz")
check(peak_60 > 1.9 and peak_60 < 2.05, "jump peak remains in tuned range")

print(string.format("OK: %d checks passed", passed))
