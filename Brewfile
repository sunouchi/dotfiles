# Homebrew packages.
#
# Install with:  brew bundle install --file=Brewfile
#
# Language runtimes (node / python / ruby) are managed via mise, not here.

tap "rcmdnk/file"
tap "basecamp/tap"
tap "stablyai/orca"

# -- Language runtime manager (replaces nvm / rbenv / pyenv) --
brew "mise"

# -- Python package manager (fast pip replacement) --
brew "uv"

# -- GitHub CLI --
brew "gh"

# -- Container runtime (CLI) --
brew "docker"
brew "colima"              # Docker の仮想マシン（Docker Desktop の代わり。lima は依存で入る）
brew "docker-compose"      # ~/.docker/config.json の cliPluginsExtraDirs に /opt/homebrew/lib/docker/cli-plugins を書く
brew "docker-buildx"

# -- Git --
brew "git"
brew "git-lfs"

# -- Terminal workflow --
brew "neovim"
brew "tmux"
brew "tree"
brew "htop"
brew "fzf"
brew "glow"                # Markdown preview in terminal
brew "direnv"
brew "coreutils"
brew "reattach-to-user-namespace"
brew "tree-sitter"
brew "rsync"               # macOS 標準の openrsync は iCloud ファイルの mmap 読みで失敗する（akebia intake が使用）

# -- Build toolchain --
brew "cmake"
brew "autoconf"
brew "automake"
brew "pkgconf"
brew "m4"
brew "libtool"

# -- Web dev (WordPress etc.) --
brew "php"
brew "mysql"
cask "wordpress-studio"      # WordPress Studio（水を語る会の開発用の写しを Mac の中で動かす）

# -- Crypto / network essentials --
brew "openssl@3"
brew "ca-certificates"
brew "curl"
brew "wget"

# -- Storage / compression --
brew "sqlite"
brew "readline"
brew "xz"
brew "zstd"
brew "brotli"
brew "lz4"

# -- Image/font base libs (explicit to guarantee a minimal toolchain) --
brew "jpeg"
brew "jpeg-turbo"
brew "libpng"
brew "libtiff"
brew "webp"
brew "freetype"

# -- Text layout engine (required by WeasyPrint to render PDFs) --
# NOTE: WeasyPrint dlopen()s these, so the Python interpreter must match the
# library architecture (arm64). The x86_64 Python from mise cannot load them.
brew "pango"

# -- Brewfile management (so this file itself is maintainable) --
brew "rcmdnk/file/brew-file"
brew "caddy"  # akebia 財務ダッシュボードの自宅 LAN 配信サーバー（Mac mini、app/dashboard/lan/）
brew "bun"    # Claude Code の channels（Telegram などのプラグイン）が PATH の bun を直接呼ぶので、mise ではなくここで入れる（Mac mini、telegram-relay）

# -- GCP --
cask "gcloud-cli"

# -- GUI apps --
# Claude Code (CLI) は cask ではなく公式インストーラで入れる。README 参照。
# Hermes Agent（Nous Research）も公式インストーラで入れる（~/.hermes に入る）:
#   curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash
cask "google-chrome"
cask "claude"              # Claude Desktop
cask "bettertouchtool"
cask "speedtest"           # Speedtest by Ookla
cask "visual-studio-code"
cask "tailscale-app"      # Mac mini の freee 再認可リスナーを外から叩くため（tailscale serve）
cask "stablyai/orca/orca" # Orca（AI コーディングエージェントの IDE、Orca Bots つき）。素の "orca" は別物（Plotly）なので必ずフルネームで
cask "basecamp/tap/hey"    # HEY の公式のコマンドの道具（mymail への引き継ぎで、Screener の判定を取り出すため）

# -- Fonts (ANJ デザイン量産：小島さんの .ai が使う書体。Illustrator での代替描画を防ぐ) --
# Montserrat は cask だと可変フォントのみで Illustrator の PDF 書き出しが Thin になるため、静的 OTF を手動で入れる（OFL）:
#   for w in Regular Medium SemiBold Bold; do curl -L -o ~/Library/Fonts/Montserrat-$w.otf https://github.com/JulietaUla/Montserrat/raw/master/fonts/otf/Montserrat-$w.otf; done
cask "font-noto-sans-cjk-jp"  # Noto Sans CJK JP（Medium/Bold を含む OTF）
