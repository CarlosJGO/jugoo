-- Managed by Jugoo. A per-window override for games with broken class/content.
local M = {}
local tag = "jugoo-game"

-- Configuración → Juegos → Funciones de juego. Jugoo writes jugoo_juegos.lua
-- (out of git); without it the game features stay on.
local ok, state = pcall(require, "config.jugoo_juegos")
M.enabled = not (ok and type(state) == "table" and state.enabled == false)

function M.is_game(window)
    local tags = window and window.tags or {}
    if type(tags) == "string" then
        for value in tags:gmatch("[^,%s]+") do
            if value == tag or value == tag .. "*" then return true end
        end
    else
        for _, value in ipairs(tags) do
            if value == tag or value == tag .. "*" then return true end
        end
    end
    return false
end

local function screen(window)
    local monitor = window.monitor
    if not monitor then return end
    local scale = monitor.scale or 1
    return math.floor(monitor.width / scale), math.floor(monitor.height / scale)
end

-- A borderless game as big as the monitor goes fullscreen, so the bar does not
-- stay on top. Its size does not change, and it is not told (client = 0).
function M.fill_if_covering(window)
    local width, height = screen(window)
    if not width or window.fullscreen ~= 0 or not window.floating then return false end
    if window.size.x < width - 1 or window.size.y < height - 1 then return false end
    hl.dispatch(hl.dsp.window.fullscreen_state({
        window = "address:" .. window.address, internal = 2, client = 0, action = "set", layout_aware = false,
    }))
    return true
end

function M.mark_active()
    if not M.enabled then return end
    local window = hl.get_active_window()
    if not window or not window.mapped then return end
    local target = "address:" .. window.address
    -- Mark before moving: the gaming workspace's allowlist must see it first.
    hl.dispatch(hl.dsp.window.tag({ window = target, tag = "+" .. tag }))
    hl.dispatch(hl.dsp.window.set_prop({ window = target, prop = "decorate", value = "0" }))
    hl.dispatch(hl.dsp.window.set_prop({ window = target, prop = "sync_fullscreen", value = "1" }))
    hl.dispatch(hl.dsp.window.move({ window = target, workspace = "name:gaming", follow = true }))
    if window.fullscreen ~= 0 then return end
    -- Never forced to fullscreen: a windowed game would fight Hyprland over its
    -- size without end. A tiled one has lost its own size, so it is offered the
    -- whole screen: it takes it, or goes back to its size and is centred.
    local width, height = screen(window)
    if not window.floating then
        hl.dispatch(hl.dsp.window.float({ action = "set", window = target }))
        if width then
            hl.dispatch(hl.dsp.window.resize({ window = target, x = width, y = height, relative = false }))
        end
    end
    hl.dispatch(hl.dsp.window.center({ window = target }))
    hl.timer(function()
        local now = hl.get_window(target)
        if now and now.floating and not M.fill_if_covering(now) and now.fullscreen == 0 then
            hl.dispatch(hl.dsp.window.center({ window = target }))
        end
    end, { timeout = 500, type = "oneshot" })
end

hl.window_rule({ match = { tag = "^jugoo-game$" }, decorate = false, sync_fullscreen = true })
return M
