# Roda o fastfetch ao abrir um terminal interativo, adaptado ao tamanho da janela.
# Funciona no bash e no zsh. Rode `ff` a qualquer momento para mostrar de novo.
ff() {
    command -v fastfetch >/dev/null 2>&1 || return
    local size cols lines
    size=$(stty size 2>/dev/null)            # "linhas colunas"
    lines=${size% *}; cols=${size#* }
    [[ -z "$cols" || "$cols" == 0 ]] && cols=${COLUMNS:-80}
    [[ -z "$lines" || "$lines" == 0 ]] && lines=${LINES:-24}

    if   (( cols >= 108 && lines >= 23 )); then
        fastfetch                              # logo grande + caixa completa
    elif (( cols >= 86 && lines >= 22 )); then
        fastfetch -l fedora_small              # logo pequeno + caixa completa
    elif (( cols >= 66 && lines >= 22 )); then
        fastfetch -l none                      # só a caixa, sem logo
    else
        # janela estreita/baixa: resumo compacto, sem caixa
        fastfetch -l none -s title:os:kernel:memory:uptime:colors \
            --key-width 0 --separator ': '
    fi
}

# Automático só em janela nova: abas/divisões do kitty e o terminal suspenso (Super+T)
# passam SEM_FETCH=1. No kitty mostra o compacto (~/.config/fastfetch/inicio.jsonc).
if [[ $- == *i* ]] && [[ -z "$CLAUDECODE" ]] && [[ -z "$SEM_FETCH" ]]; then
    # O tiling redimensiona a janela logo depois que ela abre. Espera o tamanho
    # ficar estável por ~200ms (máx. ~1s) antes de desenhar, senão o texto quebra.
    _ff_prev="" _ff_i=0 _ff_same=0
    while (( _ff_i < 20 && _ff_same < 4 )); do
        sleep 0.05
        _ff_now=$(stty size 2>/dev/null)
        if [[ -n "$_ff_now" && "$_ff_now" == "$_ff_prev" ]]; then
            _ff_same=$((_ff_same + 1))
        else
            _ff_same=0
        fi
        _ff_prev=$_ff_now; _ff_i=$((_ff_i + 1))
    done
    unset _ff_prev _ff_now _ff_i _ff_same
    if [[ -n "$KITTY_WINDOW_ID" && -f ~/.config/fastfetch/inicio.jsonc ]]; then
        fastfetch -c ~/.config/fastfetch/inicio.jsonc
    else
        ff
    fi
fi
