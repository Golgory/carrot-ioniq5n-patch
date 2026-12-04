# Ioniq 5 N CarrotPilot Pure-CAN ATC / NOO 프로젝트 메모리 & 인수인계 문서

- **최종 갱신일**: 2026-12-04 (`0000047d~00000481` 오후 138.10 km / 198세그먼트 실주행 검증 기반 `v4.3` 작성)
- **작업 중 버전**: `PATCH_VERSION = "2026.12.04-ioniq5n-v4.3"` (`v4.2` 실차 배포 커밋 `6b60162` 기반)
- **핵심 변경 (`v4.2 → v4.3`)**:
  - **고속도로 2,000 m 자동 깜박이 복구 (`signal_road_policy.py`)**: `carrot_navi` 데몬 빈 하트비트(`alive=True, connected=False`)에서 `carState.vehicleNaviLinkClass == 1` 폴백이 우회되던 버그 수정 → `1,996 m ~ 501 m` 구간 자동 깜박이 정상 작동
  - **TBT 확인 타이머 깜박임 리셋 제거 (`tools/jetlink/blink_tbt.py`)**: `side_geometry_ok()`의 먼 바깥 경계선 확률(`laneLineProbs[0]/[3]`)을 `> 0.25` 또는 `roadEdges >= 3.2 m`로 완화(경계선 `> 0.50` · `roadEdges >= 2.5 m` · 점선 `(10, 15, 30, 35)` · BSD/후방/전방 레이더는 엄격 유지)
  - **끝차로/실선 유령 화살표 억제 & 예고 1.0초 정합 (`desire_helper.py`)**: 순수 ATC에서 `_is_last_lane(side)` 또는 비점선일 때 `preLaneChange` 화살표 억제(수동 깜박이·교차로 회전·진행 중 차선변경 무영향, 점선 감속차로 등장 시 자동 재무장) + 사전 깜박이 예고 `1.2s → 1.0s`
  - **고속도로 분기 기본 상한속도**: `PatchCanNooForkMaxSpeed` 기본값 `70 → 80 km/h`
  - **실차 안전 검증 튜닝 (`192.168.45.39`)**: `LateralTorqueCustom=0` (`override.toml`·실차 학습 `[3.17, 0.097]` 사용), `CustomSteerDeltaUp=4` (`safety_hyundai_canfd.h` `max_rt_delta=112` 이내 `25×4=100`), `AutoCurveSpeedFactor=75` (`2.53 m/s²`), `AutoCurveSpeedLowerLimit=45`, `VehicleNaviCurveSpeedFactor=115`, `PatchCanNooForkMaxSpeed=80`
- **핵심 변경 (`v4.1 → v4.2`)**:
  - **직선 유령 브레이킹 제거**: `0x4BA ptype=16 (v0=3, v1=11)` → `xTurnInfo=7` 목적지 정지 오발동 완전 제거(`PatchCanDestStopEnable=0`), `PatchCanNonHighwayCurve` 기본 OFF(`0`) 및 `LinkClass=5` `<= 55 km/h` 급커브 전용 필터 추가
  - **아이오닉 5 N 실제 점선 코드 수정**: `CAM_0x362` 실측값(`10` 백색 점선/`30` 청색 점선, `15/35` 0건)을 반영해 `desire_helper.py`·`blink_tbt.py` 점선 게이트를 `(10, 15, 30, 35)`로 교정
  - **클러스터·HUD 차선 종류 표시 (`hyundaicanfd.py`)**: `CAR.HYUNDAI_IONIQ_5_N`을 `NON_DBC_CLUSTER_VALUE_CARS`/`DASHED_LANE_CARS`에 추가하고 `PatchCanClusterDashedLine=1`에서 점선(`8/10`)·백색 실선(`2`)·황색/BSD(`4`) 구분 출력
  - **Comma 4 (`mici`) 화면 정돈 (`hud_renderer.py`, `model_renderer.py`)**: `PatchCanCleanMiciHud=1`에서 `speed_bg.png` 물결 무늬 제거, 속도/SET/기어/간격/`vNAVI` 카드화, 우측 타깃·커브 배지 수직 정렬, 디버그 텍스트 잔상(`shadow_offset=8→1.5`) 제거, 우상단 `[L / R]` 차선 배지 추가, 버스전용차선(`3x`) 하늘색 렌더링
  - 당근웹 `패치(실험)` 4개 소그룹 **21개** 실시간 제어 항목
- **다음 단계**: **카본(높음) 제로트러스트 검증 → GitHub 푸시 & `192.168.0.61` 배포**

---

## 1. 차량·기기·저장소 환경 정보

