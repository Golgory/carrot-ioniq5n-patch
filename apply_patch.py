"""
Ioniq 5 N (2024, ccNC CAN-FD) Pure-CAN ADASIS v2 ATC, NOO & Safe Auto-Overtake Patch
for CarrotPilot (ajouatom/openpilot carrot-wip).

v4 Upgrades (from Dec 3 real-world road-test log analysis + user requests 1 & 4):
  - SAFETY #1 (Right/Left Cut-in Fix):
      * Upgrade atc_gap.py from 5.0m fixed gap to speed-scaled min gap max(12m, v_ego * PatchCanSideSafeGapSec)
        and 3.0s predicted gap for BOTH left & right lanes (+ front-corner radar check).
      * Strengthen side_state.py close-range safety (SIDE_LEAD_CLOSE_DREL 5->9m, speed-scaled min_gap 10..18m,
        block close adjacent cars even when v_rel >= 1.0 m/s).
      * Upgrade carstate.py to combine 0x162/0x1EA rear corner radar 20m gap (rear_lane_change_blocks) into BOTH
        tbtRightRearBlocked and new tbtLeftRearBlocked (@141), plus expose vehicleNaviLinkClass (@142).
      * Seal desire_helper.py auto_lane_change_trigger bypass: ATC/NOO automatic lane changes MUST pass dashed-line
        check (no solid white 14 or yellow 21!), BSD+rear 20m, speed-scaled front gap, AND mandatory 1.2s pre-signal
        blinker hold before steering begins.
  - FEATURE #2 (Full Left Turn / Left Fork ATC + SPAS Auto Blinker):
      * Enable symmetric Left+Right TBT automatic lane change & SPAS blinker kick (PatchCanLeftAtcAutoLc) across
        tbt_signal.py, hyundai_kick.py, blink_tbt.py, blink_source.py, and desire_helper.py.
  - FEATURE #3 (Highway 2km Early Exit Auto Lane Change):
      * Fallback signal_road_policy.py confirmed_highway() to Stock CAN LinkClass==1 (0x4A3) when carrotNavi is off.
      * Extend highway fork lane-change horizon up to PatchCanHwExitLcDist (default 2000m) while keeping fork speed
        deceleration gated to PatchCanNooArmDist (default 600m) and pausing driver-cancel latch until < 400m.
      * Increase arterial (<60 deg) fork dedup window to 120m to prevent double-trigger on split-road entries.
  - FEATURE #4 (Safe Highway Auto-Overtake with 2km Fork Veto):
      * New AutoOvertakeBlinker in tools/jetlink/blink_tbt.py (20 Hz):
        - Hard VETO within PatchCanOvertakeBlockDist (default 2000m) of any highway fork/turn.
        - Triggers only on highway mainline (LinkClass==1), v_ego >= PatchCanOvertakeMinSpeed (70kph),
          lead slower than cruise by >= PatchCanOvertakeSpeedDiff (15kph) for >= 4.0s, no sharp curve.
        - 5-layer pre-safety gate: white dashed line + Left BSD clear + Left rear 20m clear + Left front radar
          speed-scaled clear & faster than slow lead + 1.5s SPAS blinker pre-signal before lane change!
        - Optional safe right-lane auto-return (PatchCanAutoOvertakeReturn) after passing slow vehicle.
  - Settings UI: Expand 5th tab "패치(실험)" to 4 subgroups / 19 live-tunable controls.

Usage:
  python3 apply_patch.py --repo /data/openpilot [--check | --ui-only | --revert]
"""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import subprocess
from pathlib import Path

PATCH_VERSION = "2026.12.03-ioniq5n-v4.1"
DEFAULT_PATCH_REPO_URL = "https://github.com/Golgory/carrot-ioniq5n-patch.git"
DEFAULT_PATCH_DIR = "/data/carrot_patch"

PATCHED_REL_FILES = [
    "openpilot/selfdrive/carrot/server/features/tools/actions.py",
    "openpilot/selfdrive/carrot/server/features/tools/dispatcher.py",
    "openpilot/selfdrive/carrot/web/index.html",
    "opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc",
    "opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc",
    "opendbc_repo/opendbc/car/car.capnp",
    "openpilot/common/params_keys.h",
    "openpilot/selfdrive/carrot_settings.json",
    "opendbc_repo/opendbc/car/hyundai/carstate.py",
    "openpilot/selfdrive/carrot/carrot_serv.py",
    "openpilot/selfdrive/carrot/signal_road_policy.py",
    "openpilot/common/tbt_signal.py",
    "openpilot/selfdrive/controls/lib/desire_lib/atc_gap.py",
    "openpilot/selfdrive/controls/lib/desire_lib/side_state.py",
    "openpilot/selfdrive/car/hyundai_kick.py",
    "openpilot/selfdrive/controls/lib/desire_helper.py",
    "tools/jetlink/blink_tbt.py",
    "tools/jetlink/blink_source.py",
]

# ---------------------------------------------------------------------------
# 1. DBC additions: 0x4C1 (1217) & 0x4DC (1244)
# ---------------------------------------------------------------------------
DBC_4C1_BLOCK = """
BO_ 1217 NEW_MSG_4C1: 8 XXX
 SG_ BYTE_1 : 7|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_2 : 15|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_3 : 23|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_4 : 31|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_5 : 39|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_6 : 47|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_7 : 55|8@0+ (1,0) [0|255] "" XXX
 SG_ BYTE_8 : 63|8@0+ (1,0) [0|255] "" XXX
"""

DBC_4DC_BLOCK = """
BO_ 1244 NEW_MSG_4DC: 8 XXX
 SG_ PROSHORT_OFFSET : 0|13@1+ (1,0) [0|8191] "m" XXX
 SG_ PROSHORT_PATH_INDEX : 13|6@1+ (1,0) [0|63] "" XXX
 SG_ PROSHORT_CYCLIC_COUNTER : 19|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_ACCURACY : 21|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_DISTANCE : 23|10@1+ (1,0) [0|1023] "m" XXX
 SG_ PROSHORT_VALUE_0 : 33|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_VALUE_1 : 43|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_PROFILE_TYPE : 53|5@1+ (1,0) [0|31] "" XXX
"""

# ---------------------------------------------------------------------------
# 2. car.capnp additions (@133..@142) with collision guard
# ---------------------------------------------------------------------------
CAPNP_ANCHOR = "  vehicleNaviFrwInfo @132 :UInt8;"
CAPNP_ADDITION = """  vehicleNaviTurnInfo @133 :Int8; # [IONIQ5N_CAN_ATC_NOO_PATCH] -1 none, 1 left, 2 right, 3 forkL, 4 forkR, 7 dest
  vehicleNaviTurnDistance @134 :Float32; # meters to upcoming stock-navi CAN turn/fork
  vehicleNaviTurnAngle @135 :Float32; # degrees (-left / +right) from 0x4BF STUB_TURN_ANGLE
  vehicleNaviTurnNextInfo @136 :Int8; # next-after-next stock-navi CAN turn/fork
  vehicleNaviTurnNextDistance @137 :Float32; # meters to next-after-next stock-navi CAN turn/fork
  vehicleNaviTurnNextLanes @138 :UInt8; # lane count of target road from 0x4BF/0x4B9
  vehicleNaviDestDistance @139 :Float32; # meters to destination from 0x4BA ptype=16 (v0=3,v1=11), 0 if >4km/none
  vehicleNaviSegmentSpeedLimit @140 :Float32; # segment speed limit from 0x4B9 byte3 upper 5 bits, kph
  tbtLeftRearBlocked @141 :Bool; # [IONIQ5N_V4] Left OEM BSD + 0x162/0x1EA rear 20m block
  vehicleNaviLinkClass @142 :UInt8; # [IONIQ5N_V4] Fresh HDA_INFO_4A3 LinkClass (1=highway, 2=IC, 3=JC, 5=arterial)"""

# ---------------------------------------------------------------------------
# 3. params_keys.h additions (19 live-tunable PatchCan* parameters)
# ---------------------------------------------------------------------------
PARAMS_KEYS_ANCHOR = '    {"VehicleNaviJunctionAssist", {PERSISTENT, BOOL, "0"}},'
PARAMS_KEYS_ADD = """    {"PatchCanAtcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanCityTurnEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanLeftAtcAutoLc", {PERSISTENT, BOOL, "1"}},
    {"PatchCanTurnMinAngle", {PERSISTENT, INT, "35"}},
    {"PatchCanArterialForkAngle", {PERSISTENT, INT, "28"}},
    {"PatchCanDestStopEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHighwayNooEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHwExitLcDist", {PERSISTENT, INT, "2000"}},
    {"PatchCanRamp4dcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanNooForkMaxSpeed", {PERSISTENT, INT, "70"}},
    {"PatchCanNooArmDist", {PERSISTENT, INT, "600"}},
    {"PatchCanAutoOvertakeEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanAutoOvertakeReturn", {PERSISTENT, BOOL, "1"}},
    {"PatchCanOvertakeMinSpeed", {PERSISTENT, INT, "70"}},
    {"PatchCanOvertakeSpeedDiff", {PERSISTENT, INT, "15"}},
    {"PatchCanOvertakeBlockDist", {PERSISTENT, INT, "2000"}},
    {"PatchCanSideSafeGapSec", {PERSISTENT, INT, "9"}},
    {"PatchCanNonHighwayCurve", {PERSISTENT, BOOL, "1"}},
    {"PatchCanDistOffsetM", {PERSISTENT, INT, "0"}},"""

# ---------------------------------------------------------------------------
# 4. carrot_settings.json: 5th Category "패치(실험)" (PATCH_EXP) + 19 items
# ---------------------------------------------------------------------------
PATCH_MENU_CATEGORY = {
    "id": "PATCH_EXP",
    "ko": "패치(실험)",
    "en": "Patch (Exp)",
    "zh": "补丁(实验)",
    "groups": [
        {
            "id": "PATCH_CAN_ATC",
            "ko": "순정 CAN ATC",
            "en": "Stock CAN ATC",
            "zh": "原车CAN ATC",
            "groups": [
                {
                    "id": "PATCH_CAN_ATC_CORE",
                    "ko": "좌·우 교차로 회전 및 목적지 연동",
                    "en": "Left/Right Intersection & Destination",
                    "zh": "左右路口转向与目的地联动",
                    "params": [
                        "PatchCanAtcEnable",
                        "PatchCanCityTurnEnable",
                        "PatchCanLeftAtcAutoLc",
                        "PatchCanTurnMinAngle",
                        "PatchCanArterialForkAngle",
                        "PatchCanDestStopEnable",
                    ],
                }
            ],
        },
        {
            "id": "PATCH_CAN_NOO",
            "ko": "고속도로 NOO·램프",
            "en": "Highway NOO & Ramp",
            "zh": "高速NOO与匝道",
            "groups": [
                {
                    "id": "PATCH_CAN_NOO_CORE",
                    "ko": "2km 조기 차로변경 및 0x4DC 램프 감속",
                    "en": "2km Early Exit LC & 0x4DC Ramp Curve",
                    "zh": "2km提前变道与0x4DC匝道弯道",
                    "params": [
                        "PatchCanHighwayNooEnable",
                        "PatchCanHwExitLcDist",
                        "PatchCanRamp4dcEnable",
                        "PatchCanNooForkMaxSpeed",
                        "PatchCanNooArmDist",
                    ],
                }
            ],
        },
        {
            "id": "PATCH_CAN_OVERTAKE",
            "ko": "고속도로 자동 추월",
            "en": "Highway Auto Overtake",
            "zh": "高速安全自动超车",
            "groups": [
                {
                    "id": "PATCH_CAN_OVERTAKE_CORE",
                    "ko": "5중 안전게이트 자동 추월·2km 금지",
                    "en": "5-Gate Safe Overtake & 2km Fork Veto",
                    "zh": "5重安全门禁自动超车与2km禁超",
                    "params": [
                        "PatchCanAutoOvertakeEnable",
                        "PatchCanAutoOvertakeReturn",
                        "PatchCanOvertakeMinSpeed",
                        "PatchCanOvertakeSpeedDiff",
                        "PatchCanOvertakeBlockDist",
                    ],
                }
            ],
        },
        {
            "id": "PATCH_CAN_CURVE",
            "ko": "커브·안전 튜닝",
            "en": "Curve & Safety Tuning",
            "zh": "弯道与安全调校",
            "groups": [
                {
                    "id": "PATCH_CAN_CURVE_CORE",
                    "ko": "차선변경 안전거리·국도 커브·거리 보정",
                    "en": "Lane-Change Safe Gap & Distance Trim",
                    "zh": "变道安全间距与距离微调",
                    "params": [
                        "PatchCanSideSafeGapSec",
                        "PatchCanNonHighwayCurve",
                        "PatchCanDistOffsetM",
                    ],
                }
            ],
        },
    ],
}

