#!/bin/bash

# Get the directory of the script (i.e., the root of your dotfiles repo)
DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# zsh

ln -sf "$DOTFILES_DIR/zsh/zshrc.symlink" ~/.zshrc
ln -sf "$DOTFILES_DIR/zsh/zshenv.symlink" ~/.zshenv
#ln -sf "$DOTFILES_DIR/zsh/zprofile.symlink" ~/.zprofile
#ln -sf "$DOTFILES_DIR/zsh/aliases.symlink" ~/.zsh_aliases
#ln -sf "$DOTFILES_DIR/zsh/functions.symlink" ~/.zsh_functions
#ln -sf "$DOTFILES_DIR/zsh/completions.symlink" ~/.zsh_completions

# tmux
mkdir -p ~/.config/tmux
for file in "$DOTFILES_DIR/tmux/"*; do
  ln -sf "$file" ~/.config/tmux/$(basename "$file")
done
ln -sf "$DOTFILES_DIR/tmux/tmux.conf" ~/.tmux.conf

# TPM (Tmux Plugin Manager)
TPM_DIR=~/.tmux/plugins/tpm
if [ ! -d "$TPM_DIR" ]; then
  echo "Installing TPM..."
  git clone https://github.com/tmux-plugins/tpm "$TPM_DIR"
else
  echo "TPM already installed."
fi

# aerospace
AEROSPACE_TARGET="$HOME/.config/aerospace"
AEROSPACE_SOURCE="$DOTFILES_DIR/aerospace"

if [ "$(readlink "$AEROSPACE_TARGET")" != "$AEROSPACE_SOURCE" ]; then
  rm -rf "$AEROSPACE_TARGET"
  ln -s "$AEROSPACE_SOURCE" "$AEROSPACE_TARGET"
fi

# mise (runtime versions, shared Mac + Linux)
mkdir -p "$HOME/.config/mise"
ln -sf "$DOTFILES_DIR/mise/config.toml" "$HOME/.config/mise/config.toml"

# starship prompt (shared)
ln -sf "$DOTFILES_DIR/starship/starship.toml" "$HOME/.config/starship.toml"

# git
ln -sf "$DOTFILES_DIR/gitconfig.symlink" ~/.gitconfig

# Ghostty config
GHOSTTY_TARGET="$HOME/.config/ghostty"
GHOSTTY_SOURCE="$DOTFILES_DIR/ghostty"

# Link the config folder if not already linked properly
if [ "$(readlink "$GHOSTTY_TARGET")" != "$GHOSTTY_SOURCE" ]; then
  rm -rf "$GHOSTTY_TARGET"
  ln -s "$GHOSTTY_SOURCE" "$GHOSTTY_TARGET"
fi

# Temp clone Catppuccin theme and copy theme files
GHOSTTY_CATTPUCCIN_TEMP_DIR=$(mktemp -d)
git clone --depth 1 https://github.com/catppuccin/ghostty.git "$GHOSTTY_CATTPUCCIN_TEMP_DIR"

mkdir -p "$GHOSTTY_TARGET/themes"
cp -r "$GHOSTTY_CATTPUCCIN_TEMP_DIR/themes/"* "$GHOSTTY_TARGET/themes/"

rm -rf "$GHOSTTY_CATTPUCCIN_TEMP_DIR"

# nvim
NVIM_TARGET="$HOME/.config/nvim"
NVIM_SOURCE="$DOTFILES_DIR/nvim"

if [ "$(readlink "$NVIM_TARGET")" != "$NVIM_SOURCE" ]; then
  rm -rf "$NVIM_TARGET"
  ln -s "$NVIM_SOURCE" "$NVIM_TARGET"
fi

# opencode
OPENCODE_TARGET="$HOME/.config/opencode"
OPENCODE_SOURCE="$DOTFILES_DIR/opencode"

# Create .config directory if it doesn't exist
mkdir -p "$HOME/.config"

# The global config may already resolve to this repository (including through
# a relative symlink). In that case it also exposes the skills directory, so
# do not create any links inside it.
OPENCODE_SOURCE_RESOLVED="$(cd -P "$OPENCODE_SOURCE" && pwd)"
OPENCODE_TARGET_RESOLVED=""
if [ -d "$OPENCODE_TARGET" ]; then
  OPENCODE_TARGET_RESOLVED="$(cd -P "$OPENCODE_TARGET" && pwd)"
fi

# Only replace the target when it does not already resolve to this repository.
if [ "$OPENCODE_TARGET_RESOLVED" != "$OPENCODE_SOURCE_RESOLVED" ]; then
  # Backup existing config if it exists and is not a symlink
  if [ -d "$OPENCODE_TARGET" ] && [ ! -L "$OPENCODE_TARGET" ]; then
    echo "Backing up existing OpenCode config to $OPENCODE_TARGET.backup"
    mv "$OPENCODE_TARGET" "$OPENCODE_TARGET.backup"
  elif [ -L "$OPENCODE_TARGET" ]; then
    # Remove old symlink
    rm "$OPENCODE_TARGET"
  fi
  # Create symlink
  ln -s "$OPENCODE_SOURCE" "$OPENCODE_TARGET"
  echo "Linked OpenCode config from dotfiles"
fi

# Default tmux-init script for work directory
# This allows you to have a default session setup for all your projects
if [ -d "$HOME/w" ]; then
  ln -sf "$DOTFILES_DIR/tmux/tmux-init-default" "$HOME/w/.tmux-init"
  echo "Linked default tmux-init script to ~/w"
fi

# bin (only if sudo)
for file in "$DOTFILES_DIR/bin/"*; do
  sudo ln -sf "$file" /usr/local/bin/$(basename "$file")
done

# Linux desktop (Arch + Hyprland) — only on Linux
if [ "$(uname -s)" = "Linux" ]; then
  for app in hypr waybar wlogout kitty rofi mako; do
    TARGET="$HOME/.config/$app"
    SOURCE="$DOTFILES_DIR/linux/$app"
    if [ "$(readlink "$TARGET")" != "$SOURCE" ]; then
      [ -e "$TARGET" ] && [ ! -L "$TARGET" ] && mv "$TARGET" "$TARGET.backup"
      rm -f "$TARGET"
      ln -s "$SOURCE" "$TARGET"
    fi
  done
  # herdr: only the config file (the dir also holds logs/sessions)
  mkdir -p "$HOME/.config/herdr"
  ln -sf "$DOTFILES_DIR/linux/herdr/config.toml" "$HOME/.config/herdr/config.toml"
  # Linux helper scripts (wallpaper, hypr-keys) -> ~/.local/bin (no sudo)
  mkdir -p "$HOME/.local/bin"
  for file in "$DOTFILES_DIR/linux/bin/"*; do
    ln -sf "$file" "$HOME/.local/bin/$(basename "$file")"
  done
fi
