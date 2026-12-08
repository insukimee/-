# 리뷰 답글 도우미 (테스트 버전)

**내 매장**에 달린 손님 리뷰를 읽어 와서 사장님 답글 초안을 만들고, 사장님이 확인한 답글만 등록하는 프로그램입니다.

- 답글이 없는 리뷰만 골라 옵니다.
- 답글 초안은 Claude가 쓰고, 연결이 안 되면 별점별 템플릿으로 씁니다.
- 한 건씩 **등록 / 수정 / 다시 작성 / 건너뛰기**를 고릅니다.
- 처리 기록은 `reply_log.db`에 저장되고, 같은 리뷰는 다시 처리하지 않습니다. CSV로 내보낼 수 있습니다.

> 손님인 척하는 리뷰나 댓글을 쓰는 기능은 없습니다. 본인 매장의 사장님 계정에서 답글을 다는 용도로만 쓰세요.

## 1. 설치

Python 3.10 이상이 필요합니다.

```bash
cd review-reply-bot
pip install -r requirements.txt
python -m playwright install chromium
```

## 2. 데모로 먼저 실행해 보기

실제 플랫폼에 연결하지 않고 `demo/owner_reviews.html`(가짜 사장님 페이지)에서 동작을 확인합니다.

```bash
python -m reply_bot
```

크롬 창이 뜨고 터미널에 리뷰와 답글 초안이 하나씩 나옵니다.

| 입력 | 동작 |
|---|---|
| `y` | 이 답글로 등록 |
| `e` | 직접 수정 후 다시 선택 |
| `r` | 초안을 새로 작성 |
| `s` | 이 리뷰 건너뛰기 (다음 실행에도 다시 묻지 않음) |
| `q` | 종료 |

다른 실행 방법:

```bash
python -m reply_bot --dry-run          # 초안만 보고 등록은 하지 않음
python -m reply_bot --export 기록.csv   # 처리 기록을 엑셀용 CSV로 저장
```

데모 페이지의 **초기화** 버튼을 누르면 등록한 답글이 지워집니다. 처음부터 다시 테스트하려면 `reply_log.db`도 지우세요.

## 3. AI 답글 사용 (선택)

Claude API 키를 넣으면 리뷰 내용에 맞춘 답글을 씁니다. 키가 없으면 템플릿 답글로 동작합니다.

```bash
# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="발급받은 키"
# macOS / Linux
export ANTHROPIC_API_KEY="발급받은 키"
```

- 키는 https://console.anthropic.com 에서 발급합니다.
- 모델은 `config.yaml`의 `reply.model`에서 바꿀 수 있습니다. 기본값은 `claude-opus-5-5`입니다.
- 거절 응답이 나오면 다른 모델로 넘겨 다시 쓰는 서버 측 대체(fallback) 기능을 켜 두었습니다. 그래도 실패하면 템플릿을 씁니다.

## 4. 설정 파일

`config.example.yaml`을 `config.yaml`로 복사해서 매장 이름, 서명, 답글 톤을 바꾸세요.

## 5. 어사이드 등 이미 쓰고 있는 브라우저에 연결하기

크롬 계열 브라우저는 **원격 디버깅 포트**를 열면 이 프로그램이 연결할 수 있습니다.

1. 브라우저를 디버깅 포트와 함께 실행합니다. 예: `브라우저.exe --remote-debugging-port=9222`
   (실행 옵션을 넣는 방법은 브라우저마다 다릅니다. 바로가기 속성의 "대상" 끝에 붙이는 경우가 많습니다.)
2. 그 브라우저에서 사장님 계정으로 로그인해 둡니다.
3. `config.yaml`에 `browser.cdp_url: "http://127.0.0.1:9222"`를 넣습니다.

연결이 안 되는 브라우저라면 `cdp_url`을 비워 두세요. 프로그램이 직접 크롬을 띄우고, 로그인 상태는 `browser-profile` 폴더에 저장됩니다.

## 6. 실제 플랫폼 연결

네이버 스마트플레이스, 배민, 쿠팡이츠 같은 사장님 페이지는 화면 구조가 자주 바뀝니다. 그래서 이 버전은 **설정 파일의 CSS 선택자**로 동작합니다.

1. `config.yaml`의 `platforms`에 항목을 하나 만듭니다. `naver_smartplace` 예시를 참고하세요.
2. 사장님 리뷰 관리 화면에서 F12를 누르고, 각 요소를 우클릭해 **Copy → Copy selector**로 선택자를 복사해 채웁니다.
   - `review_item`: 리뷰 한 건을 감싸는 영역
   - `author`, `rating`, `text`: 작성자, 별점, 리뷰 내용
   - `existing_reply`: 이미 달린 사장님 답글 (있으면 건너뜀)
   - `open_reply_button`, `reply_textarea`, `submit_button`: 답글 쓰기 버튼, 입력칸, 등록 버튼
3. `platform:` 값을 그 이름으로 바꾸고 먼저 `--dry-run`으로 리뷰가 제대로 읽히는지 확인합니다.

실제 플랫폼에서는 로그인을 마친 뒤 Enter를 누르면 시작합니다.

## 주의

- 각 플랫폼 이용약관에서 자동화 도구 사용이 허용되는지 확인하세요. 공식 답글 API가 있으면 그쪽이 더 안정적입니다.
- 실제 플랫폼에서는 `--yes-all`(전체 자동 승인)을 쓸 수 없습니다. 답글은 한 건씩 확인 후 등록합니다.
- 답글 사이에는 `reply.delay_seconds` 만큼 쉬고, 한 번에 `reply.max_per_run`건까지만 처리합니다.
