-- Atalhos com { description = "..." } aparecem na colinha (Super+F1)
local v   = require("conf.vars")
local mod = v.mod

-- Esconde o scratchpad que estiver aberto no monitor atual (se houver)
local function esconder_scratchpad()
    local m  = hl.get_active_monitor()
    local sp = m and m.active_special_workspace
    if sp then
        hl.dispatch(hl.dsp.workspace.toggle_special((sp.name:gsub("^special:", ""))))
    end
end

-- Super+Enter sempre abre o terminal no workspace normal, mesmo com um scratchpad na tela
hl.bind(mod .. " + Return", function()
    esconder_scratchpad()
    hl.exec_cmd(v.terminal)
end, { description = "Abrir terminal (kitty)" })

hl.bind(mod .. " + Q",         hl.dsp.window.close(),                   { description = "Fechar janela" })
hl.bind(mod .. " + SHIFT + M", hl.dsp.exec_cmd("~/.config/waybar/scripts/energia.sh"), { description = "Menu de energia (bloquear/sair/reiniciar/desligar)" })
hl.bind(mod .. " + E",         hl.dsp.exec_cmd(v.fileManager),          { description = "Gerenciador de arquivos" })
hl.bind(mod .. " + B",         hl.dsp.exec_cmd("firefox"),              { description = "Abrir navegador (Firefox)" })
hl.bind(mod .. " + V",         hl.dsp.window.float({ action = "toggle" }), { description = "Alternar janela flutuante/lado a lado" })
hl.bind(mod .. " + Space",     hl.dsp.exec_cmd(v.menu),                 { description = "Abrir menu de apps (fuzzel)" })
hl.bind(mod .. " + F",         hl.dsp.window.fullscreen(),              { description = "Tela cheia" })
hl.bind(mod .. " + P",         hl.dsp.window.pseudo(),                  { description = "Pseudo-tile (mantém tamanho no tiling)" })
hl.bind(mod .. " + J",         hl.dsp.layout("togglesplit"),            { description = "Girar divisão (horizontal/vertical)" })
hl.bind(mod .. " + L",         hl.dsp.exec_cmd("hyprlock"),             { description = "Bloquear tela" })
hl.bind(mod .. " + SHIFT + V", hl.dsp.exec_cmd("cliphist list | fuzzel --dmenu | cliphist decode | wl-copy"), { description = "Histórico da área de transferência" })
hl.bind("Print",               hl.dsp.exec_cmd('grim -g "$(slurp)" - | wl-copy'), { description = "Print de uma área (copia)" })
hl.bind("SHIFT + Print",       hl.dsp.exec_cmd("grim - | wl-copy"),     { description = "Print da tela inteira (copia)" })
-- Alternativas pra teclado sem Print
hl.bind(mod .. " + SHIFT + P", hl.dsp.exec_cmd('grim -g "$(slurp)" - | wl-copy'), { description = "Print de uma área (copia)" })
hl.bind(mod .. " + CTRL + P",  hl.dsp.exec_cmd("grim - | wl-copy"),     { description = "Print da tela inteira (copia)" })
hl.bind(mod .. " + F1",        hl.dsp.exec_cmd("~/.config/hypr/scripts/atalhos.sh"), { description = "Esta colinha de atalhos" })
hl.bind(mod .. " + W",         hl.dsp.exec_cmd("~/.config/hypr/scripts/wallpaper.sh"), { description = "Trocar papel de parede" })
hl.bind(mod .. " + N",         hl.dsp.exec_cmd("swaync-client -t -sw"),              { description = "Central de notificações" })
hl.bind(mod .. " + SHIFT + N", hl.dsp.exec_cmd("~/.config/hypr/scripts/luz-noturna.sh"), { description = "Liga/desliga luz noturna" })
hl.bind(mod .. " + D",         hl.dsp.exec_cmd("~/.config/hypr/scripts/dock.sh --toggle"), { description = "Liga/desliga o dock" })
hl.bind(mod .. " + SHIFT + W", hl.dsp.exec_cmd("~/.config/hypr/scripts/widgets/widgets.sh --toggle"), { description = "Widgets do monitor em pé: completo → mínimo → desligado" })
hl.bind(mod .. " + C",         hl.dsp.exec_cmd("~/.config/hypr/scripts/cor.sh"),      { description = "Conta-gotas (copia cor em hex)" })

-- Foco com Super + setas
hl.bind(mod .. " + left",  hl.dsp.focus({ direction = "left" }),  { description = "Focar janela à esquerda" })
hl.bind(mod .. " + right", hl.dsp.focus({ direction = "right" }), { description = "Focar janela à direita" })
hl.bind(mod .. " + up",    hl.dsp.focus({ direction = "up" }),    { description = "Focar janela acima" })
hl.bind(mod .. " + down",  hl.dsp.focus({ direction = "down" }),  { description = "Focar janela abaixo" })

-- Workspaces: Super + [0-9] / mover janela: Super + Shift + [0-9]
for i = 1, 10 do
    local key = i % 10
    hl.bind(mod .. " + " .. key,         hl.dsp.focus({ workspace = i }),       { description = "Ir pro workspace " .. i })
    hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }), { description = "Mover janela pro workspace " .. i })
end

-- Scratchpad genérico
hl.bind(mod .. " + S",         hl.dsp.workspace.toggle_special("magic"),            { description = "Mostrar/esconder scratchpad magic" })
-- Super+Shift+S alterna: janela num scratchpad volta pro workspace atual; senão vai pro magic
hl.bind(mod .. " + SHIFT + S", function()
    local w = hl.get_active_window()
    if not w then return end
    local ws = w.workspace
    if ws and ws.special then
        local m    = hl.get_active_monitor()
        local alvo = m and m.active_workspace
        if not alvo then return end
        local addr = "address:" .. w.address
        hl.dispatch(hl.dsp.window.move({ workspace = alvo.id, follow = false, window = addr }))
        esconder_scratchpad()
        hl.dispatch(hl.dsp.focus({ window = addr }))
    else
        hl.dispatch(hl.dsp.window.move({ workspace = "special:magic" }))
    end
end, { description = "Mandar janela pro scratchpad magic / tirar do scratchpad" })

-- Mouse
hl.bind(mod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }), { description = "Próximo workspace (rodinha)" })
hl.bind(mod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }), { description = "Workspace anterior (rodinha)" })
hl.bind(mod .. " + mouse:272",  hl.dsp.window.drag(),   { description = "Arrastar janela (clique esquerdo)", mouse = true })
hl.bind(mod .. " + mouse:273",  hl.dsp.window.resize(), { description = "Redimensionar janela (clique direito)", mouse = true })

-- Teclas de mídia
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),     { locked = true })
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),   { locked = true })
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next"),       { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous"),   { locked = true })
