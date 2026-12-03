# CarrotPilot Ioniq 5 N (2024, ccNC CAN-FD) 순정 CAN ATC / NOO 별도 패치 저장소

현대 아이오닉 5 N (2024년식, ccNC CAN-FD) 차량의 순정 내비게이션 ADASIS v2 CAN 스트림(`0x4A3`, `0x4B4`, `0x4B9`, `0x4BA`, `0x4BE`, `0x4BF`, `0x4C1`, `0x4DC`)을 활용하여, 외부 내비 앱 없이도 당근파일럿(`ajouatom/openpilot` `carrot-wip`)에서 **ATC(자동 회전/차로변경 제어)** 및 **NOO(고속도로 IC/JC 분기 및 램프 커브 감속)**를 구동하는 모듈형 패치입니다.

## 동작 방식 (당근파일럿 업데이트와 충돌 없는 2중 Git Pull 구조)
1. **당근웹 `[git pull]`**: 기존과 동일하게 `ajouatom/openpilot` (`carrot-wip`) 업스트림을 `git reset --hard && git merge --ff-only`로 충돌 없이 깨끗하게 가져오며, 완료 직후 전체 패치 자동 재적용을 시도합니다(업스트림 구조 변경 시 `[패치 pull]` UI 훅만 안전하게 유지).
2. **당근웹 `[패치 pull]`**: 본 별도 패치 저장소(`/data/carrot_patch`)를 `git pull`한 뒤, 앵커·스키마 충돌 사전 검증(`--check`) → 패치 적용 → Python/JSON 문법 검증(`py_compile`) → `prebuilt` 마커 정리까지 원클릭으로 수행합니다. 오류 시 자동 롤백됩니다. (전체 패치 적용 후 C++ 파라미터/스키마 반영을 위해 **재부팅 1회 필요**)

## 최초 1회 설치 (Comma 4 터미널)
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Golgory/carrot-ioniq5n-patch/main/install_on_comma.sh)
```

## 포함 패치 내역 (`v3`)
- `generator/hyundai/hyundai_canfd.dbc` + `hyundai_canfd_generated.dbc`: Ioniq 5 N 고속도로 램프 곡률(`0x4DC`, path=9)·램프 세그먼트(`0x4C1`, 예비) 추가 (scons DBC 재생성 시에도 안전 + 동적 `name_to_msg` 가드)
- `car.capnp`: `CarState` 순정 CAN 회전/분기/목적지 필드(`@133~@140`) 추가 (업스트림 번호 충돌 자동 사전 검사 포함)
- `params_keys.h` + `carrot_settings.json`: 당근웹 설정 대분류에 **5번째 탭 `패치(실험)`** 신설 (`주행 제어 · 차량·하드웨어 · 화면 표시 · 시스템 · 패치(실험)`), 3개 소그룹 11개 실시간 ON/OFF·숫자 제어 항목 추가
  - **순정 CAN ATC (5)**: `PatchCanAtcEnable`, `PatchCanCityTurnEnable`, `PatchCanTurnMinAngle`, `PatchCanArterialForkAngle`, `PatchCanDestStopEnable`
  - **고속도로 NOO·램프 (4)**: `PatchCanHighwayNooEnable`, `PatchCanRamp4dcEnable`, `PatchCanNooForkMaxSpeed`, `PatchCanNooArmDist`
  - **커브·안전 튜닝 (2)**: `PatchCanNonHighwayCurve`, `PatchCanDistOffsetM`
- `carstate.py`: `0x4B9` 후행 `0xFF*8` 패딩 필터링, 희소 `0x4B9` 600초 경로 유지(`0x4B4` 연동), `0x4BA/0x4B9/0x4BF` 타임스탬프 중복 방지 + `vl_all` 버스트 처리, `0x4BF` 주경로(`0xA9`) vs 분기 서브패스(`0x49/0x01`) 고속도로 우선 분류, `0x4DC` 램프 커브 수신, 국도(`LinkClass=5`) 커브 허용, `0x4BA ptype=16` 목적지 거리 파싱
- `carrot_serv.py`: 외부 내비 미연결 시 순정 CAN 회전 큐 → `xTurnInfo` / `xDistToTurn` / `atcType` 브리지 (HUD 제한속도 `nRoadLimitSpeed` 보존, `atc_desired` 전용 분기 상한속도 적용, 1 Hz 파라미터 캐시)
- `server/features/tools/{actions,dispatcher}.py`, `web/index.html`, `web/js/patch_pull.js`: `repo_lock` 보호가 적용된 당근웹 `git pull` 옆 `[패치 pull]` 버튼 추가
