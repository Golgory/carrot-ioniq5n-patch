# Ioniq 5 N CarrotPilot Pure-CAN ATC / NOO 프로젝트 메모리 & 인수인계 문서

- **최종 갱신일**: 2026-12-07 15:25 KST
- **현재 배포 버전**: `PATCH_VERSION = "2026.12.07-ioniq5n-v5.0"` (코드 커밋 `0a15e7f`, MD5 `4f7aeac10f2d0badcdf1fc13af343bde`, GitHub `Golgory/carrot-ioniq5n-patch` `main`, 실차 Comma 4 `172.30.1.90` 배포 완료)
- **최종 감사 판정**: **Gemini 4 Carbon (`high`) 사전 설계 감사(`REVISE_BEFORE_IMPL`, 9건 사전 교정) → 구현 후 최종 제로트러스트 감사 `CONFIRM`** (Critical/High/Moderate 0건, 26개+`patch_pull.js` = 27/27 바이트 일치, 77/77 멱등성·`--revert` 클린, 6개 테스트 스위트 **336/336 PASS**, 부드러운 감속 17개 파라미터 일치 + 횡방향 토크 6개 미변경 보존)
- **사용자 운영 선호**:
  - 독립 감사 모델은 **Gemini 4 Carbon (`high`)** (`--agent antigravity --model gemini-4-carbon --effort high`) 사용 (**Opus 미사용**).
  - 현재 실차 **횡방향 토크·조향비 튜닝값(6개)**은 추가 실주행 테스트 후 로그 분석을 거쳐 조정 예정 (무단 변경 금지). 종방향/회전 **부드러운 감속 파라미터(17개)**는 2026-12-07 실차 적용 완료.

---

## 1. 차량·기기·저장소 환경 정보