| 항목 | 상세 정보 |
| :--- | :--- |
| **차량** | 2024 현대 아이오닉 5 N (`HYUNDAI_IONIQ_5_N`, ccNC CAN-FD, HDA II, `hyundai_m` 하네스) |
| **기기 / 네트워크** | Comma 4 (`mici`), Wi-Fi IP `192.168.0.61` (당근웹 `:7000`, SSH `:22`, Web Terminal PTY `/ws/terminal_pty`) |
| **기반 오픈파일럿** | `ajouatom/openpilot` 브랜치 `carrot-wip`, 기준 커밋 `66a728aee7393cac5cf8188ecb82279dfb8aa0ae` |
| **GitHub 별도 패치 저장소** | `https://github.com/Golgory/carrot-ioniq5n-patch` (Public, `main`, Unix LF) |
| **GitHub 업스트림 포크** | `https://github.com/Golgory/openpilot` |
| **로컬 패치 패키지** | `C:\Users\golgo\Desktop\Ai Work\개인 사용\Utility\carrot-ioniq5n-patch\` (`apply_patch.py`, `install_on_comma.sh`, `README.md`) |
| **Comma 4 설치 경로** | `/data/carrot_patch` (별도 Git 클론), 패치 대상 `/data/openpilot` (10개 파일 수정 + `web/js/patch_pull.js`) |

### 실차 검증 완료 CAN 하드웨어 구성 (`0000046d` 로그 실측)
- **순정 내비 ADASIS v2 (Bus 0 ECAN, 8 bytes)**:
  - `0x4A3` (`HDA_INFO_4A3`): `LinkClass` (`1`=고속도로, `2`=IC, `3`=JC, `5`=국도/간선, `0`=시내), `Frwinfo`, `SPEED_LIMIT`, `TollExist`, `TunnelExist`
  - `0x4B4` (`NEW_MSG_4B4`, POSITION): 1~10 Hz 상시 송신 (경로 생존 판정 기준)
  - `0x4B9` (`NEW_MSG_4B9`, SEGMENT): `calculated_route` (`1`=안내, `0`=MPP, `2`=리셋), `path_index=8`, FOW/차로수, Byte3 상위 5비트 세그먼트 제한속도. **주의: 유효 버스트 ~80 ms 후 `0xFF*8` 패딩 3프레임 송신 + 최장 300.6초 희소 무수신 구간 존재**
  - `0x4BA` (`NEW_MSG_4BA`, PROSHORT): `ptype=1` 주경로 곡률, `ptype=16 (v0=3, v1=11)` 목적지 잔여거리(`<4000 m`), `v0=1/2` 분기/합류 테이퍼
  - `0x4BF` (`NEW_MSG_4BF`, STUB): `spf=0, btype=0xA9` 주경로(MPP) 회전각(`*1.40625°`)·FOW(`2`=본선, `3`=JC램프, `5`=IC램프, `7`=휴게소/톨 램프)·최대 `2000 m` 전방 예고; `spf=1, btype=0x49/0x01` 분기/합류 서브패스
  - `0x4DC` (`1244`, `NEW_MSG_4DC`, 신규 발굴): 고속도로 램프 곡률 (`PROSHORT`, `path_index=9`, `ptype=1`)
  - `0x4C1` (`1217`, `NEW_MSG_4C1`, 신규 발굴): 고속도로 램프 세그먼트 (`path_index=9`, 예비)
- **차선변경·안전 센서 & 깜박이 하드웨어 (실차 확인 완료)**:
  - **SPAS 깜박이 킥 (`CanfdBlinkerKick`) 규격 100% 일치**: Bus 0 `0x165(24B)`, `0x16A(32B)`, `0x3C1(8B)`
  - **측후방 BSD & 후방 거리**: Bus 2 `0x1BA(24B)`(좌·우 BSD), `0x162(32B)`(`CCNC_0x162`), `0x1EA(32B)`(`ADRV_0x1ea`) *(참고: 후방 감지 거리는 `24.9 m`에서 포화)*
  - **전방 레이더**: `radarState.leadOne`, `leadLeft`, `leadRight`, `leadsLeft`, `leadsRight`

---

## 2. `v3` 패치 핵심 구조 및 반드시 유지해야 할 안전 불변식

1. **DBC 이중 패치 + 동적 가드**: `generator/hyundai/hyundai_canfd.dbc`와 `hyundai_canfd_generated.dbc` 양쪽에 ID 중복 검사 후 `1217`/`1244` 추가 + `carstate.py`에서 `parser.dbc.name_to_msg` 확인 후 등록(scons 재생성 시 `card` 크래시 원천 차단).
2. **`0x4B9` 라이프사이클 처리**:
   - `empty_wrapped_segment`: 전 차종에서 `0xFF*8` 패딩 무시 (`[IONIQ5N_FF_PADDING]`)
   - 희소 타임아웃 확장: `self.vehicleNaviSegment4b9Seen and position_recent` 시 600초 유지 (`[IONIQ5N_SPARSE_4B9_ROUTE]`, `[IONIQ5N_SPARSE_4B9_TIMEOUT]`), `0x4B4` 두절 시 1.01초 내 안전 해제
3. **타임스탬프 중복 방지 + `vl_all` 버스트**: `vehicleNaviExt4baTimestamp`/`4b9Timestamp`/`4bfTimestamp`로 100 Hz 중복 소비 차단, `0x4BF` 멀티프레임 버스트(`vl_all`) 전수 처리.
4. **고속도로 분기 우선 분류**: `_navi_classify_mpp_stub`에서 고속도로 본선→램프(`FOW 3,5,7`) 분기를 `PatchCanTurnMinAngle`보다 먼저 평가 + `_navi_add_turn`에서 `is_hw_exit` 보호.
5. **`carrot_serv.py` `nRoadLimitSpeed` 무오염**: 분기 상한속도(`PatchCanNooForkMaxSpeed`)는 `nRoadLimitSpeed`에 덮어쓰지 않고 `update_auto_turn()` 직후 `atc_desired`에만 적용(`start_fork_dist=350 m` 및 HUD 제한속도 보존).
6. **2중 Git Pull & 5번째 설정 탭 `패치(실험)`**:
   - 당근웹 `[git pull]` 완료 후 전체 패치 자동 재적용(실패 시 `--ui-only` 폴백), `[패치 pull]`은 `_needs_repo_lock` 보호.
   - `carrot_settings.json` 5번째 대분류 `패치(실험)` (`PATCH_EXP`) + `params_keys.h` 11개 `PatchCan*` 파라미터 실시간 연동.

### Comma 4 현재 주요 설정 스냅샷 (실주행 전)
- `AutoTurnControl = 2` (차선변경·턴+속도)
- `AutoTurnControlRightLaneChange = 0` (미활성)
- `LaneChangeNeedTorque = 0` (즉시 차선변경)
- `LaneChangeBsd = 0` (BSD 검출 시 토크 허용)
- `TrafficLightDetectMode = 2` (신호정지/출발 모두 ON)
- `CanfdBlinkerKick = 0`, `AutoBlinkerControl = 0` (SPAS 자동 깜박이 아직 OFF)
- `VehicleNaviCurveControl = 1`, `VehicleNaviRampCurveControl = 1`
- `PatchCan*` 11개 항목: 전부 기본값 (`Atc=1, CityTurn=1, TurnMinAngle=35°, ArterialForkAngle=28°, DestStop=1, HighwayNoo=1, Ramp4dc=1, NooForkMaxSpeed=70km/h, NooArmDist=600m, NonHighwayCurve=1, DistOffsetM=0m`)

---

## 3. 실주행 후 점검 및 세부 튜닝 체크리스트

주행 완료 후 `192.168.0.61:7000`에서 새 주행 로그를 내려받아 아래 항목을 우선 분석·튜닝 예정:
1. **교차로 회전 타이밍**: 실제 회전 지점 대비 `xDistToTurn` 오차 확인 → `PatchCanDistOffsetM` (`-30..+30 m`) 보정값 도출.
2. **고속도로 IC/JC 분기 및 `0x4DC` 램프 감속 체감**: 감속 시작 시점(`PatchCanNooArmDist`) 및 분기 상한(`PatchCanNooForkMaxSpeed`) 적정성, 통과 IC 무오탐 재확인.
3. **국도·간선(`LinkClass=5`) 커브 감속 체감**: 과감속/부족 구간 여부 확인.
4. **신호등 정지·출발 (`TrafficLightDetectMode=2`)**: 앞차 없는 교차로에서 정지선 위치(`TrafficStopDistanceAdjust`) 및 한국 4구/좌회전 화살표 신호 오동작 여부 확인.

---

## 4. `v4` 확장 기능 로드맵 (사용자 검토 요청 항목)

1. **고속도로 분기 2 km 조기 자동 차선 변경**:
   - `0x4BF` 2,000 m 예고 + `LinkClass=1` 연동으로 분기 `2,000 m` 이내 진입 시 진출 방향 끝차로까지 한 차로씩 안전하게 선제 이동.
   - 필요 시 `CanfdBlinkerKick`(SPAS 자동 깜박이) 연동 및 좌측 분기(`fork left`) 다중 안전게이트 자동화 옵션 검토.
2. **안전 우선 고속도로 자동 추월 (Auto Overtake)**:
   - **고속도로 분기 `≤ 2,000 m` 시 자동 추월 원천 금지(Veto)** + 진출 차로 복귀 우선.
   - **5중 사전 안전 게이트**: 좌측 BSD(`0x1BA`, 2초 홀드) + 좌측 후방 거리(`0x162`/`0x1EA` `≥ 20 m`) + 좌전방 레이더(`leadLeft`/`leadsLeft` TTC) + **깜박이 1.5~2.0초 사전 점등** + 진행 중 BSD/조향 개입 시 즉시 복귀(Abort).
   - 후방 감지 포화(`24.9 m`) 한계 고려: `패치(실험)`에 **운전자 컨펌 모드 vs 완전 자동 모드**, 금지 거리(`2000 m`), 속도차 기준, 추월 후 자동 복귀 ON/OFF 제공.
3. **신호등 감지 고도화(선택)**:
   - 실주행에서 E2E 단독 신호등 인식 한계가 확인될 경우, 전방 카메라 경량 ONNX 신호등 인식 → `carrot_serv.py` `traffic_state` / `signal_start_guard` 연동 검토.
