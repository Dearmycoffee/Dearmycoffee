# SaI 웹사이트 레이어 만들기

Blender로 벽 4면 × 두 모드(jazz 커피 / ux)를 렌더하고, 물건마다 투명 레이어와 클릭 다각형을 뽑아 `site/`에 넣는다.

| 파일 | 하는 일 |
|---|---|
| `sai_lib.py` | 팔레트(재즈·UX), 12단 그리드, 재질(면 방향 3단 명암·질감), 선 세트, 정사영 카메라, 레이어 렌더 |
| `wall_work.py` | 재즈 작업벽. 3차b 장면 그대로 + 레이어 렌더 + 관 속 원두 12프레임 회전. `SAI_MODE=jazz`, ROASTOA 원본 장면은 `ROASTOA_BLEND`로 지정(저장소에 없음) |
| `walls.py` | 사진벽·도구벽·입구(두 모드), UX 작업벽. `python walls.py <wall> <mode> <out>` |
| `post.py` | 인쇄 질감(재즈: 적갈색 판 어긋남·종이 결 / UX: 짙은 파랑 보조선 어긋남), 물건 잘라내기, 알파 → 클릭 다각형, 원두 애니메이션 WebP. `data/layers.json` 생성 |

순서: `wall_work.py` → `run_all.sh` → `python post.py out site`

원본 렌더(out/), .blend 파일은 올리지 않는다.
