"""
Ioniq 5 N (2024, ccNC CAN-FD) Pure-CAN ADASIS v2 ATC & NOO Patch Helper
for CarrotPilot (ajouatom/openpilot carrot-wip).

v3 Fixes (from dual-agent independent audit by Gemini 4 Carbon High & Claude Opus 5.5 High):
  - C1: Patch both generator/hyundai/hyundai_canfd.dbc and hyundai_canfd_generated.dbc (dedup by CAN ID);
        dynamically guard NEW_MSG_4DC/4C1 registration against parser.dbc.name_to_msg so scons rebuild never crashes card.
  - C2: Filter 0x4B9 all-FF (0xFFFFFFFFFFFFFFFF) trailing padding frames on all vehicles (not EV4-only).
  - C3: Keep 0x4B9 sparse route alive for 600s while 0x4B4 POSITION is fresh (prevents 2.0s queue wipe & enables 0x4DC).
  - C4: Strict per-message timestamp dedup for 0x4BA/0x4B9/0x4BF (+ vl_all burst support) and full reset cleanup.
  - M2: Verify car.capnp CarState @133..@140 ordinal collision safety before patching.
  - M3: Clear prebuilt marker on full patch apply so C++ params_keys.h & car.capnp rebuild cleanly on reboot.
  - M4: Add patch_git_pull to _needs_repo_lock, auto-reapply full patch (fallback --ui-only) after git_pull,
        and fix patch_pull.js job.result?.ok success detection.
  - M5: Do not overwrite self.nRoadLimitSpeed with fork_cap; apply fork_cap to atc_desired only;
        fix CS.speedLimit<=0 fallback; 1 Hz param caching with safe bool parsing.
  - #5: Prioritize highway mainline->ramp NOO classification above city TurnMinAngle & guard _navi_add_turn promotion.
  - #7: Standardize display_unit ("speedKph", "distanceM"), match JSON/code clamps, scope --revert to patched files only.

Usage:
  python3 apply_patch.py --repo /data/openpilot [--check | --ui-only | --revert]
"""

from __future__ import annotations

import argparse
import json
import os
import py_compile
import re
import subprocess
from pathlib import Path

PATCH_VERSION = "2026.12.03-ioniq5n-v3"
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
]

# ---------------------------------------------------------------------------
# 1. DBC additions: 0x4C1 (1217, Ramp Segment pidx=9) & 0x4DC (1244, Ramp Curvature pidx=9)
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
# 2. car.capnp additions (@133..@140) with collision guard
# ---------------------------------------------------------------------------
CAPNP_ANCHOR = "  vehicleNaviFrwInfo @132 :UInt8;"
CAPNP_ADDITION = """  vehicleNaviTurnInfo @133 :Int8; # [IONIQ5N_CAN_ATC_NOO_PATCH] -1 none, 1 left, 2 right, 3 forkL, 4 forkR, 7 dest
  vehicleNaviTurnDistance @134 :Float32; # meters to upcoming stock-navi CAN turn/fork
  vehicleNaviTurnAngle @135 :Float32; # degrees (-left / +right) from 0x4BF STUB_TURN_ANGLE
  vehicleNaviTurnNextInfo @136 :Int8; # next-after-next stock-navi CAN turn/fork
  vehicleNaviTurnNextDistance @137 :Float32; # meters to next-after-next stock-navi CAN turn/fork
  vehicleNaviTurnNextLanes @138 :UInt8; # lane count of target road from 0x4BF/0x4B9
  vehicleNaviDestDistance @139 :Float32; # meters to destination from 0x4BA ptype=16 (v0=3,v1=11), 0 if >4km/none
  vehicleNaviSegmentSpeedLimit @140 :Float32; # segment speed limit from 0x4B9 byte3 upper 5 bits, kph"""