PATCH_SETTING_PARAMS = [
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAtcEnable",
        "title": "순정 CAN 기반 ATC/NOO 브리지",
        "descr": "외부 내비(당근내비/당근맨)가 연결되지 않았을 때 아이오닉 5 N 순정 내비게이션의 ADASIS v2 CAN 신호(0x4BF/0x4B9/0x4BA/0x4DC)를 xTurnInfo·xDistToTurn으로 변환해 당근파일럿 ATC/NOO를 구동합니다. 외부 내비가 연결되면 자동으로 외부 내비를 우선합니다.",
        "etitle": "Stock CAN ADASIS ATC/NOO Bridge",
        "edescr": "Bridges Hyundai Ioniq 5 N stock navigation ADASIS v2 CAN into CarrotPilot ATC/NOO when external nav is disconnected.",
        "ctitle": "原车CAN ADASIS ATC/NOO桥接",
        "cdescr": "未连接外部导航时将原车导航ADASIS v2 CAN信号桥接至CarrotPilot ATC/NOO。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanCityTurnEnable",
        "title": "국도·시내 교차로 회전 ATC",
        "descr": "순정 경로 안내 중(calc=1) 0x4BF 주경로(0xA9)의 회전각이 기준각 이상인 좌·우회전을 감지하여 교차로 전 자동 차로변경(atc left/right), 감속, 회전 제어(turn left/right)를 수행합니다.",
        "etitle": "City & Arterial Intersection ATC",
        "edescr": "Enables automatic pre-lane-change, deceleration, and turn desire for city/arterial intersections detected via 0x4BF MPP.",
        "ctitle": "国道/市区路口转向ATC",
        "cdescr": "原车导航引导中检测到路口左/右转时自动变道、减速与转向控制。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanLeftAtcAutoLc",
        "title": "좌회전·좌측 분기 자동 차선변경 및 깜박이",
        "descr": "켜면 좌회전(xTurnInfo=1) 및 좌측 분기(xTurnInfo=3)에서도 우측과 동일한 5중 안전게이트(백색 점선 + 좌측 BSD + 0x162/0x1EA 좌후방 15m + 속도연동 좌전방 레이더 + 1.2초 깜박이 예고) 통과 시 자동 차선변경을 수행합니다.",
        "etitle": "Left Turn / Fork Auto Lane Change & Blinker",
        "edescr": "Enables symmetric 5-layer safety-gated auto lane change and SPAS blinker for left turns and left forks.",
        "ctitle": "左转/左侧分流自动变道与转向灯",
        "cdescr": "开启后左转与左侧分流同样启用5重安全门禁自动变道与SPAS转向灯。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanTurnMinAngle",
        "title": "교차로 회전 판정 최소 각도(35°)",
        "descr": "0x4BF STUB_TURN_ANGLE 절대값이 이 각도 이상일 때 좌·우회전(turn left/right)으로 판정합니다. (201km 실주행 시뮬레이션 권장: 35°)",
        "etitle": "Min Turn Detection Angle (deg)",
        "edescr": "Minimum absolute 0x4BF STUB_TURN_ANGLE to classify as a left/right turn. Recommended: 35 deg.",
        "ctitle": "路口转向判定最小角度(°)",
        "cdescr": "0x4BF转向角绝对值达到此阈值时判定为左/右转。建议值：35°。",
        "min": 25, "max": 60, "default": 35, "unit": 5,
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanArterialForkAngle",
        "title": "국도·간선 분기 판정 최소 각도(28°)",
        "descr": "국도·간선도로(LinkClass=5)에서 Y자 갈림길을 분기(fork left/right)로 인식할 최소 각도입니다. (12/1~12/3 실주행 검증 28° 오탐 0건)",
        "etitle": "Arterial Fork Min Angle (deg)",
        "edescr": "Minimum absolute angle on arterial roads (LinkClass=5) to trigger fork left/right.",
        "ctitle": "国道分流判定最小角度(°)",
        "cdescr": "国道/干线道路(LinkClass=5)判定Y型分流的最小角度。",
        "min": 15, "max": 45, "default": 28, "unit": 1,
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanDestStopEnable",
        "title": "순정 CAN 목적지 도착 안내 연동",
        "descr": "0x4BA(ptype=16, v0=3, v1=11)의 목적지 잔여거리가 150m 이내로 진입하면 xTurnInfo=7(도착)로 연동하여 부드럽게 감속 준비를 합니다.",
        "etitle": "Stock CAN Destination Arrival Link",
        "edescr": "Emits xTurnInfo=7 when 0x4BA destination remaining distance drops within 150 m.",
        "ctitle": "原车CAN目的地到达联动",
        "cdescr": "当0x4BA目的地剩余距离小于150m时联动xTurnInfo=7准备减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHighwayNooEnable",
        "title": "고속도로 IC/JC 자동 분기 (NOO)",
        "descr": "고속도로 본선(LinkClass=1) 주행 중 주경로(0x4BF 0xA9)가 JC/IC 램프(FOW=3,5,7)로 진입할 때만 분기(fork left/right)를 발동합니다. 직진 통과 IC는 자동 무시합니다.",
        "etitle": "Highway IC/JC Auto Diverge (NOO)",
        "edescr": "Triggers fork left/right only when the active main path transitions into a highway JC/IC ramp.",
        "ctitle": "高速IC/JC自动分流(NOO)",
        "cdescr": "仅在主路径进入高速IC/JC匝道时触发分流，自动忽略直行通过出口。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHwExitLcDist",
        "title": "고속도로 분기 자동 차로변경 시작거리(2000m)",
        "descr": "고속도로 본선(LinkClass=1)에서 IC/JC 분기까지 이 거리 이내로 진입하면 진출 방향 차로로 안전하게 미리 이동합니다. 감속은 기존처럼 600m 이내에서만 시작됩니다.",
        "etitle": "Highway Early Exit Lane-Change Distance (m)",
        "edescr": "Starts moving toward the exit lane on highways within this distance while keeping fork deceleration within 600 m.",
        "ctitle": "高速分流提前变道距离(m)",
        "cdescr": "距离高速分流出口此距离内提前向出口车道变道，减速仍保持在600m内。",
        "min": 500, "max": 2000, "default": 2000, "unit": 100, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanRamp4dcEnable",
        "title": "아이오닉 5 N 전용 램프 곡률(0x4DC) 사용",
        "descr": "아이오닉 5 N 전용 고속도로 램프 곡률(0x4DC, path_index=9)을 활성화하여 급커브 IC/JC 진입 시 선제 감속합니다. (직진 통과 IC에서는 자동 차단)",
        "etitle": "Ioniq 5 N Dedicated Ramp Curvature (0x4DC)",
        "edescr": "Enables the Ioniq 5 N 0x4DC (path=9) highway ramp curvature parser for pre-emptive IC/JC slowdown.",
        "ctitle": "启用Ioniq 5 N专用匝道曲率(0x4DC)",
        "cdescr": "启用0x4DC(path=9)匝道曲率解析，实现高速急弯匝道提前减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanNooForkMaxSpeed",
        "title": "고속도로 분기 진입 목표 상한속도(70km/h)",
        "descr": "고속도로 IC/JC 분기 600m 이내 진입 시 ATC 목표속도에 적용하는 상한 속도입니다. HUD 제한속도(nRoadLimitSpeed)는 훼손하지 않습니다.",
        "etitle": "Highway Fork Entry Max Speed (km/h)",
        "edescr": "Upper ATC target speed cap within 600 m of a highway IC/JC fork without altering HUD speed limit.",
        "ctitle": "高速分流目标上限速度(km/h)",
        "cdescr": "高速IC/JC分流600m内的ATC目标速度上限，不修改HUD限速。",
        "min": 40, "max": 100, "default": 70, "unit": 5, "display_unit": "speedKph",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanNooArmDist",
        "title": "고속도로 램프 커브 선제 감속 거리(600m)",
        "descr": "고속도로 IC/JC 분기 지점으로부터 이 거리 이내에 진입하면 0x4DC 램프 커브 감속 및 분기 상한속도를 준비(Arm)합니다.",
        "etitle": "Highway Ramp Curve Arm Distance (m)",
        "edescr": "Distance ahead of a highway exit where 0x4DC ramp curvature slowdown and fork cap are armed.",
        "ctitle": "高速匝道弯道预备减速距离(m)",
        "cdescr": "距离高速分流出口此距离内提前预备0x4DC匝道曲率减速。",
        "min": 300, "max": 1000, "default": 600, "unit": 50, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAutoOvertakeEnable",
        "title": "고속도로 안전 자동 추월 (5중 게이트)",
        "descr": "고속도로 본선(LinkClass=1)에서 앞차가 설정 속도보다 느릴 때 좌측 백색 점선 + 좌BSD + 0x162/0x1EA 좌후방 15m + 좌전방 속도비례 여유 + SPAS 좌측 깜박이 1.5초 예고를 모두 통과해야 안전 추월합니다. 분기 2km 이내에서는 자동 금지됩니다. (CanfdBlinkerKick=1, AutoBlinkerControl=2 필요)",
        "etitle": "Highway Safe Auto Overtake (5-Gate)",
        "edescr": "Automatically overtakes slow lead vehicles on highways after passing 5 safety gates and 1.5s SPAS pre-signal. Vetoed within fork block distance.",
        "ctitle": "高速安全自动超车(5重门禁)",
        "cdescr": "高速主线遇慢车时通过5重安全门禁并提前1.5秒开启左转向灯安全超车；分流前2km自动禁用。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAutoOvertakeReturn",
        "title": "추월 완료 후 우측 차로 안전 자동 복귀",
        "descr": "자동 추월로 느린 차를 완전히 추월한 뒤(최소 6초 경과), 우측 차로 백색 점선 + 우BSD + 우후방 15m + 우전방 속도비례 여유 + 우측 깜박이 1.5초 예고를 통과하면 원래 차로로 복귀합니다.",
        "etitle": "Auto Return to Right Lane After Overtake",
        "edescr": "Safely returns to the right lane after passing the overtaken vehicle once all right-side safety gates pass.",
        "ctitle": "超车完成后安全自动回右道",
        "cdescr": "完成超车并通过右侧全部安全检查后自动开启右转向灯返回原车道。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanOvertakeMinSpeed",
        "title": "자동 추월 최소 주행 속도(70km/h)",
        "descr": "현재 차량 속도가 이 값 이상일 때만 고속도로 자동 추월을 허용합니다. 정체 구간에서의 잦은 차선변경을 방지합니다.",
        "etitle": "Auto Overtake Min Speed (km/h)",
        "edescr": "Minimum ego speed required to allow highway auto overtake.",
        "ctitle": "自动超车最低车速(km/h)",
        "cdescr": "高于此车速才允许高速自动超车，避免拥堵频繁变道。",
        "min": 60, "max": 110, "default": 70, "unit": 5, "display_unit": "speedKph",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanOvertakeSpeedDiff",
        "title": "자동 추월 발동 앞차 속도차(15km/h)",
        "descr": "크루즈 설정 속도 대비 앞차가 이 값 이상 느린 상태가 4초 이상 지속될 때만 자동 추월을 검토합니다.",
        "etitle": "Auto Overtake Trigger Speed Delta (km/h)",
        "edescr": "Minimum (vCruise - vLead) sustained for 4s before evaluating an overtake.",
        "ctitle": "自动超车触发速度差(km/h)",
        "cdescr": "前车低于巡航设定速度达到此差值并持续4秒以上才评估超车。",
        "min": 10, "max": 30, "default": 15, "unit": 5, "display_unit": "speedKph",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanOvertakeBlockDist",
        "title": "분기 전 자동 추월 금지 거리(2000m)",
        "descr": "고속도로 IC/JC 분기 또는 회전까지 남은 거리가 이 값 이하이면 자동 추월을 즉시 금지하고 진출 차로 이동만 우선 수행합니다.",
        "etitle": "Auto Overtake Veto Distance Before Fork (m)",
        "edescr": "Hard-blocks automatic overtake whenever an upcoming highway fork/turn is within this distance.",
        "ctitle": "分流前自动超车禁用距离(m)",
        "cdescr": "距离高速分流/转向小于此距离时强制禁止自动超车，优先变道准备驶出。",
        "min": 500, "max": 2500, "default": 2000, "unit": 100, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanSideSafeGapSec",
        "title": "자동 차선변경 측전방 안전 시간간격(0.9s)",
        "descr": "ATC/NOO/자동추월 차선변경 시 옆 차로 전방 차량과 확보해야 하는 최소 안전거리 계수(x0.1초)입니다. 기본 9(0.9초) 기준 시속 60km/h에서 최소 15m, 100km/h에서 최소 25m 미만 차량이 있으면 진입을 차단합니다.",
        "etitle": "Auto Lane-Change Side Front Gap (x0.1s)",
        "edescr": "Speed-scaled side front clearance (x0.1s, min 12m) required before any automatic lane change.",
        "ctitle": "自动变道侧前方安全时距(x0.1s)",
        "cdescr": "自动变道前侧前方车辆所需的最小安全时距系数（x0.1秒，最低12m）。",
        "min": 5, "max": 15, "default": 9, "unit": 1,
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanNonHighwayCurve",
        "title": "국도·간선도로(LC5) 순정 커브 감속 허용",
        "descr": "고속도로·IC(LinkClass 1,2)뿐 아니라 국도·간선도로(LinkClass=5)의 급커브에서도 0x4BA 순정 커브 선제 감속을 허용합니다.",
        "etitle": "Allow Stock Curve Control on Arterial Roads (LC5)",
        "edescr": "Extends stock navigation 0x4BA curvature slowdown to arterial roads (LinkClass=5).",
        "ctitle": "允许国道/干线(LC5)原车弯道减速",
        "cdescr": "开启后在国道/干线道路(LinkClass=5)急弯处也启用0x4BA原车弯道减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanDistOffsetM",
        "title": "순정 CAN 회전 지점 거리 보정(0m)",
        "descr": "2km 전방에서 수신된 0x4BF 오프셋의 적분 오차를 미세 보정합니다. 양수(+)면 더 일찍, 음수(-)면 더 늦게 감속·회전을 시작합니다.",
        "etitle": "Stock CAN Turn Distance Trim (m)",
        "edescr": "Fine-tunes the 0x4BF turn distance countdown. Positive triggers earlier; negative triggers closer.",
        "ctitle": "原车CAN转向距离微调(m)",
        "cdescr": "微调0x4BF转向剩余距离。正值提前触发，负值延后触发。",
        "min": -30, "max": 30, "default": 0, "unit": 5, "display_unit": "distanceM",
    },
]

# ---------------------------------------------------------------------------
# 5. carstate.py patches (v4: v3 + 20m L/R rear_lane_change_blocks + LinkClass + 120m fork dedup)
# ---------------------------------------------------------------------------
CARSTATE_OS_ANCHOR = "import math"
CARSTATE_OS_ADD = "import os  # [IONIQ5N_IMPORT_OS]"

CARSTATE_REAR_IMPORT_OLD = "from opendbc.car.hyundai.rear_gap import tbt_bsd_inputs"
CARSTATE_REAR_IMPORT_NEW = "from opendbc.car.hyundai.rear_gap import tbt_bsd_inputs, REAR_SOURCES, REAR_INPUT_MAX_AGE_NS  # [IONIQ5N_REAR_GAP]"

CARSTATE_CONST_ANCHOR = 'LEGACY_NAVI_RAMP_4B0_MSG = "NEW_MSG_4B0"'
CARSTATE_CONST_ADD = """LEGACY_NAVI_RAMP_4DC_MSG = "NEW_MSG_4DC"      # [IONIQ5N_CAN_ATC_NOO_PATCH] Ioniq 5 N 8-byte ramp PROSHORT (path=9)
LEGACY_NAVI_RAMP_SEG_4C1_MSG = "NEW_MSG_4C1"  # Ioniq 5 N 8-byte ramp SEGMENT (path=9)
VEHICLE_NAVI_STUB_MPP_BRANCH_TYPE = 0xA9      # Ioniq 5 N MPP calculated-route continuation/turn stub
VEHICLE_NAVI_TURN_MAX_QUEUE = 16
VEHICLE_NAVI_HW_RAMP_FOWS = (3, 5, 7)         # 3=JC ramp, 5=IC ramp, 7=Rest/Toll ramp"""

CARSTATE_INIT_ANCHOR = "    self.navi_ramp_4b0 = None"
CARSTATE_INIT_ADD = """    self.navi_ramp_4dc = None  # [IONIQ5N_CAN_ATC_NOO_PATCH]
    self.navi_ramp_seg_4c1 = None
    self.vehicleNaviRamp4dcTimestamp = 0
    self.vehicleNaviExt4baTimestamp = 0
    self.vehicleNaviExt4b9Timestamp = 0
    self.vehicleNaviExt4bfTimestamp = 0
    self.vehicleNaviTurns = []
    self.vehicleNaviSubExits = []
    self.vehicleNaviFowHorizon = []
    self.vehicleNaviCurrentFow = 0
    self.vehicleNaviSegmentSpeedLimit = 0.0
    self.vehicleNaviDestTarget = None
    self.vehicleNaviLastMppStub = None
    self._patch_params_counter = 0
    self.patchCanAtcEnable = True
    self.patchCanCityTurnEnable = True
    self.patchCanTurnMinAngle = 35.0
    self.patchCanArterialForkAngle = 28.0
    self.patchCanDestStopEnable = True
    self.patchCanHighwayNooEnable = True
    self.patchCanRamp4dcEnable = True
    self.patchCanNooArmDist = 600.0
    self.patchCanNonHighwayCurve = True
    self.patchCanDistOffsetM = 0.0"""

CARSTATE_CLEAR_ANCHOR = """  def _clear_vehicle_navi_curves(self):
    self.vehicleNaviCurves = []
    self.vehicleNaviRampCurves = []
    self.vehicleNaviJunctions = []"""
CARSTATE_CLEAR_ADD = """    self.vehicleNaviTurns = []  # [IONIQ5N_CLEAR_TURNS]
    self.vehicleNaviSubExits = []
    self.vehicleNaviDestTarget = None
    self.vehicleNaviLastMppStub = None
    self.vehicleNaviSegmentSpeedLimit = 0.0
    self.vehicleNaviFowHorizon = [x for x in getattr(self, "vehicleNaviFowHorizon", []) if x[0] <= self.totalDistance][-1:]"""

CARSTATE_4B9_FF_OLD = """      empty_wrapped_segment = self.canfd_ev4_navi and all(
        int(self.navi_segment_4b9.get(f"BYTE_{i + 1}", 0)) == 0xff for i in range(8))"""
CARSTATE_4B9_FF_NEW = """      empty_wrapped_segment = all(  # [IONIQ5N_FF_PADDING]
        int(self.navi_segment_4b9.get(f"BYTE_{i + 1}", 0)) == 0xff for i in range(8))"""

CARSTATE_4B9_TIMEOUT_OLD = """    route_owned_by_4b5 = alt_navi_arch and self.vehicleNaviSegment4b5Active"""
CARSTATE_4B9_TIMEOUT_NEW = """    route_owned_by_4b5 = (alt_navi_arch and self.vehicleNaviSegment4b5Active) or (self.vehicleNaviSegment4b9Seen and position_recent)  # [IONIQ5N_SPARSE_4B9_ROUTE]"""