| 항목 | 상세 정보 |
| :--- | :--- |
| **차량** | 2024 현대 아이오닉 5 N (`HYUNDAI_IONIQ_5_N`, ccNC CAN-FD, HDA II, `hyundai_m` 하네스) |
| **기기 / 네트워크** | Comma 4 (`mici`), 최근 확인 IP **`172.30.1.90:7000`** (이전 IP: `172.30.1.93`, `192.168.0.61`, `192.168.45.39` — 핫스팟/공유기 따라 변동), Web Terminal PTY `/ws/terminal_pty` |
| **기반 오픈파일럿** | `ajouatom/openpilot` 브랜치 `carrot-wip`, 기준 커밋 `66a728aee7393cac5cf8188ecb82279dfb8aa0ae` |
| **GitHub 별도 패치 저장소** | `https://github.com/Golgory/carrot-ioniq5n-patch` (Public, `main`, Unix LF) |
| **로컬 패치 경로** | `C:\Users\golgo\Desktop\Ai Work\개인 사용\Utility\carrot-ioniq5n-patch\` (`apply_patch.py`, `install_on_comma.sh`, `README.md`, `PROJECT_MEMORY.md`) |
| **Comma 4 설치 경로** | `/data/carrot_patch` (별도 Git 클론), 패치 대상 `/data/openpilot` (**26개** 파일 수정 + `web/js/patch_pull.js`, `--revert` 시 생성 코너레이더 DBC 2개 포함 총 28파일 정리) |
| **로컬 PC 참고** | Windows PowerShell 5.1 (`&&`/`||` 미지원, `;` 사용), `git.exe` 미설치 → GitHub 푸시는 **`gh api`**(Git Blobs/Tree/Commit/Ref API) 사용, Comma 4 원격 실행은 WebSocket PTY(`comma_ws_exec.py`) + 600B base64 청크 업로드 사용 (`MAX_CANON=4096` 회피) |

---

## 2. 버전별 핵심 변경 이력 (`v4.2 → v5.0`)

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

### C. 실차 튜닝 스냅샷 (`172.30.1.90`, 2026-12-07 15:00 KST 기준)
- **횡방향 토크·조향비 파라미터 (6개 미변경 보존 — 추가 주행 후 로그 분석으로 조정 예정)**:
  - `LateralTorqueCustom = 1`, `LateralTorqueAccelFactor = 2500` (`2.50`), `LateralTorqueFriction = 0`
  - `LateralTorqueKpV = 115` (`1.15`), `LateralTorqueKiV = 10` (`0.10`), `LateralTorqueKf = 100` (`1.00`), `LateralTorqueKd = 0`
  - `CustomSteerMax = 409`, `CustomSteerDeltaUp = 3`, `CustomSteerDeltaDown = 5` (Panda TX 실제 한계 `max_steer=512, rate=10/10, max_rt_delta=112` 이내; 최악 `75~78 < 112`)
  - `CustomSR = 110` (`11.0`), `SteerRatioRate = 100`, `SteerRatioHighSpeedRate = 108`
  - `AutoCurveSpeedFactor = 75`, `AutoCurveSpeedLowerLimit = 45`, `VehicleNaviCurveSpeedFactor = 115`, `PatchCanNooForkMaxSpeed = 80`, `PatchCanNonHighwayCurve = 0`
  - `NNFF = 1` (실동작 OFF), `NNFFLite = 0`
- **종방향·회전 부드러운 감속 파라미터 (17개 — 2026-12-07 Carbon 감사 반영 실차 적용 완료)**:
  - `00000485`~`0000048b`의 15건 급브레이크(`-2.44 ~ -4.21 m/s²`) 중 14건이 `LongitudinalPersonality=0 (G1, jerk_factor=0.5, TF=0.70s)` + `LeadAccelResponseTF1=5` (최대응답 테스트 모드: `A_CHANGE_COST 200→10`, `J_EGO_COST 20→1.5` 붕괴!) + `StopDistanceCarrot=430` + `MyDrivingModeAuto=0` 복합 원인으로 규명되어 아래와 같이 적용 완료:
  - `AutoNaviSpeedDecelRate = 80` (`120 → 80`, `0.80 m/s²`), `AutoTurnControlSpeedTurn = 20` (`25 → 20 km/h`), `AutoTurnControlTurnEnd = 4` *(유지: `safe_sec=2.0 s` 합산 시 `33.3 m`에서 20 km/h 도달)*
  - `LongitudinalPersonality = 1` (`0 G1 → 1 G2 표준`), `TFollowGap1 = 110` (`70 → 110`), `TFollowGap2 = 125` (`95 → 125`), `TFollowDecelBoost = 30` (`0 → 30%`)
  - `TrafficStopDistanceAdjust = 0` (`-150 → 0`, E2E 정지선 감속 활주로 `+1.50 m` 확보), `AChangeCostStarting = 30` (`0 → 30`, 정지 출발만 영향)
  - `LeadAccelResponse = 2` (`3 → 2`), `LeadAccelResponseTF1 = 2` (`5 → 2`), `LeadAccelResponseTF2 = 2` (`3 → 2`)
  - `MyDrivingModeAuto = 1` (`0 → 1`, 일반↔안전 자동 전환), `StopDistanceCarrot = 550` (`430 → 550`, `5.50 m`)
  - `CruiseMaxVals0 / 1 / 2 = 160 / 160 / 130` (`190 / 190 / 150 → 160 / 160 / 130`)
- **핵심 제어이론 메모 (다음 주행 테스트 후 검토)**:
  - **`LateralTorqueFriction = 0` (또는 `≤ 20`) 유지 필수**: `00000484--15`에서 `LateralTorqueCustom=0` (`friction=0.097`)이 `CustomSteerMax=409` 배율과 맞물려 2.0 Hz 고속 범프 좌우 진동을 유발했던 직접 원인.
  - **`CustomSteerMax = 409` 스케일 효과 (`M5`)**: 순정 CAN-FD `STEER_MAX = 270` 대비 물리 토크 `1.515×` 증폭. `LAF=2500` + `KpV=115` + `CustomSR=11.0` 조합은 순정(`3.17`, `270`, `12.54`) 대비 실효 P `2.21×` / FF `1.92×` / 각도루프 `2.36~2.52×`. 주행 중 고속 미세 진동·과민감이 느껴지면 **`KpV 115 → 100~105`** 또는 **`LAF 2500 → 2800~3000`** 완화, 또는 `LateralTorqueCustom=0`으로 1~2회 고속 주행해 `409` 스케일 기준 `liveTorqueParameters.latAccelFactorFiltered` 재학습 + rlog PSD(`1.5~3 Hz`) 확인 권장.

---

## 4. 실차 CAN 하드웨어 구성 & 패치 불변식 (요약)

- **순정 내비 ADASIS v2 (Bus 0 ECAN, 8B)**: `0x4A3`(`LinkClass`: 1=고속도로, 2=IC, 3=JC, 5=국도/간선, 0=시내), `0x4B4`(POSITION 1~10 Hz 생존 기준), `0x4B9`(SEGMENT, `0xFF*8` 패딩 무시 + 600초 희소 유지), `0x4BA`(PROSHORT 곡률), `0x4BF`(STUB `0xA9` 최대 2,000 m 예고, `vl_all` 버스트 전수 소비), `0x4DC`(1244 램프 곡률), `0x4C1`(1217 램프 세그먼트).
- **차선변경·안전 센서 & SPAS 킥**: SPAS 깜박이 Bus 0 `0x165/0x16A/0x3C1`, 측후방 BSD Bus 2 `0x1BA`, 후방 15 m `0x162`/`0x1EA`(24.9 m 포화), 점선 허용 코드 `(10, 15, 30, 35)`, 사전 깜박이 예고 `1.0 s`, 신호등 감지 중단은 `LinkClass == 1` 전용.
- **DBC 이중 패치 + 동적 가드**: `generator/hyundai/hyundai_canfd.dbc`와 `hyundai_canfd_generated.dbc` 양쪽 패치 + `carstate.py` `name_to_msg` 존재 확인.
- **2중 Git Pull 구조**: 당근웹 `[git pull]`은 업스트림 `carrot-wip` 갱신 후 패치 자동 재적용(실패 시 `--ui-only` 폴백), `[패치 pull]`은 `/data/carrot_patch` 갱신 → `--revert → --check → apply` 원클릭 수행.

---

## 5. 다음 주행 테스트 체크리스트 (`v5.0` 실차 검증용)

1. 주행 전 Comma 4 **1회 재부팅(또는 시동 재기동)**으로 `v5.0` Python 변경사항 및 17개 부드러운 감속 파라미터 완전 반영 확인.
2. **교차로 좌/우회전 사전 감속**: 가속 페달을 살짝 밟았다 뗀 직후에도 `20 km/h` 교차로 감속이 정상 작동하는지, 수동 깜박이 90° 회전 시 `vturn`이 `20 km/h`까지 부드럽게 감속되는지, 일반 `30~40 km/h` 차선변경에서는 오감속이 없는지, 정점 통과 후 복원 시 재가속이 매끄러운지 확인.
3. **90° 교차로 궤적 & `TurnPulse`**: 40~50 m 전 조기 안쪽 꺾임·중앙선 침범 없이 교차로 직전(`25~26 m` 또는 코너 개방 시점)에 자연스럽게 끝차선→끝차선으로 진입하는지, 긴 신호 대기 후 진입 시에도 회전 의도가 유지되는지 확인.
4. **좌/우 TBT 안내 문구 & `mici` HUD**: 좌회전 시 `'좌 · TBT 차선 · 준비 / 좌측 BSD 감지'`, 우회전 시 `'우 · TBT 차선 · 준비 / 우측 BSD 감지'` 정상 구분, 신호 대기 정차(`0~1 km/h`) 중 배너 잔류 소멸, 상단 날짜/온도/SR 및 우측 `회전 20` 배지와 겹침 없음 확인.
5. **직선·교차로 부드러운 감속 체감**: `G2(LongitudinalPersonality=1)`, `LeadAccelResponseTF1=2`, `MyDrivingModeAuto=1`, `StopDistanceCarrot=550`, `AutoNaviSpeedDecelRate=80` 조합으로 말단 급브레이킹(`-2.5 ~ -4.2 m/s²`)이 해소되었는지 확인.
6. **고속도로 직진 & 토크 강성 (`M5`)**: `Friction=0` + `SteerRatioHighSpeedRate=108%`에서 진동/과민감 여부 확인(필요 시 추후 로그 기반 미세조정).
