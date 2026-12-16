#!/usr/bin/env python3
"""
Hyundai Ioniq 5 N (2024, HDA II, CAN-FD) Pure-CAN ATC / NOO & UX Patch for bin9208/carrot-rust-dev.

Modules:
  1. DBC + car.capnp:
     - NEW_MSG_4DC (0x4DC) ramp curvature DBC entry
     - CarState @133..@138 (vehicleNaviTurnInfo/Distance/NextLanes/SegmentSpeedLimit/LinkClass, tbtLeftRearBlocked)
  2. crates/card (Hyundai CAN-FD + ADASIS v2 + ccNC + Kick):
     - ccnc_display.rs: add HYUNDAI_IONIQ_5_N to non_dbc_car() for dashed lanes (8/10) & HDP icon
     - parser_inputs.rs / monitor.rs / state_navigation.rs: capture NEW_MSG_4DC & emit @133..@137
     - state_canfd.rs: symmetric tbt_left_rear_blocked (@138)
     - navigation/profile.rs: all-FF 0x4B9 padding ignore for all cars + sparse 0x4B9 liveness via 0x4B4
     - navigation/curve.rs & events.rs: Pure-CAN ADASIS v2 city turns (1/2, -35 m hold) + NOO highway/arterial forks (3/4) + 0x4DC ramp + 0x4B9 FOW/speed-limit
     - kick.rs: symmetric Left+Right TBT lane permission
  3. crates/carrot-man:
     - Pure-CAN vehicleNaviTurn* ingestion when external nav/Mapbox is not connected
     - Highway 2,000 m fork LC & NOO fork entry speed cap (PatchCanNooForkMaxSpeed)
     - Early 85..110 m turn blinker when already in target lane + 115 m hysteresis + 0.30 s dashed pocket unlatch
  4. crates/blink + crates/drivingd + crates/desire:
     - Symmetric Left + Right 5-Gate TBT auto-LC, relaxed outer-lane prob (>0.25 or >=3.2m edge), standstill idle
     - Pure-CAN motorway fallback (cs.get_navi_motorway()) for 2,000 m highway TBT
     - Symmetric Left + Right TBT display publisher
     - Symmetric Left + Right tbt_lane_side propagation through drivingd -> desire
  5. crates/ui-application:
     - indicator_display.rs: 'TBT 차선' & dynamic '좌측/우측 BSD 감지'
     - mici/onroad/model_renderer & hud: Lane Mode (Cyan-Blue) vs Laneless (Neon Green) path gradient & pill

Usage:
  python3 apply_rust_patch.py [--check | --revert] [--root /data/openpilot]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PATCH_VERSION = "2026.12.16-ioniq5n-rust-v1.2"

PATCHED_FILES = [
    "opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc",
    "opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc",
    "opendbc_repo/opendbc/car/car.capnp",
    "openpilot/common/params_keys.h",
    "openpilot/selfdrive/carrot_settings.json",
    "rust/crates/card/src/brands/hyundai/ccnc_display.rs",
    "rust/crates/card/src/brands/hyundai/controller_fd.rs",
    "rust/crates/card/src/brands/hyundai/controller_hud.rs",
    "rust/crates/card/src/brands/hyundai/parser_inputs.rs",
    "rust/crates/card/src/brands/hyundai/monitor.rs",
    "rust/crates/card/src/brands/hyundai/state_canfd.rs",
    "rust/crates/card/src/brands/hyundai/state_navigation.rs",
    "rust/crates/card/src/brands/hyundai/navigation/mod.rs",
    "rust/crates/card/src/brands/hyundai/navigation/profile.rs",
    "rust/crates/card/src/brands/hyundai/navigation/curve.rs",
    "rust/crates/card/src/brands/hyundai/navigation/events.rs",
    "rust/crates/card/src/brands/hyundai/kick.rs",
    "rust/crates/carrot-man/src/serv/types.rs",
    "rust/crates/carrot-man/src/serv/settings.rs",
    "rust/crates/carrot-man/src/serv/mod.rs",
    "rust/crates/carrot-man/src/serv/turn.rs",
    "rust/crates/carrot-man/src/serv/tick.rs",
    "rust/crates/carrot-man/src/native/bus.rs",
    "rust/crates/blink/src/tbt.rs",
    "rust/crates/blink/src/tbt_tests.rs",
    "rust/crates/blink/src/observed.rs",
    "rust/crates/blink/src/snapshot.rs",
    "rust/crates/blink/src/display.rs",
    "rust/crates/blink/src/source.rs",
    "rust/crates/drivingd/src/indicator.rs",
    "rust/crates/drivingd/src/parameters.rs",
    "rust/crates/desire/src/types.rs",
    "rust/crates/desire/src/helper.rs",
    "rust/crates/controlsd/src/controller.rs",
    "rust/crates/ui-core/src/indicator_display.rs",
    "rust/crates/ui-application/src/indicator_display.rs",
    "rust/crates/ui-application/src/mici/onroad/model_renderer/mod.rs",
    "rust/crates/ui-application/src/mici/onroad/model_renderer/drawing.rs",
    "rust/crates/ui-application/src/mici/onroad/hud/renderer.rs",
    "rust/crates/ui-application/src/mici/onroad/hud/renderer/panel.rs",
    "rust/crates/ui-application/src/mici/onroad/hud/renderer/side.rs",
]

# --- 1. DBC 0x4DC ---
DBC_4DC_OLD = """BO_ 1200 NEW_MSG_4B0: 8 XXX
 SG_ PROSHORT_OFFSET : 0|13@1+ (1,0) [0|8191] "m" XXX
 SG_ PROSHORT_PATH_INDEX : 13|6@1+ (1,0) [0|63] "" XXX
 SG_ PROSHORT_CYCLIC_COUNTER : 19|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_ACCURACY : 21|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_DISTANCE : 23|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_VALUE_0 : 33|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_VALUE_1 : 43|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_PROFILE_TYPE : 53|5@1+ (1,0) [0|31] "" XXX"""

DBC_4DC_NEW = DBC_4DC_OLD + """

BO_ 1244 NEW_MSG_4DC: 8 XXX
 SG_ PROSHORT_OFFSET : 0|13@1+ (1,0) [0|8191] "m" XXX
 SG_ PROSHORT_PATH_INDEX : 13|6@1+ (1,0) [0|63] "" XXX
 SG_ PROSHORT_CYCLIC_COUNTER : 19|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_ACCURACY : 21|2@1+ (1,0) [0|3] "" XXX
 SG_ PROSHORT_DISTANCE : 23|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_VALUE_0 : 33|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_VALUE_1 : 43|10@1+ (1,0) [0|1023] "" XXX
 SG_ PROSHORT_PROFILE_TYPE : 53|5@1+ (1,0) [0|31] "" XXX"""

# --- 2. car.capnp @133..@138 ---
CAPNP_OLD = """  vehicleNaviFrwInfo @132 :UInt8; # fresh 0x364/0x4A3 Frwinfo (0 none, 1..4 fork within ~500 m)"""
CAPNP_NEW = """  vehicleNaviFrwInfo @132 :UInt8; # fresh 0x364/0x4A3 Frwinfo (0 none, 1..4 fork within ~500 m)
  vehicleNaviTurnInfo @133 :Int16 = -1; # [IONIQ5N_RUST] pure-CAN ADASIS v2 turn/fork (-1 none, 1..4)
  vehicleNaviTurnDistance @134 :Float32; # [IONIQ5N_RUST] meters to turn/fork (-35 m hold)
  vehicleNaviTurnNextLanes @135 :UInt8; # [IONIQ5N_RUST] next road lane count
  vehicleNaviSegmentSpeedLimit @136 :Float32; # [IONIQ5N_RUST] 0x4B9 segment speed limit, kph
  vehicleNaviLinkClass @137 :UInt8; # [IONIQ5N_RUST] fresh HDA 0x4A3 LinkClass
  tbtLeftRearBlocked @138 :Bool = true; # [IONIQ5N_RUST] OEM left BSD warning or invalid/stale BSD"""

# --- 3. ccnc_display.rs ---
CCNC_OLD = """pub fn non_dbc_car(candidate: &str) -> bool {
    matches!(
        candidate,
        "HYUNDAI_IONIQ_5_PE" | "HYUNDAI_AZERA_7TH_GEN" | "KIA_EV4"
    )
}"""
CCNC_NEW = """pub fn non_dbc_car(candidate: &str) -> bool {
    matches!(
        candidate,
        "HYUNDAI_IONIQ_5_PE" | "HYUNDAI_IONIQ_5_N" | "HYUNDAI_AZERA_7TH_GEN" | "KIA_EV4"
    )
}"""

# --- 4. parser_inputs.rs ---
PARSER_4DC_OLD = """                    "NEW_MSG_4B0",
                    "NEW_MSG_4BF","""
PARSER_4DC_NEW = """                    "NEW_MSG_4B0",
                    "NEW_MSG_4DC",
                    "NEW_MSG_4BF","""

# --- 5. monitor.rs ---
MONITOR_4DC_OLD = """                        inputs.capture(
                            (Channel::Pt, "NEW_MSG_4B0", "navi_ramp_4b0"),
                            false,
                            now,
                        )?;"""
MONITOR_4DC_NEW = MONITOR_4DC_OLD + """
                        inputs.capture(
                            (Channel::Pt, "NEW_MSG_4DC", "navi_ramp_4dc"),
                            false,
                            now,
                        )?;"""

# --- 6. state_canfd.rs (symmetric tbtLeftRearBlocked) ---
CANFD_BSD_OLD = """            let front_right = front.is_some_and(|front| front[1]);
            ret.set_tbt_rear_inputs_available(available);
            ret.set_tbt_right_rear_blocked(!available || right != 0. || front_right);"""
CANFD_BSD_NEW = """            let front_left = front.is_some_and(|front| front[0]);
            let front_right = front.is_some_and(|front| front[1]);
            ret.set_tbt_rear_inputs_available(available);
            ret.set_tbt_left_rear_blocked(!available || left != 0. || front_left);
            ret.set_tbt_right_rear_blocked(!available || right != 0. || front_right);"""

# --- 7. state_navigation.rs (capture 4DC + emit @133..@137) ---
STATE_NAV_STRUCT_OLD = """    ramp_4b0: Option<Values>,
    stub: Option<Values>,"""
STATE_NAV_STRUCT_NEW = """    ramp_4b0: Option<Values>,
    ramp_4dc: Option<Values>,
    stub: Option<Values>,
    stub_batch: Vec<(u64, Values)>,"""

STATE_NAV_TS_OLD = """    ramp_4b0_timestamp: u64,
    stub_timestamp: u64,
    proshort_4b7_size: usize,
    ramp_4b0_size: usize,"""
STATE_NAV_TS_NEW = """    ramp_4b0_timestamp: u64,
    ramp_4dc_timestamp: u64,
    stub_timestamp: u64,
    proshort_4b7_size: usize,
    ramp_4b0_size: usize,
    ramp_4dc_size: usize,"""

STATE_NAV_INPUT_OLD = """            ramp_4b0: self.ramp_4b0.as_ref(),
            stub: self.stub.as_ref(),"""
STATE_NAV_INPUT_NEW = """            ramp_4b0: self.ramp_4b0.as_ref(),
            ramp_4dc: self.ramp_4dc.as_ref(),
            stub: self.stub.as_ref(),
            stub_batch: &self.stub_batch,"""

STATE_NAV_INPUT_TS_OLD = """            ramp_4b0_timestamp: self.ramp_4b0_timestamp,
            stub_timestamp: self.stub_timestamp,
            proshort_4b7_size: self.proshort_4b7_size,
            ramp_4b0_size: self.ramp_4b0_size,"""
STATE_NAV_INPUT_TS_NEW = """            ramp_4b0_timestamp: self.ramp_4b0_timestamp,
            ramp_4dc_timestamp: self.ramp_4dc_timestamp,
            stub_timestamp: self.stub_timestamp,
            proshort_4b7_size: self.proshort_4b7_size,
            ramp_4b0_size: self.ramp_4b0_size,
            ramp_4dc_size: self.ramp_4dc_size,"""

STATE_NAV_DATA_OLD = """        ramp_4b0: state.inputs.captured("navi_ramp_4b0")?,
        stub: state.inputs.captured("navi_stub_09a")?,"""
STATE_NAV_DATA_NEW = """        ramp_4b0: state.inputs.captured("navi_ramp_4b0")?,
        ramp_4dc: state.inputs.captured("navi_ramp_4dc")?,
        stub: state.inputs.captured("navi_stub_09a")?,
        stub_batch: captured_stub_batch(state, wrapped_or_ev4),"""

STATE_NAV_DATA_TS_OLD = """        ramp_4b0_timestamp: timestamp(state, Channel::Pt, "NEW_MSG_4B0", None),
        stub_timestamp: timestamp("""
STATE_NAV_DATA_TS_NEW = """        ramp_4b0_timestamp: timestamp(state, Channel::Pt, "NEW_MSG_4B0", None),
        ramp_4dc_timestamp: timestamp(state, Channel::Pt, "NEW_MSG_4DC", None),
        stub_timestamp: timestamp("""

STATE_NAV_DATA_SIZE_OLD = """        proshort_4b7_size: state.inputs.pt.raw.get(&0x4B7).map_or(0, Vec::len),
        ramp_4b0_size: state.inputs.pt.raw.get(&0x4B0).map_or(0, Vec::len),"""
STATE_NAV_DATA_SIZE_NEW = """        proshort_4b7_size: state.inputs.pt.raw.get(&0x4B7).map_or(0, Vec::len),
        ramp_4b0_size: state.inputs.pt.raw.get(&0x4B0).map_or(0, Vec::len),
        ramp_4dc_size: state.inputs.pt.raw.get(&0x4DC).map_or(0, Vec::len),"""

STATE_NAV_EMIT_OLD = """        ret.set_vehicle_navi_frw_info(output.curve.frw_info);"""
STATE_NAV_EMIT_NEW = """        ret.set_vehicle_navi_frw_info(output.curve.frw_info);
        ret.set_navi_motorway(output.curve.link_class == 1);
        ret.set_vehicle_navi_turn_info(output.curve.turn_info);
        ret.set_vehicle_navi_turn_distance(float32(output.curve.turn_distance)?);
        ret.set_vehicle_navi_turn_next_lanes(output.curve.turn_next_lanes);
        ret.set_vehicle_navi_segment_speed_limit(float32(output.curve.segment_speed_limit)?);
        ret.set_vehicle_navi_link_class(output.curve.link_class);"""

STATE_NAV_BATCH_FN_OLD = """pub struct NavigationData {"""
STATE_NAV_BATCH_FN_NEW = """fn captured_stub_batch(state: &State, wrapped_or_ev4: bool) -> Vec<(u64, Values)> {
    let name = if wrapped_or_ev4 {
        "CANFD_NAVI_STUB_09A"
    } else {
        "NEW_MSG_4BF"
    };
    let parser = &state.inputs.pt;
    let Ok(message) = parser.dbc.message(name) else {
        return Vec::new();
    };
    if parser
        .raw
        .get(&message.address)
        .is_some_and(|raw| raw.len() != 8)
    {
        return Vec::new();
    }
    let Some(msg_state) = parser.states.get(&message.address) else {
        return Vec::new();
    };
    let count = msg_state.all_values.first().map_or(0, Vec::len);
    if count == 0 {
        return Vec::new();
    }
    let ts_len = msg_state.timestamps.len();
    let ts_start = ts_len.saturating_sub(count);
    let mut out = Vec::with_capacity(count);
    for idx in 0..count {
        let ts = msg_state
            .timestamps
            .get(ts_start + idx)
            .copied()
            .or_else(|| msg_state.timestamps.back().copied())
            .unwrap_or(0);
        let mut vals = Values::new();
        for (sig_idx, sig) in message.signals.iter().enumerate() {
            if let Some(&v) = msg_state
                .all_values
                .get(sig_idx)
                .and_then(|series| series.get(idx))
            {
                vals.insert(std::sync::Arc::from(sig.name.as_str()), v);
            }
        }
        out.push((ts, vals));
    }
    out
}

pub struct NavigationData {"""

# --- 8. navigation/mod.rs ---
NAV_MOD_INPUT_OLD = """    pub ramp_4b0: Option<&'a Values>,
    pub stub: Option<&'a Values>,"""
NAV_MOD_INPUT_NEW = """    pub ramp_4b0: Option<&'a Values>,
    pub ramp_4dc: Option<&'a Values>,
    pub stub: Option<&'a Values>,
    pub stub_batch: &'a [(u64, Values)],"""

NAV_MOD_TS_OLD = """    pub ramp_4b0_timestamp: u64,
    pub stub_timestamp: u64,
    pub proshort_4b7_size: usize,
    pub ramp_4b0_size: usize,"""
NAV_MOD_TS_NEW = """    pub ramp_4b0_timestamp: u64,
    pub ramp_4dc_timestamp: u64,
    pub stub_timestamp: u64,
    pub proshort_4b7_size: usize,
    pub ramp_4b0_size: usize,
    pub ramp_4dc_size: usize,"""

NAV_MOD_TEST_OLD = """            ramp_4b0: None,
            stub: None,"""
NAV_MOD_TEST_NEW = """            ramp_4b0: None,
            ramp_4dc: None,
            stub: None,
            stub_batch: &[],"""

NAV_MOD_TEST_TS_OLD = """            ramp_4b0_timestamp: 0,
            stub_timestamp: 0,
            proshort_4b7_size: 0,
            ramp_4b0_size: 0,"""
NAV_MOD_TEST_TS_NEW = """            ramp_4b0_timestamp: 0,
            ramp_4dc_timestamp: 0,
            stub_timestamp: 0,
            proshort_4b7_size: 0,
            ramp_4b0_size: 0,
            ramp_4dc_size: 0,"""

# --- 9. navigation/profile.rs (all-FF 0x4B9 padding + sparse 4B9 liveness + FOW/speed-limit) ---
PROF_ROUTE_OLD = """        if let Some(data) = input.segment {
            // EV4 wraps padding after sparse route updates. Padding supplies no
            // new route evidence and must not renew the existing route timeout.
            let padding = self.ev4
                && (1..=8).all(|index| {
                    data.get(format!("BYTE_{index}").as_str())
                        .copied()
                        .unwrap_or(0.)
                        == 255.
                });
            if input.segment_timestamp > self.segment_timestamp && !padding {
                self.segment_timestamp = input.segment_timestamp;
                let segment = Segment::decode(data)?;
                let curve_age = i128::from(input.last_update) - i128::from(input.segment_timestamp);
                if input.segment_timestamp > 0
                    && (0..=super::curve::HDA_TIMEOUT_NS).contains(&curve_age)
                {
                    self.curve.apply_segment(&segment, input.segment_timestamp);
                }"""

PROF_ROUTE_NEW = """        let pos_live = input.position_timestamp > 0
            && (0..=1_000_000_000)
                .contains(&(i128::from(input.last_update) - i128::from(input.position_timestamp)))
            && input
                .position
                .and_then(|d| d.get("POS_OFFSET"))
                .copied()
                .map_or(false, |v| (v.trunc() as i64) != 8191)
            && input
                .position
                .and_then(|d| d.get("POS_RANGE_AVG_SPEED"))
                .copied()
                .map_or(false, |v| (v.trunc() as i64) < 510);
        if let Some(data) = input.segment {
            // Ignore all-FF 0x4B9/0x099 padding on ALL CAN-FD cars (including Ioniq 5 N).
            let padding = (1..=8).all(|index| {
                data.get(format!("BYTE_{index}").as_str())
                    .copied()
                    .unwrap_or(0.)
                    == 255.
            });
            if input.segment_timestamp > self.segment_timestamp && !padding {
                self.segment_timestamp = input.segment_timestamp;
                let segment = Segment::decode(data)?;
                let curve_age = i128::from(input.last_update) - i128::from(input.segment_timestamp);
                if input.segment_timestamp > 0
                    && (0..=super::curve::HDA_TIMEOUT_NS).contains(&curve_age)
                {
                    self.curve.apply_segment(&segment, input.segment_timestamp);
                    self.curve
                        .consume_segment_ext(data, input.segment_timestamp, self.total_distance);
                }"""

PROF_EXPIRE_OLD = """        let age = i128::from(input.last_update) - i128::from(self.segment_timestamp);
        if self.mode >= 2 && self.route_state == 1 && !(0..=2_000_000_000).contains(&age) {
            self.route_state = 0;
            self.route_path = None;
            self.clear_route_filtered();
        }
        // PV5 (source `navi_curve_segment_099`): 0x099 drives only the curve route state.
        if let Some(data) = input.curve_segment {
            let padding = (1..=8).all(|index| {
                data.get(format!("BYTE_{index}").as_str())
                    .copied()
                    .unwrap_or(0.)
                    == 255.
            });
            if input.segment_timestamp > self.curve.segment_timestamp && !padding {
                let segment = Segment::decode(data)?;
                self.curve.apply_segment(&segment, input.segment_timestamp);
            }
        }
        self.curve.expire_route(input.last_update);"""

PROF_EXPIRE_NEW = """        let age = i128::from(input.last_update) - i128::from(self.segment_timestamp);
        let sparse_route_timeout = if !self.wrapped && !self.ev4 && pos_live {
            600_000_000_000_i128
        } else {
            2_000_000_000_i128
        };
        if self.mode >= 2 && self.route_state == 1 && !(0..=sparse_route_timeout).contains(&age) {
            self.route_state = 0;
            self.route_path = None;
            self.clear_route_filtered();
        }
        // PV5 (source `navi_curve_segment_099`): 0x099 drives only the curve route state.
        if let Some(data) = input.curve_segment {
            let padding = (1..=8).all(|index| {
                data.get(format!("BYTE_{index}").as_str())
                    .copied()
                    .unwrap_or(0.)
                    == 255.
            });
            if input.segment_timestamp > self.curve.segment_timestamp && !padding {
                let segment = Segment::decode(data)?;
                self.curve.apply_segment(&segment, input.segment_timestamp);
            }
        }
        self.curve.expire_route_with_pos(input.last_update, pos_live);"""

# Update ev4_padding_does_not_renew_the_route test in navigation/mod.rs since ALL cars now ignore all-FF padding!
NAV_MOD_PADDING_TEST_OLD = """        for (ev4, expected) in [(true, 100), (false, 200)] {"""
NAV_MOD_PADDING_TEST_NEW = """        for (ev4, expected) in [(true, 100), (false, 100)] {"""

# --- 10. navigation/events.rs (consume 0x4DC + stub with link_class & pos_live) ---
EVENTS_RAMP_OLD = """        if !self.wrapped && !self.ev4 && input.ramp_4b0_size == 8 {
            if let Some(ramp) = input.ramp_4b0 {
                self.curve.consume_ramp(
                    ramp,
                    input.ramp_4b0_timestamp,
                    curve_reset,
                    self.total_distance,
                    true,
                );
            }
        }
        if let Some(stub) = input.stub {
            self.curve
                .consume_stub(stub, input.stub_timestamp, curve_reset, self.total_distance);
        }
        output.curve = self.curve.update_outputs(
            self.total_distance,
            input.hda,
            input.hda_timestamp,
            input.last_update,
            input.blinkers,
        );"""

EVENTS_RAMP_NEW = """        if !self.wrapped && !self.ev4 && input.ramp_4b0_size == 8 {
            if let Some(ramp) = input.ramp_4b0 {
                self.curve.consume_ramp(
                    ramp,
                    input.ramp_4b0_timestamp,
                    curve_reset,
                    self.total_distance,
                    true,
                );
            }
        }
        if !self.wrapped && !self.ev4 && input.ramp_4dc_size == 8 {
            if let Some(ramp) = input.ramp_4dc {
                self.curve.consume_ramp_4dc(
                    ramp,
                    input.ramp_4dc_timestamp,
                    curve_reset,
                    self.total_distance,
                );
            }
        }
        let hda_link_class = input
            .hda
            .filter(|_| {
                input.hda_timestamp > 0
                    && (0..=super::curve::HDA_TIMEOUT_NS)
                        .contains(&(i128::from(input.last_update) - i128::from(input.hda_timestamp)))
            })
            .and_then(|d| d.get("LinkClass").copied())
            .map_or(0u8, |v| u8::try_from(v.trunc() as i64).unwrap_or(0));
        let pos_live = recent
            && input
                .position
                .and_then(|d| d.get("POS_OFFSET"))
                .copied()
                .map_or(false, |v| (v.trunc() as i64) != 8191)
            && input
                .position
                .and_then(|d| d.get("POS_RANGE_AVG_SPEED"))
                .copied()
                .map_or(false, |v| (v.trunc() as i64) < 510);
        if !input.stub_batch.is_empty() {
            for (ts, stub) in input.stub_batch {
                self.curve.consume_stub_with_turns(
                    stub,
                    *ts,
                    curve_reset,
                    self.total_distance,
                    hda_link_class,
                    pos_live,
                    true,
                );
            }
        } else if let Some(stub) = input.stub {
            self.curve.consume_stub_with_turns(
                stub,
                input.stub_timestamp,
                curve_reset,
                self.total_distance,
                hda_link_class,
                pos_live,
                false,
            );
        }
        output.curve = self.curve.update_outputs_with_pos(
            self.total_distance,
            input.hda,
            input.hda_timestamp,
            input.last_update,
            input.blinkers,
            pos_live,
        );"""

# --- 11. navigation/curve.rs (Pure-CAN ADASIS v2 city turns + NOO forks + 0x4DC + 0x4B9 FOW/speed) ---
CURVE_CONFIG_OLD = """#[derive(Clone, Copy, Debug)]
pub struct CurveConfig {
    pub speed_factor: f64,
    pub lower_limit: f64,
    pub decel_rate: f64,
    pub control_end: f64,
    pub ramp_control: bool,
}

impl Default for CurveConfig {
    fn default() -> Self {
        Self {
            speed_factor: 1.0,
            lower_limit: 30.0,
            decel_rate: 1.2,
            control_end: 3.0,
            ramp_control: true,
        }
    }
}

impl CurveConfig {
    pub fn read(params: &Params) -> Result<Self, Error> {
        let raw_factor = setting_int(params, "VehicleNaviCurveSpeedFactor")?;
        let factor = if raw_factor <= 0 { 100 } else { raw_factor };
        let raw_lower = setting_int(params, "AutoCurveSpeedLowerLimit")?;
        let lower = if raw_lower <= 0 { 30 } else { raw_lower };
        let raw_decel = setting_int(params, "AutoNaviSpeedDecelRate")?;
        let decel = if raw_decel <= 0 { 120 } else { raw_decel };
        let raw_end = match params.get("VehicleNaviCurveCtrlEnd")? {
            Some(bytes) if !bytes.is_empty() => setting_int(params, "VehicleNaviCurveCtrlEnd")?,
            _ => 3,
        };
        let ramp_control = match params.get("VehicleNaviRampCurveControl")? {
            Some(bytes) if !bytes.is_empty() => params.get_bool("VehicleNaviRampCurveControl")?,
            _ => true,
        };
        Ok(Self {
            speed_factor: (f64::from(factor) * 0.01).clamp(0.5, 2.0),
            lower_limit: f64::from(lower).max(5.0),
            decel_rate: (f64::from(decel) * 0.01).max(0.01),
            control_end: f64::from(raw_end).max(0.0),
            ramp_control,
        })
    }
}"""