CARSTATE_CURVE_TIMEOUT_OLD = """    curve_route_timeout = VEHICLE_NAVI_SEGMENT_4B5_TIMEOUT_NS if alt_navi_arch else VEHICLE_NAVI_ROUTE_TIMEOUT_NS"""
CARSTATE_CURVE_TIMEOUT_NEW = """    curve_route_timeout = (VEHICLE_NAVI_SEGMENT_4B5_TIMEOUT_NS
                           if (alt_navi_arch or (self.vehicleNaviSegment4b9Seen and position_recent))
                           else VEHICLE_NAVI_ROUTE_TIMEOUT_NS)  # [IONIQ5N_SPARSE_4B9_TIMEOUT]"""

CARSTATE_HELPER_ANCHOR = "  def _add_vehicle_navi_junction(self, junction):"
CARSTATE_HELPER_METHODS = """  @staticmethod
  def _parse_patch_int_value(raw, default: int) -> int:  # [IONIQ5N_CAN_ATC_NOO_PATCH]
    if raw is None:
      return default
    if isinstance(raw, bool):
      return 1 if raw else 0
    txt = raw.decode("utf-8", errors="ignore").strip() if isinstance(raw, (bytes, bytearray)) else str(raw).strip()
    if not txt:
      return default
    low = txt.lower()
    if low in ("true", "on", "yes"):
      return 1
    if low in ("false", "off", "no"):
      return 0
    try:
      return int(round(float(txt)))
    except Exception:
      return default

  def _read_patch_int(self, key: str, default: int) -> int:
    try:
      raw = self.op_params.get(key)
      if raw is not None:
        return self._parse_patch_int_value(raw, default)
    except Exception:
      pass
    try:
      p = f"/data/params/d/{key}"
      if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
          return self._parse_patch_int_value(f.read(), default)
    except Exception:
      pass
    return default

  def _refresh_ioniq5n_patch_params(self):
    if self._patch_params_counter > 0:
      self._patch_params_counter -= 1
      return
    self._patch_params_counter = VEHICLE_SPEED_CAMERA_PARAM_UPDATE_FRAMES
    self.patchCanAtcEnable = bool(self._read_patch_int("PatchCanAtcEnable", 1))
    self.patchCanCityTurnEnable = bool(self._read_patch_int("PatchCanCityTurnEnable", 1))
    self.patchCanTurnMinAngle = float(max(25, min(60, self._read_patch_int("PatchCanTurnMinAngle", 35))))
    self.patchCanArterialForkAngle = float(max(15, min(45, self._read_patch_int("PatchCanArterialForkAngle", 28))))
    self.patchCanDestStopEnable = bool(self._read_patch_int("PatchCanDestStopEnable", 1))
    self.patchCanHighwayNooEnable = bool(self._read_patch_int("PatchCanHighwayNooEnable", 1))
    self.patchCanRamp4dcEnable = bool(self._read_patch_int("PatchCanRamp4dcEnable", 1))
    self.patchCanNooArmDist = float(max(300, min(1000, self._read_patch_int("PatchCanNooArmDist", 600))))
    self.patchCanNonHighwayCurve = bool(self._read_patch_int("PatchCanNonHighwayCurve", 1))
    self.patchCanDistOffsetM = float(max(-30, min(30, self._read_patch_int("PatchCanDistOffsetM", 0))))

  def _navi_fow_before(self, target):
    fow = self.vehicleNaviCurrentFow
    for d, f, _, _ in self.vehicleNaviFowHorizon:
      if d < target - 20.0:
        fow = f
      else:
        break
    return fow

  def _navi_upsert_fow(self, target, fow, lanes, spd_lim=0.0):
    if fow <= 0:
      return
    self.vehicleNaviFowHorizon = [x for x in self.vehicleNaviFowHorizon if abs(x[0] - target) > 15.0]
    self.vehicleNaviFowHorizon.append((target, fow, lanes, spd_lim))
    self.vehicleNaviFowHorizon.sort(key=lambda x: x[0])
    behind = [i for i, x in enumerate(self.vehicleNaviFowHorizon) if x[0] <= self.totalDistance]
    if len(behind) > 1:
      self.vehicleNaviFowHorizon = self.vehicleNaviFowHorizon[behind[-1]:]
    if self.vehicleNaviFowHorizon and self.vehicleNaviFowHorizon[0][0] <= self.totalDistance:
      self.vehicleNaviCurrentFow = self.vehicleNaviFowHorizon[0][1]
      if self.vehicleNaviFowHorizon[0][3] > 0:
        self.vehicleNaviSegmentSpeedLimit = self.vehicleNaviFowHorizon[0][3]

  def _navi_add_turn(self, target, turn_info, angle, fow, lanes, is_hw_exit=False):
    # v4: Use 120m dedup window for gentle same-side forks (<60 deg) to avoid double-trigger on split-road entries;
    # keep 50m window for sharp city turns (>=60 deg) so back-to-back intersection turns remain distinct.
    dedup_m = 120.0 if (turn_info in (3, 4) and abs(angle) < 60.0) else 50.0
    for item in self.vehicleNaviTurns:
      if abs(item["target"] - target) <= dedup_m and ((item["turn_info"] in (1, 3)) == (turn_info in (1, 3))):
        item.update(target=min(item["target"], target) if turn_info in (3, 4) else target,
                    angle=angle, fow=fow, lanes=lanes)
        if not item["is_hw_exit"] and abs(angle) >= self.patchCanTurnMinAngle:
          item["turn_info"] = 1 if angle < 0 else 2
        return
    self.vehicleNaviTurns.append({
      "target": target,
      "turn_info": turn_info,
      "angle": float(angle),
      "fow": int(fow),
      "lanes": int(lanes),
      "is_hw_exit": bool(is_hw_exit),
    })
    self.vehicleNaviTurns.sort(key=lambda x: x["target"])
    del self.vehicleNaviTurns[VEHICLE_NAVI_TURN_MAX_QUEUE:]

  def _navi_classify_mpp_stub(self, target, angle, fow, lanes, link_class):
    pf = self._navi_fow_before(target)
    comp_sub = next((s for s in self.vehicleNaviSubExits if abs(s["target"] - target) <= 30.0 and s["btype"] == 0x49), None)
    # 1. Highway mainline -> ramp (evaluated BEFORE city TurnMinAngle so steep IC exits work even when CityTurn=0)
    if fow in VEHICLE_NAVI_HW_RAMP_FOWS and (pf == 2 or link_class == 1):
      if self.patchCanHighwayNooEnable:
        side_ang = (angle - comp_sub["angle"]) if (comp_sub is not None and abs(angle) < 5.0) else angle
        if abs(side_ang) >= 5.0:
          self._navi_add_turn(target, 3 if side_ang < 0 else 4, angle, fow, lanes, is_hw_exit=True)
      return
    # 2. Inner IC/JC diverging Y-fork
    if fow in VEHICLE_NAVI_HW_RAMP_FOWS and comp_sub is not None and (angle * comp_sub["angle"] < 0) and abs(angle - comp_sub["angle"]) >= 20.0:
      if self.patchCanHighwayNooEnable:
        side_ang = angle - comp_sub["angle"]
        self._navi_add_turn(target, 3 if side_ang < 0 else 4, angle, fow, lanes, is_hw_exit=True)
      return
    # 3. City / arterial intersection turn
    if abs(angle) >= self.patchCanTurnMinAngle:
      if self.patchCanCityTurnEnable:
        self._navi_add_turn(target, 1 if angle < 0 else 2, angle, fow, lanes, is_hw_exit=False)
      return
    # 4. Arterial fork or ramp-exit merge
    if self.patchCanCityTurnEnable and ((abs(angle) >= self.patchCanArterialForkAngle and link_class == 5) or (abs(angle) >= 20.0 and pf in (3, 5) and fow != pf)):
      self._navi_add_turn(target, 3 if angle < 0 else 4, angle, fow, lanes, is_hw_exit=(pf in (2, 3, 5)))

  def _consume_single_stub_values(self, stub_vals, link_class):
    off = int(stub_vals.get("STUB_OFFSET", 8191))
    pidx = int(stub_vals.get("STUB_PATH_INDEX", 63))
    spf = int(stub_vals.get("STUB_SUB_PATH_FLAGS", 7))
    btype = int(stub_vals.get("STUB_BRANCH_TYPE", 0xFF))
    rattr = int(stub_vals.get("STUB_ROAD_ATTR", 0))
    ang = float(stub_vals.get("STUB_TURN_ANGLE", 0.0))
    lfow = int(stub_vals.get("STUB_LANE_FOW", 0))
    if not (0 <= off <= 2500) or pidx in (0, 63):
      return
    tgt = self.totalDistance + off
    fow, lanes = lfow & 0x0F, (lfow >> 4) & 0x0F
    if spf == 1 and btype in (0x49, 0x01):
      if not any(abs(s["target"] - tgt) <= 10.0 and s["btype"] == btype for s in self.vehicleNaviSubExits):
        self.vehicleNaviSubExits.append({"target": tgt, "angle": ang, "fow": fow, "btype": btype})
        del self.vehicleNaviSubExits[64:]
      if self.vehicleNaviLastMppStub is not None and abs(self.vehicleNaviLastMppStub["target"] - tgt) <= 30.0:
        m = self.vehicleNaviLastMppStub
        if m["calc_bit"] and self.vehicleNaviCurveRouteActive:
          self._navi_classify_mpp_stub(m["target"], m["angle"], m["fow"], m["lanes"], link_class)
    elif spf == 0 and btype == VEHICLE_NAVI_STUB_MPP_BRANCH_TYPE:
      calc_bit = bool(rattr & 0x08)
      self.vehicleNaviLastMppStub = {"target": tgt, "angle": ang, "fow": fow, "lanes": lanes, "calc_bit": calc_bit}
      if calc_bit and self.vehicleNaviCurveRouteActive:
        self._navi_classify_mpp_stub(tgt, ang, fow, lanes, link_class)
      self._navi_upsert_fow(tgt, fow, lanes)

  def _consume_ioniq5n_navi_extensions(self, cp, link_class):
    self._refresh_ioniq5n_patch_params()

    # 1. 0x4DC ramp curvature (path_index=9, timestamp-gated)
    if self.patchCanRamp4dcEnable and len(cp.dat.get(0x4DC, b"")) == 8 and self.navi_ramp_4dc is not None and LEGACY_NAVI_RAMP_4DC_MSG in cp.ts_nanos:
      ts_4dc = self._vehicle_navi_message_timestamp(cp, LEGACY_NAVI_RAMP_4DC_MSG)
      now = getattr(cp, "_last_update_nanos", ts_4dc)
      if ts_4dc > self.vehicleNaviRamp4dcTimestamp and 0 <= now - ts_4dc <= VEHICLE_NAVI_HDA_TIMEOUT_NS:
        self.vehicleNaviRamp4dcTimestamp = ts_4dc
        if ts_4dc > self.vehicleNaviRouteResetTimestamp:
          curve = self._decode_vehicle_navi_curve(self.navi_ramp_4dc)
          if curve is not None and curve["path_index"] == 9 and self.vehicleNaviCurvePathIndex == 8:
            self._add_vehicle_navi_curve(self.vehicleNaviRampCurves, curve, is_ramp=True)

    # 2. 0x4BA ptype=16 destination distance (timestamp-gated)
    if self.navi_proshort_094 is not None and self.navi_proshort_msg in cp.ts_nanos:
      ts_4ba = self._vehicle_navi_message_timestamp(cp, self.navi_proshort_msg)
      if ts_4ba > self.vehicleNaviExt4baTimestamp:
        self.vehicleNaviExt4baTimestamp = ts_4ba
        if ts_4ba > self.vehicleNaviRouteResetTimestamp and int(self.navi_proshort_094.get("PROSHORT_PROFILE_TYPE", 31)) == 16:
          if int(self.navi_proshort_094.get("PROSHORT_VALUE_0", 0)) == 3 and int(self.navi_proshort_094.get("PROSHORT_VALUE_1", 0)) == 11:
            off = int(self.navi_proshort_094.get("PROSHORT_OFFSET", 8191))
            if 0 < off < 4000:
              self.vehicleNaviDestTarget = self.totalDistance + off
            elif off >= 4000:
              self.vehicleNaviDestTarget = None

    # 3. 0x4B9 FOW/lane & segment speed limit (timestamp-gated)
    if self.navi_segment_4b9 is not None and self.vehicleNaviSegmentTimestamp > self.vehicleNaviExt4b9Timestamp:
      self.vehicleNaviExt4b9Timestamp = self.vehicleNaviSegmentTimestamp
      raw_4b9 = sum(int(self.navi_segment_4b9.get(f"BYTE_{i + 1}", 0)) << (i * 8) for i in range(8))
      if raw_4b9 != 0xFFFFFFFFFFFFFFFF:
        off = raw_4b9 & 0x1FFF
        calc = (raw_4b9 >> 22) & 0x3
        spc = (raw_4b9 >> 27) & 0x1F
        spd_lim = (spc - 1) * 5.0 if 1 < spc <= 31 else 0.0
        lfow = (raw_4b9 >> 32) & 0xFF
        if calc in (0, 1) and off <= 2500:
          self._navi_upsert_fow(self.totalDistance + off, lfow & 0x0F, (lfow >> 4) & 0x0F, spd_lim)

    # 4. 0x4BF MPP (0xA9) turn & highway exit classification (timestamp-gated + vl_all burst safe)
    if self.navi_stub_09a is not None and self.navi_stub_msg in cp.ts_nanos:
      ts_4bf = self._vehicle_navi_message_timestamp(cp, self.navi_stub_msg)
      if ts_4bf > self.vehicleNaviExt4bfTimestamp:
        self.vehicleNaviExt4bfTimestamp = ts_4bf
        if ts_4bf > self.vehicleNaviRouteResetTimestamp:
          vl_all_msg = getattr(cp, "vl_all", {}).get(self.navi_stub_msg) if hasattr(cp, "vl_all") else None
          offs = vl_all_msg.get("STUB_OFFSET") if isinstance(vl_all_msg, dict) else None
          if isinstance(offs, (list, tuple)) and len(offs) > 1:
            keys = ("STUB_OFFSET", "STUB_PATH_INDEX", "STUB_SUB_PATH_FLAGS", "STUB_BRANCH_TYPE", "STUB_ROAD_ATTR", "STUB_TURN_ANGLE", "STUB_LANE_FOW")
            for idx in range(len(offs)):
              frame_dict = {k: vl_all_msg[k][idx] for k in keys if k in vl_all_msg and idx < len(vl_all_msg[k])}
              self._consume_single_stub_values(frame_dict, link_class)
          else:
            self._consume_single_stub_values(self.navi_stub_09a, link_class)

  def _update_ioniq5n_turn_output(self, ret, link_class=0, hda_fresh=False):
    self.vehicleNaviTurns = [t for t in self.vehicleNaviTurns if t["target"] >= self.totalDistance - 5.0]
    self.vehicleNaviSubExits = [s for s in self.vehicleNaviSubExits if s["target"] >= self.totalDistance - 30.0]
    ret.vehicleNaviTurnInfo = -1
    ret.vehicleNaviTurnDistance = 0.0
    ret.vehicleNaviTurnAngle = 0.0
    ret.vehicleNaviTurnNextInfo = -1
    ret.vehicleNaviTurnNextDistance = 0.0
    ret.vehicleNaviTurnNextLanes = 0
    ret.vehicleNaviDestDistance = (max(0.0, self.vehicleNaviDestTarget - self.totalDistance)
                                   if self.vehicleNaviDestTarget is not None else 0.0)
    ret.vehicleNaviSegmentSpeedLimit = float(self.vehicleNaviSegmentSpeedLimit)
    if hasattr(ret, "vehicleNaviLinkClass"):
      ret.vehicleNaviLinkClass = int(link_class) if hda_fresh else 0
    if not self.patchCanAtcEnable or not self.vehicleNaviCurveRouteActive:
      return
    if self.vehicleNaviTurns:
      t0 = self.vehicleNaviTurns[0]
      ret.vehicleNaviTurnInfo = int(t0["turn_info"])
      ret.vehicleNaviTurnDistance = float(max(0.0, t0["target"] - self.totalDistance - self.patchCanDistOffsetM))
      ret.vehicleNaviTurnAngle = float(t0["angle"])
      ret.vehicleNaviTurnNextLanes = int(t0["lanes"])
      if len(self.vehicleNaviTurns) > 1:
        t1 = self.vehicleNaviTurns[1]
        ret.vehicleNaviTurnNextInfo = int(t1["turn_info"])
        ret.vehicleNaviTurnNextDistance = float(max(0.0, t1["target"] - self.totalDistance - self.patchCanDistOffsetM))
    elif self.patchCanDestStopEnable and self.vehicleNaviDestTarget is not None:
      dd = self.vehicleNaviDestTarget - self.totalDistance - self.patchCanDistOffsetM
      if 0.0 < dd <= 150.0:
        ret.vehicleNaviTurnInfo = 7
        ret.vehicleNaviTurnDistance = float(dd)
"""

