# Ioniq 5 N CarrotPilot Pure-CAN ATC / NOO 프로젝트 메모리 & 인수인계 문서

- **최종 갱신일**: 2026-12-27 KST
- **현재 배포 버전 (실차 + GitHub `main`)**: `PATCH_VERSION = "2026.12.27-ioniq5n-v8.6"`, SHA-256 `8d8248aff13d336c566bd860860c50dcf0fce767de831b500f848df8f9b8638c`, 32개 파일 + 새 파일 3개, 128곳. 실차 Comma 4 `carrot-wip` **`ebd5b1a5`** + **AGNOS `20.8-carrot-bt1`**, 2026-12-27 23:52 설치(Comma 봇의 작업자가 실행), 사전 빌드 뒤 재부팅, 부팅 후 점검 48/48 통과(사라진 설정 없음, 기존 패치 설정 29개 값 그대로, `PatchCanModeFade` 5). **`v8.5`·`v8.6`은 실주행 확인 전.** 이전 배포: `v8.5` SHA-256 `b11240446c2229751c9b8b4efe21c774cc6cc464ae6127091fb18605bcc0d0ad`(GitHub `d0b1437c`).
- **기반 이력 (`v8.0.2`까지)**: `bin9208/carrot-rust-dev` → **최신 업스트림 `ajouatom/openpilot` `carrot-wip` (`30e69c658c`, `34265956` +25커밋, AGNOS `20.8-carrot-bt1` 업그레이드 완료, `v8.0.2` 무충돌 94/94 통과)** + `/data/openpilot/pydeps` 오프라인 휠 부트스트랩 + C++ SCons 빌드 + **`v7.6` 고속 부팅** + **`v7.9.3` 저속 핑퐁·커브 지연 해소** + **`v8.0` `car.capnp @149..@152` & 중복 패치 제거(`PATCH_EXP 24→23`)** + **`v8.0.1` NOO 램프 상한 & S-커브 8.33 m/s 동기화** + **`v8.0.2` LC1→2 램프 상한·슬립레인 래치·S턴 락아웃 해소**
- **최종 감사 판정**: `v8.6` **Gemini 4 Carbon (`high`)**: 조향 REJECT → 고친 뒤 CONFIRM, 웹·설치 도구 REJECT 3회 → 고친 뒤 CONFIRM. **Fable 5.2**: 조향과 설치 두 건 모두 CONFIRM_WITH_NOTES(새 Critical/Major 없음). 참고: 40~59 km/h에서 급한 램프에 들어가는 순간 모드가 바뀌면 `v8.5`보다 1초 9 cm, 2초 20 cm 더 바깥으로 갈 수 있음. 모던 웹 업데이트 뒤에는 `패치 받기`가 8이 된 것을 보고 재부팅. `v8.5` **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 4 Minor / 4 Info)**. 경미 4건은 운용 주의: ① GitHub에 `v8.5`를 올리기 전 `[패치 pull]`을 누르면 패치가 빠지고 재부팅 때 패치 설정 29개가 지워짐, ② 재부팅 전에 시동을 켜면 화면 설정이 지워질 수 있음(`install.py reboot`가 막음), ③ 당근웹 `설정 초기화`는 두 화면 설정을 `모던`(1)으로 바꿈, ④ `모던`으로 바꾸면 표시값·패치 pull이 없고 모던 웹의 업데이트는 패치를 지움. `v8.4` **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 4 Minor / 3 Info)**: 경미 4건과 토크 색 경계 1건을 고친 최종본을 같은 감사자가 다시 확인해 **CONFIRM**(새 지적은 배포하지 않는 시험 파일 1건, 수정함). `v8.3` **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 1 Minor / 4 Info)**. `v8.1` **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 1 Minor / 2 Info)** — 경미 1건: 옆 차로가 막혀 보류된 자동 회전이 30 km/h 아래로 떨어지면 교차로 지점을 지난 뒤에도 시작될 수 있음(`v8.0.2`와 동일, 유지).
- **사용자 운영 선호**:
  - **멀티에이전트 구동 필수**: 향후 분석·리베이스·검증·구현 작업은 항상 **멀티에이전트(병렬 서브에이전트 / Orca 워커)**로 수행한다.
  - 독립 감사 모델은 **Gemini 4 Carbon (`high`)** (`--agent antigravity --model gemini-4-carbon --effort high`) 사용 (**Opus 미사용**).
  - N16 v8 모델: 외장 장치(Jetson/eGPU) 전용이므로 패스 확정.
  - 업스트림 `carrot-wip`에 정식 반영된 CAN 기능·설정은 커스텀 패치에서 제거하고 순정 당근파일럿 설정으로 대체하는 최소화 원칙 적용 (`v7.0`~`v8.0`).
  - 개인 패치 설정은 모두 전용 탭 **`"패치(실험)"` (`PATCH_EXP`, 29개)**에만 통합 배치. 화면 표시 항목 5개는 그 안의 별도 페이지 **`화면 표시 항목` (`PATCH_CAN_DISPLAY`)**에 모으고, 콤마 순정 설정 메뉴에는 넣지 않음(2026-12-25 사용자 요청).
  - **GitHub 설명란**: 새 버전을 올릴 때마다 `README.md`를 현재 버전 기준으로 고치고, 저장소 About 설명의 버전도 갱신. 지난 버전 기록은 `CHANGELOG.md`에 둠(2026-12-25 사용자 요청).
  - **네트워크 자동 탐색 규칙**: 업데이트/점검 시 콤마 4 IP가 불분명하거나 응답이 없으면 **로컬 PC의 내부 IP 대역(`/24`, `ipconfig` 기준)에서 `:7000` / `:6999` 포트를 자동 스캔**해 콤마 4를 찾아 적용한다(사용자 재문의 최소화).
  - 2026-12-08 기준 아이오닉 5 N 전용 하드웨어·기능 스위치 35개 유지 + 튜닝값 68개 기본값 초기화 완료; 업스트림 `NaviTurn` 채택에 따라 **`VehicleNaviRouteDrive=1`**, **`VehicleNaviAtcSeparateSettings=1`**(실차 값, 1이 맞음. 이전 문서의 0은 오류) 유지(`AtcPreLaneChange`/`VehicleNaviAtcPreLaneChange`는 업스트림 `d5727364`에서 완전 퇴역).

---

## 1. 차량·기기·저장소 환경 정보

