"""설정 도우미: 사장님 리뷰 화면에서 요소를 클릭해 선택자를 config.yaml 에 저장합니다."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from .platform import DEMO_PAGE, SelectorPlatform

PICKER_JS = (Path(__file__).parent / "picker.js").read_text(encoding="utf-8")

# (설정 키, 제목, 설명, 모드, 생략 가능 여부)
STEPS = [
    ("review_item", "1. 리뷰 한 건 전체", "리뷰 하나를 감싸는 영역(작성자·별점·내용이 모두 들어 있는 카드)을 누르세요. 빨간 테두리가 리뷰 한 건을 감싸면 맞습니다.", "item", False),
    ("author", "2. 작성자 이름", "아무 리뷰에서 작성자 이름(닉네임)을 누르세요.", "child", True),
    ("rating", "3. 별점", "별점(별 모양 또는 숫자)을 누르세요.", "child", True),
    ("text", "4. 리뷰 내용", "손님이 쓴 리뷰 본문을 누르세요.", "child", False),
    ("existing_reply", "5. 이미 달린 사장님 답글", "사장님 답글이 이미 달린 리뷰에서 답글 부분을 누르세요. 화면에 없으면 '건너뛰기'.", "child", True),
    ("open_reply_button", "6. 답글 쓰기 버튼", "답글이 없는 리뷰에서 '답글 쓰기'(또는 '답글 달기') 버튼을 누르세요. 입력칸이 처음부터 보이면 '건너뛰기'. 누르면 실제로 입력칸이 열립니다.", "child", True),
    ("reply_textarea", "7. 답글 입력칸", "방금 열린 답글 입력칸을 누르세요.", "child", False),
    ("submit_button", "8. 등록 버튼", "답글 등록 버튼을 누르세요. (실제로 누르지는 않고 위치만 저장합니다)", "child", False),
]


def _pick(page, title, desc, mode, item_sel, optional):
    page.evaluate(PICKER_JS)
    page.evaluate(
        "([t, d, m, s, o]) => window.__pickerStart(t, d, m, s, o)",
        [title, desc, mode, item_sel, optional],
    )
    print(f"\n{title}\n  {desc}")
    handle = page.wait_for_function("() => window.__pick", timeout=0, polling=300)
    return handle.json_value()


def run_setup(page, cfg: dict, name: str, url: str | None, config_path: Path):
    pcfg = cfg.setdefault("platforms", {}).get(name, {})
    url = url or pcfg.get("reviews_url")
    if not url or url == "TODO":
        url = input("리뷰 관리 화면 주소(URL)를 붙여 넣으세요 (모르면 그냥 Enter): ").strip()
    if url:
        page.goto(DEMO_PAGE if url == "demo" else url)

    print("\n크롬 창에서 로그인하고, 리뷰 목록이 보이는 화면까지 이동하세요.")
    print("답글이 없는 리뷰와 답글이 있는 리뷰가 함께 보이면 가장 좋습니다.")
    input("준비되면 이 검은 창을 클릭하고 Enter를 누르세요...")
    if url != "demo":
        url = page.url  # 사용자가 실제로 이동한 리뷰 화면 주소를 저장

    selectors: dict[str, str] = {"review_id_attr": ""}
    item_sel = None
    for key, title, desc, mode, optional in STEPS:
        while True:
            res = _pick(page, title, desc, mode, item_sel, optional)
            if res.get("skipped"):
                selectors[key] = ""
                print("  → 건너뜀")
                break
            sel = res["selector"]
            dup = [k for k, v in selectors.items() if v == sel and k != "review_id_attr"]
            if dup:
                print(f"  ! 앞 단계({dup[0]})와 같은 곳이 선택됐습니다. 다시 클릭해 주세요.")
                continue
            if mode == "item":
                item_sel = sel
                print(f"  → {sel}  (화면에서 리뷰 {res['count']}건 인식)")
            else:
                print(f"  → {sel}")
            selectors[key] = sel
            if key == "open_reply_button":
                # 입력칸을 열기 위해 실제로 한 번 누름
                item = page.locator(item_sel).nth(res["index"])
                item.locator(sel).first.click()
                page.wait_for_timeout(800)
            break

    page.evaluate("() => window.__pickerStop && window.__pickerStop()")

    cfg["platforms"][name] = {"reviews_url": url, "selectors": selectors}
    cfg["platform"] = name
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
    print(f"\n설정을 {config_path.name} 에 저장했습니다. (플랫폼 이름: {name})")

    # 확인: 화면을 새로 읽어서 리뷰가 제대로 인식되는지 보여 줌
    page.reload()
    page.wait_for_timeout(1500)
    reviews = SelectorPlatform(name, cfg["platforms"][name]).unreplied_reviews(page)
    print(f"\n확인: 답글이 없는 리뷰 {len(reviews)}건 인식")
    for r in reviews[:3]:
        print("  " + json.dumps(r, ensure_ascii=False))
    print("\n내용이 맞으면 이제 실행하세요:  python -m reply_bot --dry-run")
