-- Valores usados por vários arquivos. Nos outros: local v = require("conf.vars")
-- Destaque do tema: ~/.config/tema/destaque (nome) + ~/.config/tema/paleta (nome hex par)
local function ler_tema()
    local dir = os.getenv("HOME") .. "/.config/tema/"
    local f = io.open(dir .. "destaque"); local nome = f and f:read("l") or "mauve"; if f then f:close() end
    local cores = {}
    for linha in io.lines(dir .. "paleta") do
        local n, h, par = linha:match("^(%a+)%s+(%x+)%s+(%a+)")
        if n then cores[n] = { hex = h, par = par } end
    end
    local c = cores[nome] or { hex = "cba6f7", par = "lavender" }
    return { nome = nome, hex = c.hex, hex2 = (cores[c.par] or c).hex }
end
local ok, tema = pcall(ler_tema)
if not ok then tema = { nome = "mauve", hex = "cba6f7", hex2 = "b4befe" } end

-- Cursor Catppuccin da cor de destaque (o tema.sh baixa se faltar); senão, o mauve
local function cursor_do_tema()
    local nome = "catppuccin-mocha-" .. tema.nome .. "-cursors"
    local f = io.open(os.getenv("HOME") .. "/.local/share/icons/" .. nome .. "/index.theme")
    if f then f:close(); return nome end
    return "catppuccin-mocha-mauve-cursors"
end

return {
    tema = tema,
    cursor = cursor_do_tema(),
    cursor_tamanho = 24,
    mod         = "SUPER",
    terminal    = "kitty",
    fileManager = "nautilus",
    menu        = "fuzzel",

    -- Catppuccin Mocha
    cor = {
        accent   = "rgb(" .. tema.hex  .. ")",  -- destaque escolhido no tema.sh
        accent2  = "rgb(" .. tema.hex2 .. ")",  -- par do destaque (degradê da borda)
        surface0 = "rgb(313244)",
        crust    = "rgba(11111bcc)",
    },
}