| 항목 | 상세 정보 |
| :--- | :--- |
| **차량** | 2024 현대 아이오닉 5 N (`HYUNDAI_IONIQ_5_N`, ccNC CAN-FD, HDA II, `hyundai_m` 하네스) |
| **기기 / 네트워크** | Comma 4 (`mici`), 최근 확인 IP **`192.168.45.38:7000`** (2026-12-27, 이전 `172.30.1.39` / `172.30.1.29` / `192.168.45.220` / `172.30.1.81` / `172.30.1.44` / `192.168.1.208`, 복구 포트 `:6999`), Web Terminal PTY `/ws/terminal_pty` (`pty_output` base64 JSON) |
| **기반 오픈파일럿** | `ajouatom/openpilot` 브랜치 **`carrot-wip`**, 순정 커밋 **`ebd5b1a5`** (AGNOS `20.8-carrot-bt1`, Python + Cython/C++ SCons 빌드, `/data/openpilot/pydeps` 오프라인 휠 부트스트랩) |
| **GitHub 별도 패치 저장소** | `https://github.com/Golgory/carrot-ioniq5n-patch` (Public, `main`, Unix LF) |
| **로컬 패치 경로** | `C:\Users\golgo\Desktop\Ai Work\개인 사용\Utility\carrot-ioniq5n-patch\` (**`apply_patch.py`** [현행 `carrot-wip` Python용 `v8.6`], `apply_rust_patch.py` [보관용 Rust `v1.2`], `install_on_comma.sh`, `README.md`, `CHANGELOG.md`, `PROJECT_MEMORY.md`) |
| **Comma 4 설치 경로** | `/data/carrot_patch` (별도 Git 클론), 패치 대상 `/data/openpilot` (**32개** 파일 수정 + 새 파일 `web/js/patch_pull.js`, `ui/mici/patch_display.py`, **128곳**, `--revert` 및 생성 코너레이더 DBC 자동 복구 지원) |
| **로컬 PC 참고** | Windows PowerShell 5.1 (`&&`/`||` 미지원, `;` 사용), `git.exe` 미설치 → GitHub 푸시는 **`gh api`**(Git Blobs/Tree/Commit/Ref API) 사용, Comma 4 원격 실행은 WebSocket PTY(`comma_ws_exec.py`) + 600B base64 청크 업로드 사용 (`MAX_CANON=4096` 회피) |

---

## 2. 버전별 핵심 변경 이력 (`v4.2 → rust-v1.2 → v8.6`)

### `v8.6` (2026-12-27 — 같은 업스트림 `ebd5b1a5`, **실주행 확인 전**)
- **전환 섞기 (`controlsd.py` `ModeFade`, `PatchCanModeFade` 기본 5)**: `start()`(필터 앞) → 필터 → `mix()` → `clip_curvature` → `limit()`. 첫 설계(1.0초, 더 꺾을 때 0.5초, 제한 없음)는 독립 감사가 REJECT: 잘못된 차선에 끌리던 조향을 유지(모의 최대 70 cm), S자 커브, 운전자 조향 무시, 안쪽 쏠림 누락. 고친 설계는 양방향 0.5초, 0.9 m/s² 제한, 60 km/h 미만, 운전자 조향·지시등·회전 때 종료.
- **모의(22~60 km/h 전환 438회)**: 목표 각도 뜀 최대 18.9° → 9.7°, 상위 10 % 3.3° → 1.8°, 위치 변화 안팎 5 cm 이내. 조향 이득 ±15 %에서도 같음. 저장된 주행 509구간(305분) 재생에서 값 0은 `v8.5`와 모든 프레임이 같음.
- **60 km/h 제한 이유**: `4d2` 세그먼트 57(68 km/h, 반경 132 m)에서 조향 토크가 한계라 0.5초만 늦어도 26 cm 바깥으로 밀림. 이 속도에서는 전환 때 뜀이 원래 작음(중앙값 0.4°).
- **20 km/h 미만의 느린 좌우 흔들림(레인리스 모델 자체)은 그대로.**
- **`모던` 당근웹**: 웹 프로그램은 저장소의 `carrot_settings.json`을 시작할 때마다 읽으므로 설정 추가만으로 보임. 숫자만 표시할 수 있어 추천값은 `PatchCanCenterShown`(0 측정 전, 1~10 = 0~9분, 11~31 = -10~+10 cm)로 복사. 도우미 `scripts/ioniq5n_patch_worker.sh`가 부팅마다 하나 실행됨. 기록은 `/data/carrot_patch_log.txt`.
- **시험**: 콤마에서 설치·되돌리기 예행 133개 항목 통과. 시험 파일 260개: 결과가 `v8.5`와 같고 새 실패는 하나(`test_modern_display_defaults_and_legacy_recovery[CarrotUiRenderer]`, 기본값을 일부러 0으로 바꾼 결과). 전체 `state_control`을 섞기 ON/OFF로 실행. 모던 당근웹과 도우미는 콤마의 격리된 복사본에서 실제 웹 프로그램으로 시험. 실제 부팅, GitHub에서 직접 받기, 실주행은 설치 뒤에만 확인할 수 있음.
- **감사**: **Gemini 4 Carbon (`high`)**: 조향 REJECT → 고친 뒤 CONFIRM, 웹·설치 도구 REJECT 3회 → 고친 뒤 CONFIRM. **Fable 5.2**: 조향과 설치 두 건 모두 CONFIRM_WITH_NOTES(새 Critical/Major 없음). 참고: 40~59 km/h에서 급한 램프에 들어가는 순간 모드가 바뀌면 `v8.5`보다 1초 9 cm, 2초 20 cm 더 바깥으로 갈 수 있음. 모던 웹 업데이트 뒤에는 `패치 받기`가 8이 된 것을 보고 재부팅.
- **되돌리기**: 섞기는 `PatchCanModeFade=0`, 전부는 `bash /data/carrot_deploy/rollback.sh`, `prebuild.sh absent`, 재부팅 → `v8.5`.

### `v8.5` (2026-12-27 — 업스트림 `ebd5b1a5`(+72커밋) 리베이스, **실주행 확인 전**)
- **패치와의 충돌**: 122곳 중 1곳(`dispatcher.py`의 `_needs_repo_lock` 줄, 업스트림이 `git_reset_repo_preview` 추가). `car.capnp` 패치 필드는 `@150~@153` → `@151~@154`(업스트림이 `@150`에 `parallaxCrossingTrackId`). 옛 로그는 옛 스키마로 읽어야 함.
- **`모던` 화면·웹**: 업스트림 `openpilot/common/startup_display.py`가 첫 부팅에 `CarrotUiRenderer=1`, `CarrotWebMode=1`로 바꾸고 `/data/carrot/state/modern-display-v1.done`을 남김. 두 화면에 패치가 없으므로 재부팅 전에 둘 다 `0`으로 쓰고 표시 파일을 만들어 둠.
- **업스트림에서 이 차에 영향이 있는 것**: `lead_margin.py`(14~79 km/h에서 앞차와 가까워질 때 최대 0.45 m/s² 추가 감속, 합쳐서 -1.8 m/s²보다 세지 않음), 판다 펌웨어(100 ms 넘게 밀린 조향·제동 명령 폐기, 첫 부팅에 자동 기록), 앞차를 따라 멈춘 뒤 초록불 알림. AGNOS, 파이썬 패키지, tinygrad, 주행 모델은 같음.
- **시험**: 콤마에서 설치·되돌리기 예행 133개 항목 통과. 시험 파일 262개 실행: 결과가 `v8.4`와 같음(남은 실패는 `v8.4`에도 있는 것), 새 업스트림 시험(앞차 여유 31개, 앱 시각 13개)과 패치 자체 시험(빨간불 정지 16개, 카메라·내비 우선순위 77개, 모델 선택 11개) 통과. PC에서 그린 주행 화면 69장이 `v8.4`와 픽셀까지 같음.
- **감사**: **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 4 Minor / 4 Info)**. 경미 4건은 운용 주의: ① GitHub에 `v8.5`를 올리기 전 `[패치 pull]`을 누르면 패치가 빠지고 재부팅 때 패치 설정 29개가 지워짐, ② 재부팅 전에 시동을 켜면 화면 설정이 지워질 수 있음(`install.py reboot`가 막음), ③ 당근웹 `설정 초기화`는 두 화면 설정을 `모던`(1)으로 바꿈, ④ `모던`으로 바꾸면 표시값·패치 pull이 없고 모던 웹의 업데이트는 패치를 지움.
- **시험 환경 주의**: AGNOS `20.8`은 `comma.service`를 뺀 모든 서비스를 128 MB로 제한함(`/lib/systemd/system/service.d/background.conf`). `systemd-run -p MemoryMax=…`는 무시되므로 시작 뒤 `systemctl set-property --runtime`으로 올려야 함. 실제 설치는 웹 터미널(`comma.service`)에서 돌아 해당 없음.
- **되돌리기**: `bash /data/carrot_deploy/rollback.sh`, `prebuild.sh absent`, 재부팅 → `a0672fb0` + `v8.4`.

### 12/26~27 주행 분석 (`4d5`~`4d7`, 129 km, 처음으로 `v8.2`~`v8.4` 코드로 주행)
- **점검**: 토크 1~3 Hz 0.0082, 좌우 흔들림 2.6 cm로 기준 안. 오른쪽 커브(65 km/h 이상)에서 바깥으로 20 cm 넘게 벌어진 비율 0~3 %(이전 5~7 %). 큰 회전 뒤 운전자가 되돌린 비율 40 %(20회 중 8회, 이전 57 %, p = 0.22로 아직 증명 안 됨). 카메라 6곳에서 급제동 없음. 빨간불 정지는 표본 부족.
- **`PatchCanCurveCenter` 기대 효과는 보이지 않음**: 레인 모드 커브에서 안쪽 8.5 cm로 `v8.1`(8.5 cm)과 같음(예상 3.3 cm).
- **15:20 램프(반경 240→35 m, 32~37 km/h) 좌우 흔들림**: 차선 신뢰도가 떨어져 레인리스로 갔다가 정확히 1초 뒤 레인 모드로 돌아오기를 반복. 두 모드의 목표가 달라 바뀔 때마다 핸들 목표가 최대 22.6° 뜀. 14:24~14:25 정체 구간은 모델이 감속을 예상할 때마다(`LaneModelSpeedGuard`) 바뀐 것.
- **모드가 바뀌는 원인(정확한 재현, 99.6 % 일치)**: 약한 차선 59 %, 감속 예상 22 %, 방향지시·ATC 15 %, 18 km/h 미만 4 %.
- **반복 전환 빈도**: `UseLaneLineSpeed` 30일 때 100분당 1.5회, 20일 때 7.7회(p = 0.002, 도로와 버전 차이는 배제 못 함).
- **레인리스 전체 전환 모의(503구간, 167분)**: 직선에서 중앙보다 약 12 cm 왼쪽, 60 km/h 이상 커브에서 안쪽 12 → 28 cm(30 cm 초과 14 → 48 %), 저속 직선의 느린 핸들 움직임 1.45배. 대신 전환 충격이 없고 빠른 토크 떨림은 절반. 권장하지 않음.
- **후속**: 모드가 바뀔 때 섞기는 `v8.6`에 적용(위 항목. 당시의 "위치 손해 없음"은 안쪽 쏠림을 세지 않은 값이었음).
- **`PathOffset` -4 유지**: 사용자가 주행하면서 차가 오른쪽으로 쏠린다고 느껴 12/27 15:07에 +4 → -4로 바꿈(+가 오른쪽). 카메라 기준 직선 위치는 -1.3 → -6.8 cm. 추천값 +4~+5는 카메라가 본 차선을 기준으로 한 것이라 카메라 자체의 치우침은 알 수 없음. 운전자의 판단을 기준으로 함. 순정 전방 카메라(버스 1, `0x360`, 양쪽 차선 위치 0.01 m 단위, 3000 = 0 m)와 188분 비교한 결과 콤마는 2 cm 안에서 일치하므로 카메라 치우침은 확인되지 않음. 운전자가 짧게 당긴 핸들은 왼쪽 21회, 오른쪽 2회이고 대부분 차가 오른쪽으로 10 cm 넘게 갔을 때임.

### `v8.4` (2026-12-25 — 같은 업스트림 `a0672fb0`, 화면 전용, **실주행 확인 전**)
- **액정 전체 사용 (사용자 요청)**: `hud_renderer.whole_display`(깔끔한 HUD ON, OBD 동글 없음)이면 `augmented_road_view.py`가 `SIDE_PANEL_WIDTH` 60을 빼지 않음. 그리는 순서: 영상 → 하단 음영 → 신뢰도 원 → HUD(폭 498) → 후측방 경고 → 경고창 → 얼굴(+60, +9) → 신호등. 신뢰도 원은 검은 사각형 대신 둥근 그림(`confidence_ball.draw_circle_gradient`). 저장된 주행 71분에서 원의 중심 높이는 중앙값 y 90, 5~95 % 58~183이고, 44 %의 시간은 y 121 아래에 닿으므로 원을 글자 뒤에 둠.
- **주행 화면 표시값 5개 (`mici/patch_display.py` 새 파일, `hud_renderer.py`에서 호출)**: 차로 중앙 위치, `PathOffset` 추천값, 조향 토크 비율, 앞차 간격(실제/목표), 분기 상태. 속도 카드 오른쪽(x 202)부터 화면 오른쪽 끝(x 532)까지, y 121~230에 두 줄로 표시. 운전자 얼굴(x 452~, y 170~)은 비워 두고, 교차로 문구가 나오면 그 위로 올라감. 켠 개수에 따라 칸과 글자 크기가 바뀜. 경고가 떠 있거나 `PatchCanCleanMiciHud=0`이면 표시하지 않음. 오류가 나면 표만 사라지고 나머지 화면은 그대로.
- **스위치 (`PatchCanHudLane`, `PatchCanHudOffset`, `PatchCanHudTorque`, `PatchCanHudGap`, `PatchCanHudFork`, 기본 1)**: 당근웹 `설정 > 패치(실험) > 화면 표시 항목`에만 있음. 바꾸면 2초 안에 적용.
- **계산식**: 차로 = `-(laneLines[1].y + laneLines[2].y) / 2`, 양쪽 확률 0.7 초과, 차선변경 중 제외, 0.7초 평활. 토크 = `|carOutput.actuatorsOutput.torque|`(`STEER_MAX` 대비). 간격 목표 = `longitudinalPlan.desiredDistance / vEgo`. 저장된 주행에서 실제 간격과의 차이 중앙값 0.05~0.09초. `tFollow`는 정지 거리가 빠져 0.5~0.9초 어긋나므로 쓰지 않음. 분기 = `carrotMan.atcType`(`canceled`면 취소됨. `carrot_serv.py`가 분기 400 m 안에서만 `canceled`를 붙이므로, 그보다 먼저 취소하면 방향과 거리가 그대로 나옴).
- **시험**: 단위 검사 14,734개(칸 겹침·글자 넘침 포함), 실제 `AugmentedRoadView`로 그린 화면 34가지(깔끔한 HUD를 끄면 원의 가장자리 말고는 v8.3과 같음. OBD 첫 줄의 숫자는 검은 고리에 가리지 않게 됨), 저장된 주행 157세그먼트(155분) 재생 오류 0. 콤마에서 설치·되돌리기 리허설 133개 항목 통과, 화면 시험 파일 22개 실행: 새 시험 17개 통과, `v8.3`에서도 돌린 파일은 결과가 같음(남은 실패는 `v8.3`에도 있는 것).
- **파일**: `v84/apply_patch.py` SHA-256 `ac04649425630106705d36f7016a5f4eeda57d03670165741001f4412cea08ae`, 32개 파일 + 새 파일 2개, 121 ops, 추가 키 30개(보이는 설정 29개). 주행 코드는 v8.3과 같음.
- **감사**: `v8.4` **Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 4 Minor / 3 Info)**: 경미 4건과 토크 색 경계 1건을 고친 최종본을 같은 감사자가 다시 확인해 **CONFIRM**(새 지적은 배포하지 않는 시험 파일 1건, 수정함).
- **되돌리기**: 값은 스위치 OFF, 전체 화면은 `PatchCanCleanMiciHud` OFF, 전부는 `bash /data/carrot_deploy/rollback.sh` 후 재부팅(v8.3으로 돌아감).

### 전체 설정 검증 (2026-12-25, 저장된 주행 94회 / 258개 설정, 병렬 에이전트 8개)
- **판정**: 확인됨 60, 모의·코드로만 확인 24, 효과 없음 109, 판단 불가 53, 의심 5, 변경 제안 2, 판정 안 함 5.
- **적용한 변경**: `CustomSteerDeltaDown 8→6` 하나(22:24, 재부팅 완료, 점검 통과). 되돌리기: `8`. `DriverMonitoringMode`는 제안했으나 사용자가 바꾸지 않음(`1` 유지).
- **코드로만 고칠 수 있는 것(미적용)**: 서 있는 앞차 뒤에서 급한 정지(고정된 편안한 제동 2.4), 취소한 분기 상태가 400 m 안의 다음 분기로 이어짐(`carrot_serv.py`).

### `v8.3` (2026-12-25 — 같은 업스트림 `a0672fb0`, **실차 설치 완료 / GitHub 공개 / 실주행 확인 전**)
- **커브 안쪽 쏠림 (`lateral_planner.py`, `PatchCanCurveCenter`, 기본 1)**: 차로 모드 계획기의 카메라 회전 반경을 `1.8 - 0.0029 v²`에서 실측 `1.85 - 0.0013 v²`(0 미만은 0)로 교체. 0이면 v8.2와 동일. 0.5초마다 읽으므로 주행 중 전환 가능. 레인리스에는 효과 없음.
- **모의 (`PathOffset 4`, `CustomSteerDeltaDown 8` 상태. 실차는 같은 날 22:24부터 6)**: 커브 안쪽 쏠림 중앙값 12/25 주행 8.4→3.3 cm, 이전 주행 94구간 10.5→5.6 cm. 직선 흔들림 ×1.02, 핸들 ×0.99, 토크 ×0.99. 조향 반응이 20% 약하면 우커브에서 바깥으로 약 8 cm.
- **콤마 시험**: 시험 결과 v8.2와 동일(새 실패 없음). 실제 계획기에서 스위치 0은 14,397개 계획 모두 v8.2와 동일, 스위치 1은 커브 조향이 몇 % 작아짐, 계산 실패 0, 계산 시간 동일.
- **파일**: `v83/apply_patch.py` SHA-256 `c28f2b4cd0d53aa1a1f671d69ac93ae0075689e56c0752b50b2850cf410d406c`, 30개 파일, 110 ops. 작업 폴더는 v8.2와 같은 위치의 `v83`.
- **감사**: Gemini 4 Carbon (`high`) CONFIRM (0 Critical / 0 Major / 1 Minor / 4 Info). 경미 1건: `install.py` 없이 `deploy.sh`만 직접 쓰고 백업까지 지우면 `rollback.sh`가 v8.2 파일을 못 찾고 아무것도 바꾸지 않은 채 멈춤 → `install.py put`을 쓰면 해당 없음. 참고: 이미 바깥쪽이던 커브 구간(전체의 21~25%)은 3~4 cm 더 바깥, 연속 S커브는 이득 없음(+0.1~0.7 cm).
- **설치 때 생긴 문제 (빌드 시각 충돌)**: 콤마 4는 부팅 때 시계가 틀리면 `build_time.py`가 매번 같은 시각(HEAD 커밋 시각 + 1초)으로 맞춤. 새 `params.o`가 이전 부팅 때와 같은 초(16:12:43)에 만들어졌고, SCons `MD5-timestamp`가 바뀌지 않은 파일로 판단해 이전 `libcommon.a`/`params_pyx.so`를 캐시에서 꺼냄 → `Native Params do not match this checkout` 화면. 설정 키를 추가하는 모든 업데이트에서 다시 생길 수 있음.
  - **복구 방법 (확인됨)**: 시계가 맞은 뒤 `carrot_params_keys.sha256`과 새 `params.o`의 캐시 파일을 지우고 `scripts/ensure_params_build.sh` → `params_check.py` → `scons -j3 --cache-populate --minimal` → 재부팅. **GPU 그룹이 있는 셸에서 실행할 것**: `systemd-run --uid=comma`로 실행하면 GPU를 못 찾아 주행 모델을 CPU용으로 만듦.
  - **다음 배포부터**: 재부팅 전에 시계가 맞는 상태에서 이 빌드를 먼저 끝내고 `params_check.py`로 확인.
- **되돌리기**: 웹 `패치(실험)`에서 스위치 OFF, 또는 `bash /data/carrot_deploy/rollback.sh` 후 재부팅(v8.2로 돌아감).

### `v8.2` (2026-12-25 — 같은 업스트림 `a0672fb0`, **같은 날 `v8.3`에 포함 / 실주행 확인 전**)
- **카메라 감속 (`carrot_serv.py`)**: 목표 속도 곡선보다 빠를 때 남은 거리에 필요한 만큼 고르게 감속. 요청 속도는 v8.1(같은 설정)보다 낮아지지 않음. 필요한 감속이 1.0 m/s²를 넘으면 기존 제동으로 되돌아가기 시작해 1.6 m/s²부터 완전히 기존 방식. 모의: 저장된 90회 주행의 카메라 접근 39건에서 최대 제동 평균 -0.58→-0.46, 최악 -1.51→-1.00 m/s², 카메라 통과 속도 차이 최대 +0.1 km/h.
- **앞차 없는 빨간불 정지 (`carrot_functions.py`)**: 20~80 km/h에서 최종 정지 목표만 최대 10.6% 앞당김(10 m 이내는 0%). 상태 변수는 v8.1과 동일. 모의: -2.92→-2.32, -2.04→-1.80, -2.87→-2.45, -3.62→-3.09 m/s², 정지 위치는 최대 0.9 m 앞. 실제 정지점이 늦게 정확히 잡힌 경우에는 0.3~0.45 m/s² 더 세게 제동할 수 있음. 레이더 앞차가 있으면 효과 없음. 잘못 인식한 빨간불 79건에서 추가 속도 손실 최대 3.2 km/h.
- **K-model (`cheddar_model.py`)**: 첫 프레임이 150 ms를 넘기면 그 부팅 동안 CD210으로 전환. K-model 자체가 빨라지는 것은 아님.
- **차로 중앙 보정 추천값 (`lateral_planner.py`, `PatchCanCenterHint`, 보기 전용)**: 레인 모드 직선에서 10분 이상 재서 `PathOffset`에 넣을 값을 표시. 조향은 바꾸지 않음. `CameraYawTrimDeg`를 바꾸면 처음부터 다시 측정. 추천값이 바뀔 때마다 당근웹 변경 기록에 남음(알려진 경미 사항).
- **`[패치 pull]` (`dispatcher.py`)**: 이전 패치를 그 패치의 스크립트로 먼저 되돌림. v8.1 위에 바로 적용하면 거부함(`--revert` 먼저).
- **설정 변경 (2026-12-25 저녁, 주차 상태, 실주행 확인 전)**: `AutoNaviSpeedCtrlEnd 7→10`(카메라 감속), `PathOffset 0→4`(직선에서 왼쪽 약 4 cm 쏠림), `CustomSteerDeltaDown 6→8`(턴 끝 토크 해제). 되돌리기: `7`(v8.1로 되돌릴 때만) `/ 0 / 6`. **`CustomSteerDeltaDown`은 같은 날 22:24에 사용자 결정으로 다시 6** (아래 설정 검증).
- **감사**: 1차 후보(`01a4a9aa…`)는 Gemini 4 Carbon (`high`)이 카메라와 빨간불에서 REJECT(중대 5건) → 수정 → 2차(`88f5f984…`) 세 부분 모두 CONFIRM(0 Critical / 0 Major). 이후 변경은 `dispatcher.py`의 표식 이름 하나와 변경 기록 문구뿐.
- **설치 기록**: 콤마에서 시험 263개(새 실패 없음), 실제 계획기 비교 6구간 모두 v8.1과 동일, 설치·되돌리기 예행 131항목 통과 후 설치. 되돌리기: `bash /data/carrot_deploy/rollback.sh` 후 재부팅. 재부팅 직후에는 기기 시계가 과거로 표시될 수 있으므로 `postboot`은 시계가 맞은 뒤 실행(12/24 K-model 오류를 새 오류로 세는 오경보 있었음).

### 12/25 주행 분석 (`4d1`~`4d4`, 160세그먼트, v8.1 상태로 주행)
- **직선**: 토크 1~3 Hz `0.0141→0.0078`, 핸들 각도 0.8~2 Hz `0.128→0.061°` 합격. 남은 움직임은 레인↔레인리스 전환 구간에 집중(핸들 움직임 약 2배).
- **고속도로와 일반도로(제한 60~80)**: 중앙에서 벗어난 거리 중앙값 5 / 9 cm, 20 cm 초과 3 / 16%, 레인리스 비율 7 / 30%, 모드 전환 2.2 / 8.1회/분, 양쪽 차선 인식 97 / 85%, 차로 폭 3.34 / 3.03 m.
- **레인 모드를 0.5초 더 유지하는 방안**: 모의에서 커브가 3~23% 나빠져 **기각**.
- **차로 중앙 자동 보정**: 자동 적용의 이득은 평균 0.3 cm. 표시 전용으로 유지하고 값은 한 번 직접 입력.
- **커브**: 레인 모드 우 1~2 cm, 좌 13~15 cm 안쪽. 원인은 왼쪽 약 4 cm 고정 쏠림 + 계획기의 카메라 회전 반경이 작음(5~8 cm) + 급한 램프의 토크 한계.
- **턴 60° 이상 41회**: 운전자가 먼저 조향한 경우 72%, 그 뒤 모델이 더 작게 돌려고 함. 내비 회전 3회는 시스템이 처음부터 조향했고 모두 정상. 안내: 30 km/h 아래에서 회전 전에 방향지시등.
- **상태**: 조향 오류 0, 프로세스 오류 0, 최고 60.5 °C. -2 m/s² 넘는 제동 26회 중 25회가 앞차. `TFollowGap1 95→120`은 사용자 답변 대기.

### `v8.1` (2026-12-24 — `carrot-wip` `a0672fb0`(+115커밋) 리베이스 + 흔들림·커브 원인 분석 + 병렬 감사 지적 수정)
- **흔들림 원인 (749세그먼트 분석)**: tanh 마찰항은 주원인이 아님(모의 영향 0~3%). 가장 큰 원인은 목표 곡률 자체의 움직임이고, 토크 루프가 이전보다 강하게 조여진 점(`LateralTorqueAccelFactor=3200`, `LateralTorqueFriction=50`, `LatMpcJerkCost=2`)이 두 번째. 증가분의 약 절반은 원인 미확정(도로 차이 포함).
- **조향 코드**: S-커브 필터와 `PatchCanSmoothSteerCurve` 제거(`PATCH_EXP 23→22`). NaN/무한대 목표는 0.5초 유지 후 횡제어 해제. tanh 마찰(`PatchCanTanhFrictionScale=25`)은 유지. `SteerRatioHighSpeedRate`는 100 유지(100 초과 시 이 차는 고속에서 더 안쪽으로 조향).
- **차선변경·회전**: 새 방향지시등 없이는 두 번째 자동 차선변경 금지, 변경이 끝날 때까지 방향지시등 유지, 변경 중 반대 조향은 해당 분기 최종 거부, 보류된 자동 회전은 교차로 지점 이후 시작 금지, 급회전 전환은 운전자 조향 필요, 자동 추월은 크루즈 작동 중에만.
- **속도**: `0x4B9` 지도 구간 제한속도 사용 중단. 실차 `000004b2` 3310초에서 60 구간 설정속도가 65→100으로 뛴 원인.
- **실차 파라미터 변경 (2026-12-24, 사용자 승인)**: `LateralTorqueAccelFactor 3200→3750`(12/18 확정값과 동일), `LateralTorqueFriction 50→30`(실측 마찰 25~27에 맞춤), `LatMpcJerkCost 2→4`(업스트림 기본값). 모의 예상: 토크 1~3 Hz ×0.63, 핸들 각도 ×0.76~0.81, 차로 중앙에서 약 1.6 cm(최대 약 5 cm) 더 벗어날 수 있음. **실주행 확인 전**. 되돌리기: `3200 / 50 / 2`.
- **다음 주행 판정 기준 (핸즈오프, 40 km/h 초과, 8초 이상 구간)**: 토크 1~3 Hz 표준편차 기준 0.0141 → 0.0105 이하 합격, 0.0125 이상 불합격. 핸들 각도 0.8~2 Hz 기준 0.128° → 0.105° 이하 합격.
- **알아둘 동작 차이**: 연속 두 차로 이동 시 두 번째 변경은 약 14~18초 뒤. 변경 중 반대로 조향해 분기를 거부하면, 300 m 안에 바로 이어지는 같은 방향 분기도 자동 변경하지 않음(운전자가 직접 이동). 30 km/h 이상 자동 회전은 회전 방향 옆·뒤·앞이 막혀 있으면 대기.
- **배포**: `deploy.sh`/`rollback.sh`(콤마 `/data/carrot_deploy`)로 설치. `/data/params/d`는 심볼릭 링크이므로 백업은 `cp -aL`. 순정 상태로 한 번이라도 부팅하면 `PatchCan*` 설정값이 삭제됨. 콤마에서 빌드 두 개를 동시에 돌리지 말 것(12/23 커널 패닉 발생).
- **첫 실주행 결과 (2026-12-24 저녁, `4cd`~`4d0`, 50 km)**: 토크 1~3 Hz `0.0103` 합격. 핸들 각도 `0.099°`와 차로 내 흔들림 `3.1 cm`는 줄었으나 데이터 부족으로 미확정.
- **실차 파라미터 변경 2차 (2026-12-24 23:13, 코드 변경 없음, 실주행 확인 전)**: `LatMpcInputOffset 4→0`, `CustomSteerDeltaDown 4→6`. 되돌리기: `4 / 4`.
  - **커브 안쪽 쏠림**: 좌우 모두 약 10~20 cm 안쪽(업데이트 전에도 동일). `LatMpcInputOffset=4`가 차로를 4% 앞서 읽어 경로를 약 8% 더 휘게 하며 쏠림의 약 절반을 차지. 모의 예상(중앙값): 우 15→5 cm, 좌 27→16 cm. 레인리스에는 효과 없음. 바깥으로 30 cm 넘게 벗어나는 시간은 0→1%.
  - **직각 턴 끝 과회전**: 조향 토크 해제가 느림(409→0에 1.0초). 뚜렷한 3건 중 2건이 이 원인, 1건은 주행 모델이 도로보다 크게 돌려고 한 것(설정으로 해결 불가). 모의 예상: 심한 턴의 과회전 약 10~20% 감소, 일부 턴은 바깥으로 최대 1.3 m 더 벗어날 수 있음. (이전에 적은 "Panda 한도 10"은 잘못 읽은 것. 순정 카메라의 토크 해제는 지속 시 프레임당 6.4를 넘지 않음.) `CustomSteerDeltaDownLC=0`이므로 차선변경에도 6이 적용됨.
- **`CameraYawTrimDeg`**: 0이 아니면 `calibrationd`의 자동 보정이 멈춤(업스트림 동작). 로그 `initData`의 값은 경로 시작 시점 값이라 주행 중 변경은 반영되지 않음. 현재 `-50`(사용자 설정).
- **급감속 분석 (2026-12-25, `4ac`~`4d0` 중심)**: 카메라 접근 32건 중 -1.0 m/s² 이상은 11건(앞차 6, 빨간불 3, 가속 페달 해제 직후 2). 카메라만 원인인 15건은 -0.37~-0.74로 완만.
  - **설정 변경 (2026-12-25, 실주행 확인 전)**: `AutoNaviSpeedCtrlEnd 10→7`(업스트림 기본값). 되돌리기: `10`. `AutoNaviSpeedDecelRate`는 커브·방지턱·램프와 함께 쓰므로 60 유지.
  - **빨간불 정지**: 모델 정지점이 60 m 앞에서 실제보다 13~22 m 멀다가 가까워지며 제동이 끝에서 세짐(`4ce` 827초 -3.2). 설정으로는 해결 불가, 코드 수정 후보 있음.
  - **앞차 정지**: 간격 1단계 0.95초에서 늦게 시작해 따라잡는 제동. 후보 `TFollowGap1 95→120`(모의 최대 제동 중앙값 -1.84→-1.74, 차간 50 km/h에서 +3.5 m), 미적용.
- **k-model 사용 불가**: 계산량이 Scarab의 약 5배라 첫 프레임에서 150 ms 제한을 넘겨 `modeld`가 약 5초마다 재시작(`4c9`~`4cc`, 140회). 업스트림 문제이며 Scarab 유지. CD210 자동 전환 수정안은 작성했으나 미설치.

### `v8.0.2` (2026-12-20 — 4-에이전트 Carbon `high` 420세그먼트 로그 감사 보강 4건 + 실차 MDPS 토크 물리 한계 규명 & 커브 감속 튜닝)
- **코드 보강 4건 (`carrot_serv.py`, `desire_helper.py` — 전수 리플레이 무회귀 검증)**:
  1. **`carrot_serv:ramp_hw_cap` (`[IONIQ5N_V802_RAMP_HW_CAP]`, `carrot_serv.py:1716`)**: `highway` → `controlled_access` (`LC 1/2/3`) 확장으로 `LC 1→2` 램프 분기부 `0.15~0.50초` 속도 점프(`4b6--20`: `20→0`, `4b3--11`: `10→0`, `4b3--13`: `9→0`, `4b2--27`: `742→0` 프레임) 완전 제거(급JC 루프 `47.8~62.7 km/h` 및 비고속화 국도 `10,245`프레임 `0`차이 보존).
  2. **`carrot_serv:turn_floor_fn` (`[IONIQ5N_V802_TURN_FLOOR]`, `carrot_serv.py:918`)**: `get_effective_curve_lower_limit()`가 `_use_vehicle_navi_atc_settings()` 참일 때 `vehicleNaviAtcTurnSpeed`를 참조하도록 `update_auto_turn()`과 일원화.
  3. **`desire:safe_gate_lr` (`[IONIQ5N_V802_SAFE_GATE]`, `desire_helper.py:824,840`)**: `46m/48m` `|steer|>=25°`·도로경계 개방 윈도우를 시프트 없는 원본 `0.0 < _td_can <= 46.0/48.0`에 고정(`32m/35m` 기본 게이트만 `PatchCanDistOffsetM=+10` 유지) → 슬립레인 `000004b2--51` 잔류 래치 `139→0`프레임(`6.95s→0.00s`)·탈출 가속 지연 `85→0`프레임(`4.25s→0.00s`) 100% 해소.
  4. **`desire:turn_hold_yaw` (`[IONIQ5N_V802_TURN_HOLD_STURN]`, `desire_helper.py:250-287`)**: `turn_disable_count` 상승 에지 방향(`_turn_done_sign`) 래치 + 반대 조향 `<= -25°` `0.25s` 지속 감지 후 반대 방향 연속 턴(`_atc_opp`) 또는 동일 방향 2차 정점(`_opp_steer >= +20°` & `_last_td > 0.0`) 진입 시 즉시 락아웃 해제 → `000004b2--58` 연속 S턴 2차 정점 차단 `62→0`프레임(`3.10s→0.00s`) 해소, 전체 24개 고유 턴 세그먼트(`28`턴) 단일 턴 재트리거 **`0/28`** 검증.
  - *(`latcontrol_torque.py` `latAccelOffsetFiltered` 보존은 `pid.i`가 2~3초 내 흡수·`103/103` 해제 유지 및 거치대 수평 교정 시 EWMA 지연 역효과 때문에 보류 확정.)*
- **고속 턴 핸들잡기 경고(`steerSaturated`) 420세그먼트 물리 규명 & 튜닝**:
  - **아이오닉 5 N 실차 MDPS ECU 내부 토크 벽 실측 증명**: 핸즈오프 373세그먼트 실측 결과 `TORQUE_REQUEST` `200→290` 선형(`eps/CAN=0.080`), `300→315` 굴곡 후 **`315→409`(+30% 명령) 구간에서 `MDPS.STEERING_OUT_TORQUE`가 `23.8~24.0`으로 완전 평탄 고정(추가 조향각 `0.0°`)**. 따라서 `CustomSteerMax`를 `409` 초과(`450/500/512`)로 올려도 물리적 조향각 증가는 `0.0°`이며 데드존·I-와인드업·경고 지연만 유발하므로 **`CustomSteerMax=409`, `DeltaUp/Down=4` 유지 확정**.
  - **420세그먼트 고속 `steerSaturated` 7건 원인**: `5/7`건 가속페달(`gasPressed=1`)로 순정 커브 감속 덮어쓰기, `2/7`건 미등록 급커브에 `AutoCurveSpeedFactor=85`로 과속 진입 (`clip_curvature` 제한 `0/15`, MDPS 폴트 `0`, Panda 미스매치 `0`).
  - **근본 물리 해법 적용 (`a_lat = v²/R`)**: **`AutoCurveSpeedFactor: 85 → 100`** (`2.24→1.90 m/s²`), **`VehicleNaviCurveSpeedFactor: 105 → 100`** (`-9.3%` 횡가속도 여유 확보).

### `v8.0.1` (2026-12-20 — 420세그먼트(58루트, 5.63 GB) 3-에이전트 전수 리플레이 검증 보완 + Carbon `MINOR-1`/`INFO-1`/`INFO-2` 해소)
- **전수 로그 백업 및 3-에이전트 병렬 5대 영역 리플레이 (`comma4-logs`, 420/420 `rlog.zst`, `5.63 GB`)**:
  - **중앙 쏠림·직진/저속/고속 (`PASS`)**: `LANE` 최근 직진 `-2.71 cm` (`90~110 km/h` `+0.95 cm`), 저속(`5~25 km/h`) P게인 `1.95×`·스틱션 `5.07×` 복구·위상지연 `-20°`, 고속(`≥80 km/h`) 미세조향 `-38.6%` 감쇠(`0.00 cm` 편향). `CameraYawTrimDeg=-30` + 거치대 기울기(`roll≈+2.28°`)에 의한 `LL -7.82 cm` 좌편향 포착 → **`CameraYawTrimDeg: -30 → -15`** (`PathOffset=0` 유지).
  - **커브 쏠림·차선 유지 (`WARN`→`v8.0` 개선 `PASS`)**: 급커브 안쪽 침범 `LL 6.89%` vs `LANE 1.12%` (`6.2×`), `LAF=3200` 실차 OLS `3.221`과 `99.4%` 일치(오차 `65.9%` 해소), `CustomSteerMax=409` 완만커브 토크포화 경고 `100%` 제거, `LANE` 2차 S-커브 추가 지연 `+0.1 ms` (`0.08 cm`).
  - **ATC (`PASS`)**: 실주행 `33`건(`L 11 / R 22`, 완료율 `69.7%`, 방향반전 `0`), `atc_gap(0.9s)` + BSD + 후측방 15m 정상 차단, `AtcPreLaneChange` 잔류 위험 `0`.
  - **NOO 상한 버그 수정 (`carrot_serv:ramp_hw_cap`, `[IONIQ5N_V801_RAMP_HW_CAP]`)**: `carrot_serv.py:1715-1718`에서 완만한 `path 8` 램프 곡률이 `VehicleNaviAtcHighwaySpeed=80`을 `89.5~151.5 km/h`로 상향 덮어쓰던 업스트림 우선순위 버그(`6/22` 에피소드)를 `min(ramp_fork_speed, highway_speed) if (highway and highway_speed > 0) else ramp_fork_speed` 1줄로 차단 (별도 개인 옵션 추가 없음).
  - **TBT 회전 시점 보정**: 실측 90° 회전 `28`건(`0x4BF` 진입 중앙값 `36.0 m`, 정점 `+17.9 m`) 기준 `PatchCanDistOffsetM: 0 → +10` 반영 (과조기 `0/28`건, 리드 `+1.3 m → +7.6 m`).
- **Carbon `v8.0` 감사 `MINOR-1`/`INFO-1`/`INFO-2` 일괄 해소**:
  - `controlsd.py` (`CONTROLSD_SCURVE_USE_NEW`): post-`clip_curvature` `_scurve_curv` 동기화 가드에서 `lanefull_mode_enabled` 및 `vEgo >= 8.33` 제한을 제거해 `8.33 m/s` 상향 통과 시 1프레임(10 ms) 갭 원천 제거.
  - `apply_patch.py` & `README.md` 주석/문서(`@149..@152`, `23`개 개인 설정, `VehicleNaviAtcHighwaySpeed=80`) 정합 + `--repo /data/openpilot` 일치 시에만 고속부팅 스탬프 삭제 가드 추가.

### `v8.0` (2026-12-19 — 최신 `carrot-wip` `34265956`(+13커밋, AGNOS 20.8) 리베이스 + 중복 패치 제거·순정 설정 대체 + 12/19 119세그 실주행 로그 대조·레인모드 주력 확정)
- **업스트림 `carrot-wip` 최신화 (`562c031..34265956`, 13커밋)**:
  - 주요 업스트림 변경: AGNOS `20.8-carrot-bt1` (C3X/C4 블루투스 + `comma_deps_raylib` 오프라인 휠), 대시캠 KST 구간 미리보기/다운로드(`#638`), 웹/USB HUD 감속 구분·지도 공유(`#642`), `hardwared` `NetworkMetered` 정합(`#650`), `proclogd` 유휴 절전, Casper EV `stockSccLeadInvalid @148`.
  - **`car.capnp` 충돌 해소**: 업스트림 `a9b907f0`이 `@148 stockSccLeadInvalid`를 추가함에 따라 커스텀 4개 필드를 **`@149..@152`**(`vehicleNaviTurnNextLanes @149` ~ `vehicleNaviLinkClass @152`)로 시프트. `launch_chffrplus.sh` 고속 부팅 4개 앵커는 무충돌 통과(AGNOS 20.8 전환 시 `/VERSION` 해시 변경으로 자동 무효화·재빌드).
