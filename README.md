# CarrotPilot Ioniq 5 N (2024, ccNC CAN-FD) 순정 CAN ATC / NOO 별도 패치 저장소

현대 아이오닉 5 N (2024년식, ccNC CAN-FD) 차량의 순정 내비게이션 ADASIS v2 CAN 스트림(`0x4A3`, `0x4B4`, `0x4B9`, `0x4BA`, `0x4BE`, `0x4BF`, `0x4C1`, `0x4DC`)을 활용하여, 외부 내비 앱 없이도 당근파일럿(`ajouatom/openpilot` `carrot-wip`)에서 **ATC(자동 회전/차로변경 제어)** 및 **NOO(고속도로 IC/JC 분기 및 램프 커브 감속)**를 구동하는 모듈형 패치입니다.

## 동작 방식 (당근파일럿 업데이트와 충돌 없는 2중 Git Pull 구조)
1. **당근웹 `[git pull]`**: 기존과 동일하게 `ajouatom/openpilot` (`carrot-wip`) 업스트림을 `git reset --hard && git merge --ff-only`로 충돌 없이 깨끗하게 가져오며, 완료 직후 전체 패치 자동 재적용을 시도합니다(업스트림 구조 변경 시 `[패치 pull]` UI 훅만 안전하게 유지).
2. **당근웹 `[패치 pull]`**: 본 별도 패치 저장소(`/data/carrot_patch`)를 `git pull`한 뒤, 앵커·스키마 충돌 사전 검증(`--check`) → 패치 적용 → Python/JSON 문법 검증(`py_compile`) → `prebuilt` 마커 정리까지 원클릭으로 수행합니다. 오류 시 자동 롤백됩니다. (전체 패치 적용 후 C++ 파라미터/스키마 반영을 위해 **재부팅 1회 필요**)

