# Ioniq 5 N CarrotPilot Pure-CAN ATC / NOO 프로젝트 메모리 & 인수인계 문서

- **최종 갱신일**: 2026-12-05 03:05 KST
- **현재 배포 버전**: `PATCH_VERSION = "2026.12.05-ioniq5n-v4.9"` (코드 커밋 `c276c0c`, GitHub `Golgory/carrot-ioniq5n-patch` `main`, 실차 Comma 4 `172.30.1.93` 배포 완료)
- **최종 감사 판정**: **Gemini 4 Carbon (`high`) 제로트러스트 재검증 `CONFIRM`** (잔여 결함 0건, 회귀 0건, 65/65 앵커 유일, 23개 파일+`patch_pull.js` 바이트 일치, `test_settings_schema.py` 58/58 PASS, 실차 `/api/settings` 243항목 중복 0)
- **사용자 운영 선호**:
  - 독립 감사 모델은 **Gemini 4 Carbon (`high`)** (`--agent antigravity --model gemini-4-carbon --effort high`) 사용 (**Opus 미사용**).
  - 현재 실차 토크·턴 속도 튜닝값은 **추가 실주행 테스트 후 로그 분석을 거쳐 조정 예정** (무단 변경 금지).

---

## 1. 차량·기기·저장소 환경 정보

