-- Modos que ligam/desligam em tempo real: modo jogo (Super+G), blur, gaps, animações.
-- Ficam acessíveis de fora via `hyprctl eval 'modos.jogo()'` (usado pelo menu Super+A).
-- Salvar a config (recarregar) volta tudo ao normal.
local mod    = require("conf.vars").mod
local normal = require("conf.visual")

-- O que o usuário escolheu (o modo jogo desliga tudo por cima, sem esquecer essas escolhas)
local st = { jogo = false, blur = true, gaps = true, anim = true }

-- Estado num arquivo pro menu de ajustes saber o que está ligado
local ARQ = (os.getenv("XDG_RUNTIME_DIR") or "/tmp") .. "/hypr-modos"
local function salvar_estado()
    local f = io.open(ARQ, "w")
    if not f then return end
    for k, v in pairs(st) do f:write(k, "=", v and "1" or "0", "\n") end
    f:close()
end

local function aplicar()
    local j = st.jogo
    local g = st.gaps and not j
    hl.config({
        general = {
            gaps_in  = g and normal.general.gaps_in  or 0,
            gaps_out = g and normal.general.gaps_out or 0,
        },
        decoration = {
            blur         = { enabled = st.blur and not j },
            shadow       = { enabled = normal.decoration.shadow.enabled and not j },
            dim_inactive = normal.decoration.dim_inactive and not j,
        },
        animations = { enabled = st.anim and not j },
        misc       = { vrr = j and 2 or 0 },  -- 2 = VRR/FreeSync só em tela cheia
    })
    salvar_estado()
    hl.exec_cmd("pkill -RTMIN+8 waybar")  -- atualiza o indicador do modo jogo na barra
end

local function avisar(titulo, ligado)
    hl.exec_cmd(string.format("notify-send -t 2000 %q %q", titulo, ligado and "Ligado" or "Desligado"))
end

local function alternar(chave, titulo)
    st[chave] = not st[chave]
    aplicar()
    avisar(titulo, st[chave])
end

modos = {
    jogo = function()
        st.jogo = not st.jogo
        aplicar()
        if st.jogo then
            -- avisa antes de ligar o não perturbe, senão o aviso some
            hl.exec_cmd("notify-send -t 2000 'Modo jogo' 'Ligado: sem animações/blur/gaps, VRR e não perturbe' && sleep 0.3 && swaync-client -dn")
        else
            hl.exec_cmd("swaync-client -df && notify-send -t 2000 'Modo jogo' 'Desligado'")
        end
    end,
    blur = function() alternar("blur", "Blur") end,
    gaps = function() alternar("gaps", "Gaps") end,
    anim = function() alternar("anim", "Animações") end,
}

salvar_estado() -- (re)carregou a config = tudo no normal

hl.bind(mod .. " + G", function() modos.jogo() end, { description = "Modo jogo (liga/desliga)" })
hl.bind(mod .. " + A", hl.dsp.exec_cmd("~/.config/hypr/scripts/ajustes.sh"), { description = "Ajustes rápidos (modo jogo, luz noturna, não perturbe...)" })
