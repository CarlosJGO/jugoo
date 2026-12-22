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
    hl.dispatch(hl.dsp.window.fullscreen_state({
        window = target, internal = 2, client = 2, action = "set", layout_aware = false,
    }))
end

hl.window_rule({ match = { tag = "^jugoo-game$" }, decorate = false, sync_fullscreen = true })
return M
