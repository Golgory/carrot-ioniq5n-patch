# CarrotPilot 아이오닉 5 N 패치 (`v8.5`)

현대 아이오닉 5 N(2024년식, ccNC CAN-FD)을 위한 당근파일럿(`ajouatom/openpilot`, `carrot-wip`) 추가 패치입니다. 외부 내비 앱 없이 **차량 순정 내비게이션 신호**로 차로변경·분기·회전 안내를 따라가고, 이 차에 맞게 조향·감속·화면을 다듬습니다.

| 항목 | 내용 |
| :--- | :--- |
| 현재 버전 | **`v8.5`** (2026-12-27) |
| 기준 당근파일럿 | `carrot-wip` 커밋 `ebd5b1a5`, AGNOS `20.8-carrot-bt1` |
| 대상 | 2024 아이오닉 5 N(HDA II, 토크 조향), Comma 4 |
| 검증 상태 | 모의 계산, 저장된 주행 로그, 콤마에서의 시험으로 확인. `v8.4`까지의 주행 코드는 129 km를 달려 나빠진 점이 없음을 확인. 새 당근파일럿과 합친 `v8.5`는 **실주행 확인 전** |

> 운전 보조 기능입니다. 언제든 직접 운전할 수 있도록 핸들과 도로를 계속 보고 있어야 합니다. 다른 차종에는 맞지 않습니다.