- **중복 패치 제거 및 업스트림 당근파일럿 설정 대체 (`95 → 93 ops`, `PATCH_EXP 24 → 23개`)**:
  1. **`PatchCanNooForkMaxSpeed` 제거 (`params_keys.h`, `carrot_settings.json`, `carrot_serv.py` `fork_cap`)** → 업스트림 순정 **`VehicleNaviAtcSeparateSettings = 1` + `VehicleNaviAtcHighwaySpeed = 80`** (`VehicleNaviAtcMode=2`, `TurnSpeed=20`, `TurnEnd=3`, `RightLaneChange=2000` 동기화)로 대체 (`patch_params_keys` `obsolete`에 자동 정리 등록).
  2. **`carstate:4b9_curv_timeout` 제거** → 업스트림 `carstate.py` L133/L168이 이미 4B5·CURVE 타임아웃을 모두 `600 s`로 통일한 순수 no-op 삭제.
  - *(나머지 23개 `PATCH_EXP` 및 27파일 패치는 업스트림 미지원 아이오닉 5 N 고유 기능으로 유지 확정.)*
- **12/19 실주행 로그(`000004b3`·`000004b4`·`000004b6`, 119세그먼트 `52.83 km`) 대조 및 `LANE` 주력 확정**:
  - `commIssue=0`, `v7.9.2` 본선 `0x4DC` 오감속 `0`건, 실차 학습 **`liveLAF=3.100, liveFric=0.126`**.
  - 저속 정체(`5~25 km/h`, `1,571s`): `000004b6` `12.0 flips/min` (`str_pp=31.2°`), `000004b3--44/34` `avg_dLA=0.004~0.027`에서 `avg_p=0.027~0.028` 뭉개짐 포착 → `v7.9.3`으로 직격 해소.
  - 커브 이탈(`edge<0.85m`): `60~90 km/h` `LANE 1.2%` vs `LL 14.5%`(**12.1×**), `90~110 km/h` `LANE 1.9%` vs `LL 18.4%`(**9.7×**), 최악 1~6위(`0.32~0.68 m`) 6건 전부 `LL` → **`UseLaneLineSpeed=20, UseLaneLineCurveSpeed=20`**(`LANE` 주력) + **`LAF=3200, KpV=100, Friction=50, SteerRateCost=9, JerkCost=2, PathCost=280`** 확정 적용.

