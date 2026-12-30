-- Managed by Jugoo acomodador.py. Prefer editing the copy under packaging/hyprland/.
-- Window / layer rules for com.jugoo.Shell surfaces (float popups, no focus fights).

-- Generic Jugoo floating surfaces positioned by the shell.
-- Exclude "Jugoo Qt Center" (^Jugoo [^Q]): that rule's no_focus/suppress_event
-- would stick across merges and block reopen after hide (RE2 has no lookahead).
hl.window_rule({
    name = "shell-popups",
    match = { title = "^Jugoo [^Q]" },
    float = true,
    center = false,
    persistent_size = false,
    no_focus = true,
    no_initial_focus = true,
    focus_on_activate = false,
    suppress_event = "activate activatefocus",
})

hl.window_rule({
    name = "NO-FOCUS-SHELL-NOTIFICATIONS",
    match = {
        class = "^com\\.jugoo\\.Shell$",
        title = "^Jugoo Notification Toast",
    },
    no_focus = true,
    no_initial_focus = true,
    focus_on_activate = false,
    suppress_event = "activate activatefocus",
})

-- Rustica is the dedicated music player; always keep it on the music workspace.
-- It opens there in the background: no workspace switch, no focus.
hl.window_rule({
    name = "MUSICA-RUSTICA",
    match = {
        class = "^rustica$",
    },
    workspace = "name:Musica silent",
    no_initial_focus = true,
    focus_on_activate = false,
    suppress_event = "activate activatefocus",
})

hl.window_rule({
    name = "MUSICA-YOUTUBE-MUSIC",
    match = {
        class = "^zen$",
        title = ".*YouTube Music.*",
    },
    workspace = "name:Musica",
})

-- Grouped-notifications card: kept under the notifications popup. A border or
-- shadow would show around the popup while the card rests behind it. No
-- animation by default (mapping and sinking it behind the popup are instant);
-- Jugoo lifts no_anim per move so Hyprland slides it out and back with
-- windowsMove.
hl.window_rule({
    name = "SHELL-NOTIFICATION-DECK",
    match = {
        class = "^com\\.jugoo\\.Shell$",
        title = "^Jugoo Notification Deck$",
    },
    float = true,
    center = false,
    persistent_size = false,
    -- Focusable so the pointer (and the scroll wheel) stays on it instead of
    -- going to the window behind; it still never takes focus by itself.
    no_focus = false,
    no_initial_focus = true,
    -- Hovering it keeps keyboard focus on the popup: losing it would swap the
    -- popup's border to the inactive colours on every crossing.
    no_follow_mouse = true,
    focus_on_activate = false,
    suppress_event = "activate activatefocus",
    border_size = 0,
    no_shadow = true,
    no_anim = true,
})

local interactive = {
    { "SHELL-APP-LAUNCHER", "^Jugoo Launcher$" },
    { "SHELL-CLIPBOARD-PICKER", "^Jugoo Clipboard$" },
    { "SHELL-SETTINGS", "^Jugoo Configuraciones$" },
    { "SHELL-TASKS", "^Jugoo Tasks$" },
}

for _, entry in ipairs(interactive) do
    hl.window_rule({
        name = entry[1],
        match = { title = entry[2] },
        float = true,
        center = false,
        persistent_size = false,
        no_focus = false,
        no_initial_focus = false,
        focus_on_activate = true,
    })
end

-- Qt central menu + clipboard: floating centered cards. Never compositor-fullscreen.
-- Do NOT pin `size` here: a fixed size clipped the right rail when opening Ajustes.
-- Titles must start with "Jugoo Qt" so they stay outside shell-popups (^Jugoo [^Q]).
-- Prefix match: Qt/Wayland may append " — Jugoo Qt Center" (app display name).
-- Exact / suffix-only: do NOT use a bare "^Jugoo Qt Center" — notifications
-- titles end with " — Jugoo Qt Center" and must not inherit center=true.
local qt_cards = {
    { "SHELL-QT-CENTER", "^Jugoo Qt Center($| —)" },
    { "SHELL-QT-CLIPBOARD", "^Jugoo Qt Clipboard.*$" },
    { "SHELL-QT-EMOJI", "^Jugoo Qt Emoji.*$" },
}

