#!/bin/bash
#
# install.sh — claude-session-reaper の LaunchAgent をこのマシンに登録 / 解除する。
#
#   ./install.sh              登録(6 時間ごとに起動から 28H 超の Claude Code CLI セッションを終了)
#   ./install.sh --uninstall  解除(launchd から外し ~/Library/LaunchAgents の plist を削除。ログは残す)
#
# 冪等: 何度実行しても既存を bootout してから再登録する。setup.sh からは呼ばれない
# (入れるマシンでだけ手動で実行する)。
#
# 注意: Claude Code の Remote Control(外出先からの操作)を常駐させるマシンには登録しない。
#       常駐させたいセッションも 28H で殺されてしまう。macbook(MacBook Pro)は 2026-10-15 に
#       この理由で解除した。
#
set -eu

LABEL="com.sunouchi.claude-session-reaper"
DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST_SRC="$DIR/${LABEL}.plist"
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"

if [ "${1:-}" = "--uninstall" ]; then
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$PLIST_DST"
  echo "解除完了: $LABEL (ログ ~/Library/Logs/claude-session-reaper/ は残しています)"
  exit 0
fi

[ -f "$PLIST_SRC" ] || { echo "plist が見つからない: $PLIST_SRC" >&2; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs/claude-session-reaper"

plutil -lint "$PLIST_SRC" >/dev/null
cp -f "$PLIST_SRC" "$PLIST_DST"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"

echo "登録完了: $LABEL"
launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -E 'run interval|program =' | head -2 || true
echo "ログ: ~/Library/Logs/claude-session-reaper/reaper.log"
