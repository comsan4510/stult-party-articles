"""予約記事の公開: scheduled ブランチの記事のうち、公開日時を過ぎたものを main へ移す。

    python publish_scheduled.py <queue_dir> <main_dir>

queue_dir 直下の *.md（README.md を除く）の front matter にある
``publish_at: 2026-12-10 12:00``（日本時間）を見て、その日時を過ぎていれば
publish_at の行を外して main_dir 直下へ書き出し、queue_dir からは消す。
git の操作はしない（ワークフロー側で commit / push する）。

公開した slug を 1 行ずつ標準出力に出す。何も公開しなければ何も出さない。
テスト用に環境変数 PUBLISH_NOW（例: 2026-12-10T12:00）で現在時刻を差し替えられる。
"""
from __future__ import annotations

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
PUBLISH_AT = re.compile(r"^publish_at:\s*(.+?)\s*$", re.M)
PUBLISH_AT_LINE = re.compile(r"^publish_at:.*\n", re.M)


def now_jst() -> datetime:
    override = os.environ.get("PUBLISH_NOW")
    if override:
        return datetime.fromisoformat(override).replace(tzinfo=JST)
    return datetime.now(JST)


def split_front_matter(text: str) -> tuple[str, str]:
    if not text.startswith("---"):
        raise ValueError("front matter がありません")
    end = text.find("\n---", 3)
    if end < 0:
        raise ValueError("front matter の終わり（---）がありません")
    return text[: end + 4], text[end + 4:]


def main(queue_dir: Path, main_dir: Path) -> int:
    now = now_jst()
    errors = 0
    for path in sorted(queue_dir.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        text = path.read_bytes().decode("utf-8")
        try:
            head, body = split_front_matter(text)
        except ValueError as e:
            print(f"::error file={path.name}::{e}", file=sys.stderr)
            errors += 1
            continue
        m = PUBLISH_AT.search(head)
        if not m:
            print(f"::error file={path.name}::publish_at がありません", file=sys.stderr)
            errors += 1
            continue
        try:
            when = datetime.fromisoformat(m.group(1).replace(" ", "T")).replace(tzinfo=JST)
        except ValueError:
            print(f"::error file={path.name}::publish_at の形式が違います: {m.group(1)}", file=sys.stderr)
            errors += 1
            continue
        if when > now:
            print(f"wait {path.stem} ({when:%Y-%m-%d %H:%M})", file=sys.stderr)
            continue

        published = PUBLISH_AT_LINE.sub("", head, count=1) + body
        target = main_dir / path.name
        if target.exists():
            if target.read_bytes().decode("utf-8") != published:
                print(f"::error file={path.name}::main に同名の別の記事があります", file=sys.stderr)
                errors += 1
                continue
            # 前回 main への push だけ成功していた場合。予約側から消すだけにする。
        else:
            target.write_bytes(published.encode("utf-8"))
        path.unlink()
        print(path.stem)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