### `v7.9.3` (2026-12-19 — 저속 정체 좌우 핑퐁 & 레인리스 커브 위상지연 해소: 속도 게이트 `tanh`·S-커브)
- **원인 규명 (다일 로그 + `v7.9.2` 수식 정밀 검증)**:
  1. `latcontrol_torque.py` `LATTORQUE_FF_NEW`의 `_pe_gate`가 `low_speed_factor` 없는 순수 `v²·Δκ` (`0.04 m/s²`) 기준으로 `pid_log.error`를 `0.35×`까지 감쇠 → `5~15 km/h` 정체 구간에서 실효 P-게인이 순정 대비 `25.7%~33.2%`로 붕괴되고 `10 km/h` `5°→15°`에서 `+68%` 비선형 데드존 절벽이 생기며 좌우 핑퐁 유발.
  2. `controlsd.py` `smooth_scurve`가 선행 프리뷰(`get_lag_adjusted_curvature`) 없는 레인리스(`LL`) 분기와 저속 `laneless_tau = 0.26 s` 위에 2차 필터를 이중 중첩 → `≤ 11 km/h` 초기 지연 `t_10` 2.3배(`0.03→0.07s`), `1 Hz` 위상지연 `+20°`(`58.5→78.5°`) 및 `LL` 커브 진입 지연 유발.
  3. 12/18 야간 `LAF=3750 / KpV=85 / Friction=20`이 실차 학습값(`live LAF = 2.96`) 대비 과도해 커브 바깥 밀림 유발.
- **수정 (`latcontrol_torque.py` `[IONIQ5N_V793_TANH_FF]`, `controlsd.py` `[IONIQ5N_V793_SCURVE_USE]`)**:
  - `latcontrol_torque.py`: `_pe_gate` P-게인 감쇠를 **중·고속 직선 전용(`12→18 m/s` = `43~65 km/h` 선형 진입, 최대 `-35%`)**으로 제한해 `43 km/h` 이하 저속 P-게인 100% 보존 + `30 km/h` 미만 저속에서 `tanh` 폭(`_s`)과 `_dz_floor`를 속도 비례 축소(`10 km/h` 스틱션 보상 `6.4×` 회복).
  - `controlsd.py`: 2차 S-커브 필터는 **`LANE` 모드 & `vEgo >= 8.33 m/s (30 km/h)`**에서만 적용하고, 레인리스(`LL`) 및 `< 30 km/h` 구간은 업스트림 1차 `smooth_value`를 그대로 사용(`NaN`/`tau` 가드 및 범프리스 동기화 유지).
- **로컬 검증**: 업스트림 `562c031` 원본 대상 `controlsd.py` `4/4` (`LOAD_GLOBAL 204/0`) + `latcontrol_torque.py` `3/3` (`LOAD_GLOBAL 113/0`) 적용·멱등·적대적 검증 PASS. GitHub `main` 푸시 완료(차에서 `[패치 pull]` 적용 대기).

### `v7.9.2` (2026-12-18 — 고속도로 본선 차선변경·원거리 NOO 시 `0x4DC` 램프 조기 감속 억제)
- **원인 (12/18 야간 53분 실주행 `23:08:50` `vT=-1`, `23:12:46` `xD=1939 m`)**:
  - 고속도로 본선(`LinkClass == 1`, `on_ramp == False`)에서 일반 우측 차선변경이나 `1.94 km` 전 NOO 사전 차선변경을 위해 우깜박이를 켤 때, `blinker_matches_exit`가 `in_ramp_zone`과 결합돼 아직 진입하지 않은 중간 진출 램프 `0x4DC` 곡률(`64~83 km/h`)을 조기 무장(`hda_ramp`)하던 현상.
- **수정 (`carstate.py`, `CARSTATE_RAMP_ARM_NEW`, `[IONIQ5N_V792_RAMP_ARM]`, 커밋 `08f57b8`)**:
  - `_is_i5n_mainline`(`CAR.HYUNDAI_IONIQ_5_N` 전용, `link_class == 1`, `_turn_src != 1`, `not noo_exit_armed`) 및 `_blinker_ok` 추가(업스트림 EV4 `on_ramp` 본선 보호와 동일 원칙), `_turn_src = int(getattr(ret, "vehicleNaviTurnSource", 0))`로 `SimpleNamespace` 테스트 픽스처 호환 확보.
  - `noo_exit_armed` (`<= 600 m` NOO 분기), 실제 램프 진입(`on_ramp=True`), JC(`LinkClass=3`), EV4 `0x2A3`(`_turn_src==1`), GV80 `0x4B0`/I5PE, `tbt_matches_exit`, 기능 OFF 시 기존 동작 100% 유지.
  - **Carbon `high` 1차 `CONFIRM` (`0C/0M/0m/3I`)**: `test_genesis_gv80_pe` `5/5`, `test_common_navi_tbt` `24/24`, `test_ev4_navi` `170/170`, `test_vehicle_navi_curve_junction` `116/116`, `test_vehicle_navi_adasis_turn` `217/217` (`532/532`), `controlsd` `75/75`, `test_settings_schema` `63/63`, 적대적 프로브 11/11 PASS, `LOAD_GLOBAL` `1109/0`.

### `v7.9.1` (`a0c6100`, 2026-12-18 — 시내 턴 게이트 조기화 + `PatchCanDistOffsetM` 연동 + 53분 야간 실주행 튜닝)
- **53분 시내/고속 야간 실주행 테스트 (`22:31~23:24 KST`, `15,526`프레임 / `11,684` 인게이지, `608`이벤트, `commIssue=0`)**:
  - **TBT/NOO 실차 검증**: 시내·고속도로 전 구간에서 자동 차선변경 및 분기 진입 정상 작동(`22:37:17`, `22:50:55`, `22:51:25`, `22:52:28` 무개입 NOO, `23:12:44` `1.94 km` NOO 분기, `23:16:52` BSD 대기 좌차선변경, `23:21:46` 우회전 포켓).
  - **조기 `steerSaturated` 경고 원인 해소 (`22:43:18`, `aLA=2.08 m/s²`, `out=-1.0`)**: `CustomSteerDeltaUp=0`이 순정 `2 counts/10 ms` (`409` 도달 `2.05 s`)로 폴백되던 문제 확인 → `safety_hyundai_canfd.h:664–668` (`max_steer=512, max_rate_up=10, max_rt_delta=112/0.25s = 4.48 counts/frame`) 검증 후 **`CustomSteerDeltaUp=4`, `CustomSteerDeltaDown=4`** (`4×25=100 ≤ 112`) 적용 → 램프 횡가속 **`3.39~3.81 m/s²` (`sat=False` @ `3.81`)** 확보.
  - **커브 안쪽 쏠림 교정 (`22:55 KST`)**: `DeltaUp=4` 이후 `LAF=3200~3450` + `SR=94`가 실제 `409` 토크(`3.81 m/s²`) 대비 과조향하던 현상 → **`LateralTorqueAccelFactor=3750`**, **`SteerRatioRate=98`**, **`LateralTorqueKpV=85`**, **`LatMpcSteeringRateCost=15`** 적용 후 `22:55~23:14` 고속/램프 `dLA ≈ aLA` 무개입 안정화.
- **시내 늦은 턴 진입 수정 (`desire_helper.py`, `[IONIQ5N_V791_DH_PARAMS]`, `[IONIQ5N_V791_SAFE_GATE]`)**:
  - 기존 `26.0 m` 게이트가 ADASIS 교차로 중심 노드(`30~40 m`) 대비 늦게 열려 직진 후 뒤늦게 꺾던 문제 해결:
    - 우회전 게이트: **`max(32.0, v*1.8)`** (비전 플레어 상한 `46.0 m`)
    - 좌회전 게이트: **`max(35.0, v*1.8)`** (비전 플레어 상한 `48.0 m`)
    - `PatchCanDistOffsetM` 실시간 연동 (`±20.0 m` 클램프, 양수=조기 개시)
    - 원거리 새 턴 점프 시(`_td_eff > 48.0` & `|steer| < 45°`) 잔류 `turn_direction` 초기화.
  - `LOAD_GLOBAL` `596/0`.

### `v7.9` (2026-12-18 — 최신 `carrot-wip` `562c031` 리베이스(+17커밋) + vNavi TBT/NOO/ATC `rlog` 원인 조사 + 과속방지턱 튜닝)
- **업스트림 `carrot-wip` 최신화 (`d5727364..562c031`, 17커밋)**:
  - 주요 업스트림 변경: Jetson Parallax / Personal v3.5(옵트인, 외장 장치 전용), `3796df6` (`hyundai_kick.py` 비차단 Kick 락 획득 개선), `72eebd8` (수동 우깜박이 도로 가장자리 2.5 m 여유), `ModelVSignalDecel` (커브 적색신호 모델 감속 보조), Casper EV SCC11.
  - **중복/제거 대상 개인 패치**: **`0`건** (아이오닉 5 N 순정 CAN vNavi/TBT/NOO/ATC 기능과 중복 없음).
  - **충돌 1건 수정 (`controlsd.py`)**: 업스트림이 `if not CC.latActive:`와 `elif self.is_vw_meb:` 사이에 `elif parallax is not None and parallax.parallaxMode == 2:` 2줄을 추가함에 따라 `CONTROLSD_SCURVE_FN_OLD/NEW` 앵커 및 범프리스 `_scurve_curv` 리셋을 정합(`[IONIQ5N_V79_SCURVE_FN]`). `car.capnp` (`CarControl.Actuators @12`), `params_keys.h`, `hyundai_kick.py`, `carrot_settings.json`은 무충돌.
- **12/18 `vNavi TBT / NOO / AutoTurnChange` `rlog` 정밀 진단 (`000004ad` 80세그 + `000004ae` 20세그)**:
  - **파이프라인 정상 작동 확인**: `carState.vehicleNaviTurnInfo (vSrc=2)` → `carrotMan.xTurnInfo`/`atcType`/`hda_atc` 감속 → `CAN-FD Kick (0x165/0x16A)` → `modelV2.meta.desire` 전 구간 실차 확인 (`000004ae--6` 우회전 `0x165/0x16A` `1,126`건 송출 → `des=turnRight` `-117.7°`; `000004ad--48` 좌회전 `2,920`건 송출).
  - **체감 미작동 3대 원인**: (A) `17:46` 이전 `VehicleNaviAtcSeparateSettings=True` + `VehicleNaviAtcRightLaneChange=0` 차단(`17:46` 복구 완료), (B) `17:59` 이후 100세그먼트 중 고속도로(`LinkClass=1/2`) `0`건(전부 시내/일반도로), (C) 시내 개별 턴에서 이미 끝차선/실선(`000004ae--5` `r_gap=0.49~1.40 m`, `000004ad--40` `lt=11/11`)이거나 `350 m` 개시 거리 밖(`000004ae--15` `xD=944~373 m`).
- **과속방지턱 통과 후 재가속 튜닝**: `AutoNaviSpeedBumpEndDistance: 200 → 600` (`6 m` 조기 해제, `VEHICLE_BUMP_DROPOUT_HOLD_SEC=1.8s` 꼬리 단축), `AutoNaviSpeedBumpTime: 2 → 1` (`1 s`). *(Carbon 감사는 사용자 요청에 따라 보류)*

### `v7.8.1` (2026-12-18 — Carbon `high` 감사 `v7.7+v7.8` 지적 수정 + `v7.8` 클러스터 레이더 거리 필터 통합 + Carbon `high` `CONFIRM`)
- **`v7.8` 클러스터 레이더 최대 표시 거리 필터 (`hyundaicanfd.py`, `params_keys.h`, `carrot_settings.json` `PATCH_EXP` 24항목)**:
  - **`PatchCanClusterRadarMaxDist`** (`40..150 m`, 기본 `60 m`, 단위 `5 m`): 원거리 차량이 클러스터에 과도하게 표시되는 어지러움을 방지하기 위해 `_apply_ccnc_radar_objects`에 하위호환 `max_dist=120.0` 인자를 추가하고 `ADRV_0x1ea` / `CCNC_0x162` 양쪽 호출부에 배선 (`LF`/`RF` `[40, 120]`, `FF_ALT` `[40, 150]`, `mode <= 0` 순정 100% 패스스루). `test_ccnc_cluster.py` **`248/248` PASS**, `test_settings_schema.py` **`61/61` PASS**.
