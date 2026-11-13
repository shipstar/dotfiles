alias reload!='. ~/.zshrc'
# https://askubuntu.com/questions/22037/aliases-not-available-when-using-sudo
alias sudo='sudo '
alias vim="nvim"

# jump to common directories
j() {
  case "$1" in
    "mb"|"mostlybits")
      cd ~/Code/mostlybits
      ;;
    "hutch"|"hs"|"h")
      cd ~/Code/mostlybits/hutch
      ;;
    *)
      echo "Unknown location. Available shortcuts:"
      echo "  mb, mostlybits -> ~/Code/mostlybits"
      echo "  hutch, hs, h   -> ~/Code/mostlybits/hutch"
      ;;
  esac
}
