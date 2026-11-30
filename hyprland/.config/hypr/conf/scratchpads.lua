-- Scratchpads: workspaces "especiais" que aparecem/somem por cima dos normais.
-- Ao criar o workspace especial vazio, abre o app correspondente (substitui o on_created_empty obsoleto).
local mod = require("conf.vars").mod

local ao_criar = {
    ["special:terminal"] = "kitty --class kitty-dropdown -o env=SEM_FETCH=1",
    ["special:musica"]   = "'/opt/YouTube Music/youtube-music'",
}

hl.on("workspace.created", function(ws)
    if not ws or not ws.is_empty then return end
    local cmd = ao_criar[ws.name]
    if cmd then hl.exec_cmd(cmd) end
end)

-- Terminal suspenso (Super+T)
hl.window_rule({
    name    = "dropdown-terminal",
    match   = { class = "^kitty-dropdown$" },
    float   = true,
    size    = "monitor_w*0.6 monitor_h*0.55",
    center  = true,
    opacity = "0.88 0.88",
})
hl.bind(mod .. " + T", hl.dsp.workspace.toggle_special("terminal"), { description = "Terminal suspenso" })

-- YouTube Music (Super+M)
hl.window_rule({
    name      = "musica",
    match     = { class = "^com\\.github\\.th-ch\\.youtube-music$" },
    workspace = "special:musica silent",
    float     = true,
    size      = "monitor_w*0.7 monitor_h*0.75",
    center    = true,
})
-- Super+M: puxa a janela de volta se ela escapou do scratchpad e, ao mostrar,
-- reajusta tamanho/posição ao monitor atual. Sem isso, ao abrir no outro monitor
-- (o HDMI fica em pé), a janela mantém posição/tamanho do anterior e some da tela.
local YTM = "com.github.th-ch.youtube-music"

local function ajustar(w, m)
    local mw, mh = m.width, m.height
    if m.transform % 2 == 1 then mw, mh = mh, mw end -- monitor rotacionado
    local alvo = "address:" .. w.address
    hl.dispatch(hl.dsp.window.resize({ x = math.floor(mw * 0.7), y = math.floor(mh * 0.75), window = alvo }))
    hl.dispatch(hl.dsp.window.center({ window = alvo }))
end

local function musica_visivel()
    local m  = hl.get_active_monitor()
    local sp = m and m.active_special_workspace
    return sp and sp.name == "special:musica"
end

hl.bind(mod .. " + M", function()
    local janela
    for _, w in ipairs(hl.get_windows() or {}) do
        if w.class == YTM then janela = w break end
    end

    if janela and (janela.workspace and janela.workspace.name) ~= "special:musica" then
        -- escapou pra um workspace normal: devolve pro scratchpad
        hl.dispatch(hl.dsp.window.move({ workspace = "special:musica", follow = false, window = "address:" .. janela.address }))
    elseif musica_visivel() then
        hl.dispatch(hl.dsp.workspace.toggle_special("musica")) -- esconder
        return
    end

    if not musica_visivel() then
        hl.dispatch(hl.dsp.workspace.toggle_special("musica")) -- mostrar no monitor atual
    end
    if janela then ajustar(janela, hl.get_active_monitor()) end
end, { description = "YouTube Music (scratchpad)" })
