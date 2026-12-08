"""브라우저 연결과 리뷰 읽기/답글 등록.

설정 파일의 CSS 선택자만 바꾸면 다른 사장님 페이지에도 쓸 수 있도록
플랫폼별 코드를 따로 두지 않고 선택자 기반으로 동작합니다.
"""
from __future__ import annotations

import hashlib
import re
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

DEMO_PAGE = (Path(__file__).resolve().parent.parent / "demo" / "owner_reviews.html").as_uri()


@contextmanager
def open_browser(cfg: dict):
    """cdp_url 이 있으면 이미 켜 둔 크롬에 연결, 없으면 직접 실행."""
    with sync_playwright() as p:
        cdp_url = (cfg.get("cdp_url") or "").strip()
        if cdp_url:
            browser = p.chromium.connect_over_cdp(cdp_url)
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.new_page()
            try:
                yield page
            finally:
                page.close()  # 사용자의 브라우저 자체는 닫지 않음
        else:
            kwargs = {"headless": bool(cfg.get("headless", False))}
            if cfg.get("executable_path"):
                kwargs["executable_path"] = cfg["executable_path"]
            context = p.chromium.launch_persistent_context(
                cfg.get("profile_dir", "./browser-profile"), **kwargs
            )
            page = context.pages[0] if context.pages else context.new_page()
            try:
                yield page
            finally:
                context.close()


def _parse_rating(raw: str) -> int | None:
    if not raw:
        return None
    stars = raw.count("★")
    if stars:
        return stars
    m = re.search(r"\d+(\.\d+)?", raw)
    return round(float(m.group())) if m else None


class SelectorPlatform:
    def __init__(self, name: str, cfg: dict):
        self.name = name
        self.url = DEMO_PAGE if cfg.get("reviews_url") == "demo" else cfg["reviews_url"]
        self.s = cfg["selectors"]
        todo = [k for k, v in self.s.items() if v == "TODO"]
        if todo:
            raise SystemExit(
                f"[{name}] 설정의 선택자가 아직 비어 있습니다: {', '.join(todo)}\n"
                "README의 '실제 플랫폼 연결' 항목을 보고 채워 주세요."
            )

    def open(self, page: Page):
        page.goto(self.url)
        page.wait_for_load_state("domcontentloaded")

    def _item(self, page: Page, review_id: str):
        attr = self.s.get("review_id_attr")
        if attr:
            return page.locator(f'{self.s["review_item"]}[{attr}="{review_id}"]').first
        for item in page.locator(self.s["review_item"]).all():
            if self._make_id(item) == review_id:
                return item
        return None

    def _text(self, item, key: str) -> str:
        sel = self.s.get(key)
        if not sel:
            return ""
        loc = item.locator(sel)
        return loc.first.inner_text().strip() if loc.count() else ""

    def _make_id(self, item) -> str:
        attr = self.s.get("review_id_attr")
        if attr:
            v = item.get_attribute(attr)
            if v:
                return v
        raw = self._text(item, "author") + "|" + self._text(item, "text")
        return hashlib.sha1(raw.encode()).hexdigest()[:16]

    def unreplied_reviews(self, page: Page) -> list[dict]:
        page.wait_for_selector(self.s["review_item"], timeout=15000)
        out = []
        for item in page.locator(self.s["review_item"]).all():
            if self.s.get("existing_reply") and item.locator(self.s["existing_reply"]).count():
                continue
            out.append({
                "id": self._make_id(item),
                "author": self._text(item, "author"),
                "rating": _parse_rating(self._text(item, "rating")),
                "text": self._text(item, "text"),
            })
        return out

    def post_reply(self, page: Page, review_id: str, reply: str) -> bool:
        item = self._item(page, review_id)
        if item is None or not item.count():
            print("  ! 화면에서 리뷰를 찾지 못했습니다.")
            return False
        if self.s.get("open_reply_button"):
            btn = item.locator(self.s["open_reply_button"])
            if btn.count():
                btn.first.click()
                page.wait_for_timeout(500)
        item.locator(self.s["reply_textarea"]).first.fill(reply)
        item.locator(self.s["submit_button"]).first.click()
        page.wait_for_timeout(1500)
        # 등록 확인: 같은 리뷰에 답글 영역이 생겼는지 확인
        item = self._item(page, review_id)
        if self.s.get("existing_reply") and item is not None:
            return item.locator(self.s["existing_reply"]).count() > 0
        return True
