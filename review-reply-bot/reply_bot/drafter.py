"""리뷰에 대한 사장님 답글 초안 작성.

- use_ai=true 이고 Claude 인증 정보가 있으면 Claude로 작성
- 그 외에는 별점별 템플릿으로 작성
"""
from __future__ import annotations

import random

TEMPLATES = {
    "good": [
        "{author}님, 소중한 리뷰 감사합니다! 맛있게 드셨다니 정말 기쁩니다. 다음 방문 때도 만족하실 수 있도록 정성껏 준비하겠습니다.",
        "{author}님, 좋은 말씀 남겨 주셔서 감사합니다. 앞으로도 변함없는 맛으로 보답하겠습니다. 또 찾아 주세요!",
    ],
    "mid": [
        "{author}님, 방문해 주셔서 감사합니다. 남겨 주신 의견 참고해서 더 만족하실 수 있는 {store}이 되도록 노력하겠습니다.",
    ],
    "bad": [
        "{author}님, 불편을 드려 정말 죄송합니다. 말씀해 주신 부분은 직원들과 함께 꼭 확인하고 개선하겠습니다. 다시 한번 기회를 주시면 더 나은 모습으로 보답하겠습니다.",
    ],
}

SYSTEM_PROMPT = """당신은 음식점·매장 사장님을 대신해 손님 리뷰에 달 '사장님 답글' 초안을 쓰는 도우미입니다.

규칙:
- 사장님 본인 명의의 답글입니다. 손님인 척하거나 다른 매장을 언급하지 마세요.
- 리뷰에 실제로 적힌 내용(메뉴, 칭찬, 불만)을 구체적으로 짚어 주세요.
- 불만 리뷰에는 변명 없이 사과하고, 개선하겠다는 내용을 넣되 확인되지 않은 보상·환불을 약속하지 마세요.
- 할인, 쿠폰, 이벤트처럼 사장님이 정하지 않은 내용은 지어내지 마세요.
- 2~4문장, 한국어, 이모지는 최대 1개.
- 답글 본문만 출력하세요. 따옴표나 설명을 붙이지 마세요."""


def _bucket(rating: int | None) -> str:
    if rating is None:
        return "mid"
    if rating >= 4:
        return "good"
    if rating == 3:
        return "mid"
    return "bad"


class Drafter:
    def __init__(self, store_cfg: dict, reply_cfg: dict):
        self.store = store_cfg.get("name", "저희 매장")
        self.signature = (store_cfg.get("signature") or "").strip()
        self.tone = store_cfg.get("tone", "친근하고 정중하게")
        self.model = reply_cfg.get("model", "claude-opus-5-5")
        self.client = None
        if reply_cfg.get("use_ai", True):
            try:
                import anthropic

                self.client = anthropic.Anthropic()
            except Exception as e:  # 인증 정보 없음 등
                print(f"[안내] Claude를 사용할 수 없어 템플릿으로 작성합니다: {e}")

    def _sign(self, text: str) -> str:
        if self.signature and self.signature not in text:
            return f"{text}\n- {self.store} {self.signature}"
        return text

    def template(self, review: dict) -> str:
        tpl = random.choice(TEMPLATES[_bucket(review.get("rating"))])
        author = review.get("author") or "고객"
        return tpl.format(author=author, store=self.store)

    def draft(self, review: dict) -> tuple[str, str]:
        """(답글, 작성 방식) 반환. 작성 방식은 'ai' 또는 'template'."""
        if self.client is not None:
            try:
                text = self._ai(review)
                if text:
                    return self._sign(text), "ai"
            except Exception as e:
                # 인증 정보가 없거나 네트워크 오류 등: 이번 실행 동안은 템플릿으로 전환
                print(f"[안내] AI 작성 실패로 이번 실행은 템플릿을 사용합니다: {type(e).__name__}: {e}")
                self.client = None
        return self._sign(self.template(review)), "template"

    def _ai(self, review: dict) -> str | None:
        rating = review.get("rating")
        user_msg = (
            f"매장 이름: {self.store}\n"
            f"답글 톤: {self.tone}\n"
            f"작성자: {review.get('author') or '고객'}\n"
            f"별점: {rating if rating is not None else '알 수 없음'} / 5\n"
            f"리뷰 내용:\n{review.get('text', '')}"
        )
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=2000,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}],
        )
        if response.stop_reason == "refusal":
            return None
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        return text or None