for _, entry in ipairs(qt_cards) do
    hl.window_rule({
        name = entry[1],
        match = { title = entry[2] },
        float = true,
        center = true,
        persistent_size = false,
        fullscreen = false,
        suppress_event = "fullscreen maximize",
        no_focus = false,
        no_initial_focus = false,
        focus_on_activate = true,
        border_size = 0,
        no_shadow = true,
        no_anim = true,
    })
end

-- Qt notifications popup + side deck: anchored under the bell (not compositor-centered).
-- Hyprland matches the whole title; .* also accepts the Qt display-name suffix.
local qt_notification_cards = {
    { "SHELL-QT-NOTIFICATIONS", "^Jugoo Qt Notifications.*$" },
    { "SHELL-QT-NOTIFICATION-DECK", "^Jugoo Qt Notification Deck.*$" },
}

for _, entry in ipairs(qt_notification_cards) do
    hl.window_rule({
        name = entry[1],
        match = { title = entry[2] },
        float = true,
        center = false,
        persistent_size = false,
        fullscreen = false,
        suppress_event = "fullscreen maximize",
        no_focus = false,
        opacity = "1.0 override",
        no_initial_focus = entry[1] == "SHELL-QT-NOTIFICATION-DECK",
        no_follow_mouse = entry[1] == "SHELL-QT-NOTIFICATION-DECK",
        focus_on_activate = entry[1] ~= "SHELL-QT-NOTIFICATION-DECK",
        border_size = 0,
        no_shadow = true,
        no_anim = false,
    })
end

-- They open by themselves (qml/stage): until then the window is empty, and
-- blurring it would show its whole rectangle. Jugoo turns the blur on once it is open.
hl.window_rule({
    name = "SHELL-QT-EMERGE",
    match = { title = "^Jugoo Qt (Center($| —)|Clipboard|Emoji|Notifications|Notification Toast|Crono).*$" },
    no_blur = true,
})

hl.window_rule({
    name = "SHELL-QT-NOTIFICATION-TOAST",
    match = { title = "^Jugoo Qt Notification Toast.*$" },
    float = true,
    center = false,
    persistent_size = false,
    -- Allow pointer input. no_focus makes Hyprland skip the toast when
    -- hit-testing; no_initial_focus/no_follow_mouse prevent focus stealing.
    no_focus = false,
    no_initial_focus = true,
    no_follow_mouse = true,
    focus_on_activate = false,
    suppress_event = "activate activatefocus fullscreen maximize",
    pin = true,
    border_size = 0,
    no_shadow = true,
    no_anim = false,
})

-- Passive volume HUD is a layer, so fullscreen and special workspaces cannot
-- hide it or subject it to normal-window workspace routing. As the question
-- about a monitor, it animates itself.
hl.layer_rule({
    name = "SHELL-QT-VOLUME-OSD",
    match = { namespace = "^shell-(volume-osd|monitor-confirm|assistant)$" },
    no_anim = true,
})

-- Shell-managed layers animate their own contents; avoid a second transition.
hl.layer_rule({
    name = "SHELL-QT-NOTIFICATION-WHISPER",
    match = { namespace = "^shell-notification-whisper$" },
    no_anim = true,
})

hl.layer_rule({
    name = "jugoo-puertas-no-anim",
    match = {
        namespace = "^shell-(app-launcher|clipboard-picker|steam-games|radial-launcher)$",
    },
    no_anim = true,
})

-- These panels resize their actual layer surface in QML, with fixed top/left.
hl.layer_rule({
    name = "SHELL-QT-PANELS",
    match = { namespace = "^shell-qt-panel-(network|bluetooth|power)$" },
    no_anim = true,
    blur = true,
    -- They unfold inside their surface: no blur where there is still nothing.
    ignore_alpha = 0.05,
})

-- The same without blur, and the layer where the bar icons jump.
hl.layer_rule({
    name = "SHELL-QT-STAGE",
    match = { namespace = "^shell-qt-(stage|space|panel-(tasks|weather|clock|memory|pinned|ask|media|workspace))$" },
    no_anim = true,
})


-- Workspaces that open in their own way (qml/SpaceWindow.qml). Jugoo draws over
-- them, and sets JUGOO_SPACES while it is there to do it (qt/runtime/espacios.py).
-- The other workspaces keep the animations of config/animations.lua, which leaves
-- them in SPECIAL_WORKSPACE_IN, SPECIAL_WORKSPACE_OUT, FADE_SWITCH and WORKSPACES.
-- An older Hyprland without these events only loses the delays.