CARSTATE_PARSER_ANCHOR = "    pt_parser = register_vehicle_gps(CANParser(DBC[CP.carFingerprint][Bus.pt], msgs, CAN.ECAN))"
CARSTATE_PARSER_ADD = """    for _opt_navi_msg in (LEGACY_NAVI_RAMP_4DC_MSG, LEGACY_NAVI_RAMP_SEG_4C1_MSG):  # [IONIQ5N_OPT_PARSER]
      if _opt_navi_msg in getattr(getattr(pt_parser, "dbc", None), "name_to_msg", {}):
        pt_parser._add_message(_opt_navi_msg, math.nan)"""

CARSTATE_READ_ANCHOR = '              add_and_cache(self.cp, LEGACY_NAVI_RAMP_4B0_MSG, "navi_ramp_4b0")'
CARSTATE_READ_ADD = """              if LEGACY_NAVI_RAMP_4DC_MSG in getattr(getattr(self.cp, "dbc", None), "name_to_msg", {}):  # [IONIQ5N_READ_4DC]
                add_and_cache(self.cp, LEGACY_NAVI_RAMP_4DC_MSG, "navi_ramp_4dc")
              if LEGACY_NAVI_RAMP_SEG_4C1_MSG in getattr(getattr(self.cp, "dbc", None), "name_to_msg", {}):
                add_and_cache(self.cp, LEGACY_NAVI_RAMP_SEG_4C1_MSG, "navi_ramp_seg_4c1")"""

CARSTATE_CALL_ANCHOR = "    self._update_vehicle_navi_curve_output(ret, link_class, frw_info, hda_fresh)"
CARSTATE_CALL_ADD = """    self._consume_ioniq5n_navi_extensions(cp, link_class)  # [IONIQ5N_CAN_ATC_NOO_PATCH]
    self._update_ioniq5n_turn_output(ret, link_class, hda_fresh)"""

CARSTATE_CURVE_GATE_OLD = "    curve_road_allowed = hda_fresh and link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES"
CARSTATE_CURVE_GATE_NEW = "    curve_road_allowed = hda_fresh and (link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES or (self.patchCanNonHighwayCurve and link_class == 5))  # [IONIQ5N_CURVE_GATE]"

CARSTATE_RAMP_ARM_OLD = """    ramp_armed = bool(self.vehicleNaviRampCurveControl and frw_info in VEHICLE_NAVI_RAMP_FRWINFO_VALUES and
                      single_blinker and blinker_side == expected_exit_side)"""
CARSTATE_RAMP_ARM_NEW = """    noo_exit_armed = any(t["is_hw_exit"] and 0.0 <= t["target"] - self.totalDistance <= self.patchCanNooArmDist for t in getattr(self, "vehicleNaviTurns", []))
    ramp_armed = bool(self.vehicleNaviRampCurveControl and (noo_exit_armed or (frw_info in VEHICLE_NAVI_RAMP_FRWINFO_VALUES and
                      single_blinker and blinker_side == expected_exit_side)))  # [IONIQ5N_RAMP_ARM]"""

# v4.1 SAFETY (F-04 fix): Combine OEM 0x1BA Doppler BSD + front_bsd + real measurable <15.0m 0x162/0x1EA rear distance
# (Avoids Ioniq 5 N 19.9m/20.0m display plateau false-blocking while catching all close rear vehicles 0..15m!)
CARSTATE_TBT_REAR_OLD = """    if self.CP.enableBsm:
      ret.tbtRearInputsAvailable, ret.tbtRightRearBlocked = tbt_bsd_inputs(
        self.cp_bsm, now, self.cp_bsm_front)"""
CARSTATE_TBT_REAR_NEW = """    if self.CP.enableBsm:  # [IONIQ5N_V4_REAR_15M]
      ret.tbtRearInputsAvailable, ret.tbtRightRearBlocked = tbt_bsd_inputs(
        self.cp_bsm, now, self.cp_bsm_front)
      _left_rear_blk = bool(ret.leftBlindspot or not ret.tbtRearInputsAvailable)
      _right_rear_blk = bool(ret.tbtRightRearBlocked or ret.rightBlindspot)
      for _rname, (_raddr, _rstates) in REAR_SOURCES.items():
        if _raddr not in getattr(cp_cam, "seen_addresses", ()):
          continue
        _rstamp = max(cp_cam.ts_nanos.get(_rname, {}).values(), default=0)
        if (not cp_cam.bus_timeout and _rstamp > 0 and 0 <= now - _rstamp <= REAR_INPUT_MAX_AGE_NS and
            len(cp_cam.dat.get(_raddr, b"")) == 32):
          _rv = cp_cam.vl.get(_rname, {})
          for _rside, _is_l in (("LR", True), ("RR", False)):
            _st = float(_rv.get(f"{_rside}_DETECT", 0))
            _dist = float(_rv.get(f"{_rside}_DETECT_DISTANCE", 0))
            if math.isfinite(_st) and math.isfinite(_dist) and _st in _rstates and 0.1 < _dist < 15.0:
              if _is_l:
                _left_rear_blk = True
              else:
                _right_rear_blk = True
      ret.tbtRightRearBlocked = _right_rear_blk
      if hasattr(ret, "tbtLeftRearBlocked"):
        ret.tbtLeftRearBlocked = _left_rear_blk"""

# ---------------------------------------------------------------------------
# 6. carrot_serv.py bridge (v4: Highway 2km early exit LC + 600m decel gate + pause <400m)
# ---------------------------------------------------------------------------
CARROT_SERV_FORK_DIST_OLD = "    start_fork_dist = np.interp(self.nRoadLimitSpeed, [30, 50, 100], [160, 200, 350])"
CARROT_SERV_FORK_DIST_NEW = """    start_fork_dist = np.interp(self.nRoadLimitSpeed, [30, 50, 100], [160, 200, 350])  # [IONIQ5N_V4_HW_2KM_FORK]
    if x_turn_info in (3, 4) and getattr(self, "_patch_hw_link_class", 0) == 1:
      start_fork_dist = max(start_fork_dist, getattr(self, "_patch_hw_exit_lc_dist", 2000.0))"""

CARROT_SERV_PAUSE_OLD = "      if 0 <= x_dist_to_turn < atc_start_dist and atc_type in [\"fork left\", \"fork right\"]:"
CARROT_SERV_PAUSE_NEW = "      if 0 <= x_dist_to_turn < min(atc_start_dist, 400.0) and atc_type in [\"fork left\", \"fork right\"]:  # [IONIQ5N_V4_PAUSE_400M]"

CARROT_SERV_ANCHOR = "    ### TBT 속도제어"
CARROT_SERV_BRIDGE = """    ### [IONIQ5N_CAN_ATC_NOO_PATCH] 순정 CAN(ADASIS v2) 기반 ATC/NOO 브리지 (v4, 1 Hz 파라미터 캐시)
    if getattr(self, "_patch_serv_cnt", 0) <= 0:
      self._patch_serv_cnt = 10
      def _read_patch_i(key, default):
        raw = None
        try:
          raw = self.params.get(key)
        except Exception:
          raw = None
        if raw is None:
          try:
            pf = f"/data/params/d/{key}"
            if os.path.exists(pf):
              with open(pf, "r", encoding="utf-8") as fh:
                raw = fh.read()
          except Exception:
            raw = None
        if raw is None:
          return default
        if isinstance(raw, bool):
          return 1 if raw else 0
        txt = raw.decode("utf-8", errors="ignore").strip() if isinstance(raw, (bytes, bytearray)) else str(raw).strip()
        if not txt:
          return default
        if txt.lower() in ("true", "on", "yes"):
          return 1
        if txt.lower() in ("false", "off", "no"):
          return 0
        try:
          return int(round(float(txt)))
        except Exception:
          return default
      self._patch_can_atc_en = bool(_read_patch_i("PatchCanAtcEnable", 1))
      self._patch_noo_fork_cap = float(max(40, min(100, _read_patch_i("PatchCanNooForkMaxSpeed", 70))))
      self._patch_noo_arm_dist = float(max(300, min(1000, _read_patch_i("PatchCanNooArmDist", 600))))
      self._patch_hw_exit_lc_dist = float(max(500, min(2000, _read_patch_i("PatchCanHwExitLcDist", 2000))))
    else:
      self._patch_serv_cnt -= 1

    self._patch_hw_link_class = int(getattr(CS, "vehicleNaviLinkClass", 0)) if CS is not None else 0
    _patch_can_fork_cap_dist = 0.0
    if CS is not None and not self._external_route_connected() and getattr(self, "_patch_can_atc_en", True) and bool(getattr(CS, "vehicleNaviCurveRouteActive", False)):
      can_turn_info = int(getattr(CS, "vehicleNaviTurnInfo", -1))
      can_turn_dist = float(getattr(CS, "vehicleNaviTurnDistance", 0.0))
      can_seg_lim = float(getattr(CS, "vehicleNaviSegmentSpeedLimit", 0.0))
      if getattr(CS, "speedLimit", 0) <= 0 and can_seg_lim >= 30.0:
        self.nRoadLimitSpeed = int(can_seg_lim)
      if can_turn_info > 0 and can_turn_dist > 0.0:
        self.xTurnInfo = can_turn_info
        self.xDistToTurn = can_turn_dist
        self.xTurnInfoNext = int(getattr(CS, "vehicleNaviTurnNextInfo", -1))
        self.xDistToTurnNext = float(getattr(CS, "vehicleNaviTurnNextDistance", 0.0))
        can_lanes = int(getattr(CS, "vehicleNaviTurnNextLanes", 0))
        self.nTBTNextRoadWidth = max(5.0, min(14.0, can_lanes * 3.5)) if can_lanes > 0 else 7.0
        can_dest = float(getattr(CS, "vehicleNaviDestDistance", 0.0))
        if can_dest > 0.0:
          self.nGoPosDist = int(can_dest)
        if can_turn_info in (3, 4) and can_turn_dist <= getattr(self, "_patch_noo_arm_dist", 600.0):
          _patch_can_fork_cap_dist = can_turn_dist
        if can_turn_dist <= 2050.0:
          self.active_carrot = max(self.active_carrot, 6)
"""

CARROT_SERV_FORK_CAP_ANCHOR = "    atc_desired, self.atcType, self.atcSpeed, self.atcDist = self.update_auto_turn(v_ego*3.6, sm, self.xTurnInfo, self.xDistToTurn, True)"
CARROT_SERV_FORK_CAP_ADD = """    if _patch_can_fork_cap_dist > 0.0:  # [IONIQ5N_FORK_CAP]
      _fcap = getattr(self, "_patch_noo_fork_cap", 70.0)
      _fcap_spd = self.calculate_current_speed(_patch_can_fork_cap_dist - self.atcDist, _fcap, 2.0, self.autoNaviSpeedDecelRate)
      atc_desired = min(atc_desired, _fcap_spd)"""

# ---------------------------------------------------------------------------
# 7. signal_road_policy.py (v4: Stock CAN highway LinkClass==1 fallback for 2km window)
# ---------------------------------------------------------------------------
SIGNAL_ROAD_OLD = """    if not (sm.seen['carrotNavi'] and sm.valid['carrotNavi'] and sm.alive['carrotNavi']):
      return False"""
SIGNAL_ROAD_NEW = """    if not (sm.seen['carrotNavi'] and sm.valid['carrotNavi'] and sm.alive['carrotNavi']):  # [IONIQ5N_V4_HW_CAN]
      if 'carState' in sm.services and sm.alive['carState'] and sm.valid['carState']:
        return int(getattr(sm['carState'], 'vehicleNaviLinkClass', 0)) == 1
      return False"""

# ---------------------------------------------------------------------------
# 8. tbt_signal.py (v4: Support BOTH left (1) and right (2) native TBT/overtake lamp lease)
# ---------------------------------------------------------------------------
TBT_SIGNAL_FULL = '''"""Short native TBT/Overtake lamp permission; persistent lamp-isolation mask remains."""
# [IONIQ5N_V4_TBT_SIGNAL]
import math


def lane_request_direction(journal, now):
  """Return (request_id, direction) where direction is 1 (left) or 2 (right), else (None, 0)."""
  stamp = journal.get('time')
  request = journal.get('tbt_lane_request')
  direction = journal.get('direction', 0)
  mask = journal.get('mask', 0)
  if (type(stamp) in (int, float) and math.isfinite(stamp) and 0 <= now - stamp < .2 and
      direction in (1, 2) and type(mask) is int and (mask & direction) != 0 and
      isinstance(request, str) and 0 < len(request) <= 100):
    return request, direction
  return None, 0


def lane_request(journal, now):
  req, _ = lane_request_direction(journal, now)
  return req
'''

# ---------------------------------------------------------------------------
# 9. atc_gap.py (v4: Speed-scaled L/R front gap >= max(12m, v_ego * gap_sec) + front corner radar)
# ---------------------------------------------------------------------------
ATC_GAP_FULL = '''"""Shared speed-scaled front-gap admission for ATC / NOO / Auto-Overtake (Left & Right)."""
# [IONIQ5N_V4_ATC_GAP]
import math

FRONT_GAP_MIN_M = 12.0
FRONT_PREDICT_SEC = 3.0
DEFAULT_GAP_SEC = 0.9


def side_front_clear(radar, side='right', v_ego=None, gap_sec=DEFAULT_GAP_SEC, cs=None):
  """Check full target-lane radar list + front corner radar with speed-scaled minimum gap."""
  try:
    errors = radar.radarErrors
    if any((errors.canError, errors.radarFault, errors.wrongConfig, errors.radarUnavailableTemporary)):
      return False
    ve = float(v_ego) if (v_ego is not None and math.isfinite(v_ego)) else 0.0
    gs = max(0.5, min(1.5, float(gap_sec)))
    min_now = max(FRONT_GAP_MIN_M, ve * gs)
    min_pred = max(10.0, ve * (gs * 0.8))

    # Also check Hyundai front-corner radar distance (0x162/0x1EA) if provided
    if cs is not None:
      c_dist = float(getattr(cs, 'leftLongDist' if side == 'left' else 'rightLongDist', 0.0))
      if math.isfinite(c_dist) and 0.1 < c_dist < min_now:
        return False

    leads = (*radar.leadsLeft, radar.leadLeft) if side == 'left' else (*radar.leadsRight, radar.leadRight)
    for lead in leads:
      if not lead.status:
        continue
      distance = lead.dRel
      if not math.isfinite(distance):
        return False
      if distance < 0:
        continue  # Rear admission is handled by OEM BSD + 0x162/0x1EA 20m rear gate.
      relative_speed = lead.vRel
      if not math.isfinite(relative_speed):
        return False
      if distance < min_now or (distance + relative_speed * FRONT_PREDICT_SEC) < min_pred:
        return False
    return True
  except (AttributeError, TypeError, ValueError):
    return False


def right_front_clear(radar, v_ego=None, gap_sec=DEFAULT_GAP_SEC, cs=None):
  return side_front_clear(radar, 'right', v_ego=v_ego, gap_sec=gap_sec, cs=cs)


def left_front_clear(radar, v_ego=None, gap_sec=DEFAULT_GAP_SEC, cs=None):
  return side_front_clear(radar, 'left', v_ego=v_ego, gap_sec=gap_sec, cs=cs)
'''

