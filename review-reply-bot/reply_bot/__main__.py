"""리뷰 답글 도우미 (테스트 버전)

사용법:
  python -m reply_bot                 # 답글 초안 확인 후 승인한 것만 등록
  python -m reply_bot --dry-run       # 초안만 보고 등록하지 않음
  python -m reply_bot --export log.csv  # 처리 기록 CSV로 저장
  python -m reply_bot --setup naver     # 화면을 클릭해서 플랫폼 설정 만들기
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
from pathlib import Path

import yaml

from .drafter import Drafter
from .platform import SelectorPlatform, open_browser
from .setup import run_setup
from .store import Store

ROOT = Path(__file__).resolve().parent.parent


def load_config(path: str | None) -> dict:
    p = Path(path) if path else ROOT / "config.yaml"
    if not p.exists():
        p = ROOT / "config.example.yaml"
        print(f"[안내] config.yaml 이 없어 {p.name} 로 실행합니다.")
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return "q"


def edit_reply(current: str) -> str:
    print("수정할 답글을 입력하세요. 빈 줄을 입력하면 끝납니다. (아무것도 입력하지 않으면 기존 초안 유지)")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines).strip() or current


def main(argv=None):
    ap = argparse.ArgumentParser(description="내 매장 리뷰에 사장님 답글을 다는 도우미 (테스트 버전)")
    ap.add_argument("--config", help="설정 파일 경로 (기본: config.yaml)")
    ap.add_argument("--platform", help="설정의 platforms 중 사용할 이름")
    ap.add_argument("--dry-run", action="store_true", help="초안만 만들고 등록하지 않음")
    ap.add_argument("--yes-all", action="store_true",
                    help="(데모 전용) 모든 초안을 자동 승인. 실제 플랫폼에서는 사용 불가")
    ap.add_argument("--export", metavar="CSV", help="처리 기록을 CSV로 내보내고 종료")
    ap.add_argument("--setup", metavar="이름", help="리뷰 화면을 클릭해서 플랫폼 설정을 만들고 저장")
    ap.add_argument("--url", help="--setup 과 함께: 리뷰 관리 화면 주소")
    args = ap.parse_args(argv)

    os.chdir(ROOT)
    cfg = load_config(args.config)
    store = Store(ROOT / "reply_log.db")

    if args.export:
        n = store.export_csv(args.export)
        print(f"{n}건을 {args.export} 로 저장했습니다.")
        return

    if args.setup:
        config_path = Path(args.config) if args.config else ROOT / "config.yaml"
        with open_browser(cfg.get("browser", {})) as page:
            run_setup(page, cfg, args.setup, args.url, config_path)
        return

    name = args.platform or cfg.get("platform", "demo")
    if name not in cfg.get("platforms", {}):
        sys.exit(f"설정에 '{name}' 플랫폼이 없습니다.")
    if args.yes_all and name != "demo":
        sys.exit("--yes-all 은 데모에서만 쓸 수 있습니다. 실제 답글은 한 건씩 확인 후 등록해 주세요.")

    platform = SelectorPlatform(name, cfg["platforms"][name])
    reply_cfg = cfg.get("reply", {})
    drafter = Drafter(cfg.get("store", {}), reply_cfg)
    dmin, dmax = reply_cfg.get("delay_seconds", [3, 7])
    limit = int(reply_cfg.get("max_per_run", 20))

    with open_browser(cfg.get("browser", {})) as page:
        platform.open(page)
        if name != "demo":
            ask("브라우저에서 로그인하고 리뷰 관리 화면이 보이면 Enter를 누르세요...")

        reviews = [r for r in platform.unreplied_reviews(page) if not store.seen(name, r["id"])]
        print(f"\n답글이 없는 리뷰 {len(reviews)}건을 찾았습니다. (한 번에 최대 {limit}건 처리)\n")

        posted = skipped = 0
        for i, review in enumerate(reviews[:limit], 1):
            stars = "★" * (review["rating"] or 0) or "별점 없음"
            print("=" * 60)
            print(f"[{i}/{min(len(reviews), limit)}] {review['author']}  {stars}")
            print(f"리뷰: {review['text']}")
            reply, method = drafter.draft(review)
            print(f"\n답글 초안 ({'AI' if method == 'ai' else '템플릿'}):\n{reply}\n")

            if args.dry_run:
                store.log(name, review, reply, method, "draft")
                continue

            while True:
                choice = "y" if args.yes_all else ask("[y] 등록  [e] 수정  [r] 다시 작성  [s] 건너뛰기  [q] 종료 > ")
                if choice == "e":
                    reply = edit_reply(reply)
                    method = "edited"
                    print(f"\n수정된 답글:\n{reply}\n")
                elif choice == "r":
                    reply, method = drafter.draft(review)
                    print(f"\n새 초안:\n{reply}\n")
                else:
                    break

            if choice == "q":
                break
            if choice == "s":
                store.log(name, review, reply, method, "skipped")
                skipped += 1
                continue
            if choice != "y":
                print("  알 수 없는 입력이라 건너뜁니다.")
                continue

            ok = platform.post_reply(page, review["id"], reply)
            store.log(name, review, reply, method, "posted" if ok else "failed")
            print("  ✓ 등록 완료" if ok else "  ✗ 등록 확인 실패 (화면을 확인해 주세요)")
            posted += ok
            time.sleep(random.uniform(dmin, dmax))

        print("=" * 60)
        print(f"완료: 등록 {posted}건, 건너뜀 {skipped}건" + (" (드라이런: 등록 안 함)" if args.dry_run else ""))
        if not cfg.get("browser", {}).get("headless") and not args.yes_all:
            ask("결과를 확인한 뒤 Enter를 누르면 종료합니다...")


if __name__ == "__main__":
    main()
