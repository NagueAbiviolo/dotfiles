# dotfiles — Catppuccin Mocha no Hyprland (Fedora)

Rice Catppuccin Mocha para **Hyprland 0.57 (config em Lua)** no Fedora 45, com dois monitores
(um horizontal e um vertical). A cor de destaque é trocável e se espalha pelo sistema inteiro.

![os dois monitores](prints/dois-monitores.jpg)

| | |
|---|---|
| ![área de trabalho](prints/desktop.jpg) | ![terminal: btop, cava, fastfetch](prints/terminal.jpg) |
| **Área de trabalho** com waybar | **Terminal**: btop, cava e fastfetch no kitty |
| ![seletor de papel de parede](prints/seletor.jpg) | ![menu de cores do tema.sh](prints/tema.jpg) |
| **Super+W**: seletor de papel de parede | **tema.sh**: escolha da cor de destaque |
| ![colinha de atalhos](prints/atalhos.jpg) | ![YouTube Music](prints/ytmusic.jpg) |
| **Super+F1**: colinha de atalhos | **YouTube Music** no scratchpad (Super+M) |

<p align="center"><img src="prints/vertical.jpg" width="320" alt="monitor vertical com widgets"><br>
<b>Monitor vertical</b>: widgets no modo mínimo</p>

## Destaques

- **`tema.sh`**: troca a cor de destaque (qualquer uma das 14 do Catppuccin) em tudo de uma vez:
  bordas do Hyprland, waybar, swaync, fuzzel, kitty, starship, GTK 3/4, hyprlock, cursor,
  Firefox, YouTube Music e o dock. Abre um menu com amostras (fuzzel) ou recebe a cor: `tema.sh blue`.
- **Papel de parede por orientação** (Super+W): seletor GTK4 com filtros por categoria, cor
  Catppuccin dominante, origem e formato (paisagem/retrato). Cada orientação de monitor tem o seu;
  o hyprlock acompanha.
- **`verticais.py`**: baixa papéis de parede em retrato do wallhaven, filtra pelas tags
  (nada de pin-up) e recolore em Catppuccin Mocha com uma Hald CLUT gerada na hora.
- **Widgets no monitor vertical** (gtk4-layer-shell): relógio, música (MPRIS), clima
  (Open-Meteo) e sistema. Super+Shift+W alterna completo → mínimo → desligado.
- Config do Hyprland dividida em módulos (`conf/*.lua`), scratchpads, modo jogo, colinha de
  atalhos (Super+F1 lê os binds com `description`), luz noturna com hyprsunset.
- Temas para kitty, starship, btop, bat, eza, cava, tmux, fastfetch, Firefox (userChrome),
  Vesktop (QuickCSS), YouTube Music (th-ch), GRUB e Plymouth.

## Estrutura

Cada pasta da raiz (menos `setup/` e `prints/`) é um pacote do [GNU Stow](https://www.gnu.org/software/stow/)
que espelha o `$HOME`:

| pacote | o que tem |
|---|---|
| `hyprland` | hypr (Lua + scripts), waybar, swaync, fuzzel, wofi, nwg-dock |
| `terminal` | kitty, zsh, starship, tmux, btop, bat, eza, cava, fastfetch |
| `gtk` | cores libadwaita / GTK 3 |
| `tema` | paleta usada pelo `tema.sh` |
| `apps` | Firefox, Vesktop, YouTube Music (só os arquivos de tema) |
| `setup` | instaladores (rodar com pkexec): Hyprland, fase 3, Plymouth, GRUB |

## Instalação

```sh
sudo dnf install stow
git clone <este repo> ~/dotfiles && cd ~/dotfiles
pkexec ./setup/hyprland/instalar.sh     # Hyprland (COPR sdegler/hyprland) + waybar, fuzzel...
pkexec ./setup/hyprland/fase3.sh        # swww, swaync, hyprsunset
stow --no-folding -t ~ hyprland terminal gtk tema apps
~/.config/hypr/scripts/tema.sh mauve    # escolhe a cor de destaque
```

`--no-folding` é importante: assim o stow liga **arquivo por arquivo** e as pastas continuam reais
(o YouTube Music e o Firefox guardam estado nelas).

Ajustes por máquina:

- `hypr/conf/monitores.lua`: nomes, modos e rotação dos monitores.
- `widgets/clima.exemplo.json` → copie pra `clima.json` e ponha sua cidade e coordenadas.
- `apps/`: o caminho do perfil do Firefox (`te011stp.default-release`) é desta máquina; renomeie.
- Papéis de parede não vão no repo: ficam em `~/Imagens/Wallpapers`. Fontes boas:
  [zhichaoh/catppuccin-wallpapers](https://github.com/zhichaoh/catppuccin-wallpapers),
  [dharmx/walls](https://github.com/dharmx/walls) e o `verticais.py`.

## Observação

O `tema.sh` reescreve a cor dentro de alguns arquivos versionados (gtk.css, kitty, starship...),
então trocar o destaque aparece como mudança no `git status`. É esperado.
