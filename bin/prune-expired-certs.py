#!/usr/bin/env -S uv run --no-project --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""prune-expired-certs.py — login キーチェーンの期限切れ証明書を掃除する。

背景:
  Mail.app は S/MIME 署名付きメールを受信すると送信者の証明書を login キーチェーンに
  自動保存する。銀行・官公庁からのメールで毎年増え、期限切れが数百件溜まる。
  ESET Cyber Security の補助プロセス (com.eset.userutils) はキーチェーンの全証明書を
  数分おきに信頼評価するため、期限切れが多いほど trustd (署名検証デーモン) が叩かれ続け、
  2026-11-01 には WindowServer との循環待ちで強制ログアウトが頻発した (macbook, macOS 27.0.1)。
  ESET の設定は触らず、評価対象の期限切れ証明書を減らすのがこのスクリプトの目的。

動作:
  - 対象は login キーチェーン (~/Library/Keychains/login.keychain-db) のみ。System は触らない
  - 期限切れから --grace-days (既定 7) 日以上経った証明書だけを削除する
  - 秘密鍵と対になっている証明書 (security find-identity に出るもの) は残す
  - 削除前に PEM をまとめて ~/Library/Application Support/cert-prune/backup/ に保存する
  - ログは ~/Library/Logs/cert-prune/prune.log

使い方 (標準ライブラリのみ。/usr/bin/python3 は Xcode ライセンス未同意だと動かないので uv 経由で実行する):
  uv run --no-project --script prune-expired-certs.py --dry-run            削除候補を表示するだけ
  uv run --no-project --script prune-expired-certs.py                      削除を実行
  uv run --no-project --script prune-expired-certs.py --grace-days 0       期限切れ直後のものも対象にする
  uv run --no-project --script prune-expired-certs.py --dry-run --verbose  候補を全件表示

復元:
  security import <backup>.pem -k ~/Library/Keychains/login.keychain-db
  (同じフォルダの <backup>.tsv に SHA-1・期限・Subject の一覧がある)

launchd から週 1 回動かす: dotfiles/launchd/install-cert-prune.sh
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
KEYCHAIN = HOME / "Library/Keychains/login.keychain-db"
BACKUP_DIR = HOME / "Library/Application Support/cert-prune/backup"
LOG_DIR = HOME / "Library/Logs/cert-prune"
LOG_FILE = LOG_DIR / "prune.log"

