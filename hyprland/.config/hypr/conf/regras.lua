-- Regras de janela. Descobrir a classe/título de um app: hyprctl clients
-- Workspaces fixos por monitor: 1-5 no Gigabyte, 6-10 no VIE (em pé).
-- Por desc: porque a porta DP do Gigabyte muda (DP-1/DP-2).
local GIGABYTE = "desc:GIGA-BYTE TECHNOLOGY CO. LTD. GS24F14"
local VIE      = "desc:VIE ATHEN V3 PRO"
for i = 1, 10 do
    hl.workspace_rule({ workspace = tostring(i), monitor = i <= 5 and GIGABYTE or VIE, default = (i == 1 or i == 6) })
end

-- Sem gaps/borda/cantos quando o workspace tem só uma janela lado a lado (ou uma em tela cheia)
hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })
hl.window_rule({
    name  = "sem-gaps-uma-janela",
    match = { float = false, workspace = "w[tv1]" },
    border_size = 0,
    rounding    = 0,
})
hl.window_rule({
    name  = "sem-gaps-fullscreen",
    match = { float = false, workspace = "f[1]" },
    border_size = 0,
    rounding    = 0,
})

-- Blur atrás da barra, do menu e das notificações (o fundo deles é semitransparente).
-- Os widgets do monitor em pé ficam SEM blur de propósito, pro papel de parede aparecer.
-- ignore_alpha: pixels quase transparentes (sombras, cantos) não recebem blur.
hl.layer_rule({
    name  = "blur-camadas",
    match = { namespace = "^(waybar|launcher|wofi|nwg-dock|energia|swaync-control-center|swaync-notification-window)$" },
    blur         = true,
    ignore_alpha = 0.3,
})

hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name  = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})

-- Transparência: opacity = "com_foco sem_foco"
hl.window_rule({
    name  = "transp-kitty",
    match = { class = "^kitty$" },
    opacity = "0.92 0.85",
})
hl.window_rule({
    name  = "transp-apps",
    match = { class = "(?i)^(code|vesktop|dev\\.vencord\\.vesktop|com\\.github\\.th-ch\\.youtube-music)$" },
    opacity = "0.96 0.90",
})

-- Abrem flutuando, centralizadas
hl.window_rule({
    name   = "flutuantes",
    match  = { class = "(?i)^(org\\.pulseaudio\\.pavucontrol|pavucontrol|blueman-manager|nm-connection-editor|bitwarden)$" },
    float  = true,
    size   = "900 600",
    center = true,
})
hl.window_rule({
    name   = "seletor-wallpapers",  -- Super+W
    match  = { class = "^seletor\\.wallpapers$" },
    float  = true,              -- tamanho: o próprio seletor ajusta ao monitor focado
    center = true,
    dim_around = true,
})
hl.window_rule({
    name   = "dialogos",
    match  = { title = "^(Abrir arquivo|Abrir pasta|Salvar como|Open File|Open Folder|Save As|Selecionar arquivo).*" },
    float  = true,
    center = true,
})