## 최초 1회 설치 (Comma 4 터미널)
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Golgory/carrot-ioniq5n-patch/main/install_on_comma.sh)
```

## 포함 패치 내역 (`v8.1`)
- **`v8.1` 업스트림 `a0672fb0` 리베이스 & 조향·차선변경·속도 정리**:
  - **조향 (`controlsd.py`)**: S-커브 곡률 필터와 설정 `PatchCanSmoothSteerCurve` 제거. 목표 곡률이 NaN/무한대이면 마지막 값을 최대 0.5초만 유지한 뒤 정상값이 돌아올 때까지 횡제어 해제.
  - **차선변경·회전 (`desire_helper.py`, `blink_tbt.py`, `blink_source.py`)**: 자동 차선변경은 매번 새로 켜진 방향지시등(1초 이상)이 있어야 시작하고, 변경이 끝날 때까지 방향지시등 유지. 변경 중 반대로 조향하면 같은 분기에서 다시 시도하지 않음. 옆 차로가 막혀 보류된 자동 회전은 교차로 지점을 지난 뒤 시작하지 않음. 저속 급회전 전환은 운전자가 직접 그 방향으로 조향할 때만 동작. 자동 추월은 크루즈 작동 중에만 동작.
  - **속도 (`carrot_serv.py`)**: `0x4B9` 지도 구간 제한속도를 도로 제한속도로 쓰지 않음(기록용 필드만 유지). 회전 탈출 가속이 반대 방향의 다음 커브 감속을 풀지 않음.
  - **당근웹·HUD**: `[git pull]` 후 패치가 맞지 않으면 실패로 표시하고 패치 설정값 보존. 커브 속도 표시 1개로 정리.
  - **설치**: 이전 버전 위에 바로 덮어쓰지 않음(먼저 그 버전의 `--revert` 실행). `car.capnp` 사용자 필드 `@150~@153`.
- **`v7.4` 업스트림 `960874fd` 리베이스(타 차종 Tesla `#620` 원복) & 12/11 189세그먼트(`117.61 km`) 고속도로 차선변경 데드락·회전 진입 개선 (`carstate.py`, `carrot_serv.py`, `desire_helper.py`)**:
  - **타 차종 원복 & 최신 당근파일럿(`960874fd`) 반영**: 로컬 `693fb448` 리버트 커밋을 제거하고 순정 `origin/carrot-wip`(`960874fd`, Tesla Gen2 `#620` 포함, PR #622 `AtcPreLaneChange` 제거·`fc3d9d14` 반대조향 ATC 취소·`a5350e34`/`4f5d82ff` 경로 커브 감속 개선)으로 복구·업데이트하여 향후 `[git pull]` fast-forward 충돌 원천 차단.
  - **`[L1]` 고속도로 `2,000 m` 차선변경 데드락 해소 (`carstate.py`)**: `0x4A3`/`0x364` `LinkClass == 1` 수신 시 `ret.naviMotorway = True`를 설정하여 `signal_road_policy.confirmed_highway()` 및 `blink_source.py`가 고속도로를 정상 인식(`350 m` 오클램프·25~43초 `우측 차선이 안전한지 확인` 데드락 해소).
  - **`[T2-v7.4]` 대형 교차로 조기 회전 진입 보강 & `<=50 m` 포켓 언래치 차단 (`desire_helper.py`, `carrot_serv.py`)**: `carrot_serv.py` 점선 포켓 언래치를 `xDistToTurn > 50 m`로 제한(`497--126` 45 m 교차로 점선 오전환 방지), 비전 코너 개방 게이트 상한을 `34 m → 44 m`(엄격 기하 임계 + `<= 44 m` 동방향 `|조향| >= 25°` 진입 트리거)로 보완(`497--124`, `497--126` 40~43 m 지연 진입 해소).
  - **`[T4b-v7.4]` 저속(`<30 km/h`) 수동 급회전 즉시 전환 (`desire_helper.py`)**: 수동 깜박이(`_manual_driver_enabled`) `30 km/h` 미만·동방향 `45°` 이상 조향 시 `off`/`preLaneChange`/`laneChangeStarting` 전 상태에서 세션 래치 `turn`으로 전환(`497--124` 14~16 km/h 역방향 조향 저항 해소).
- **`v7.3` Gemini 4 Carbon (`high`) `v7.2` 감사 반영 (`desire_helper.py`, `carrot_serv.py`)**:
  - **`MAJOR-1` 수동 깜박이 급회전 전환(`T4b`) 세션 래치 보강 (`desire_helper.py`)**: `_manual_turn_promo_dir`를 `_manual_driver_enabled`(TBT 자동 차선변경 제외) 하에 세션 래치하여 `Frame N+1`에서 `lane_change`/`none`으로 되돌아가는 현상을 원천 차단하고, 깜박이 해제·개입해제·`turn_done`·`40 km/h` 이상 시 즉시 초기화.
  - **`MINOR-2` 연속 회전 1프레임 잔류 방지 (`carrot_serv.py`)**: `get_effective_curve_lower_limit`의 `_post_turn_cleared`에 `_unwind_turn_type` 일치 및 `xDistToTurn <= min(45 m, _unwind_turn_last_td + 15 m)` 가드를 추가하고, 동일 방향 연속 턴 리셋 점프를 `+20 m → +15 m`로 정밀화.
- **`v7.2` 업스트림 `dfcb8ec0` 반영(타 차종 Tesla `#620` 제외) & 12/11 83세그먼트(`20.97 km`) 좌/우회전 실차 개선 (`desire_helper.py`, `carrot_serv.py`)**:
  - **업스트림 최신 커밋 반영 (`1aebc9dc`, `94c18aa7`, `6da07a15`, `3efb002e`, `b03fa205`, `dfcb8ec0`) & 타 차종(Tesla Gen2 `#620`) 제거**:
    - `desire_helper.py` `DH_TBT_ADMIT`를 `1aebc9dc` (`self.tbt_lane_input`)에 연동해 ATC 시작 차선변경에만 음성 안내 적용.
    - `94c18aa7` (`selfdrived` CPU core 6 복원)으로 기동 초기 `commIssueAvgFreq` 해소, `dfcb8ec0` 경로 턴 5초 선행 프리뷰, `6da07a15`/`b03fa205` 단속카메라·방지턱 설정 감속 곡선 반영. *(업스트림 Bosch MRRevo14F `#618` `d76101f7`은 구형 비-CAN-FD 현대/기아 차량 전용으로 CAN-FD 아이오닉 5 N에서는 런타임 미실행 no-op.)*
  - **실차 37개 좌/우회전 에피소드 기반 5대 회전 완성도 개선**:
    - **`[T1]` 연석 점선 회전 차단 해소 (`desire_helper.py`)**: `_confirmed_outer_lane`에 실제 외측 차로 존재 검증(`side.lane_available` 또는 `|roadEdge[0]| >= 3.3 m`)을 추가해 연석(`2.1 m`) 옆 점선(`RL=10`)에서 우/좌회전 `desire`가 차단되던 문제 해소.
    - **`[T2]` 코너 조기 쏠림 & 6.5초 모델 회전 망각 해소 (`desire_helper.py`)**: 비전 코너 개방 게이트를 실제 코너 수준(`td <= 34 m`, 우 `re1_8 >= 5.5 m` / 좌 `re0_8 <= -7.0 m`, 변화량 `>= 2.0 m`, 폴백 `max(26 m, 1.5 s)`)으로 엄격화하고, `TurnPulse`를 직진 대기 중(`|steer| < 20°`, `yaw < 15°`)에만 `3.5 s` 주기 `0.15 s`(3프레임) + 정차 출발 즉시 리프레시로 정밀화.
    - **`[T3]` 광폭 좌회전·회전교차로 탈출 해제 보강 (`desire_helper.py`)**: `peak >= 55°`, `yaw >= 38°` 후 `|steer| <= 25°` & 1초 앞 요레이트 `< 4°/s`가 `0.45 s` 유지되면 `turn_done`으로 깔끔하게 해제.
    - **`[T4a]` 코너 탈출 가속 응답성 향상 (`carrot_serv.py`)**: Apex-Unwind(`peak >= 55°`, `<= 85%`, `yr15 < 0.80*yr5`) 반응성 개선 및 `turn_done` 완료 직후(`desire == none`, `|steer| <= 35°`) 잔여 `hda_atc`/`atc`/`vturn` 속도 제한 즉시 해제.
    - **`[T4b]` 수동 깜박이 90° 급회전 자동 전환 (`desire_helper.py`)**: 수동 깜박이 `laneChangeStarting` 중 `30 km/h` 미만에서 깜박이 방향 `50°` 이상 조향 시 즉시 `turn`으로 전환.
- **`v7.1` Gemini 4 Carbon (`high`) `v7.0` 감사 반영 (`carstate.py`, `carrot_serv.py`, `apply_patch.py`)**:
  - **`MAJOR-1` NOO 분기 라이프사이클 업스트림 `NaviTurn` 완전 동기화 (`carstate.py`)**: `self.navi_turn`의 `path`/`reset_time`/`explicit_tbt_seen` 및 `0x4B4`/`0x4A3` 라이브니스와 NOO 분기 큐(`vehicleNaviTurns`)를 1:1 동기화하여 동일 배치 `0x4B9` 재탐색/패딩 버스트, 비안내 MPP(`rattr & 0x08 == 0`), `0x4B4 POS_OFFSET=8191`/`0x4A3` 타임아웃, EV4 명시적 `0x2A3` TBT 유실 시 잔류 분기 오발행을 원천 차단하고 `noo_exit_armed`에도 동일 가드 적용
  - **`MINOR-2/3` 자체 정리 및 상태 위생 (`apply_patch.py`, `carrot_serv.py`)**: `--revert` 없는 직접 덮어쓰기 업그레이드 시에도 폐기된 `v6.x` `PatchCan*` 3종을 `params_keys.h`·`carrot_settings.json`에서 자동 정리하고, `_tl_is_dashed` 비래치 분기에서 `_patch_dashed_since`를 초기화
- **`v7.0` 업스트림 `carrot-wip` (`f8c42651`) 리베이스 & 업스트림 흡수 커스텀 기능 대거 제거 (`car.capnp`, `carstate.py`, `carrot_serv.py`, `params_keys.h`, `carrot_settings.json`)**:
  - **업스트림 정식 반영으로 제거한 커스텀 기능**:
    - `0x4B9` `0xFF*8` 패딩 무시 패치 제거 (업스트림 `b428e03f` 정식 지원)
    - `0x4BF` 커스텀 `vl_all` 버스트 루프 제거 (업스트림 `13ff4306` `_vehicle_navi_stub_batch` + `enforce_size` 재사용)
    - 커스텀 시내 ADASIS v2 좌/우회전 파서 및 `-25 m` 유지·`carrot_serv` 중복 브리지 제거 (업스트림 `34c677ef` `NaviTurn` + `c3e50706` + `VehicleNaviRouteDrive=1`로 이관 — `45°~135°` 시내 좌/우회전, `-35 m`/`8 s` 교차로 유지, `STUB_PATH_INDEX == self.path` 엄격 검증, 복합 유턴·회전교차로 오인식 차단)
    - 불필요/폐기 파라미터 3종(`PatchCanCityTurnEnable`, `PatchCanTurnMinAngle`, `PatchCanDestStopEnable`) 및 `car.capnp` 미사용 필드 3종(`vehicleNaviTurnAngle`, `vehicleNaviTurnNextInfo`, `vehicleNaviDestDistance`) 제거 (`car.capnp` 커스텀 필드 7개 → **4개 `@142~@145`**, 업스트림 `vehicleNaviTurnSource @141` 공존)
  - **유지·정예화한 아이오닉 5 N 고유 기능**:
    - 고속도로 IC/JC 분기 NOO (`LinkClass 1/2/3`, `xTurnInfo 3/4`, `2,000 m` 조기 차선변경, `0x4DC` 램프 곡률, 업스트림 `VehicleNaviAtcSeparateSettings=1` + `VehicleNaviAtcHighwaySpeed=80` 상한 연동) 및 국도 완만 분기(`28°~44°`) — 업스트림 `NaviTurn` 이후에만 보완 발행(명시적 `0x2A3` TBT·시내 회전 절대 미덮어쓰기)
    - 좌측 TBT 자동 차선변경 & 5중 안전게이트(`PatchCanLeftAtcAutoLc`, `atc_gap.py`, `side_state.py`, `tbtLeftRearBlocked`), 고속도로 안전 자동 추월(`AutoOvertakeBlinker`)
    - `v5.0~v6.3` 주행 완성도(조기 `85~110 m` 깜박이 + `0.30 s` 포켓 언래치, PR #608 `turn_done`, `TurnPulse`, 코너 탈출 재가속, 좌/우 TBT HUD, Clean `mici` HUD, 클러스터 점선·레이더 보강, 고속 SR 배율, `[패치 pull]`)
- **`v6.3` `claude-opus-5-5` (`high`) 교차 감사 `MAJOR-1` + 경미 2건 보강 (`carrot_serv.py`)**:
  - **`MAJOR-1` `carrot_man` 온로드 재시작 시 `AttributeError` 크래시 루프 차단**: `get_effective_curve_lower_limit`에서 첫 `update_navi` 호출 전 미초기화 상태일 수 있는 `self.atcType`·`self.autoCurveSpeedLowerLimit`를 안전한 `getattr(self, ..., default)`로 교체(`commIssue` / `SOFT_DISABLE` 원천 차단)
  - **`Minor #1` 코너 정점(`xDistToTurn <= 0`, `|steer| > 65°`) `TurnPulse`/순간 `desire=none` 중 `vturn` 하한 유지 보강**
  - **`Minor #2` 포켓 점선 언래치 `0.30 s` 디바운스**: `_early_latched` 상태에서 `21↔10` 차선 코드가 1~2프레임 깜빡일 때 `atcType` 토글·HUD 깜빡임을 방지하고 `0.30 s` 이상 연속 점선 확인 시 깔끔하게 `'atc left'`/`'atc right'`로 언래치
- **`v6.2` Gemini 4 Carbon (`high`) 재감사 `MAJOR-1b` 수정 (`carrot_serv.py`)**:
  - **교차로 직전(`50~85 m`) 개방 좌/우회전 포켓 차로 자동 언래치**: `85~110 m` 지점에서 황색 중앙선(`21`)·갓길 실선(`11`)으로 조기 턴 깜박이가 래치된 상태에서도 `carState` 점선(`10/15/30/35`)을 상시 감시해 전용 회전 포켓이 열리면 즉시 `_early_latched`를 풀고 `start_turn_dist <= 43 m`로 제한해 `'atc left'`/`'atc right'` 포켓 진입 차선변경이 막힘없이 수행되도록 보완
- **`v6.1` Gemini 4 Carbon (`high`) 독립 감사 지적 결함 5건 일괄 수정 (`carstate.py`, `carrot_serv.py`, `desire_helper.py`, `apply_patch.py`)**:
  - **`CRITICAL-1` `card` 100 Hz 커브 크래시(`NameError`) 수정 (`carstate.py`)**: `40d6e529`에서 분리된 `_emit_vehicle_navi_curve(self, ret, candidates_raw, link_class=0)`에 `link_class=link_class`를 두 호출부 모두 전달하도록 수정
  - **`MAJOR-1` 조기 깜박이(`85~110 m`) 차로 선조건 + 브레이킹 히스테리시스 래치 + 저속 타차로 오회전 차단 (`carrot_serv.py`, `desire_helper.py`)**: 이미 목표 끝차로(점선·인접 동방향 차로 없음)에 있을 때만 `85~110 m` 조기 턴 깜박이를 발동(진입 후 `115 m` 래치로 감속 중 재트리거 방지)해 포켓 차로 진입용 `TbtBlinker`·순수 ATC 차선변경이 끊기지 않도록 보호하고, 확인된 외측 차로(`lane_exist_count > 0.2 s`)가 있을 때는 `8 km/h` 이상 저속에서도 타차로 90° 오회전을 차단
  - **`MAJOR-2` 정차 중 가짜 요각 적분 방지 (`desire_helper.py`)**: `_turn_yaw_accum`을 `vEgo > 0.3 m/s` 이동 중에만 적분하고 실차 IMU 자이로(`carstate.yawRate`)를 우선 사용해 신호 대기·보행자 양보 정차 후 턴 욕구 조기 이탈 차단
  - **`MAJOR-3` 코너 정점(풀 조향) 중 `vturn` 조기 해제 방지 (`carrot_serv.py`)**: `xDistToTurn <= 0 m`라도 조향각이 `65°` 이하로 풀리기 전에는 `vturn` 하한을 유지해 교차로 중심 정점에서의 급가속 방지
  - **`MINOR-1` `--revert` 경로 오타 수정 (`apply_patch.py`)**: `REVERT_EXTRA_REL_FILES`를 `openpilot/selfdrive/carrot/signal_road_policy.py`로 교정
- **`v6.0` 업스트림 `carrot-wip` (`40d6e529`) 리베이스 & 12/8 실주행(`0000048d`·`0000048e`) 개선 (`car.capnp`, `carstate.py`, `carrot_serv.py`, `desire_helper.py`, `tbt_signal.py`, `atc_gap.py`, `blink_source.py`)**:
  - **업스트림 `40d6e529` 충돌 해소 및 이중 토글 정리**:
    - 업스트림 PR #610 (`0x2A3` EV4/PV5 24바이트 TBT, `@133~@140`)과 충돌하던 `car.capnp` 커스텀 필드를 **`@141~@147`**로 재배치하고, `carstate.py`/`carrot_serv.py`에서 업스트림 `0x2A3`가 활성일 때 덮어쓰지 않도록 가드 추가
    - 중복 기능은 더 나은 쪽만 활성 유지하고 나머지는 꺼짐(토글 가능) 상태로 정리: 아이오닉 5 N 순정 ADASIS v2(`PatchCanAtcEnable=1`, `PatchCanLeftAtcAutoLc=1`) 유지, EV4/PV5 전용 업스트림 토글(`VehicleNaviRouteDrive=0`, `AtcPreLaneChange=0`, `VehicleNaviAtcSeparateSettings=0`, `VehicleNaviAtcPreLaneChange=0`)은 OFF 유지
    - 업스트림 `signal_road_policy.py`가 `navi_motorway` + `carState.naviMotorway` 폴백을 기본 내장함에 따라 커스텀 덮어쓰기를 제거(25개 패치 파일 + `REVERT_EXTRA_REL_FILES` 자동 정리)
    - 업스트림 `tbt_signal.py`(`bluetooth_lane_direction`), `atc_gap.py`(`target_front_clear`), `blink_source.py`(`stock_atc_settings`, `spas` 인자 제거) 100% 호환 보존
  - **교차로 회전 방향지시등 조기 점등 (`85~110 m`, `carrot_serv.py`)**:
    - `update_auto_turn`의 `start_turn_dist`를 `xTurnInfo in (1, 2)` 시 `min(110, max(85, v_ego * 5.0)) m`로 확장해 교차로 약 5초 전부터 물리 SPAS 깜박이 및 안내가 켜지도록 개선(조향 턴 욕구는 `desire_helper.py` 하이브리드 게이트로 별도 제어해 조기 꺾임 방지)
  - **90° 교차로 턴 유지력 및 궤적 보강 (`desire_helper.py`, PR #608 이식)**:
    - 순정 CAN 턴 욕구 하이브리드 게이트 폴백을 `우 30 m / 좌 29 m` (`1.6 s` 속도 연동, 리셋 `130 m`)로 미세 조정
    - 업스트림 PR #608 `turn_done` 로직 이식: 누적 요각 `60°` 도달 이후 1초 앞 계획 요레이트가 `max(현재 40%, 5°/s)` 미만으로 정렬될 때까지(최대 `150°` 상한) `turnLeft`/`turnRight` 욕구를 유지해 90° 회전 중간 이탈 방지
  - **교차로 탈출 재가속 지연 해소 (`carrot_serv.py`)**:
    - `get_effective_curve_lower_limit`를 `0 < xDistToTurn <= 45 m` 진입 구간으로 엄격 한정(`xDistToTurn <= 0 m` 즉시 해제)하고, 교차로 중심 통과(`<= 0 m`) 또는 조향 복원(Apex-Unwind) 시 `vturn`/`atc`/`hda_atc` 속도 제한을 즉시 풀어 부드럽고 경쾌한 탈출 가속 확보
- **`v5.0` 교차로 감속·90° 턴 궤적·좌/우 TBT 배너 & `mici` HUD 비중첩 개선 (`carrot_serv.py`, `carrot_man.py`, `desire_helper.py`, `blink_display.py`, `indicator_display.py`, `blink_source.py`, `blink_tbt.py`, `hud_renderer.py`)**:
  - **좌/우 TBT 안내 문구 정상화 & 정지 중 배너 정리 & `mici` HUD 비중첩 (Design A)**:
    - `blink_display.py`와 `indicator_display.py`에서 좌회전 시에도 `'우 · TBT 우측 · 준비 / 우측 BSD 감지'`로 고정 출력되던 결함을 수정해 좌/우 동적 방향(`'TBT 차선'`, `'좌측 BSD 감지'` / `'우측 BSD 감지'`)과 좌전방 레이더(`front_clear_left`)를 정상 반영(테스트 목 호환 `getattr`/기본값 가드 포함)
    - `blink_tbt.py`에서 `10 km/h` 미만 정차(신호 대기) 중 TBT 준비 배너가 화면에 잔류하지 않도록 `reason='idle'` 처리
    - 콤마 4 `mici` 실콘텐츠 캔버스(`476×240`) 기준, 인디케이터 배너를 상단 날짜/온도/SR 및 우측 속도 배지와 겹치지 않는 전용 여백(`x=96, y=66, w=254, size=15`, `share_data`/`ShowDateTime=1` 대응)으로 재배치
  - **교차로 회전 감속 누락 3중 해소 (Design B)**:
    - `carrot_serv.py` `_apply_speed_source_gas_floor`에서 동적 턴/커브 소스(`atc`, `atc2`, `vturn`, `route`, `hda_curve`, `hda_ramp`)는 가속 페달을 떼는 즉시 `gas_override_speed = 0`으로 깔끔히 해제해 페달 터치 후 턴 감속이 잠기던 문제 제거(정적 `road` 속도제한 가속 유지 정책은 100% 보존)
    - `CarrotServ.get_effective_curve_lower_limit(sm)`을 추가해 **`carrot_man.py`(`vturn_speed`)와 `carrot_serv.py`(`vturn`/`route`) 양쪽 모두**에서 교차로 회전 의도(`atcType in ('turn left','turn right')` 또는 `modelV2.meta.desire in ('turnLeft','turnRight')`) 시에만 `45 km/h` 하한을 `AutoTurnControlSpeedTurn`으로 하향(일반 차선변경 중 오감속 차단)
    - 조향 정점 복원 감속 해제(Apex-Unwind): 피크 조향각 `≥ 60°` 후 `≤ 80%`로 풀리며 미래 요레이트가 동부호로 감소할 때 `"atc"`(`xDistToTurn ≤ 25 m`)와 `"vturn"` 감속만 부드럽게 해제(다음 턴 `"atc2"` 및 S-커브/보행자 재조향 안전 보존)
  - **90° 교차로 궤적 타이밍 보정 & `TurnPulse` (Design C)**:
    - 아이오닉 5 N 순정 ADASIS `0x4BF` 교차로 중심 기준 거리 특성을 실주행 로그로 실측해, 순정 CAN 턴 욕구 발동을 하이브리드 게이트(`우 26 m / 좌 25 m` 보장 폴백 + 비전 도로경계 코너 개방 감지 `우 ≤ 44 m / 좌 ≤ 40 m`)로 최적화해 교차로 40~50 m 전 조기 안쪽 꺾임·중앙선 침범 방지
    - 신호 대기·서행 진입 등 장시간 턴 대기 시 5.5초마다 2프레임(`0.10 s`) `TurnPulse`로 모델 턴 의도를 재점화(`auto_turn_signal` 갱신 이후 실행 + `요각 < 35°`, `|조향| < 45°`, `v_ego > 0.5 m/s` 가드로 깜박이 끊김 및 회전 중 조향 튐 방지)
  - **패키징 완성도**: `v5.0` 당시 `PATCHED_REL_FILES`를 23개 → 26개로 확장(`v6.0+`는 업스트림 `signal_road_policy.py` 채택으로 25개 + `REVERT_EXTRA_REL_FILES` 3개)해 `--revert` / `[패치 pull]` 원자성 100% 유지
- **`v4.9` 카본(`high`) 감사 안전·턴 보강 (`desire_helper.py`, `carstate.py`, `carrot_serv.py`, `blink_tbt.py`)**:
  - **턴 차로 위치 가드 역전·실선 포켓 우회 차단 (`N1`)**: `_atc_wrong_lane_turn`에서 BSD/측면차량 점유 시 `False`로 뒤집히던 `side.lane_change_available` 및 점선 전용 조건을 **기하학적 인접 동방향 차로 존재 여부(`side.lane_line_info_raw // 10 in (1, 3)` + `lane_available or edge_available` + `lane_width >= 2.6`)**로 교체해 차량이 있는 옆 회전 차로나 교차로 직전 30 m 백색 실선 포켓을 가로지르는 고속 오회전을 완전 차단(황색 중앙선 `2x` 제외, 수동 깜박이 유지)
  - **90° 턴 중간 보행자 양보 이탈 방지 (`N2`)**: `_peak_unwind`에 최소 누적 요각 바닥값(`≥ 45°` = `0.7854 rad`) 및 `math.isfinite(_steer_abs)` 가드 추가
  - **순정 CAN 교차로 통과 중 `atcType` 유지 (`N3`)**: `turn_info in (1, 2)`에 한해 노드 통과 후 `-25 m`까지 부호 있는 거리를 유지해 `PatchCanDistOffsetM >= 0`에서도 교차로 중간 이탈 없이 `DH_TURN_HOLD_NEW`가 매끄럽게 턴 해제를 제어(`TbtBlinker` 및 분기 `3, 4`는 기존 `> 0.0` 유지)
  - **외부 내비 고속도로 판정 일치 (`N4a`) & 동일 방향 연속 턴 래치 해제 (`N4b`)**: `carrot_serv.py`에서 외부 `carrotNavi` 활성 시 `roadcate in (0, 1)`을 `signal_road_policy`/`blink_source`와 일치시키고, `blink_tbt.py`에서 `cancel_reason == 'turn_started'` 상태의 `+30 m` 다음 턴 점프 시만 정상 리셋(운전자 거부 `driver` 하드 취소는 100% 보존)
- **`v4.8` 독립 감사 지적 결함 일괄 보강 (`apply_patch.py`, `blink_tbt.py`, `blink_source.py`, `desire_helper.py`, `dispatcher.py`)**:
  - **설정 JSON 중복 제거 및 스키마 고유성 검증 (`M1`)**: `SteerRatioHighSpeedRate` 4회 중복 주입 결함 제거, `by_name` 즉시 갱신, 기존 기기 중복 항목 자동 정리(self-healing) 및 `--check` 시 전체 파라미터 이름 고유성 검증 강제
  - **`TbtBlinker` 하드 취소 보존·재시도 예산·누적 유예 예산 (`M2`, `M3`, `m1`)**: `route_jump`가 운전자의 강제 거부(`hard=True`)를 소프트 취소로 덮어쓰지 못하도록 차단하고 활성 단계에서만 반응, 차선변경 중단(`interrupted`) 즉시 하드 취소 및 소프트 재무장 횟수 상한(분기당 최대 2회 / 핸들 터치 최대 3회) 적용, 지오메트리 순간 드롭 유예에 누적 예산(`0.25s/1.0s`) 추가 및 `canValid/steerFault/gear/vEgo`를 하드 안전 게이트로 승격
  - **90° 턴 해제 헤딩·피크 복귀 기반 보강 (`M4`, `m2`, `m3`)**: 단순 `125°` 고정 임계를 **누적 요각(`≥ 65°` = `1.1345 rad`) + 피크 대비 조향 복귀(`≤ 65~70%`) + 미래 요레이트 감소(`round(0.35/DT_MDL) = 7프레임`)**로 개선해 회전 중 조기 이탈을 막으면서도 넓은 90° 교차로(`76~120°`) 탈출 후 턴 욕구 고착을 방지; TBT 자동 깜박이(`_tbt_admitted`)가 `_atc_wrong_lane_turn` 가드를 우회하지 못하도록 차단(운전자 수동 레버는 유지)
  - **ATC ↔ `TbtBlinker` 거리 기준 1:1 정합 (`m4`) & 패키징 보강 (`m6`, `m7`)**: `blink_source.py`의 회전(`xTurnInfo 1,2`: 350m)·분기(`LC=1`: 2000m, `LC=2`: 1000m, 일반도로: `160~350m`) 거리를 `carrot_serv.py`와 완전 일치시키고, `dispatcher.py` 앵커 고유화 및 `--revert` 시 생성 코너레이더 DBC 2개 정리 추가
- **`v4.7` 고속 SR 배율 옵션 추가 (`SteerRatioHighSpeedRate`, `steer_ratio.py`, `controlsd.py`)**:
  - 당근웹 **조향 → 조향감 (`STEER_FEEL`)**에 **`고속 SR 배율(100)`** (`SteerRatioHighSpeedRate`, `50~150%`, 기본 `100%`) 옵션 추가
  - `40 km/h` 이상부터 `150 km/h`까지 선형적으로 SR 배율 적용 (`100%`: 변화 없음, 예: `120%` → `95 km/h` 1.1배 / `150 km/h` 1.2배, `108%` → `95 km/h` 1.04배 / `150 km/h` 1.08배) — 토크 제어기에서 `>100%` 설정 시 고속 직진 피드백 강성(`∝ 1/sR`)을 완화(-4~-7%)하는 동시에 지속 커브의 평형 조향각 요구량을 +4~+8% 보강(낮은 `CustomSR`의 고속 언더스티어 편향 완화)
- **`v4.6` 주행 개선 (`blink_tbt.py`, `blink_source.py`, `carrot_serv.py`, `desire_helper.py`)**:
  - **고속도로 감속/합류 차선 진입 보강**: 야간 감속차로 가드레일 구간(`edgeR=2.8~3.0m`, `laneWidth=2.40~2.48m`)에서 진입이 거부되던 임계를 `edge >= 2.65m` · `laneWidth > 2.35m`로 현실화하고, 0.20초 지오메트리 순간 드롭 그레이스 추가(BSD·후방·점선·전방 레이더 핵심 안전 게이트 100% 유지)
  - **`LinkClass=2`(고속화도로·IC/JC 연결로) 조기 차선변경 1,000m & 국도 좌/우회전 350m 확대**: 신호등 감지는 `LC=1`에서만 중단하도록 안전을 지키면서, IC/JC 램프 합류·진출 차선변경은 1,000m 전부터, 국도 턴 차로 확보 이동은 350m 전부터 시작
  - **턴 차선 위치 가드 & `TbtBlinker` 영구 잠금 해제**: 일시적 핸들 터치(`steeringPressed`) 후 4.0초 경과 시 자동 재무장(반대 깜박이·수동 취소 시에는 기존대로 영구 취소 유지), 35 km/h 이상에서 턴 방향 옆에 점선 주행차로가 남아 있을 때 순수 ATC 90도 턴 오발동 억제
  - **국도 90도 턴 중간 이탈 방지**: `desire_helper._check_desire_state` 조기 턴 취소 각도를 `80° → 125°` + `0.35초` 복원 확인으로 보정해 회전 도중 `desire=none`으로 풀리는 현상 제거
- **`v4.5.1` 긴급 수정 (`mici/onroad/model_renderer.py`)**:
  - 실차 온로드 진입 직후 `cereal.messaging.SubMaster`에 `"controlsState" in sm` 멤버십 검사를 호출할 때 `__contains__` 미구현으로 `KeyError: 0`이 발생해 UI가 반복 크래시하던 결함을 `getattr(sm, "valid", {}).get("controlsState", False)`로 수정
- **클러스터·HUD 레이더 주변차량 6슬롯 보강 (`hyundaicanfd.py`, `PatchCanClusterRadarObjects`)**:
  - `CCNC_0x162` / `ADRV_0x1ea`의 빈 전방 2번(`FF_ALT`, 최대 150m) 및 좌/우전방(`LF`/`RF`, 최대 120m, 실차 양수 횡거리 `[1.3..4.5m]` 인코딩 준수) 슬롯을 오픈파일럿 레이더(`leadLeft/leadsLeft`, `leadRight/leadsRight`, `leadTwo/leadsCenter`)로 보강
  - 비상 백업용 **3단 선택 모드 (`0: OFF 순정 백업 / 1: Auto 빈 슬롯 보강[기본] / 2: ON 레이더 우선`)** 지원 — 당근웹 `패치(실험)` 탭에서 재부팅 없이 1초 내 즉시 전환 가능
- **콤마 4(`mici`) 레인모드 / 레인리스 모드 색상 구분 (`mici/onroad/model_renderer.py`, `mici/onroad/hud_renderer.py`)**:
  - 주행 중 `controlsState.activeLaneLine`에 따라 중앙 주행 경로 색상을 **레인모드 = 선명한 시안-블루(타력/비활성 스로틀 시 연한 아이스블루)** vs **레인리스 모드 = 기존 초록색(비활성 스로틀 시 흰회색)**으로 즉시 구분 표시 (`OverlayLayer` 캐시 키에 `activeLaneLine` 반영으로 지연 없는 즉각 전환, 실험모드 가속 그라데이션 보존)
  - Clean HUD 좌하단 속도 카드 상단 여백(`x: 10..88, y: 82..104`)에 **`레인모드`(파랑) / `레인리스`(초록)** 초소형 모드 배지 추가 (비중첩 배치, 미개입 시 차분한 회색)
- **고속도로 2,000 m 자동 깜박이 및 TBT 안정화 (`signal_road_policy.py`, `blink_tbt.py`, `desire_helper.py`)**:
  - `carrot_navi` 데몬이 빈 하트비트(`connected=False`)를 발행할 때도 `carState.vehicleNaviLinkClass == 1` 폴백을 정상 사용해 고속도로 2,000 m 구간 자동 깜박이가 500 m로 잘리던 버그 수정
  - `blink_tbt.py` 바깥쪽 차선 확률(`laneLineProbs[0]`/`[3]`) 기준을 `> 0.25` (또는 `roadEdge >= 3.2 m`)로 보정해 0.2초 단위 확인 타이머 리셋 제거(인접 경계선 `> 0.50`, 점선 `(10, 15, 30, 35)`, BSD/후방 15 m/전방 레이더는 엄격 유지)
  - 이미 끝차로(`_is_last_lane`)이거나 실선/황색선 구간에서는 순수 ATC `preLaneChange` 화살표 및 알림을 억제해 "화살표는 뜨는데 차가 안 움직이는" 현상 해소(점선/감속차로 진입 시 즉시 자동 재무장)
  - 사전 깜박이 예고 `1.0초` 정합 및 고속도로 분기 상한속도 `80 km/h` (v8.0+부터 업스트림 `VehicleNaviAtcHighwaySpeed` 통합 + `v8.0.1` 완만 램프 곡률 상향 덮어쓰기 방지 캡 적용)
- `generator/hyundai/hyundai_canfd.dbc` + `hyundai_canfd_generated.dbc`: Ioniq 5 N 고속도로 램프 곡률(`0x4DC`, path=9)·램프 세그먼트(`0x4C1`, 예비) 추가 (scons DBC 재생성 안전 + 동적 `name_to_msg` 가드)
- `car.capnp`: `CarState` 순정 CAN 보강 필드 4개(`@150~@153`: `vehicleNaviTurnNextLanes`, `vehicleNaviSegmentSpeedLimit`, `tbtLeftRearBlocked`, `vehicleNaviLinkClass`) 추가 (업스트림 `@133~@149` 공존 및 번호 충돌 자동 사전 검사 포함)
- `params_keys.h` + `carrot_settings.json`: 당근웹 설정 **`패치(실험)`** (`PATCH_EXP`), 22개 개인 제어 항목(21 `PatchCan*` + `SteerRatioHighSpeedRate`)
  - **순정 CAN 보강 (4)**: `PatchCanAtcEnable`, `PatchCanLeftAtcAutoLc`, `PatchCanArterialForkAngle`, `PatchCanLowSpeedManualTurn`
  - **고속도로 NOO·램프 (4)**: `PatchCanHighwayNooEnable`, `PatchCanHwExitLcDist`(2000m), `PatchCanRamp4dcEnable`, `PatchCanNooArmDist`(600m) *(분기 상한속도는 업스트림 `VehicleNaviAtcHighwaySpeed` 사용)*
  - **고속도로 안전 자동 추월 (5)**: `PatchCanAutoOvertakeEnable`, `PatchCanAutoOvertakeReturn`, `PatchCanOvertakeMinSpeed`(70), `PatchCanOvertakeSpeedDiff`(15), `PatchCanOvertakeBlockDist`(2000m)
  - **조향·안전거리·클러스터·UI 튜닝 (9)**: `PatchCanSideSafeGapSec`(0.9s), `PatchCanNonHighwayCurve`(기본 OFF), `PatchCanDistOffsetM`, `SteerRatioHighSpeedRate`(100 유지 권장), `PatchCanTanhFrictionScale`, `PatchCanClusterDashedLine`(기본 ON), `PatchCanClusterRadarObjects`(0:OFF/1:Auto/2:ON), `PatchCanClusterRadarMaxDist`(60m), `PatchCanCleanMiciHud`(기본 ON)
- **직선 유령 브레이킹 제거 (`carstate.py`)**:
  - `0x4BA ptype=16 (v0=3, v1=11)` 구간 속성의 목적지 정지(`xTurnInfo=7`) 오발동 완전 제거 (`PatchCanDestStopEnable=0`)
  - `PatchCanNonHighwayCurve` 기본 OFF 전환 + ON 시에도 `LinkClass=5` 국도는 `<= 55 km/h` 급커브에만 제한 작동
- **차선변경 5중 안전게이트 + Ioniq 5 N 점선 코드 수정 (`atc_gap.py`, `side_state.py`, `carstate.py`, `desire_helper.py`, `blink_tbt.py`)**:
  - 아이오닉 5 N `CAM_0x362` 실출력 코드(`10` 백색 점선 / `30` 청색 점선)와 `15/35`를 모두 허용 `(10, 15, 30, 35)`하고 백색·황색·청색 실선(`11/12/14/2x/31/34`) 100% 차단
  - 측전방 안전거리 `max(12 m, v_ego × 0.9 s)` + 전방 코너 레이더 체크, `0x162`/`0x1EA` 후방 15 m + OEM 도플러 BSD(`0x1BA`/`0x1E5`), **SPAS 깜박이 1.0초 사전 예고 의무화**
- **클러스터·HUD 차선 종류 구분 & 콤마 4 UI 정돈 (`hyundaicanfd.py`, `mici/onroad/hud_renderer.py`, `mici/onroad/model_renderer.py`)**:
  - `CAR.HYUNDAI_IONIQ_5_N`을 `NON_DBC_CLUSTER_VALUE_CARS`/`DASHED_LANE_CARS`에 편입해 순정 클러스터 & HUD(`CcncClusterDisplay=1`)에 초록 점선(`10`)·백색 점선(`8`)·백색 실선(`2`)·황색/BSD 주황 실선(`4`)·미감지(`14`) 구분 표시 + C4 버스전용차선(`3x`) 하늘색 렌더링
  - 콤마 4(`mici`) 하단 물결 무늬(`speed_bg.png`) 제거, 속도/SET/기어/간격/`vNAVI`/타깃 속도·커브 배지 비중첩 정렬, 상단 디버그 잔상 제거, 우상단 `[L / R]` 실시간 차선 종류 배지 추가
- `server/features/tools/{actions,dispatcher}.py`, `web/index.html`, `web/js/patch_pull.js`: `repo_lock` 보호 + 업그레이드 시 자동 `--revert → --check → apply` 당근웹 `[패치 pull]` 버튼