-- Scratch: the cat of the bar rips the screen open to it. It fades behind the
-- rips instead of coming down, and not before they are open.
pcall(hl.workspace_rule, { workspace = "special:scratch", animation = "fade" })
if SPECIAL_WORKSPACE_IN then
    hl.curve("jugooClaw", { type = "bezier", points = { { 0.9, 0 }, { 0.95, 0.35 } } })
    pcall(hl.on, "workspace.special_active", function(workspace)
        if workspace and workspace.name == "special:scratch" and JUGOO_SPACES then
            hl.animation({ leaf = "specialWorkspaceIn", enabled = true, speed = 2.6, bezier = "jugooClaw", style = "fade" })
        elseif not (workspace and workspace.name == "special:minimizados" and JUGOO_SPACES) then
            hl.animation(SPECIAL_WORKSPACE_IN)
        end
    end)
end

-- Minimized: each window travels in a toy capsule (qml/CapsuleWindow.qml), between
-- its place and the bar. Here Jugoo is told which ones move and where, and those
-- that arrive are hidden until their capsule opens. If Jugoo never says so, they
-- are shown anyway.
if SPECIAL_WORKSPACE_IN and SPECIAL_WORKSPACE_OUT and FADE_SWITCH then
    local minimized, hidden = "special:minimizados", "jugoo-capsule"
    local latest = 700              -- ms a window may be hidden
    local kept, open_on = {}, {}    -- the windows that are there; the monitors where it is open
    local turns, fades = {}, 0      -- which hiding of each window is the last one
    pcall(hl.workspace_rule, { workspace = minimized, animation = "fade" })
    hl.window_rule({
        name = "SHELL-CAPSULE",
        match = { tag = hidden },
        opacity = "0.0 override 0.0 override 0.0 override",
        no_blur = true,
        no_shadow = true,
    })
    local function windows_there()
        local all = {}
        for _, window in ipairs(hl.get_workspace_windows(minimized) or {}) do
            if not window.hidden then all[#all + 1] = window end
        end
        return all
    end
    local function spot(window)
        return string.format("%d:%d:%d:%d", window.at.x, window.at.y, window.size.x, window.size.y)
    end
    local function tell(monitor, moves)
        if #moves > 0 then
            hl.dispatch(hl.dsp.event("jugoo-capsules," .. monitor.name .. "," .. table.concat(moves, ";")))
        end
    end
    local function fade(speed)      -- none: at once
        fades = fades + 1
        local mine = fades
        hl.animation({ leaf = "fadeSwitch", enabled = speed ~= nil, speed = speed or 1, bezier = FADE_SWITCH.bezier })
        hl.timer(function() if fades == mine then hl.animation(FADE_SWITCH) end end, { timeout = 400, type = "oneshot" })
    end
    local function show(window)
        turns[window.address] = nil
        hl.dispatch(hl.dsp.window.tag({ tag = "-" .. hidden, window = window }))
    end
    local function hide(window)
        local address, mine = window.address, {}
        turns[address] = mine
        fade()
        hl.dispatch(hl.dsp.window.tag({ tag = "+" .. hidden, window = window }))
        hl.timer(function()
            if turns[address] == mine then turns[address] = nil; pcall(show, window) end
        end, { timeout = latest, type = "oneshot" })
    end
    function JUGOO_CAPSULE_OPEN(address)
        if not turns[address] then return end
        fade(1.6)
        pcall(function() show(hl.get_window("address:" .. address)) end)
    end
    -- A reload forgets the timers: nothing stays hidden.
    pcall(function()
        for _, window in ipairs(hl.get_windows()) do show(window) end
        for _, window in ipairs(windows_there()) do kept[window.address] = true end
    end)

    pcall(hl.on, "workspace.special_active", function(workspace, monitor)
        if not monitor then return end
        local before = open_on[monitor.name]
        local now = workspace ~= nil and workspace.name == minimized
        open_on[monitor.name] = now
        if not JUGOO_SPACES then
            hl.animation(SPECIAL_WORKSPACE_OUT)
            return
        end
        if now == (before or false) then return end
        local moves = {}
        if now then
            hl.animation({ leaf = "specialWorkspaceIn", enabled = true, speed = 1.2, bezier = "jugooClaw", style = "fade" })
            for _, window in ipairs(windows_there()) do
                kept[window.address] = true
                hide(window)
                moves[#moves + 1] = window.address .. " - " .. spot(window)
            end
        else
            hl.animation({ leaf = "specialWorkspaceOut", enabled = true, speed = 1, bezier = SPECIAL_WORKSPACE_OUT.bezier, style = "fade" })
            hl.timer(function() hl.animation(SPECIAL_WORKSPACE_OUT) end, { timeout = 150, type = "oneshot" })
            if workspace == nil then    -- another one on top of it has its own way
                for _, window in ipairs(windows_there()) do
                    moves[#moves + 1] = window.address .. " " .. spot(window) .. " -"
                end
            end
        end
        tell(monitor, moves)
    end)

    -- Hyprland gives the address of a closed window to another one.
    pcall(hl.on, "window.close", function(window) kept[window.address], turns[window.address] = nil, nil end)

    pcall(hl.on, "window.move_to_workspace", function(window, workspace)
        local address = window.address
        local monitor = window.monitor
        local visible = false
        for _, on in pairs(open_on) do visible = visible or on end
        if workspace.name == minimized then
            local new = not kept[address]
            kept[address] = true
            if new and not visible and JUGOO_SPACES and monitor then
                tell(monitor, { address .. " " .. spot(window) .. " -" })
            end
        elseif kept[address] then
            kept[address] = nil
            if not JUGOO_SPACES or not (visible or workspace.visible) then return end
            local start = visible and spot(window) or "-"
            hide(window)
            -- Its new place is not known until it is in it.
            hl.timer(function()
                pcall(function() tell(window.monitor, { address .. " " .. start .. " " .. spot(window) }) end)
            end, { timeout = 1, type = "oneshot" })
        end
    end)
end

-- Gaming and music: what Jugoo draws (a herd of invaders, a guitar string) covers
-- the screen, and the change waits underneath until it says that it is all
-- covered. If it never does, it ends by itself.
if WORKSPACES then
    hl.curve("jugooWait", { type = "bezier", points = { { 0.97, 0 }, { 0.99, 0.02 } } })
    local own = { gaming = true, Musica = true }
    local shown, waiting = nil, false   -- which of them is open
    local clock, entered = 0, 0         -- which change this is, and the one that is still coming in
    local covered = 300  -- ms they take to cover it: leaving before, they just turn back
    local function pace(speed, bezier)
        hl.animation({ leaf = "workspaces", enabled = true, speed = speed, bezier = bezier, style = WORKSPACES.style })
    end
    local function at_once()
        waiting = false
        pace(0.1, WORKSPACES.bezier)
        hl.timer(function() if not waiting then hl.animation(WORKSPACES) end end, { timeout = 60, type = "oneshot" })
    end
    function JUGOO_SPACE_NOW()
        if waiting then at_once() end
    end
    pcall(hl.on, "workspace.active", function(workspace)
        local now = workspace ~= nil and own[workspace.name] and workspace.name or nil
        if now == shown or not JUGOO_SPACES then
            shown, waiting = now, false
            hl.animation(WORKSPACES)
            return
        end
        shown = now
        clock = clock + 1
        if now then
            entered = clock
            local mine = clock
            hl.timer(function() if entered == mine then entered = 0 end end, { timeout = covered, type = "oneshot" })
        elseif entered ~= 0 then
            entered = 0
            at_once()
            return
        end
        waiting = true
        pace(7, "jugooWait")
    end)
end

-- Detached notes are ordinary editable, movable windows, independent of overlays.
hl.window_rule({
    name = "SHELL-QT-QUICK-NOTE",
    match = { title = "^Jugoo Qt Quick Note [0-9a-f]+.*$" },
    float = true,
    opacity = "1.0 override",
    center = false,
    persistent_size = false,
    no_focus = false,
    no_initial_focus = false,
    focus_on_activate = true,
    border_size = 0,
    -- It swings from its pin (qml/stage/Pinned.qml): Jugoo gives it its shadow
    -- once it is still.
    no_blur = true,
    no_shadow = true,
    no_anim = true,
})

-- Timer and stopwatch: stays open (and on every workspace) until it is closed.
hl.window_rule({
    name = "SHELL-QT-CRONO",
    match = { title = "^Jugoo Qt Crono.*$" },
    float = true,
    pin = true,
    center = false,
    persistent_size = false,
    fullscreen = false,
    suppress_event = "fullscreen maximize",
    opacity = "1.0 override",
    no_focus = false,
    -- It also opens by itself when the time is up: it must not take the keyboard then.
    no_initial_focus = true,
    focus_on_activate = true,
    border_size = 0,
    no_shadow = true,
    no_anim = true,
})