# ---------------------------------------------------------------------------
# 10. side_state.py (v4: Eliminate 6.8m cut-in gap!)
# ---------------------------------------------------------------------------
SIDE_STATE_CONST_OLD = """SIDE_LEAD_CLOSE_DREL = 5.0
SIDE_LEAD_MIN_GAP_BASE = 6.0
SIDE_LEAD_MIN_GAP_TIME = 0.30
SIDE_LEAD_MIN_GAP_MAX = 12.0"""
SIDE_STATE_CONST_NEW = """SIDE_LEAD_CLOSE_DREL = 9.0  # [IONIQ5N_V4_SIDE_SAFE]
SIDE_LEAD_MIN_GAP_BASE = 10.0
SIDE_LEAD_MIN_GAP_TIME = 0.55
SIDE_LEAD_MIN_GAP_MAX = 18.0"""

SIDE_STATE_RETURN_OLD = "    return d_rel < min_gap and v_rel < 1.0"
SIDE_STATE_RETURN_NEW = "    return (d_rel < min_gap and v_rel < 2.5) or (d_rel < max(SIDE_LEAD_CLOSE_DREL, v_ego * 0.45))  # [IONIQ5N_V4_CLOSE_GUARD]"

# ---------------------------------------------------------------------------
# 11. hyundai_kick.py (v4: Support BOTH left(3) and right(4) for tbt_lane_request)
# ---------------------------------------------------------------------------
KICK_REQ_OLD = """        self.tbt_lane_id = (ident if side == 4 and isinstance(hold, dict) and hold.get('source') == 'lane' and
                            record.get('tbt_lane_request') == ident else None)"""
KICK_REQ_NEW = """        self.tbt_lane_id = (ident if side in (3, 4) and isinstance(hold, dict) and hold.get('source') == 'lane' and
                            record.get('tbt_lane_request') == ident else None)  # [IONIQ5N_V4_KICK_LR]"""

KICK_ISO_OLD = """          tbt = (direction == 2 and self.ready and self.tbt_lane_id is not None and
                 self.request_id == self.tbt_lane_id == self.record.get('tbt_lane_request') == hold.get('id') and
                 hold.get('source') == 'lane' and hold.get('direction') == 'right' and self.record.get('ok') is True and
                 fresh(self.record.get('stamp'), now, .2))
          # Never repurpose another indication's mask. Our own acknowledgement
          # may renew the same request; the mask itself is always retained.
          if tbt and model is not None and (model.meta.indicatorIsolationMask == 0 or lane_request(previous, now) == self.tbt_lane_id):"""
KICK_ISO_NEW = """          _exp_dir = 'left' if direction == 1 else 'right'  # [IONIQ5N_V4_ISO_LR]
          tbt = (direction in (1, 2) and self.ready and self.tbt_lane_id is not None and
                 self.request_id == self.tbt_lane_id == self.record.get('tbt_lane_request') == hold.get('id') and
                 hold.get('source') == 'lane' and hold.get('direction') == _exp_dir and self.record.get('ok') is True and
                 fresh(self.record.get('stamp'), now, .2))
          # Allow opposite-direction handover (e.g. left overtake -> right return) as long as THIS direction's
          # isolation bit is clear, while still never repurposing the same side's stale mask.
          if tbt and model is not None and ((model.meta.indicatorIsolationMask & direction) == 0 or lane_request(previous, now) == self.tbt_lane_id):"""

# ---------------------------------------------------------------------------
# 12. desire_helper.py (v4: L+R TBT signal w/ 1.2s pre-signal hold, strict 5-gate, no solid-line/no-blinker bypass)
# ---------------------------------------------------------------------------
DH_IMPORT_TBT_OLD = "from openpilot.common.tbt_signal import lane_request"
DH_IMPORT_TBT_NEW = "from openpilot.common.tbt_signal import lane_request, lane_request_direction  # [IONIQ5N_V4_DH_IMPORT]"

DH_IMPORT_GAP_OLD = "from openpilot.selfdrive.controls.lib.desire_lib.atc_gap import right_front_clear"
DH_IMPORT_GAP_NEW = "from openpilot.selfdrive.controls.lib.desire_lib.atc_gap import right_front_clear, left_front_clear, side_front_clear  # [IONIQ5N_V4_DH_GAP]"

DH_INIT_OLD = "    self.tbt_lane_signal = False"
DH_INIT_NEW = """    self.tbt_lane_signal = False  # [IONIQ5N_V4_DH_INIT]
    self.tbt_lane_signal_dir = BLINKER_NONE
    self.tbt_lamp_lit_dir = BLINKER_NONE
    self.tbt_lamp_lit_since = 0.0
    self.patchCanLeftAtcAutoLc = True
    self.patchCanSideSafeGapSec = 0.9
    self.patchCanKickEnabled = False"""

DH_PARAMS_TBT_OLD = "      self.tbt_lane_signal = bool(self.kick_supported and kick and mode == 2 and lane_request(journal, now))"
DH_PARAMS_TBT_NEW = """      _tbt_req, _tbt_dir = lane_request_direction(journal, now) if (self.kick_supported and kick and mode == 2) else (None, 0)  # [IONIQ5N_V4_DH_TBT]
      self.tbt_lane_signal = bool(_tbt_req)
      self.tbt_lane_signal_dir = (BLINKER_LEFT if _tbt_dir == 1 else BLINKER_RIGHT if _tbt_dir == 2 else BLINKER_NONE)
      self.patchCanKickEnabled = bool(self.kick_supported and kick and mode == 2)"""

DH_PARAMS_100_ANCHOR = "      self.laneChangeLeverWait = self.params.get_bool(\"LaneChangeLeverWait\")"
DH_PARAMS_100_ADD = """      def _dh_read_patch_int(k, dflt):  # [IONIQ5N_V4_DH_PARAMS]
        raw = None
        try:
          raw = self.params.get(k)
        except Exception:
          raw = None
        if raw is None:
          try:
            with open(f"/data/params/d/{k}", "r", encoding="utf-8") as _fh:
              raw = _fh.read()
          except Exception:
            raw = None
        if raw is None:
          return dflt
        if isinstance(raw, bool):
          return 1 if raw else 0
        txt = raw.decode("utf-8", errors="ignore").strip() if isinstance(raw, (bytes, bytearray)) else str(raw).strip()
        if not txt:
          return dflt
        if txt.lower() in ("true", "on", "yes"):
          return 1
        if txt.lower() in ("false", "off", "no"):
          return 0
        try:
          return int(round(float(txt)))
        except Exception:
          return dflt
      self.patchCanLeftAtcAutoLc = bool(_dh_read_patch_int("PatchCanLeftAtcAutoLc", 1))
      self.patchCanSideSafeGapSec = max(0.5, min(1.5, float(_dh_read_patch_int("PatchCanSideSafeGapSec", 9)) * 0.1))"""

DH_TBT_ADMIT_OLD = """    if (self.tbt_lane_signal and valid and lamps == BLINKER_RIGHT and st == BLINKER_NONE and
        self._manual_signal_direction == BLINKER_NONE and carstate.vEgo >= LANE_CHANGE_SPEED_MIN and
        not carstate.steeringPressed and not getattr(carstate, 'blinkerLever', 0) and
        getattr(carstate, 'turnSignalDriverValid', False) and getattr(carstate, 'turnSignalDriverDirection', 0) == 0):
      st = BLINKER_RIGHT"""
DH_TBT_ADMIT_NEW = """    _now_sig = time.monotonic()  # [IONIQ5N_V4_PRE_SIGNAL]
    if lamps in (BLINKER_LEFT, BLINKER_RIGHT):
      if self.tbt_lamp_lit_dir != lamps:
        self.tbt_lamp_lit_dir = lamps
        self.tbt_lamp_lit_since = _now_sig
    else:
      self.tbt_lamp_lit_dir = BLINKER_NONE
      self.tbt_lamp_lit_since = 0.0
    if (self.tbt_lane_signal_dir in (BLINKER_LEFT, BLINKER_RIGHT) and valid and lamps == self.tbt_lane_signal_dir and
        st == BLINKER_NONE and self._manual_signal_direction == BLINKER_NONE and carstate.vEgo >= LANE_CHANGE_SPEED_MIN and
        not carstate.steeringPressed and not getattr(carstate, 'blinkerLever', 0) and
        getattr(carstate, 'turnSignalDriverValid', False) and getattr(carstate, 'turnSignalDriverDirection', 0) == 0):
      # Require visible physical blinker pre-signal (>= 1.2s) before admitting auto lane change steering!
      if self.tbt_lamp_lit_dir == self.tbt_lane_signal_dir and self.tbt_lamp_lit_since > 0.0 and (_now_sig - self.tbt_lamp_lit_since) >= 1.2:
        st = self.tbt_lane_signal_dir"""

DH_MANUAL_LEFT_OLD = """    atc_lane_change_manual_only = (
      atc_lane_change_requested and
      not driver_enabled and
      self.atc_type in ("fork left", "atc left")
    )"""
DH_MANUAL_LEFT_NEW = """    atc_lane_change_manual_only = (  # [IONIQ5N_V4_LEFT_AUTO]
      atc_lane_change_requested and
      not driver_enabled and
      self.atc_type in ("fork left", "atc left") and
      not self.patchCanLeftAtcAutoLc
    )"""

DH_DASHED_CLEAR_OLD = """    atc_dashed_clear = (
      atc_lane_change_only and self.atc_type in ('fork right', 'atc right') and
      self.lane_change_state == LaneChangeState.preLaneChange and self.laneChangeNeedTorque == 0 and
      (not self.next_lane_change or self.atc_repeat_crossed) and
      atc_valid and lateral_active and carstate.canValid and not trailer_maneuver_blocked and
      math.isfinite(v_ego) and not below_lane_change_speed and not carstate.steeringPressed and not self.desire_disable_count and
      not getattr(carstate, 'cruiseCancelState', False) and str(getattr(carstate, 'gearShifter', '')) == 'drive' and
      not getattr(carstate, 'steerFaultTemporary', True) and not getattr(carstate, 'steerFaultPermanent', True) and
      line_stamp > 0 and 0 <= atc_now - line_stamp < .35 and
      side.lane_line_info_raw in (15, 35) and side.lane_change_available and
      side.bsd_hold_counter == 0 and not side.side_object_detected and
      not getattr(carstate, 'rightBlindspot', True) and getattr(carstate, 'tbtRearInputsAvailable', False) and
      not getattr(carstate, 'tbtRightRearBlocked', True) and right_front_clear(radarState)
    )"""
DH_DASHED_CLEAR_NEW = """    _is_left_atc = self.atc_type in ('fork left', 'atc left')  # [IONIQ5N_V4_SAFE_GATE]
    _side_name = 'left' if _is_left_atc else 'right'
    _rear_blk = getattr(carstate, 'tbtLeftRearBlocked', True) if _is_left_atc else getattr(carstate, 'tbtRightRearBlocked', True)
    _bsd_now = getattr(carstate, 'leftBlindspot', True) if _is_left_atc else getattr(carstate, 'rightBlindspot', True)
    _exp_lamp = BLINKER_LEFT if _is_left_atc else BLINKER_RIGHT
    _lamp_pre_ok = (self.tbt_lamp_lit_dir == _exp_lamp and self.tbt_lamp_lit_since > 0.0 and (atc_now - self.tbt_lamp_lit_since) >= 1.2)
    _lamp_ok = (not self.patchCanKickEnabled) or _lamp_pre_ok
    _atc_dir_allowed = (self.atc_type in ('fork right', 'atc right')) or (self.patchCanLeftAtcAutoLc and _is_left_atc)
    atc_dashed_clear = (
      atc_lane_change_only and _atc_dir_allowed and side is not None and _lamp_ok and
      self.lane_change_state == LaneChangeState.preLaneChange and self.laneChangeNeedTorque == 0 and
      (not self.next_lane_change or self.atc_repeat_crossed) and
      atc_valid and lateral_active and carstate.canValid and not trailer_maneuver_blocked and
      math.isfinite(v_ego) and not below_lane_change_speed and not carstate.steeringPressed and not self.desire_disable_count and
      not getattr(carstate, 'cruiseCancelState', False) and str(getattr(carstate, 'gearShifter', '')) == 'drive' and
      not getattr(carstate, 'steerFaultTemporary', True) and not getattr(carstate, 'steerFaultPermanent', True) and
      line_stamp > 0 and 0 <= atc_now - line_stamp < .35 and
      side.lane_line_info_raw in (15, 35) and side.lane_change_available and
      side.bsd_hold_counter == 0 and not side.side_object_detected and
      not _bsd_now and getattr(carstate, 'tbtRearInputsAvailable', False) and
      not _rear_blk and side_front_clear(radarState, _side_name, v_ego=v_ego, gap_sec=self.patchCanSideSafeGapSec, cs=carstate)
    )"""

# Seal auto_lane_change_trigger bypass so pure ATC never crosses solid lines or skips rear/front radar!
DH_SEAL_BYPASS_OLD = """              if can_start and atc_lane_change_only and not torque_applied and side.lane_line_info_mod == 5:
                can_start = atc_dashed_ready"""
DH_SEAL_BYPASS_NEW = """              # [IONIQ5N_V4_NO_BYPASS] Never allow pure ATC or native TBT/overtake auto-LC to cross solid lines or skip radar/BSD safety!
              if can_start and atc_lane_change_only and not torque_applied:
                can_start = atc_dashed_ready
              if can_start and self.tbt_lane_signal_dir in (BLINKER_LEFT, BLINKER_RIGHT) and driver_enabled and not torque_applied and side is not None:
                _tside = 'left' if self.tbt_lane_signal_dir == BLINKER_LEFT else 'right'
                _trear = getattr(carstate, 'tbtLeftRearBlocked', True) if _tside == 'left' else getattr(carstate, 'tbtRightRearBlocked', True)
                _tbsd = getattr(carstate, 'leftBlindspot', True) if _tside == 'left' else getattr(carstate, 'rightBlindspot', True)
                if (side.lane_line_info_raw not in (15, 35) or _tbsd or _trear or
                    side.bsd_hold_counter > 0 or side.side_object_detected or
                    not side_front_clear(radarState, _tside, v_ego=v_ego, gap_sec=self.patchCanSideSafeGapSec, cs=carstate)):
                  can_start = False"""