- **`v7.8.1` `controlsd.py` / `latcontrol_torque.py` 안전 보강 (Carbon `high` 1차 `REJECT` → 2차 `CONFIRM`, `0 Critical / 0 Major / 0 Minor`)**:
  - **`[MAJOR-1]`**: `Controls` 미초기화(`SimpleNamespace` 테스트 픽스처) `AttributeError` 제거 — `self._scurve_*` 전 항목 `getattr` 가드 및 `self.params` `try/except` 적용 (`test_lateral_startup_control.py` `14/14`, `test_live_lateral_geometry.py` `7/7`, `test_controlsd_publish.py` `54/54` PASS).
  - **`[MAJOR-2]`**: `smooth_scurve` 비유한 `tau`/`target` 영구 `NaN` 래치 및 `tau=+inf` 추종 정지 차단(`math.isfinite(tau) and float(tau) < 10.0`, `_ll_tau` `NaN` 폴백 `0.10`), 반암시적 오일러 안정성 클램프 강화(`omega * DT_CTRL <= 0.5`), 빈 `lat_plan.curvatures` 리셋, 후단 `clip_curvature` 방향성 안티-와인드업 동기화(`100 km/h` 포화 해제 **`0 ms` 지연**, 기존 `90 ms` 제거).
  - **`[MINOR-1/2]` & `[INFO-2]`**: `controlsd.py`·`latcontrol_torque.py` 디스크 미존재 키 조회 시 `params.get()` + `get_default_value()` 폴백(`1` / `25`), `lateral_accel_deadzone` `NaN`/`±inf` 가드(`0.03` 폴백), `apply_patch.py` 출력 라벨 `(23)+HS_SR` / `(24)` 현행화.
- **실차 세션 주요 튜닝값 (`192.168.1.208`)**:
  - 과속카메라 조기 감속: `AutoNaviSpeedCtrlEnd = 10` (`6→10s`), `AutoNaviSpeedDecelRate = 60` (`70→60`).
  - 순정 내비 TBT/NOO 복구: `VehicleNaviAtcSeparateSettings = 0` (`True→False`, 기존 `AutoTurnControlRightLaneChange=2000` 사용), `VehicleNaviAtcRightLaneChange = 2000` (백업 동기화).

### `v7.7` (2026-12-18 — 2차 임계감쇠 S-커브 곡률 필터 & `tanh` 비선형 마찰/직선 미세조향 제거 + `PATCH_EXP` 23항목 통합, 실주행 검증 대기)
- **실주행 로그 분석(`103 segs / 35.79 km`, `000004a8`~`000004aa`, `commIssue=0`) 및 실시간 튜닝**:
  - 커브 차선 침범 원인이 **안쪽 파고듦(인코스 컷팅)**임을 확인 (`7d11ad6912--15` `L=-0.43 m`, `--16` `R=+0.42 m`). 실시간 1~4차 조정으로 `LateralTorqueCustom=1` (`LAF=3050, Friction=20, KpV=85`), `LatMpcSteeringRateCost=18`, `LatMpcJerkCost=3`, `LatMpcPathCost=240`, `LatSmoothSec=16`, `UseLaneLineCurveSpeed=35`, `SteerRatioHighSpeedRate=100`, `AutoCurveSpeedFactor=90`, `VehicleNaviCurveSpeedFactor=105` 적용.
- **2대 비선형 곡선 조향 패치 (`controlsd.py`, `latcontrol_torque.py`, `params_keys.h`, `carrot_settings.json` `PATCH_EXP` 23항목)**:
  1. **`PatchCanSmoothSteerCurve` (`0..2`, 기본 `1`, 0.5초 내 실시간 반영)**: 1차 선형 곡률 필터를 시작·끝 기울기가 0인 **2차 임계감쇠(`ζ=1.0`, 오버슈트 `0.00%`) S-커브 필터**로 대체(`0`: OFF, `1`: 표준 `ω=2.0/τ`, `2`: 강함 `ω=1.5/τ`). 비활성/모드전환(`LANE↔LL`)/토글 시 `curv`/`rate` 즉시 리셋, 후단 `clip_curvature` 안전 제한 100% 보존.
  2. **`PatchCanTanhFrictionScale` (`0..100`, 기본 `25` = `0.25 m/s²`, 0.1초 내 실시간 반영)**: 0점 부근 직선 마찰 램프를 **`C∞ tanh` S-커브 × 소프트 데드존**(`e²/(e²+dz²)`)으로 대체하고, 직선 극소 오차(`|e| < 0.04 m/s²`)에서 `pid_log.error`를 부드럽게 감쇠(`0.35 + 0.65·e²/(e²+0.04²)`)해 직선 미세조향·0점 스냅 제거.
- **검증 상태**: `LOAD_GLOBAL` 미해결 `0`건(`controlsd.py`, `latcontrol_torque.py`), S-커브 시뮬레이션(오버슈트 `0.00`, 단조 증가 `True`), `params_pyx.so` 재빌드 및 `v7.6` 고속부팅 스탬프 갱신, `:7000/api/settings` `PATCH_EXP=23항목`, `81.4 km/h` `enabled=True alert=` 실기동 확인. *(사용자 요청에 따라 Gemini 4 Carbon 정식 감사는 저녁 주행 종료 후 요청 시 실행 예정)*

### `v7.6` (`ef3bae7`, 2026-12-18 — 해시 검증형 고속 부팅 최적화 `49초 → 18초` 실측 + Carbon `high` 델타 1차 `CONFIRM`)
- **원인 프로파일링 (`192.168.0.150` 실측)**: `carrot-wip` 총 부팅 `49초` 중 Python 데몬 기동은 `6초`에 불과하고, `launch_chffrplus.sh`의 17회 직렬 `python3 -c` 휠 검사(`~7~9초`)와 `prebuilt` 미존재로 인한 매 부팅 SCons 2,705노드 재검사 + `params_check.py` 2회 중복 실행(`24초`)이 전체의 67%(`33초`)를 점유.
- **3단계 해시 검증형 고속 부팅 (`launch_chffrplus.sh`, `dispatcher.py`, `apply_patch.py` — `PATCHED_REL_FILES` 26파일 정식 관리)**:
  1. **`pydeps` 휠 스탬프 (`$PYDEPS/.ioniq5n_pydeps_stamp`)**: `/VERSION` + `python3 -V` + `launch_chffrplus.sh` 해시 + `third_party/wheels/` 목록 일치 및 `$PYDEPS` 비어있지 않을 때 17회 직렬 검사 스킵 (`9초 → 2초`).
  2. **SCons 빌드 스탬프 (`$SCONS_CACHE/.ioniq5n_fastboot_build_stamp`, `/data/openpilot/prebuilt` 미생성 → `is_prebuilt() == False` 100% 보존)**: `/VERSION` + `git HEAD` + `SConstruct` + `params_keys.h` + `params_pyx.so` + `.capnp` 4종 + `hyundai_canfd*.dbc` + `apply_patch.py` + 수정된 C/C++/Cython/capnp/DBC 파일 해시(`~196 ms`) 일치 & 5개 네이티브 바이너리 존재 시 SCons 및 중복 `params_check.py` 스킵 (`24초 → 2초`).
  3. **3중 자동 무효화 (`[git pull]` 100% 안전)**: (a) 해시 불일치 시 자동 재빌드, (b) `dispatcher.py` `[git pull]` 성공 시 즉시 스탬프 삭제, (c) `apply_patch.py` 변경 적용/`--revert` 및 `Rebuild All` (`rm -rf $SCONS_CACHE`) 시 자동 삭제.
- **실차 재부팅 실측 검증 (`192.168.0.150`, `01:35:44 → 01:36:02`)**:
  - **전원 인가 → `ui.ui` / `carrot_man` / `jetlink` 기동 완료: `49초 → 18초` (`-31초`, 63% 단축, 2.7배 가속)** (`launch_chffrplus.sh` → `manager.py`: `36초 → 6초`).
  - `GET :7000/api/settings` `ok=True`, `PATCH_EXP=21항목`, `prebuilt_exists=False` 확인.
  - **Gemini 4 Carbon (`high`) 델타 감사 `CONFIRM` (Critical `0` / Major `0`)**.

### `v7.5` (2026-12-18 — `carrot-rust-dev` → 최신 `carrot-wip` `d5727364` 복귀·재빌드 + 356세그먼트 `245.11 km` CAN 비트 전수 실사용 감사 + `0x4C1` 데드코드 제거 + Carbon `high` 패치 전용 1차 `CONFIRM`)
- **브랜치 복귀 및 최신 업스트림 `carrot-wip` (`960874fd..d5727364`, 16커밋) 리베이스**:
  - `rust-v1.2` 41개 파일 클린 리버트 및 `/data/openpilot/rust` 제거 후 순정 `origin/carrot-wip` **`d5727364`** 체크아웃.
  - `car.capnp` 커스텀 필드 4개를 업스트림 Casper EV (`@142..@147`, `stockSccLeadFrozen`) 뒤 **`@148..@151`**(`vehicleNaviTurnNextLanes`, `vehicleNaviSegmentSpeedLimit`, `tbtLeftRearBlocked`, `vehicleNaviLinkClass`)로 재배치.
  - `carstate.py`에서 업스트림 GV80 PE `0x4DC` (`LEGACY_NAVI_RAMP_4DC_MSG`, `pt_overlay`)와 충돌 없이 공존하도록 앵커 정합(`test_genesis_gv80_pe.py` 5/5 PASS).
  - `desire_helper.py`를 업스트림 `61cd4b89`/`44540dd5`(`atc_inputs_clear`/`atc_dashed_clear`, `ATC_SOLID_HOLD_S` 제거)에 맞춰 `DH_DASHED_CLEAR` 및 `DH_SEAL_BYPASS` 갱신, **`PatchCanLowSpeedManualTurn`** (`BOOL`, 기본 `1`) 파라미터 신규 추가 및 `[T4b]` 실배선.
  - 21개 개인 패치 설정 전부를 **`"패치(실험)"` (`PATCH_EXP`)** 전용 탭에 격리(`SteerRatioHighSpeedRate`를 `STEER_FEEL`에서 제거·통합, 21개 `descr` 한국어 문체 `test_settings_schema.py` 61/61 정합).
- **12/15~12/17 356세그먼트(`245.11 km`) 원시 CAN·기능 실사용 전수 감사 결과**:
  - **완전 제거(데드코드)**: **`0x4C1` (`NEW_MSG_4C1`)** — CAN 1,308프레임(유효 654) 수신되나 소비자 0건 → DBC 및 `carstate.py`에서 완전 삭제. *(참고: `0x2A3` EV4/PV5 TBT는 12프레임/6비영 미사용, `0x4B0`/`0x4B7`은 0프레임)*
  - **OFF 확정 (`0`)**: **`PatchCanNonHighwayCurve = 0`** (`LC5` `<=55 km/h` 급커브 0건 / 245.11 km).
  - **ON 확정 (`1`)**:
    - ADASIS v2 코어(`0x4BF` 21,674 / `0x4B9` 6,629 [50% all-FF 패딩] / `0x4B4` 392,024 / `0x4A3` 211,938 [`LC1=699k, LC2=27k, LC3=31k, LC5=277k`] / `0x4BA` 71,456 / `extNav=0`, `vNaviAvail=392k`, `seg_spd_lim=722k`, `turn_next_lanes=663k`) → `PatchCanAtcEnable=1`, `PatchCanLeftAtcAutoLc=1`, `PatchCanHighwayNooEnable=1`, `PatchCanArterialForkAngle=28`.
    - `0x4DC` 고속 램프 곡률(12,424프레임 / 실곡률 6,212건, 본선 직진 오작동 0건) → `PatchCanRamp4dcEnable=1`.
    - 클러스터 점선(`0x362` 418,305건, 백색 점선 `10`=1.395M · 실선 `11`=1.100M · 황색 `21/24`=325k · **청색 버스차선 `30`=18,663건**) & 레이더 보강/후방 15 m(`0x162`/`0x1EA` 각 842k, `tbtLeftRearBlocked=714k`, `tbtRightRearBlocked=166k`) → `PatchCanClusterDashedLine=1`, `PatchCanClusterRadarObjects=1`, `PatchCanSideSafeGapSec=9`, `PatchCanCleanMiciHud=1`.
    - 저속 `<30 km/h >=50°` 수동 급회전 27,107프레임 → `PatchCanLowSpeedManualTurn=1`; 고속 `>=80 km/h` 575,275프레임(27.4%, vmax 167 km/h) → `SteerRatioHighSpeedRate` 유지; 고속 저속앞차 추월 후보 66,874프레임 → `PatchCanAutoOvertakeEnable=1`, `PatchCanAutoOvertakeReturn=1`.
- **빌드 & 검증**: `launch_chffrplus.sh`와 동일하게 `/data/openpilot/pydeps` 오프라인 휠(`libjpeg`, `eigen`, `acados`, `catch2`, `opencv-python-headless`, `shapely` 등) 부트스트랩 → `ensure_params_build.sh` + `system/manager/build.py` + `params_check.py` 완료(`V75_BUILD_OK`), 통합 검증 `59/59 PASS` + **Gemini 4 Carbon (`high`) 패치 코드 전용 1차 `CONFIRM` (`0 Critical / 0 Major / 1 Minor / 3 Info`)**.

### `rust-v1.2` (2026-12-17 — 21개 개인 설정 전부 `패치(실험)` 전용 탭 통합 + 클린 `mici` HUD·자동추월·고속 SR 등 전항목 Rust 실배선 + Carbon `high` 1차 `CONFIRM`)
- **전용 개인 설정 탭 `"패치(실험)"` (`PATCH_EXP`) 단일 통합**:
  - `openpilot/common/params_keys.h`에 21개 영구 파라미터 등록 및 `openpilot/selfdrive/carrot_settings.json`의 전용 탭 `"패치(실험)"` 4개 소그룹(`순정 CAN 보강`, `고속도로 NOO·램프`, `고속도로 자동 추월`, `커브·조향·화면 튜닝`)에 **21개 전항목 통합** (순정 탭 누수 0건, 중복 0건, `:7000/api/settings` 실응답 `ok=True`, 21항목 확인).
- **미이식 개인 패치 기능 전체 Rust 실배선 (데드 설정 0건, `0 unsafe`)**:
  1. **클린 Comma 4 `mici` HUD (`PatchCanCleanMiciHud`) + 청색 버스차선 (`ui-application`)**: `speed_bg.png` 물결 무늬 제거, 하단 좌측 정돈 속도 카드(`186×122`) + `"레인모드"/"레인리스"` 필 + 우측 상단 `[L / R]` 차선 종류 배지 + 우측 수직 타깃/커브 속도 필 + 경량 `CPU°C / SR` + 비중첩 인디케이터 배너, 버스전용차로(`code >= 30`) 하늘색 렌더링.
  2. **5중 안전게이트 고속도로 자동 추월 (`PatchCanAutoOvertakeEnable/Return/MinSpeed/SpeedDiff/BlockDist`, `blink`)**: 고속도로 본선 저속 앞차(4초 지속) 추월 + 5중 게이트 + 분기 2 km 하드 금지 + 1.5초 예고 + 추월 완료 6초 후 우측 안전 복귀, `tbt_lane_request` 정식 연동.
  3. **좌측 TBT 토글 & 속도비례 측전방 안전간격 (`PatchCanLeftAtcAutoLc`, `PatchCanSideSafeGapSec`, `blink`)**: 좌측 TBT 개별 ON/OFF 및 `max(12 m, v_ego * gap_sec)` + 3초 예측 간격 적용.
  4. **저속(`<30 km/h`) 수동 급회전 `[T4b]` (`PatchCanLowSpeedManualTurn`, `desire` + `drivingd`)**: `>=50°` 수동 깜박이 턴 세션 래치(TBT 자동 차선변경 격리, 토글 OFF/해제/`>=40 km/h` 시 깔끔 해제).
  5. **고속 SR 배율 (`SteerRatioHighSpeedRate`, `controlsd`)**: `40~150 km/h` 선형 SR 배율(`100` 기본/무변화, 미설정/범위 외 안전 폴백 `100.0`).
  6. **클러스터 점선·안전 레이더 보강 & 국도 급커브 (`PatchCanClusterDashedLine`, `PatchCanClusterRadarObjects`, `PatchCanNonHighwayCurve`, `PatchCanNooArmDist`, `card`)**: `PatchCanClusterRadarObjects`는 `side_radar` 안전 모드 `1`만 사용(고정 테스트 차량 모드 `2` 진입 원천 차단), `LC==5 && speed <= 55 km/h` 국도 급커브 게이트.
