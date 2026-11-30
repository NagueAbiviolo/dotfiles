local cor = require("conf.vars").cor

-- Exportado: conf/modos.lua usa esses valores pra restaurar depois do modo jogo
local cfg = {
    general = {
        gaps_in     = 5,    -- espaço entre janelas
        gaps_out    = 10,   -- espaço entre janelas e a borda da tela
        border_size = 2,
        col = {
            active_border   = { colors = { cor.accent, cor.accent2 }, angle = 45 },
            inactive_border = cor.surface0,
        },
        resize_on_border = true,   -- redimensionar arrastando a borda
        allow_tearing    = false,
        layout           = "dwindle",
    },

    decoration = {
        rounding       = 10,  -- cantos arredondados
        rounding_power = 2,
        active_opacity   = 1.0,
        inactive_opacity = 1.0,
        dim_inactive   = true,  -- escurece janelas sem foco
        dim_strength   = 0.08,
        dim_special    = 0.3,   -- escurece o fundo quando um scratchpad está aberto
        shadow = {
            enabled      = true,
            range        = 12,
            render_power = 3,
            color        = cor.crust,
        },
        blur = {
            enabled  = true,
            size     = 6,
            passes   = 2,
            vibrancy = 0.1696,
        },
    },

    animations = { enabled = true },

    dwindle = { preserve_split = true },

    misc = {
        force_default_wallpaper  = 0,
        disable_hyprland_logo    = true,
        disable_splash_rendering = true,
    },

    layers = {
        allow_new_top_layers_over_existing_fullscreen = true,
    },
}

hl.config(cfg)
return cfg
