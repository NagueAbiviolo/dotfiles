-- Variáveis de ambiente passadas pros apps abertos pelo Hyprland
local v = require("conf.vars")
hl.env("XCURSOR_THEME", v.cursor)           -- segue a cor de destaque (tema.sh)
hl.env("HYPRCURSOR_THEME", v.cursor)
hl.env("XCURSOR_SIZE", tostring(v.cursor_tamanho))
hl.env("HYPRCURSOR_SIZE", tostring(v.cursor_tamanho))

-- Banco dconf próprio: fonte, ícones, cursor etc. não se misturam com o GNOME
hl.env("DCONF_PROFILE", os.getenv("HOME") .. "/.config/hypr/dconf-profile")

-- O GNOME deixa o IBus configurado, mas ele não roda aqui.
-- Apps Qt usam o input nativo do Wayland; XWayland sem método de entrada.
hl.env("QT_IM_MODULE", "wayland")
hl.env("QT_IM_MODULES", "wayland")
hl.env("XMODIFIERS", "")
