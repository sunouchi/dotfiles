#!/bin/bash
#
# install-cert-prune.sh — cert-prune（login キーチェーンの期限切れ証明書の週次掃除）の
# LaunchAgent をこのマシンに登録 / 解除する。
#
#   ./install-cert-prune.sh              登録（毎週月曜 09:40 に bin/prune-expired-certs.py を実行）
#   ./install-cert-prune.sh --uninstall  解除（launchd から外し ~/Library/LaunchAgents の plist を削除。ログ・バックアップは残す）
#
# 冪等: 何度実行しても既存を bootout してから再登録する。setup.sh からは呼ばれない
# （ESET Cyber Security を入れているマシンで手動で実行する。背景は bin/prune-expired-certs.py 冒頭）。
# plist 内の __HOME__ は実行ユーザーの $HOME に置換するので macbook / mini どちらでも使える。
#
set -eu

LABEL="com.sunouchi.cert-prune"
DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST_SRC="$DIR/${LABEL}.plist"
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"

if [ "${1:-}" = "--uninstall" ]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$PLIST_DST"
  echo "解除完了: $LABEL (ログ ~/Library/Logs/cert-prune/ とバックアップ ~/Library/Application Support/cert-prune/ は残しています)"
  exit 0
fi

[ -f "$PLIST_SRC" ] || { echo "plist が見つからない: $PLIST_SRC" >&2; exit 1; }
[ -f "$DIR/../bin/prune-expired-certs.py" ] || { echo "スクリプトが見つからない: $DIR/../bin/prune-expired-certs.py" >&2; exit 1; }

UV="$(command -v uv || true)"
[ -n "$UV" ] || for cand in /opt/homebrew/bin/uv /usr/local/bin/uv; do [ -x "$cand" ] && UV="$cand" && break; done
[ -n "$UV" ] || { echo "uv が見つからない（Brewfile の uv を brew bundle で入れる）" >&2; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/cert-prune"

sed "s|__HOME__|$HOME|g; s|__UV__|$UV|g" "$PLIST_SRC" > "$PLIST_DST"
plutil -lint "$PLIST_DST" >/dev/null

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"

echo "登録完了: $LABEL（毎週月曜 09:40）"
launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -E 'state =|program =' | head -2 || true
echo "ログ: ~/Library/Logs/cert-prune/prune.log"
echo "今すぐ試す: launchctl kickstart gui/$(id -u)/$LABEL  または  uv run --no-project --script $DIR/../bin/prune-expired-certs.py --dry-run"