CURVE_CONFIG_NEW = """fn read_patch_int(params: &openpilot_params::Params, key: &str, default: i32) -> i32 {
    params
        .get(key)
        .ok()
        .flatten()
        .and_then(|b| std::str::from_utf8(&b).ok()?.trim().parse::<f64>().ok())
        .filter(|v| v.is_finite())
        .map_or(default, |v| v.round() as i32)
}

#[derive(Clone, Copy, Debug)]
pub struct CurveConfig {
    pub speed_factor: f64,
    pub lower_limit: f64,
    pub decel_rate: f64,
    pub control_end: f64,
    pub ramp_control: bool,
    pub patch_can_atc_enable: bool,
    pub patch_can_highway_noo_enable: bool,
    pub patch_can_ramp_4dc_enable: bool,
    pub patch_can_arterial_fork_angle: f64,
    pub patch_can_dist_offset_m: f64,
    pub patch_can_non_highway_curve: bool,
    pub patch_can_noo_arm_dist: f64,
}

impl Default for CurveConfig {
    fn default() -> Self {
        Self {
            speed_factor: 1.0,
            lower_limit: 30.0,
            decel_rate: 1.2,
            control_end: 3.0,
            ramp_control: true,
            patch_can_atc_enable: true,
            patch_can_highway_noo_enable: true,
            patch_can_ramp_4dc_enable: true,
            patch_can_arterial_fork_angle: 28.0,
            patch_can_dist_offset_m: 0.0,
            patch_can_non_highway_curve: false,
            patch_can_noo_arm_dist: 600.0,
        }
    }
}

impl CurveConfig {
    pub fn read(params: &Params) -> Result<Self, Error> {
        let raw_factor = setting_int(params, "VehicleNaviCurveSpeedFactor")?;
        let factor = if raw_factor <= 0 { 100 } else { raw_factor };
        let raw_lower = setting_int(params, "AutoCurveSpeedLowerLimit")?;
        let lower = if raw_lower <= 0 { 30 } else { raw_lower };
        let raw_decel = setting_int(params, "AutoNaviSpeedDecelRate")?;
        let decel = if raw_decel <= 0 { 120 } else { raw_decel };
        let raw_end = match params.get("VehicleNaviCurveCtrlEnd")? {
            Some(bytes) if !bytes.is_empty() => setting_int(params, "VehicleNaviCurveCtrlEnd")?,
            _ => 3,
        };
        let ramp_control = match params.get("VehicleNaviRampCurveControl")? {
            Some(bytes) if !bytes.is_empty() => params.get_bool("VehicleNaviRampCurveControl")?,
            _ => true,
        };
        Ok(Self {
            speed_factor: (f64::from(factor) * 0.01).clamp(0.5, 2.0),
            lower_limit: f64::from(lower).max(5.0),
            decel_rate: (f64::from(decel) * 0.01).max(0.01),
            control_end: f64::from(raw_end).max(0.0),
            ramp_control,
            patch_can_atc_enable: read_patch_int(params, "PatchCanAtcEnable", 1) != 0,
            patch_can_highway_noo_enable: read_patch_int(params, "PatchCanHighwayNooEnable", 1) != 0,
            patch_can_ramp_4dc_enable: read_patch_int(params, "PatchCanRamp4dcEnable", 1) != 0,
            patch_can_arterial_fork_angle: f64::from(read_patch_int(params, "PatchCanArterialForkAngle", 28).clamp(15, 45)),
            patch_can_dist_offset_m: f64::from(read_patch_int(params, "PatchCanDistOffsetM", 0).clamp(-30, 30)),
            patch_can_non_highway_curve: read_patch_int(params, "PatchCanNonHighwayCurve", 0) != 0,
            patch_can_noo_arm_dist: f64::from(read_patch_int(params, "PatchCanNooArmDist", 600).clamp(300, 1000)),
        })
    }
}"""

CURVE_OUT_OLD = """#[derive(Clone, Copy, Debug, Default, serde::Serialize, serde::Deserialize)]
pub struct CurveOutput {
    pub distance: f64,
    pub speed: f64,
    pub curvature: f64,
    pub route_active: bool,
    pub route_state: u8,
    pub target_speed: f64,
    pub is_ramp: bool,
    pub road_allowed: bool,
    pub junction_type: u8,
    pub junction_side: u8,
    pub junction_distance: f64,
    pub junction_lane: u8,
    pub frw_info: u8,
}

#[derive(Debug)]
pub struct CurveState {
    pub config: CurveConfig,
    pub curves: Vec<CurvePoint>,
    pub ramp_curves: Vec<CurvePoint>,
    pub junctions: Vec<Junction>,
    pub route_state: u8,
    pub route_active: bool,
    pub path_index: Option<u8>,
    pub segment_timestamp: u64,
    pub proshort_timestamp: u64,
    pub proshort_4b7_timestamp: u64,
    pub ramp_timestamp: u64,
    pub ramp_4b0_timestamp: u64,
    pub stub_timestamp: u64,
    /// Curve-only route reset. The source shares one reset timestamp with the
    /// camera/bump events; here a route 3 / path 0|63 segment only drops curve
    /// input, so stock camera/bump control is unchanged when curves are off.
    pub route_reset_timestamp: u64,
}

impl Default for CurveState {
    fn default() -> Self {
        Self {
            config: CurveConfig::default(),
            curves: Vec::new(),
            ramp_curves: Vec::new(),
            junctions: Vec::new(),
            route_state: 3,
            route_active: false,
            path_index: None,
            segment_timestamp: 0,
            proshort_timestamp: 0,
            proshort_4b7_timestamp: 0,
            ramp_timestamp: 0,
            ramp_4b0_timestamp: 0,
            stub_timestamp: 0,
            route_reset_timestamp: 0,
        }
    }
}"""

CURVE_OUT_NEW = """pub const STUB_MPP_BRANCH_TYPE: u32 = 0x05;
const TURN_MAX_QUEUE: usize = 8;

#[derive(Clone, Copy, Debug)]
pub struct NaviTurnEntry {
    pub target: f64,
    pub turn_info: i16,
    pub angle: f64,
    pub fow: u8,
    pub lanes: u8,
    pub is_city_turn: bool,
}

#[derive(Clone, Copy, Debug)]
pub struct SubExitEntry {
    pub target: f64,
    pub angle: f64,
    pub fow: u8,
    pub btype: u32,
}

#[derive(Clone, Copy, Debug)]
pub struct FowEntry {
    pub target: f64,
    pub fow: u8,
    pub lanes: u8,
    pub speed_limit: f64,
}

#[derive(Clone, Copy, Debug)]
pub struct MppStubEntry {
    pub target: f64,
    pub angle: f64,
    pub fow: u8,
    pub lanes: u8,
    pub calc_bit: bool,
}

#[derive(Clone, Copy, Debug, serde::Serialize, serde::Deserialize)]
pub struct CurveOutput {
    pub distance: f64,
    pub speed: f64,
    pub curvature: f64,
    pub route_active: bool,
    pub route_state: u8,
    pub target_speed: f64,
    pub is_ramp: bool,
    pub road_allowed: bool,
    pub junction_type: u8,
    pub junction_side: u8,
    pub junction_distance: f64,
    pub junction_lane: u8,
    pub frw_info: u8,
    pub turn_info: i16,
    pub turn_distance: f64,
    pub turn_next_lanes: u8,
    pub segment_speed_limit: f64,
    pub link_class: u8,
}

impl Default for CurveOutput {
    fn default() -> Self {
        Self {
            distance: 0.0,
            speed: 0.0,
            curvature: 0.0,
            route_active: false,
            route_state: 0,
            target_speed: 0.0,
            is_ramp: false,
            road_allowed: false,
            junction_type: 0,
            junction_side: 0,
            junction_distance: 0.0,
            junction_lane: 0,
            frw_info: 0,
            turn_info: -1,
            turn_distance: 0.0,
            turn_next_lanes: 0,
            segment_speed_limit: 0.0,
            link_class: 0,
        }
    }
}

#[derive(Debug)]
pub struct CurveState {
    pub config: CurveConfig,
    pub curves: Vec<CurvePoint>,
    pub ramp_curves: Vec<CurvePoint>,
    pub junctions: Vec<Junction>,
    pub turns: Vec<NaviTurnEntry>,
    pub sub_exits: Vec<SubExitEntry>,
    pub fow_horizon: Vec<FowEntry>,
    pub last_mpp_stub: Option<MppStubEntry>,
    pub current_fow: u8,
    pub segment_speed_limit: f64,
    pub route_state: u8,
    pub route_active: bool,
    pub path_index: Option<u8>,
    pub segment_timestamp: u64,
    pub proshort_timestamp: u64,
    pub proshort_4b7_timestamp: u64,
    pub ramp_timestamp: u64,
    pub ramp_4b0_timestamp: u64,
    pub ramp_4dc_timestamp: u64,
    pub stub_timestamp: u64,
    /// Curve-only route reset. The source shares one reset timestamp with the
    /// camera/bump events; here a route 3 / path 0|63 segment only drops curve
    /// input, so stock camera/bump control is unchanged when curves are off.
    pub route_reset_timestamp: u64,
}

impl Default for CurveState {
    fn default() -> Self {
        Self {
            config: CurveConfig::default(),
            curves: Vec::new(),
            ramp_curves: Vec::new(),
            junctions: Vec::new(),
            turns: Vec::new(),
            sub_exits: Vec::new(),
            fow_horizon: Vec::new(),
            last_mpp_stub: None,
            current_fow: 0,
            segment_speed_limit: 0.0,
            route_state: 3,
            route_active: false,
            path_index: None,
            segment_timestamp: 0,
            proshort_timestamp: 0,
            proshort_4b7_timestamp: 0,
            ramp_timestamp: 0,
            ramp_4b0_timestamp: 0,
            ramp_4dc_timestamp: 0,
            stub_timestamp: 0,
            route_reset_timestamp: 0,
        }
    }
}"""

CURVE_CLEAR_OLD = """    pub fn clear(&mut self) {
        self.curves.clear();
        self.ramp_curves.clear();
        self.junctions.clear();
    }"""

CURVE_CLEAR_NEW = """    pub fn clear(&mut self) {
        self.curves.clear();
        self.ramp_curves.clear();
        self.junctions.clear();
        self.turns.clear();
        self.sub_exits.clear();
        self.last_mpp_stub = None;
        self.fow_horizon.clear();
        self.current_fow = 0;
        self.segment_speed_limit = 0.0;
    }

    pub fn expire_route_with_pos(&mut self, last_update: u64, pos_live: bool) {
        let timeout = if pos_live {
            600_000_000_000_i128
        } else {
            ROUTE_TIMEOUT_NS
        };
        let age = i128::from(last_update) - i128::from(self.segment_timestamp);
        if matches!(self.route_state, 0 | 1) && !(0..=timeout).contains(&age) {
            self.route_state = 3;
            self.route_active = false;
            self.path_index = None;
            self.clear();
        }
    }

    fn fow_before(&self, target: f64) -> u8 {
        let mut fow = self.current_fow;
        for entry in &self.fow_horizon {
            if entry.target < target - 20.0 {
                fow = entry.fow;
            } else {
                break;
            }
        }
        fow
    }

    fn upsert_fow(&mut self, target: f64, fow: u8, lanes: u8, spd_lim: f64, total_distance: f64) {
        if fow == 0 {
            return;
        }
        self.fow_horizon
            .retain(|x| (x.target - target).abs() > 15.0);
        self.fow_horizon.push(FowEntry {
            target,
            fow,
            lanes,
            speed_limit: spd_lim,
        });
        self.fow_horizon
            .sort_by(|a, b| a.target.total_cmp(&b.target));
        if let Some(last_behind) = self
            .fow_horizon
            .iter()
            .rposition(|x| x.target <= total_distance)
        {
            if last_behind > 0 {
                self.fow_horizon.drain(..last_behind);
            }
        }
        if let Some(first) = self.fow_horizon.first() {
            if first.target <= total_distance {
                self.current_fow = first.fow;
                if first.speed_limit > 0.0 {
                    self.segment_speed_limit = first.speed_limit;
                }
            }
        }
    }

    pub fn consume_segment_ext(&mut self, data: &Values, _timestamp: u64, total_distance: f64) {
        let mut raw = 0u64;
        for index in 0..8 {
            let byte = value_i64(data, &format!("BYTE_{}", index + 1), 0).clamp(0, 255) as u64;
            raw = raw.wrapping_add(byte << (index * 8));
        }
        if raw == u64::MAX {
            return;
        }
        let off = (raw & 0x1FFF) as f64;
        let calc = ((raw >> 22) & 0x3) as u8;
        let spc = ((raw >> 27) & 0x1F) as u32;
        let spd_lim = if (2..=31).contains(&spc) {
            f64::from((spc - 1) * 5)
        } else {
            0.0
        };
        let lfow = ((raw >> 32) & 0xFF) as u8;
        if matches!(calc, 0 | 1) && off <= 2500.0 {
            self.upsert_fow(
                total_distance + off,
                lfow & 0x0F,
                (lfow >> 4) & 0x0F,
                spd_lim,
                total_distance,
            );
        }
    }

    fn add_turn(
        &mut self,
        target: f64,
        turn_info: i16,
        angle: f64,
        fow: u8,
        lanes: u8,
        is_city_turn: bool,
    ) {
        let dedup_m = if angle.abs() < 60.0 { 120.0 } else { 50.0 };
        if let Some(item) = self
            .turns
            .iter_mut()
            .find(|t| (t.target - target).abs() <= dedup_m && t.turn_info == turn_info)
        {
            item.target = item.target.min(target);
            item.angle = angle;
            item.fow = fow;
            item.lanes = lanes;
            item.is_city_turn = is_city_turn;
            return;
        }
        self.turns.push(NaviTurnEntry {
            target,
            turn_info,
            angle,
            fow,
            lanes,
            is_city_turn,
        });
        self.turns.sort_by(|a, b| a.target.total_cmp(&b.target));
        self.turns.truncate(TURN_MAX_QUEUE);
    }

    fn classify_mpp_stub(&mut self, target: f64, angle: f64, fow: u8, lanes: u8, link_class: u8) {
        let pf = self.fow_before(target);
        let comp_sub = self
            .sub_exits
            .iter()
            .find(|s| (s.target - target).abs() <= 30.0 && s.btype == STUB_EXIT_BRANCH_TYPE)
            .copied();
        let is_hw_ramp = matches!(fow, 3 | 5 | 7);
        // 1. Highway mainline -> IC/JC/Rest ramp exit fork (3/4)
        if is_hw_ramp && (pf == 2 || link_class == 1) {
            if self.config.patch_can_highway_noo_enable {
                let side_ang = match comp_sub {
                    Some(sub) if angle.abs() < 5.0 => angle - sub.angle,
                    _ => angle,
                };
                if side_ang.abs() >= 5.0 {
                    let info = if side_ang < 0.0 { 3 } else { 4 };
                    self.add_turn(target, info, angle, fow, lanes, false);
                }
            }
            return;
        }
        // 2. Inner IC/JC diverging Y-fork (3/4)
        if is_hw_ramp {
            if let Some(sub) = comp_sub {
                if angle * sub.angle < 0.0 && (angle - sub.angle).abs() >= 20.0 {
                    if self.config.patch_can_highway_noo_enable {
                        let side_ang = angle - sub.angle;
                        let info = if side_ang < 0.0 { 3 } else { 4 };
                        self.add_turn(target, info, angle, fow, lanes, false);
                    }
                    return;
                }
            }
        }
        // 3. City / arterial 90-deg intersection turn (1 left / 2 right, 45..135 deg, excluding roundabouts FOW==4)
        if !is_hw_ramp
            && fow != 4
            && pf != 4
            && !matches!(link_class, 1 | 2)
            && (45.0..=135.0).contains(&angle.abs())
        {
            let info = if angle < 0.0 { 1 } else { 2 };
            self.add_turn(target, info, angle, fow, lanes, true);
            return;
        }
        // 4. Gentle arterial Y-fork (<45 deg) or ramp-exit merge
        if ((self.config.patch_can_arterial_fork_angle..45.0).contains(&angle.abs())
            && link_class == 5)
            || ((20.0..45.0).contains(&angle.abs()) && matches!(pf, 3 | 5) && fow != pf)
        {
            let info = if angle < 0.0 { 3 } else { 4 };
            self.add_turn(target, info, angle, fow, lanes, false);
        }
    }

    pub fn consume_ramp_4dc(
        &mut self,
        values: &Values,
        timestamp: u64,
        route_reset_timestamp: u64,
        total_distance: f64,
    ) {
        if !self.config.patch_can_ramp_4dc_enable || timestamp <= self.ramp_4dc_timestamp {
            return;
        }
        self.ramp_4dc_timestamp = timestamp;
        if timestamp <= route_reset_timestamp {
            return;
        }
        if let Some(curve) = decode_curve(values) {
            if curve.path_index == 9 && self.path_index == Some(8) {
                Self::add_curve(&mut self.ramp_curves, total_distance, curve, true);
            }
        }
    }

    pub fn consume_stub_with_turns(
        &mut self,
        values: &Values,
        timestamp: u64,
        route_reset_timestamp: u64,
        total_distance: f64,
        link_class: u8,
        pos_live: bool,
        from_batch: bool,
    ) {
        if !from_batch && timestamp <= self.stub_timestamp {
            return;
        }
        if timestamp > self.stub_timestamp {
            self.stub_timestamp = timestamp;
        }
        if timestamp <= route_reset_timestamp {
            return;
        }
        // 1. Existing upstream junction decode (0x49 / 0x01)
        if let Some(stub) = decode_stub(values) {
            let path_matches = self.path_index.is_none_or(|path| path == stub.path_index);
            if path_matches {
                self.add_junction(total_distance, stub);
            }
        }
        // 2. Pure-CAN Ioniq 5 N ADASIS v2 city turns & NOO forks
        if !pos_live || !self.route_active || self.route_state != 1 {
            return;
        }
        let off = value_i64(values, "STUB_OFFSET", 8191);
        let pidx = value_i64(values, "STUB_PATH_INDEX", 63);
        let spf = value_i64(values, "STUB_SUB_PATH_FLAGS", 7);
        let btype = value_i64(values, "STUB_BRANCH_TYPE", 0xFF);
        let rattr = value_i64(values, "STUB_ROAD_ATTR", 0);
        let ang = values.get("STUB_TURN_ANGLE").copied().unwrap_or(0.0);
        let lfow = value_i64(values, "STUB_LANE_FOW", 0).clamp(0, 255) as u8;
        if !(0..=2500).contains(&off) || matches!(pidx, 0 | 63) {
            return;
        }
        let Ok(pidx_u8) = u8::try_from(pidx) else {
            return;
        };
        if self.path_index != Some(pidx_u8) {
            return;
        }
        let tgt = total_distance + (off as f64);
        let fow = lfow & 0x0F;
        let lanes = (lfow >> 4) & 0x0F;
        let btype_u32 = u32::try_from(btype).unwrap_or(0xFF);
        if spf == 1 && matches!(btype_u32, STUB_EXIT_BRANCH_TYPE | STUB_MERGE_BRANCH_TYPE) {
            if !self
                .sub_exits
                .iter()
                .any(|s| (s.target - tgt).abs() <= 10.0 && s.btype == btype_u32)
            {
                self.sub_exits.push(SubExitEntry {
                    target: tgt,
                    angle: ang,
                    fow,
                    btype: btype_u32,
                });
                if self.sub_exits.len() > 64 {
                    self.sub_exits.drain(..self.sub_exits.len() - 64);
                }
            }
            if let Some(m) = self.last_mpp_stub {
                if (m.target - tgt).abs() <= 30.0 && m.calc_bit {
                    self.classify_mpp_stub(m.target, m.angle, m.fow, m.lanes, link_class);
                }
            }
        } else if spf == 0 && btype_u32 == STUB_MPP_BRANCH_TYPE {
            let calc_bit = (rattr & 0x08) != 0;
            if !calc_bit {
                self.turns.clear();
                self.sub_exits.clear();
                self.last_mpp_stub = None;
                return;
            }
            self.last_mpp_stub = Some(MppStubEntry {
                target: tgt,
                angle: ang,
                fow,
                lanes,
                calc_bit: true,
            });
            self.classify_mpp_stub(tgt, ang, fow, lanes, link_class);
            self.upsert_fow(tgt, fow, lanes, 0.0, total_distance);
        }
    }"""

CURVE_OUT_FN_OLD = """        let road_allowed = hda_fresh && matches!(link_class, 1 | 2);
        let mut out = CurveOutput {
            route_active: self.route_active,
            route_state: self.route_state,
            road_allowed,
            frw_info: if road_allowed { frw_info } else { 0 },
            ..CurveOutput::default()
        };"""

CURVE_OUT_FN_NEW = """        let road_allowed = hda_fresh
            && (matches!(link_class, 1 | 2)
                || (self.config.patch_can_non_highway_curve && link_class == 5));
        let mut out = CurveOutput {
            route_active: self.route_active,
            route_state: self.route_state,
            road_allowed,
            frw_info: if road_allowed { frw_info } else { 0 },
            segment_speed_limit: self.segment_speed_limit,
            link_class: if hda_fresh { link_class } else { 0 },
            ..CurveOutput::default()
        };"""

CURVE_UPDATE_WRAP_OLD = """    pub fn update_outputs(
        &mut self,
        total_distance: f64,
        hda: Option<&Values>,
        hda_timestamp: u64,
        last_update: u64,
        blinkers: [bool; 2],
    ) -> CurveOutput {"""

CURVE_UPDATE_WRAP_NEW = """    pub fn update_outputs(
        &mut self,
        total_distance: f64,
        hda: Option<&Values>,
        hda_timestamp: u64,
        last_update: u64,
        blinkers: [bool; 2],
    ) -> CurveOutput {
        self.update_outputs_with_pos(total_distance, hda, hda_timestamp, last_update, blinkers, false)
    }

    pub fn update_outputs_with_pos(
        &mut self,
        total_distance: f64,
        hda: Option<&Values>,
        hda_timestamp: u64,
        last_update: u64,
        blinkers: [bool; 2],
        pos_live: bool,
    ) -> CurveOutput {"""

CURVE_RETURN_TURN_OLD = """        if hda_fresh && matches!(link_class, 1..=3) && matches!(frw_info, 1..=4) {
            out.junction_type = 1;
            out.junction_side = 0;
            out.junction_distance = 500.0;
            out.junction_lane = 0;
        }
        out"""

CURVE_RETURN_TURN_NEW = """        if out.junction_type == 0
            && hda_fresh
            && matches!(link_class, 1..=3)
            && matches!(frw_info, 1..=4)
        {
            out.junction_type = 1;
            out.junction_side = 0;
            out.junction_distance = 500.0;
            out.junction_lane = 0;
        }
        self.turns.retain(|t| {
            let hold = if t.is_city_turn { 35.0 } else { 5.0 };
            t.target >= total_distance - hold
        });
        self.sub_exits
            .retain(|s| s.target >= total_distance - 30.0);
        if !pos_live || !hda_fresh || !self.route_active || self.route_state != 1 {
            self.turns.clear();
            self.sub_exits.clear();
            self.last_mpp_stub = None;
        } else if self.config.patch_can_atc_enable {
            if let Some(t0) = self.turns.first() {
                let rem = t0.target - total_distance - self.config.patch_can_dist_offset_m;
                out.turn_info = t0.turn_info;
                out.turn_distance = if t0.is_city_turn {
                    rem.max(-35.0)
                } else {
                    rem.max(0.0)
                };
                out.turn_next_lanes = t0.lanes;
            }
        }
        out"""

# Also remove early `return out;` at line 686 of curve.rs so turn output always runs!
CURVE_NO_EARLY_RET_OLD = """                out.junction_distance = (best.start - total_distance).max(0.0);
                out.junction_lane = best.lane;
                return out;"""
CURVE_NO_EARLY_RET_NEW = """                out.junction_distance = (best.start - total_distance).max(0.0);
                out.junction_lane = best.lane;
                // [Ioniq5N] fall through so ADASIS turn output always populates"""

CURVE_RAMP_PROMO_OLD = """            if ramp_armed {
                candidates_raw.extend(self.ramp_curves.iter().map(|&c| (c, true)));
            }"""
CURVE_RAMP_PROMO_NEW = """            if link_class == 5 && self.config.patch_can_non_highway_curve {
                candidates_raw.retain(|(c, _)| c.speed <= 55.0);
            }
            let noo_exit_armed = self.config.patch_can_atc_enable
                && self.config.patch_can_ramp_4dc_enable
                && pos_live
                && hda_fresh
                && self.route_active
                && self.route_state == 1
                && !(blinkers[0] && blinkers[1])
                && self.turns.iter().any(|t| {
                    !t.is_city_turn
                        && matches!(t.fow, 3 | 5 | 7)
                        && (0.0..=self.config.patch_can_noo_arm_dist).contains(&(t.target - total_distance))
                });
            if ramp_armed || (self.config.ramp_control && noo_exit_armed) {
                candidates_raw.extend(self.ramp_curves.iter().map(|&c| (c, true)));
            }"""

# --- 12. kick.rs (Left + Right TBT lane permission) ---
KICK_REQ_OLD = """                    self.tbt_lane_id = (self.request_side == 4
                        && hold.is_some_and(|h| h.source == "lane")
                        && record.and_then(|r| r.tbt_lane_request.as_deref()) == Some(id.as_str()))
                    .then(|| id.clone());"""
KICK_REQ_NEW = """                    self.tbt_lane_id = (matches!(self.request_side, 3 | 4)
                        && hold.is_some_and(|h| h.source == "lane")
                        && record.and_then(|r| r.tbt_lane_request.as_deref()) == Some(id.as_str()))
                    .then(|| id.clone());"""

KICK_RENEW_OLD = """            if renew && direction == 2 {
                if let Some(id) = self.tbt_lane_permission(now) {"""
KICK_RENEW_NEW = """            if renew && matches!(direction, 1 | 2) && direction + 2 == self.request_side {
                if let Some(id) = self.tbt_lane_permission(now) {"""

KICK_PERM_OLD = """            && hold.source == "lane"
            && hold.direction == Side::Right"""
KICK_PERM_NEW = """            && hold.source == "lane"
            && matches!(hold.direction, Side::Left | Side::Right)"""

# --- 13. carrot-man (types, bus, settings, mod, turn, tick) ---
CM_TYPES_OLD = """    pub left_blindspot: bool,
    pub right_blindspot: bool,
}"""
CM_TYPES_NEW = """    pub left_blindspot: bool,
    pub right_blindspot: bool,
    pub navi_motorway: bool,
    pub left_lane_line: i16,
    pub right_lane_line: i16,
    pub adj_lane_left: bool,
    pub adj_lane_right: bool,
    #[serde(default = "default_turn_none")]
    pub vehicle_navi_turn_info: i16,
    pub vehicle_navi_turn_distance: f64,
    pub vehicle_navi_turn_next_lanes: u8,
    pub vehicle_navi_segment_speed_limit: f64,
    pub vehicle_navi_link_class: u8,
}

fn default_turn_none() -> i16 {
    -1
}"""

CM_BUS_OLD = """        left_blindspot: reader.get_left_blindspot(),
        right_blindspot: reader.get_right_blindspot(),
    })"""
CM_BUS_NEW = """        left_blindspot: reader.get_left_blindspot(),
        right_blindspot: reader.get_right_blindspot(),
        navi_motorway: reader.get_navi_motorway(),
        left_lane_line: reader.get_left_lane_line(),
        right_lane_line: reader.get_right_lane_line(),
        adj_lane_left: false,
        adj_lane_right: false,
        vehicle_navi_turn_info: reader.get_vehicle_navi_turn_info(),
        vehicle_navi_turn_distance: f64::from(reader.get_vehicle_navi_turn_distance()),
        vehicle_navi_turn_next_lanes: reader.get_vehicle_navi_turn_next_lanes(),
        vehicle_navi_segment_speed_limit: f64::from(reader.get_vehicle_navi_segment_speed_limit()),
        vehicle_navi_link_class: reader.get_vehicle_navi_link_class(),
    })"""

CM_BUS_MODEL_OLD = """    let car = if car_topic.alive {
        let mut sample = car(topic!(state, "carState", CarState))?;
        sample.can_valid &= car_topic.valid;
        Some(sample)
    } else {
        None
    };
    let selfdrive_topic = state.topic("selfdriveState")?;
    let selfdrive_alive = selfdrive_topic.alive && selfdrive_topic.valid;
    let selfdrive = topic!(state, "selfdriveState", SelfdriveState);
    let model = topic!(state, "modelV2", ModelV2);
    let model_topic = state.topic("modelV2")?;
    let model_usable = car_topic.alive && car_topic.valid && model_topic.alive && model_topic.valid;
    let meta = model.get_meta()?;"""
