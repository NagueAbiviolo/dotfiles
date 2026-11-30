# ~/.zshrc — Catppuccin Mocha rice
# (o bash continua intacto em ~/.bashrc; para voltar: chsh -s /bin/bash)

# ── PATH (mesmo do .bashrc) ──
typeset -U path
path=("$HOME/.local/bin" "$HOME/bin" "$HOME/.cargo/bin" $path)
export PATH

# ── Histórico ──
HISTFILE=~/.zsh_history
HISTSIZE=50000
SAVEHIST=50000
setopt share_history hist_ignore_all_dups hist_ignore_space hist_reduce_blanks
setopt auto_cd interactive_comments no_beep

# ── Completion ──
autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"

# ── Teclas ──
bindkey -e
bindkey '^[[1;5C' forward-word      # ctrl+→
bindkey '^[[1;5D' backward-word     # ctrl+←
bindkey '^[[H' beginning-of-line
bindkey '^[[F' end-of-line
bindkey '^[[3~' delete-char
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search; zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search
bindkey '^[[B' down-line-or-beginning-search

# ── Scripts compartilhados com o bash (fastfetch, claude PCI, LS_COLORS) ──
if [ -d ~/.bashrc.d ]; then
  for rc in ~/.bashrc.d/*(N); do [ -f "$rc" ] && source "$rc"; done
  unset rc
fi

# ── Aliases ──
if command -v eza >/dev/null; then
  alias ls='eza --icons=auto --group-directories-first'
  alias ll='eza -lh --icons=auto --group-directories-first --git'
  alias la='eza -lah --icons=auto --group-directories-first --git'
  alias tree='eza --tree --icons=auto'
fi
command -v bat >/dev/null && alias cat='bat --paging=never --style=plain'
command -v btop >/dev/null && alias top='btop'

# ── Plugins (pacotes do Fedora) ──
[ -f /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ] && {
  source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
  ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg=#6c7086'
}
# syntax-highlighting tem que ser o último plugin
[ -f /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ] && {
  source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
  typeset -A ZSH_HIGHLIGHT_STYLES
  ZSH_HIGHLIGHT_STYLES[command]='fg=#a6e3a1'
  ZSH_HIGHLIGHT_STYLES[builtin]='fg=#a6e3a1'
  ZSH_HIGHLIGHT_STYLES[alias]='fg=#a6e3a1'
  ZSH_HIGHLIGHT_STYLES[unknown-token]='fg=#f38ba8'
  ZSH_HIGHLIGHT_STYLES[path]='fg=#cdd6f4,underline'
  ZSH_HIGHLIGHT_STYLES[single-quoted-argument]='fg=#f9e2af'
  ZSH_HIGHLIGHT_STYLES[double-quoted-argument]='fg=#f9e2af'
}

# ── Prompt ──
command -v starship >/dev/null && eval "$(starship init zsh)"

# ── kitty ──
# o fastfetch automático fica em ~/.bashrc.d/fastfetch.sh (carregado acima)
export SEM_FETCH=1   # shells abertos dentro deste não repetem o fetch
# bell (flash de cor no kitty) quando um comando falha; ignora Ctrl+C (130) e Ctrl+Z (148)
# só no kitty (lá vira um flash de cor; em outros terminais, como o Ptyxis do GNOME, seria beep)
if [[ -n $KITTY_WINDOW_ID ]]; then
  _bell_se_falhou() { local s=$?; (( s != 0 && s != 130 && s != 148 )) && print -n '\a'; return 0 }
  precmd_functions=(_bell_se_falhou $precmd_functions)
fi
