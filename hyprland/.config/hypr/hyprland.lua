-- Hyprland 0.57+ (config em Lua) — Catppuccin Mocha / Mauve
-- Este arquivo só carrega as partes. Cada uma fica em conf/:
--
--   conf/vars.lua         programas padrão, tecla Super e cores (usado pelos outros)
--   conf/monitores.lua    resolução, Hz e posição dos monitores
--   conf/ambiente.lua     variáveis de ambiente (cursor, IBus...)
--   conf/autostart.lua    o que abre junto com o Hyprland
--   conf/visual.lua       bordas, cantos, blur, sombra, gaps, escurecer inativas
--   conf/animacoes.lua    curvas e animações
--   conf/input.lua        teclado e mouse
--   conf/atalhos.lua      atalhos de teclado (aparecem no Super+F1)
--   conf/regras.lua       regras de janela (flutuar, transparência...)
--   conf/scratchpads.lua  terminal suspenso (Super+T) e música (Super+M)
--   conf/modos.lua        modo jogo (Super+G) e ajustes rápidos (Super+A)
--
-- Wiki: https://wiki.hypr.land/configuring/
-- API completa: /usr/share/hypr/stubs/hl.meta.lua
-- Salvou qualquer arquivo = recarregou. Erros aparecem numa faixa no topo da tela.

require("conf.monitores")
require("conf.ambiente")
require("conf.autostart")
require("conf.visual")
require("conf.animacoes")
require("conf.input")
require("conf.atalhos")
require("conf.regras")
require("conf.scratchpads")
require("conf.modos")