# ---------------------------------------------------------------------------
# 13. tools/jetlink/blink_tbt.py (v4: Symmetric L+R TBT Blinker + Safe Highway Auto-Overtake!)
# ---------------------------------------------------------------------------
BLINK_TBT_FULL = '''"""TBT (Left & Right) + Safe Highway Auto-Overtake physical SPAS indicator controller."""
# [IONIQ5N_V4_BLINK_TBT]
import math
from openpilot.common.atc_params import RIGHT_LANE_CHANGE_MAX_M
from openpilot.selfdrive.controls.lib.desire_lib.constants import LANE_CHANGE_SPEED_MIN
from openpilot.selfdrive.controls.lib.desire_lib.atc_gap import (
  right_front_clear as right_front_clear,
  left_front_clear as left_front_clear,
  side_front_clear as side_front_clear,
)

CONFIRM_SEC = 1.0
OVERTAKE_CONFIRM_SEC = 1.5
REPEAT_DELAY_SEC = 2.0
START_TIMEOUT_SEC = 5.0
MANEUVER_TIMEOUT_SEC = 15.0
TBT_DISTANCE_MAX_M = 250.0
INDICATOR_SPEED_MIN = 10 / 3.6


def _read_param_int(params, key, default):
  if params is None:
    return default
  try:
    raw = params.get(key)
    if raw is None:
      return default
    txt = raw.decode('utf-8', errors='ignore').strip() if isinstance(raw, (bytes, bytearray)) else str(raw).strip()
    if not txt:
      return default
    low = txt.lower()
    if low in ('true', 'on', 'yes'):
      return 1
    if low in ('false', 'off', 'no'):
      return 0
    return int(round(float(txt)))
  except Exception:
    return default


def side_geometry_ok(cs, model, side):
  """Verify adjacent lane exists, width/edge clear, dashed white/blue line only, and rear 20m/BSD clear."""
  meta = model.meta
  try:
    if side == 'left':
      if getattr(cs, 'leftBlindspot', True) or getattr(cs, 'tbtLeftRearBlocked', True):
        return False
      if not getattr(cs, 'tbtRearInputsAvailable', False):
        return False
      if not (meta.laneChangeAvailableLeft and 2.5 < meta.laneWidthLeft < 5.0):
        return False
      if not (model.laneLineProbs[1] > .5 and model.laneLineProbs[0] > .5):
        return False
      if not all(math.isfinite(model.roadEdges[0].y[i]) and
                 model.laneLines[1].y[i] - model.roadEdges[0].y[i] >= 2.5 for i in (0, 4, 8)):
        return False
      # Strictly dashed white (15) or blue (35) — NEVER yellow center line (2x) or solid!
      return cs.leftLaneLine in (15, 35)
    else:
      if getattr(cs, 'rightBlindspot', True) or getattr(cs, 'tbtRightRearBlocked', True):
        return False
      if not getattr(cs, 'tbtRearInputsAvailable', False):
        return False
      if not (meta.laneChangeAvailableRight and 2.5 < meta.laneWidthRight < 5.0):
        return False
      if not (model.laneLineProbs[2] > .5 and model.laneLineProbs[3] > .5):
        return False
      if not all(math.isfinite(model.roadEdges[1].y[i]) and
                 model.roadEdges[1].y[i] - model.laneLines[2].y[i] >= 2.5 for i in (0, 4, 8)):
        return False
      return cs.rightLaneLine in (15, 35)
  except (AttributeError, IndexError, TypeError, ValueError):
    return False


def candidate(cs, model, nav, distance_limit=TBT_DISTANCE_MAX_M, side='right'):
  """Check TBT lane-change eligibility for either 'left' or 'right'."""
  meta = model.meta
  try:
    allowed_turns = (1, 3) if side == 'left' else (2, 4)
    return (nav.xTurnInfo in allowed_turns and math.isfinite(nav.xDistToTurn) and
            0 < nav.xDistToTurn <= distance_limit and
            math.isfinite(cs.vEgo) and cs.vEgo >= INDICATOR_SPEED_MIN and
            str(cs.gearShifter) == 'drive' and cs.canValid and not cs.trailerConnected and
            not cs.steeringPressed and not cs.steerFaultTemporary and not cs.steerFaultPermanent and
            side_geometry_ok(cs, model, side) and
            len(meta.desireState) >= 3 and meta.desireState[1] + meta.desireState[2] <= .1)
  except (AttributeError, IndexError, TypeError, ValueError):
    return False


class TbtBlinker:
  def __init__(self):
    self.phase = 'idle'
    self.ready_since = None
    self.started = 0.0
    self.completed = 0.0
    self.last_distance = None
    self.last_time = None
    self.reason = 'idle'
    self.display_only = False
    self.side = 'right'

  def cancel(self, reason):
    self.phase, self.ready_since, self.reason = 'cancelled', None, reason
    return None

  def update(self, now, *, enabled, valid, cs, model, nav, manual=False, busy=False,
             front_clear=False, front_clear_left=False, left_enabled=False,
             distance_limit=TBT_DISTANCE_MAX_M):
    gap = self.last_time is not None and not 0 <= now - self.last_time <= .35
    self.last_time = now
    if not enabled or not math.isfinite(distance_limit) or not 0 < distance_limit <= RIGHT_LANE_CHANGE_MAX_M:
      self.phase, self.ready_since, self.last_distance = 'idle', None, None
      self.reason = 'disabled'
      return None
    if not valid or gap:
      self.ready_since = None
      return self.cancel('inputs') if self.phase in ('waiting', 'changing', 'finishing') else None

    distance = nav.xDistToTurn
    if nav.xTurnInfo in (2, 4):
      req_side = 'right'
      side_front_ok = front_clear
    elif left_enabled and nav.xTurnInfo in (1, 3):
      req_side = 'left'
      side_front_ok = front_clear_left
    else:
      self.phase, self.ready_since, self.last_distance = 'idle', None, None
      self.reason = 'route'
      return None

    if not math.isfinite(distance) or distance <= 0 or distance > distance_limit:
      self.phase, self.ready_since, self.last_distance = 'idle', None, None
      self.reason = 'route'
      return None
    if req_side != self.side and self.phase in ('idle', 'cancelled', 'cooldown'):
      self.side = req_side
      self.phase, self.ready_since, self.last_distance = 'idle', None, None
    elif req_side != self.side:
      return self.cancel('side_changed')

    if str(getattr(model.meta, 'desire', 'none')) in ('turnLeft', 'turnRight'):
      return self.cancel('turn_started')
    previous, self.last_distance = self.last_distance, distance
    if previous is not None and distance > previous + 30:
      return self.cancel('route_jump')
    opp_blinker = cs.rightBlinker if self.side == 'left' else cs.leftBlinker
    if manual or cs.steeringPressed or opp_blinker:
      if self.phase == 'idle':
        self.ready_since, self.reason = None, 'driver'
        return None
      return self.cancel('driver')
    if busy and self.phase in ('waiting', 'changing', 'finishing'):
      return self.cancel('atc')
    if self.phase == 'cancelled':
      return None

    state, direction = str(model.meta.laneChangeState), str(model.meta.laneChangeDirection)
    active = state in ('laneChangeStarting', 'laneChangeFinishing')
    if self.phase in ('waiting', 'changing', 'finishing'):
      if now - self.started > MANEUVER_TIMEOUT_SEC or (active and direction != self.side):
        return self.cancel('maneuver')
      if active:
        self.phase = 'finishing' if state == 'laneChangeFinishing' else 'changing'
      elif self.phase == 'finishing':
        self.phase, self.completed, self.ready_since = 'cooldown', now, None
        self.reason = 'completed'
        return None
      elif self.phase == 'changing':
        return self.cancel('interrupted')
      elif now - self.started >= START_TIMEOUT_SEC and not self.display_only:
        return self.cancel('start_timeout')
      elif not side_front_ok:
        return self.cancel('front')
      elif not candidate(cs, model, nav, distance_limit, side=self.side):
        return self.cancel('start')
      self.reason = self.phase
      return ('tbt_display' if self.display_only else 'lane', self.side)

    if self.phase == 'cooldown' and now - self.completed < REPEAT_DELAY_SEC:
      return None
    expected_atc = ('atc left', 'fork left') if self.side == 'left' else ('atc right', 'fork right')
    preparing = (state == 'preLaneChange' and direction == self.side and nav.atcType in expected_atc)
    _side_mask_bit = 1 if self.side == 'left' else 2
    if cs.vEgo >= LANE_CHANGE_SPEED_MIN and (getattr(model.meta, 'indicatorIsolationMask', 0) & _side_mask_bit):
      self.ready_since, self.reason = None, 'isolation'
      return None
    if ((state != 'off' and not preparing) or cs.leftBlinker or cs.rightBlinker or busy or
        not side_front_ok or not candidate(cs, model, nav, distance_limit, side=self.side)):
      self.ready_since = None
      self.reason = 'waiting_conditions'
      return None
    self.ready_since = now if self.ready_since is None else self.ready_since
    if now - self.ready_since < CONFIRM_SEC:
      self.reason = 'confirming'
      return None
    self.phase, self.started, self.reason = 'waiting', now, 'trigger'
    self.display_only = cs.vEgo < LANE_CHANGE_SPEED_MIN
    return ('tbt_display' if self.display_only else 'lane', self.side)


class AutoOvertakeBlinker:
  """5-layer safety-gated highway auto-overtake with hard 2km fork veto & optional right-lane return."""
  SLOW_LEAD_HOLD_SEC = 4.0
  COOLDOWN_SEC = 15.0
  RETURN_MIN_HOLD_SEC = 6.0

  def __init__(self):
    self.phase = 'idle'  # idle | waiting | changing | finishing | passed | returning_wait | returning | cooldown
    self.side = 'left'
    self.slow_since = None
    self.ready_since = None
    self.started = 0.0
    self.overtaken_at = 0.0
    self.cooldown_until = 0.0
    self.last_time = None
    self.reason = 'idle'

  def _abort(self, reason, now=None, cooldown=5.0):
    self.phase = 'cooldown' if now is not None else 'idle'
    if now is not None:
      self.cooldown_until = max(self.cooldown_until, now + cooldown)
    self.slow_since = self.ready_since = None
    self.reason = reason
    return None

  @staticmethod
  def _left_lane_faster(radar, lead_v):
    """Ensure the left lane is either clear or meaningfully faster than the slow lead (+10 kph)."""
    try:
      ll = radar.leadLeft
      if ll.status and math.isfinite(ll.dRel) and 0 < ll.dRel < 75.0:
        if float(ll.vLead) < float(lead_v) + (10.0 / 3.6):
          return False
      return True
    except Exception:
      return False

  def update(self, now, *, enabled, valid, cs, model, nav, radar, params=None,
             manual=False, busy=False, gap_sec=0.9):
    gap = self.last_time is not None and not 0 <= now - self.last_time <= .35
    self.last_time = now
    if not enabled or not valid or gap or cs is None or model is None or radar is None:
      self.slow_since = self.ready_since = None
      if self.phase in ('waiting', 'changing', 'finishing', 'returning_wait', 'returning'):
        return self._abort('disabled', now, 5.0)
      self.phase, self.reason = 'idle', 'disabled'
      return None

    # Read live-tunable overtake thresholds
    allow_return = bool(_read_param_int(params, 'PatchCanAutoOvertakeReturn', 1))
    min_spd_ms = max(60, min(110, _read_param_int(params, 'PatchCanOvertakeMinSpeed', 70))) / 3.6
    spd_diff_ms = max(10, min(30, _read_param_int(params, 'PatchCanOvertakeSpeedDiff', 15))) / 3.6
    block_dist = float(max(500, min(2500, _read_param_int(params, 'PatchCanOvertakeBlockDist', 2000))))

    # HARD VETO #1: Highway mainline only (LinkClass == 1)
    if int(getattr(cs, 'vehicleNaviLinkClass', 0)) != 1:
      return self._abort('not_highway', now, 3.0) if self.phase != 'idle' else None

    # HARD VETO #2: Upcoming highway fork / turn within block_dist (default 2000m) -> NEVER overtake!
    if nav is not None and nav.xTurnInfo in (1, 2, 3, 4, 7) and 0 < float(nav.xDistToTurn) <= block_dist:
      self.slow_since = self.ready_since = None
      if self.phase != 'idle':
        return self._abort('fork_veto_2km', now, 5.0)
      self.reason = 'fork_veto_2km'
      return None

    # HARD VETO #3: Driver input / fault / brake / sharp curve
    if (manual or cs.steeringPressed or cs.brakePressed or cs.gasPressed or
        not cs.canValid or cs.trailerConnected or str(cs.gearShifter) != 'drive' or
        cs.steerFaultTemporary or cs.steerFaultPermanent or abs(float(cs.steeringAngleDeg)) > 15.0):
      return self._abort('driver_or_fault', now, 8.0) if self.phase != 'idle' else None

    v_ego = float(cs.vEgo)
    v_cruise = float(getattr(cs, 'vCruise', 0.0)) / 3.6 if float(getattr(cs, 'vCruise', 0.0)) > 1.0 else float(cs.cruiseState.speed)
    curv_tgt = float(getattr(cs, 'vehicleNaviCurveTargetSpeed', 0.0))
    if curv_tgt > 0 and curv_tgt < v_cruise * 3.6 - 5.0:
      return self._abort('curve_ahead', now, 5.0) if self.phase in ('waiting', 'returning_wait') else None

    state = str(model.meta.laneChangeState)
    direction = str(model.meta.laneChangeDirection)
    active = state in ('laneChangeStarting', 'laneChangeFinishing')

    if self.phase == 'cooldown':
      if now >= self.cooldown_until:
        self.phase, self.reason = 'idle', 'idle'
      return None

    # --- Active Overtake (Left) or Return (Right) execution monitoring ---
    if self.phase in ('waiting', 'changing', 'finishing', 'returning_wait', 'returning'):
      is_ret = self.phase in ('returning_wait', 'returning')
      target_side = 'right' if is_ret else 'left'
      opp_blinker = cs.leftBlinker if target_side == 'right' else cs.rightBlinker
      if opp_blinker or busy or now - self.started > MANEUVER_TIMEOUT_SEC or (active and direction != target_side):
        return self._abort('maneuver_abort', now, 10.0)
      if active:
        self.phase = 'returning' if is_ret else ('finishing' if state == 'laneChangeFinishing' else 'changing')
        self.reason = self.phase
        return ('lane', target_side)
      if self.phase in ('finishing', 'returning'):
        if is_ret:
          return self._abort('return_complete', now, self.COOLDOWN_SEC)
        self.phase = 'passed' if allow_return else 'cooldown'
        self.overtaken_at = now
        self.cooldown_until = now + self.COOLDOWN_SEC
        self.ready_since = None
        self.reason = 'overtake_done'
        return None
      if self.phase == 'changing':
        return self._abort('interrupted', now, 10.0)
      if now - self.started >= START_TIMEOUT_SEC:
        return self._abort('start_timeout', now, 10.0)
      # Continuously re-verify ALL 5 safety gates while blinking!
      if (v_ego < min_spd_ms or not side_geometry_ok(cs, model, target_side) or
          not side_front_clear(radar, target_side, v_ego=v_ego, gap_sec=gap_sec, cs=cs)):
        return self._abort('safety_lost', now, 6.0)
      self.reason = self.phase
      return ('lane', target_side)

    # --- Post-overtake safe return to right lane ---
    if self.phase == 'passed':
      if not allow_return or now - self.overtaken_at > 35.0:
        return self._abort('return_timeout', now, self.COOLDOWN_SEC)
      if now - self.overtaken_at < self.RETURN_MIN_HOLD_SEC:
        self.reason = 'passing_hold'
        return None
      # Wait if right-side isolation bit (2) is active; left-side tail (bit 1) does NOT block right return!
      if (state != 'off' or cs.leftBlinker or cs.rightBlinker or busy or v_ego < min_spd_ms or
          (getattr(model.meta, 'indicatorIsolationMask', 0) & 2) or
          not side_geometry_ok(cs, model, 'right') or
          not side_front_clear(radar, 'right', v_ego=v_ego, gap_sec=max(gap_sec, 1.0), cs=cs)):
        self.ready_since = None
        self.reason = 'return_wait_safe'
        return None
      self.ready_since = now if self.ready_since is None else self.ready_since
      if now - self.ready_since < OVERTAKE_CONFIRM_SEC:
        self.reason = 'return_confirming'
        return None
      self.phase, self.started, self.reason = 'returning_wait', now, 'return_trigger'
      return ('lane', 'right')

    # --- Idle: evaluate slow lead & 5-layer left-side safety gate ---
    if (state != 'off' or cs.leftBlinker or cs.rightBlinker or busy or v_ego < min_spd_ms or
        v_cruise < min_spd_ms + 2.0 or (getattr(model.meta, 'indicatorIsolationMask', 0) & 1)):
      self.slow_since = self.ready_since = None
      self.reason = 'idle_cond'
      return None

    lead = radar.leadOne
    slow_lead = (lead.status and math.isfinite(lead.dRel) and 15.0 <= lead.dRel <= 80.0 and
                 math.isfinite(lead.vLead) and (v_cruise - float(lead.vLead)) >= spd_diff_ms and
                 (v_cruise - v_ego) >= spd_diff_ms * 0.6)
    if not slow_lead:
      self.slow_since = self.ready_since = None
      self.reason = 'no_slow_lead'
      return None
    self.slow_since = now if self.slow_since is None else self.slow_since
    if now - self.slow_since < self.SLOW_LEAD_HOLD_SEC:
      self.reason = 'slow_lead_confirm'
      return None

    if (not side_geometry_ok(cs, model, 'left') or
        not side_front_clear(radar, 'left', v_ego=v_ego, gap_sec=gap_sec, cs=cs) or
        not self._left_lane_faster(radar, lead.vLead)):
      self.ready_since = None
      self.reason = 'left_not_safe'
      return None

    self.ready_since = now if self.ready_since is None else self.ready_since
    if now - self.ready_since < OVERTAKE_CONFIRM_SEC:
      self.reason = 'overtake_confirming'
      return None
    self.phase, self.side, self.started, self.reason = 'waiting', 'left', now, 'overtake_trigger'
    return ('lane', 'left')
'''