- **검증 결과**: 10개 크레이트 단위 테스트 **`474/474` PASS** (경고 0건), `device_build.sh` 71개 크레이트 릴리즈 빌드 및 자동 기동 완료, **Gemini 4 Carbon (`high`) 1차 감사 `CONFIRM` (0 Critical / 0 Major / 0 Minor)**.

### `rust-v1.0 → rust-v1.1` (2026-12-16 — `bin9208/carrot-rust-dev` `234468f2` 전환 + 아이오닉 5 N 핵심 기능 전체 Rust 이식 + Carbon `high` 2차 `CONFIRM`)
- **아키텍처 전환 (`carrot-wip` Python → `bin9208/carrot-rust-dev` Rust 1.94)**:
  - 기존 Python `v7.4` 패치 클린 롤백 및 `/data/params/d` 전체 백업(`/data/params_backup_20261216_v74.tar.gz`, 321파일 CRC 검증) 후 `bin9208/carrot-rust-dev` (`234468f2`) 전환 및 542개 크레이트 기기 내 오프라인 빌드 완료.
  - 업스트림 Rust 내장 기능(`TurnPulse`, `60°/80°` `turn_done`, 코너 Apex-Unwind `45°/80%`, `hold_gas_floor_to_turn`, `AutoCurveSpeedTurnLowerLimit`, 1회=1차로 LC, 0.5초 분기 취소 홀드)은 그대로 활용하고, 아이오닉 5 N 고유 핵심 5대 기능군을 안전 Rust(`0 unsafe`)로 이식(`apply_rust_patch.py`, 34파일 96 ops):
    1. **DBC + `car.capnp` + `crates/card`**: `NEW_MSG_4DC` (`BO_ 1244`, `radarcan-dbc` 자동 동기화 포함), `CarState @133..@138`, `ccnc_display.rs` `HYUNDAI_IONIQ_5_N` 점선/HDP 아이콘, `0x4B9` 전 차종 all-FF 패딩 무시 + `0x4B4` `600 s` 희소 경로 생존 + FOW/제한속도, `0x4BF` 멀티프레임 `all_values` 배치 전수 소비 + 시내 90° 턴(`1/2`, `-35 m` 유지, 회전교차로 `FOW==4` 제외) + 고속/간선 NOO 분기(`3/4`), `0x4DC` 램프 곡률 `noo_exit_armed` 승격(깜박이 소등 후에도 유지), `set_navi_motorway(link_class == 1)`, 대칭 좌/우 `tbt_left_rear_blocked` & `kick.rs` TBT 허가.
    2. **`crates/carrot-man`**: 외부 내비/Waze/Mapbox 미연결 시 순정 CAN `vehicleNaviTurn*` 주입, 고속도로 `2,000 m`(램프 `1,000 m`) 조기 분기 LC & NOO 진입 속도 제한(`PatchCanNooForkMaxSpeed=90`, 운전자 분기 취소 시 해제), 외측 차로 확인 기반 `85~110 m` 조기 턴 깜박이(`115 m` 브레이킹 히스테리시스 + `>50 m` 점선 포켓 `0.30 s` 디바운스 연속 언래치 + `modelV2` 인접차로 비어있음 검증), `&openpilot_params::Params` 기반 설정 읽기.
    3. **`crates/blink` + `crates/drivingd` + `crates/desire`**: 대칭 좌/우 5-Gate TBT 자동 차선변경(광폭 차선 `outer_prob > 0.25 || edge_gap >= 3.2 m`, `blindspot` 이중 방어, `<10 km/h` 정차 배너 억제, `LinkClass 1/2` 고속/램프 거리 자동 연동, `LowSpeedOwnership` 좌/우 비트 격리), `tbt_lane_side` (`1/2`) 전파 및 `DesireHelper` `tbt_lane_input → Maneuver::LaneChange` 클램프(수동 턴 오분류 원천 차단).
    4. **`crates/ui-core` + `crates/ui-application`**: `"TBT 차선"` 및 동적 `"좌측/우측 BSD 감지"` 양쪽 크레이트 동시 적용 + Comma 4 `mici` HUD `(x+96, y+66, 254, 15)` 인디케이터 배너 호출 + `mici` 레인모드(시안-블루) vs 레인리스(네온-그린) 주행 경로 그라데이션 & `"레인모드"/"레인리스"` 배지.
- **실차 파라미터 정합 (`192.168.45.30`)**: `AutoCurveSpeedTurnLowerLimit=17` 활성화 + 기존 튜닝값(`CustomSteerMax=384`, `LateralTorqueCustom=0`, `LatSmoothSec=13`, `SteerActuatorDelay=0`, `LatMpcJerkCost=4`, `LatMpcAccelCost=120`, `UseLaneLineSpeed=30`, `UseLaneLineCurveSpeed=45`, `SignalAssistMode=1`, `StopDistanceCarrot=400`, `AutoTurnControlSpeedTurn=17`, `AutoTurnControlTurnEnd=4`, `LeadAccelResponse=2`, `LaneChangeDelay=4`, `AutoNaviSpeedDecelRate=80`, `PatchCanNooForkMaxSpeed=90` 등) 100% 보존.
- **단위 테스트 & 최종 감사**: 7개 크레이트 **`372/372` PASS (`RC=0`)** + 6개 Major 커버 신규 테스트 통과, Gemini 4 Carbon (`high`) 1차 `REJECT`(6 Major / 5 Minor) → `v1.1` 전항목 수정·재빌드 후 2차 **`CONFIRM` (0 Critical / 0 Major / 0 Minor)**.

### `v7.4` (`4880012`, 2026-12-13 — 순정 `carrot-wip` `960874fd` 리베이스(Tesla `#620` 원복) + 12/11 189세그먼트 `117.61 km` 고속도로 차선변경 데드락·회전 진입 개선 + Carbon `high` 1차 `CONFIRM`)
- **타 차종 원복 & 최신 당근파일럿(`dfcb8ec0..960874fd`, 8커밋) 반영**:
  - 로컬 리버트 커밋 `693fb448`으로 인해 12/13 `[git pull]`이 3회 fast-forward 실패(`git reset --hard HEAD`만 실행돼 패치 소실)했던 원인을 해소하기 위해 순정 `origin/carrot-wip` **`960874fd`**로 클린 리셋(Tesla Gen2 `#620` 9개 파일 완전 원복).
  - 업스트림 PR #622 (`0bf62edd`, `AtcPreLaneChange`/`VehicleNaviAtcPreLaneChange` 제거), `fc3d9d14` (실행 중 ATC 차선변경 반대조향 취소), `a5350e34`/`4f5d82ff` (경로 커브 기하 및 페달 해제 후 감속 개선), `9f212fae` (Carnival `0x417` 레버 지원) 반영 및 `desire_helper.py` 4개 앵커 재정합.
- **12/11 야간 실주행 로그(`00000495`~`00000497`, 189세그먼트 `117.61 km`, `commIssue=0`) 3대 핵심 수정**:
  - **`[L1]` 고속도로 `2,000 m` 차선변경 데드락 해소 (`carstate.py`)**: `495--21`(25초), `497--34`(43초)에서 고속도로 `0x4A3 LinkClass=1` 수신에도 `carState.naviMotorway`가 코드베이스 어디에서도 `True`로 설정되지 않아 `signal_road_policy.confirmed_highway()`가 `False`를 반환 → `blink_source.py`가 TBT 깜박이 거리를 `350 m`로 클램프하면서 `DesireHelper`(`2,000 m` `preLaneChange`)와 상호 데드락("우측 차선이 안전한지 확인하세요" 43초 고착)을 일으키던 치명적 원인 규명 → `CARSTATE_TURN_OUT_NEW`에 `ret.naviMotorway = bool(_hda_ext and _lc_ext == 1)` 추가.
  - **`[T2-v7.4]` 대형 교차로 회전 진입 보강 & `<=50 m` 포켓 언래치 차단 (`desire_helper.py`, `carrot_serv.py`)**:
    - `497--126` `+20.2s`(`td=45 m`, 교차로 입구 점선 `L=10`)에서 `turn left → atc left`로 역전환되던 문제를 막기 위해 `carrot_serv.py` 포켓 점선 언래치를 `xDistToTurn > 50.0 m`로 제한.
    - `497--124`(`td=40 m, re1=3.0→6.6`), `497--126`(`td=41 m, re0=-6.8→-12.4`) 대형 교차로에서 `34 m` 상한 때문에 진입이 늦던 문제를 해소하기 위해 비전 코너 개방 상한을 `34 m → 44 m`(엄격 기하 임계 + `<=44 m` 동방향 `|조향| >= 25°` 진입 트리거)로 보완(`EP#17` 40 m 직선 노이즈 차단 유지).
  - **`[T4b-v7.4]` 저속(`<30 km/h`) 수동 급회전 즉시 전환 (`desire_helper.py`)**: `497--124` `+7.4..8.5s`에서 `14~16 km/h` 수동 우깜박이(`lv=2`)로 `-119°~-146°` 우회전할 때 `below_lane_change_speed`로 `laneChangeStarting`에 못 들어가 역방향(`+30°~+48°`) 조향 저항이 발생하던 문제 해소 → `_manual_driver_enabled` + `v < 30 km/h` + 동방향 `|조향| >= 45°` 시 `off`/`preLaneChange`/`laneChangeStarting` 전 상태에서 세션 래치 `turn` 전환.

### `v7.2 → v7.3` (`28ef06e`, 2026-12-11 — `carrot-wip` `dfcb8ec0` 반영 + Tesla Gen2 `#620` 제거 + 83세그먼트 좌/우회전 5대 개선 + Carbon `high` 감사 최종 `CONFIRM`)
- **업스트림 최신 커밋(`083ac63f..dfcb8ec0`, 10커밋) 반영 & 타 차종 변경 제거 (`693fb448`)**:
  - **제거(클린 리버트)**: **Tesla Gen2 `#620` (`9518ffdc`, 9개 파일 `-391/+23`, `test_gen2.py` 삭제)** — 로컬 커밋 `693fb448`으로 타 차종 코드·DBC·세이프티·테스트 완전 제거. *(업스트림 Bosch MRRevo14F `#618` `d76101f7`은 구형 비-CAN-FD 현대/기아 6개 차종 전용으로 CAN-FD 아이오닉 5 N에서는 `self.bosch = None` 런타임 미실행 no-op.)*
  - **반영 유지**: `1aebc9dc` (`log.capnp` `atcLaneChange @38` + ATC 시작 차선변경 전용 음성 안내 — `DH_TBT_ADMIT_NEW`에서 `self.tbt_lane_input = True` 연동), `94c18aa7` (`selfdrived` CPU 코어 6 복원 — 기동 초기 `commIssueAvgFreq` 23건 해소), `6da07a15`/`b03fa205` (단속카메라·방지턱 설정 감속 곡선), `3efb002e` (현대 `card`/`carcontroller`/`hyundai_kick` 페이즈 타이밍), `dfcb8ec0` (경로 턴 5초 선행 프리뷰).
- **12/9~12/11 실주행 로그(`00000491`~`00000494`, 83세그먼트 `20.97 km`, 인게이지 회전 37개 에피소드) 5대 좌/우회전 개선**:
  - **`[T1]` 연석 점선 회전 차단 해소 (`desire_helper.py`)**: `_confirmed_outer_lane`에 실제 주행 가능 외측 차로 검증(`side.lane_available or abs(roadEdges[idx].y[0]) >= 3.3`) 추가 — `EP#15`/`EP#18` 연석(`+1.9~2.4 m`) 옆 점선(`RL=10`)에서 `turnRight`가 차단되던 문제 해소(실제 2차로 오회전 차단 보존).
  - **`[T2]` 코너 조기 쏠림 & 6.5초 모델 회전 망각 해소 (`desire_helper.py`)**: 비전 코너 개방 게이트를 `td <= 34 m` & (`re1_8 - re1_0 >= 2.0`, 우 `>= 5.5 m` / 좌 `<= -7.0 m`, 폴백 `max(26 m, 1.5 s)`)로 엄격화(`EP#02/11/17` 39~41 m 조기 꺾임 제거) + `TurnPulse`를 직진 대기 중(`|steer| < 20°`, `yaw < 15°`)에만 `3.5 s` 주기 `0.15 s`(3프레임) + 정차(`>= 2.0 s`) 후 출발 즉시 리프레시로 정밀화(`EP#17/25` 6.5초 모델 펴짐 해소).
  - **`[T3]` 광폭 좌회전·회전교차로 탈출 해제 (`desire_helper.py`)**: `peak >= 55°`, `yaw >= 38°`, `|steer| <= 25°`, `yr10 < 4°/s` `0.45 s` 유지 시 `turn_done` 해제 추가(`EP#01/14/21/26/27` 탈출 후 3~10초 잔류 해소).
  - **`[T4a]` 코너 탈출 가속 응답성 & 연속 턴 격리 (`carrot_serv.py`, `MINOR-2` 반영)**: Apex-Unwind `peak >= 55°`, `<= 85%`, `yr15 < 0.80*yr5` 완화 + `turn_done` 완료 직후(`desire == none`, `|steer| <= 35°`) 잔여 `hda_atc`/`atc`/`vturn` 즉시 해제(`_unwind_turn_type` 일치 + `td <= min(45, last + 15)` 가드, 동일 방향 연속 턴 리셋 `+15 m`, `atc2` 보존).
  - **`[T4b]` 수동 깜박이 90° 급회전 세션 래치 전환 (`desire_helper.py`, `MAJOR-1` 반영)**: 수동 깜박이(`_manual_driver_enabled`, TBT 자동 차선변경 제외) `laneChangeStarting` 중 `30 km/h` 미만·`50°` 이상 조향 시 `_manual_turn_promo_dir`를 세션 래치해 `turn`으로 전환·유지(깜박이 해제/디스인게이지/`turn_done`/`>= 40 km/h` 시 무조건 초기화, `EP#34` 해소).
- **`MAJOR-2` 실기기 `/data/params/d` 드리프트 5건 복구 (`192.168.45.249`)**:
  - `AtcPreLaneChange: 1 → 0`, `VehicleNaviAtcPreLaneChange: 1 → 0`, `VehicleNaviAtcSeparateSettings: 1 → 0`, `LongitudinalPersonality: 0 → 1`, `AutoNaviSpeedDecelRate: 110 → 80` (`VehicleNaviRouteDrive=1`, `AutoTurnControlSpeedTurn=20` 유지).

### `v7.0 → v7.1` (`9d31cb1`, 2026-12-09 — `carrot-wip` `f8c42651` 리베이스 + 업스트림 흡수 커스텀 기능 대거 제거 + 12/9 54세그먼트 로그 점검 + Carbon `high` 감사 최종 `CONFIRM`)
- **2026-12-09 실주행 로그(`0000048f` 19seg + `00000490` 35seg = 54세그먼트, `8.62 km`) 점검**:
  - `commIssue = 0`, 크래시 0건, 조기 85 m 턴 깜박이·전용 회전 포켓 점선 언래치(`0000048f--16`)·신호 정차 중 요각 가드 및 94.8° 좌회전/탈출 가속(`+1.64 m/s²`, `00000490--30/31`)·말단 급브레이킹 해소 확인.
  - 회전교차로(`0000048f--16`) 및 경로 외 인접 스텁(`0000048f--1`)에서 구버전 커스텀 파서가 `STUB_PATH_INDEX` 미검증 및 복합 교차로 필터 부재로 우회전(`ti=2`)을 오발행하던 문제 발견 → 업스트림 `NaviTurn` (`34c677ef`) 전환 + `v7.0/v7.1` 엄격한 `active_path` 동기화로 근본 해결.