CM_BUS_MODEL_NEW = """    let mut car = if car_topic.alive {
        let mut sample = car(topic!(state, "carState", CarState))?;
        sample.can_valid &= car_topic.valid;
        Some(sample)
    } else {
        None
    };
    let selfdrive_topic = state.topic("selfdriveState")?;
    let selfdrive_alive = selfdrive_topic.alive && selfdrive_topic.valid;
    let selfdrive = topic!(state, "selfdriveState", SelfdriveState);
    let model = topic!(state, "modelV2", ModelV2);
    let model_topic = state.topic("modelV2")?;
    let model_usable = car_topic.alive && car_topic.valid && model_topic.alive && model_topic.valid;
    let meta = model.get_meta()?;
    if let Some(ref mut sample) = car {
        if model_usable {
            let probs = model.get_lane_line_probs().ok();
            let p0 = probs.as_ref().and_then(|p| p.try_get(0)).unwrap_or(0.0);
            let p3 = probs.as_ref().and_then(|p| p.try_get(3)).unwrap_or(0.0);
            sample.adj_lane_left = meta.get_lane_change_available_left() || p0 > 0.35;
            sample.adj_lane_right = meta.get_lane_change_available_right() || p3 > 0.35;
        }
    }"""

CM_SETTINGS_DEF_OLD = """const fn default_three() -> f64 {
    3.0
}"""
CM_SETTINGS_DEF_NEW = """const fn default_three() -> f64 {
    3.0
}
const fn default_noo_fork_max() -> f64 {
    80.0
}
const fn default_noo_arm_dist() -> f64 {
    600.0
}
const fn default_hw_exit_lc_dist() -> f64 {
    2000.0
}
fn read_patch_int(params: &openpilot_params::Params, key: &str, default: i32) -> i32 {
    params
        .get(key)
        .ok()
        .flatten()
        .and_then(|b| std::str::from_utf8(&b).ok()?.trim().parse::<f64>().ok())
        .filter(|v| v.is_finite())
        .map_or(default, |v| v.round() as i32)
}"""

CM_SETTINGS_FIELDS_OLD = """    pub curve_factor: f64,
    pub language: String,
}"""
CM_SETTINGS_FIELDS_NEW = """    pub curve_factor: f64,
    pub language: String,
    #[serde(default = "default_true")]
    pub patch_can_atc_enable: bool,
    #[serde(default = "default_noo_fork_max")]
    pub patch_can_noo_fork_max_speed: f64,
    #[serde(default = "default_noo_arm_dist")]
    pub patch_can_noo_arm_dist: f64,
    #[serde(default = "default_hw_exit_lc_dist")]
    pub patch_can_hw_exit_lc_dist: f64,
}"""

CM_SETTINGS_READ_OLD = """            curve_factor: value("AutoCurveSpeedFactor")? * 0.01,
            language: language.into(),
        })"""
CM_SETTINGS_READ_NEW = """            curve_factor: value("AutoCurveSpeedFactor")? * 0.01,
            language: language.into(),
            patch_can_atc_enable: read_patch_int(params, "PatchCanAtcEnable", 1) != 0,
            patch_can_noo_fork_max_speed: f64::from(read_patch_int(params, "PatchCanNooForkMaxSpeed", 80).clamp(40, 120)),
            patch_can_noo_arm_dist: f64::from(read_patch_int(params, "PatchCanNooArmDist", 600).clamp(300, 1000)),
            patch_can_hw_exit_lc_dist: f64::from(read_patch_int(params, "PatchCanHwExitLcDist", 2000).clamp(500, 2000)),
        })"""

CM_SERV_MOD_FIELDS_OLD = """    /// On-ramp merge state (merge.rs).
    #[serde(skip)]
    pub merge: merge::Merge,
}"""
CM_SERV_MOD_FIELDS_NEW = """    /// On-ramp merge state (merge.rs).
    #[serde(skip)]
    pub merge: merge::Merge,
    /// [IONIQ5N_RUST] Pure-CAN turn source active on this tick.
    #[serde(skip)]
    pub pure_can_turn_active: bool,
    /// [IONIQ5N_RUST] Early 85..110 m turn blinker latch & 0.30 s dashed-pocket debounce.
    #[serde(skip)]
    pub early_turn_latched: bool,
    #[serde(skip)]
    pub dashed_pocket_since: Option<f64>,
}"""

CM_SERV_MOD_INIT_OLD = """            turn_floor_until: 0.,
        }"""
CM_SERV_MOD_INIT_NEW = """            turn_floor_until: 0.,
            pure_can_turn_active: false,
            early_turn_latched: false,
            dashed_pocket_since: None,
        }"""

CM_TURN_OLD = """        let turn_start = interpolate(
            num_traits::ToPrimitive::to_f64(&self.nav.next_road_width).unwrap_or(0.),
            &[5., 10.],
            &[43., 60.],
        );"""

CM_TURN_NEW = """        let mut turn_start = interpolate(
            num_traits::ToPrimitive::to_f64(&self.nav.next_road_width).unwrap_or(0.),
            &[5., 10.],
            &[43., 60.],
        );
        // [IONIQ5N_RUST] Early 85..110 m turn blinker when already in target lane (non-dashed + outer),
        // with 115 m braking hysteresis latch, >50 m dashed turn-pocket unlatch (0.30 s), and continuous <=43 m cap.
        if check && matches!(turn_info, 1 | 2) {
            if let Some(c) = car {
                let (target_line, adj_open) = if turn_info == 1 {
                    (c.left_lane_line, c.adj_lane_left)
                } else {
                    (c.right_lane_line, c.adj_lane_right)
                };
                let is_dashed = matches!(target_line, 10 | 15 | 30 | 35);
                let is_yellow = target_line / 10 == 2;
                let in_outer_lane = target_line >= 10 && !is_dashed && (is_yellow || !adj_open);
                let early_d = interpolate(c.v_ego * 3.6, &[20., 40., 60.], &[85., 95., 110.]);
                let now = self.speed.tick_now;
                let mut dashed_pocket_open = false;
                if self.early_turn_latched {
                    if distance > 115. || distance < -35. {
                        self.early_turn_latched = false;
                        self.dashed_pocket_since = None;
                    } else if is_dashed && distance > 50. {
                        let since = *self.dashed_pocket_since.get_or_insert(now);
                        if now - since >= 0.30 {
                            self.early_turn_latched = false;
                            self.dashed_pocket_since = None;
                            dashed_pocket_open = true;
                        }
                    } else {
                        self.dashed_pocket_since = None;
                    }
                } else {
                    self.dashed_pocket_since = None;
                    if is_dashed && distance > 50. {
                        dashed_pocket_open = true;
                    } else if in_outer_lane && distance > 0. && distance <= early_d {
                        self.early_turn_latched = true;
                    }
                }
                if dashed_pocket_open {
                    turn_start = turn_start.min(43.);
                } else if self.early_turn_latched {
                    turn_start = turn_start.max(115.);
                }
            }
        } else if check {
            self.early_turn_latched = false;
            self.dashed_pocket_since = None;
        }"""

CM_TURN_SHIFT_OLD = """        // Turn phase and turn speed from where the car turns rather than
        // TMAP's turn point (TMAP's lane guidance above keeps its own distance).
        let distance = if self.settings.atc_turn_point_shift {
            shifted_turn_distance(turn_info, distance)
        } else {
            distance
        };"""
CM_TURN_SHIFT_NEW = """        // Turn phase and turn speed from where the car turns rather than
        // TMAP's turn point (pure-CAN ADASIS center-node distances stay unshifted).
        let distance = if self.settings.atc_turn_point_shift && !self.pure_can_turn_active {
            shifted_turn_distance(turn_info, distance)
        } else {
            distance
        };"""

CM_TURN_FORK_DIST_OLD = """        let fork_lane_start =
            lane_changes_start(self.nav.road_limit.max(30.) / 3.6 * FORK_FINISH_S);"""
CM_TURN_FORK_DIST_NEW = """        let mut fork_lane_start =
            lane_changes_start(self.nav.road_limit.max(30.) / 3.6 * FORK_FINISH_S);
        // [IONIQ5N_RUST] Highway IC/JC 2,000 m early fork arming (1,000 m on ramps).
        if matches!(turn_info, 3 | 4) {
            if let Some(c) = car {
                if c.vehicle_navi_link_class == 1 || c.navi_motorway {
                    fork_lane_start = fork_lane_start.max(self.settings.patch_can_hw_exit_lc_dist);
                } else if c.vehicle_navi_link_class == 2 {
                    fork_lane_start =
                        fork_lane_start.max(self.settings.patch_can_hw_exit_lc_dist.min(1000.));
                }
            }
        }"""

CM_TICK_PURE_CAN_OLD = """        let mut debug_text = String::new();
        if !route_connected {"""
CM_TICK_PURE_CAN_NEW = """        let mut debug_text = String::new();
        self.pure_can_turn_active = false;
        if !route_connected {
            self.nav.next_road_width = 0;"""

CM_TICK_PURE_CAN_INJECT_OLD = """        let (rear_speed, rear_remaining) = self.rear_camera(car, delta);"""
CM_TICK_PURE_CAN_INJECT_NEW = """        // [IONIQ5N_RUST] Pure-CAN ADASIS v2 city turns & NOO highway forks when external/Mapbox nav is idle.
        let mut pure_can_fork_cap_dist = 0.0_f64;
        if !route_connected
            && !self.speed.external_active
            && input.nav_instruction.is_none()
            && self.settings.patch_can_atc_enable
        {
            if let Some(c) = car {
                if c.speed_limit <= 0. && c.vehicle_navi_segment_speed_limit >= 30. {
                    self.nav.road_limit = c.vehicle_navi_segment_speed_limit;
                }
                if matches!(c.vehicle_navi_turn_info, 1..=4) {
                    self.pure_can_turn_active = true;
                    self.nav.turn_info = i64::from(c.vehicle_navi_turn_info);
                    self.nav.x_turn_distance = c.vehicle_navi_turn_distance;
                    self.nav.next_road_width = if c.vehicle_navi_turn_next_lanes > 0 {
                        (f64::from(c.vehicle_navi_turn_next_lanes) * 3.5).clamp(5.0, 14.0) as i64
                    } else {
                        7
                    };
                    if matches!(c.vehicle_navi_turn_info, 3 | 4)
                        && c.vehicle_navi_turn_distance > 0.
                        && c.vehicle_navi_turn_distance <= self.settings.patch_can_noo_arm_dist
                    {
                        pure_can_fork_cap_dist = c.vehicle_navi_turn_distance;
                    }
                    if c.vehicle_navi_turn_distance <= 2050. {
                        self.nav.active_carrot = self.nav.active_carrot.max(6);
                    }
                }
            }
        }
        let (rear_speed, rear_remaining) = self.rear_camera(car, delta);"""

CM_TICK_FORK_CAP_OLD = """        let mut atc = self.auto_turn((self.nav.turn_info, self.nav.x_turn_distance), car, true);"""
CM_TICK_FORK_CAP_NEW = """        let mut atc = self.auto_turn((self.nav.turn_info, self.nav.x_turn_distance), car, true);
        if pure_can_fork_cap_dist > 0. && !atc.kind.ends_with(" canceled") {
            let cap_spd = current_speed(
                pure_can_fork_cap_dist - atc.distance,
                (self.settings.patch_can_noo_fork_max_speed, 2.0),
                self.settings.deceleration,
            );
            atc.desired = atc.desired.min(cap_spd);
        }"""

# --- 14. blink (tbt.rs, snapshot.rs, display.rs, source.rs) ---
BLINK_TBT_CAR_OLD = """pub struct TbtCar {
    pub rear_inputs_available: bool,
    pub right_rear_blocked: bool,
    pub right_blindspot: bool,
}"""
BLINK_TBT_CAR_NEW = """pub struct TbtCar {
    pub rear_inputs_available: bool,
    pub right_rear_blocked: bool,
    pub right_blindspot: bool,
    pub left_rear_blocked: bool,
    pub left_blindspot: bool,
}"""

BLINK_TBT_CAND_OLD = """pub fn candidate(
    car: &Car,
    tbt: TbtCar,
    model: &Model,
    meta: &Meta,
    nav: &Nav,
    limit: f64,
) -> bool {
    let edges_ok =
        [0, 4, 8].iter().all(
            |&i| match (model.road_edges[1].get(i), model.lane_lines[2].get(i)) {
                (Some(&edge), Some(&line)) => edge.is_finite() && edge - line >= 2.5,
                _ => false,
            },
        );
    matches!(nav.turn_info, 2 | 4)
        && nav.distance.is_finite()
        && 0. < nav.distance
        && nav.distance <= limit
        && car.v_ego.is_finite()
        && car.v_ego >= INDICATOR_SPEED_MIN
        && car.drive
        && car.can_valid
        && !car.trailer_connected
        && !car.steering_pressed
        && !car.steer_fault_temporary
        && !car.steer_fault_permanent
        && tbt.rear_inputs_available
        && !tbt.right_rear_blocked
        && meta.lane_change_available_right
        && 2.5 < meta.lane_width_right
        && meta.lane_width_right < 5.0
        && model.lane_line_probs[2] > 0.5
        && model.lane_line_probs[3] > 0.5
        && edges_ok
        && car.right_lane_line >= 0
        && matches!(car.right_lane_line % 10, 0 | 5)
        && car.right_lane_line / 10 != 2
        && model.desire_state[1] + model.desire_state[2] <= 0.1
}"""

BLINK_TBT_CAND_NEW = """pub fn target_side(turn_info: i32) -> Option<super::Side> {
    match turn_info {
        1 | 3 => Some(super::Side::Left),
        2 | 4 => Some(super::Side::Right),
        _ => None,
    }
}

pub fn candidate(
    car: &Car,
    tbt: TbtCar,
    model: &Model,
    meta: &Meta,
    nav: &Nav,
    limit: f64,
) -> bool {
    let Some(side) = target_side(nav.turn_info) else {
        return false;
    };
    let (rear_blocked, lc_avail, lane_width, cross_prob, outer_prob, lane_line, edges_ok, edge_far_ok) =
        match side {
            super::Side::Right => {
                let edges = [0, 4, 8].iter().all(|&i| {
                    match (model.road_edges[1].get(i), model.lane_lines[2].get(i)) {
                        (Some(&edge), Some(&line)) => edge.is_finite() && edge - line >= 2.5,
                        _ => false,
                    }
                });
                let far = [0, 4, 8].iter().all(|&i| {
                    match (model.road_edges[1].get(i), model.lane_lines[2].get(i)) {
                        (Some(&edge), Some(&line)) => edge.is_finite() && edge - line >= 3.2,
                        _ => false,
                    }
                });
                (
                    tbt.right_rear_blocked || tbt.right_blindspot,
                    meta.lane_change_available_right,
                    meta.lane_width_right,
                    model.lane_line_probs[2],
                    model.lane_line_probs[3],
                    car.right_lane_line,
                    edges,
                    far,
                )
            }
            super::Side::Left => {
                let edges = [0, 4, 8].iter().all(|&i| {
                    match (model.road_edges[0].get(i), model.lane_lines[1].get(i)) {
                        (Some(&edge), Some(&line)) => edge.is_finite() && line - edge >= 2.5,
                        _ => false,
                    }
                });
                let far = [0, 4, 8].iter().all(|&i| {
                    match (model.road_edges[0].get(i), model.lane_lines[1].get(i)) {
                        (Some(&edge), Some(&line)) => edge.is_finite() && line - edge >= 3.2,
                        _ => false,
                    }
                });
                (
                    tbt.left_rear_blocked || tbt.left_blindspot,
                    meta.lane_change_available_left,
                    meta.lane_width_left,
                    model.lane_line_probs[1],
                    model.lane_line_probs[0],
                    car.left_lane_line,
                    edges,
                    far,
                )
            }
        };
    nav.distance.is_finite()
        && 0. < nav.distance
        && nav.distance <= limit
        && car.v_ego.is_finite()
        && car.v_ego >= INDICATOR_SPEED_MIN
        && car.drive
        && car.can_valid
        && !car.trailer_connected
        && !car.steering_pressed
        && !car.steer_fault_temporary
        && !car.steer_fault_permanent
        && tbt.rear_inputs_available
        && !rear_blocked
        && lc_avail
        && 2.5 < lane_width
        && lane_width < 5.0
        && cross_prob > 0.5
        && (outer_prob > 0.25 || edge_far_ok)
        && edges_ok
        && lane_line >= 0
        && matches!(lane_line % 10, 0 | 5)
        && lane_line / 10 != 2
        && model.desire_state[1] + model.desire_state[2] <= 0.1
}"""

BLINK_TBT_INPUT_OLD = """    pub front_clear: bool,
    pub distance_limit: f64,
}

#[derive(Debug)]
pub struct TbtBlinker {
    pub phase: &'static str,
    ready_since: Option<f64>,
    pub started: f64,
    completed: f64,
    last_distance: Option<f64>,
    last_time: Option<f64>,
    pub reason: &'static str,
    display_only: bool,
}

impl Default for TbtBlinker {
    fn default() -> Self {
        Self {
            phase: "idle",
            ready_since: None,
            started: 0.,
            completed: 0.,
            last_distance: None,
            last_time: None,
            reason: "idle",
            display_only: false,
        }
    }
}"""

BLINK_TBT_INPUT_NEW = """    pub front_clear: bool,
    pub front_clear_left: bool,
    pub left_enabled: bool,
    pub distance_limit: f64,
}

#[derive(Debug)]
pub struct TbtBlinker {
    pub phase: &'static str,
    pub side: Option<super::Side>,
    ready_since: Option<f64>,
    pub started: f64,
    completed: f64,
    last_distance: Option<f64>,
    last_time: Option<f64>,
    pub reason: &'static str,
    display_only: bool,
}

impl Default for TbtBlinker {
    fn default() -> Self {
        Self {
            phase: "idle",
            side: None,
            ready_since: None,
            started: 0.,
            completed: 0.,
            last_distance: None,
            last_time: None,
            reason: "idle",
            display_only: false,
        }
    }
}"""

BLINK_TBT_UPDATE_OLD = """    fn request(&self) -> Request {
        Some((
            if self.display_only {
                "tbt_display"
            } else {
                "lane"
            },
            super::Side::Right,
        ))
    }

    pub fn update(&mut self, i: TbtInput<'_>) -> Request {
        // Gaps reset confirmation and cancel an owned indication, never replay it.
        let gap = self
            .last_time
            .is_some_and(|t| !(0. ..=0.35).contains(&(i.now - t)));
        self.last_time = Some(i.now);
        if !i.enabled
            || !i.distance_limit.is_finite()
            || !(0. < i.distance_limit && i.distance_limit <= f64::from(RIGHT_LANE_CHANGE_MAX_M))
        {
            self.phase = "idle";
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "disabled";
            return None;
        }
        // `valid` already requires fresh model and navigation in carrot.
        let (true, false, Some((model, meta)), Some(nav)) = (i.valid, gap, i.model, i.nav) else {
            self.ready_since = None;
            return if self.owned() {
                self.cancel("inputs")
            } else {
                None
            };
        };
        let distance = nav.distance;
        if !matches!(nav.turn_info, 2 | 4)
            || !distance.is_finite()
            || distance <= 0.
            || distance > i.distance_limit
        {
            self.phase = "idle";
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "route";
            return None;
        }
        if matches!(meta.desire, "turnLeft" | "turnRight") {
            return self.cancel("turn_started");
        }
        let previous = self.last_distance.replace(distance);
        if previous.is_some_and(|p| distance > p + 30.) {
            return self.cancel("route_jump");
        }
        let car = i.car;
        if i.manual || car.steering_pressed || car.left_blinker {
            if self.phase == "idle" {
                // A correction must not disable this TBT; require a new confirmation.
                self.ready_since = None;
                self.reason = "driver";
                return None;
            }
            return self.cancel("driver");
        }
        if i.busy && self.owned() {
            return self.cancel("atc");
        }
        if self.phase == "cancelled" {
            return None;
        }
        let (state, direction) = (meta.lane_change_state, meta.lane_change_direction);
        let active = matches!(state, "laneChangeStarting" | "laneChangeFinishing");
        if self.owned() {
            if i.now - self.started > MANEUVER_TIMEOUT_SEC || (active && direction != "right") {
                return self.cancel("maneuver");
            }
            if active {
                self.phase = if state == "laneChangeFinishing" {
                    "finishing"
                } else {
                    "changing"
                };
            } else if self.phase == "finishing" {
                self.phase = "cooldown";
                self.completed = i.now;
                self.ready_since = None;
                self.reason = "completed";
                return None;
            } else if self.phase == "changing" {
                return self.cancel("interrupted");
            } else if i.now - self.started >= START_TIMEOUT_SEC && !self.display_only {
                return self.cancel("start_timeout");
            } else if !i.front_clear {
                return self.cancel("front");
            } else if !candidate(car, i.tbt, model, meta, nav, i.distance_limit) {
                return self.cancel("start");
            }
            self.reason = self.phase;
            return self.request();
        }
        if self.phase == "cooldown" && i.now - self.completed < REPEAT_DELAY_SEC {
            return None;
        }
        // Existing ATC preparation is not competing: the add-on may light the
        // lamp while that same right-turn preparation waits.
        let preparing_right = state == "preLaneChange"
            && direction == "right"
            && matches!(nav.atc_type.as_str(), "atc right" | "fork right");
        // Do not turn another indication's isolated lamp or tail into steering
        // intent (carrot bd6e53745).
        if car.v_ego >= LANE_CHANGE_SPEED_MIN && meta.isolation_mask != 0 {
            self.ready_since = None;
            self.reason = "isolation";
            return None;
        }
        if (state != "off" && !preparing_right)
            || car.left_blinker
            || car.right_blinker
            || i.busy
            || !i.front_clear
            || !candidate(car, i.tbt, model, meta, nav, i.distance_limit)
        {
            self.ready_since = None;
            self.reason = "waiting_conditions";
            return None;
        }
        let since = *self.ready_since.get_or_insert(i.now);
        if i.now - since < CONFIRM_SEC {
            self.reason = "confirming";
            return None;
        }
        self.phase = "waiting";
        self.started = i.now;
        self.reason = "trigger";
        self.display_only = car.v_ego < LANE_CHANGE_SPEED_MIN;
        self.request()
    }"""

BLINK_TBT_UPDATE_NEW = """    fn request(&self) -> Request {
        Some((
            if self.display_only {
                "tbt_display"
            } else {
                "lane"
            },
            self.side.unwrap_or(super::Side::Right),
        ))
    }

    pub fn update(&mut self, i: TbtInput<'_>) -> Request {
        // Gaps reset confirmation and cancel an owned indication, never replay it.
        let gap = self
            .last_time
            .is_some_and(|t| !(0. ..=0.35).contains(&(i.now - t)));
        self.last_time = Some(i.now);
        if !i.enabled
            || !i.distance_limit.is_finite()
            || !(0. < i.distance_limit && i.distance_limit <= f64::from(RIGHT_LANE_CHANGE_MAX_M))
        {
            self.phase = "idle";
            self.side = None;
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "disabled";
            return None;
        }
        // `valid` already requires fresh model and navigation in carrot.
        let (true, false, Some((model, meta)), Some(nav)) = (i.valid, gap, i.model, i.nav) else {
            self.ready_since = None;
            return if self.owned() {
                self.cancel("inputs")
            } else {
                None
            };
        };
        let distance = nav.distance;
        let Some(side) = target_side(nav.turn_info) else {
            self.phase = "idle";
            self.side = None;
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "route";
            return None;
        };
        if side == super::Side::Left && !i.left_enabled {
            if self.owned() {
                return self.cancel("disabled");
            }
            self.phase = "idle";
            self.side = None;
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "disabled";
            return None;
        }
        if !distance.is_finite() || distance <= 0. || distance > i.distance_limit {
            self.phase = "idle";
            self.side = None;
            self.ready_since = None;
            self.last_distance = None;
            self.reason = "route";
            return None;
        }
        if self.side.is_some() && self.side != Some(side) {
            if self.owned() {
                return self.cancel("route_jump");
            }
            self.phase = "idle";
            self.ready_since = None;
            self.last_distance = None;
        }
        self.side = Some(side);
        let side_name = side.name();
        let front_clear = if side == super::Side::Left {
            i.front_clear_left
        } else {
            i.front_clear
        };
        if matches!(meta.desire, "turnLeft" | "turnRight") {
            return self.cancel("turn_started");
        }
        let previous = self.last_distance.replace(distance);
        if previous.is_some_and(|p| distance > p + 30.) {
            return self.cancel("route_jump");
        }
        let car = i.car;
        let opp_blinker = if side == super::Side::Left {
            car.right_blinker
        } else {
            car.left_blinker
        };
        if i.manual || car.steering_pressed || opp_blinker {
            if self.phase == "idle" {
                // A correction must not disable this TBT; require a new confirmation.
                self.ready_since = None;
                self.reason = "driver";
                return None;
            }
            return self.cancel("driver");
        }
        if i.busy && self.owned() {
            return self.cancel("atc");
        }
        if self.phase == "cancelled" {
            return None;
        }
        let (state, direction) = (meta.lane_change_state, meta.lane_change_direction);
        let active = matches!(state, "laneChangeStarting" | "laneChangeFinishing");
        if self.owned() {
            if i.now - self.started > MANEUVER_TIMEOUT_SEC || (active && direction != side_name) {
                return self.cancel("maneuver");
            }
            if active {
                self.phase = if state == "laneChangeFinishing" {
                    "finishing"
                } else {
                    "changing"
                };
            } else if self.phase == "finishing" {
                self.phase = "cooldown";
                self.completed = i.now;
                self.ready_since = None;
                self.reason = "completed";
                return None;
            } else if self.phase == "changing" {
                return self.cancel("interrupted");
            } else if i.now - self.started >= START_TIMEOUT_SEC && !self.display_only {
                return self.cancel("start_timeout");
            } else if !front_clear {
                return self.cancel("front");
            } else if !candidate(car, i.tbt, model, meta, nav, i.distance_limit) {
                return self.cancel("start");
            }
            self.reason = self.phase;
            return self.request();
        }
        if self.phase == "cooldown" && i.now - self.completed < REPEAT_DELAY_SEC {
            return None;
        }
        // Stationary / crawling (< 10 km/h) at red lights: suppress stale prepare banners.
        if !car.v_ego.is_finite() || car.v_ego < INDICATOR_SPEED_MIN {
            self.ready_since = None;
            self.reason = "idle";
            return None;
        }
        // Existing ATC preparation is not competing: the add-on may light the
        // lamp while that same-side turn preparation waits.
        let preparing_same = state == "preLaneChange"
            && direction == side_name
            && ((side == super::Side::Right
                && matches!(nav.atc_type.as_str(), "atc right" | "fork right"))
                || (side == super::Side::Left
                    && matches!(nav.atc_type.as_str(), "atc left" | "fork left")));
        // Do not turn another indication's isolated lamp or tail into steering
        // intent (carrot bd6e53745).
        if car.v_ego >= LANE_CHANGE_SPEED_MIN && meta.isolation_mask != 0 {
            self.ready_since = None;
            self.reason = "isolation";
            return None;
        }
        if (state != "off" && !preparing_same)
            || car.left_blinker
            || car.right_blinker
            || i.busy
            || !front_clear
            || !candidate(car, i.tbt, model, meta, nav, i.distance_limit)
        {
            self.ready_since = None;
            self.reason = "waiting_conditions";
            return None;
        }
        let since = *self.ready_since.get_or_insert(i.now);
        if i.now - since < CONFIRM_SEC {
            self.reason = "confirming";
            return None;
        }
        self.phase = "waiting";
        self.started = i.now;
        self.reason = "trigger";
        self.display_only = car.v_ego < LANE_CHANGE_SPEED_MIN;
        self.request()
    }"""

BLINK_SNAP_OLD = """        TbtCar {
            rear_inputs_available: cs.get_tbt_rear_inputs_available(),
            right_rear_blocked: cs.get_tbt_right_rear_blocked(),
            right_blindspot: cs.get_right_blindspot(),
        },"""
