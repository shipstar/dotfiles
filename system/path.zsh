# In ZSH, $path is an array while $PATH is a string.
# Modifying one apparently modifies the other.
# See http://superuser.com/questions/598810/zsh-config-to-export-or-not-to-export/598924#598924
# for more info.

path=(
  ${MISE_DATA_DIR:-$HOME/.local/share/mise}/shims
  /usr/local/bin
  /usr/local/sbin
  /opt/homebrew/bin
  /opt/homebrew/sbin
  $ZSH/bin
  ~/.local/bin
  ~/.yarn/bin
  $HOME/Library/Application\ Support/itch/apps/butler
  $path
)

# Relative entries like ./bin and ./node_modules/.bin are deliberately not on
# the PATH: they let any directory you cd into shadow commands like git or ls.
# For projects you trust, opt in per-project with direnv instead. Add an
# .envrc containing:
#
#   PATH_add bin
#   PATH_add node_modules/.bin
#
# then run `direnv allow`.

export PATH
