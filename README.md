# CarrotPilot Ioniq 5 N (2024, ccNC CAN-FD) 순정 CAN ATC / NOO 별도 패치 저장소

현대 아이오닉 5 N (2024년식, ccNC CAN-FD) 차량의 순정 내비게이션 ADASIS v2 CAN 스트림(`0x4A3`, `0x4B4`, `0x4B9`, `0x4BA`, `0x4BE`, `0x4BF`, `0x4C1`, `0x4DC`)을 활용하여, 외부 내비 앱 없이도 당근파일럿(`ajouatom/openpilot` `carrot-wip`)에서 **ATC(자동 회전/차로변경 제어)** 및 **NOO(고속도로 IC/JC 분기 및 램프 커브 감속)**를 구동하는 모듈형 패치입니다.

## 동작 방식 (당근파일럿 업데이트와 충돌 없는 2중 Git Pull 구조)
1. **당근웹 `[git pull]`**: 기존과 동일하게 `ajouatom/openpilot` (`carrot-wip`) 업스트림을 `git reset --hard && git merge --ff-only`로 충돌 없이 깨끗하게 가져오며, 완료 직후 전체 패치 자동 재적용을 시도합니다(업스트림 구조 변경 시 `[패치 pull]` UI 훅만 안전하게 유지).
2. **당근웹 `[패치 pull]`**: 본 별도 패치 저장소(`/data/carrot_patch`)를 `git pull`한 뒤, 앵커·스키마 충돌 사전 검증(`--check`) → 패치 적용 → Python/JSON 문법 검증(`py_compile`) → `prebuilt` 마커 정리까지 원클릭으로 수행합니다. 오류 시 자동 롤백됩니다. (전체 패치 적용 후 C++ 파라미터/스키마 반영을 위해 **재부팅 1회 필요**)

## 최초 1회 설치 (Comma 4 터미널)
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Golgory/carrot-ioniq5n-patch/main/install_on_comma.sh)
```

## 포함 패치 내역 (`v4`)
- `generator/hyundai/hyundai_canfd.dbc` + `hyundai_canfd_generated.dbc`: Ioniq 5 N 고속도로 램프 곡률(`0x4DC`, path=9)·램프 세그먼트(`0x4C1`, 예비) 추가 (scons DBC 재생성 안전 + 동적 `name_to_msg` 가드)
- `car.capnp`: `CarState` 순정 CAN 회전/분기/목적지/좌후방/링크클래스 필드(`@133~@142`) 추가 (업스트림 번호 충돌 자동 사전 검사 포함)
- `params_keys.h` + `carrot_settings.json`: 당근웹 설정 대분류 5번째 탭 **`패치(실험)`** (`PATCH_EXP`), 4개 소그룹 **19개** 실시간 ON/OFF·숫자 제어 항목
  - **순정 CAN ATC (6)**: `PatchCanAtcEnable`, `PatchCanCityTurnEnable`, `PatchCanLeftAtcAutoLc`, `PatchCanTurnMinAngle`, `PatchCanArterialForkAngle`, `PatchCanDestStopEnable`
  - **고속도로 NOO·램프 (5)**: `PatchCanHighwayNooEnable`, `PatchCanHwExitLcDist`(2000m), `PatchCanRamp4dcEnable`, `PatchCanNooForkMaxSpeed`, `PatchCanNooArmDist`
  - **고속도로 안전 자동 추월 (5)**: `PatchCanAutoOvertakeEnable`, `PatchCanAutoOvertakeReturn`, `PatchCanOvertakeMinSpeed`(70), `PatchCanOvertakeSpeedDiff`(15), `PatchCanOvertakeBlockDist`(2000m)
  - **커브·안전 튜닝 (3)**: `PatchCanSideSafeGapSec`(0.9s), `PatchCanNonHighwayCurve`, `PatchCanDistOffsetM`
- **차선변경 5중 안전게이트 (`atc_gap.py`, `side_state.py`, `carstate.py`, `desire_helper.py`)**:
  - 측전방 안전거리 `5.0 m → max(12 m, v_ego × 0.9 s)`(60 km/h 15 m, 100 km/h 25 m) + 전방 코너 레이더 체크
  - `0x162`/`0x1EA` 실측 가능 구간 후방 15 m 거리 + OEM 도플러 BSD(`0x1BA`/`0x1E5`)를 좌·우(`tbtLeftRearBlocked` / `tbtRightRearBlocked`) 양쪽 적용 (Ioniq 5 N 19.9 m/20.0 m 포화 과차단 회피)
  - 실선(백색 실선·황색 실선) 침범 및 깜박이 없는 자동 차선변경 우회 경로 봉쇄 + **SPAS 깜박이 1.2초 사전 예고 의무화**
- **좌회전·좌측 분기 완전 지원 + 고속도로 2 km 조기 진출 + 안전 자동 추월 (`tbt_signal.py`, `hyundai_kick.py`, `signal_road_policy.py`, `blink_tbt.py`, `blink_source.py`, `carrot_serv.py`)**:
  - 좌·우 대칭 TBT 자동 차선변경 & SPAS 깜박이 출력(`CanfdBlinkerKick`) 지원
  - 순정 CAN `LinkClass=1` 고속도로 판정 연동으로 분기 `2,000 m` 전방부터 진출 차로 선제 이동 (감속은 `600 m` 이내만 작동)
  - 고속도로 본선 5중 안전게이트 자동 추월 + **분기 `2,000 m` 이내 추월 원천 금지(Veto)** + 추월 후 우측 차로 안전 복귀
- `server/features/tools/{actions,dispatcher}.py`, `web/index.html`, `web/js/patch_pull.js`: `repo_lock` 보호 + 업그레이드 시 자동 `--revert → --check → apply` 당근웹 `[패치 pull]` 버튼