BLINK_SNAP_NEW = """        TbtCar {
            rear_inputs_available: cs.get_tbt_rear_inputs_available(),
            right_rear_blocked: cs.get_tbt_right_rear_blocked(),
            right_blindspot: cs.get_right_blindspot(),
            left_rear_blocked: cs.get_tbt_left_rear_blocked(),
            left_blindspot: cs.get_left_blindspot(),
        },"""

BLINK_DISP_IN_OLD = """    pub tbt_enabled: bool,
    pub front_clear: bool,
    pub observed_source: &'a str,"""
BLINK_DISP_IN_NEW = """    pub tbt_enabled: bool,
    pub tbt_side: Option<Side>,
    pub front_clear: bool,
    pub front_clear_left: bool,
    pub observed_source: &'a str,"""

BLINK_DISP_TBT_OLD = """                } else if i.tbt_enabled
                    && matches!(i.tbt_phase, "idle" | "cooldown")
                    && matches!(i.tbt_reason, "confirming" | "waiting_conditions")
                {
                    let mut reason = i.tbt_reason;
                    if reason == "waiting_conditions" {
                        if i.car.right_blindspot {
                            reason = "bsd";
                        } else if !i.front_clear {
                            reason = "front";
                        }
                    }
                    value = Some(
                        json!({"origin": "tbt", "direction": "right", "state": "prepare",
                        "reason": reason}),
                    );
                }"""
BLINK_DISP_TBT_NEW = """                } else if i.tbt_enabled
                    && matches!(i.tbt_phase, "idle" | "cooldown")
                    && matches!(i.tbt_reason, "confirming" | "waiting_conditions")
                {
                    let side = i.tbt_side.unwrap_or(Side::Right);
                    let mut reason = i.tbt_reason;
                    if reason == "waiting_conditions" {
                        let bsd = if side == Side::Left {
                            i.car.left_blindspot
                        } else {
                            i.car.right_blindspot
                        };
                        let fc = if side == Side::Left {
                            i.front_clear_left
                        } else {
                            i.front_clear
                        };
                        if bsd {
                            reason = "bsd";
                        } else if !fc {
                            reason = "front";
                        }
                    }
                    value = Some(
                        json!({"origin": "tbt", "direction": side.name(), "state": "prepare",
                        "reason": reason}),
                    );
                }"""

BLINK_SRC_LANE_REQ_OLD = """    (stamp.is_finite()
        && (0. ..0.2).contains(&(now - stamp))
        && journal.get("direction").and_then(Value::as_i64) == Some(2)
        && matches!(mask, 2 | 3)
        && !request.is_empty()
        && request.len() <= 100)
        .then(|| request.to_owned())"""
BLINK_SRC_LANE_REQ_NEW = """    let dir = journal.get("direction").and_then(Value::as_i64);
    (stamp.is_finite()
        && (0. ..0.2).contains(&(now - stamp))
        && matches!(dir, Some(1 | 2))
        && (mask & dir.unwrap_or(0)) != 0
        && !request.is_empty()
        && request.len() <= 100)
        .then(|| request.to_owned())"""

BLINK_SRC_HW_OLD = """        let highway = event_of(topic("longitudinalPlan").filter(|t| fresh_topic(t, now, 0.35)))
            .and_then(|e| match e.which().ok()? {
                event::Which::LongitudinalPlan(v) => v.ok(),
                _ => None,
            })
            .is_some_and(|plan| plan.get_signal_detection_suspended());
        let tbt_distance = crate::tbt::right_lane_change_distance(
            crate::setting_int(settings, "AutoTurnControlRightLaneChange"),
            highway,
        );"""
BLINK_SRC_HW_NEW = """        let link_class = cs.get_vehicle_navi_link_class();
        let highway = event_of(topic("longitudinalPlan").filter(|t| fresh_topic(t, now, 0.35)))
            .and_then(|e| match e.which().ok()? {
                event::Which::LongitudinalPlan(v) => v.ok(),
                _ => None,
            })
            .is_some_and(|plan| plan.get_signal_detection_suspended())
            || cs.get_navi_motorway()
            || link_class == 1;
        let raw_tbt_setting = crate::setting_int(settings, "AutoTurnControlRightLaneChange");
        let tbt_distance = if !highway && link_class == 2 {
            crate::tbt::right_lane_change_distance(raw_tbt_setting, true).min(1000)
        } else {
            crate::tbt::right_lane_change_distance(raw_tbt_setting, highway)
        };"""

BLINK_SRC_FC_OLD = """                let mut leads: Vec<_> = r
                    .get_leads_right()
                    .map(|list| list.iter().map(lead).collect())
                    .unwrap_or_default();
                if let Ok(l) = r.get_lead_right() {
                    leads.push(lead(l));
                }
                right_front_clear(errors, &leads)
            });"""
BLINK_SRC_FC_NEW = """                let mut leads: Vec<_> = r
                    .get_leads_right()
                    .map(|list| list.iter().map(lead).collect())
                    .unwrap_or_default();
                if let Ok(l) = r.get_lead_right() {
                    leads.push(lead(l));
                }
                crate::tbt::right_front_clear_with_gap(
                    errors,
                    &leads,
                    f64::from(cs.get_v_ego()),
                    side_gap_sec,
                )
            });
        let front_clear_left = (tbt_enabled || overtake_enabled)
            && self.front_radar
            && radar.is_some_and(|r| {
                let errors = r.get_radar_errors().is_ok_and(|e| {
                    e.get_can_error()
                        || e.get_radar_fault()
                        || e.get_wrong_config()
                        || e.get_radar_unavailable_temporary()
                });
                let lead = |l: openpilot_cereal::log_capnp::radar_state::lead_data::Reader<'_>| {
                    openpilot_desire::types::Lead {
                        status: l.get_status(),
                        d_rel: l.get_d_rel().into(),
                        v_rel: Some(l.get_v_rel().into()),
                        v_lead: Some(l.get_v_lead().into()),
                        radar_track_id: l.get_radar_track_id().into(),
                    }
                };
                let mut leads: Vec<_> = r
                    .get_leads_left()
                    .map(|list| list.iter().map(lead).collect())
                    .unwrap_or_default();
                if let Ok(l) = r.get_lead_left() {
                    leads.push(lead(l));
                }
                crate::tbt::right_front_clear_with_gap(
                    errors,
                    &leads,
                    f64::from(cs.get_v_ego()),
                    side_gap_sec,
                )
            });"""

BLINK_SRC_TBT_IN_OLD = """            front_clear,
            distance_limit: f64::from(tbt_distance),"""
BLINK_SRC_TBT_IN_NEW = """            front_clear,
            front_clear_left,
            left_enabled: patch_setting_int(settings, "PatchCanLeftAtcAutoLc", 1) != 0,
            distance_limit: f64::from(tbt_distance),"""

BLINK_SRC_DISP_OLD = """            tbt_enabled: tbt_enabled && auto_fresh,
            front_clear,
            observed_source: &observed_source,"""
BLINK_SRC_DISP_NEW = """            tbt_enabled: tbt_enabled && auto_fresh,
            tbt_side: self.tbt.side,
            front_clear,
            front_clear_left,
            observed_source: &observed_source,"""

BLINK_SRC_LANE_MATCH_OLD = """        let tbt_lane_request = hold
            .as_ref()
            .filter(|h| {
                kick && voice_hold.is_none()
                    && matches!(tbt_auto, Some(("lane", Side::Right)))
                    && h.source == "lane"
                    && h.direction == Side::Right
            })
            .map(|h| h.id.clone());"""
BLINK_SRC_LANE_MATCH_NEW = """        let tbt_lane_request = hold
            .as_ref()
            .filter(|h| {
                kick && voice_hold.is_none()
                    && matches!(tbt_auto.or(overtake_auto), Some(("lane", side)) if h.direction == side)
                    && h.source == "lane"
            })
            .map(|h| h.id.clone());"""

# --- 15. drivingd/src/indicator.rs + desire/src/types.rs + desire/src/helper.rs ---
DRV_IND_FN_OLD = """fn lane_permissions(journal: &Value, now: f64) -> (bool, u8) {
    let Some(stamp) = journal.get("time").and_then(Value::as_f64) else {
        return (false, 0);
    };
    if !stamp.is_finite() || !(0. ..0.2).contains(&(now - stamp)) {
        return (false, 0);
    }
    let direction = journal.get("direction").and_then(Value::as_i64);
    let mask = journal.get("mask").map_or(Some(0), Value::as_i64);
    let request = |key: &str| {
        journal
            .get(key)
            .and_then(Value::as_str)
            .is_some_and(|r| !r.is_empty() && r.len() <= 100)
    };
    let tbt = direction == Some(2) && matches!(mask, Some(2 | 3)) && request("tbt_lane_request");
    let bluetooth = match (direction, mask) {
        (Some(d @ (1 | 2)), Some(m @ 1..=3)) if m & d != 0 && request("bluetooth_lane_request") => {
            d as u8
        }
        _ => 0,
    };
    (tbt, bluetooth)
}"""

DRV_IND_FN_NEW = """fn lane_permissions(journal: &Value, now: f64) -> (u8, u8) {
    let Some(stamp) = journal.get("time").and_then(Value::as_f64) else {
        return (0, 0);
    };
    if !stamp.is_finite() || !(0. ..0.2).contains(&(now - stamp)) {
        return (0, 0);
    }
    let direction = journal.get("direction").and_then(Value::as_i64);
    let mask = journal.get("mask").map_or(Some(0), Value::as_i64);
    let request = |key: &str| {
        journal
            .get(key)
            .and_then(Value::as_str)
            .is_some_and(|r| !r.is_empty() && r.len() <= 100)
    };
    let tbt_side = match (direction, mask) {
        (Some(d @ (1 | 2)), Some(m @ 1..=3)) if m & d != 0 && request("tbt_lane_request") => d as u8,
        _ => 0,
    };
    let bluetooth = match (direction, mask) {
        (Some(d @ (1 | 2)), Some(m @ 1..=3)) if m & d != 0 && request("bluetooth_lane_request") => {
            d as u8
        }
        _ => 0,
    };
    (tbt_side, bluetooth)
}"""

DRV_IND_CALL_OLD = """    let (tbt_lane_request, bluetooth_lane) = if helper.kick_supported {
        lane_permissions(&read("boundary-indicator.json"), now)
    } else {
        (false, 0)
    };"""
DRV_IND_CALL_NEW = """    let (tbt_lane_side, bluetooth_lane) = if helper.kick_supported {
        lane_permissions(&read("boundary-indicator.json"), now)
    } else {
        (0, 0)
    };
    let tbt_lane_request = tbt_lane_side != 0;"""

DRV_IND_RET_OLD = """        tbt_lane_request,
        bluetooth_lane,"""
DRV_IND_RET_NEW = """        tbt_lane_request,
        tbt_lane_side,
        bluetooth_lane,"""

DESIRE_TYPES_OLD = """    pub tbt_lane_request: bool,
    /// carrot 40d6e529a `bluetooth_lane_direction`: the side (1/2) of a fresh,
    /// accepted remote tap whose own lamp may count as driver input, else 0.
    pub bluetooth_lane: u8,"""
DESIRE_TYPES_NEW = """    pub tbt_lane_request: bool,
    /// [IONIQ5N_RUST] TBT lane direction (1 left, 2 right, 0 fallback to right when tbt_lane_request=true).
    pub tbt_lane_side: u8,
    /// carrot 40d6e529a `bluetooth_lane_direction`: the side (1/2) of a fresh,
    /// accepted remote tap whose own lamp may count as driver input, else 0.
    pub bluetooth_lane: u8,"""

DESIRE_HELPER_FIELD_OLD = """    tbt_lane_signal: bool,"""
DESIRE_HELPER_FIELD_NEW = """    tbt_lane_signal: u8,"""

DESIRE_HELPER_INIT_OLD = """            tbt_lane_signal: false,"""
DESIRE_HELPER_INIT_NEW = """            tbt_lane_signal: 0,"""

DESIRE_HELPER_SET_OLD = """        self.tbt_lane_signal =
            kick && self.indicator_config.auto_blinker_mode2 && indicator.tbt_lane_request;"""
DESIRE_HELPER_SET_NEW = """        self.tbt_lane_signal = if kick && self.indicator_config.auto_blinker_mode2 {
            if matches!(indicator.tbt_lane_side, 1 | 2) {
                indicator.tbt_lane_side
            } else if indicator.tbt_lane_request {
                2
            } else {
                0
            }
        } else {
            0
        };"""

DESIRE_HELPER_REQ_OLD = """        let requested = if self.bluetooth_lane_signal != 0 {
            self.bluetooth_lane_signal
        } else if self.tbt_lane_signal {
            2
        } else {
            0
        };"""
DESIRE_HELPER_REQ_NEW = """        let requested = if self.bluetooth_lane_signal != 0 {
            self.bluetooth_lane_signal
        } else if self.tbt_lane_signal != 0 {
            self.tbt_lane_signal
        } else {
            0
        };"""

DESIRE_HELPER_INP_OLD = """            self.tbt_lane_input = self.tbt_lane_signal && self.bluetooth_lane_signal == 0;"""
DESIRE_HELPER_INP_NEW = """            self.tbt_lane_input = self.tbt_lane_signal != 0 && self.bluetooth_lane_signal == 0;"""

DH_TBT_LANE_CLAMP_OLD = """            if (self.tesla.enabled && self.tesla.app_direction != 0) || remote_low || pocket_request
            {
                new_type = Maneuver::LaneChange;
            }"""
DH_TBT_LANE_CLAMP_NEW = """            if (self.tesla.enabled && self.tesla.app_direction != 0)
                || remote_low
                || pocket_request
                || self.tbt_lane_input
            {
                new_type = Maneuver::LaneChange;
            }"""

# --- 16. ui-application (indicator_display.rs + mici Lane/Laneless path color & pill) ---
UI_IND_ORIGIN_OLD = """        "tbt" => "TBT 우측","""
UI_IND_ORIGIN_NEW = """        "tbt" => "TBT 차선","""

UI_IND_LINES_OLD = """        format!(
            "{} / 차량 램프 {lamp}",
            reason(&value.reason).unwrap_or_default()
        ),"""
UI_IND_LINES_NEW = """        format!(
            "{} / 차량 램프 {lamp}",
            if value.reason == "bsd" {
                if value.direction == "left" {
                    "좌측 BSD 감지"
                } else {
                    "우측 BSD 감지"
                }
            } else {
                reason(&value.reason).unwrap_or_default()
            }
        ),"""

MICI_MR_MOD_OLD = """    pub gradient: Gradient,
}
impl ModelRenderer {
    pub fn new(context: Context) -> Result<Self, Error> {
        Ok(Self {
            overlay: openpilot_ui_framework::overlay::PaintLayer::new(0),
            overlay_state: None,
            clock: Default::default(),
            widget: WidgetState::default(),
            common: Common::new(&context)?,
            context,
            filters: Filters::default(),
            radar_frame: -1,
            marking_codes: [-1; 4],
            marking_segments: std::array::from_fn(|_| Vec::new()),
            lead: None,
            lead_filter: None,
            radar_items: Vec::new(),
            gradient: Gradient::new((0., 1.), (0., 0.), Vec::new(), Vec::new()),
        })
    }"""

MICI_MR_MOD_NEW = """    pub gradient: Gradient,
    last_active_lane: bool,
}
impl ModelRenderer {
    pub fn new(context: Context) -> Result<Self, Error> {
        Ok(Self {
            overlay: openpilot_ui_framework::overlay::PaintLayer::new(0),
            overlay_state: None,
            clock: Default::default(),
            widget: WidgetState::default(),
            common: Common::new(&context)?,
            context,
            filters: Filters::default(),
            radar_frame: -1,
            marking_codes: [-1; 4],
            marking_segments: std::array::from_fn(|_| Vec::new()),
            lead: None,
            lead_filter: None,
            radar_items: Vec::new(),
            gradient: Gradient::new((0., 1.), (0., 0.), Vec::new(), Vec::new()),
            last_active_lane: false,
        })
    }"""

MICI_MR_PAINT_OLD = """        let state = self
            .overlay_state
            .as_ref()
            .map(|s| s.borrow().clone())
            .unwrap_or_default();"""
MICI_MR_PAINT_NEW = """        let mut state = self
            .overlay_state
            .as_ref()
            .map(|s| s.borrow().clone())
            .unwrap_or_default();
        let cur_lane = crate::state::messages::controls_state(&self.context.messages.borrow().state)
            .map(|c| c.get_active_lane_line())
            .unwrap_or(false);
        if cur_lane != self.last_active_lane {
            self.last_active_lane = cur_lane;
            state.key = None;
        }"""

MICI_MR_DRAW_OLD = """            let factor = (self.filters.throttle * 100.).round_ties_even() / 100.;
            let colors = colors::COAST
                .into_iter()
                .zip(colors::THROTTLE)
                .map(|(a, b)| colors::blend(a, b, factor))
                .collect::<Result<_, _>>()?;"""
MICI_MR_DRAW_NEW = """            let factor = (self.filters.throttle * 100.).round_ties_even() / 100.;
            let active_lane = input.controls.get_active_lane_line();
            let (coast_pal, throttle_pal) = if active_lane {
                // [IONIQ5N_RUST] Vivid Cyan-Blue driving path in active Lane Mode
                (
                    [
                        color(185, 228, 255, 102),
                        color(185, 228, 255, 89),
                        color(185, 228, 255, 0),
                    ],
                    [
                        color(0, 175, 255, 118),
                        color(38, 218, 255, 96),
                        color(38, 218, 255, 0),
                    ],
                )
            } else {
                (colors::COAST, colors::THROTTLE)
            };
            let colors = coast_pal
                .into_iter()
                .zip(throttle_pal)
                .map(|(a, b)| colors::blend(a, b, factor))
                .collect::<Result<_, _>>()?;"""

MICI_HUD_KEY_OLD = """type OverlayKey = (
    Option<crate::overlay_state::Key>,
    Option<TrafficInfo>,
    bool,
    bool,
    Option<openpilot_mapsd::noo::State>,
);"""
MICI_HUD_KEY_NEW = """type OverlayKey = (
    Option<crate::overlay_state::Key>,
    Option<TrafficInfo>,
    bool,
    bool,
    bool,
    bool,
    i16,
    i16,
    i32,
    i32,
    Option<openpilot_mapsd::noo::State>,
);"""

MICI_HUD_KEY_VAL_OLD = """        let key = (
            state.key.clone(),
            self.traffic.clone(),
            self.top_icons,
            self.critical,
            self.noo.state,
        );"""
MICI_HUD_KEY_VAL_NEW = """        let active_lane = messages::controls_state(&self.context.messages.borrow().state)
            .map(|c| c.get_active_lane_line())
            .unwrap_or(false);
        let key = (
            state.key.clone(),
            self.traffic.clone(),
            self.top_icons,
            self.critical,
            active_lane,
            self.clean_hud,
            if self.clean_hud { self.left_lane_line } else { -1 },
            if self.clean_hud { self.right_lane_line } else { -1 },
            if self.clean_hud { self.speed.round() as i32 } else { -1 },
            if self.clean_hud { self.curve_speed.round() as i32 } else { -1 },
            self.noo.state,
        );"""

MICI_HUD_PILL_OLD = """        if !mode.is_empty() {
            let measured = text_layout::measure(draw, Font::SemiBold, &mode, 25.0, 0.0);
            common::styled(
                draw,
                &mode,
                [
                    x + 5.0,
                    (y + height * 0.05 - f64::from(measured.y) * 0.5 - 15.0).trunc(),
                ],
                25.0,
                tint,
                Anchor::LeftTop,
            )?;
        }"""
MICI_HUD_PILL_NEW = """        let mut mode_right = x + 5.0;
        if !mode.is_empty() {
            let measured = text_layout::measure(draw, Font::SemiBold, &mode, 25.0, 0.0);
            common::styled(
                draw,
                &mode,
                [
                    x + 5.0,
                    (y + height * 0.05 - f64::from(measured.y) * 0.5 - 15.0).trunc(),
                ],
                25.0,
                tint,
                Anchor::LeftTop,
            )?;
            mode_right = x + 5.0 + f64::from(measured.x) + 10.0;
        }
        // [IONIQ5N_RUST] Compact Lane vs Laneless mode pill above bottom-left speed panel.
        let active_lane = messages::controls_state(&self.context.messages.borrow().state)
            .map(|c| c.get_active_lane_line())
            .unwrap_or(false);
        let (pill_text, pill_bg, pill_fg) = if !self.engaged {
            ("레인리스", color(30, 35, 42, 160), color(175, 185, 195, 220))
        } else if active_lane {
            ("레인모드", color(0, 95, 165, 210), color(150, 235, 255, 255))
        } else {
            ("레인리스", color(15, 105, 50, 200), color(145, 255, 165, 255))
        };
        let pill_size = text_layout::measure(draw, Font::SemiBold, pill_text, 18.0, 0.0);
        let pill_rect = Rect {
            x: math::float(mode_right.trunc()),
            y: math::float((y - 24.0).trunc()),
            width: math::float((f64::from(pill_size.x) + 12.0).trunc()),
            height: 22.0,
        };
        draw.rounded_segments(pill_rect, 0.35, 6, pill_bg, false)?;
        paint::text(
            draw,
            Point {
                x: pill_rect.x + 6.0,
                y: pill_rect.y + 2.0,
            },
            paint::Text {
                value: pill_text,
                font: Font::SemiBold,
                size: 18.0,
                color: pill_fg,
                spacing: 0.0,
            },
        )?;"""

BLINK_TBT_TEST_CAR_OLD = """        tbt: TbtCar {
            rear_inputs_available: true,
            right_rear_blocked: false,
            right_blindspot: false,
        },"""
BLINK_TBT_TEST_CAR_NEW = """        tbt: TbtCar {
            rear_inputs_available: true,
            right_rear_blocked: false,
            right_blindspot: false,
            left_rear_blocked: false,
            left_blindspot: false,
        },"""

BLINK_TBT_TEST_IN_OLD = """        busy: false,
        front_clear: true,
        distance_limit: TBT_DISTANCE_MAX_M,
    })"""
BLINK_TBT_TEST_IN_NEW = """        busy: false,
        front_clear: true,
        front_clear_left: true,
        left_enabled: true,
        distance_limit: TBT_DISTANCE_MAX_M,
    })"""

BLINK_TBT_TEST_EDGE_OLD = """#[test]
fn lane_required_not_just_road_edge() {
    let mut s = scene();
    s.model.lane_line_probs[3] = 0.1;"""
BLINK_TBT_TEST_EDGE_NEW = """#[test]
fn lane_required_not_just_road_edge() {
    let mut s = scene();
    s.model.lane_line_probs[3] = 0.1;
    // [IONIQ5N_RUST] Narrow road edge (<3.2m from inner lane) still rejects low-prob outer line
    s.model.road_edges[1] = vec![3.5; 9];"""

BLINK_TBT_TEST_NEW_OLD = """        s.nav.distance = 250.1;
        assert!(!candidate(
            &s.car,
            s.tbt,
            &s.model,
            &s.meta,
            &s.nav,
            TBT_DISTANCE_MAX_M
        ));
    }
}"""
BLINK_TBT_TEST_NEW_NEW = """        s.nav.distance = 250.1;
        assert!(!candidate(
            &s.car,
            s.tbt,
            &s.model,
            &s.meta,
            &s.nav,
            TBT_DISTANCE_MAX_M
        ));
    }
}

#[test]
fn ioniq5n_left_tbt_arms_symmetrically() {
    let mut s = scene();
    s.nav.turn_info = 1;
    s.car.left_lane_line = 10;
    s.meta.lane_change_available_left = true;
    s.meta.lane_width_left = 3.5;
    assert_eq!(arm(&mut TbtBlinker::default(), &s, 10.), Some(("lane", Side::Left)));
    s.tbt.left_rear_blocked = true;
    assert!(arm(&mut TbtBlinker::default(), &s, 10.).is_none());
    s.tbt.left_rear_blocked = false;
    s.tbt.left_blindspot = true;
    assert!(arm(&mut TbtBlinker::default(), &s, 10.).is_none());
}

#[test]
fn ioniq5n_wide_lane_relaxed_outer_prob_recovers() {
    let mut s = scene();
    s.model.lane_line_probs[3] = 0.1;
    // Wide Korean road: inner=1.8, road_edge=8.0 (edge_gap=6.2 >= 3.2m) + dashed marking 10
    assert!(candidate(
        &s.car,
        s.tbt,
        &s.model,
        &s.meta,
        &s.nav,
        TBT_DISTANCE_MAX_M
    ));
}"""

UI_IND_TEST_OLD = """        let mut bad = record;
        bad["reason"] = json!("idle");
        assert!(clean(&bad, 10.1).is_none());
    }
}"""
UI_IND_TEST_NEW = """        let mut bad = record;
        bad["reason"] = json!("idle");
        assert!(clean(&bad, 10.1).is_none());
    }

    #[test]
    fn ioniq5n_tbt_origin_and_directional_bsd() {
        let left = json!({"version": 1, "stamp": 10.0, "state": "prepare", "origin": "tbt",
            "direction": "left", "reason": "bsd", "lamp": "off"});
        let lv = clean(&left, 10.1).expect("left valid");
        assert_eq!(
            lines(&lv),
            (
                "좌 · TBT 차선 · 준비".into(),
                "좌측 BSD 감지 / 차량 램프 OFF".into()
            )
        );
        let right = json!({"version": 1, "stamp": 10.0, "state": "prepare", "origin": "tbt",
            "direction": "right", "reason": "bsd", "lamp": "off"});
        let rv = clean(&right, 10.1).expect("right valid");
        assert_eq!(
            lines(&rv),
            (
                "우 · TBT 차선 · 준비".into(),
                "우측 BSD 감지 / 차량 램프 OFF".into()
            )
        );
    }
}"""

BLINK_OBS_META_OLD = """    pub lane_change_available_right: bool,
    pub lane_width_right: f64,"""
BLINK_OBS_META_NEW = """    pub lane_change_available_left: bool,
    pub lane_width_left: f64,
    pub lane_change_available_right: bool,
    pub lane_width_right: f64,"""

BLINK_OBS_LS_OLD = """    pub fn ready(
        &mut self,
        now: f64,
        started: f64,
        meta: Option<&Meta>,
        record: &mut dyn FnMut(&Record) -> std::io::Result<()>,
    ) -> bool {
        if self.stamp != Some(started) {
            // Source-created low-speed TBT has no detector edge: persist once,
            // then wait for modeld to acknowledge lamp-feedback isolation.
            let mut mask = 2;
            if let Some(time) = self.journal.get("time").and_then(Value::as_f64) {
                if (0. ..20.).contains(&(now - time)) {
                    mask |= journal_mask(&self.journal).unwrap_or(0) & 3;
                }
            }
            let value = json!({"time": started, "direction": 2, "mask": mask});
            if record(&value).is_err() {
                return false;
            }
            self.journal = value;
            self.stamp = Some(started);
        }
        let ack = meta.map_or(0., |m| m.journal_mono_time);
        ack.is_finite() && ack >= started - 1e-8 && meta.is_some_and(|m| m.isolation_mask & 2 != 0)
    }"""
BLINK_OBS_LS_NEW = """    pub fn ready(
        &mut self,
        now: f64,
        started: f64,
        direction: Side,
        meta: Option<&Meta>,
        record: &mut dyn FnMut(&Record) -> std::io::Result<()>,
    ) -> bool {
        let dir_bit: i64 = if direction == Side::Left { 1 } else { 2 };
        if self.stamp != Some(started) {
            // Source-created low-speed TBT has no detector edge: persist once,
            // then wait for modeld to acknowledge lamp-feedback isolation.
            let mut mask = dir_bit;
            if let Some(time) = self.journal.get("time").and_then(Value::as_f64) {
                if (0. ..20.).contains(&(now - time)) {
                    mask |= journal_mask(&self.journal).unwrap_or(0) & 3;
                }
            }
            let value = json!({"time": started, "direction": dir_bit, "mask": mask});
            if record(&value).is_err() {
                return false;
            }
            self.journal = value;
            self.stamp = Some(started);
        }
        let ack = meta.map_or(0., |m| m.journal_mono_time);
        ack.is_finite()
            && ack >= started - 1e-8
            && meta.is_some_and(|m| m.isolation_mask & (dir_bit as u8) != 0)
    }"""

BLINK_SRC_LS_OLD = """            if kind != "tbt_display"
                || self
                    .low_speed
                    .ready(now, started, meta, &mut |v| record_ownership(now, v))
            {"""
BLINK_SRC_LS_NEW = """            if kind != "tbt_display"
                || self.low_speed.ready(
                    now,
                    started,
                    direction,
                    meta,
                    &mut |v| record_ownership(now, v),
                )
            {"""

MICI_HUD_IND_DRAW_OLD = """        self.overlay = overlay;
        result?;
        self.animate(draw)?;"""
MICI_HUD_IND_DRAW_NEW = """        self.overlay = overlay;
        result?;
        let (ind_x, ind_y, ind_w, ind_sz) = if self.clean_hud {
            let ui = self.context.ui.borrow();
            let ind_right = f64::from(self.state.rect.x)
                + f64::from(self.state.rect.width)
                - if ui.slow.share_data { 204.0 } else { 126.0 };
            if ui.slow.show_date_time == 1 {
                let ix = f64::from(self.state.rect.x) + 202.0;
                (ix, f64::from(self.state.rect.y) + 66.0, (ind_right - ix).max(144.0), 14.0)
            } else {
                let ix = f64::from(self.state.rect.x) + 96.0;
                (ix, f64::from(self.state.rect.y) + 66.0, (ind_right - ix).max(168.0), 15.0)
            }
        } else {
            (
                f64::from(self.state.rect.x) + 96.0,
                f64::from(self.state.rect.y) + 66.0,
                254.0,
                15.0,
            )
        };
        crate::indicator_display::draw(
            draw,
            (self.context.now_monotonic)(),
            ind_x,
            ind_y,
            ind_w,
            ind_sz,
        )?;
        self.animate(draw)?;"""

UICORE_IND_ORIGIN_OLD = """        "tbt" => "TBT 우측","""
UICORE_IND_ORIGIN_NEW = """        "tbt" => "TBT 차선","""

UICORE_IND_LINES_OLD = """            format!(
                "{} / 차량 램프 {lamp}",
                reason(&self.reason).unwrap_or_default()
            ),"""
UICORE_IND_LINES_NEW = """            format!(
                "{} / 차량 램프 {lamp}",
                if self.reason == "bsd" {
                    if self.direction == "left" {
                        "좌측 BSD 감지"
                    } else {
                        "우측 BSD 감지"
                    }
                } else {
                    reason(&self.reason).unwrap_or_default()
                }
            ),"""

# --- Unit tests covering all 6 Major cases ---
NAV_MOD_MAJOR_TESTS_OLD = """        assert_eq!(navigation.route_path, None);
        assert_eq!(navigation.segment_timestamp, 0);
    }
}"""
NAV_MOD_MAJOR_TESTS_NEW = """        assert_eq!(navigation.route_path, None);
        assert_eq!(navigation.segment_timestamp, 0);
    }

    #[test]
    fn ioniq5n_major3_4dc_ramp_promoted_and_major4_batch_and_fow_clear_and_roundabout() {
        let mut nav = Navigation::with(false, false, 3., 2, false);
        // Active route on path 8 with highway FOW=2 via 0x4B9 (path=8 at bits 13..18, route=1 at bits 22..23)
        let mut seg = Values::new();
        let raw_seg: u64 = (8u64 << 13) | (1u64 << 22) | (23u64 << 27) | ((2u64 | (3u64 << 4)) << 32); // path=8, calc=1, 110kph, fow=2, lanes=3
        for idx in 0..8 {
            seg.insert(
                std::sync::Arc::from(format!("BYTE_{}", idx + 1)),
                ((raw_seg >> (idx * 8)) & 0xFF) as f64,
            );
        }
        seg.insert("SEGMENT_PATH_INDEX".into(), 8.);
        seg.insert("SEGMENT_ROUTE_STATE".into(), 1.);
        let mut pos = Values::new();
        pos.insert("POS_OFFSET".into(), 100.);
        pos.insert("POS_RANGE_AVG_SPEED".into(), 90.);
        let mut hda = Values::new();
        hda.insert("LinkClass".into(), 1.);
        hda.insert("FRW_Info".into(), 0.);
        // Paired same-timestamp 0x4BF burst: MPP stub (spf=0, btype=0x05, ang=0, fow=3) + sub-exit (spf=1, btype=0x49, ang=-15)
        let mut mpp = Values::new();
        mpp.insert("STUB_OFFSET".into(), 300.);
        mpp.insert("STUB_PATH_INDEX".into(), 8.);
        mpp.insert("STUB_SUB_PATH_FLAGS".into(), 0.);
        mpp.insert("STUB_BRANCH_TYPE".into(), 0x05 as f64);
        mpp.insert("STUB_ROAD_ATTR".into(), 0x08 as f64);
        mpp.insert("STUB_TURN_ANGLE".into(), 0.);
        mpp.insert("STUB_LANE_FOW".into(), (3 | (2 << 4)) as f64);
        let mut sub = Values::new();
        sub.insert("STUB_OFFSET".into(), 300.);
        sub.insert("STUB_PATH_INDEX".into(), 8.);
        sub.insert("STUB_SUB_PATH_FLAGS".into(), 1.);
        sub.insert("STUB_BRANCH_TYPE".into(), 0x49 as f64);
        sub.insert("STUB_TURN_ANGLE".into(), -15.);
        sub.insert("STUB_LANE_FOW".into(), 2.);
        let batch = vec![(1_000_000_000u64, mpp), (1_000_000_000u64, sub)];
        // 0x4DC ramp curvature on path 9 at offset 350 m, radius -> slow curve speed
        let mut ramp4dc = Values::new();
        ramp4dc.insert("CURVE_OFFSET".into(), 350.);
        ramp4dc.insert("CURVE_PATH_INDEX".into(), 9.);
        ramp4dc.insert("CURVE_VALUE".into(), 40.);
        ramp4dc.insert("CURVE_SECOND_OFFSET".into(), 8191.);
        ramp4dc.insert("CURVE_SECOND_VALUE".into(), 0.);
        let mut inp = input(None, 1_000_000_000, 0);
        inp.segment = Some(&seg);
        inp.segment_timestamp = 1_000_000_000;
        inp.position = Some(&pos);
        inp.position_timestamp = 1_000_000_000;
        inp.hda = Some(&hda);
        inp.hda_timestamp = 1_000_000_000;
        inp.stub_batch = &batch;
        inp.ramp_4dc = Some(&ramp4dc);
        inp.ramp_4dc_timestamp = 1_000_000_000;
        inp.ramp_4dc_size = 8;
        inp.blinkers = [false, false]; // Blinker OFF after exit LC completes!
        nav.update_route(&inp).expect("route");
        let mut out = Output::default();
        nav.update_events(&inp, &mut out, false).expect("events");
        // MAJOR-4: paired same-timestamp burst produced right highway NOO fork (4)
        assert_eq!(out.curve.turn_info, 4, "paired 0x4BF burst must classify NOO right fork");
        // MAJOR-3: 0x4DC ramp curvature promoted via noo_exit_armed even with blinkers OFF
        assert!(out.curve.speed < 250.0, "0x4DC ramp curve must be promoted when NOO exit armed");
        // MAJOR-4: clear() must wipe fow_horizon & current_fow
        nav.curve.clear();
        assert_eq!(nav.curve.current_fow, 0);
        assert!(nav.curve.fow_horizon.is_empty());
        // MINOR-2: roundabout FOW==4 must NOT produce a city turn
        let mut rb = Values::new();
        rb.insert("STUB_OFFSET".into(), 100.);
        rb.insert("STUB_PATH_INDEX".into(), 8.);
        rb.insert("STUB_SUB_PATH_FLAGS".into(), 0.);
        rb.insert("STUB_BRANCH_TYPE".into(), 0x05 as f64);
        rb.insert("STUB_ROAD_ATTR".into(), 0x08 as f64);
        rb.insert("STUB_TURN_ANGLE".into(), 75.);
        rb.insert("STUB_LANE_FOW".into(), 4.);
        nav.curve.route_active = true;
        nav.curve.route_state = 1;
        nav.curve.path_index = Some(8);
        nav.curve.consume_stub_with_turns(&rb, 2_000_000_000, 0, 0.0, 5, true, false);
        assert!(nav.curve.turns.is_empty(), "roundabout FOW==4 must not emit city turn");
    }
}"""

CM_TURN_MAJOR2_TEST_OLD = """        assert!(LaneGuide::from_tmap(true, 4, 2, 150, &[0, 0, 0, 0]).is_none());
    }
}"""
CM_TURN_MAJOR2_TEST_NEW = """        assert!(LaneGuide::from_tmap(true, 4, 2, 150, &[0, 0, 0, 0]).is_none());
    }

    #[test]
    fn ioniq5n_major2_early_turn_pocket_hysteresis_and_outer_guard() {
        let settings: crate::serv::settings::Settings = serde_json::from_value(serde_json::json!({"bump_speed":0.,"bump_time":0.,"bump_end_distance":0.,"control_end":0.,"rear_hold_distance":0.,"control_mode":0,"vehicle_can_control":0,"school_control":false,"camera_control_mode":0,"safety_factor":0.,"deceleration":0.8,"countdown_mode":0,"turn_speed_mode":0,"map_turn_factor":0.,"auto_turn_speed":20.,"auto_turn_map_change":0,"auto_turn_control":2,"auto_turn_end":4.,"curve_lower_limit":30.,"is_metric":true,"road_limit_offset":0.,"curve_factor":1.,"language":"ko"})).unwrap();
        let mut serv = crate::serv::CarrotServ::new(settings);
        serv.nav.next_road_width = 12; // base turn_start = 60 m
        let mut car = crate::serv::CarState::default();
        car.v_ego = 60. / 3.6;
        car.right_lane_line = 11; // solid white
        // 1. Middle-lane solid white with adj_lane_right=true must NOT latch early
        car.adj_lane_right = true;
        serv.speed.tick_now = 10.0;
        let r = serv.auto_turn((2, 95.), Some(&car), true);
        assert!(!serv.early_turn_latched);
        assert_eq!(r.kind, "atc right");
        // 2. Outer lane (adj_lane_right=false) at 95 m latches early
        car.adj_lane_right = false;
        serv.speed.tick_now = 10.05;
        let r = serv.auto_turn((2, 95.), Some(&car), true);
        assert!(serv.early_turn_latched);
        assert_eq!(r.kind, "turn right");
        // 3. Braking from 60 -> 25 km/h at 93 m holds 115 m hysteresis without dropping back to atc right
        car.v_ego = 25. / 3.6;
        serv.speed.tick_now = 10.10;
        let r = serv.auto_turn((2, 93.), Some(&car), true);
        assert!(serv.early_turn_latched);
        assert_eq!(r.kind, "turn right");
        // 4. Dedicated dashed pocket opens at 58 m: after >= 0.30 s unlatches and STAYS atc right on next tick too
        car.right_lane_line = 10;
        serv.speed.tick_now = 11.00;
        let _ = serv.auto_turn((2, 58.), Some(&car), true);
        assert!(serv.early_turn_latched, "debounce < 0.30 s");
        serv.speed.tick_now = 11.35;
        let r1 = serv.auto_turn((2, 56.), Some(&car), true);
        assert!(!serv.early_turn_latched);
        assert_eq!(r1.kind, "atc right");
        serv.speed.tick_now = 11.40;
        let r2 = serv.auto_turn((2, 55.), Some(&car), true);
        assert_eq!(r2.kind, "atc right", "must not revert to turn right on next tick");
        // 5. Inside <= 50 m wide-intersection dashed guide must NOT unlatch or reverse turn
        car.right_lane_line = 11;
        car.v_ego = 60. / 3.6;
        serv.speed.tick_now = 20.0;
        let _ = serv.auto_turn((2, 90.), Some(&car), true);
        assert!(serv.early_turn_latched);
        car.right_lane_line = 10;
        serv.speed.tick_now = 21.0;
        let _ = serv.auto_turn((2, 46.), Some(&car), true);
        serv.speed.tick_now = 21.5;
        let r3 = serv.auto_turn((2, 45.), Some(&car), true);
        assert!(serv.early_turn_latched);
        assert_eq!(r3.kind, "turn right");
    }
}"""

DH_MAJOR5_TEST_OLD = """        pulse.update(2, &state(2, false), 0.);
        assert!(!pulse.gap(), "a new turn starts its own interval");
    }
}"""
DH_MAJOR5_TEST_NEW = """        pulse.update(2, &state(2, false), 0.);
        assert!(!pulse.gap(), "a new turn starts its own interval");
    }

    #[test]
    fn ioniq5n_major5_tbt_lane_input_clamps_to_lane_change() {
        use crate::helper::DesireHelper;
        use crate::types::{Config, IndicatorConfig, Input, Maneuver};
        let mut helper = DesireHelper::new(true, Some((10.0, 2, Some(2)))).with_kick(true);
        let mut cfg = Config::default();
        cfg.need_torque = 0;
        let mut frame = Input {
            lateral_active: true,
            ..Input::default()
        };
        frame.car.v_ego = 35. / 3.6;
        frame.car.a_ego = -2.0;
        frame.car.drive = true;
        frame.car.driving_gear = true;
        frame.car.can_valid = true;
        frame.car.right_blinker = true;
        frame.car.turn_signal_driver_valid = true;
        frame.car.turn_signal_driver_direction = 0;
        frame.navigation.atc_type = "turn right".into();
        frame.navigation.x_dist_to_turn = 45.;
        let line = |y: f64| vec![y; 33];
        frame.model.lane_lines = [line(-5.25), line(-1.75), line(1.75), line(5.25)];
        frame.model.lane_line_probs = [0.9; 4];
        frame.model.road_edges = [line(-8.75), line(8.75)];
        frame.model.orientation_rate_z = vec![0.; 33];
        frame.indicator.now = 10.05;
        frame.indicator.valid = true;
        frame.indicator.config = Some(IndicatorConfig {
            kick: true,
            auto_blinker_mode2: true,
            ..IndicatorConfig::default()
        });
        frame.indicator.tbt_lane_request = true;
        frame.indicator.tbt_lane_side = 2;
        for i in 0..5 {
            frame.indicator.now = 10.05 + f64::from(i) * 0.05;
            helper.update(&frame, || cfg.clone(), |_| None).expect("valid");
        }
        assert!(helper.tbt_lane_input, "tbt_lane_input must be active");
        assert_ne!(
            helper.maneuver_type,
            Maneuver::Turn,
            "tbt_lane_input must never classify as manual Turn"
        );
        assert_ne!(
            helper.desire, 2,
            "tbt_lane_input must never bypass turn_near into TurnRight"
        );
    }

    #[test]
    fn ioniq5n_v12_low_speed_manual_turn_latch_and_toggle() {
        use crate::helper::DesireHelper;
        use crate::types::{Config, Input, Maneuver};
        let mut helper = DesireHelper::new(true, None);
        let mut cfg = Config::default();
        cfg.need_torque = 0;
        cfg.low_speed_manual_turn = true;
        let mut frame = Input {
            lateral_active: true,
            ..Input::default()
        };
        frame.car.v_ego = 18. / 3.6;
        frame.car.drive = true;
        frame.car.driving_gear = true;
        frame.car.can_valid = true;
        frame.car.right_blinker = true;
        frame.car.steering_angle_deg = -65.0;
        let line = |y: f64| vec![y; 33];
        frame.model.lane_lines = [line(-5.25), line(-1.75), line(1.75), line(5.25)];
        frame.model.lane_line_probs = [0.9; 4];
        frame.model.road_edges = [line(-8.75), line(8.75)];
        frame.model.orientation_rate_z = vec![0.; 33];
        helper.update(&frame, || cfg.clone(), |_| None).expect("valid");
        assert_eq!(helper.maneuver_type, Maneuver::Turn);
        assert_eq!(helper.desire, 2, "must latch TurnRight below 30 kph at -65 deg");
        // Next frame even if wheel unwinds slightly to -35 deg, session latch holds Turn
        frame.car.steering_angle_deg = -35.0;
        helper.update(&frame, || cfg.clone(), |_| None).expect("valid");
        assert_eq!(helper.maneuver_type, Maneuver::Turn);
        // Disable via toggle -> latch clears
        cfg.low_speed_manual_turn = false;
        helper.config = cfg.clone();
        helper.update(&frame, || cfg.clone(), |_| None).expect("valid");
        assert_eq!(helper.manual_turn_promo_dir, 0);
    }
}"""

BLINK_MAJOR6_TEST_OLD = """    // Wide Korean road: inner=1.8, road_edge=8.0 (edge_gap=6.2 >= 3.2m) + dashed marking 10
    assert!(candidate(
        &s.car,
        s.tbt,
        &s.model,
        &s.meta,
        &s.nav,
        TBT_DISTANCE_MAX_M
    ));
}"""
BLINK_MAJOR6_TEST_NEW = """    // Wide Korean road: inner=1.8, road_edge=8.0 (edge_gap=6.2 >= 3.2m) + dashed marking 10
    assert!(candidate(
        &s.car,
        s.tbt,
        &s.model,
        &s.meta,
        &s.nav,
        TBT_DISTANCE_MAX_M
    ));
}

#[test]
fn ioniq5n_major6_low_speed_ownership_isolates_left_bit() {
    let mut ls = super::observed::LowSpeedOwnership::default();
    let mut written = Vec::new();
    let mut meta = Meta::default();
    meta.journal_mono_time = 20.0;
    meta.isolation_mask = 2; // only right bit acked — must NOT satisfy Side::Left!
    assert!(!ls.ready(20.1, 20.0, Side::Left, Some(&meta), &mut |v| {
        written.push(v.clone());
        Ok(())
    }));
    assert_eq!(written.len(), 1);
    assert_eq!(written[0]["direction"], 1);
    assert_eq!(written[0]["mask"], 1);
    meta.isolation_mask = 1; // left bit acked -> ready!
    assert!(ls.ready(20.15, 20.0, Side::Left, Some(&meta), &mut |_| Ok(())));
}"""

BLINK_SNAP_META_OLD = """        lane_change_available_right: meta.get_lane_change_available_right(),
        lane_width_right: meta.get_lane_width_right().into(),"""
BLINK_SNAP_META_NEW = """        lane_change_available_left: meta.get_lane_change_available_left(),
        lane_width_left: meta.get_lane_width_left().into(),
        lane_change_available_right: meta.get_lane_change_available_right(),
        lane_width_right: meta.get_lane_width_right().into(),"""

# --- 17. openpilot/common/params_keys.h (all 21 personal settings) ---
PARAMS_KEYS_OLD = '    {"VehicleNaviJunctionAssist", {PERSISTENT, BOOL, "0"}},'
PARAMS_KEYS_NEW = """    {"VehicleNaviJunctionAssist", {PERSISTENT, BOOL, "0"}},
    {"PatchCanAtcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanLeftAtcAutoLc", {PERSISTENT, BOOL, "1"}},
    {"PatchCanArterialForkAngle", {PERSISTENT, INT, "28"}},
    {"PatchCanLowSpeedManualTurn", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHighwayNooEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHwExitLcDist", {PERSISTENT, INT, "2000"}},
    {"PatchCanRamp4dcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanNooForkMaxSpeed", {PERSISTENT, INT, "80"}},
    {"PatchCanNooArmDist", {PERSISTENT, INT, "600"}},
    {"PatchCanAutoOvertakeEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanAutoOvertakeReturn", {PERSISTENT, BOOL, "1"}},
    {"PatchCanOvertakeMinSpeed", {PERSISTENT, INT, "70"}},
    {"PatchCanOvertakeSpeedDiff", {PERSISTENT, INT, "15"}},
    {"PatchCanOvertakeBlockDist", {PERSISTENT, INT, "2000"}},
    {"PatchCanSideSafeGapSec", {PERSISTENT, INT, "9"}},
    {"PatchCanNonHighwayCurve", {PERSISTENT, BOOL, "0"}},
    {"PatchCanDistOffsetM", {PERSISTENT, INT, "0"}},
    {"SteerRatioHighSpeedRate", {PERSISTENT, INT, "100"}},
    {"PatchCanClusterDashedLine", {PERSISTENT, BOOL, "1"}},
    {"PatchCanClusterRadarObjects", {PERSISTENT, INT, "1"}},
    {"PatchCanCleanMiciHud", {PERSISTENT, BOOL, "1"}},"""

