-- Managed by Jugoo. A per-window override for games with broken class/content.
local M = {}
local tag = "jugoo-game"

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