# ---------------------------------------------------------------------------
# 14. tools/jetlink/blink_source.py (v4: Wire L+R TbtBlinker + AutoOvertakeBlinker + L/R lease)
# ---------------------------------------------------------------------------
BS_IMPORT_OLD = "from blink_tbt import TbtBlinker, right_front_clear"
BS_IMPORT_NEW = "from blink_tbt import TbtBlinker, AutoOvertakeBlinker, right_front_clear, left_front_clear, _read_param_int  # [IONIQ5N_V4_BS_IMP]"

BS_INIT_OLD = "  tbt = TbtBlinker()"
BS_INIT_NEW = """  tbt = TbtBlinker()  # [IONIQ5N_V4_BS_INIT]
  overtake = AutoOvertakeBlinker()"""

BS_UPDATE_OLD = """    tbt_distance = right_lane_change_distance(params, highway=confirmed_highway(sm, now))
    tbt_enabled = (not spas and mode == 2 and params.get_int('AutoTurnControl') in (1, 2) and
                   tbt_distance > 0)
    front_clear = (tbt_enabled and front_radar_available and 'radarState' in sm.services and sm.valid['radarState'] and
                   sm.alive['radarState'] and fresh(sm.recv_time['radarState'], now, .35) and
                   right_front_clear(sm['radarState']))
    tbt_auto = tbt.update(now, enabled=tbt_enabled, distance_limit=tbt_distance,
                          front_clear=front_clear,
                          valid=(auto_valid and fresh(sm.recv_time['carrotMan'], now, .35) and
                                 sm['carControl'].latActive and params.get_int('LaneChangeNeedTorque') == 0),
                          cs=cs, model=sm['modelV2'] if auto_fresh else None, nav=sm['carrotMan'] if auto_fresh else None,
                          manual=bool(commands) or (fresh(feedback.get('stamp'), now, .35) and feedback.get('state') == 'driver_override'),
                          busy=auto is not None or (policy.hold is not None and tbt.phase not in ('waiting', 'changing', 'finishing')))
    if tbt_auto is not None:
      if tbt_auto[0] != 'tbt_display' or low_speed_ownership.ready(now, tbt.started, sm['modelV2'].meta,
          record_ownership):
        auto = tbt_auto"""
BS_UPDATE_NEW = """    _is_hw_now = confirmed_highway(sm, now)  # [IONIQ5N_V4_BS_UPD]
    _patch_atc_en = bool(_read_param_int(params, 'PatchCanAtcEnable', 1))
    _patch_hw_noo = bool(_read_param_int(params, 'PatchCanHighwayNooEnable', 1))
    _hw_exit_d = max(500, min(2000, _read_param_int(params, 'PatchCanHwExitLcDist', 2000)))
    tbt_distance = right_lane_change_distance(params, highway=_is_hw_now)
    # F-03 fix: Never deadlock when upstream AutoTurnControlRightLaneChange defaults to 0 while PatchCanAtcEnable=1!
    if _is_hw_now and (_patch_atc_en or _patch_hw_noo):
      tbt_distance = max(tbt_distance, float(_hw_exit_d))
    elif not _is_hw_now and _patch_atc_en and tbt_distance <= 0:
      tbt_distance = 350.0
    _gap_sec = max(0.5, min(1.5, _read_param_int(params, 'PatchCanSideSafeGapSec', 9) * 0.1))
    _left_tbt_en = bool(_read_param_int(params, 'PatchCanLeftAtcAutoLc', 1))
    _overtake_en = bool(_read_param_int(params, 'PatchCanAutoOvertakeEnable', 1))
    tbt_enabled = (not spas and mode == 2 and params.get_int('AutoTurnControl') in (1, 2) and
                   tbt_distance > 0)
    _radar_fresh = (front_radar_available and 'radarState' in sm.services and sm.valid['radarState'] and
                    sm.alive['radarState'] and fresh(sm.recv_time['radarState'], now, .35))
    front_clear = bool(tbt_enabled and _radar_fresh and right_front_clear(sm['radarState'], v_ego=cs.vEgo, gap_sec=_gap_sec, cs=cs))
    front_clear_left = bool(tbt_enabled and _left_tbt_en and _radar_fresh and left_front_clear(sm['radarState'], v_ego=cs.vEgo, gap_sec=_gap_sec, cs=cs))
    _tbt_valid = (auto_valid and fresh(sm.recv_time['carrotMan'], now, .35) and
                  sm['carControl'].latActive and params.get_int('LaneChangeNeedTorque') == 0)
    _manual_now = bool(commands) or (fresh(feedback.get('stamp'), now, .35) and feedback.get('state') == 'driver_override')
    tbt_auto = tbt.update(now, enabled=tbt_enabled, distance_limit=tbt_distance,
                          front_clear=front_clear, front_clear_left=front_clear_left, left_enabled=_left_tbt_en,
                          valid=_tbt_valid,
                          cs=cs, model=sm['modelV2'] if auto_fresh else None, nav=sm['carrotMan'] if auto_fresh else None,
                          manual=_manual_now,
                          busy=auto is not None or (policy.hold is not None and tbt.phase not in ('waiting', 'changing', 'finishing')))
    if tbt_auto is not None:
      if tbt_auto[0] != 'tbt_display' or low_speed_ownership.ready(now, tbt.started, sm['modelV2'].meta,
          record_ownership):
        auto = tbt_auto
    _ot_auto = overtake.update(now, enabled=(not spas and mode == 2 and _overtake_en and _radar_fresh),
                               valid=_tbt_valid, cs=cs,
                               model=sm['modelV2'] if auto_fresh else None,
                               nav=sm['carrotMan'] if auto_fresh else None,
                               radar=sm['radarState'] if _radar_fresh else None,
                               params=params, manual=_manual_now, gap_sec=_gap_sec,
                               busy=(auto is not None or tbt_auto is not None or
                                     (policy.hold is not None and overtake.phase not in ('waiting', 'changing', 'finishing', 'returning_wait', 'returning'))))
    if auto is None and _ot_auto is not None:
      auto = _ot_auto
      tbt_auto = _ot_auto"""

BS_LEASE_OLD = """                        'tbt_lane_request': (hold['id'] if kick and hold and not voice_hold and
                          tbt_auto == ('lane', 'right') and hold['source'] == 'lane' and hold['direction'] == 'right' else None),"""
BS_LEASE_NEW = """                        'tbt_lane_request': (hold['id'] if kick and hold and not voice_hold and
                          tbt_auto in (('lane', 'left'), ('lane', 'right')) and hold['source'] == 'lane' and hold['direction'] == tbt_auto[1] else None),  # [IONIQ5N_V4_LEASE_LR]"""

# ---------------------------------------------------------------------------
# 15. CarrotPilot Web UI "패치 pull" button + backend action
# ---------------------------------------------------------------------------
ACTIONS_ANCHOR = '  "git_pull",'
ACTIONS_ADD = '  "patch_git_pull",  # [IONIQ5N_CAN_ATC_NOO_PATCH]'

DISPATCHER_LOCK_OLD = '  return (action.startswith("git_") and action != "git_log") or action == "rebuild_all" or ('
DISPATCHER_LOCK_NEW = '  return (action.startswith("git_") and action != "git_log") or action in ("rebuild_all", "patch_git_pull") or (  # [IONIQ5N_REPO_LOCK]'

DISPATCHER_AFTER_GITPULL_ANCHOR = '      jobs.finish(job, ok=rc == 0, result=result)\n      return'
DISPATCHER_AFTER_GITPULL_NEW = '''      if rc == 0 and os.path.exists("/data/carrot_patch/apply_patch.py"):  # [IONIQ5N_CAN_ATC_NOO_PATCH]
        jobs.append(job, "\\n$ re-applying Ioniq5N patch after git pull...\\n")
        rc_chk = await jobs.stream_exec(job, ["python3", "/data/carrot_patch/apply_patch.py", "--repo", repo_dir, "--check"], cwd=repo_dir, timeout=45)
        if rc_chk == 0:
          await jobs.stream_exec(job, ["python3", "/data/carrot_patch/apply_patch.py", "--repo", repo_dir], cwd=repo_dir, timeout=45)
        else:
          jobs.append(job, "\\n[WARN] full patch check failed on new upstream; keeping UI Patch Pull hook only.\\n")
          await jobs.stream_exec(job, ["python3", "/data/carrot_patch/apply_patch.py", "--repo", repo_dir, "--ui-only"], cwd=repo_dir, timeout=30)
      jobs.finish(job, ok=rc == 0, result=result)
      return

    if action == "patch_git_pull":  # [IONIQ5N_CAN_ATC_NOO_PATCH]
      patch_dir = os.environ.get("CARROT_PATCH_DIR", "/data/carrot_patch")
      patch_url = os.environ.get("CARROT_PATCH_URL", "https://github.com/Golgory/carrot-ioniq5n-patch.git")
      jobs.progress(job, message="patch git fetch", current=1, total=4)
      if not os.path.isdir(os.path.join(patch_dir, ".git")):
        jobs.append(job, f"$ git clone {patch_url} {patch_dir}\\n")
        rc1 = await jobs.stream_exec(job, ["git", "clone", patch_url, patch_dir], cwd="/data", timeout=120)
      else:
        jobs.append(job, f"$ git -C {patch_dir} fetch origin && reset --hard origin/main\\n")
        rc1 = await jobs.stream_exec(job, ["bash", "-lc", f"git -C {patch_dir} fetch origin && git -C {patch_dir} reset --hard origin/main"], cwd=patch_dir, timeout=120)
      if rc1 != 0:
        jobs.finish(job, ok=False, result=jobs.result_from_log(job, rc1))
        return
      jobs.progress(job, message="clean previous patch", current=2, total=4)
      jobs.append(job, f"\\n$ python3 {patch_dir}/apply_patch.py --repo {repo_dir} --revert\\n")
      await jobs.stream_exec(job, ["python3", os.path.join(patch_dir, "apply_patch.py"), "--repo", repo_dir, "--revert"], cwd=repo_dir, timeout=45)
      jobs.progress(job, message="apply patch check", current=3, total=4)
      jobs.append(job, f"\\n$ python3 {patch_dir}/apply_patch.py --repo {repo_dir} --check\\n")
      rc2 = await jobs.stream_exec(job, ["python3", os.path.join(patch_dir, "apply_patch.py"), "--repo", repo_dir, "--check"], cwd=repo_dir, timeout=60)
      if rc2 != 0:
        await jobs.stream_exec(job, ["python3", os.path.join(patch_dir, "apply_patch.py"), "--repo", repo_dir, "--ui-only"], cwd=repo_dir, timeout=30)
        jobs.finish(job, ok=False, result=jobs.result_from_log(job, rc2))
        return
      jobs.progress(job, message="apply patch", current=4, total=4)
      jobs.append(job, f"\\n$ python3 {patch_dir}/apply_patch.py --repo {repo_dir}\\n")
      rc3 = await jobs.stream_exec(job, ["python3", os.path.join(patch_dir, "apply_patch.py"), "--repo", repo_dir], cwd=repo_dir, timeout=60)
      jobs.finish(job, ok=rc3 == 0, result=jobs.result_from_log(job, rc3))
      return'''

INDEX_BTN_ANCHOR = """              <button id="btnGitPull" class="btn git-pull-btn" type="button">
                <span>git pull</span>
                <span id="gitPullBadge" class="git-pull-btn__badge" hidden aria-label="pending commits">0</span>
              </button>"""
INDEX_BTN_NEW = INDEX_BTN_ANCHOR + """
              <button id="btnPatchGitPull" class="btn" type="button" title="Ioniq5N ATC/NOO 별도 패치 Git Pull">
                <span>패치 pull</span>
              </button>"""

INDEX_SCRIPT_ANCHOR = "</body>"
INDEX_SCRIPT_NEW = '  <script src="/js/patch_pull.js" defer></script>\n</body>'

PATCH_PULL_JS = """// [IONIQ5N_CAN_ATC_NOO_PATCH] Separate Patch Git Pull UI button handler
(function () {
  function initPatchPull() {
    const btn = document.getElementById("btnPatchGitPull");
    if (!btn || btn.dataset.patchBound) return;
    btn.dataset.patchBound = "1";
    btn.addEventListener("click", async () => {
      if (btn.disabled) return;
      btn.disabled = true;
      const origText = btn.innerHTML;
      btn.innerHTML = "<span>패치 중...</span>";
      try {
        const res = await fetch("/api/tools/start", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "patch_git_pull" }),
        });
        const data = await res.json();
        if (!data.ok || !data.job_id) {
          throw new Error(data.error || "patch_git_pull start failed");
        }
        for (let i = 0; i < 180; i++) {
          await new Promise((r) => setTimeout(r, 1000));
          const jr = await fetch(`/api/tools/job?id=${encodeURIComponent(data.job_id)}`, { cache: "no-store" });
          const job = await jr.json();
          if (job.done) {
            const ok = Boolean(job.status === "done" && (job.result ? job.result.ok : job.ok));
            const log = (job.log || "").slice(-600);
            const msg = ok
              ? "패치 적용 완료! 재부팅 필수 (C++ 파라미터·스키마 반영 후 설정 > 패치(실험) 확인)"
              : "패치 적용 실패! 로그를 확인하세요.";
            if (typeof window.showAppToast === "function") {
              window.showAppToast(msg);
            } else {
              alert(msg + "\\n\\n" + log);
            }
            break;
          }
        }
      } catch (err) {
        alert("패치 pull 오류: " + (err?.message || err));
      } finally {
        btn.disabled = false;
        btn.innerHTML = origText;
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initPatchPull);
  } else {
    initPatchPull();
  }
})();
"""


def insert_after(text: str, anchor: str, addition: str, check_str: str) -> tuple[str, str]:
    if check_str in text:
        return text, "already"
    if anchor not in text:
        raise RuntimeError(f"Anchor not found: {anchor[:80]!r}")
    idx = text.index(anchor) + len(anchor)
    nl = text.find("\n", idx)
    if nl == -1:
        return text + "\n" + addition + "\n", "applied"
    return text[: nl + 1] + addition + "\n" + text[nl + 1 :], "applied"


def insert_before(text: str, anchor: str, addition: str, check_str: str) -> tuple[str, str]:
    if check_str in text:
        return text, "already"
    if anchor not in text:
        raise RuntimeError(f"Anchor not found: {anchor[:80]!r}")
    idx = text.index(anchor)
    return text[:idx] + addition + "\n" + text[idx:], "applied"


def replace_once(text: str, old: str, new: str, check_str: str) -> tuple[str, str]:
    if check_str in text:
        return text, "already"
    if old not in text:
        raise RuntimeError(f"Target block not found: {old[:80]!r}")
    return text.replace(old, new, 1), "applied"


def replace_whole(text: str, new_content: str, check_str: str) -> tuple[str, str]:
    if check_str in text and text.strip() == new_content.strip():
        return text, "already"
    return new_content, "applied"