- **업스트림 `f8c42651` 정식 반영으로 커스텀 패치에서 제거한 기능**:
  1. `0x4B9` `0xFF*8` 레거시 패딩 무시 패치 (`carstate:4b9_ff_pad`) → 업스트림 `b428e03f`
  2. `0x4BF` 커스텀 `vl_all` 버스트 파싱 루프 → 업스트림 `13ff4306` (`_vehicle_navi_stub_batch` + `enforce_size=True`)
  3. 커스텀 시내 ADASIS v2 좌/우회전(`45°~135°`) 파서, `-25 m` 커스텀 유지, `carrot_serv.py` 중복 `xTurnInfo`/`xDistToTurn` 덮어쓰기 브리지 → 업스트림 `34c677ef` + `c3e50706` (`NaviTurn` + `_apply_vehicle_navi_tbt`, `VehicleNaviRouteDrive=1`, `-35 m`/`8 s` 유지, 복합 유턴/회전교차로 차단)
  4. 폐기/중복 파라미터 3종(`PatchCanCityTurnEnable`, `PatchCanTurnMinAngle`, `PatchCanDestStopEnable`, 22 → **19개**) 및 `car.capnp` 미사용 필드 3종(`vehicleNaviTurnAngle`, `vehicleNaviTurnNextInfo`, `vehicleNaviDestDistance`, 7 → **4개 `@142..@145`**, 업스트림 `vehicleNaviTurnSource @141` 공존)
  5. *(참고: `v6.0`에서 `signal_road_policy.py`도 업스트림 `navi_motorway`로 이관 제거, `0x4B4`/`0x4B9` 총 차로수/FOW DBC 필드는 `cfb4b160` 정식 반영 — 단 Ioniq 5 N은 자차 차선 번호 미송출이므로 `AtcPreLaneChange=0` 유지)*
- **`v7.1` Carbon `high` 감사 반영 (`MAJOR-1`, `MAJOR-2`, `MINOR-2`, `MINOR-3`)**:
  - **`MAJOR-1` (`carstate.py`)**: `_consume_ioniq5n_noo_turns`를 `_update_vehicle_navi_events`의 `turn_receiver.update(...)` 직후로 배치하고 `self.navi_turn`의 `path`/`reset_time`/`explicit_tbt_seen` 및 `0x4B4`/`0x4A3` 라이브니스와 1:1 동기화(`PROBE_3A~3H` 8종 전부 PASS), `noo_exit_armed`에도 동일 가드 적용.
  - **`MAJOR-2` (`/data/params/d`)**: 실기기 `AtcPreLaneChange='0'`, `LongitudinalPersonality='1'` 교정(`VehicleNaviRouteDrive='1'`, `VehicleNaviAtcPreLaneChange='0'`, `VehicleNaviAtcSeparateSettings='0'` 확인).
  - **`MINOR-2/3` (`apply_patch.py`, `carrot_serv.py`, `README.md`)**: `--revert` 없는 직접 덮어쓰기 시 폐기 `PatchCan*` 3종 자동 정리, `_tl_is_dashed` 비래치 분기 `_patch_dashed_since` 리셋(`PROBE_3I` PASS), `README.md` 19개 항목 정합.

### `v6.0 → v6.3` (`5b10167`, 2026-12-08~09 — `carrot-wip` `40d6e529` 리베이스 + `0000048d`·`0000048e` 로그 분석 + Carbon & Opus 5.5 이중 감사 최종 `CONFIRM`)
- **`v6.3` (`claude-opus-5-5` 교차 감사 반영, `carrot_serv.py`)**:
  - **`MAJOR-1`**: `get_effective_curve_lower_limit`에서 `getattr(self, "atcType", "none")`·`getattr(self, "autoCurveSpeedLowerLimit", 30)`을 사용해 `carrot_man` 온로드 재시작 직후 첫 `update_navi` 전 `vturn_speed` 호출 시 `AttributeError` 크래시 루프(`commIssue`) 원천 차단.
  - **`Minor #1/#2`**: `xDistToTurn <= 0` & `|steer| > 65°` 코너 정점에서는 `desire=none` 순간에도 `vturn` 하한 유지, `_early_latched` 상태의 포켓 점선 언래치에 `0.30 s` 디바운스(`time.monotonic()`, `check_steer=False` 선행조회 비변이) 적용해 `21↔10` 1~2프레임 깜빡임 제거.
- **업스트림 `40d6e529` 리베이스 및 중복 기능 정리**:
  - `car.capnp` 커스텀 필드를 **`@141..@147`**로 이동해 업스트림 PR #610 (`0x2A3` EV4/PV5 24B TBT, `@133..@140`)과 공존, `carstate.py`/`carrot_serv.py`에서 업스트림 `0x2A3` 활성 시 덮어쓰기 방지 가드 추가.
  - 업스트림이 네이티브로 구현한 `signal_road_policy.py`(`navi_motorway` + `carState.naviMotorway` 폴백)를 그대로 채택해 커스텀 덮어쓰기 제거(패치 대상 25파일, `REVERT_EXTRA_REL_FILES`에 `openpilot/selfdrive/carrot/signal_road_policy.py` 포함).
  - 업스트림 `tbt_signal.py` (`bluetooth_lane_direction`), `atc_gap.py` (`target_front_clear`), `desire_helper.py` (`bluetooth_lane_direction` 임포트), `blink_source.py` (`stock_atc_settings`, `spas` 인자 제거, `tbt_distance > 0` OFF 존중) 100% 호환 유지.
  - 중복 스위치 충돌 정리: Ioniq 5 N 순정 ADASIS v2 (`PatchCanAtcEnable=1`, `PatchCanLeftAtcAutoLc=1`) ON 유지, EV4/PV5 전용 업스트림 토글(`VehicleNaviRouteDrive=0`, `AtcPreLaneChange=0`, `VehicleNaviAtcSeparateSettings=0`, `VehicleNaviAtcPreLaneChange=0`) OFF 유지(설정에서 언제든 재활성화 가능).
- **12/8 로그(`0000048d`·`0000048e`, 42세그먼트 8.58 km) 3대 개선 + Carbon 감사 보강**:
  - **조기 교차로 깜박이 (`85~110 m`, `carrot_serv.py`)**: 이미 목표 끝차로에 있을 때만 `start_turn_dist`를 `min(110, max(85, v_ego * 5.0)) m`로 확장(브레이킹 중 `115 m` 히스테리시스 래치)하고, `50~85 m` 전용 회전 포켓이 점선(`10/15/30/35`)으로 열리면 상시 감시로 즉시 언래치·`start_turn_dist <= 43 m` 캡을 적용해 포켓 진입 차선변경(`atc left/right`)이 막히지 않도록 보강 (`MAJOR-1` + `MAJOR-1b`).
  - **90° 교차로 궤적 & PR #608 `turn_done` (`desire_helper.py`)**: 하이브리드 턴 게이트 폴백 `우 30 m / 좌 29 m`(`1.6 s`, 리셋 `130 m`), PR #608 `turn_done`(`60°` 누적 요각 + 1초 앞 계획 요레이트 `< max(40% 현재, 5°/s)` 또는 `150°` 상한, `0.35 s` 확인) 이식, 정차 중 가짜 요각 적분 차단(`vEgo > 0.3 m/s` + 실차 IMU `carstate.yawRate` 우선, `MAJOR-2`), 확인된 외측 차로(`lane_exist_count > 0.2 s`) 시 `8 km/h` 이상 저속 타차로 오회전 차단.
  - **교차로 탈출 재가속 (`carrot_serv.py`)**: `get_effective_curve_lower_limit`를 `0 < xDistToTurn <= 45 m`로 한정하되 코너 정점 풀 조향(`_unwind_prev_abs > 65°`) 중에는 유지(`MAJOR-3`), 노드 통과 후 `<= 65°` 복원 또는 Apex-Unwind 시 `vturn`/`atc`/`hda_atc` 즉시 해제.
  - **`CRITICAL-1` 수정 (`carstate.py`)**: `40d6e529`에서 분리된 `_emit_vehicle_navi_curve(self, ret, candidates_raw, link_class=0)`에 `link_class=link_class`를 두 호출부 모두 전달해 100 Hz `card` 커브 `NameError` 원천 차단.
- **실차 파라미터 기본값 초기화 (`/data/params/d`, 2026-12-08)**:
  - Ioniq 5 N 하드웨어·기능 스위치 **35개 유지** (`CanfdHDA2=1`, `HyundaiCameraSCC=1`, `HDPuse=1`, `CanfdBlinkerKick=1`, `EnableCornerRadar=2`, `EnableRadarTracks=3`, `SpeedFromPCM=0`, `CcncClusterDisplay=1`, `CcncTrafficBackground=1`, `ClusterHudRadarSourceColor=1`, `CameraYawTrimDeg=-40`, `AlwaysLateral=1`, `AutoTurnControl=2`, `AutoBlinkerControl=2`, `AutoTurnControlRightLaneChange=2000`, `VehicleNaviCanControl=1`, `VehicleNaviCurveControl=1`, `VehicleNaviSectionAvgControl=1`, `AutoGasSyncSpeed=1`, `PaddleMode=2`, `DriverMonitoringMode=1`, `RecordRoadCam=2`, `MuteDoor=1`, `MuteSeatbelt=1`, `MaxTimeOffroadMin=1660`, 오디오·화면 표시 10개).
  - 누적된 커스텀 주행·조향·종방향·MPC·커브 튜닝값 **68개 + `LongitudinalPersonality=1`** 기본값 초기화 (`LatSmoothSec=13`, `LatMpcJerkCost=1`, `LatMpcPathCost=200`, `SignalAssistMode=0`, `AutoCurveSpeedFactor=100`, `AutoCurveSpeedLowerLimit=30`, `CarrotCruiseAtcDecel=-1`, `LongActuatorDelay=20`, `AChangeCostStarting=10`, `VEgoStopping=50`, `TrafficStopDistanceAdjust=-150`, `MyDrivingModeAuto=0`, `CruiseCoastingPercent=0`, `CustomSR=0`, `LateralTorqueCustom=0`, `NNFF=0`, `SteerRatioHighSpeedRate=100` 등).

### `v5.0` (`0a15e7f`, 2026-12-07 — `00000485`~`0000048b` 실주행 분석 + Carbon `high` 사전·사후 감사 최종 `CONFIRM`)
- **Design A — 좌/우 TBT 안내 문구 정상화 · 정차 배너 정리 · `mici` HUD 비중첩 (`blink_display.py`, `indicator_display.py`, `blink_source.py`, `blink_tbt.py`, `hud_renderer.py`)**:
  - `blink_display.py`: `front_clear_left=True` 기본 인자 + `getattr(tbt, 'side', 'right')` / `getattr(cs, 'leftBlindspot', False)` 가드로 테스트 목 호환 유지(`test_blink_display.py` 20/20 PASS)하며 좌/우 동적 방향(`direction: left/right`)·좌전방 레이더 전달(`blink_source.py` 연동).
  - `indicator_display.py`: `ORIGINS['tbt'] = 'TBT 차선'`, 좌측 BSD 시 `'좌측 BSD 감지'` 출력 (`REASONS['bsd']` allowlist 보존).
  - `blink_tbt.py`: `cs.vEgo < INDICATOR_SPEED_MIN` (`10 km/h`) 정차 중 `reason = 'idle'` 반환해 신호 대기 중 배너 잔류 제거.
  - `hud_renderer.py`: Comma 4 `mici` 실콘텐츠 캔버스(`476×240` = `536 - SIDE_PANEL_WIDTH(60)`) 기준 인디케이터 배너를 `(x=96, y=66, w=254, sz=15)`에 배치 (`ShowDateTime=3, ShareData=0` 실차 기준 BMFont AABB 중첩 **`0.0 px`** 검증).
- **Design B — 교차로 회전 감속 누락 3중 해소 (`carrot_serv.py`, `carrot_man.py`)**:
  - **B-1**: `_apply_speed_source_gas_floor`에서 동적 턴/커브 소스(`atc`, `atc2`, `vturn`, `route`, `hda_curve`, `hda_ramp`)는 가속 페달을 떼는 즉시 `gas_override_speed = 0` 클린 해제 (정적 `road` 가속 유지 보존 → `test_vehicle_speed_camera_control.py` 64/64 PASS).
  - **B-2**: `CarrotServ.get_effective_curve_lower_limit(sm)` 추가 및 **`carrot_man.py:vturn_speed`와 `carrot_serv.py:update_navi`(`vturn`/`route`) 양쪽 동시 적용** — 교차로 회전 의도(`atcType in ('turn left','turn right')` 또는 `modelV2.meta.desire in ('turnLeft','turnRight')`) 시에만 `45 km/h` 하한을 `AutoTurnControlSpeedTurn`(`20 km/h`)으로 하향(일반 차선변경 중 오감속 0건).
  - **B-3**: 부호 있는 Apex-Unwind 감속 해제 (`peak >= 60°`, `<= 80% peak`, `>= 15°`, 비증가 `|steer|`, 동부호 감소 미래 요레이트 `abs(yr[15]) < abs(yr[5])*0.75`) — `"atc"`(`xDistToTurn <= 25 m`)와 `"vturn"`에만 적용, 다음 턴 `"atc2"` 절대 미접촉.
- **Design C — 90° 교차로 궤적 타이밍 & `TurnPulse` (`desire_helper.py`)**:
  - **C-1 (Hybrid Turn Desire Gate)**: Ioniq 5 N ADASIS `0x4BF`가 교차로 중심 노드(`0 m`) 기준이라 실주행 회전 진입이 `18~48 m`(중앙값 `30.0 m`)·정점이 `16~36 m`(중앙값 `17.5 m` 우 / `17.0 m` 좌)임을 실측. 순정 CAN 턴에 래치형 하이브리드 게이트(`_atc_turn_gate_open`: `우 max(26.0, v_ego*1.5)` / `좌 max(25.0, v_ego*1.5)` 보장 폴백 **OR** 비전 도로경계 코너 개방 `우 ≤ 44 m` / `좌 ≤ 40 m`)를 적용해 `40~50 m` 전 조기 꺾임 제거 + `+15 m` 점프/방향전환/완료 시 리셋(외부 내비·수동 깜박이 무영향, `v4.9` `N1/N2/N3` 100% 보존).
  - **C-2 (`TurnPulse`)**: `DesireHelper.update()` 말미(`_update_auto_signal` 및 `auto_turn_signal` 갱신 **이후**, `return self.desire` 직전)에 `5.5 s`마다 정확히 `2프레임(0.10 s)` `Desire.none` 펄스 삽입 (`yaw < 35°`, `|steer| < 45°`, `v_ego > 0.5 m/s` 가드, `auto_turn_signal` 및 `VisionCurveSpeed` 20 km/h 유지 검증 완료).
- **업스트림 브랜치 비교 메모 (`Dev-N16-map` / `Carrot-rust-dev`)**:
  - `bin9208/dev-n16-map` (`a45b0e2b`)은 이미 `bin9208/carrot-rust-dev` (`4be9f374`, Rust 코어 리라이트)에 통합됨. Rust 브랜치 직접 전환은 비권장(패치 비호환·실험적)하며, 검증된 핵심 알고리즘(가속 오버라이드 해제·교차로 `vturn` 하한·Apex-Unwind·`TurnPulse`)만 `v5.0`에 선택 이식 완료.
- **패키징 확장**: `PATCHED_REL_FILES` `23 → 26`개 (`blink_display.py`, `indicator_display.py`, `carrot_man.py` 추가).

### `v4.9` (`c276c0c`, 2026-12-05 — Carbon `high` 감사 `N1`~`N4b` 해결 & 최종 `CONFIRM`)
- **`N1` [Major 안전] `_atc_wrong_lane_turn` 점유 차로·실선 포켓 역전 차단 (`desire_helper.py`)**:
  - 기존 `side.lane_change_available` + 점선 전용 조건은 옆 회전차로에 차량이 있거나 교차로 직전 30 m 백색 실선(`11`/`14`) 포켓 진입 시 `False`로 뒤집혀 55 km/h에서 옆 차로를 가로지르는 `turnLeft/turnRight`를 허용하는 결함이 있었음.
  - **기하학적 인접 동방향 차로 존재 여부** `(side.lane_line_info_raw // 10 in (1, 3)) and (side.lane_available or side.edge_available) and side.lane_width >= 2.6`로 교체 (황색 중앙선 `2x` 제외, 연석·`≤35 km/h`·수동 레버 깜박이 허용, TBT 자동 깜박이 우회 차단).
