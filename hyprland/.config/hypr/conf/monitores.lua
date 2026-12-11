-- mode = "LARGURAxALTURA@HZ", position = "XxY" (canto superior esquerdo), scale = zoom
-- Ver monitores e modos disponíveis: hyprctl monitors
hl.monitor({ output = "HDMI-A-1", mode = "1920x1080@144", position = "0x0",    scale = 1, transform = 1 })
hl.monitor({ output = "desc:GIGA-BYTE TECHNOLOGY CO. LTD. GS24F14", mode = "1920x1080@144", position = "1080x318", scale = 1 })

-- fallback pra qualquer outro monitor que for plugado
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })
