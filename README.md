# dotfiles

sunouchi の個人用 dotfiles。

## セットアップ（新しい Mac）

### 1. Homebrew をインストール

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
eval "$(/opt/homebrew/bin/brew shellenv)"
```

Xcode Command Line Tools が未導入なら Homebrew インストーラが自動で入れてくれる。
2 行目の `eval` は今開いているシェルで `brew` を使えるようにするためのもの（次回以降は `.zprofile` が読み込む）。

### 2. dotfiles を配置してパッケージをインストール

```bash
git clone git@github.com:sunouchi/dotfiles.git ~/dotfiles
cd ~/dotfiles
./setup.sh
brew bundle install
```

CLI ツールに加えて、GUI アプリ（Google Chrome / Claude Desktop / BetterTouchTool / Speedtest / VS Code）も Brewfile の cask で一緒にインストールされる。

### 3. 言語ランタイムをインストール

node / python は mise で管理している（Brewfile には入れない）。

```bash
mise install
```

`.config/mise/config.toml` に定義されたバージョン（node lts / python 3.13）が入る。

### 4. Claude Code をインストール

npm 経由ではなく公式インストーラを使う（公式推奨。自己アップデートが効き、node 環境に依存しない）。

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

### 5. macOS の設定を反映

GUI（システム設定）からは設定できない項目を反映する。

```bash
./setup-macos.sh
```

- トラックパッドのポインタ速度を 5 にする（システム設定の最大 3 より速い）。**ログアウト / 再起動後**に有効。
- Finder で隠しファイルを常に表示する（⌘⇧. のトグルだと誤操作で戻るため、明示的に設定）。

## Claude Code セッションの自動終了（任意・既定では入れない）

`bin/claude-session-reaper.sh` ＋ `launchd/` は、起動から 28 時間を超えた Claude Code CLI セッションを 6 時間ごとに終了させる LaunchAgent。閉じ忘れたセッションがメモリを積み上げるのを防ぐためのもので、`setup.sh` からは呼ばれない（入れるマシンでだけ手動で登録する）。

```bash
./launchd/install.sh              # 登録
./launchd/install.sh --uninstall  # 解除（ログは残る）
```

**Remote Control（外出先から Claude Code を操作する）を常駐させるマシンには入れない**。常駐させたいセッションも 28 時間で殺されてしまう。macbook（MacBook Pro）は 2026-10-15 にこの理由で解除した。

## login キーチェーンの期限切れ証明書の週次掃除（ESET を入れているマシン向け・任意）

`bin/prune-expired-certs.py` ＋ `launchd/install-cert-prune.sh` は、login キーチェーンに溜まる期限切れ証明書を毎週月曜 09:40 に削除する LaunchAgent。Mail.app は S/MIME 署名付きメールを受信すると送信者の証明書を自動保存するので、銀行・官公庁からのメールで毎年増える（macbook では 2026-11-01 時点で 299 件中 260 件が期限切れだった）。ESET Cyber Security の補助プロセスはキーチェーンの全証明書を数分おきに信頼評価するため、期限切れが数百件溜まると署名検証デーモン trustd が叩かれ続け、macbook では WindowServer との循環待ちで強制ログアウトが頻発した。ESET の設定は触らず、評価対象を減らす。

- 対象は login キーチェーンだけ。期限切れから 7 日以上経ったもののうち、秘密鍵と対になっていないものを削除する
- 削除前に `~/Library/Application Support/cert-prune/backup/` へ PEM と一覧 TSV を保存する（復元は `security import <pem> -k ~/Library/Keychains/login.keychain-db`）
- ログは `~/Library/Logs/cert-prune/prune.log`。実行は uv 経由（`/usr/bin/python3` は Xcode ライセンス未同意だと動かないため）。`setup.sh` からは呼ばれない

```bash
./launchd/install-cert-prune.sh              # 登録（Brewfile の uv が必要）
./launchd/install-cert-prune.sh --uninstall  # 解除（ログ・バックアップは残る）
uv run --no-project --script bin/prune-expired-certs.py --dry-run   # 候補を見るだけ
```

## 主な内容

- zsh — `.zshrc`, `.zshrc.custom`, `.zshrc.alias`, `.zprofile`
- vim / nvim — `.vimrc`, `.vimrc.*`
- tmux — `.tmux.conf`
- git — `.gitconfig`, `.gitignore`
- Homebrew — `Brewfile`（CLI ツール + GUI アプリの cask）
- VS Code — `setup-vscode.sh`
- macOS — `setup-macos.sh`（トラックパッド速度 / 隠しファイル表示など defaults 設定）
- launchd — `launchd/` ＋ `bin/claude-session-reaper.sh`（Claude Code 古セッションの自動終了。任意、上記参照）、`bin/prune-expired-certs.py`（期限切れ証明書の週次掃除。ESET を入れているマシン向け、上記参照）

言語ランタイム（node / python / ruby 等）は [mise](https://mise.jdx.dev/) で管理。