- **`N2` [Moderate] 90° 턴 중간 보행자 양보 이탈 방지 (`desire_helper.py`)**:
  - `_peak_unwind`에 최소 누적 요각 바닥값 `self._turn_yaw_accum >= 0.7854` (`45°`) 및 `math.isfinite(_steer_abs)` 가드 추가 (회전 초반 `17.4°`에서 보행자 양보 시 조기 해제 방지).
- **`N3` [Moderate] 순정 CAN 회전(`turn_info in (1, 2)`) `-25 m` 유지 (`carstate.py`, `carrot_serv.py`)**:
  - `carstate._update_ioniq5n_turn_output`에서 `turn_info in (1, 2)`를 노드 통과 후 `+25 m`까지 유지하며 `max(-24.5, _rem0)` 발행, `carrot_serv.py`에서 `can_turn_dist > -25.0` 수용 (`PatchCanDistOffsetM >= 0`에서도 교차로 중간 이탈 없이 `DH_TURN_HOLD_NEW`가 턴 해제 담당; 속도 감속은 `0 m`에서 정상 해제, 분기 `3/4`는 `>= 0.0`, `TbtBlinker`는 `<= 0` 즉시 리셋).
- **`N4a` / `N4b` [Minor]**:
  - `carrot_serv.py`에서 외부 `carrotNavi` 활성 시 `roadcate in (0, 1)`로 고속도로 판정 일치 (`signal_road_policy`/`blink_source`와 1:1 정합).
  - `blink_tbt.py`에서 `cancel_reason == 'turn_started'` 상태의 `+30 m` 다음 턴 점프 시만 `_reset_maneuver('route_next')`로 리셋 (운전자 거부 `driver` 하드 취소 `M2`는 100% 보존).

### `v4.8` (`64abaaf`, 2026-12-05 — 독립 감사 `M1`~`M4`, `m1`~`m7` 일괄 수정)
- **`M1`**: `PATCH_SETTING_PARAMS`의 `SteerRatioHighSpeedRate` 4중 중복 제거 + `patch_carrot_settings_json` 자동 중복 정리(self-healing)·`by_name` 갱신·고유성 강제 검증 → 실차 `/api/settings` 슬라이더 4개 → 1개 복구 (`test_settings_schema.py` 58/58 PASS).
- **`M2`·`M3`·`m1` (`blink_tbt.py`)**: `cancel()`에서 기존 `cancelled_hard` 보존, `route_jump`는 활성 단계에서만 취소, `interrupted`(차선변경 중 중단) 즉시 `hard=True`, 소프트 재무장 한도(`SOFT_REARM_MAX=2`, `DRIVER_TOUCH_REARM_MAX=3`), 지오메트리 유예 누적 예산(`GEOM_FLICKER_BUDGET_SEC=0.25s`, 24% 듀티 오발화 차단), `vEgo/gear/canValid/trailer/steeringPressed/steerFault*`를 `side_hard_safety_ok()` 하드 게이트로 승격.
- **`M4`·`m2`·`m3` (`desire_helper.py`)**: 90° 턴 해제를 누적 요각(`≥65°`) + 피크 대비 조향 복귀 + `round(0.35/DT_MDL)=7프레임(0.35s)`으로 보강, `_tbt_admitted` 추적해 TBT 자동 깜박이의 `_atc_wrong_lane_turn` 우회 차단.
- **`m4`·`m6`·`m7`**: `blink_source.py`↔`carrot_serv.py` 거리 기준 64/64 완전 일치, `DISPATCHER_AFTER_GITPULL_ANCHOR` 고유화(1× 매칭), `--revert` 시 생성 코너레이더 DBC 2개(`REVERT_EXTRA_REL_FILES`) 정리.

### `v4.7` (`60a3cb7`, 2026-12-05)
- **고속 SR 배율 (`SteerRatioHighSpeedRate`, `50~150%`, 기본 `100%`)** 추가 (`params_keys.h`, `carrot_settings.json` `STEER_FEEL`, `steer_ratio.py`, `controlsd.py`): `40~150 km/h` 선형 보간 (`108%` 기준 `95 km/h` 1.04× / `130 km/h` 1.065× / `150 km/h` 1.08×).

### `v4.6` (`586bdd7`, 2026-12-05 — `00000484` 44.32 km 실주행 5대 증상 분석·수정)
- `TbtBlinker` 일시적 핸들 터치(`steeringPressed`) 4.0초 소프트 재무장, 고속도로 감속/합류 차로 기하 임계 보강(`laneWidth > 2.35 m`, `edge >= 2.65 m`, `0.20 s` 순간 드롭 유예), `LinkClass=2` 분기 `1,000 m`(신호등 정지 중단은 `LC=1` 전용 유지), 국도 회전 `350 m`, `_atc_wrong_lane_turn` 가드, 90° 턴 조기 이탈 보정.

### `v4.5.1` (`2258fc5`) / `v4.5` / `v4.4` / `v4.3` / `v4.2`
- **`v4.5.1`**: `mici/onroad/model_renderer.py`의 `"controlsState" in sm` (`SubMaster.__contains__` 미구현 → `KeyError: 0` 온로드 13초 반복 크래시) → `getattr(sm, "valid", {}).get("controlsState", False)`로 수정.
- **`v4.5`**: 클러스터·HUD 레이더 주변차량 6슬롯 보강 (`PatchCanClusterRadarObjects` 0:OFF / 1:Auto / 2:ON).
- **`v4.4`**: Comma 4 `mici` 레인모드(시안-블루) vs 레인리스(초록) 경로 색상 및 HUD 모드 배지 구분.
- **`v4.3`**: `signal_road_policy.py` `carrotNavi` 빈 하트비트 고속도로 폴백 버그 수정(2,000 m 깜박이 복구), 끝차로/실선 유령 화살표 억제, 사전 깜박이 예고 `1.0s`.
- **`v4.2`**: 직선 유령 브레이킹 제거(`PatchCanDestStopEnable=0`, `PatchCanNonHighwayCurve=0` 기본 OFF), Ioniq 5 N 실측 점선 코드 `(10, 15, 30, 35)` 반영, 클러스터 차선 종류 표시, Clean `mici` HUD.

---

## 3. 실차 NNFF · 제어이론 확정 사실 (중요)

### A. NNFF 실제 동작 상태: **100% 비활성화 (`use_nnff = False`, `use_nnff_lite = False`)**
- 기기 파라미터에 `NNFF = 1`이 켜져 있어도 **실주행에서는 선형 토크 제어기(`LAF / Friction / Kp·Ki·Kf`)만 동작**함:
  1. `opendbc/car/torque_data/neural_ff_weights.json`: Bolt/Volt 전용 (IONIQ 없음).
  2. `opendbc/car/torque_data/lat_models/`: 일반 아이오닉 5용 `HYUNDAI_IONIQ_5.json`만 존재, **`HYUNDAI_IONIQ_5_N.json` 없음**. `interfaces.py:192,195` (`car not in model_path`)에서 `get_nn_model_path('HYUNDAI_IONIQ_5_N', '') -> None`.
  3. 실차 `Params` `NNFFModelName = None`, `00000484` `rlog.zst` (`seg 0, 1, 15`) `carFingerprint = 'HYUNDAI_IONIQ_5_N'`, `nnLog` 비어있지 않은 프레임 `0 / 6,258`.
- **주의 사항**:
  - **`HYUNDAI_IONIQ_5.json` 별칭/복사 금지**: 5 N 전용 R-MDPS(`SR 12.54` vs 일반 5 `14.3~16.0`), e-LSD/ECS, 275 타이어로 모델 불일치·고속 진동 위험.
  - **`NNFFLite = 0` 유지 권장**: 현대 CAN-FD는 `useSteeringAngle = True`여서 `latcontrol_torque.py:214–217`에서 lookahead/actual lateral jerk를 `0.0`으로 강제 초기화하므로 사실상 `NNFFLite = 0`과 동일한 무효 동작 + 100 Hz 연산 부하만 추가됨.

### B. `SteerRatioHighSpeedRate = 108%` 물리 효과 (선형 `LatControlTorque`)
- **고속 직진 피드백 강성** `∂τ/∂δ_sw ∝ 1/sR`: `100 km/h`에서 **`-4.2%`**, `130 km/h`에서 **`-6.1%`** 감소 → 직진 안정성 소폭 향상.
- **지속 커브 평형 조향각 요구량**: `+4~8%` 증가 → 현재 `CustomSR = 11.0`이 순정 스펙(`12.54`)보다 작아 생기던 고속 언더스티어 편향을 완화(`11.72 @130 km/h`, `11.88 @150 km/h`).

### C. 실차 튜닝 스냅샷 (`192.168.1.208`, 2026-12-18 23:24 KST — 53분 야간 실주행 최종 확정)
| 구분 | 확정 파라미터 (`/data/params/d`) | 비고 |
| :--- | :--- | :--- |
| **토크 한계/변화율** | `CustomSteerMax=409`, `CustomSteerDeltaUp=4`, `CustomSteerDeltaDown=4` | Panda TX 한계 `112/0.25s` 이내(`100 ≤ 112`), `3.81 m/s²` `sat=False` |
| **횡방향 토크** | `LateralTorqueAccelFactor=3750`, `LateralTorqueKpV=85`, `LateralTorqueFriction=20` | `409` 스케일 실측 `dLA ≈ aLA` 정합, 안쪽 쏠림 제거 |
| **조향비 / MPC** | `SteerRatioRate=98`, `LatSmoothSec=13`, `LatMpcSteeringRateCost=15`, `LatMpcAccelCost=80`, `LatMpcPathCost=240`, `LatMpcJerkCost=3` | 고속 직진 안정 + 램프 무개입 |
| **레인/커브 속도** | `UseLaneLineSpeed=30`, `UseLaneLineCurveSpeed=35`, `AutoCurveSpeedFactor=85`, `VehicleNaviCurveSpeedFactor=105` | 커브 여유 확보 |
| **ATC / 내비 감속** | `AutoTurnControlSpeedTurn=20`, `AutoTurnControlTurnEnd=3`, `AutoNaviSpeedCtrlEnd=10`, `AutoNaviSpeedDecelRate=60`, `AutoNaviSpeedBumpEndDistance=600`, `AutoNaviSpeedBumpTime=1` | 카메라 조기 감속 + 방지턱 빠른 탈출 |
| **vNavi TBT / NOO** | `VehicleNaviAtcSeparateSettings=false`, `VehicleNaviAtcRightLaneChange=2000`, `AutoTurnControlRightLaneChange=2000` | 순정 CAN 2 km NOO / TBT 활성 |
| **개인 패치 핵심** | `PatchCanDistOffsetM=0`, `PatchCanSmoothSteerCurve=1`, `PatchCanTanhFrictionScale=25`, `PatchCanClusterRadarMaxDist=60`, `PatchCanRamp4dcEnable=true` | `PATCH_EXP` 24개 전용 탭 |

*(이전 2026-12-07 `172.30.1.90` 스냅샷 참고: `LAF=2500, KpV=115, SR=11.0`은 12/08 기본값 초기화 및 12/18 실주행으로 위 값으로 대체됨. `LongitudinalPersonality=1`, `TFollowGap1=110`, `TFollowGap2=125`, `LeadAccelResponse=2`, `StopDistanceCarrot=400~550` 등 종방향 기본 원칙 유지.)*
- **핵심 제어이론 메모 (다음 주행 테스트 후 검토)**:
  - **`LateralTorqueFriction = 0` (또는 `≤ 20`) 유지 필수**: `00000484--15`에서 `LateralTorqueCustom=0` (`friction=0.097`)이 `CustomSteerMax=409` 배율과 맞물려 2.0 Hz 고속 범프 좌우 진동을 유발했던 직접 원인.
  - **`CustomSteerMax = 409` 스케일 효과 (`M5`)**: 순정 CAN-FD `STEER_MAX = 270` 대비 물리 토크 `1.515×` 증폭. `LAF=2500` + `KpV=115` + `CustomSR=11.0` 조합은 순정(`3.17`, `270`, `12.54`) 대비 실효 P `2.21×` / FF `1.92×` / 각도루프 `2.36~2.52×`. 주행 중 고속 미세 진동·과민감이 느껴지면 **`KpV 115 → 100~105`** 또는 **`LAF 2500 → 2800~3000`** 완화, 또는 `LateralTorqueCustom=0`으로 1~2회 고속 주행해 `409` 스케일 기준 `liveTorqueParameters.latAccelFactorFiltered` 재학습 + rlog PSD(`1.5~3 Hz`) 확인 권장.

---

## 4. 실차 CAN 하드웨어 구성 & 패치 불변식 (요약)

- **순정 내비 ADASIS v2 (Bus 0 ECAN, 8B)**: `0x4A3`(`LinkClass`: 1=고속도로, 2=IC, 3=JC, 5=국도/간선, 0=시내), `0x4B4`(POSITION 1~10 Hz 생존 기준), `0x4B9`(SEGMENT, `0xFF*8` 패딩 무시 + 600초 희소 유지), `0x4BA`(PROSHORT 곡률), `0x4BF`(STUB `0xA9` 최대 2,000 m 예고, `vl_all` 버스트 전수 소비), `0x4DC`(1244 램프 곡률). *(미사용 `0x4C1`은 `v7.5`에서 완전 제거)*
- **차선변경·안전 센서 & SPAS 킥**: SPAS 깜박이 Bus 0 `0x165/0x16A/0x3C1`, 측후방 BSD Bus 2 `0x1BA`, 후방 15 m `0x162`/`0x1EA`(24.9 m 포화), 점선 허용 코드 `(10, 15, 30, 35)`, 사전 깜박이 예고 `1.0 s`, 신호등 감지 중단은 `LinkClass == 1` 전용.
- **DBC 이중 패치 + 동적 가드**: `generator/hyundai/hyundai_canfd.dbc`와 `hyundai_canfd_generated.dbc` 양쪽 패치 + `carstate.py` `name_to_msg` 존재 확인.
- **2중 Git Pull 구조**: 당근웹 `[git pull]`은 업스트림 `carrot-wip` 갱신 후 패치 자동 재적용(실패 시 `--ui-only` 폴백), `[패치 pull]`은 `/data/carrot_patch` 갱신 → `--revert → --check → apply` 원클릭 수행.

---

## 5. 다음 주행 테스트 체크리스트 (`carrot-wip` `562c031` + `v7.9.2` 실차 검증용)

1. **재부팅 후 `v7.9.1` + `v7.9.2` 로드 확인**: `:7000/api/settings` `PATCH_EXP` 24개 항목 노출, `commIssue = 0`, 고속 부팅 스탬프 유지 확인.
2. **`v7.9.1` 시내 90° 회전 진입 타이밍 (`32 m R / 35 m L`, `PatchCanDistOffsetM=0`)**: 교차로 직진 후 늦은 꺾임 해소 여부 확인; 약간 빠르거나 늦으면 `PATCH_EXP`에서 `PatchCanDistOffsetM`을 `±2~5 m` 실시간 조절.
3. **`v7.9.2` 고속도로 본선 `0x4DC` 램프 오감속 억제**: `LinkClass=1` 본선에서 우측 차선변경 또는 `1.9 km` 전 NOO 사전 차선변경 시 불필요한 `64~83 km/h` `hda_ramp` 감속이 사라졌는지, 실제 `<= 600 m` NOO 분기·램프 진입 시 감속이 정상 작동하는지 확인.
4. **횡방향 토크 안정성 (`DeltaUp/Down=4`, `LAF=3750`, `SR=98`, `KpV=85`, `SteerRateCost=15`)**: 급램프 `steerSaturated` 미발생 및 코너 안쪽 쏠림/직선 미세조향 재발 여부 확인.