PEM_RE = re.compile(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", re.S)
SHA1_RE = re.compile(r"SHA-1 hash: ([0-9A-F]{40})")


def run(args: list[str], input_text: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, input=input_text, capture_output=True, text=True)


def log(msg: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{stamp} {msg}"
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def list_certificates() -> list[dict]:
    """login キーチェーンの全証明書を [{sha1, pem, not_after, subject, issuer_o}] で返す。"""
    out = run(["security", "find-certificate", "-a", "-Z", "-p", str(KEYCHAIN)])
    if out.returncode != 0:
        raise SystemExit(f"security find-certificate failed: {out.stderr.strip()}")

    certs: list[dict] = []
    # 出力は「SHA-256 hash: ...」「SHA-1 hash: ...」「PEM」の繰り返し
    chunks = re.split(r"(?=SHA-256 hash: )", out.stdout)
    for chunk in chunks:
        m_sha1 = SHA1_RE.search(chunk)
        m_pem = PEM_RE.search(chunk)
        if not (m_sha1 and m_pem):
            continue
        pem = m_pem.group(0)
        info = run(
            ["openssl", "x509", "-noout", "-enddate", "-subject", "-issuer", "-nameopt", "utf8,oneline,-esc_msb"],
            input_text=pem,
        ).stdout
        m_end = re.search(r"notAfter=(.*)", info)
        if not m_end:
            continue
        try:
            not_after = dt.datetime.strptime(m_end.group(1).strip(), "%b %d %H:%M:%S %Y %Z")
        except ValueError:
            continue
        subject = (re.search(r"subject=(.*)", info) or [None, "?"])[1].strip()
        issuer = (re.search(r"issuer=(.*)", info) or [None, ""])[1]
        issuer_o = (re.search(r"\bO\s*=\s*\"?([^\",/]+)", issuer) or [None, "?"])[1].strip()
        certs.append(
            {"sha1": m_sha1.group(1), "pem": pem, "not_after": not_after, "subject": subject, "issuer_o": issuer_o}
        )
    return certs


def identity_sha1s() -> set[str]:
    """秘密鍵と対になっている証明書の SHA-1（期限切れ・未信頼も含めて全部）。"""
    out = run(["security", "find-identity", str(KEYCHAIN)])
    return set(re.findall(r"\b([0-9A-F]{40})\b", out.stdout))


def main() -> int:
    ap = argparse.ArgumentParser(description="login キーチェーンの期限切れ証明書を掃除する")
    ap.add_argument("--dry-run", action="store_true", help="削除せず候補を表示する")
    ap.add_argument("--grace-days", type=int, default=7, help="期限切れからこの日数以上経ったものだけ削除 (既定 7)")
    ap.add_argument("--verbose", action="store_true", help="候補を全件表示する")
    args = ap.parse_args()

    if not KEYCHAIN.exists():
        raise SystemExit(f"login キーチェーンが見つからない: {KEYCHAIN}")

    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    cutoff = now - dt.timedelta(days=args.grace_days)

    certs = list_certificates()
    identities = identity_sha1s()

    expired = [c for c in certs if c["not_after"] < now]
    candidates = [c for c in expired if c["not_after"] < cutoff and c["sha1"] not in identities]
    kept_identity = [c for c in expired if c["sha1"] in identities]
    kept_grace = [c for c in expired if c["not_after"] >= cutoff and c["sha1"] not in identities]

    mode = "DRY-RUN" if args.dry_run else "RUN"
    log(
        f"[{mode}] 証明書 {len(certs)} 件 / 期限切れ {len(expired)} 件 / 削除候補 {len(candidates)} 件 "
        f"(秘密鍵ありで保持 {len(kept_identity)}、猶予 {args.grace_days} 日以内で保持 {len(kept_grace)})"
    )

    if candidates:
        by_issuer = collections.Counter(c["issuer_o"] for c in candidates)
        print("  発行元別: " + ", ".join(f"{k} {n}" for k, n in by_issuer.most_common(8)))
        shown = candidates if args.verbose else sorted(candidates, key=lambda c: c["not_after"])[-10:]
        label = "全件" if args.verbose else "期限が新しい 10 件"
        print(f"  候補（{label}）:")
        for c in sorted(shown, key=lambda c: c["not_after"]):
            print(f"    {c['not_after']:%Y/%m/%d}  {c['subject'][:100]}")
    for c in kept_identity:
        print(f"  保持（秘密鍵あり）: {c['not_after']:%Y/%m/%d}  {c['subject'][:100]}")

    if args.dry_run or not candidates:
        return 0

    # バックアップ（PEM 連結 ＋ 一覧 TSV）
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    pem_path = BACKUP_DIR / f"{stamp}.pem"
    tsv_path = BACKUP_DIR / f"{stamp}.tsv"
    pem_path.write_text("\n".join(c["pem"] for c in candidates) + "\n", encoding="utf-8")
    tsv_path.write_text(
        "sha1\tnot_after\tissuer_o\tsubject\n"
        + "".join(f"{c['sha1']}\t{c['not_after']:%Y-%m-%d}\t{c['issuer_o']}\t{c['subject']}\n" for c in candidates),
        encoding="utf-8",
    )
    os.chmod(pem_path, 0o600)
    log(f"バックアップ: {pem_path}")

    # 削除
    deleted = failed = 0
    for c in candidates:
        r = run(["security", "delete-certificate", "-Z", c["sha1"], str(KEYCHAIN)])
        if r.returncode == 0:
            deleted += 1
        else:
            failed += 1
            log(f"  削除失敗 {c['sha1']} {c['subject'][:80]}: {r.stderr.strip()}")

    remaining = sum(1 for c in list_certificates() if c["not_after"] < now)
    log(f"削除 {deleted} 件 / 失敗 {failed} 件 / 残りの期限切れ {remaining} 件")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
