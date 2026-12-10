# 노트 구조 안내

사례 화면(펼친 노트)의 구조입니다. **무드와 이미지를 입히는 사람은 이 문서만 보고 작업할 수 있게** 정리했습니다.

## 파일 나누기

| 파일 | 무엇 | 누가 주로 고치나 |
|---|---|---|
| `data/cases.json` | 사례 내용 (글, 이미지 경로, 링크) | 소유자 (공개 확인한 내용만) |
| `note/tokens.css` | 무드: 색, 글꼴, 종이 질감, 그림자, 움직임 속도 | ChatGPT |
| `assets/` | 이미지 파일 (종이 질감, 사례 이미지, 장식) | ChatGPT |
| `note/note.css` | 뼈대: 배치, 쪽 나누기, 좁은 화면 | Claude |
| `note/note.js` | 동작: 데이터로 쪽 만들기, 쪽 넘기기, 열고 닫기 | Claude |

무드를 바꿀 때는 `tokens.css`와 `assets/`만 고치면 됩니다. 연출(움직임)을 더할 때는 아래 "연출을 거는 곳"을 쓰고, 새 CSS는 `note/mood.css` 같은 새 파일로 추가해 주세요.

## 노트 한 권의 구성 (4쪽, 펼침 2개)

| 쪽 | 내용 | 이미지 자리 |
|---|---|---|
| 1 | 번호·분류, 제목, 한 줄 소개, 대표 이미지, 기간·역할·함께한 사람 | `hero` 4:3, 1200×900 |
| 2 | 시작한 이유, 내가 맡은 일, 손글씨 메모 한 줄 | — |
| 3 | 과정: 결정 2~4개 (각각 선택적으로 작은 이미지) | `step-1`… 3:2, 900×600 |
| 4 | 결과 숫자 1~3개, 그 뒤로 달라진 것, 산출물 링크 | — |

- 데스크톱: 두 쪽씩 펼쳐 보이고, 아래 ‹ › 버튼이나 좌우 화살표 키로 넘깁니다.
- 휴대폰(760px 이하): 네 쪽이 한 줄로 이어져 스크롤됩니다.
- 비어 있는 글은 `✎ 안내 문구`로, 비어 있는 이미지는 점선 상자에 `이름 · 비율 · 크기`로 표시됩니다. 이 표시가 남아 있으면 아직 채울 곳입니다.

## 이미지 만들 때

- 경로는 `assets/cases/<사례 id>/hero.webp`처럼 두고, `cases.json`의 `src`에 적습니다.
- 크기는 위 표를 따릅니다. 형식은 WebP나 JPEG, 한 장에 300KB 이하.
- 사람 얼굴, 실명, 학교·회사 로고가 보이는 이미지는 쓰지 않습니다. (AGENTS.md 개인정보 규칙)
- 종이 질감처럼 반복되는 배경은 `assets/paper.webp`로 두고 `tokens.css`의 `--note-texture`에 연결합니다.

## 무드 토큰 (`note/tokens.css`)

| 토큰 | 뜻 |
|---|---|
| `--note-paper`, `--note-grid`, `--note-grid-size`, `--note-texture` | 종이 색, 모눈 색과 간격, 질감 이미지 |
| `--note-ink`, `--note-ink-soft`, `--note-pen`, `--note-accent` | 본문 글자, 흐린 글자, 손글씨 펜, 강조(로스팅 주황) |
| `--note-font`, `--note-font-hand`, `--note-title-size` | 본문 글꼴, 손글씨 글꼴, 제목 크기 |
| `--note-slot-bg`, `--note-slot-line`, `--note-photo-border` | 이미지 자리 배경·점선, 사진 테두리 |
| `--note-tape`, `--note-shadow`, `--note-radius`, `--note-dim` | 테이프, 노트 그림자, 모서리, 뒤 배경 어둡기 |
| `--note-open-ms`, `--note-turn-ms` | 펼치는 시간, 쪽 넘기는 시간 |

글꼴을 바꾸면 `index.html` `<head>`의 Google Fonts 링크도 같이 바꿔야 합니다.

## 연출을 거는 곳

**이벤트** (`document`에서 들을 수 있음)

| 이벤트 | 언제 | detail |
|---|---|---|
| `note:open` | 노트가 펼쳐질 때 | `{id, from}` from: `room`(방의 물건) / `list`(목록) |
| `note:turn` | 쪽을 넘긴 직후 | `{id, spread, dir}` dir: 1 다음, -1 이전 |
| `note:close` | 노트를 덮을 때 | `{id}` |

**클래스와 표시**

- `.note.is-open`: 펼쳐진 상태
- `.note-book.is-turning`: 쪽 넘기는 중. `--dir` 값(1 / -1)으로 방향을 알 수 있음
- `[data-slot="hero"]`, `[data-slot="step-1"]`: 이미지 자리
- `[data-anim="tape"]`, `[data-anim="memo"]`, `[data-anim="step"]`, `[data-anim="figure"]`: 연출을 걸기 좋은 요소 (테이프 붙이기, 손글씨 써지기, 과정 하나씩 나타나기, 숫자 올라가기 등)

예시:

```css
/* note/mood.css: 손글씨 메모가 펼친 뒤에 써지듯 나타나기 */
.note.is-open [data-anim="memo"]{animation:write 1s .6s both}
@keyframes write{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0)}}
```

`prefers-reduced-motion`을 켠 사람에게는 움직임이 꺼지도록 해 주세요.

## 방의 물건과 사례 연결

방 안 물건 버튼에 `data-open data-case="<사례 id>"`를 달면, 누를 때 카메라가 다가가 그 사례의 노트가 열립니다. 물건이 늘어나도 노트 구조는 그대로 씁니다.