def patch_dbc_by_id(text: str) -> tuple[str, str]:
    has_1217 = bool(re.search(r"^BO_\s+1217\s+", text, re.M))
    has_1244 = bool(re.search(r"^BO_\s+1244\s+", text, re.M))
    if has_1217 and has_1244:
        return text, "already"
    out = text.rstrip()
    if not has_1217:
        out += "\n" + DBC_4C1_BLOCK
    if not has_1244:
        out += "\n" + DBC_4DC_BLOCK
    return out, "applied"


def patch_car_capnp(text: str) -> tuple[str, str]:
    if "vehicleNaviLinkClass @142" in text:
        return text, "already"
    m = re.search(r"^struct CarState\b.*?(?=^\})", text, re.M | re.S)
    if not m:
        raise RuntimeError("struct CarState not found in car.capnp")
    cs_block = m.group(0)
    used_ords = {int(x) for x in re.findall(r"@(\d+)\b", cs_block)}
    collisions = sorted(set(range(133, 143)) & used_ords)
    if collisions:
        raise RuntimeError(f"car.capnp CarState ordinal collision with upstream: {collisions}")
    return insert_after(text, CAPNP_ANCHOR, CAPNP_ADDITION, "vehicleNaviLinkClass @142")


def patch_carrot_settings_json(text: str) -> tuple[str, str]:
    data = json.loads(text)
    changed = False

    menu = data.setdefault("menu", [])
    existing_cat = next((i for i, c in enumerate(menu) if c.get("id") == "PATCH_EXP"), None)
    if existing_cat is None:
        menu.append(PATCH_MENU_CATEGORY)
        changed = True
    elif menu[existing_cat] != PATCH_MENU_CATEGORY:
        menu[existing_cat] = PATCH_MENU_CATEGORY
        changed = True

    params = data.setdefault("params", [])
    by_name = {p.get("name"): idx for idx, p in enumerate(params) if p.get("name")}
    for item in PATCH_SETTING_PARAMS:
        nm = item["name"]
        if nm not in by_name:
            params.append(item)
            changed = True
        elif params[by_name[nm]] != item:
            params[by_name[nm]] = item
            changed = True

    if not changed:
        return text, "already"
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n", "applied"


def patch_file(path: Path, ops, check_only: bool) -> list[tuple[str, str]]:
    orig = path.read_text(encoding="utf-8")
    cur = orig
    statuses = []
    for name, fn in ops:
        cur, st = fn(cur)
        statuses.append((name, st))
    if not check_only and cur != orig:
        path.write_text(cur, encoding="utf-8", newline="\n")
        if path.suffix == ".py":
            py_compile.compile(str(path), doraise=True)
        elif path.suffix == ".json":
            json.loads(cur)
    return statuses


def apply_all(repo: Path, ui_only: bool, check_only: bool) -> int:
    print(f"[Ioniq5N Patch {PATCH_VERSION}] repo={repo} ui_only={ui_only} check_only={check_only}")
    plan = [
        (
            repo / "openpilot/selfdrive/carrot/server/features/tools/actions.py",
            [("actions:patch_git_pull", lambda t: insert_after(t, ACTIONS_ANCHOR, ACTIONS_ADD, '"patch_git_pull"'))],
        ),
        (
            repo / "openpilot/selfdrive/carrot/server/features/tools/dispatcher.py",
            [
                ("dispatcher:repo_lock", lambda t: replace_once(t, DISPATCHER_LOCK_OLD, DISPATCHER_LOCK_NEW, "[IONIQ5N_REPO_LOCK]")),
                ("dispatcher:patch_git_pull", lambda t: replace_once(t, DISPATCHER_AFTER_GITPULL_ANCHOR, DISPATCHER_AFTER_GITPULL_NEW, 'action == "patch_git_pull"')),
            ],
        ),
        (
            repo / "openpilot/selfdrive/carrot/web/index.html",
            [
                ("index:btnPatchGitPull", lambda t: replace_once(t, INDEX_BTN_ANCHOR, INDEX_BTN_NEW, 'id="btnPatchGitPull"')),
                ("index:patch_pull.js", lambda t: replace_once(t, INDEX_SCRIPT_ANCHOR, INDEX_SCRIPT_NEW, '/js/patch_pull.js')),
            ],
        ),
    ]

    if not ui_only:
        gen_dbc = repo / "opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc"
        if gen_dbc.exists():
            plan.append((gen_dbc, [("dbc_gen:0x4C1+0x4DC", patch_dbc_by_id)]))
        plan.extend([
            (
                repo / "opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc",
                [("dbc_out:0x4C1+0x4DC", patch_dbc_by_id)],
            ),
            (
                repo / "opendbc_repo/opendbc/car/car.capnp",
                [("capnp:vehicleNaviTurn+V4", patch_car_capnp)],
            ),
            (
                repo / "openpilot/common/params_keys.h",
                [("params_keys:PatchCan*(19)", lambda t: insert_after(t, PARAMS_KEYS_ANCHOR, PARAMS_KEYS_ADD, '"PatchCanAutoOvertakeEnable"'))],
            ),
            (
                repo / "openpilot/selfdrive/carrot_settings.json",
                [("settings_json:PATCH_EXP(19)", patch_carrot_settings_json)],
            ),
            (
                repo / "opendbc_repo/opendbc/car/hyundai/carstate.py",
                [
                    ("carstate:import_os", lambda t: insert_after(t, CARSTATE_OS_ANCHOR, CARSTATE_OS_ADD, "[IONIQ5N_IMPORT_OS]")),
                    ("carstate:rear_gap_imp", lambda t: replace_once(t, CARSTATE_REAR_IMPORT_OLD, CARSTATE_REAR_IMPORT_NEW, "[IONIQ5N_REAR_GAP]")),
                    ("carstate:consts", lambda t: insert_after(t, CARSTATE_CONST_ANCHOR, CARSTATE_CONST_ADD, "LEGACY_NAVI_RAMP_4DC_MSG")),
                    ("carstate:init", lambda t: insert_after(t, CARSTATE_INIT_ANCHOR, CARSTATE_INIT_ADD, "self.navi_ramp_4dc")),
                    ("carstate:clear", lambda t: insert_after(t, CARSTATE_CLEAR_ANCHOR, CARSTATE_CLEAR_ADD, "[IONIQ5N_CLEAR_TURNS]")),
                    ("carstate:4b9_ff_pad", lambda t: replace_once(t, CARSTATE_4B9_FF_OLD, CARSTATE_4B9_FF_NEW, "[IONIQ5N_FF_PADDING]")),
                    ("carstate:4b9_route_age", lambda t: replace_once(t, CARSTATE_4B9_TIMEOUT_OLD, CARSTATE_4B9_TIMEOUT_NEW, "[IONIQ5N_SPARSE_4B9_ROUTE]")),
                    ("carstate:4b9_curv_timeout", lambda t: replace_once(t, CARSTATE_CURVE_TIMEOUT_OLD, CARSTATE_CURVE_TIMEOUT_NEW, "[IONIQ5N_SPARSE_4B9_TIMEOUT]")),
                    ("carstate:helpers", lambda t: insert_before(t, CARSTATE_HELPER_ANCHOR, CARSTATE_HELPER_METHODS, "def _consume_ioniq5n_navi_extensions")),
                    ("carstate:parsers_opt", lambda t: insert_after(t, CARSTATE_PARSER_ANCHOR, CARSTATE_PARSER_ADD, "[IONIQ5N_OPT_PARSER]")),
                    ("carstate:read_vl", lambda t: insert_after(t, CARSTATE_READ_ANCHOR, CARSTATE_READ_ADD, "[IONIQ5N_READ_4DC]")),
                    ("carstate:call", lambda t: insert_before(t, CARSTATE_CALL_ANCHOR, CARSTATE_CALL_ADD, "_consume_ioniq5n_navi_extensions(cp, link_class)")),
                    ("carstate:curve_gate", lambda t: replace_once(t, CARSTATE_CURVE_GATE_OLD, CARSTATE_CURVE_GATE_NEW, "[IONIQ5N_CURVE_GATE]")),
                    ("carstate:ramp_arm", lambda t: replace_once(t, CARSTATE_RAMP_ARM_OLD, CARSTATE_RAMP_ARM_NEW, "[IONIQ5N_RAMP_ARM]")),
                    ("carstate:rear_15m_lr", lambda t: replace_once(t, CARSTATE_TBT_REAR_OLD, CARSTATE_TBT_REAR_NEW, "[IONIQ5N_V4_REAR_15M]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/carrot/carrot_serv.py",
                [
                    ("carrot_serv:hw_2km_fork", lambda t: replace_once(t, CARROT_SERV_FORK_DIST_OLD, CARROT_SERV_FORK_DIST_NEW, "[IONIQ5N_V4_HW_2KM_FORK]")),
                    ("carrot_serv:pause_400m", lambda t: replace_once(t, CARROT_SERV_PAUSE_OLD, CARROT_SERV_PAUSE_NEW, "[IONIQ5N_V4_PAUSE_400M]")),
                    ("carrot_serv:can_atc_bridge", lambda t: insert_before(t, CARROT_SERV_ANCHOR, CARROT_SERV_BRIDGE, "IONIQ5N_CAN_ATC_NOO_PATCH")),
                    ("carrot_serv:fork_cap", lambda t: insert_after(t, CARROT_SERV_FORK_CAP_ANCHOR, CARROT_SERV_FORK_CAP_ADD, "[IONIQ5N_FORK_CAP]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/carrot/signal_road_policy.py",
                [("signal_road:hw_can_fb", lambda t: replace_once(t, SIGNAL_ROAD_OLD, SIGNAL_ROAD_NEW, "[IONIQ5N_V4_HW_CAN]"))],
            ),
            (
                repo / "openpilot/common/tbt_signal.py",
                [("tbt_signal:lr_support", lambda t: replace_whole(t, TBT_SIGNAL_FULL, "[IONIQ5N_V4_TBT_SIGNAL]"))],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/desire_lib/atc_gap.py",
                [("atc_gap:speed_scaled_lr", lambda t: replace_whole(t, ATC_GAP_FULL, "[IONIQ5N_V4_ATC_GAP]"))],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/desire_lib/side_state.py",
                [
                    ("side_state:safe_consts", lambda t: replace_once(t, SIDE_STATE_CONST_OLD, SIDE_STATE_CONST_NEW, "[IONIQ5N_V4_SIDE_SAFE]")),
                    ("side_state:close_guard", lambda t: replace_once(t, SIDE_STATE_RETURN_OLD, SIDE_STATE_RETURN_NEW, "[IONIQ5N_V4_CLOSE_GUARD]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/car/hyundai_kick.py",
                [
                    ("hyundai_kick:req_lr", lambda t: replace_once(t, KICK_REQ_OLD, KICK_REQ_NEW, "[IONIQ5N_V4_KICK_LR]")),
                    ("hyundai_kick:iso_lr", lambda t: replace_once(t, KICK_ISO_OLD, KICK_ISO_NEW, "[IONIQ5N_V4_ISO_LR]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/desire_helper.py",
                [
                    ("desire:imp_tbt", lambda t: replace_once(t, DH_IMPORT_TBT_OLD, DH_IMPORT_TBT_NEW, "[IONIQ5N_V4_DH_IMPORT]")),
                    ("desire:imp_gap", lambda t: replace_once(t, DH_IMPORT_GAP_OLD, DH_IMPORT_GAP_NEW, "[IONIQ5N_V4_DH_GAP]")),
                    ("desire:init", lambda t: replace_once(t, DH_INIT_OLD, DH_INIT_NEW, "[IONIQ5N_V4_DH_INIT]")),
                    ("desire:params_tbt", lambda t: replace_once(t, DH_PARAMS_TBT_OLD, DH_PARAMS_TBT_NEW, "[IONIQ5N_V4_DH_TBT]")),
                    ("desire:params_100", lambda t: insert_after(t, DH_PARAMS_100_ANCHOR, DH_PARAMS_100_ADD, "[IONIQ5N_V4_DH_PARAMS]")),
                    ("desire:pre_signal_1.2s", lambda t: replace_once(t, DH_TBT_ADMIT_OLD, DH_TBT_ADMIT_NEW, "[IONIQ5N_V4_PRE_SIGNAL]")),
                    ("desire:left_auto_lc", lambda t: replace_once(t, DH_MANUAL_LEFT_OLD, DH_MANUAL_LEFT_NEW, "[IONIQ5N_V4_LEFT_AUTO]")),
                    ("desire:safe_gate_lr", lambda t: replace_once(t, DH_DASHED_CLEAR_OLD, DH_DASHED_CLEAR_NEW, "[IONIQ5N_V4_SAFE_GATE]")),
                    ("desire:seal_bypass", lambda t: replace_once(t, DH_SEAL_BYPASS_OLD, DH_SEAL_BYPASS_NEW, "[IONIQ5N_V4_NO_BYPASS]")),
                ],
            ),
            (
                repo / "tools/jetlink/blink_tbt.py",
                [("blink_tbt:lr+overtake", lambda t: replace_whole(t, BLINK_TBT_FULL, "[IONIQ5N_V4_BLINK_TBT]"))],
            ),
            (
                repo / "tools/jetlink/blink_source.py",
                [
                    ("blink_src:imp", lambda t: replace_once(t, BS_IMPORT_OLD, BS_IMPORT_NEW, "[IONIQ5N_V4_BS_IMP]")),
                    ("blink_src:init", lambda t: replace_once(t, BS_INIT_OLD, BS_INIT_NEW, "[IONIQ5N_V4_BS_INIT]")),
                    ("blink_src:update", lambda t: replace_once(t, BS_UPDATE_OLD, BS_UPDATE_NEW, "[IONIQ5N_V4_BS_UPD]")),
                    ("blink_src:lease_lr", lambda t: replace_once(t, BS_LEASE_OLD, BS_LEASE_NEW, "[IONIQ5N_V4_LEASE_LR]")),
                ],
            ),
        ])

    for fpath, _ in plan:
        if not fpath.exists():
            print(f"ERROR: Missing target file: {fpath}")
            return 2

    backups = {}
    try:
        for fpath, ops in plan:
            backups[fpath] = fpath.read_text(encoding="utf-8")
            sts = patch_file(fpath, ops, check_only=check_only)
            for name, st in sts:
                print(f"  [{'CHECK' if check_only else 'APPLY'}] {name:30s} -> {st}")
        js_path = repo / "openpilot/selfdrive/carrot/web/js/patch_pull.js"
        if not check_only:
            js_path.parent.mkdir(parents=True, exist_ok=True)
            js_path.write_text(PATCH_PULL_JS, encoding="utf-8", newline="\n")
            if not ui_only:
                prebuilt = repo / "prebuilt"
                if prebuilt.exists():
                    prebuilt.unlink()
                    print("  [APPLY] removed prebuilt marker (triggers C++ scons rebuild on next boot)")
        print(f"  [{'CHECK' if check_only else 'APPLY'}] {'web:js/patch_pull.js':30s} -> {'ok' if check_only else 'written'}")
    except Exception as e:
        print(f"ERROR: Patch failed ({e}). Rolling back...")
        if not check_only:
            for fpath, content in backups.items():
                fpath.write_text(content, encoding="utf-8", newline="\n")
        return 1

    print("SUCCESS: All patch checks/applications completed cleanly.")
    if not ui_only and not check_only:
        print("NOTE: Reboot required to rebuild params_keys.h / car.capnp and restart carrot web server.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/data/openpilot")
    ap.add_argument("--ui-only", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo)
    if args.revert:
        existing = [rel for rel in PATCHED_REL_FILES if (repo / rel).exists()]
        if existing:
            subprocess.run(["git", "checkout", "--", *existing], cwd=str(repo), check=True)
        js_p = repo / "openpilot/selfdrive/carrot/web/js/patch_pull.js"
        if js_p.exists():
            js_p.unlink()
        print(f"Reverted {len(existing)} patched files cleanly.")
        return 0
    return apply_all(repo, ui_only=args.ui_only, check_only=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