| 항목 | 상세 정보 |
| :--- | :--- |
| **차량** | 2024 현대 아이오닉 5 N (`HYUNDAI_IONIQ_5_N`, ccNC CAN-FD, HDA II, `hyundai_m` 하네스) |
| **기기 / 네트워크** | Comma 4 (`mici`), 최근 확인 IP `172.30.1.93:7000` (이전 IP: `192.168.0.61`, `192.168.45.39` — 핫스팟/공유기 따라 변동), Web Terminal PTY `/ws/terminal_pty` |
| **기반 오픈파일럿** | `ajouatom/openpilot` 브랜치 `carrot-wip`, 기준 커밋 `66a728aee7393cac5cf8188ecb82279dfb8aa0ae` |
| **GitHub 별도 패치 저장소** | `https://github.com/Golgory/carrot-ioniq5n-patch` (Public, `main`, Unix LF) |
| **로컬 패치 경로** | `C:\Users\golgo\Desktop\Ai Work\개인 사용\Utility\carrot-ioniq5n-patch\` (`apply_patch.py`, `install_on_comma.sh`, `README.md`, `PROJECT_MEMORY.md`) |
| **Comma 4 설치 경로** | `/data/carrot_patch` (별도 Git 클론), 패치 대상 `/data/openpilot` (23개 파일 수정 + `web/js/patch_pull.js`, `--revert` 시 생성 코너레이더 DBC 2개 포함 총 25파일 정리) |
| **로컬 PC 참고** | Windows PowerShell 5.1 (`&&`/`||` 미지원, `;` 사용), `git.exe` 미설치 → GitHub 푸시는 **`gh api`**(Git Blobs/Tree/Commit/Ref API) 사용, Comma 4 원격 실행은 WebSocket PTY(`comma_ws_exec.py`) + 600B base64 청크 업로드 사용 (`MAX_CANON=4096` 회피) |

---

## 2. 버전별 핵심 변경 이력 (`v4.2 → v4.9`)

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

### C. 실차 토크 튜닝 상태 및 추후 조정 메모 (`M5` / `m10`)
- **현재 실차(`172.30.1.93`) 적용 중인 주요 파라미터 스냅샷 (2026-12-05 03:00 KST, 미변경 보존)**:
  - `LateralTorqueCustom = 1`, `LateralTorqueAccelFactor = 2500` (`2.50`), `LateralTorqueFriction = 0`
  - `LateralTorqueKpV = 115` (`1.15`), `LateralTorqueKiV = 10` (`0.10`), `LateralTorqueKf = 100` (`1.00`), `LateralTorqueKd = 0`
  - `CustomSteerMax = 409`, `CustomSteerDeltaUp = 3`, `CustomSteerDeltaDown = 5` (Panda TX 실제 한계 `max_steer=512, rate=10/10, max_rt_delta=112` 이내; 최악 `75~78 < 112`)
  - `CustomSR = 110` (`11.0`), `SteerRatioRate = 100`, `SteerRatioHighSpeedRate = 108`
  - `AutoTurnControlSpeedTurn = 25`, `AutoCurveSpeedFactor = 75`, `AutoCurveSpeedLowerLimit = 45`, `VehicleNaviCurveSpeedFactor = 115`, `PatchCanNooForkMaxSpeed = 80`
  - `PatchCanNonHighwayCurve = 0` (기본 OFF: `LinkClass=5` 국도 직선·완만 커브 오감속 방지; 55 km/h 이하 급커브에만 필요 시 ON)
  - `NNFF = 1` (실동작 OFF), `NNFFLite = 0`
- **핵심 제어이론 메모 (다음 주행 테스트 후 검토)**:
  - **`LateralTorqueFriction = 0` (또는 `≤ 20`) 유지 필수**: `00000484--15`에서 `LateralTorqueCustom=0` (`friction=0.097`)이 `CustomSteerMax=409` 배율과 맞물려 2.0 Hz 고속 범프 좌우 진동을 유발했던 직접 원인.
  - **`CustomSteerMax = 409` 스케일 효과 (`M5`)**: 순정 CAN-FD `STEER_MAX = 270` 대비 물리 토크 `1.515×` 증폭. `LAF=2500` + `KpV=115` + `CustomSR=11.0` 조합은 순정(`3.17`, `270`, `12.54`) 대비 실효 P `2.21×` / FF `1.92×` / 각도루프 `2.36~2.52×`. 주행 중 고속 미세 진동·과민감이 느껴지면 **`KpV 115 → 100~105`** 또는 **`LAF 2500 → 2800~3000`** 완화, 또는 `LateralTorqueCustom=0`으로 1~2회 고속 주행해 `409` 스케일 기준 `liveTorqueParameters.latAccelFactorFiltered` 재학습 + rlog PSD(`1.5~3 Hz`) 확인 권장.
  - **좁은 우회전 속도 (`m10`)**: `AutoTurnControlSpeedTurn = 25 km/h`는 `R=8~11 m` 좁은 우회전에서 저속 횡가속 클립(`4.5 m/s²`, `R_min=10.7 m`)에 걸려 바깥으로 밀릴 수 있음 → 실주행에서 우회전이 넓게 돌면 **`20~22 km/h`**로 하향.

---

## 4. 실차 CAN 하드웨어 구성 & 패치 불변식 (요약)

- **순정 내비 ADASIS v2 (Bus 0 ECAN, 8B)**: `0x4A3`(`LinkClass`: 1=고속도로, 2=IC, 3=JC, 5=국도/간선, 0=시내), `0x4B4`(POSITION 1~10 Hz 생존 기준), `0x4B9`(SEGMENT, `0xFF*8` 패딩 무시 + 600초 희소 유지), `0x4BA`(PROSHORT 곡률), `0x4BF`(STUB `0xA9` 최대 2,000 m 예고, `vl_all` 버스트 전수 소비), `0x4DC`(1244 램프 곡률), `0x4C1`(1217 램프 세그먼트).
- **차선변경·안전 센서 & SPAS 킥**: SPAS 깜박이 Bus 0 `0x165/0x16A/0x3C1`, 측후방 BSD Bus 2 `0x1BA`, 후방 15 m `0x162`/`0x1EA`(24.9 m 포화), 점선 허용 코드 `(10, 15, 30, 35)`, 사전 깜박이 예고 `1.0 s`, 신호등 감지 중단은 `LinkClass == 1` 전용.
- **DBC 이중 패치 + 동적 가드**: `generator/hyundai/hyundai_canfd.dbc`와 `hyundai_canfd_generated.dbc` 양쪽 패치 + `carstate.py` `name_to_msg` 존재 확인.
- **2중 Git Pull 구조**: 당근웹 `[git pull]`은 업스트림 `carrot-wip` 갱신 후 패치 자동 재적용(실패 시 `--ui-only` 폴백), `[패치 pull]`은 `/data/carrot_patch` 갱신 → `--revert → --check → apply` 원클릭 수행.

---

## 5. 다음 주행 테스트 체크리스트 (`v4.9` 실차 검증용)

1. 주행 전 Comma 4 **1회 재부팅(또는 시동 재기동)**으로 `v4.9` Python 변경사항 완전 반영 확인.
2. **국도 90° 좌/우회전**: `N1`(옆 점유 회전차로·30 m 백색 실선 포켓 오회전 차단), `N2`(횡단보도 보행자 양보 중 턴 유지), `N3`(`-25 m` 유지로 교차로 중간 이탈 해소) 체감 확인 + 우회전 속도 `25 km/h` 적정성(`m10`).
3. **고속도로 직진 범프 & 100~130 km/h 주행**: `Friction=0` + `SteerRatioHighSpeedRate=108%`에서 핸들 좌우 진동 해소 여부 및 `M5` 실효 강성(`2500/115`) 과민감 여부 로그(`rlog.zst` PSD) 확인.
4. **고속도로 IC/JC 진출입(`LC=1/2`) & 연속 턴(`N4b`)**: `TbtBlinker` 1~2회 재무장 제한·하드 취소 보존(`M2`/`M3`) 및 `1,000 m`/`2,000 m` 진출 타이밍 확인.