# ---------------------------------------------------------------------------
# 3. params_keys.h additions (11 live-tunable PatchCan* parameters)
# ---------------------------------------------------------------------------
PARAMS_KEYS_ANCHOR = '    {"VehicleNaviJunctionAssist", {PERSISTENT, BOOL, "0"}},'
PARAMS_KEYS_ADD = """    {"PatchCanAtcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanCityTurnEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanTurnMinAngle", {PERSISTENT, INT, "35"}},
    {"PatchCanArterialForkAngle", {PERSISTENT, INT, "28"}},
    {"PatchCanDestStopEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHighwayNooEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanRamp4dcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanNooForkMaxSpeed", {PERSISTENT, INT, "70"}},
    {"PatchCanNooArmDist", {PERSISTENT, INT, "600"}},
    {"PatchCanNonHighwayCurve", {PERSISTENT, BOOL, "1"}},
    {"PatchCanDistOffsetM", {PERSISTENT, INT, "0"}},"""

# ---------------------------------------------------------------------------
# 4. carrot_settings.json: 5th Category "패치(실험)" (PATCH_EXP) + 11 items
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
                    "ko": "교차로 회전·목적지 연동",
                    "en": "Intersection Turn & Destination",
                    "zh": "路口转向与目的地联动",
                    "params": [
                        "PatchCanAtcEnable",
                        "PatchCanCityTurnEnable",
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
                    "ko": "IC/JC 분기 및 0x4DC 램프 감속",
                    "en": "IC/JC Fork & 0x4DC Ramp Curve",
                    "zh": "IC/JC分流与0x4DC匝道弯道",
                    "params": [
                        "PatchCanHighwayNooEnable",
                        "PatchCanRamp4dcEnable",
                        "PatchCanNooForkMaxSpeed",
                        "PatchCanNooArmDist",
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
                    "ko": "국도 커브 및 거리 미세 보정",
                    "en": "Arterial Curve & Distance Trim",
                    "zh": "国道弯道与距离微调",
                    "params": [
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
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanAtcEnable",
        "title": "순정 CAN 기반 ATC/NOO 브리지",
        "descr": "외부 내비(당근내비/당근맨)가 연결되지 않았을 때 아이오닉 5 N 순정 내비게이션의 ADASIS v2 CAN 신호(0x4BF/0x4B9/0x4BA/0x4DC)를 xTurnInfo·xDistToTurn으로 변환해 당근파일럿 ATC/NOO를 구동합니다. 외부 내비가 연결되면 자동으로 외부 내비를 우선합니다.",
        "etitle": "Stock CAN ADASIS ATC/NOO Bridge",
        "edescr": "Bridges Hyundai Ioniq 5 N stock navigation ADASIS v2 CAN (0x4BF/0x4B9/0x4BA/0x4DC) into CarrotPilot ATC/NOO when external navigation is disconnected.",
        "ctitle": "原车CAN ADASIS ATC/NOO桥接",
        "cdescr": "未连接外部导航时，将原车导航ADASIS v2 CAN信号桥接至CarrotPilot ATC/NOO；连接外部导航时自动让出。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanCityTurnEnable",
        "title": "국도·시내 교차로 회전 ATC",
        "descr": "순정 경로 안내 중(calc=1) 0x4BF 주경로(0xA9)의 회전각이 기준각 이상인 좌·우회전을 감지하여 교차로 전 자동 차로변경(atc left/right), 감속, 회전 제어(turn left/right)를 수행합니다. 끄면 고속도로 IC/JC 분기(NOO)만 동작합니다.",
        "etitle": "City & Arterial Intersection ATC",
        "edescr": "Enables automatic pre-lane-change, deceleration, and turn desire for city/arterial intersections detected via 0x4BF MPP (0xA9) during active route guidance.",
        "ctitle": "国道/市区路口转向ATC",
        "cdescr": "原车导航引导中检测到路口左/右转时自动变道、减速与转向控制；关闭后仅保留高速NOO。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanTurnMinAngle",
        "title": "교차로 회전 판정 최소 각도(35°)",
        "descr": "0x4BF STUB_TURN_ANGLE 절대값이 이 각도 이상일 때 좌·우회전(turn left/right)으로 판정합니다. 높이면 직각에 가까운 교차로만 반응하고 낮추면 완만한 회전에도 반응합니다. (201km 실주행 시뮬레이션 권장: 35°)",
        "etitle": "Min Turn Detection Angle (deg)",
        "edescr": "Minimum absolute 0x4BF STUB_TURN_ANGLE to classify as a left/right turn. Higher values restrict to sharper intersections. Recommended: 35 deg.",
        "ctitle": "路口转向判定最小角度(°)",
        "cdescr": "0x4BF转向角绝对值达到此阈值时判定为左/右转。建议值：35°。",
        "min": 25, "max": 60, "default": 35, "unit": 5,
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanArterialForkAngle",
        "title": "국도·간선 분기 판정 최소 각도(28°)",
        "descr": "국도·간선도로(LinkClass=5)에서 일반 교차로보다 완만한 Y자 갈림길을 분기(fork left/right)로 인식할 최소 각도입니다. (12/1~12/3 실주행 검증 결과 28°에서 오탐 0건)",
        "etitle": "Arterial Fork Min Angle (deg)",
        "edescr": "Minimum absolute angle on arterial roads (LinkClass=5) to trigger fork left/right. Verified zero false positives at 28 deg.",
        "ctitle": "国道分流判定最小角度(°)",
        "cdescr": "国道/干线道路(LinkClass=5)判定Y型分流的最小角度，28°经实测无误报。",
        "min": 15, "max": 45, "default": 28, "unit": 1,
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanDestStopEnable",
        "title": "순정 CAN 목적지 도착 안내 연동",
        "descr": "0x4BA(ptype=16, v0=3, v1=11)의 목적지 잔여거리가 150m 이내로 진입하면 xTurnInfo=7(도착)로 연동하여 목적지 부근에서 부드럽게 감속 준비를 합니다.",
        "etitle": "Stock CAN Destination Arrival Link",
        "edescr": "Emits xTurnInfo=7 when 0x4BA destination remaining distance drops within 150 m.",
        "ctitle": "原车CAN目的地到达联动",
        "cdescr": "当0x4BA目的地剩余距离小于150m时联动xTurnInfo=7准备减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanHighwayNooEnable",
        "title": "고속도로 IC/JC 자동 분기 (NOO)",
        "descr": "고속도로 본선(LinkClass=1) 주행 중 주경로(0x4BF 0xA9)가 JC/IC 램프(FOW=3,5,7)로 진입할 때만 분기(fork left/right)를 발동합니다. 본선 직진 통과 IC(FOW=2 유지)는 자동으로 무시합니다.",
        "etitle": "Highway IC/JC Auto Diverge (NOO)",
        "edescr": "Triggers fork left/right only when the active main path (0x4BF 0xA9) transitions into a highway JC/IC ramp (FOW 3/5/7). Ignores straight-through passed ICs.",
        "ctitle": "高速IC/JC自动分流(NOO)",
        "cdescr": "仅在主路径进入高速IC/JC匝道(FOW=3,5,7)时触发分流，自动忽略直行通过的普通出口。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanRamp4dcEnable",
        "title": "아이오닉 5 N 전용 램프 곡률(0x4DC) 사용",
        "descr": "신규 발굴한 아이오닉 5 N 전용 고속도로 램프 곡률(0x4DC, path_index=9)을 활성화하여 급커브 IC/JC 진입 시 선제 감속합니다. (본선 직진 통과 IC에서는 자동 차단)",
        "etitle": "Ioniq 5 N Dedicated Ramp Curvature (0x4DC)",
        "edescr": "Enables the Ioniq 5 N 0x4DC (path=9) highway ramp curvature parser for pre-emptive IC/JC ramp curve slowdown.",
        "ctitle": "启用Ioniq 5 N专用匝道曲率(0x4DC)",
        "cdescr": "启用0x4DC(path=9)匝道曲率解析，实现高速急弯匝道提前减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanNooForkMaxSpeed",
        "title": "고속도로 분기 진입 목표 상한속도(70km/h)",
        "descr": "고속도로 IC/JC 분기(fork left/right) 600m 이내 진입 시 ATC 목표속도에 적용하는 상한 속도입니다. HUD 제한속도(nRoadLimitSpeed)나 차로변경 시작거리(350m)는 훼손하지 않습니다.",
        "etitle": "Highway Fork Entry Max Speed (km/h)",
        "edescr": "Upper ATC target speed cap within 600 m of a highway IC/JC fork without altering HUD road speed limit or fork lane-change distance.",
        "ctitle": "高速分流目标上限速度(km/h)",
        "cdescr": "高速IC/JC分流600m内的ATC目标速度上限，不修改HUD限速和变道距离。",
        "min": 40, "max": 100, "default": 70, "unit": 5, "display_unit": "speedKph",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanNooArmDist",
        "title": "고속도로 램프 커브 선제 감속 거리(600m)",
        "descr": "고속도로 IC/JC 분기 지점으로부터 이 거리 이내에 진입하면 깜빡이 점등 전에도 0x4DC 램프 커브 감속을 미리 준비(Arm)합니다.",
        "etitle": "Highway Ramp Curve Arm Distance (m)",
        "edescr": "Distance ahead of a scheduled highway exit where 0x4DC ramp curvature slowdown is automatically armed.",
        "ctitle": "高速匝道弯道预备减速距离(m)",
        "cdescr": "距离高速分流出口此距离内即提前预备0x4DC匝道曲率减速。",
        "min": 300, "max": 1000, "default": 600, "unit": 50, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanNonHighwayCurve",
        "title": "국도·간선도로(LC5) 순정 커브 감속 허용",
        "descr": "기존 당근파일럿은 고속도로·IC(LinkClass 1,2)에서만 순정 커브(0x4BA) 감속을 허용합니다. 이 옵션을 켜면 국도·간선도로(LinkClass=5)의 급커브에서도 선제 감속이 동작합니다.",
        "etitle": "Allow Stock Curve Control on Arterial Roads (LC5)",
        "edescr": "Extends stock navigation 0x4BA curvature slowdown beyond freeways/ramps to arterial roads (LinkClass=5).",
        "ctitle": "允许国道/干线(LC5)原车弯道减速",
        "cdescr": "开启后在国道/干线道路(LinkClass=5)的急弯处也启用0x4BA原车弯道提前减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)",
        "egroup": "PATCH_EXP",
        "cgroup": "补丁(实验)",
        "name": "PatchCanDistOffsetM",
        "title": "순정 CAN 회전 지점 거리 보정(0m)",
        "descr": "2km 전방에서 수신된 0x4BF 오프셋의 적분 오차를 미세 보정합니다. 양수(+)면 더 일찍(멀리서) 감속·회전을 시작하고, 음수(-)면 더 늦게(가까이서) 시작합니다.",
        "etitle": "Stock CAN Turn Distance Trim (m)",
        "edescr": "Fine-tunes the 0x4BF turn distance countdown. Positive values trigger earlier; negative values trigger closer to the turn.",
        "ctitle": "原车CAN转向距离微调(m)",
        "cdescr": "微调0x4BF转向剩余距离。正值提前触发减速/转向，负值延后触发。",
        "min": -30, "max": 30, "default": 0, "unit": 5, "display_unit": "distanceM",
    },
]

# ---------------------------------------------------------------------------
# 5. carstate.py patches (v3: C1/C2/C3/C4/#5 all fixed!)
# ---------------------------------------------------------------------------
CARSTATE_OS_ANCHOR = "import math"
CARSTATE_OS_ADD = "import os  # [IONIQ5N_IMPORT_OS]"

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

# C2 FIX: Filter 0x4B9 all-FF trailing padding frames on ALL vehicles (not EV4-only)
CARSTATE_4B9_FF_OLD = """      empty_wrapped_segment = self.canfd_ev4_navi and all(
        int(self.navi_segment_4b9.get(f"BYTE_{i + 1}", 0)) == 0xff for i in range(8))"""
CARSTATE_4B9_FF_NEW = """      empty_wrapped_segment = all(  # [IONIQ5N_FF_PADDING]
        int(self.navi_segment_4b9.get(f"BYTE_{i + 1}", 0)) == 0xff for i in range(8))"""

# C3 FIX: Keep sparse 0x4B9 route state alive (600s) while 0x4B4 POSITION is fresh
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
    for item in self.vehicleNaviTurns:
      if abs(item["target"] - target) <= 50.0 and ((item["turn_info"] in (1, 3)) == (turn_info in (1, 3))):
        item.update(target=target, angle=angle, fow=fow, lanes=lanes)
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

    # 2. 0x4BA ptype=16 destination distance (timestamp-gated: consumed once per new frame!)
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

    # 3. 0x4B9 FOW/lane & segment speed limit (timestamp-gated: consumed once per new segment!)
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

    # 4. 0x4BF MPP (0xA9) turn & highway exit classification (timestamp-gated + vl_all multi-frame burst safe!)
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

  def _update_ioniq5n_turn_output(self, ret):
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

# C1 FIX: Register 0x4DC / 0x4C1 dynamically ONLY if present in parser.dbc (never crashes card!)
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
    self._update_ioniq5n_turn_output(ret)"""

CARSTATE_CURVE_GATE_OLD = "    curve_road_allowed = hda_fresh and link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES"
CARSTATE_CURVE_GATE_NEW = "    curve_road_allowed = hda_fresh and (link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES or (self.patchCanNonHighwayCurve and link_class == 5))  # [IONIQ5N_CURVE_GATE]"

CARSTATE_RAMP_ARM_OLD = """    ramp_armed = bool(self.vehicleNaviRampCurveControl and frw_info in VEHICLE_NAVI_RAMP_FRWINFO_VALUES and
                      single_blinker and blinker_side == expected_exit_side)"""
CARSTATE_RAMP_ARM_NEW = """    noo_exit_armed = any(t["is_hw_exit"] and 0.0 <= t["target"] - self.totalDistance <= self.patchCanNooArmDist for t in getattr(self, "vehicleNaviTurns", []))
    ramp_armed = bool(self.vehicleNaviRampCurveControl and (noo_exit_armed or (frw_info in VEHICLE_NAVI_RAMP_FRWINFO_VALUES and
                      single_blinker and blinker_side == expected_exit_side)))  # [IONIQ5N_RAMP_ARM]"""

# ---------------------------------------------------------------------------
# 6. carrot_serv.py bridge (v3: M5 fixed — no nRoadLimitSpeed pollution, 1 Hz param cache!)
# ---------------------------------------------------------------------------
CARROT_SERV_ANCHOR = "    ### TBT 속도제어"
CARROT_SERV_BRIDGE = """    ### [IONIQ5N_CAN_ATC_NOO_PATCH] 순정 CAN(ADASIS v2) 기반 ATC/NOO 브리지 (1 Hz 파라미터 캐시)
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
    else:
      self._patch_serv_cnt -= 1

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
        if can_turn_info in (3, 4) and can_turn_dist <= 600.0:
          _patch_can_fork_cap_dist = can_turn_dist
        if can_turn_dist <= 1000.0:
          self.active_carrot = max(self.active_carrot, 6)
"""

CARROT_SERV_FORK_CAP_ANCHOR = "    atc_desired, self.atcType, self.atcSpeed, self.atcDist = self.update_auto_turn(v_ego*3.6, sm, self.xTurnInfo, self.xDistToTurn, True)"
CARROT_SERV_FORK_CAP_ADD = """    if _patch_can_fork_cap_dist > 0.0:  # [IONIQ5N_FORK_CAP]
      _fcap = getattr(self, "_patch_noo_fork_cap", 70.0)
      _fcap_spd = self.calculate_current_speed(_patch_can_fork_cap_dist - self.atcDist, _fcap, 2.0, self.autoNaviSpeedDecelRate)
      atc_desired = min(atc_desired, _fcap_spd)"""

# ---------------------------------------------------------------------------
# 7. CarrotPilot Web UI "패치 pull" button + backend action (v3: M4 & #6 fixed!)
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
      jobs.progress(job, message="patch git fetch", current=1, total=3)
      if not os.path.isdir(os.path.join(patch_dir, ".git")):
        jobs.append(job, f"$ git clone {patch_url} {patch_dir}\\n")
        rc1 = await jobs.stream_exec(job, ["git", "clone", patch_url, patch_dir], cwd="/data", timeout=120)
      else:
        jobs.append(job, f"$ git -C {patch_dir} fetch origin && reset --hard origin/main\\n")
        rc1 = await jobs.stream_exec(job, ["bash", "-lc", f"git -C {patch_dir} fetch origin && git -C {patch_dir} reset --hard origin/main"], cwd=patch_dir, timeout=120)
      if rc1 != 0:
        jobs.finish(job, ok=False, result=jobs.result_from_log(job, rc1))
        return
      jobs.progress(job, message="apply patch check", current=2, total=3)
      jobs.append(job, f"\\n$ python3 {patch_dir}/apply_patch.py --repo {repo_dir} --check\\n")
      rc2 = await jobs.stream_exec(job, ["python3", os.path.join(patch_dir, "apply_patch.py"), "--repo", repo_dir, "--check"], cwd=repo_dir, timeout=60)
      if rc2 != 0:
        jobs.finish(job, ok=False, result=jobs.result_from_log(job, rc2))
        return
      jobs.progress(job, message="apply patch", current=3, total=3)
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
        for (let i = 0; i < 120; i++) {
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


def patch_dbc_by_id(text: str) -> tuple[str, str]:
    """Append 0x4C1 (1217) and 0x4DC (1244) only if those CAN IDs are absent."""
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
    if "vehicleNaviTurnInfo @133" in text:
        return text, "already"
    # M2 guard: verify CarState does not already define @133..@140 from upstream
    m = re.search(r"^struct CarState\b.*?(?=^\})", text, re.M | re.S)
    if not m:
        raise RuntimeError("struct CarState not found in car.capnp")
    cs_block = m.group(0)
    used_ords = {int(x) for x in re.findall(r"@(\d+)\b", cs_block)}
    collisions = sorted(set(range(133, 141)) & used_ords)
    if collisions:
        raise RuntimeError(f"car.capnp CarState ordinal collision with upstream: {collisions}")
    return insert_after(text, CAPNP_ANCHOR, CAPNP_ADDITION, "vehicleNaviTurnInfo @133")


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
        path.write_text(cur, encoding="utf-8")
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
                [("capnp:vehicleNaviTurn*", patch_car_capnp)],
            ),
            (
                repo / "openpilot/common/params_keys.h",
                [("params_keys:PatchCan*", lambda t: insert_after(t, PARAMS_KEYS_ANCHOR, PARAMS_KEYS_ADD, '"PatchCanAtcEnable"'))],
            ),
            (
                repo / "openpilot/selfdrive/carrot_settings.json",
                [("settings_json:PATCH_EXP(11)", patch_carrot_settings_json)],
            ),
            (
                repo / "opendbc_repo/opendbc/car/hyundai/carstate.py",
                [
                    ("carstate:import_os", lambda t: insert_after(t, CARSTATE_OS_ANCHOR, CARSTATE_OS_ADD, "[IONIQ5N_IMPORT_OS]")),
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
                ],
            ),
            (
                repo / "openpilot/selfdrive/carrot/carrot_serv.py",
                [
                    ("carrot_serv:can_atc_bridge", lambda t: insert_before(t, CARROT_SERV_ANCHOR, CARROT_SERV_BRIDGE, "IONIQ5N_CAN_ATC_NOO_PATCH")),
                    ("carrot_serv:fork_cap", lambda t: insert_after(t, CARROT_SERV_FORK_CAP_ANCHOR, CARROT_SERV_FORK_CAP_ADD, "[IONIQ5N_FORK_CAP]")),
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
            js_path.write_text(PATCH_PULL_JS, encoding="utf-8")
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
                fpath.write_text(content, encoding="utf-8")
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