# --- 18. openpilot/selfdrive/carrot_settings.json (dedicated "패치(실험)" tab for ALL 21 personal controls) ---
PATCH_MENU_CATEGORY = {
    "id": "PATCH_EXP",
    "ko": "패치(실험)",
    "en": "Patch (Exp)",
    "zh": "补丁(实验)",
    "groups": [
        {
            "id": "PATCH_CAN_ATC",
            "ko": "순정 CAN 보강",
            "en": "Stock CAN Extension",
            "zh": "原车CAN增强",
            "groups": [
                {
                    "id": "PATCH_CAN_ATC_CORE",
                    "ko": "좌측 자동 차선변경·국도 분기·저속 수동 턴",
                    "en": "Left Auto-LC, Arterial Fork & Low-Speed Turn",
                    "zh": "左侧自动变道、国道分流与低速手动转向",
                    "params": [
                        "PatchCanAtcEnable",
                        "PatchCanLeftAtcAutoLc",
                        "PatchCanArterialForkAngle",
                        "PatchCanLowSpeedManualTurn",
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
            "ko": "커브·조향·화면 튜닝",
            "en": "Curve, Steering & HUD Tuning",
            "zh": "弯道、转向与屏显调校",
            "groups": [
                {
                    "id": "PATCH_CAN_CURVE_CORE",
                    "ko": "안전거리·고속 SR·클러스터 차선·콤마 화면 정돈",
                    "en": "Safe Gap, High-Speed SR, Cluster & Clean HUD",
                    "zh": "安全间距、高速SR、仪表车道线与屏显整理",
                    "params": [
                        "PatchCanSideSafeGapSec",
                        "PatchCanNonHighwayCurve",
                        "PatchCanDistOffsetM",
                        "SteerRatioHighSpeedRate",
                        "PatchCanClusterDashedLine",
                        "PatchCanClusterRadarObjects",
                        "PatchCanCleanMiciHud",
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
        "title": "순정 CAN NOO·분기 보강 브리지",
        "descr": "아이오닉 5 N 순정 CAN ADASIS v2(0x4BF/0x4B9/0x4DC) 기반 시내 좌·우회전, 고속도로 IC/JC 분기(2km 차선변경), 국도 완만 분기, 세그먼트 제한속도를 활성화합니다. 외부 내비 연결 시 외부 내비가 자동 우선합니다.",
        "etitle": "Stock CAN NOO & Fork Extension",
        "edescr": "Enables Ioniq 5 N pure-CAN ADASIS v2 city turns, highway IC/JC exits, arterial forks, and segment speed limit when external nav is idle.",
        "ctitle": "原车CAN NOO与分流增强",
        "cdescr": "启用Ioniq 5 N原车CAN市区转向、高速IC/JC分流、国道分流与路段限速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanLeftAtcAutoLc",
        "title": "좌회전·좌측 분기 자동 차선변경 및 깜박이",
        "descr": "켜면 좌회전(xTurnInfo=1) 및 좌측 분기(xTurnInfo=3)에서도 우측과 동일한 5중 안전게이트(백색 점선 + 좌측 BSD + 좌후방 레이더 + 속도연동 좌전방 레이더 + 깜박이 예고) 통과 시 자동 차선변경을 수행합니다.",
        "etitle": "Left Turn / Fork Auto Lane Change & Blinker",
        "edescr": "Enables symmetric 5-layer safety-gated auto lane change and SPAS blinker for left turns and left forks.",
        "ctitle": "左转/左侧分流自动变道与转向灯",
        "cdescr": "开启后左转与左侧分流同样启用5重安全门禁自动变道与SPAS转向灯。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanArterialForkAngle",
        "title": "국도·간선 분기 판정 최소 각도(28°)",
        "descr": "국도·간선도로(LinkClass=5)에서 Y자 갈림길을 분기(fork left/right)로 인식할 최소 각도입니다.",
        "etitle": "Arterial Fork Min Angle (deg)",
        "edescr": "Minimum absolute angle on arterial roads (LinkClass=5) to trigger fork left/right.",
        "ctitle": "国道分流判定最小角度(°)",
        "cdescr": "国道/干线道路(LinkClass=5)判定Y型分流的最小角度。",
        "min": 15, "max": 45, "default": 28, "unit": 1,
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanLowSpeedManualTurn",
        "title": "저속 수동 깜박이 급회전 자동 승격 (<30km/h)",
        "descr": "30km/h 미만 저속에서 운전자가 직접 깜박이를 켜고 핸들을 50° 이상 꺾으면 차선변경 대신 교차로 회전(turnLeft/turnRight)으로 세션 유지해 회전 중 풀림을 방지합니다.",
        "etitle": "Low-Speed Manual Sharp Turn Latch (<30 km/h)",
        "edescr": "Promotes driver-blinker turns below 30 km/h with >=50 deg steering angle to latched Turn desire so sharp manual turns hold smoothly.",
        "ctitle": "低速手动打灯急转自动保持(<30km/h)",
        "cdescr": "30km/h以下手动打转向灯且方向盘转角>=50°时保持转向意图，防止弯中回正。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHighwayNooEnable",
        "title": "고속도로 IC/JC 자동 분기 (NOO)",
        "descr": "고속도로 본선(LinkClass=1) 주행 중 주경로가 JC/IC 램프(FOW=3,5,7)로 진입할 때만 분기(fork left/right)를 발동합니다. 직진 통과 IC는 자동 무시합니다.",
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
        "descr": "고속도로 본선(LinkClass=1)에서 IC/JC 분기까지 이 거리 이내로 진입하면 진출 방향 차로로 미리 이동합니다. 감속은 선제 감속 거리 이내에서만 시작됩니다.",
        "etitle": "Highway Early Exit Lane-Change Distance (m)",
        "edescr": "Starts moving toward the exit lane on highways within this distance while keeping fork deceleration within arm distance.",
        "ctitle": "高速分流提前变道距离(m)",
        "cdescr": "距离高速分流出口此距离内提前向出口车道变道。",
        "min": 500, "max": 2000, "default": 2000, "unit": 100, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanRamp4dcEnable",
        "title": "아이오닉 5 N 전용 램프 곡률(0x4DC) 사용",
        "descr": "아이오닉 5 N 전용 고속도로 램프 곡률(0x4DC, path_index=9)을 활성화하여 급커브 IC/JC 진입 시 선제 감속합니다.",
        "etitle": "Ioniq 5 N Dedicated Ramp Curvature (0x4DC)",
        "edescr": "Enables the Ioniq 5 N 0x4DC (path=9) highway ramp curvature parser for pre-emptive IC/JC slowdown.",
        "ctitle": "启用Ioniq 5 N专用匝道曲率(0x4DC)",
        "cdescr": "启用0x4DC(path=9)匝道曲率解析，实现高速急弯匝道提前减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanNooForkMaxSpeed",
        "title": "고속도로 분기 진입 목표 상한속도(80km/h)",
        "descr": "고속도로 IC/JC 분기 선제 감속 거리 이내 진입 시 ATC 목표속도에 적용하는 상한 속도입니다. HUD 제한속도는 변경하지 않습니다.",
        "etitle": "Highway Fork Entry Max Speed (km/h)",
        "edescr": "Upper ATC target speed cap within arm distance of a highway IC/JC fork without altering HUD speed limit.",
        "ctitle": "高速分流目标上限速度(km/h)",
        "cdescr": "高速IC/JC分流预备距离内的ATC目标速度上限，不修改HUD限速。",
        "min": 40, "max": 100, "default": 80, "unit": 5, "display_unit": "speedKph",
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
        "descr": "고속도로 본선(LinkClass=1)에서 앞차가 설정 속도보다 느릴 때 좌측 백색 점선 + 좌BSD + 좌후방 레이더 + 좌전방 속도비례 여유 + SPAS 좌측 깜박이 1.5초 예고를 모두 통과해야 안전 추월합니다. 분기 금지 거리 이내에서는 자동 차단됩니다.",
        "etitle": "Highway Safe Auto Overtake (5-Gate)",
        "edescr": "Automatically overtakes slow lead vehicles on highways after passing 5 safety gates and 1.5s SPAS pre-signal. Vetoed within fork block distance.",
        "ctitle": "高速安全自动超车(5重门禁)",
        "cdescr": "高速主线遇慢车时通过5重安全门禁并提前1.5秒开启左转向灯安全超车；分流前禁超距离内自动禁用。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAutoOvertakeReturn",
        "title": "추월 완료 후 우측 차로 안전 자동 복귀",
        "descr": "자동 추월 완료 후 최소 6초 경과 뒤, 우측 백색 점선 + 우BSD + 우후방 + 우전방 속도비례 여유 + 우측 깜박이 1.5초 예고를 통과하면 원래 차로로 복귀합니다.",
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
        "descr": "현재 차량 속도가 이 값 이상일 때만 고속도로 자동 추월을 허용합니다.",
        "etitle": "Auto Overtake Min Speed (km/h)",
        "edescr": "Minimum ego speed required to allow highway auto overtake.",
        "ctitle": "自动超车最低车速(km/h)",
        "cdescr": "高于此车速才允许高速自动超车。",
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
        "descr": "고속도로 IC/JC 분기 또는 회전까지 남은 거리가 이 값 이하이면 자동 추월을 즉시 금지하고 진출 차로 이동을 우선합니다.",
        "etitle": "Auto Overtake Veto Distance Before Fork (m)",
        "edescr": "Hard-blocks automatic overtake whenever an upcoming highway fork/turn is within this distance.",
        "ctitle": "分流前自动超车禁用距离(m)",
        "cdescr": "距离高速分流/转向小于此距离时强制禁止自动超车。",
        "min": 500, "max": 2500, "default": 2000, "unit": 100, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanSideSafeGapSec",
        "title": "자동 차선변경 측전방 안전 시간간격(0.9s)",
        "descr": "ATC/NOO/자동추월 차선변경 시 옆 차로 전방 차량과 확보해야 하는 최소 안전거리 계수(x0.1초, 최소 12m)입니다. 기본 9(0.9초) 기준 60km/h에서 15m, 100km/h에서 25m 미만 차량이 있으면 차단합니다.",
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
        "descr": "기본 OFF(0)는 고속도로·IC(LinkClass 1,2)에서만 순정 커브 감속을 작동합니다. 켜면(1) 국도·간선(LinkClass=5)의 55km/h 이하 급커브에서만 제한적으로 동작합니다.",
        "etitle": "Allow Stock Curve Control on Arterial Sharp Curves (LC5)",
        "edescr": "Default OFF matches highway/IC only; when enabled, limits LinkClass=5 curves to <=55 km/h to avoid arterial phantom braking.",
        "ctitle": "允许国道急弯(LC5<=55km/h)原车减速",
        "cdescr": "默认关闭(仅高速/匝道)；开启后仅对国道55km/h以下急弯生效。",
        "min": 0, "max": 1, "default": 0, "unit": 1, "control": "toggle",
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
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "SteerRatioHighSpeedRate",
        "title": "고속 SR 배율(100%)",
        "descr": "40km/h 이상부터 150km/h까지 선형적으로 SteerRatio 배율을 적용합니다. (100: 변화 없음, 예: 108 → 100km/h 약 1.04배, 150km/h 1.08배로 고속 직진 안정화)",
        "etitle": "High-Speed SR Ratio (100%)",
        "edescr": "Linearly applies SR multiplier from 40 km/h to 150 km/h (100: no change, >100 calms high-speed steering).",
        "ctitle": "高速 SR 倍率(100%)",
        "cdescr": "从40km/h到150km/h线性应用SR倍率（100: 无变化，>100提升高速直行稳定性）。",
        "min": 50, "max": 150, "default": 100, "unit": 1, "display_unit": "percent",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanClusterDashedLine",
        "title": "클러스터·HUD 차선 종류(점선·실선) 구분 표시",
        "descr": "아이오닉 5 N 순정 클러스터 및 HUD(CcncClusterDisplay=1)에 초록·백색 점선(10/8), 백색 실선(2), 황색선·후측방 경고 주황 실선(4)을 구분해 표시합니다.",
        "etitle": "Cluster & HUD Lane-Line Type Display",
        "edescr": "Shows green/white dashed (10/8), white solid (2), and yellow/BSD orange (4) lanes on Ioniq 5 N ccNC cluster & HUD.",
        "ctitle": "仪表与HUD车道线虚实区分显示",
        "cdescr": "在Ioniq 5 N原车仪表与HUD区分显示虚线(8/10)、白实线(2)与黄线/盲区橙线(4)。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanClusterRadarObjects",
        "title": "클러스터·HUD 레이더 주변차량 보강",
        "descr": "순정 클러스터·HUD(CCNC_0x162)의 빈 좌/우전방(LF/RF) 슬롯을 오픈파일럿 레이더로 보강합니다. 0: OFF(순정 그대로), 1: Auto(빈 슬롯 보강·권장), 2: ON(항상 안전 레이더 보강, 테스트 차량 미사용).",
        "etitle": "Cluster & HUD Radar Surround Objects",
        "edescr": "Enriches CCNC_0x162 empty LF/RF slots with openpilot radar side leads (0: OFF, 1: Auto safe fill, 2: ON safe fill).",
        "ctitle": "仪表与HUD雷达周边车辆补强",
        "cdescr": "用openpilot雷达侧向目标补强CCNC_0x162空槽位（0: OFF，1: Auto，2: ON安全补强）。",
        "min": 0, "max": 2, "default": 1, "unit": 1, "control": "select",
        "options": {
            "ko": ["OFF (순정 백업)", "Auto (빈 슬롯 레이더 보강)", "ON (안전 레이더 보강)"],
            "en": ["OFF (Stock backup)", "Auto (Radar fallback)", "ON (Safe radar fill)"],
            "zh": ["OFF (原车备份)", "Auto (空槽雷达补强)", "ON (安全雷达补强)"],
        },
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanCleanMiciHud",
        "title": "콤마 4 화면 물결 무늬 제거 및 숫자·차선 정돈",
        "descr": "콤마 4(mici) 주행 화면 하단 물결 무늬 배경(speed_bg)을 제거하고 주행/설정속도·커브/타깃·기어·간격·레인모드·L/R 차선 종류 배지를 겹침 없이 깔끔하게 정렬합니다.",
        "etitle": "Clean Comma 4 HUD & Lane-Type Badge",
        "edescr": "Removes the wavy speed_bg overlay on Comma 4, aligns speed/target pills without overlap, and adds a compact L/R lane-type pill.",
        "ctitle": "清理Comma 4波浪背景并对齐数字与车道标",
        "cdescr": "移除Comma 4底部波浪底图，梳理车速与限速标签排版，并显示左右车道线类型标。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
]

# --- 19. card: PatchCanClusterDashedLine & PatchCanClusterRadarObjects ---
CARD_HUD_DASHED_OLD = """            non_dbc_car: super::ccnc_display::non_dbc_car(candidate),"""
CARD_HUD_DASHED_NEW = """            non_dbc_car: super::ccnc_display::non_dbc_car(candidate)
                && state
                    .settings
                    .get("PatchCanClusterDashedLine")
                    .ok()
                    .flatten()
                    .is_none_or(|b| b.as_slice() != b"0"),"""

CARD_FD_RADAR_OLD = """            c.front_radar_side = u8::try_from(
                super::parameters::setting_int(&state.settings, "CcncFrontRadarSide")?.clamp(0, 2),
            )
            .map_err(|_| Error::Numeric)?;"""
CARD_FD_RADAR_NEW = """            let stock_side =
                super::parameters::setting_int(&state.settings, "CcncFrontRadarSide")?.clamp(0, 2);
            let patch_radar = state
                .settings
                .get("PatchCanClusterRadarObjects")
                .ok()
                .flatten()
                .and_then(|b| std::str::from_utf8(&b).ok().and_then(|s| s.trim().parse::<i32>().ok()))
                .unwrap_or(1);
            // [IONIQ5N_RUST] Safety: never promote PatchCanClusterRadarObjects to mode 2 (fixed TEST_CARS).
            let eff_side = if stock_side > 0 {
                stock_side
            } else if patch_radar > 0 {
                1
            } else {
                0
            };
            c.front_radar_side = u8::try_from(eff_side).map_err(|_| Error::Numeric)?;"""

# --- 20. blink: speed-scaled side gap + 5-gate Highway AutoOvertakeBlinker ---
BLINK_TBT_GAP_OLD = """        if distance < FRONT_GAP_MIN_M || distance + relative * FRONT_PREDICT_SEC < FRONT_GAP_MIN_M {
            return false;
        }
    }
    true
}"""
BLINK_TBT_GAP_NEW = """        if distance < FRONT_GAP_MIN_M || distance + relative * FRONT_PREDICT_SEC < FRONT_GAP_MIN_M {
            return false;
        }
    }
    true
}

/// [IONIQ5N_RUST] Speed-scaled side front clearance: min max(12 m, v_ego * gap_sec) + 3 s predicted gap.
pub fn right_front_clear_with_gap(errors: bool, leads: &[Lead], v_ego: f64, gap_sec: f64) -> bool {
    if errors {
        return false;
    }
    let min_gap = if v_ego.is_finite() && v_ego > 0. {
        12.0_f64.max(v_ego * gap_sec.clamp(0.5, 1.5))
    } else {
        12.0
    };
    for lead in leads.iter().filter(|l| l.status) {
        let distance = lead.d_rel;
        if !distance.is_finite() {
            return false;
        }
        if distance < 0. {
            continue;
        }
        let Some(relative) = lead.v_rel.filter(|v| v.is_finite()) else {
            return false;
        };
        if distance < min_gap || distance + relative * FRONT_PREDICT_SEC < min_gap {
            return false;
        }
    }
    true
}

/// [IONIQ5N_RUST] 5-Gate Highway Safe Auto-Overtake with hard fork/turn veto and optional right-lane return.
#[derive(Clone, Copy, Debug)]
pub struct OvertakeConfig {
    pub enabled: bool,
    pub allow_return: bool,
    pub min_speed_ms: f64,
    pub speed_diff_ms: f64,
    pub block_dist_m: f64,
}

impl Default for OvertakeConfig {
    fn default() -> Self {
        Self {
            enabled: false,
            allow_return: true,
            min_speed_ms: 70.0 / 3.6,
            speed_diff_ms: 15.0 / 3.6,
            block_dist_m: 2000.0,
        }
    }
}

pub struct OvertakeInput<'a> {
    pub now: f64,
    pub cfg: OvertakeConfig,
    pub valid: bool,
    pub highway_mainline: bool,
    pub car: &'a Car,
    pub tbt: TbtCar,
    pub model: Option<(&'a Model, &'a Meta)>,
    pub nav: Option<&'a Nav>,
    pub manual: bool,
    pub busy: bool,
    pub front_clear_left: bool,
    pub front_clear_right: bool,
    pub v_cruise_ms: f64,
    pub lead_center: Option<(f64, f64)>,
    pub lead_left_v: Option<f64>,
    pub curve_speed_kph: f64,
}

#[derive(Debug)]
pub struct AutoOvertakeBlinker {
    pub phase: &'static str,
    pub side: Option<super::Side>,
    slow_since: Option<f64>,
    ready_since: Option<f64>,
    started: f64,
    passed_at: Option<f64>,
    cooldown_until: f64,
    last_time: Option<f64>,
}

impl Default for AutoOvertakeBlinker {
    fn default() -> Self {
        Self {
            phase: "idle",
            side: None,
            slow_since: None,
            ready_since: None,
            started: 0.0,
            passed_at: None,
            cooldown_until: 0.0,
            last_time: None,
        }
    }
}

impl AutoOvertakeBlinker {
    const SLOW_LEAD_HOLD_SEC: f64 = 4.0;
    const CONFIRM_SEC: f64 = 1.5;
    const RETURN_WAIT_SEC: f64 = 6.0;
    const RETURN_TIMEOUT_SEC: f64 = 35.0;
    const COOLDOWN_SEC: f64 = 10.0;

    fn owned(&self) -> bool {
        matches!(self.phase, "waiting" | "changing" | "finishing")
    }

    fn reset(&mut self, cooldown_until: f64) {
        self.phase = "idle";
        self.side = None;
        self.slow_since = None;
        self.ready_since = None;
        self.passed_at = None;
        self.cooldown_until = self.cooldown_until.max(cooldown_until);
    }

    fn side_ready(
        side: super::Side,
        car: &Car,
        tbt: TbtCar,
        model: &Model,
        meta: &Meta,
        front_clear: bool,
    ) -> bool {
        let (rear_blocked, lc_avail, lane_width, cross_prob, lane_line) = match side {
            super::Side::Left => (
                tbt.left_rear_blocked || tbt.left_blindspot,
                meta.lane_change_available_left,
                meta.lane_width_left,
                model.lane_line_probs[1],
                car.left_lane_line,
            ),
            super::Side::Right => (
                tbt.right_rear_blocked || tbt.right_blindspot,
                meta.lane_change_available_right,
                meta.lane_width_right,
                model.lane_line_probs[2],
                car.right_lane_line,
            ),
        };
        car.drive
            && car.can_valid
            && !car.trailer_connected
            && !car.steering_pressed
            && !car.steer_fault_temporary
            && !car.steer_fault_permanent
            && tbt.rear_inputs_available
            && !rear_blocked
            && front_clear
            && lc_avail
            && (2.5..5.0).contains(&lane_width)
            && cross_prob > 0.5
            && lane_line >= 10
            && matches!(lane_line % 10, 0 | 5)
            && lane_line / 10 != 2
            && model.desire_state[1] + model.desire_state[2] <= 0.1
    }

    pub fn update(&mut self, i: OvertakeInput<'_>) -> Request {
        let gap = self
            .last_time
            .is_some_and(|t| !(0. ..=0.35).contains(&(i.now - t)));
        self.last_time = Some(i.now);
        if !i.cfg.enabled || !i.valid || gap || !i.highway_mainline {
            self.reset(0.0);
            return None;
        }
        let Some((model, meta)) = i.model else {
            self.reset(0.0);
            return None;
        };
        // Hard fork / turn VETO within block_dist_m (default 2,000 m)
        let fork_veto = i.nav.is_some_and(|n| {
            matches!(n.turn_info, 1..=4)
                && n.distance.is_finite()
                && n.distance > 0.0
                && n.distance <= i.cfg.block_dist_m
        });
        if fork_veto || matches!(meta.desire, "turnLeft" | "turnRight") {
            self.reset(i.now + 3.0);
            return None;
        }
        let car = i.car;
        if i.manual || car.steering_pressed || (i.busy && self.owned()) {
            self.reset(i.now + Self::COOLDOWN_SEC);
            return None;
        }
        let (state, direction) = (meta.lane_change_state, meta.lane_change_direction);
        let active = matches!(state, "laneChangeStarting" | "laneChangeFinishing");
        if self.owned() {
            let side = self.side.unwrap_or(super::Side::Left);
            let front_clear = if side == super::Side::Left {
                i.front_clear_left
            } else {
                i.front_clear_right
            };
            if i.now - self.started > MANEUVER_TIMEOUT_SEC
                || (active && direction != side.name())
            {
                self.reset(i.now + Self::COOLDOWN_SEC);
                return None;
            }
            if active {
                self.phase = if state == "laneChangeFinishing" {
                    "finishing"
                } else {
                    "changing"
                };
            } else if self.phase == "finishing" {
                self.ready_since = None;
                self.slow_since = None;
                if side == super::Side::Left && i.cfg.allow_return {
                    self.phase = "return_wait";
                    self.side = None;
                    self.passed_at = Some(i.now);
                } else {
                    self.reset(i.now + Self::COOLDOWN_SEC);
                }
                return None;
            } else if self.phase == "changing"
                || i.now - self.started >= START_TIMEOUT_SEC
                || !Self::side_ready(side, car, i.tbt, model, meta, front_clear)
            {
                self.reset(i.now + Self::COOLDOWN_SEC);
                return None;
            }
            return Some(("lane", side));
        }

        if i.busy
            || state != "off"
            || car.left_blinker
            || car.right_blinker
            || meta.isolation_mask != 0
            || !car.v_ego.is_finite()
            || car.v_ego < i.cfg.min_speed_ms
        {
            self.ready_since = None;
            if self.phase != "return_wait" {
                self.slow_since = None;
            }
            return None;
        }
        let sharp_curve = i.curve_speed_kph.is_finite()
            && i.curve_speed_kph > 0.0
            && i.curve_speed_kph < 250.0
            && i.curve_speed_kph < car.v_ego * 3.6 + 15.0;
        if sharp_curve {
            self.ready_since = None;
            return None;
        }

        if self.phase == "return_wait" {
            let passed = self.passed_at.unwrap_or(i.now);
            if !i.cfg.allow_return || i.now - passed > Self::RETURN_TIMEOUT_SEC {
                self.reset(i.now + Self::COOLDOWN_SEC);
                return None;
            }
            if i.now - passed < Self::RETURN_WAIT_SEC
                || !Self::side_ready(super::Side::Right, car, i.tbt, model, meta, i.front_clear_right)
            {
                self.ready_since = None;
                return None;
            }
            let since = *self.ready_since.get_or_insert(i.now);
            if i.now - since < Self::CONFIRM_SEC {
                return None;
            }
            self.phase = "waiting";
            self.side = Some(super::Side::Right);
            self.started = i.now;
            self.ready_since = None;
            return Some(("lane", super::Side::Right));
        }

        if i.now < self.cooldown_until {
            return None;
        }
        let Some((d_rel, v_lead)) = i.lead_center else {
            self.slow_since = None;
            self.ready_since = None;
            return None;
        };
        let slow_lead = d_rel.is_finite()
            && v_lead.is_finite()
            && i.v_cruise_ms.is_finite()
            && d_rel > 0.0
            && d_rel <= 90.0
            && i.v_cruise_ms >= i.cfg.min_speed_ms
            && i.v_cruise_ms - v_lead >= i.cfg.speed_diff_ms;
        if !slow_lead {
            self.slow_since = None;
            self.ready_since = None;
            return None;
        }
        let slow_t0 = *self.slow_since.get_or_insert(i.now);
        if i.now - slow_t0 < Self::SLOW_LEAD_HOLD_SEC {
            return None;
        }
        let left_faster = i
            .lead_left_v
            .filter(|v| v.is_finite())
            .is_none_or(|lv| lv >= v_lead + 10.0 / 3.6);
        if !left_faster
            || !Self::side_ready(super::Side::Left, car, i.tbt, model, meta, i.front_clear_left)
        {
            self.ready_since = None;
            return None;
        }
        let since = *self.ready_since.get_or_insert(i.now);
        if i.now - since < Self::CONFIRM_SEC {
            return None;
        }
        self.phase = "waiting";
        self.side = Some(super::Side::Left);
        self.started = i.now;
        self.ready_since = None;
        Some(("lane", super::Side::Left))
    }
}"""

BLINK_SRC_IMP_OLD = """    tbt::{right_front_clear, Nav, TbtBlinker, TbtInput},"""
BLINK_SRC_IMP_NEW = """    tbt::{Nav, TbtBlinker, TbtInput},"""

BLINK_SRC_STRUCT_OLD = """    tbt: TbtBlinker,"""
BLINK_SRC_STRUCT_NEW = """    tbt: TbtBlinker,
    overtake: crate::tbt::AutoOvertakeBlinker,"""

BLINK_SRC_NEW_OLD = """            tbt: TbtBlinker::default(),"""
BLINK_SRC_NEW_NEW = """            tbt: TbtBlinker::default(),
            overtake: crate::tbt::AutoOvertakeBlinker::default(),"""

BLINK_SRC_FC_GATE_OLD = """        let front_clear = tbt_enabled
            && self.front_radar"""
BLINK_SRC_FC_GATE_NEW = """        let patch_setting_int = |s: &Params, key: &str, default: i32| -> i32 {
            s.get(key)
                .ok()
                .flatten()
                .and_then(|b| std::str::from_utf8(&b).ok()?.trim().parse::<f64>().ok())
                .filter(|v| v.is_finite())
                .map_or(default, |v| v.round() as i32)
        };
        let side_gap_sec =
            f64::from(patch_setting_int(settings, "PatchCanSideSafeGapSec", 9).clamp(5, 15)) * 0.1;
        let overtake_enabled = !spas
            && mode == 2
            && patch_setting_int(settings, "PatchCanAutoOvertakeEnable", 1) != 0;
        let front_clear = (tbt_enabled || overtake_enabled)
            && self.front_radar"""

BLINK_SRC_OVERTAKE_OLD = """        let model_fresh = model_topic.is_some();"""
BLINK_SRC_OVERTAKE_NEW = """        let lead_center = radar.and_then(|r| {
            let l = r.get_lead_one().ok()?;
            l.get_status()
                .then(|| (f64::from(l.get_d_rel()), f64::from(l.get_v_lead())))
        });
        let lead_left_v = radar.and_then(|r| {
            let l = r.get_lead_left().ok()?;
            l.get_status().then(|| f64::from(l.get_v_lead()))
        });
        let v_cruise_kph = f64::from(cs.get_v_cruise_cluster());
        let v_cruise_ms = if v_cruise_kph > 0.0 && v_cruise_kph < 250.0 {
            v_cruise_kph / 3.6
        } else {
            0.0
        };
        let overtake_cfg = crate::tbt::OvertakeConfig {
            enabled: overtake_enabled,
            allow_return: patch_setting_int(settings, "PatchCanAutoOvertakeReturn", 1) != 0,
            min_speed_ms: f64::from(
                patch_setting_int(settings, "PatchCanOvertakeMinSpeed", 70).clamp(60, 110),
            ) / 3.6,
            speed_diff_ms: f64::from(
                patch_setting_int(settings, "PatchCanOvertakeSpeedDiff", 15).clamp(10, 30),
            ) / 3.6,
            block_dist_m: f64::from(
                patch_setting_int(settings, "PatchCanOvertakeBlockDist", 2000).clamp(500, 2500),
            ),
        };
        let overtake_auto = self.overtake.update(crate::tbt::OvertakeInput {
            now,
            cfg: overtake_cfg,
            valid: auto_valid
                && lat_active
                && crate::setting_int(settings, "LaneChangeNeedTorque") == 0,
            highway_mainline: link_class == 1 || (link_class == 0 && highway),
            car: &car,
            tbt: tbt_car,
            model: snapshot
                .as_ref()
                .filter(|_| auto_fresh)
                .map(|(m, meta)| (m, meta)),
            nav: nav.as_ref().filter(|_| auto_fresh),
            manual: !commands.is_empty() || peer_override,
            busy: auto.is_some()
                || tbt_auto.is_some()
                || (self.policy.hold.is_some()
                    && !matches!(self.overtake.phase, "waiting" | "changing" | "finishing")),
            front_clear_left,
            front_clear_right: front_clear,
            v_cruise_ms,
            lead_center,
            lead_left_v,
            curve_speed_kph: f64::from(cs.get_vehicle_navi_curve_target_speed()),
        });
        if auto.is_none() {
            if let Some((kind, direction)) = overtake_auto {
                auto = Some((kind.to_owned(), direction));
            }
        }
        let model_fresh = model_topic.is_some();"""

BLINK_V12_TESTS_OLD = """    meta.isolation_mask = 1; // left bit acked -> ready!
    assert!(ls.ready(20.15, 20.0, Side::Left, Some(&meta), &mut |_| Ok(())));
}"""
BLINK_V12_TESTS_NEW = """    meta.isolation_mask = 1; // left bit acked -> ready!
    assert!(ls.ready(20.15, 20.0, Side::Left, Some(&meta), &mut |_| Ok(())));
}

#[test]
fn ioniq5n_v12_left_tbt_toggle_and_speed_scaled_gap_and_overtake() {
    use crate::tbt::{
        right_front_clear_with_gap, AutoOvertakeBlinker, OvertakeConfig, OvertakeInput,
    };
    // 1. PatchCanLeftAtcAutoLc=false disables left TBT while keeping right TBT active
    let mut s = scene();
    s.nav.turn_info = 1;
    s.car.left_lane_line = 10;
    s.meta.lane_change_available_left = true;
    s.meta.lane_width_left = 3.5;
    let mut b = TbtBlinker::default();
    let res = b.update(TbtInput {
        now: 10.0,
        enabled: true,
        valid: true,
        car: &s.car,
        tbt: s.tbt,
        model: Some((&s.model, &s.meta)),
        nav: Some(&s.nav),
        manual: false,
        busy: false,
        front_clear: true,
        front_clear_left: true,
        left_enabled: false,
        distance_limit: TBT_DISTANCE_MAX_M,
    });
    assert!(res.is_none());
    assert_eq!(b.reason, "disabled");

    // 2. Speed-scaled side gap: at 100 kph (27.78 m/s) with 0.9 s -> 25 m required
    let lead_20m = openpilot_desire::types::Lead {
        status: true,
        d_rel: 20.0,
        v_rel: Some(0.0),
        v_lead: Some(27.78),
        radar_track_id: 1,
    };
    assert!(!right_front_clear_with_gap(false, &[lead_20m.clone()], 100.0 / 3.6, 0.9));
    assert!(right_front_clear_with_gap(false, &[lead_20m], 50.0 / 3.6, 0.9));

    // 3. AutoOvertakeBlinker: 5-gate pass arms left overtake, 2 km fork vetoes it
    let mut ov = AutoOvertakeBlinker::default();
    let cfg = OvertakeConfig {
        enabled: true,
        allow_return: true,
        min_speed_ms: 70.0 / 3.6,
        speed_diff_ms: 15.0 / 3.6,
        block_dist_m: 2000.0,
    };
    s.car.v_ego = 85.0 / 3.6;
    s.nav.turn_info = 0;
    s.nav.distance = 0.0;
    let mut fired = None;
    for step in 0..120 {
        let now = 100.0 + f64::from(step) * 0.05;
        fired = ov.update(OvertakeInput {
            now,
            cfg,
            valid: true,
            highway_mainline: true,
            car: &s.car,
            tbt: s.tbt,
            model: Some((&s.model, &s.meta)),
            nav: Some(&s.nav),
            manual: false,
            busy: false,
            front_clear_left: true,
            front_clear_right: true,
            v_cruise_ms: 110.0 / 3.6,
            lead_center: Some((45.0, 82.0 / 3.6)),
            lead_left_v: None,
            curve_speed_kph: 255.0,
        });
        if fired.is_some() {
            break;
        }
    }
    assert_eq!(fired, Some(("lane", Side::Left)));
    // Fork within 1,800 m immediately vetoes overtake
    s.nav.turn_info = 4;
    s.nav.distance = 1800.0;
    let vetoed = ov.update(OvertakeInput {
        now: 106.05,
        cfg,
        valid: true,
        highway_mainline: true,
        car: &s.car,
        tbt: s.tbt,
        model: Some((&s.model, &s.meta)),
        nav: Some(&s.nav),
        manual: false,
        busy: false,
        front_clear_left: true,
        front_clear_right: true,
        v_cruise_ms: 110.0 / 3.6,
        lead_center: Some((45.0, 82.0 / 3.6)),
        lead_left_v: None,
        curve_speed_kph: 255.0,
    });
    assert!(vetoed.is_none());
}"""

# --- 21. desire + drivingd: PatchCanLowSpeedManualTurn ([T4b]) ---
DESIRE_CFG_OLD = """#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Config {
    pub need_torque: i32,
    pub bsd: i32,
    /// AtcLaneChangeNoBsd: ATC changes into an existing lane by itself without having seen BSD work.
    pub atc_without_bsd: bool,
    pub line_check: i32,
    pub delay_tenths: f64,
    /// BlinkerLatchedTurn in m/s, 0 = off.
    pub latched_turn: f64,
    pub lever_wait: bool,
    /// NooLaneLineGuard: 0 off, 1 automatic lane changes wait for a dashed line
    /// on the NOO aux head's side, 2 the driver's too.
    #[serde(default)]
    pub noo_line_guard: i32,
}"""
DESIRE_CFG_NEW = """fn default_true() -> bool {
    true
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct Config {
    pub need_torque: i32,
    pub bsd: i32,
    /// AtcLaneChangeNoBsd: ATC changes into an existing lane by itself without having seen BSD work.
    pub atc_without_bsd: bool,
    pub line_check: i32,
    pub delay_tenths: f64,
    /// BlinkerLatchedTurn in m/s, 0 = off.
    pub latched_turn: f64,
    pub lever_wait: bool,
    /// NooLaneLineGuard: 0 off, 1 automatic lane changes wait for a dashed line
    /// on the NOO aux head's side, 2 the driver's too.
    #[serde(default)]
    pub noo_line_guard: i32,
    /// [IONIQ5N_RUST] PatchCanLowSpeedManualTurn: promote <30 km/h >=50 deg manual blinker to latched Turn.
    #[serde(default = "default_true")]
    pub low_speed_manual_turn: bool,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            need_torque: 0,
            bsd: 0,
            atc_without_bsd: false,
            line_check: 0,
            delay_tenths: 0.0,
            latched_turn: 0.0,
            lever_wait: false,
            noo_line_guard: 0,
            low_speed_manual_turn: true,
        }
    }
}"""

DRV_PARAM_CFG_OLD = """        lever_wait: params
            .get("LaneChangeLeverWait")?
            .is_some_and(|value| value == b"1"),
    })"""
DRV_PARAM_CFG_NEW = """        lever_wait: params
            .get("LaneChangeLeverWait")?
            .is_some_and(|value| value == b"1"),
        low_speed_manual_turn: params
            .get("PatchCanLowSpeedManualTurn")?
            .is_none_or(|value| value != b"0"),
    })"""

DH_T4B_FIELD_OLD = """    tbt_lane_input: bool,"""
DH_T4B_FIELD_NEW = """    tbt_lane_input: bool,
    #[serde(skip)]
    manual_turn_promo_dir: u8,"""

DH_T4B_INIT_OLD = """            tbt_lane_input: false,"""
DH_T4B_INIT_NEW = """            tbt_lane_input: false,
            manual_turn_promo_dir: 0,"""

DH_T4B_BLOCKED_OLD = """        if blocked {
            self.lane_change_state = State::Off;
            self.lane_change_direction = 0;
            self.turn_direction = 0;
            self.maneuver_type = Maneuver::None;
        } else {"""
DH_T4B_BLOCKED_NEW = """        if blocked {
            self.lane_change_state = State::Off;
            self.lane_change_direction = 0;
            self.turn_direction = 0;
            self.maneuver_type = Maneuver::None;
            self.manual_turn_promo_dir = 0;
        } else {"""

DH_T4B_LOGIC_OLD = """            lever_decided_turn = lever_type == Some(LeverChoice::Turn);"""
DH_T4B_LOGIC_NEW = """            lever_decided_turn = lever_type == Some(LeverChoice::Turn);
            // [IONIQ5N_RUST] [T4b] PatchCanLowSpeedManualTurn: <30 km/h >=50 deg manual sharp-turn session latch.
            let manual_driver_enabled = driver_enabled
                && !self.tbt_lane_input
                && self.bluetooth_lane_signal == 0
                && self.tesla.app_direction == 0;
            if !self.config.low_speed_manual_turn
                || !manual_driver_enabled
                || blinker != self.manual_turn_promo_dir
                || car.v_ego * 3.6 >= 40.0
                || self.turn_disable_count > 0
            {
                self.manual_turn_promo_dir = 0;
            }
            if self.config.low_speed_manual_turn
                && manual_driver_enabled
                && self.turn_disable_count == 0
                && car.v_ego * 3.6 < 30.0
                && ((blinker == 1 && car.steering_angle_deg >= 50.0)
                    || (blinker == 2 && car.steering_angle_deg <= -50.0))
            {
                self.manual_turn_promo_dir = blinker;
            }
            if self.manual_turn_promo_dir != 0 && self.manual_turn_promo_dir == blinker {
                new_type = Maneuver::Turn;
                if matches!(
                    self.lane_change_state,
                    State::PreLaneChange | State::Starting
                ) {
                    self.maneuver_type = Maneuver::Turn;
                    self.lane_change_state = State::Off;
                }
            }"""

# --- 22. controlsd: SteerRatioHighSpeedRate (40..150 km/h linear SR multiplier) ---
CTRLSD_HSSR_OLD = """        let ratio = drive::steer_ratio(
            live.ratio,
            params.float("SteerRatioRate")?,
            params.float("CustomSR")?,
        );"""
CTRLSD_HSSR_NEW = """        let base_ratio = drive::steer_ratio(
            live.ratio,
            params.float("SteerRatioRate")?,
            params.float("CustomSR")?,
        );
        // [IONIQ5N_RUST] SteerRatioHighSpeedRate: linear 40..150 km/h SR multiplier (100 = off).
        let hs_rate = params.float("SteerRatioHighSpeedRate").unwrap_or(0.0);
        let hs_rate = if (50.0..=150.0).contains(&hs_rate) {
            hs_rate
        } else {
            100.0
        };
        let ratio = if (hs_rate - 100.0).abs() > 1e-6 && cs.speed.is_finite() {
            let t = ((cs.speed * 3.6 - 40.0) / 110.0).clamp(0.0, 1.0);
            (base_ratio * (1.0 + t * (hs_rate * 0.01 - 1.0))).max(0.1)
        } else {
            base_ratio
        };"""

# --- 23. ui-application: Blue bus lane (code>=30) + PatchCanCleanMiciHud ---
MICI_MR_BUSLANE_OLD = """                let tint = if code >= 20 {
                    color(218, 202, 37, 220)
                } else {
                    color(255, 255, 255, 220)
                };"""
MICI_MR_BUSLANE_NEW = """                let tint = if code >= 30 {
                    color(70, 180, 255, 230)
                } else if code >= 20 {
                    color(218, 202, 37, 220)
                } else {
                    color(255, 255, 255, 220)
                };"""

MICI_HUD_FIELDS_OLD = """    animation_time: f64,
    animation_started: f64,
}"""
MICI_HUD_FIELDS_NEW = """    animation_time: f64,
    animation_started: f64,
    clean_hud: bool,
    clean_hud_next: f64,
    left_lane_line: i16,
    right_lane_line: i16,
    curve_speed: f64,
    curve_is_ramp: bool,
    junction_type: u8,
    junction_side: u8,
    junction_distance: f64,
}"""

MICI_HUD_INIT_OLD = """            animation_time: -1.,
            animation_started: 0.,
        })"""
MICI_HUD_INIT_NEW = """            animation_time: -1.,
            animation_started: 0.,
            clean_hud: true,
            clean_hud_next: 0.0,
            left_lane_line: -1,
            right_lane_line: -1,
            curve_speed: 0.0,
            curve_is_ramp: false,
            junction_type: 0,
            junction_side: 0,
            junction_distance: 0.0,
        })"""

MICI_HUD_ANIM_OLD = """        let target = [
            x + 10.0 + f64::from(self.speed_bg.width) * 0.76,
            panel_y + f64::from(self.speed_bg.height) * 0.33,
        ];"""
MICI_HUD_ANIM_NEW = """        let target = if self.clean_hud {
            [x + 158.0, y + f64::from(rect.height) - 82.0]
        } else {
            [
                x + 10.0 + f64::from(self.speed_bg.width) * 0.76,
                panel_y + f64::from(self.speed_bg.height) * 0.33,
            ]
        };"""

MICI_HUD_UPD_RESET_OLD = """    fn update(&mut self, frame: &Frame<'_>, _: &mut dyn Draw) -> Result<(), Error> {
        self.traffic = self.traffic_info()?;"""
MICI_HUD_UPD_RESET_NEW = """    fn update(&mut self, frame: &Frame<'_>, _: &mut dyn Draw) -> Result<(), Error> {
        use crate::params::Read;
        let now_mono = (self.context.now_monotonic)();
        if now_mono >= self.clean_hud_next {
            self.clean_hud_next = now_mono + 1.0;
            self.clean_hud = self
                .context
                .params
                .bytes("PatchCanCleanMiciHud")
                .ok()
                .flatten()
                .is_none_or(|b| b.as_slice() != b"0");
        }
        self.traffic = self.traffic_info()?;"""

MICI_HUD_UPD_SET_OLD = """        self.speed = (speed * if metric { 3.6 } else { 3.6 * (1.0 / 1.609344) }).max(0.0);
        drop(messages);"""
MICI_HUD_UPD_SET_NEW = """        self.speed = (speed * if metric { 3.6 } else { 3.6 * (1.0 / 1.609344) }).max(0.0);
        self.left_lane_line = car.get_left_lane_line();
        self.right_lane_line = car.get_right_lane_line();
        self.curve_speed = f64::from(car.get_vehicle_navi_curve_target_speed());
        self.curve_is_ramp = car.get_vehicle_navi_curve_is_ramp();
        self.junction_type = car.get_vehicle_navi_junction_type();
        self.junction_side = car.get_vehicle_navi_junction_side();
        self.junction_distance = f64::from(car.get_vehicle_navi_junction_distance());
        drop(messages);"""

MICI_PANEL_CLEAN_OLD = """impl Hud {
    pub(super) fn panel(&self, draw: &mut dyn Draw) -> Result<(), Error> {"""
MICI_PANEL_CLEAN_NEW = """fn lane_visual_style(code: i16, avail: bool) -> (u32, bool, bool, &'static str) {
    if code < 10 {
        return (color(150, 158, 168, 210), false, false, "-");
    }
    let col_k = code / 10;
    let typ_k = code % 10;
    let is_dashed = matches!(typ_k, 0 | 5);
    let is_double = matches!(typ_k, 4 | 5);
    let tint = if col_k == 2 {
        color(255, 205, 45, 245)
    } else if col_k == 3 {
        color(70, 180, 255, 245)
    } else if is_dashed && avail {
        color(0, 255, 95, 245)
    } else {
        color(245, 248, 252, 245)
    };
    let tag = if is_dashed {
        "점"
    } else if is_double {
        "이"
    } else {
        "실"
    };
    (tint, is_dashed, is_double, tag)
}

fn format_junction_badge(jtype: u8, side: u8, dist: f64) -> String {
    let kind = match jtype {
        1 => "분기",
        2 => "합류",
        _ => return String::new(),
    };
    let dir = match side {
        1 => "좌",
        2 => "우",
        _ => "",
    };
    if dist.is_finite() && dist > 1.0 {
        format!("{dir}{kind} {:.0}m", dist)
    } else {
        format!("{dir}{kind}")
    }
}

fn ko_override_label(label: &str) -> String {
    match label.to_ascii_lowercase().as_str() {
        "section" => "구간".into(),
        "cam" => "단속".into(),
        "bump" => "방지턱".into(),
        "curve" => "커브".into(),
        "ramp" => "램프".into(),
        "school" => "스쿨".into(),
        "turn" | "vturn" => "회전".into(),
        "eco" => "ECO".into(),
        "gas" => "가속".into(),
        "model" => "모델".into(),
        "apply" => "목표".into(),
        _ => label.chars().take(4).collect(),
    }
}

impl Hud {
    fn egpu_badge_visible(&self) -> bool {
        let ui = self.context.ui.borrow();
        ui.slow.jetlink_badge.is_some()
            || ui.slow.delivery_badge.is_some()
            || ui.slow.recovery_badge.is_some()
            || ui.slow.usbgpu_present
            || ui.slow.usbgpu_active
            || ui.slow.usbgpu_loading
            || ui.slow.usbgpu_startup_failed
    }

    fn draw_mini_lane_type_badge(&self, draw: &mut dyn Draw, rect: Rect) -> Result<(), Error> {
        let bw = 104.0;
        let bh = 30.0;
        let bx = (f64::from(rect.x) + f64::from(rect.width) - bw - 18.0).trunc();
        let by = (f64::from(rect.y) + 10.0).trunc();
        let badge = Rect {
            x: math::float(bx),
            y: math::float(by),
            width: math::float(bw),
            height: math::float(bh),
        };
        draw.rounded_segments(badge, 0.35, 8, color(8, 12, 18, 170), false)?;
        draw.rounded_outline(
            badge,
            RoundedOutline {
                roundness: 0.35,
                segments: 8,
                thickness: 1.5,
                color: color(95, 112, 132, 185),
            },
        )?;
        draw.line(
            Point {
                x: math::float(bx + bw * 0.5),
                y: math::float(by + 6.0),
            },
            Point {
                x: math::float(bx + bw * 0.5),
                y: math::float(by + bh - 6.0),
            },
            1.0,
            color(95, 112, 132, 150),
        )?;
        let (avail_l, avail_r) = {
            let messages = self.context.messages.borrow();
            messages::model(&messages.state)
                .ok()
                .and_then(|m| m.get_meta().ok())
                .map(|meta| {
                    (
                        meta.get_lane_change_available_left(),
                        meta.get_lane_change_available_right(),
                    )
                })
                .unwrap_or((false, false))
        };
        for (side_lbl, code, avail, sx) in [
            ("L", self.left_lane_line, avail_l, bx + 6.0),
            ("R", self.right_lane_line, avail_r, bx + 56.0),
        ] {
            style::text(
                draw,
                Text {
                    value: side_lbl,
                    position: [sx, by + 7.0],
                    size: 14.0,
                    font: Font::Display,
                    color: color(175, 185, 198, 230),
                    anchor: Anchor::LeftTop,
                    border: 0.0,
                    shadow: 1.0,
                    y_offset: 0.0,
                },
            )?;
            let (tint, is_dashed, is_double, tag) = lane_visual_style(code, avail);
            let gx = sx + 14.0;
            let gy0 = by + 6.0;
            let gy1 = by + bh - 6.0;
            if tag != "-" {
                let offsets: &[f64] = if is_double { &[0.0, 4.0] } else { &[0.0] };
                for &dx in offsets {
                    let lx = gx + dx;
                    if is_dashed {
                        for seg_y in [gy0, gy0 + 7.0, gy0 + 14.0] {
                            draw.line(
                                Point {
                                    x: math::float(lx),
                                    y: math::float(seg_y),
                                },
                                Point {
                                    x: math::float(lx),
                                    y: math::float(seg_y + 4.0),
                                },
                                2.5,
                                tint,
                            )?;
                        }
                    } else {
                        draw.line(
                            Point {
                                x: math::float(lx),
                                y: math::float(gy0),
                            },
                            Point {
                                x: math::float(lx),
                                y: math::float(gy1),
                            },
                            2.5,
                            tint,
                        )?;
                    }
                }
            }
            let tx = gx + if is_double { 11.0 } else { 8.0 };
            style::text(
                draw,
                Text {
                    value: tag,
                    position: [tx, by + 7.0],
                    size: 14.0,
                    font: Font::Display,
                    color: tint,
                    anchor: Anchor::LeftTop,
                    border: 0.0,
                    shadow: 1.0,
                    y_offset: 0.0,
                },
            )?;
        }
        Ok(())
    }

    fn panel_clean(&self, draw: &mut dyn Draw) -> Result<(), Error> {
        let rect = self.state.rect;
        let (started, metric, share_data) = {
            let ui = self.context.ui.borrow();
            (ui.started, ui.realtime.value.is_metric, ui.slow.share_data)
        };
        if started && !self.egpu_badge_visible() {
            self.draw_mini_lane_type_badge(draw, rect)?;
        }
        let card_w = 186.0;
        let card_h = 122.0;
        let card_x = (f64::from(rect.x) + 10.0).trunc();
        let card_y = (f64::from(rect.y) + f64::from(rect.height) - card_h - 10.0).trunc();

        // Compact Lane vs Laneless pill cleanly above the speed card
        let active_lane = messages::controls_state(&self.context.messages.borrow().state)
            .map(|c| c.get_active_lane_line())
            .unwrap_or(false);
        let (lm_bg, lm_bd, lm_fg, lm_txt) = if self.engaged && active_lane {
            (
                color(6, 22, 38, 175),
                color(0, 195, 255, 240),
                color(95, 225, 255, 250),
                "레인모드",
            )
        } else if self.engaged {
            (
                color(6, 28, 16, 175),
                color(18, 245, 115, 235),
                color(115, 255, 150, 250),
                "레인리스",
            )
        } else {
            (
                color(10, 14, 20, 145),
                color(135, 145, 158, 165),
                color(175, 185, 198, 200),
                if active_lane { "레인모드" } else { "레인리스" },
            )
        };
        let lm_pill = Rect {
            x: math::float(card_x),
            y: math::float(card_y - 26.0),
            width: 78.0,
            height: 22.0,
        };
        draw.rounded_segments(lm_pill, 0.35, 6, lm_bg, false)?;
        draw.rounded_outline(
            lm_pill,
            RoundedOutline {
                roundness: 0.35,
                segments: 6,
                thickness: 1.5,
                color: lm_bd,
            },
        )?;
        style::text(
            draw,
            Text {
                value: lm_txt,
                position: [card_x + 39.0, card_y - 15.0],
                size: 14.0,
                font: Font::Display,
                color: lm_fg,
                anchor: Anchor::Center,
                border: 0.0,
                shadow: 1.0,
                y_offset: 0.0,
            },
        )?;

        // Main bottom-left dark translucent speed card (no wavy speed_bg.png)
        let card = Rect {
            x: math::float(card_x),
            y: math::float(card_y),
            width: math::float(card_w),
            height: math::float(card_h),
        };
        draw.rounded_segments(card, 0.22, 8, color(8, 12, 18, 145), false)?;
        draw.rounded_outline(
            card,
            RoundedOutline {
                roundness: 0.22,
                segments: 8,
                thickness: 1.0,
                color: color(255, 255, 255, 38),
            },
        )?;

        let (mode_text, mode_color) = if self.debug_speed {
            ("safe".into(), GREEN)
        } else {
            common::driving_mode(&self.context)?
        };
        if !mode_text.is_empty() {
            style::text(
                draw,
                Text {
                    value: &mode_text,
                    position: [card_x + 10.0, card_y + 6.0],
                    size: 18.0,
                    font: Font::Display,
                    color: mode_color,
                    anchor: Anchor::LeftTop,
                    border: 1.0,
                    shadow: 1.5,
                    y_offset: 0.0,
                },
            )?;
        }

        let cur_speed_int = if self.debug_speed {
            123
        } else {
            self.speed.round() as i32
        };
        let cur_text = cur_speed_int.to_string();
        let cur_font = if cur_speed_int >= 100 { 56.0 } else { 64.0 };
        style::text(
            draw,
            Text {
                value: &cur_text,
                position: [card_x + 10.0, card_y + 24.0],
                size: cur_font,
                font: Font::Display,
                color: WHITE,
                anchor: Anchor::LeftTop,
                border: 1.5,
                shadow: 2.0,
                y_offset: 0.0,
            },
        )?;

        let speed_scale = if metric { 1.0 } else { 0.621371 };
        let show_set = self.debug_speed || (self.engaged && self.cruise_set);
        let set_text = if self.debug_speed {
            "123".into()
        } else if self.engaged && self.cruise_set {
            format!("{:.0}", self.set_speed * speed_scale)
        } else {
            "--".into()
        };
        let set_cx = card_x + 150.0;
        let set_color = if show_set {
            color(0, 255, 90, 240)
        } else {
            color(160, 170, 180, 200)
        };
        let set_lbl_sz = text_layout::measure(draw, Font::Display, "SET", 14.0, 0.0);
        style::text(
            draw,
            Text {
                value: "SET",
                position: [(set_cx - f64::from(set_lbl_sz.x) * 0.5).trunc(), card_y + 18.0],
                size: 14.0,
                font: Font::Display,
                color: color(175, 190, 205, 220),
                anchor: Anchor::LeftTop,
                border: 0.5,
                shadow: 1.0,
                y_offset: 0.0,
            },
        )?;
        let set_font = if set_text.len() >= 3 { 30.0 } else { 34.0 };
        let set_val_sz = text_layout::measure(draw, Font::Display, &set_text, set_font, 0.0);
        style::text(
            draw,
            Text {
                value: &set_text,
                position: [(set_cx - f64::from(set_val_sz.x) * 0.5).trunc(), card_y + 38.0],
                size: set_font,
                font: Font::Display,
                color: set_color,
                anchor: Anchor::LeftTop,
                border: 1.0,
                shadow: 2.0,
                y_offset: 0.0,
            },
        )?;

        // Bottom strip: Gear + Gap + vNAVI/TMAP + Junction
        let strip_y = card_y + card_h - 30.0;
        let gear = common::gear(&self.context)?;
        let gear_rect = Rect {
            x: math::float(card_x + 8.0),
            y: math::float(strip_y),
            width: 28.0,
            height: 24.0,
        };
        draw.rounded_segments(gear_rect, 0.25, 6, color(0, 0, 0, 150), false)?;
        draw.rounded_outline(
            gear_rect,
            RoundedOutline {
                roundness: 0.25,
                segments: 6,
                thickness: 2.0,
                color: color(0, 235, 80, 230),
            },
        )?;
        let g_sz = text_layout::measure(draw, Font::Display, &gear, 19.0, 0.0);
        paint::text(
            draw,
            Point {
                x: gear_rect.x + (gear_rect.width - g_sz.x) * 0.5,
                y: gear_rect.y + (gear_rect.height - g_sz.y) * 0.5,
            },
            paint::Text {
                value: &gear,
                font: Font::Display,
                size: 19.0,
                color: WHITE,
                spacing: 0.0,
            },
        )?;

        let gap = match self.context.params.integer("LongitudinalPersonality") {
            Ok(value) => i64::from(value) + 1,
            Err(_) => 1,
        };
        let gap_rect = Rect {
            x: math::float(card_x + 41.0),
            y: math::float(strip_y),
            width: 40.0,
            height: 24.0,
        };
        draw.rounded_segments(gap_rect, 0.25, 6, color(0, 0, 0, 150), false)?;
        draw.rounded_outline(
            gap_rect,
            RoundedOutline {
                roundness: 0.25,
                segments: 6,
                thickness: 1.5,
                color: color(130, 210, 255, 210),
            },
        )?;
        let gap_str = format!("G{gap}");
        style::text(
            draw,
            Text {
                value: &gap_str,
                position: [card_x + 61.0, strip_y + 12.0],
                size: 16.0,
                font: Font::Display,
                color: WHITE,
                anchor: Anchor::Center,
                border: 0.5,
                shadow: 1.0,
                y_offset: 0.0,
            },
        )?;

        let (override_, navi_status) = {
            let messages = self.context.messages.borrow();
            let man = messages::carrot_man(&messages.state)?;
            let source = man
                .get_desired_source()
                .map_err(crate::Error::from)?
                .to_str()
                .map_err(crate::Error::from)?;
            let provider = man
                .get_decel_provider()
                .map_err(crate::Error::from)?
                .to_str()
                .map_err(crate::Error::from)?;
            let ov = SetSpeed {
                cruise_target: Some(f64::from(
                    messages::longitudinal_plan(&messages.state)?.get_cruise_target(),
                )),
                desired_speed: Some(f64::from(man.get_desired_speed())),
                source,
                provider,
                set_speed_kph: self.set_speed,
                max_label: &self.context.tr("MAX"),
                vehicle_navi_active: false,
            }
            .compute();
            let topic = messages
                .state
                .topic("carrotNavi")
                .map_err(crate::Error::from)?;
            let connected = topic.alive
                && topic.valid
                && messages::carrot_navi(&messages.state)?.get_connected();
            let remote = man
                .get_remote()
                .map_err(crate::Error::from)?
                .to_str()
                .map_err(crate::Error::from)?;
            let nav_st = Navigation {
                vehicle_available: man.get_vehicle_navi_available(),
                external_active: crate::onroad::hud::presentation::external_connected(
                    remote, connected,
                ),
                owner: man
                    .get_navi_owner()
                    .map_err(crate::Error::from)?
                    .to_str()
                    .map_err(crate::Error::from)?,
                lifecycle: man
                    .get_navi_lifecycle()
                    .map_err(crate::Error::from)?
                    .to_str()
                    .map_err(crate::Error::from)?,
            }
            .status()
            .map(|(t, m)| (t.to_owned(), m));
            (ov, nav_st)
        };

        let navi_lavender = color(199, 125, 255, 235);
        if let Some((navi_label, navi_mode)) = navi_status {
            let navi_color = if navi_mode == ColorMode::Vehicle {
                navi_lavender
            } else {
                color(244, 172, 54, 235)
            };
            style::text(
                draw,
                Text {
                    value: &navi_label,
                    position: [card_x + 88.0, strip_y + 3.0],
                    size: 17.0,
                    font: Font::Display,
                    color: navi_color,
                    anchor: Anchor::LeftTop,
                    border: 0.5,
                    shadow: 1.5,
                    y_offset: 0.0,
                },
            )?;
        }
        let junction_badge = format_junction_badge(
            self.junction_type,
            self.junction_side,
            self.junction_distance,
        );
        if !junction_badge.is_empty() {
            style::text(
                draw,
                Text {
                    value: &junction_badge,
                    position: [card_x + card_w + 8.0, strip_y + 3.0],
                    size: 17.0,
                    font: Font::Display,
                    color: navi_lavender,
                    anchor: Anchor::LeftTop,
                    border: 1.0,
                    shadow: 1.5,
                    y_offset: 0.0,
                },
            )?;
        }

        // Right-side vertical target & curve speed pills
        let pill_w = 104.0;
        let pill_h = 34.0;
        let pill_x = (f64::from(rect.x)
            + f64::from(rect.width)
            - if share_data { 198.0 } else { 118.0 })
        .trunc();
        let mut pill_y = (f64::from(rect.y) + 46.0).trunc();
        if override_.active || self.debug_speed {
            let (ov_text, ov_lbl, ov_col) = if self.debug_speed {
                ("111".into(), "회전".into(), color(255, 165, 0, 235))
            } else {
                (
                    format!("{:.0}", override_.speed_kph * speed_scale),
                    ko_override_label(&override_.label),
                    match override_.speed_color_mode {
                        2 => color(255, 165, 0, 235),
                        3 => color(199, 125, 255, 235),
                        4 => color(244, 172, 54, 235),
                        _ => color(0, 255, 90, 235),
                    },
                )
            };
            let pill = Rect {
                x: math::float(pill_x),
                y: math::float(pill_y),
                width: math::float(pill_w),
                height: math::float(pill_h),
            };
            draw.rounded_segments(pill, 0.3, 8, color(10, 14, 22, 165), false)?;
            draw.rounded_outline(
                pill,
                RoundedOutline {
                    roundness: 0.3,
                    segments: 8,
                    thickness: 1.5,
                    color: ov_col,
                },
            )?;
            style::text(
                draw,
                Text {
                    value: &ov_lbl,
                    position: [pill_x + 8.0, pill_y + 9.0],
                    size: 15.0,
                    font: Font::Display,
                    color: ov_col,
                    anchor: Anchor::LeftTop,
                    border: 0.0,
                    shadow: 1.0,
                    y_offset: 0.0,
                },
            )?;
            let ov_sz = text_layout::measure(draw, Font::Display, &ov_text, 25.0, 0.0);
            style::text(
                draw,
                Text {
                    value: &ov_text,
                    position: [(pill_x + pill_w - 8.0 - f64::from(ov_sz.x)).trunc(), pill_y + 4.0],
                    size: 25.0,
                    font: Font::Display,
                    color: ov_col,
                    anchor: Anchor::LeftTop,
                    border: 0.5,
                    shadow: 1.5,
                    y_offset: 0.0,
                },
            )?;
            pill_y += 40.0;
        }
        if self.curve_speed.is_finite() && self.curve_speed > 0.0 && self.curve_speed < 250.0 {
            let curve_text = format!("{:.0}", self.curve_speed * speed_scale);
            let curve_lbl = if self.curve_is_ramp { "램프" } else { "커브" };
            let pill = Rect {
                x: math::float(pill_x),
                y: math::float(pill_y),
                width: math::float(pill_w),
                height: math::float(pill_h),
            };
            draw.rounded_segments(pill, 0.3, 8, color(10, 14, 22, 165), false)?;
            draw.rounded_outline(
                pill,
                RoundedOutline {
                    roundness: 0.3,
                    segments: 8,
                    thickness: 1.5,
                    color: navi_lavender,
                },
            )?;
            style::text(
                draw,
                Text {
                    value: curve_lbl,
                    position: [pill_x + 8.0, pill_y + 9.0],
                    size: 15.0,
                    font: Font::Display,
                    color: navi_lavender,
                    anchor: Anchor::LeftTop,
                    border: 0.0,
                    shadow: 1.0,
                    y_offset: 0.0,
                },
            )?;
            let cv_sz = text_layout::measure(draw, Font::Display, &curve_text, 25.0, 0.0);
            style::text(
                draw,
                Text {
                    value: &curve_text,
                    position: [(pill_x + pill_w - 8.0 - f64::from(cv_sz.x)).trunc(), pill_y + 4.0],
                    size: 25.0,
                    font: Font::Display,
                    color: navi_lavender,
                    anchor: Anchor::LeftTop,
                    border: 0.5,
                    shadow: 1.5,
                    y_offset: 0.0,
                },
            )?;
        }
        Ok(())
    }

    pub(super) fn panel(&self, draw: &mut dyn Draw) -> Result<(), Error> {
        if self.clean_hud {
            return self.panel_clean(draw);
        }"""

MICI_SIDE_CLEAN_OLD = """        let messages = self.context.messages.borrow();
        let temps = messages::device_state(&messages.state)?
            .get_cpu_temp_c()
            .map_err(crate::Error::from)?;
        let cpu = if temps.is_empty() {
            "CPU: --".into()
        } else {
            format!(
                "CPU: {:.0}",
                temps.iter().map(f64::from).sum::<f64>() / f64::from(temps.len())
            )
        };
        let ratio = format!(
            "SR: {:.1}",
            messages::live_parameters(&messages.state)?.get_steer_ratio()
        );
        let road = messages::carrot_man(&messages.state)?
            .get_sz_pos_road_name()
            .map_err(crate::Error::from)?
            .to_str()
            .map_err(crate::Error::from)?;
        let font = ((f64::from(wheel.height) * 1.1).trunc() * 0.33)
            .trunc()
            .max(18.0);
        let sizes = [&cpu, &ratio, road]
            .map(|text| text_layout::measure(draw, Font::Medium, text, font, 0.0));
        let gap = (font * 0.15).trunc().max(4.0);
        let total = f64::from(sizes[0].y)
            + gap
            + f64::from(sizes[1].y)
            + if road.is_empty() {
                0.0
            } else {
                gap + f64::from(sizes[2].y)
            };
        let mut line_y = y - total / 2.0;
        for (text, size) in [&cpu, &ratio, road].into_iter().zip(sizes) {
            if !text.is_empty() {
                style::text(
                    draw,
                    Text {
                        value: text,
                        position: [right + 25.0, line_y],
                        size: font,
                        font: Font::Display,
                        color: color(255, 255, 255, 210),
                        anchor: Anchor::LeftTop,
                        border: 1.0,
                        shadow: 8.0,
                        y_offset: 0.0,
                    },
                )?;
                line_y += f64::from(size.y) + gap;
            }
        }"""

MICI_SIDE_CLEAN_NEW = """        let messages = self.context.messages.borrow();
        let temps = messages::device_state(&messages.state)?
            .get_cpu_temp_c()
            .map_err(crate::Error::from)?;
        if self.clean_hud {
            let cpu = if temps.is_empty() {
                "--°C".into()
            } else {
                format!(
                    "{:.0}°C",
                    temps.iter().map(f64::from).sum::<f64>() / f64::from(temps.len())
                )
            };
            let ratio = format!(
                "SR {:.1}",
                messages::live_parameters(&messages.state)?.get_steer_ratio()
            );
            let info_x = right + 10.0;
            let font = 16.0;
            let c_sz = text_layout::measure(draw, Font::Display, &cpu, font, 0.0);
            let s_sz = text_layout::measure(draw, Font::Display, &ratio, font, 0.0);
            let gap = 2.0;
            let base_y = (y - 5.0) - (f64::from(c_sz.y) + gap + f64::from(s_sz.y)) / 2.0;
            for (text, ly) in [(&cpu, base_y), (&ratio, base_y + f64::from(c_sz.y) + gap)] {
                style::text(
                    draw,
                    Text {
                        value: text,
                        position: [info_x, ly],
                        size: font,
                        font: Font::Display,
                        color: color(220, 230, 240, 220),
                        anchor: Anchor::LeftTop,
                        border: 1.0,
                        shadow: 1.5,
                        y_offset: 0.0,
                    },
                )?;
            }
            return Ok(());
        }
        let cpu = if temps.is_empty() {
            "CPU: --".into()
        } else {
            format!(
                "CPU: {:.0}",
                temps.iter().map(f64::from).sum::<f64>() / f64::from(temps.len())
            )
        };
        let ratio = format!(
            "SR: {:.1}",
            messages::live_parameters(&messages.state)?.get_steer_ratio()
        );
        let road = messages::carrot_man(&messages.state)?
            .get_sz_pos_road_name()
            .map_err(crate::Error::from)?
            .to_str()
            .map_err(crate::Error::from)?;
        let font = ((f64::from(wheel.height) * 1.1).trunc() * 0.33)
            .trunc()
            .max(18.0);
        let sizes = [&cpu, &ratio, road]
            .map(|text| text_layout::measure(draw, Font::Medium, text, font, 0.0));
        let gap = (font * 0.15).trunc().max(4.0);
        let total = f64::from(sizes[0].y)
            + gap
            + f64::from(sizes[1].y)
            + if road.is_empty() {
                0.0
            } else {
                gap + f64::from(sizes[2].y)
            };
        let mut line_y = y - total / 2.0;
        for (text, size) in [&cpu, &ratio, road].into_iter().zip(sizes) {
            if !text.is_empty() {
                style::text(
                    draw,
                    Text {
                        value: text,
                        position: [right + 25.0, line_y],
                        size: font,
                        font: Font::Display,
                        color: color(255, 255, 255, 210),
                        anchor: Anchor::LeftTop,
                        border: 1.0,
                        shadow: 8.0,
                        y_offset: 0.0,
                    },
                )?;
                line_y += f64::from(size.y) + gap;
            }
        }"""

PATCH_OPS = [
    ("opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc", DBC_4DC_OLD, DBC_4DC_NEW, "dbc_gen_4dc"),
    ("opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc", DBC_4DC_OLD, DBC_4DC_NEW, "dbc_main_4dc"),
    ("opendbc_repo/opendbc/car/car.capnp", CAPNP_OLD, CAPNP_NEW, "car_capnp_fields"),
    ("openpilot/common/params_keys.h", PARAMS_KEYS_OLD, PARAMS_KEYS_NEW, "params_keys_21"),
    ("rust/crates/card/src/brands/hyundai/ccnc_display.rs", CCNC_OLD, CCNC_NEW, "ccnc_ioniq5n"),
    ("rust/crates/card/src/brands/hyundai/controller_hud.rs", CARD_HUD_DASHED_OLD, CARD_HUD_DASHED_NEW, "card_hud_dashed"),
    ("rust/crates/card/src/brands/hyundai/controller_fd.rs", CARD_FD_RADAR_OLD, CARD_FD_RADAR_NEW, "card_fd_radar"),
    ("rust/crates/card/src/brands/hyundai/parser_inputs.rs", PARSER_4DC_OLD, PARSER_4DC_NEW, "parser_4dc"),
    ("rust/crates/card/src/brands/hyundai/monitor.rs", MONITOR_4DC_OLD, MONITOR_4DC_NEW, "monitor_4dc"),
    ("rust/crates/card/src/brands/hyundai/state_canfd.rs", CANFD_BSD_OLD, CANFD_BSD_NEW, "canfd_left_bsd"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_BATCH_FN_OLD, STATE_NAV_BATCH_FN_NEW, "snav_batch_fn"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_STRUCT_OLD, STATE_NAV_STRUCT_NEW, "snav_struct"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_TS_OLD, STATE_NAV_TS_NEW, "snav_ts"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_INPUT_OLD, STATE_NAV_INPUT_NEW, "snav_input"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_INPUT_TS_OLD, STATE_NAV_INPUT_TS_NEW, "snav_input_ts"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_DATA_OLD, STATE_NAV_DATA_NEW, "snav_data"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_DATA_TS_OLD, STATE_NAV_DATA_TS_NEW, "snav_data_ts"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_DATA_SIZE_OLD, STATE_NAV_DATA_SIZE_NEW, "snav_data_sz"),
    ("rust/crates/card/src/brands/hyundai/state_navigation.rs", STATE_NAV_EMIT_OLD, STATE_NAV_EMIT_NEW, "snav_emit"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_INPUT_OLD, NAV_MOD_INPUT_NEW, "nmod_input"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_TS_OLD, NAV_MOD_TS_NEW, "nmod_ts"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_TEST_OLD, NAV_MOD_TEST_NEW, "nmod_test"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_TEST_TS_OLD, NAV_MOD_TEST_TS_NEW, "nmod_test_ts"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_PADDING_TEST_OLD, NAV_MOD_PADDING_TEST_NEW, "nmod_pad_test"),
    ("rust/crates/card/src/brands/hyundai/navigation/mod.rs", NAV_MOD_MAJOR_TESTS_OLD, NAV_MOD_MAJOR_TESTS_NEW, "nmod_major_tests"),
    ("rust/crates/card/src/brands/hyundai/navigation/profile.rs", PROF_ROUTE_OLD, PROF_ROUTE_NEW, "prof_route"),
    ("rust/crates/card/src/brands/hyundai/navigation/profile.rs", PROF_EXPIRE_OLD, PROF_EXPIRE_NEW, "prof_expire"),
    ("rust/crates/card/src/brands/hyundai/navigation/events.rs", EVENTS_RAMP_OLD, EVENTS_RAMP_NEW, "events_ramp_turns"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_CONFIG_OLD, CURVE_CONFIG_NEW, "curve_cfg"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_OUT_OLD, CURVE_OUT_NEW, "curve_out"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_CLEAR_OLD, CURVE_CLEAR_NEW, "curve_turns_engine"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_UPDATE_WRAP_OLD, CURVE_UPDATE_WRAP_NEW, "curve_wrap"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_OUT_FN_OLD, CURVE_OUT_FN_NEW, "curve_out_fn"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_NO_EARLY_RET_OLD, CURVE_NO_EARLY_RET_NEW, "curve_no_ret"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_RAMP_PROMO_OLD, CURVE_RAMP_PROMO_NEW, "curve_ramp_promo"),
    ("rust/crates/card/src/brands/hyundai/navigation/curve.rs", CURVE_RETURN_TURN_OLD, CURVE_RETURN_TURN_NEW, "curve_ret_turn"),
    ("rust/crates/card/src/brands/hyundai/kick.rs", KICK_REQ_OLD, KICK_REQ_NEW, "kick_req"),
    ("rust/crates/card/src/brands/hyundai/kick.rs", KICK_RENEW_OLD, KICK_RENEW_NEW, "kick_renew"),
    ("rust/crates/card/src/brands/hyundai/kick.rs", KICK_PERM_OLD, KICK_PERM_NEW, "kick_perm"),
    ("rust/crates/carrot-man/src/serv/types.rs", CM_TYPES_OLD, CM_TYPES_NEW, "cm_types"),
    ("rust/crates/carrot-man/src/native/bus.rs", CM_BUS_OLD, CM_BUS_NEW, "cm_bus"),
    ("rust/crates/carrot-man/src/native/bus.rs", CM_BUS_MODEL_OLD, CM_BUS_MODEL_NEW, "cm_bus_model"),
    ("rust/crates/carrot-man/src/serv/settings.rs", CM_SETTINGS_DEF_OLD, CM_SETTINGS_DEF_NEW, "cm_set_def"),
    ("rust/crates/carrot-man/src/serv/settings.rs", CM_SETTINGS_FIELDS_OLD, CM_SETTINGS_FIELDS_NEW, "cm_set_fields"),
    ("rust/crates/carrot-man/src/serv/settings.rs", CM_SETTINGS_READ_OLD, CM_SETTINGS_READ_NEW, "cm_set_read"),
    ("rust/crates/carrot-man/src/serv/mod.rs", CM_SERV_MOD_FIELDS_OLD, CM_SERV_MOD_FIELDS_NEW, "cm_mod_fields"),
    ("rust/crates/carrot-man/src/serv/mod.rs", CM_SERV_MOD_INIT_OLD, CM_SERV_MOD_INIT_NEW, "cm_mod_init"),
    ("rust/crates/carrot-man/src/serv/turn.rs", CM_TURN_OLD, CM_TURN_NEW, "cm_early_turn"),
    ("rust/crates/carrot-man/src/serv/turn.rs", CM_TURN_SHIFT_OLD, CM_TURN_SHIFT_NEW, "cm_turn_shift"),
    ("rust/crates/carrot-man/src/serv/turn.rs", CM_TURN_FORK_DIST_OLD, CM_TURN_FORK_DIST_NEW, "cm_fork_dist"),
    ("rust/crates/carrot-man/src/serv/turn.rs", CM_TURN_MAJOR2_TEST_OLD, CM_TURN_MAJOR2_TEST_NEW, "cm_turn_major2_test"),
    ("rust/crates/carrot-man/src/serv/tick.rs", CM_TICK_PURE_CAN_OLD, CM_TICK_PURE_CAN_NEW, "cm_tick_reset"),
    ("rust/crates/carrot-man/src/serv/tick.rs", CM_TICK_PURE_CAN_INJECT_OLD, CM_TICK_PURE_CAN_INJECT_NEW, "cm_tick_inject"),
    ("rust/crates/carrot-man/src/serv/tick.rs", CM_TICK_FORK_CAP_OLD, CM_TICK_FORK_CAP_NEW, "cm_tick_fcap"),
    ("rust/crates/blink/src/tbt.rs", BLINK_TBT_CAR_OLD, BLINK_TBT_CAR_NEW, "blink_tbt_car"),
    ("rust/crates/blink/src/tbt.rs", BLINK_TBT_GAP_OLD, BLINK_TBT_GAP_NEW, "blink_tbt_gap_overtake"),
    ("rust/crates/blink/src/tbt.rs", BLINK_TBT_CAND_OLD, BLINK_TBT_CAND_NEW, "blink_tbt_cand"),
    ("rust/crates/blink/src/tbt.rs", BLINK_TBT_INPUT_OLD, BLINK_TBT_INPUT_NEW, "blink_tbt_input"),
    ("rust/crates/blink/src/tbt.rs", BLINK_TBT_UPDATE_OLD, BLINK_TBT_UPDATE_NEW, "blink_tbt_update"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_TBT_TEST_CAR_OLD, BLINK_TBT_TEST_CAR_NEW, "blink_tbt_test_car"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_TBT_TEST_IN_OLD, BLINK_TBT_TEST_IN_NEW, "blink_tbt_test_in"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_TBT_TEST_EDGE_OLD, BLINK_TBT_TEST_EDGE_NEW, "blink_tbt_test_edge"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_TBT_TEST_NEW_OLD, BLINK_TBT_TEST_NEW_NEW, "blink_tbt_test_new"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_MAJOR6_TEST_OLD, BLINK_MAJOR6_TEST_NEW, "blink_major6_test"),
    ("rust/crates/blink/src/tbt_tests.rs", BLINK_V12_TESTS_OLD, BLINK_V12_TESTS_NEW, "blink_v12_tests"),
    ("rust/crates/blink/src/observed.rs", BLINK_OBS_META_OLD, BLINK_OBS_META_NEW, "blink_obs_meta"),
    ("rust/crates/blink/src/observed.rs", BLINK_OBS_LS_OLD, BLINK_OBS_LS_NEW, "blink_obs_ls"),
    ("rust/crates/blink/src/snapshot.rs", BLINK_SNAP_OLD, BLINK_SNAP_NEW, "blink_snap"),
    ("rust/crates/blink/src/snapshot.rs", BLINK_SNAP_META_OLD, BLINK_SNAP_META_NEW, "blink_snap_meta"),
    ("rust/crates/blink/src/display.rs", BLINK_DISP_IN_OLD, BLINK_DISP_IN_NEW, "blink_disp_in"),
    ("rust/crates/blink/src/display.rs", BLINK_DISP_TBT_OLD, BLINK_DISP_TBT_NEW, "blink_disp_tbt"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_IMP_OLD, BLINK_SRC_IMP_NEW, "blink_src_imp"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_STRUCT_OLD, BLINK_SRC_STRUCT_NEW, "blink_src_struct"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_NEW_OLD, BLINK_SRC_NEW_NEW, "blink_src_new"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_LANE_REQ_OLD, BLINK_SRC_LANE_REQ_NEW, "blink_src_lreq"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_HW_OLD, BLINK_SRC_HW_NEW, "blink_src_hw"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_FC_GATE_OLD, BLINK_SRC_FC_GATE_NEW, "blink_src_fc_gate"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_FC_OLD, BLINK_SRC_FC_NEW, "blink_src_fc"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_TBT_IN_OLD, BLINK_SRC_TBT_IN_NEW, "blink_src_tbt_in"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_LS_OLD, BLINK_SRC_LS_NEW, "blink_src_ls"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_OVERTAKE_OLD, BLINK_SRC_OVERTAKE_NEW, "blink_src_overtake"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_DISP_OLD, BLINK_SRC_DISP_NEW, "blink_src_disp"),
    ("rust/crates/blink/src/source.rs", BLINK_SRC_LANE_MATCH_OLD, BLINK_SRC_LANE_MATCH_NEW, "blink_src_lmatch"),
    ("rust/crates/drivingd/src/indicator.rs", DRV_IND_FN_OLD, DRV_IND_FN_NEW, "drv_ind_fn"),
    ("rust/crates/drivingd/src/indicator.rs", DRV_IND_CALL_OLD, DRV_IND_CALL_NEW, "drv_ind_call"),
    ("rust/crates/drivingd/src/indicator.rs", DRV_IND_RET_OLD, DRV_IND_RET_NEW, "drv_ind_ret"),
    ("rust/crates/drivingd/src/parameters.rs", DRV_PARAM_CFG_OLD, DRV_PARAM_CFG_NEW, "drv_param_t4b"),
    ("rust/crates/desire/src/types.rs", DESIRE_CFG_OLD, DESIRE_CFG_NEW, "desire_cfg_t4b"),
    ("rust/crates/desire/src/types.rs", DESIRE_TYPES_OLD, DESIRE_TYPES_NEW, "desire_types"),
    ("rust/crates/desire/src/helper.rs", DESIRE_HELPER_FIELD_OLD, DESIRE_HELPER_FIELD_NEW, "dh_field"),
    ("rust/crates/desire/src/helper.rs", DESIRE_HELPER_INIT_OLD, DESIRE_HELPER_INIT_NEW, "dh_init"),
    ("rust/crates/desire/src/helper.rs", DH_T4B_FIELD_OLD, DH_T4B_FIELD_NEW, "dh_t4b_field"),
    ("rust/crates/desire/src/helper.rs", DH_T4B_INIT_OLD, DH_T4B_INIT_NEW, "dh_t4b_init"),
    ("rust/crates/desire/src/helper.rs", DESIRE_HELPER_SET_OLD, DESIRE_HELPER_SET_NEW, "dh_set"),
    ("rust/crates/desire/src/helper.rs", DESIRE_HELPER_REQ_OLD, DESIRE_HELPER_REQ_NEW, "dh_req"),
    ("rust/crates/desire/src/helper.rs", DESIRE_HELPER_INP_OLD, DESIRE_HELPER_INP_NEW, "dh_inp"),
    ("rust/crates/desire/src/helper.rs", DH_T4B_BLOCKED_OLD, DH_T4B_BLOCKED_NEW, "dh_t4b_blocked"),
    ("rust/crates/desire/src/helper.rs", DH_TBT_LANE_CLAMP_OLD, DH_TBT_LANE_CLAMP_NEW, "dh_tbt_lane_clamp"),
    ("rust/crates/desire/src/helper.rs", DH_T4B_LOGIC_OLD, DH_T4B_LOGIC_NEW, "dh_t4b_logic"),
    ("rust/crates/desire/src/helper.rs", DH_MAJOR5_TEST_OLD, DH_MAJOR5_TEST_NEW, "dh_major5_test"),
    ("rust/crates/controlsd/src/controller.rs", CTRLSD_HSSR_OLD, CTRLSD_HSSR_NEW, "ctrlsd_hssr"),
    ("rust/crates/ui-core/src/indicator_display.rs", UICORE_IND_ORIGIN_OLD, UICORE_IND_ORIGIN_NEW, "uicore_ind_origin"),
    ("rust/crates/ui-core/src/indicator_display.rs", UICORE_IND_LINES_OLD, UICORE_IND_LINES_NEW, "uicore_ind_lines"),
    ("rust/crates/ui-application/src/indicator_display.rs", UI_IND_ORIGIN_OLD, UI_IND_ORIGIN_NEW, "ui_ind_origin"),
    ("rust/crates/ui-application/src/indicator_display.rs", UI_IND_LINES_OLD, UI_IND_LINES_NEW, "ui_ind_lines"),
    ("rust/crates/ui-application/src/indicator_display.rs", UI_IND_TEST_OLD, UI_IND_TEST_NEW, "ui_ind_test"),
    ("rust/crates/ui-application/src/mici/onroad/model_renderer/mod.rs", MICI_MR_MOD_OLD, MICI_MR_MOD_NEW, "mici_mr_mod"),
    ("rust/crates/ui-application/src/mici/onroad/model_renderer/mod.rs", MICI_MR_PAINT_OLD, MICI_MR_PAINT_NEW, "mici_mr_paint"),
    ("rust/crates/ui-application/src/mici/onroad/model_renderer/drawing.rs", MICI_MR_BUSLANE_OLD, MICI_MR_BUSLANE_NEW, "mici_mr_buslane"),
    ("rust/crates/ui-application/src/mici/onroad/model_renderer/drawing.rs", MICI_MR_DRAW_OLD, MICI_MR_DRAW_NEW, "mici_mr_draw"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_KEY_OLD, MICI_HUD_KEY_NEW, "mici_hud_key"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_FIELDS_OLD, MICI_HUD_FIELDS_NEW, "mici_hud_fields"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_INIT_OLD, MICI_HUD_INIT_NEW, "mici_hud_init"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_ANIM_OLD, MICI_HUD_ANIM_NEW, "mici_hud_anim"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_UPD_RESET_OLD, MICI_HUD_UPD_RESET_NEW, "mici_hud_upd_reset"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_UPD_SET_OLD, MICI_HUD_UPD_SET_NEW, "mici_hud_upd_set"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_KEY_VAL_OLD, MICI_HUD_KEY_VAL_NEW, "mici_hud_key_val"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer.rs", MICI_HUD_IND_DRAW_OLD, MICI_HUD_IND_DRAW_NEW, "mici_hud_ind_draw"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer/panel.rs", MICI_PANEL_CLEAN_OLD, MICI_PANEL_CLEAN_NEW, "mici_panel_clean"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer/panel.rs", MICI_HUD_PILL_OLD, MICI_HUD_PILL_NEW, "mici_hud_pill"),
    ("rust/crates/ui-application/src/mici/onroad/hud/renderer/side.rs", MICI_SIDE_CLEAN_OLD, MICI_SIDE_CLEAN_NEW, "mici_side_clean"),
]


def patch_carrot_settings_json(root: Path, check: bool):
    rel = "openpilot/selfdrive/carrot_settings.json"
    fp = root / rel
    if not fp.exists():
        print(f"[FAIL] missing file: {rel}")
        return 0, 0, 1, None
    orig = fp.read_text(encoding="utf-8")
    data = json.loads(orig)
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
    patch_names = {item["name"] for item in PATCH_SETTING_PARAMS}
    seen_patch = set()
    deduped = []
    for p in params:
        nm = p.get("name")
        if nm and nm.startswith("PatchCan") and nm not in patch_names:
            changed = True
            continue
        if nm in patch_names:
            if nm in seen_patch:
                changed = True
                continue
            seen_patch.add(nm)
        deduped.append(p)
    if len(deduped) != len(params):
        params[:] = deduped

    by_name = {p.get("name"): idx for idx, p in enumerate(params) if p.get("name")}
    for item in PATCH_SETTING_PARAMS:
        nm = item["name"]
        if nm not in by_name:
            params.append(item)
            by_name[nm] = len(params) - 1
            changed = True
        elif params[by_name[nm]] != item:
            params[by_name[nm]] = item
            changed = True

    all_names = [p.get("name") for p in params if p.get("name")]
    if len(all_names) != len(set(all_names)):
        dups = sorted({n for n in all_names if all_names.count(n) > 1})
        print(f"[FAIL] duplicate param names in {rel}: {dups}")
        return 0, 0, 1, None

    if not changed:
        if check:
            print(f"[ALREADY] carrot_settings_patch_exp ({rel})")
        return 0, 1, 0, None
    if check:
        print(f"[READY]   carrot_settings_patch_exp ({rel})")
    return 1, 0, 0, (fp, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def sync_installed_dbc(root: Path):
    src = root / "opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc"
    dst_dir = root / "rust/bin/radarcan-dbc"
    if src.is_file() and dst_dir.is_dir():
        tmp = dst_dir / ".hyundai_canfd_generated.dbc.tmp"
        dst = dst_dir / "hyundai_canfd_generated.dbc"
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/data/openpilot")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)

    if args.revert:
        subprocess.run(["git", "-C", str(root), "checkout", "--"] + PATCHED_FILES, check=True)
        sync_installed_dbc(root)
        print(f"Reverted {len(PATCHED_FILES)} files cleanly.")
        return 0

    # Group ops by file and verify every single op atomically before writing
    by_file = {}
    for rel, old, new, label in PATCH_OPS:
        by_file.setdefault(rel, []).append((old, new, label))

    pending_writes = {}
    applied = already = failed = 0
    for rel, ops in by_file.items():
        fp = root / rel
        if not fp.exists():
            print(f"[FAIL] missing file: {rel}")
            failed += 1
            continue
        txt = fp.read_text(encoding="utf-8")
        orig = txt
        for old, new, label in ops:
            if new in txt:
                already += 1
                if args.check:
                    print(f"[ALREADY] {label} ({rel})")
            elif old in txt:
                cnt = txt.count(old)
                if cnt != 1:
                    print(f"[FAIL] non-unique anchor ({cnt}x): {label} ({rel})")
                    failed += 1
                    continue
                txt = txt.replace(old, new, 1)
                applied += 1
                if args.check:
                    print(f"[READY]   {label} ({rel})")
            else:
                print(f"[FAIL] anchor not found: {label} ({rel})")
                failed += 1
        if txt != orig:
            pending_writes[fp] = txt

    sa, sal, sf, sw = patch_carrot_settings_json(root, args.check)
    applied += sa
    already += sal
    failed += sf
    if sw is not None:
        pending_writes[sw[0]] = sw[1]

    if failed:
        print(f"\nSUMMARY: {applied} ready, {already} already, {failed} FAILED (no files written).")
        return 1

    if not args.check:
        for fp, content in pending_writes.items():
            fp.write_text(content, encoding="utf-8", newline="\n")
        sync_installed_dbc(root)
        print(f"Applied {PATCH_VERSION}: {applied} ops applied, {already} already, {len(pending_writes)} files updated.")
    else:
        print(f"Check {PATCH_VERSION}: {applied} ready, {already} already, 0 failed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