## `v8.5`에서 바뀐 것
- **당근파일럿 최신 버전(`ebd5b1a5`, 2026-12-27)에 맞췄습니다.** 이전 기준보다 커밋 72개가 새로 들어갑니다. 패치의 조향·속도·화면 동작은 `v8.4`와 같습니다.
- **새 당근파일럿의 `모던` 주행 화면과 `모던` 당근웹에는 이 패치가 들어 있지 않습니다.** 새 버전은 처음 부팅할 때 두 가지를 모두 `모던`으로 바꿉니다. 아래 [화면 설정](#화면-설정-모던과-기존)대로 기존 화면을 고르세요.
- 새 당근파일럿이 가져온 것: 14~79 km/h에서 앞차와 가까워질 때 조금 더 일찍 감속(최대 0.45 m/s² 추가), 멈칫한 뒤에 남은 오래된 조향·제동 명령을 버리는 판다 펌웨어.

## 화면 설정: `모던`과 기존
| 설정(당근웹 `설정 > 화면`) | 이름 | 이 패치를 쓰려면 |
| :--- | :--- | :--- |
| 온로드 그래픽 | `CarrotUiRenderer` | `0`(기존) |
| 당근웹 선택 | `CarrotWebMode` | `0`(기존) |

바꾼 뒤 재부팅해야 적용됩니다. `모던`으로 두어도 조향·속도 기능은 그대로 동작하지만 다음이 달라집니다.
- **`모던` 주행 화면**: 표시값 5개와 전체 화면 배치가 나오지 않습니다.
- **`모던` 당근웹**: `[패치 pull]`과 차로 중앙 추천값이 없고, 설정 백업에 패치 설정이 빠집니다. **여기서 당근파일럿을 업데이트하면 패치가 지워집니다.**

당근웹의 `설정 초기화`는 두 값을 `1`(`모던`)로 바꿉니다. 초기화한 뒤에는 다시 `0`으로 고치세요.

## 주행 화면 표시값
기존 주행 화면은 액정 전체를 씁니다. 초록 원(주행 신뢰도)은 위치·크기·색 그대로 글자 뒤에 있습니다. 값마다 스위치가 있어 따로 켜고 끌 수 있고(기본 ON), 스위치는 당근웹 `설정 > 패치(실험) > 화면 표시 항목` 한 페이지에 모여 있습니다. 바꾸면 2초 안에 화면에 반영됩니다.

| 표시 | 예 | 뜻 | 설정 이름 |
| :--- | :--- | :--- | :--- |
| 차로 | `좌 4cm` | 차로 한가운데에서 벗어난 거리. 양쪽 차선이 뚜렷할 때만 표시 | `PatchCanHudLane` |
| 보정 | `+2cm` | `PathOffset`에 넣을 추천값. 카메라가 본 차선 기준이라 카메라가 치우쳐 있으면 실제 중앙과 다를 수 있음. 10분을 재기 전에는 잰 시간 `4/10분` | `PatchCanHudOffset` |
| 토크 | `41%` | 최대 조향 토크 중 쓰는 비율. 75%부터 주황, 98%부터 빨강 | `PatchCanHudTorque` |
| 간격 | `1.5/1.4초` | 앞차와의 실제/목표 시간 간격. 느릴 때는 거리(m) | `PatchCanHudGap` |
| 분기 | `우 650m` | 다음 분기의 방향과 거리. 분기 400m 안에서 핸들을 반대로 돌려 취소하면 `취소됨`(그보다 먼저 취소한 것은 표시되지 않음) | `PatchCanHudFork` |

전체 화면과 값 표시는 `PatchCanCleanMiciHud`가 켜져 있을 때만 적용됩니다. 끄면 당근파일럿 기본 화면입니다. 경고가 뜨면 값 표시는 사라집니다. OBD 동글을 쓰면 그 숫자가 검은 띠에 나오므로 띠가 그대로 남습니다.

## 하는 일
- **순정 내비 안내 따라가기**: 고속도로 IC/JC 분기(최대 2 km 전부터 차로변경), 국도 완만 분기, 좌·우회전. 외부 내비가 연결되면 그쪽이 우선입니다.
- **안전 조건이 있는 자동 차로변경**: 점선, 후측방 경고, 후방 15 m, 옆 차로 앞차 거리, 1초 이상 켜진 방향지시등을 모두 확인합니다. 고속도로 자동 추월과 복귀도 같은 조건을 씁니다.
- **조향**: 직선 미세 조향 억제, 커브에서 안쪽으로 붙는 쏠림 보정, 차로 중앙 보정 추천값(보기 전용).
- **속도**: 단속 카메라 앞에서 고르게 감속, 앞차 없는 빨간불에서 더 일찍 부드럽게 정지, 램프 곡률에 맞춘 감속.
- **화면**: 콤마 4 주행 화면 정돈, 레인모드·레인리스 색 구분, 순정 클러스터에 차선 종류와 주변 차량 표시.
- **안정성**: K-model 첫 계산이 늦으면 그 부팅 동안 CD210으로 전환.

## 설정
모든 설정은 당근웹(`http://<콤마 IP>:7000`)의 `설정 > 패치(실험)` 탭에 있습니다.

| 페이지 | 설정(기본값) |
| :--- | :--- |
| 순정 CAN 보강 | `PatchCanAtcEnable`(1), `PatchCanLeftAtcAutoLc`(1), `PatchCanArterialForkAngle`(28°), `PatchCanLowSpeedManualTurn`(1) |
| 고속도로 NOO·램프 | `PatchCanHighwayNooEnable`(1), `PatchCanHwExitLcDist`(2000 m), `PatchCanRamp4dcEnable`(1), `PatchCanNooArmDist`(600 m) |
| 고속도로 자동 추월 | `PatchCanAutoOvertakeEnable`(1), `PatchCanAutoOvertakeReturn`(1), `PatchCanOvertakeMinSpeed`(70 km/h), `PatchCanOvertakeSpeedDiff`(15 km/h), `PatchCanOvertakeBlockDist`(2000 m) |
| 커브·안전 튜닝 | `PatchCanSideSafeGapSec`(9 = 0.9초), `PatchCanNonHighwayCurve`(0), `PatchCanDistOffsetM`(0 m), `SteerRatioHighSpeedRate`(100), `PatchCanTanhFrictionScale`(25), `PatchCanClusterDashedLine`(1), `PatchCanClusterRadarObjects`(1), `PatchCanClusterRadarMaxDist`(60 m), `PatchCanCleanMiciHud`(1) |
| 차로 중앙 추천값 | `PatchCanCenterHint`(보기 전용), `PatchCanCurveCenter`(1) |
| 화면 표시 항목 | `PatchCanHudLane`(1), `PatchCanHudOffset`(1), `PatchCanHudTorque`(1), `PatchCanHudGap`(1), `PatchCanHudFork`(1) |

함께 권장하는 당근 기본 설정: `AutoNaviSpeedCtrlEnd` `10`(카메라 감속이 `v8.2`부터 이 값에 맞춰져 있습니다).

## 설치와 업데이트
정차한 상태에서 하고, 마지막에 한 번 재부팅합니다.

- **처음 설치** (당근웹 터미널 또는 SSH):
  ```bash
  bash <(curl -fsSL https://raw.githubusercontent.com/Golgory/carrot-ioniq5n-patch/main/install_on_comma.sh)
  ```
- **패치만 업데이트**: 당근웹 `[패치 pull]`. 이전 패치를 되돌리고, 맞는지 검사한 뒤, 새 패치를 적용합니다. 맞지 않으면 전체 패치는 적용하지 않습니다.
- **당근파일럿 업데이트**: 당근웹 `[git pull]`. 끝나면 패치를 자동으로 다시 적용합니다. 새 당근파일럿과 맞지 않으면 실패로 표시하고 설정값은 남겨 둡니다.
- **패치 제거**: `python3 /data/carrot_patch/apply_patch.py --repo /data/openpilot --revert` 후 재부팅. 패치 없이 부팅하면 `PatchCan*` 설정값이 지워집니다.
- **주의**: `[패치 pull]`과 `[git pull]`은 패치가 바꾸는 파일 32개를 원본으로 되돌린 뒤 다시 씁니다. 같은 파일을 직접 고쳤다면 그 내용은 사라집니다.

설정 항목이 늘어난 버전(`v8.3`, `v8.4`, `v8.5`)으로 올린 뒤 `Native Params do not match this checkout` 화면이 나오면, 부팅 직후 시계가 틀려 빌드가 이전 결과를 쓴 것입니다. 해결 방법은 [PROJECT_MEMORY.md](PROJECT_MEMORY.md)의 `v8.3` 항목에 있습니다.

## 버전 요약
| 버전 | 날짜 | 내용 |
| :--- | :--- | :--- |
| **`v8.5`** | 2026-12-27 | 당근파일럿 `ebd5b1a5` 기준으로 갱신, `모던` 화면과 함께 쓰는 방법 정리 |
| `v8.4` | 2026-12-25 | 액정 전체를 쓰는 주행 화면, 표시값 5개와 값별 스위치 |
| `v8.3` | 2026-12-25 | 커브 안쪽 쏠림 보정 |
| `v8.2` | 2026-12-25 | 카메라 앞 고른 감속, 빨간불 정지 개선, K-model 전환, 차로 중앙 추천값 |
| `v8.1` | 2026-12-24 | 당근파일럿 `a0672fb0` 기준으로 정리, 조향 흔들림·차선변경 신호·회전 유지 수정 |

자세한 내용과 그 이전 버전은 [CHANGELOG.md](CHANGELOG.md)에 있습니다.

## 파일
| 파일 | 용도 |
| :--- | :--- |
| `apply_patch.py` | 패치 본체. `--check`(검사만), `--revert`(되돌리기) |
| `install_on_comma.sh` | 처음 설치 |
| `CHANGELOG.md` | 버전별 변경 기록 |
| `PROJECT_MEMORY.md` | 분석 결과, 측정값, 인수인계 기록 |
| `apply_rust_patch.py` | 보관용(Rust판 `v1.2`). 지금은 쓰지 않음 |
