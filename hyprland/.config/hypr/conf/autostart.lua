-- Roda uma vez, quando o Hyprland inicia (não roda de novo ao salvar a config)
-- Avisa o systemd que a sessão gráfica começou: sem isso o portal (compartilhar tela,
-- seletor de arquivos dos flatpaks) e outros serviços não sobem fora do GNOME.
local VARS = "WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE DISPLAY DCONF_PROFILE"

hl.on("hyprland.start", function()
    os.execute("~/.config/hypr/scripts/sessao.sh hyprland")    -- gtk.css Catppuccin (o GNOME usa o dele)
    hl.exec_cmd("dbus-update-activation-environment --systemd " .. VARS .. " && systemctl --user start hyprland-session.target")
    hl.exec_cmd("/usr/libexec/hyprpolkitagent") -- necessário pro pkexec pedir senha
    hl.exec_cmd("waybar")
    hl.exec_cmd("swaync")                                      -- notificações (Super+N abre a central)
    hl.exec_cmd("swww-daemon")                                 -- papel de parede (Super+W troca)
    hl.exec_cmd("sleep 1 && ~/.config/hypr/scripts/wallpaper.sh --restaurar")
    hl.exec_cmd("hyprsunset")                                  -- luz noturna automática (hyprsunset.conf)
    hl.exec_cmd("hypridle")
    hl.exec_cmd("~/.config/hypr/scripts/dock.sh")              -- dock (encostar o mouse embaixo, Super+D liga/desliga)
    hl.exec_cmd("~/.config/hypr/scripts/widgets/widgets.sh")   -- widgets no monitor em pé (Super+Shift+W)
    hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd("wl-paste --type text  --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    local v = require("conf.vars")
    hl.exec_cmd("hyprctl setcursor " .. v.cursor .. " " .. v.cursor_tamanho)
end)

-- Ao sair: desliga a sessão do systemd (senão o portal do Hyprland sobra pro GNOME)
hl.on("hyprland.shutdown", function()
    os.execute("systemctl --user stop hyprland-session.target; systemctl --user unset-environment HYPRLAND_INSTANCE_SIGNATURE DCONF_PROFILE")
end)
