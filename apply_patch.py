"""
Ioniq 5 N (2024, ccNC CAN-FD) Pure-CAN Highway NOO, 5-Gate Safe Auto-LC & UX Patch
for CarrotPilot (ajouatom/openpilot carrot-wip).

v8.6 Upgrades (same upstream commit ebd5b1a5):
  - MODE FADE (controlsd.py, new setting PatchCanModeFade, default 5 = 0.5 s, 0 = off):
      * Lane mode and laneless driving want different steering angles. At every change of the mode the target jumped (12/27 drive: up to
        19 degrees of the wheel, several times in one ramp). Now the difference at the change is kept and goes to zero within the time.
      * Simulated on 438 recorded changes at 22-60 km/h: largest jump 18.9 -> 9.7 degrees, at most 5 cm further in or out than before.
      * Not above 60 km/h (the jumps are small there and a late ramp costs room), not with a turn signal, not during a lane change or turn
        and not while the driver steers or the command is near the torque limit: a running fade ends within 0.2 to 0.5 s, a new one does not
        start. 0 is exactly the v8.5 steering.
  - MODERN WEB PAGE (settings, launcher, new file scripts/ioniq5n_patch_worker.sh; the web package of upstream is not touched):
      * The tab PATCH_EXP has a page "패치 업데이트": PatchCanPull = 1 fetches the newest patch and shows the result in the same item.
      * The lane-centre hint is shown as a list of values (PatchCanCenterShown), because that page shows numbers only.
      * After an update from that page the patch is put back by itself. If it does not fit, the update is undone and the page says so.
      * A copy of the patch settings is kept on the device and lost ones are put back at the start.
      * CarrotUiRenderer defaults to 0: "reset settings" no longer switches to the road screen without the patch.

v8.5 Upgrades (upstream carrot-wip a0672fb0 -> ebd5b1a5, 72 commits; no driving code of the patch is changed):
  - dispatcher.py: upstream changed the line that lets one Git job run at a time (git_reset_repo_preview); the patch follows it.
  - car.capnp: upstream now uses @150 (parallaxCrossingTrackId), so the 4 fields of the patch moved from @150-@153 to @151-@154.
  - Upstream switches every device once to a new road screen and a new web page (CarrotUiRenderer and CarrotWebMode = 1). Neither
    contains the patch: keep both at 0 to have the road screen of v8.4 and the web tab PATCH_EXP.

v8.4 Upgrades (same upstream commit a0672fb0; display only, no driving code is changed):
  - THE WHOLE DISPLAY (augmented_road_view.py, confidence_ball.py): with the clean HUD the camera picture reaches the right edge.
    The black column (60 of 536 units) is gone; the ball keeps its place, size and colours and lies behind the texts.
    With PatchCanCleanMiciHud off, or with an OBD dongle (its rows need the column), the road view is the one of v8.3.
  - VALUES ON THE COMMA SCREEN (new file ui/mici/patch_display.py, hooks in hud_renderer.py):
      * Tiles between the speed card and the right edge of the road view show up to five values: position in the lane, recommended PathOffset, steering torque,
        time gap to the car ahead (real / wanted) and the state of the next fork ("취소됨" after a driver cancel).
      * Every value has its own switch (PatchCanHudLane, PatchCanHudOffset, PatchCanHudTorque, PatchCanHudGap, PatchCanHudFork,
        default ON). All of them are on one page of their own in the Carrot web: settings > 패치(실험) > 화면 표시 항목.
      * The tiles belong to the clean HUD (PatchCanCleanMiciHud) and make room for alerts.

v8.3 Upgrades (same upstream commit a0672fb0; 12/25 drive logs: curves):
  - CURVE CENTRE (lateral_planner.py, new setting PatchCanCurveCenter, default ON):
      * The lane planner has to know how far the camera swings outwards while the car turns (metres per rad/s of yaw rate).
        It used 1.8 - 0.0029 v^2, which is 1.2 m at 50 km/h, 0.4 m at 80 km/h and 0 from 90 km/h on. Measured on 5 sets of
        drive logs: 1.7 m, 1.4 m and 0.5-0.9 m. Now 1.85 - 0.0013 v^2. The old value steered the car 5-8 cm to the inside.
        Simulated on recorded curves together with PathOffset 4: median distance from the lane centre 7.6 -> 3.3 cm (12/25 drives)
        and 10.0 -> 5.6 cm (older drives). Straights stay the same. Only lane mode is affected, not driving without lane lines.
      * OFF is exactly the v8.2 behaviour; the switch works while driving (within 0.5 s).

v8.2 Upgrades (same upstream commit a0672fb0; 12/24 drive logs: camera braking, red-light stops, K-model, lane centre):
  - CAMERA BRAKING (carrot_serv.py, only the car's own navigation cameras):
      * Above the target speed curve the car now asks for the even braking that is needed over the distance left, instead of
        braking hard at the end. The speed target is never below the old one, so it never brakes earlier or harder.
        The later a camera is seen, the more it gets the old, stronger braking: from 1.0 m/s^2 needed on, fully at 1.6 m/s^2.
        Simulated: average strongest braking on 24 recorded approaches -0.64 -> -0.51 m/s^2; never faster at the camera.
        AutoNaviSpeedCtrlEnd belongs at 10 (with 7, the interim value for v8.1, most of the effect is gone).
  - RED LIGHT WITHOUT A LEAD CAR (carrot_functions.py):
      * With 30-80 m to go the model's stop point lies 12-20 m too far. Between 20 and 80 km/h the final stop target is pulled in
        by up to 10.6 %, fading out towards 10 m, so the car brakes earlier and less hard at the end. All stop states, the 10 m
        dead reckoning and the lead matching see the same values as before. Not used with a radar lead or a stop by the driver.
        Simulated on recorded stops: -2.9 -> -2.3, -2.0 -> -1.8, -2.9 -> -2.5, -3.6 -> -3.1 m/s^2, stopping up to 0.9 m earlier.
        A wrongly detected red costs at most 3.2 km/h more (79 recorded cases, mostly 0).
  - K-MODEL (cheddar_model.py):
      * The K-model needs longer than the allowed 0.15 s for its first frame on this device, and modeld restarted every 5 s
        for the whole drive. Now CD210 takes over for the rest of that boot. Scarab is not affected.
  - LANE CENTRE HINT (lateral_planner.py, new setting PatchCanCenterHint, display only):
      * Measures on straights in lane mode how far the car sits from the lane centre and shows the value to enter for PathOffset.
        It never changes the steering. Nothing is shown before 10 minutes of usable driving; a new CameraYawTrimDeg starts anew.
  - PATCH PULL (dispatcher.py): the old patch is taken out by its own script, which knows every file it changed.
  - INSTALL NOTE: run the previous patch with --revert first. The script refuses a tree that still carries an older patch.

v8.1 Upgrades (carrot-wip a0672fb0 rebase + 12/2x drive-log steering wobble fix):
  - UPSTREAM SYNC (a0672fb0, 115 commits after 30e69c65):
      * car.capnp: upstream took CarState @149 (parallaxAutoState). Patch fields use the next free ordinals.
      * controlsd.py: patch re-anchored around upstream's Parallax steering branch.
  - STEERING WOBBLE / CORNERING:
      * controlsd.py: S-curve curvature filter (PatchCanSmoothSteerCurve) removed, upstream filter restored.
        A NaN/inf target holds the last curvature for 0.5 s, then lateral control is off until the target is finite.
        Lateral control is also off on a frame whose measured curvature or speed is not finite.
      * latcontrol_torque.py: tanh friction unchanged (stock friction moves wheel wobble by only 0-3% in simulation).
  - NAVIGATION SPEED / OVERTAKE:
      * carrot_serv.py: the 0x4B9 map limit is no longer used as road limit. An old 100 km/h value stayed for kilometres
        and raised the set speed (65 -> 100 in a 60 zone) when the car reported no limit. The last car limit is kept.
      * carrot_serv.py: the corner-exit release no longer lifts the curve speed when the next curve bends the other way.
      * blink_tbt.py / blink_source.py: auto overtake needs cruise on, also stops for the car's own route exits, and
        starts its waiting time again after a driver input.
  - LANE CHANGE / TURN (desire_helper.py, blink_tbt.py):
      * The low-speed sharp-turn promotion starts only while the driver steers towards the blinker.
      * An automatic left lane change always needs a lit turn signal.
      * Upstream's blind-spot/front check before an automatic turn also covers a turn released by the patch's own gates,
        and never holds back a turn the driver already steers into.
      * After the driver counter-steers during a navigation lane change, the same route point does not start it again.
      * A second automatic lane change waits for its own turn signal instead of starting on the last blink of the first.
      * The signalled lane change also needs fresh lane-line data, no earlier exit and no driver cancel.
      * An automatic turn that was held back does not start after the turn point.
      * The turn signal stays on until an automatic lane change ends, also after a touch, gas, brake or route change.
  - WEB / DISPLAY:
      * git pull fails visibly, and keeps the patch settings, when the patch does not fit the new upstream version.
      * The clean HUD shows a curve speed once, not twice.
  - INSTALL NOTE: run the previous patch with --revert first. The script refuses a tree that still carries another version.

v7.4 Upgrades (carrot-wip 960874fd rebase w/ Tesla #620 restored + 12/11 189-seg 117.61 km log fixes):
  - UPSTREAM SYNC (960874fd, pristine origin/carrot-wip with Tesla Gen2 #620 restored):
      * Rebase desire_helper.py anchors cleanly onto upstream PR #622 (0bf62edd, AtcPreLaneChange
        removal) & fc3d9d14 (countersteer cancel of executing ATC lane change) + a5350e34 / 4f5d82ff.
  - REAL-DRIVE LANE-RECOGNITION & TURN FIXES (from 00000495..00000497, 189 segs / 117.61 km):
      * [L1] carstate.py (ret.naviMotorway): Populate ret.naviMotorway = bool(_hda_ext and _lc_ext == 1)
        from fresh 0x4A3/0x364 LinkClass == 1 so signal_road_policy.confirmed_highway() and
        blink_source.py recognize Ioniq 5 N highways (2,000 m horizon) instead of clamping to 350 m
        and deadlocking DesireHelper in preLaneChange ("우측 차선이 안전한지 확인") for 25-43 s
        (495--21, 497--34).
      * [T2-v7.4] desire_helper.py & carrot_serv.py (Wide-Intersection Turn Entry & <=50 m Pocket Guard):
        - Restrict carrot_serv.py dashed-pocket unlatch to xDistToTurn > 50.0 m so intersection mouth
          dashed paint at 45 m (497--126 +20.2s) never flips turn left/right back to atc left/right.
        - Widen desire_helper.py vision corner-flare cap from 34 m -> 44 m (keeping strict real-corner
          thresholds: re1_8 >= 5.5 & delta >= 2.2 Right / re0_8 <= -7.0 & delta >= 2.5 Left) plus
          physical turn-entry trigger (td <= 44 m & same-dir |steer| >= 25 deg), fixing late turn
          opening at 40-43 m on wide intersections (497--124, 497--126) while still blocking EP#17 noise.
      * [T4b-v7.4] desire_helper.py (Low-Speed <30 km/h Manual Sharp-Turn Promotion):
        - Promote _manual_driver_enabled sharp turns (v < 30 km/h, same-dir |steer| >= 45 deg) to
          session-latched "turn" from off/preLaneChange/laneChangeStarting (not only laneChangeStarting),
          eliminating opposite-sign steering resistance at 14-16 km/h (497--124 +7.4..8.5s).

v7.3 Upgrades (Gemini 4 Carbon high v7.2 audit MAJOR-1/MAJOR-2 + MINOR-1/MINOR-2 fixes):
  - MAJOR-1 (desire_helper.py — [T4b] Session-Latched Manual Sharp-Turn Promotion):
      * Session-latch _manual_turn_promo_dir under _manual_driver_enabled (excluding TBT auto-LC) so
        manual sharp turns (< 30 km/h, |steer| >= 50 deg in blinker direction) stay latched in
        maneuver_type="turn" across Frame N+1..exit instead of reverting to lane_change/none, while
        clearing unconditionally on blinker off, disengage, turn_disable_count > 0, or v_ego >= 40 km/h.
  - MINOR-2 (carrot_serv.py — Back-to-Back Turn Reset Hygiene):
      * Guard _post_turn_cleared in get_effective_curve_lower_limit with _unwind_turn_type match and
        xDistToTurn <= min(45.0, _unwind_turn_last_td + 15.0), and tighten same-direction dogleg reset
        jump from +20.0 m -> +15.0 m (eliminating 1-frame 0.10 s floor lag).

v7.2 Upgrades (carrot-wip dfcb8ec0 rebase w/o Tesla #620 + 12/11 83-seg 20.97 km real-drive turn fixes):
  - UPSTREAM SYNC (dfcb8ec0, excluding non-Ioniq5N Tesla Gen2 #620):
      * Update desire_helper.py DH_TBT_ADMIT anchor for upstream 1aebc9dc (self.tbt_lane_input) so
        ATC-initiated TBT auto-LC plays the lane-change speech while manual/Bluetooth stays silent.
      * Benefits from upstream 94c18aa7 (selfdrived CPU core 6 — fixes startup commIssueAvgFreq),
        dfcb8ec0 (5s route turn preview), 6da07a15/b03fa205 (configured camera/bump curves), and
        3efb002e (card/hyundai phase timing). (Upstream Bosch MRRevo14F #618 d76101f7 applies only
        to legacy non-CAN-FD Hyundai/Kia cars and is a strict runtime no-op on CAN-FD Ioniq 5 N.)
  - REAL-DRIVE LEFT/RIGHT TURN FIXES (from 00000491..00000494, 37 engaged turn episodes):
      * [T1] desire_helper.py (_confirmed_outer_lane): Require an actual drivable outer lane
        (side.lane_available or abs(roadEdge[0]) >= 3.3 m) so dashed curb/shoulder paint (RL=10,
        re1=+1.9..2.4 m in EP#15/EP#18) never blocks turnRight/turnLeft completely.
      * [T2] desire_helper.py (Hybrid Turn Gate & TurnPulse): Tighten vision corner-flare opening
        to td <= 34 m & (re1_8 - re1_0 >= 2.0, re1_8 >= 5.5 m Right / re0_8 <= -7.0 m Left) with
        max(26.0, v*1.5) fallback to eliminate 39-41 m early curb-dive (EP#02/EP#11/EP#17); refine
        TurnPulse to refresh every 3.5 s (0.15 s / 3 frames) + standstill-launch refresh ONLY while
        still straight (|steer| < 20 deg, yaw < 15 deg) to eliminate 6.5 s model stalls (EP#17/EP#25).
      * [T3] desire_helper.py (turn_done): Add gentle/wide-turn completion branch (peak >= 55 deg,
        yaw >= 38 deg, unwound <= 25 deg, 1s future yaw rate < 4 deg/s for 0.45 s) so wide left
        turns & roundabout exits (EP#01/EP#14/EP#21/EP#26/EP#27) release promptly instead of holding
        until td = -33 m.
      * [T4a] carrot_serv.py (Apex-Unwind & Post-Turn Release): Relax Apex-Unwind to peak >= 55 deg,
        <= 85% peak, yr15 < 0.80*yr5, and release hda_atc/atc/vturn immediately once turn_done finishes
        (desire==none, |steer| <= 35 deg after >= 55 deg turn peak) for crisp exit acceleration.
      * [T4b] desire_helper.py (Manual Sharp-Turn Promotion): When driver_enabled is in
        laneChangeStarting and steers >= 50 deg in blinker direction at < 30 km/h (EP#34), promote
        immediately from lane_change to turn so manual 90-deg turns never stall in laneChangeRight.

v7.1 Upgrades (Gemini 4 Carbon high v7.0 audit MAJOR-1/MAJOR-2 + MINOR-2/MINOR-3 fixes):
  - MAJOR-1 (carstate.py): Synchronize NOO highway/arterial fork lifecycle, 0x4B4/0x4A3 liveness,
    same-batch 0x4B9 recalc/padding resets, unguided MPP (rattr & 0x08 == 0) drops, and explicit 0x2A3
    TBT isolation directly with upstream self.navi_turn (NaviTurn); guard noo_exit_armed with
    patchCanAtcEnable, hda_fresh, ret.vehicleNaviTurnSource != 1, not explicit_tbt_seen, and tr.path.
  - MINOR-2 (apply_patch.py): Self-heal direct in-place upgrades without --revert by pruning removed
    v6.x PatchCan* keys from params_keys.h and carrot_settings.json.
  - MINOR-3 (carrot_serv.py & README.md): Reset _patch_dashed_since when _tl_is_dashed and not
    _early_latched; align README.md parameter list to the exact 19 retained PatchCan* controls.

v7.0 Upgrades (carrot-wip f8c42651 rebase & major de-duplication after upstream ADASIS v2 adoption):
  - REMOVED (now natively handled by upstream carrot-wip f8c42651):
      * 0x4B9 all-FF legacy padding ignore (upstream b428e03f).
      * Custom 0x4BF vl_all burst stub loop (upstream 13ff4306 _vehicle_navi_stub_batch + enforce_size).
      * Custom ADASIS v2 city left/right turn parser & -25 m intersection hold (upstream 34c677ef NaviTurn +
        c3e50706 + VehicleNaviRouteDrive=1 now handle 45..135 deg city turns, -35 m / 8 s hold, 600 s route,
        strict STUB_PATH_INDEX == self.path, and compound U-turn/roundabout rejection natively).
      * Obsolete/redundant params & car.capnp fields: PatchCanCityTurnEnable, PatchCanTurnMinAngle,
        PatchCanDestStopEnable, vehicleNaviTurnAngle, vehicleNaviTurnNextInfo, vehicleNaviDestDistance.
      * Duplicate carrot_serv xTurnInfo/xDistToTurn overwrite (upstream _apply_vehicle_navi_tbt is now the
        single source of truth when VehicleNaviRouteDrive=1).
  - KEPT & STREAMLINED (unique Ioniq 5 N value-add not in upstream):
      * car.capnp slimmed to 4 fields (@142..@145, coexisting with upstream vehicleNaviTurnSource @141).
      * carstate.py NOO fork supplement (LinkClass 1/2/3 highway IC/JC exits + LinkClass 5 gentle arterial
        forks 28..44 deg + 0x4DC ramp curvature), strictly honoring STUB_PATH_INDEX == vehicleNaviCurvePathIndex
        and running AFTER upstream NaviTurn in _update_vehicle_navi_events without ever overwriting explicit
        0x2A3 TBT or upstream city turns.
      * All verified v4..v6.3 features: L+R 5-gate TBT auto-LC, AutoOvertakeBlinker, early 85-110 m turn
        blinker w/ 0.30 s dashed pocket unlatch, 90-deg turn timing + PR #608 turn_done + exit accel,
        symmetric L/R TBT HUD, Clean mici HUD & lane colors, ccNC cluster dashed lanes & radar fill, HS SR.

v6.3 Upgrades (claude-opus-5-5 high cross-audit MAJOR-1 + Minor #1/#2 fixes):
  - MAJOR-1 (carrot_serv.py): Use safe getattr(self, "atcType", "none") & getattr(self, "autoCurveSpeedLowerLimit", 30)
    in get_effective_curve_lower_limit so calling vturn_speed before the first update_navi (e.g. carrot_man
    onroad startup/restart) never raises AttributeError or triggers a commIssue crash loop.
  - MINOR #1 (carrot_serv.py): Keep in_turn active in get_effective_curve_lower_limit while xDistToTurn <= 0
    and _unwind_prev_abs > 65 deg even if modelV2.meta.desire momentarily drops (e.g. TurnPulse).
  - MINOR #2 (carrot_serv.py): Debounce dashed turn-pocket unlatch by 0.30 s (time.monotonic()) when
    _early_latched is True so 1-2 frame 21<->10 lane-line flicker between 43..85 m does not toggle atcType.

v6.2 Upgrades (Gemini 4 Carbon high re-audit MAJOR-1b fix — Late-Opening Dedicated Turn Pocket Unlatch):
  - MAJOR-1b (carrot_serv.py): Always inspect carState target-side lane line even when _early_latched is True;
    when a dedicated 50-85 m left/right turn pocket opens with a white/blue dashed line (10/15/30/35) after
    ego crossed 85-110 m beside a yellow median (21) or solid curb (11), clear _early_latched and cap
    start_turn_dist <= 43 m so atcType returns to 'atc left'/'atc right' and enters the pocket seamlessly.

v6.1 Upgrades (Gemini 4 Carbon high zero-trust audit fixes — 1 Critical + 3 Major + 1 Minor):
  - CRITICAL-1 (carstate.py): Pass link_class=link_class into CarState._emit_vehicle_navi_curve (both
    promoted-curve and normal call sites, default link_class=0) to fix 100 Hz card NameError on curves.
  - MAJOR-1 (carrot_serv.py, desire_helper.py): Gate early 85-110 m turn blinker expansion strictly to when
    ego is already in the target outermost/innermost lane (not dashed & no adjacent same-direction lane) with
    115 m hysteresis latch under braking so TbtBlinker/pure-ATC turn-pocket lane changes are never aborted or
    blocked; extend _atc_wrong_lane_turn down to > 8 km/h whenever a confirmed outer painted lane exists.
  - MAJOR-2 (desire_helper.py): Gate _turn_yaw_accum on vEgo > 0.3 m/s and prefer physical IMU carstate.yawRate
    so stationary red-light / pedestrian-yield stops never integrate phantom planned yaw and drop turns mid-corner.
  - MAJOR-3 (carrot_serv.py): Guard get_effective_curve_lower_limit _past_turn_node release with
    _unwind_prev_abs <= 65 deg so vturn floor does not jump mid-apex at full steering lock when xDistToTurn <= 0.
  - MINOR-1 (apply_patch.py): Fix REVERT_EXTRA_REL_FILES path to openpilot/selfdrive/carrot/signal_road_policy.py.

v6.0 Upgrades (carrot-wip 40d6e529 rebase + 2026-12-08 log 0000048d/0000048e fixes):
  - UPSTREAM 40d6e529 RECONCILIATION:
      * Rebase car.capnp custom fields to @141..@147 (preserving upstream @133..@140 EV4/PV5 TBT fields),
        guard Ioniq 5 N ADASIS output so upstream 0x2A3 (VehicleNaviRouteDrive=1) is never overwritten, and
        keep conflicting upstream toggles OFF by default (VehicleNaviRouteDrive=0, AtcPreLaneChange=0) while
        retaining Ioniq 5 N pure-CAN PatchCanAtcEnable=1 / PatchCanLeftAtcAutoLc=1 (both toggleable).
      * Drop custom signal_road_policy.py overwrite (upstream natively ships navi_motorway + carState.naviMotorway).
      * Preserve upstream tbt_signal.py bluetooth_lane_direction(), atc_gap.py target_front_clear(), and
        blink_source.py stock_atc_settings / removed-spas signature.
  - FIX #4 (Early Intersection Turn Blinker 85-110 m — carrot_serv.py):
      * Extend update_auto_turn start_turn_dist for xTurnInfo in (1, 2) to min(110, max(85, v_ego * 5.0)) m
        so physical SPAS turn indicator & voice prompt fire ~5 s ahead while desire_helper keeps steering
        turn desire gated separately until intersection corner entry.
  - FIX #5 (90-Degree Turn Trajectory & PR #608 turn_done Hold — desire_helper.py):
      * Tune hybrid pure-CAN turn desire gate fallback to 30 m (R) / 29 m (L) (1.6 s speed scaling) with
        130 m reset threshold.
      * Port upstream PR #608 turn_done logic: hold turnLeft/turnRight past 60 deg accumulated yaw until
        1 s-ahead planned yaw rate drops below max(40% current, 5 deg/s) (exit lane lined up) or 150 deg cap.
  - FIX #6 (Crisp Post-Turn Acceleration — carrot_serv.py):
      * Gate get_effective_curve_lower_limit strictly to 0 < xDistToTurn <= 45 m (release at xDistToTurn <= 0 m)
        and release vturn/atc/hda_atc exit drag once past the turn node or during apex-unwind.

v5.0 Upgrades (from post-v4.9 drive logs 00000485-0000048b, HUD photo audit & Gemini 4 Carbon high design audit):
  - DESIGN A (Symmetric L/R TBT Indicator Banner & Non-Overlapping Comma 4 mici HUD — blink_display.py,
    indicator_display.py, blink_source.py, blink_tbt.py, hud_renderer.py):
      * Fix blink_display.py & indicator_display.py hardcoded 'TBT 우측'/'우측 BSD 감지' on left turns:
        resolve side dynamically with safe getattr/default guards, pass front_clear_left from blink_source.py,
        render 'TBT 차선' and side-specific '좌측/우측 BSD 감지' without breaking unit-test mocks.
      * Clear stationary (< 10 km/h) TBT prepare banner spam at traffic lights in blink_tbt.py (reason='idle').
      * Relocate Comma 4 mici (476x240 content rect) indicator banner to non-overlapping (x=96, y=66, w=254,
        size=15) band (with share_data & ShowDateTime==1 guards) in hud_renderer.py.
  - DESIGN B (Fix Intersection Turn Non-Deceleration — carrot_serv.py, carrot_man.py):
      * Cleanly release gas_override_speed when accelerator pedal is lifted for dynamic turn/curve sources
        ("atc", "atc2", "vturn", "route", "hda_curve", "hda_ramp") while keeping static "road" floor untouched.
      * Add CarrotServ.get_effective_curve_lower_limit(sm) and apply in BOTH carrot_man.py (vturn_speed) and
        carrot_serv.py (vturn/route), lowering the 45 kph floor to AutoTurnControlSpeedTurn strictly during
        intersection turns (atcType in turn left/right OR modelV2.meta.desire in turnLeft/turnRight).
      * Add signed apex-unwind deceleration release (peak >= 60 deg, <= 80% peak, >= 15 deg, non-increasing
        |steer|, same-sign falling future yaw rate) on "atc" (xDistToTurn <= 25 m) and "vturn" ONLY (never "atc2").
  - DESIGN C (90-Degree Turn Trajectory Timing & TurnPulse — desire_helper.py):
      * Add latched hybrid pure-CAN turn desire gate (_atc_turn_gate_open) calibrated to Ioniq 5 N ADASIS
        0x4BF intersection-center distance (26 m Right / 25 m Left guaranteed near-node fallback OR vision
        road-edge corner flare within 44 m Right / 40 m Left) to stop premature 40-50 m curb/centerline cut-in.
      * Add 2-frame (0.10 s) TurnPulse every 5.5 s AFTER auto_turn_signal / _update_auto_signal (before
        return self.desire), gated on yaw < 35 deg, |steer| < 45 deg, v_ego > 0.5 m/s so long-queued turns
        keep sharp model turn intention without dropping autoTurnSignal or twitching mid-apex.

v4.7 Upgrades (High-Speed SteerRatio Multiplier — SteerRatioHighSpeedRate):
  - FEATURE #9 (고속 SR 배율 — SteerRatioHighSpeedRate, 50~150%, default 100%):
      * Add persistent INT parameter SteerRatioHighSpeedRate in openpilot/common/params_keys.h and expose it
        in carrot_settings.json under Steering Feel (조향감 / STEER_FEEL) right below SteerRatioRate.
      * In openpilot/selfdrive/controls/lib/steer_ratio.py & controlsd.py, linearly interpolate the SR
        multiplier from 1.0x at <= 40 km/h to (SteerRatioHighSpeedRate/100)x at >= 150 km/h (e.g., 120% ->
        1.1x at 95 km/h, 1.2x at 150 km/h; 100% = no change), improving high-speed straight stability while
        preserving low-speed (< 40 km/h) 90-degree turn responsiveness and 100% test compatibility.

v4.6 Upgrades (from Dec 4 Night 44.32 km / 44-segment 00000484 real-world road-test analysis):
  - FIX #1 (Highway Exit Deceleration Lane & LC=2 Expressway Merge — blink_tbt.py, blink_source.py, carrot_serv.py):
      * Extend LinkClass==2 (Korean expressways / IC-JC connectors) fork lane-change horizon to 1,000 m
        (while keeping traffic-light suspension strictly LinkClass==1 only) and arterial turns (xTurnInfo 1/2)
        to >= 350 m so multi-lane cars reach the proper turn lane well before the intersection.
      * Fix highway exit deceleration lane rejection at night (00000484--32): relax far-outer roadEdge fallback
        from 3.2 m -> 2.65 m (exit lanes measure 2.83..3.04 m with low guardrail lp[3]), relax taper laneWidth
        from 2.5 m -> 2.35 m (exit taper measures 2.40..2.48 m), and add 0.20 s geometry-only flicker grace
        during CONFIRM_SEC while keeping BSD/rear/dashed/front-radar hard safety gates 100% strict.
  - FIX #2 (Prevent Permanent TbtBlinker Deadlock & Wrong-Lane Pure-ATC Turn — blink_tbt.py, desire_helper.py):
      * Distinguish explicit driver refusal (opposite blinker / manual cancel -> hard cancel for the route)
        from momentary steering wheel touch (steeringPressed -> auto re-arm to idle after 4.0 s hands-free),
        fixing permanent cancellation across SEG 1, SEG 10, and SEG 12.
      * Guard pure-ATC turnLeft/turnRight from firing when still separated from the turn lane by an open
        adjacent dashed travel lane at > 35 km/h (SEG 10 wrong-lane 61 km/h turnLeft).
  - FIX #3 (Prevent Premature Mid-Turn Dropout on 90-Degree Arterial Turns — desire_helper.py):
      * Raise _check_desire_state turn-end steering angle threshold from 80 deg -> 125 deg with 0.35 s
        unwinding confirmation (orientation_rate_future < orientation_rate * 0.65), eliminating premature
        mid-turn desire=none dropouts observed on SEG 6, 36, 39, and 41.

v4.5.1 Hotfix (Fix Comma 4 mici UI Onroad Crash — SubMaster KeyError: 0):
  - FIX #1 (mici/onroad/model_renderer.py):
      * cereal.messaging.SubMaster implements __getitem__ without __contains__, so `"controlsState" in sm`
        fell back to sequence indexing (sm[0] -> KeyError: 0) on the first onroad render frame, causing
        repeated UI crashes (~13s loop) & selfdrived alertDebug commIssue when connected to the car.
      * Replace `"controlsState" in _sm_m` / `"controlsState" in sm` with
        `getattr(_sm_m, "valid", {}).get("controlsState", False)` and
        `getattr(sm, "valid", {}).get("controlsState", False)`.

v4.5 Upgrades (Cluster & HUD Radar Surround Vehicle Enhancement — 3-Mode Safe Backup):
  - FEATURE #8 (CCNC_0x162 / ADRV_0x1ea 6-Slot Radar Object Fill with OFF/Auto/ON Backup):
      * Add live-tunable PatchCanClusterRadarObjects (0: OFF stock backup, 1: Auto fallback fill [default],
        2: ON radar priority) in params_keys.h & carrot_settings.json (22nd PatchCan* param, live refresh 1s).
      * In hyundaicanfd.py, enrich empty/missed LF/RF (up to 120 m, positive OEM lateral magnitude [1.3..4.5 m])
        and FF_ALT (2nd vehicle ahead in center lane, up to 150 m) slots from openpilot radarState
        (leadLeft/leadsLeft, leadRight/leadsRight, leadTwo/leadsCenter) while preserving stock vehicle types
        in Auto mode and guaranteeing 100% stock pass-through when set to OFF (0).

v4.4 Upgrades (Comma 4 mici Lane vs Laneless Visual Color Distinction):
  - FEATURE #7 (Comma 4 mici Lane vs Laneless Driving Path Color & Mode Pill):
      * In mici/onroad/model_renderer.py, distinguish active Lane Mode (controlsState.activeLaneLine=True)
        with a vivid Cyan-Blue driving path gradient (Ice-Blue when coasting/no-throttle) vs Laneless Mode
        in classic Neon Green (Light Gray when coasting), while preserving experimental-mode heatmap and
        invalidating the OverlayLayer cache immediately on mode transitions.
      * In mici/onroad/hud_renderer.py (Clean HUD), display a compact color-coded mode pill ("레인모드"
        cyan-blue / "레인리스" green; muted gray while disengaged) cleanly above the bottom-left speed card
        with zero AABB overlap.

v4.3 Upgrades (from Dec 4 PM 138.10 km / 198-segment real-world road-test analysis):
  - FIX #1 (Highway 2,000 m Auto-Blinker Heartbeat Trap — signal_road_policy.py):
      * On Comma 4 without an external phone nav app, carrot_navi daemon still publishes empty heartbeats
        (alive=True, valid=True, connected=False, sessionId='', roadCategoryValid=False), which bypassed the
        v4.2 LinkClass==1 fallback and clamped highway TBT auto-blinker to 500 m (stuck in preLaneChange for
        40-60s). Now fall back to carState.vehicleNaviLinkClass == 1 whenever carrotNavi is disconnected or
        omits a fresh valid roadCategory.
  - FIX #2 (Outer Lane-Line Flicker Resetting TBT Confirm Timer — tools/jetlink/blink_tbt.py):
      * Relax far-outer adjacent lane prob (laneLineProbs[0]/[3]) from hard > 0.50 to > 0.25 (or >= 3.2 m
        roadEdge clearance at indices 0,4,8) while keeping crossing-line prob > 0.50, roadEdge >= 2.5 m,
        laneChangeAvailable, 2.5 < laneWidth < 5.0, BSD/rear-15m, and dashed codes (10, 15, 30, 35) strict.
        Eliminates 0.2s CONFIRM_SEC resets observed on 0000047f--35.
  - FIX #3 (Suppress Phantom Pre-Lane-Change Arrow When Already in Last/Solid Lane — desire_helper.py):
      * Suppress pure-ATC preLaneChange arrow & "check lane" alert while already in the target outermost/
        innermost lane (_is_last_lane) or bounded by a solid/yellow line (not in (10, 15, 30, 35)) in
        off/preLaneChange states; immediately re-arms when a dashed exit lane opens, without affecting manual
        driver blinkers, turns, or active in-progress lane changes.
      * Tune physical blinker pre-signal lead from 1.2s -> 1.0s (still >= 1.0s / 3 visible flashes).
  - FIX #4 (Highway Fork Entry Speed Default):
      * Raise PatchCanNooForkMaxSpeed default from 70 -> 80 km/h for smoother highway traffic flow.

v4.2 Upgrades (from Dec 4 real-world road-test 0000047c analysis + Cluster/HUD & C4 UI):
  - FIX #1 (Eliminate Phantom Braking on Straight Roads):
      * Remove 0x4BA ptype=16 (v0=3,v1=11) -> xTurnInfo=7 destination stop trigger (proven to be an ADASIS
        road zone attribute causing -1.70 m/s^2 phantom braking at 75 km/h 8km before arrival); default
        PatchCanDestStopEnable = 0.
      * Default PatchCanNonHighwayCurve = 0 (freeway/IC only), and when manually enabled on LinkClass=5
        arterials, ignore gentle >55 km/h sweeps so straight multi-lane arterials never phantom-brake.
  - FIX #2 (Ioniq 5 N Real Dashed Lane-Line Encoding 10/30 vs 15/35):
      * Real Ioniq 5 N CAM_0x362 emits 10 (white dashed) / 30 (blue dashed) rather than 15 / 35; update
        desire_helper.py & blink_tbt.py dashed-line admission to (10, 15, 30, 35) while keeping all solid
        (11/12/14/31/34) and yellow (2x) lines 100% blocked.
  - FEATURE #5 (OEM Cluster & HUD + Comma 4 Lane-Line Type Display):
      * Add CAR.HYUNDAI_IONIQ_5_N to hyundaicanfd.py NON_DBC_CLUSTER_VALUE_CARS / DASHED_LANE_CARS and, under
        PatchCanClusterDashedLine=1 (default 1), distinguish 10 (green dashed), 8 (white dashed), 2 (white solid),
        and 4 (yellow/BSD orange solid) on both the OEM cluster and windshield HUD (CcncClusterDisplay=1).
      * Render blue bus-lane markings (3x) in sky-blue in mici/onroad/model_renderer.py.
  - FEATURE #6 (Clean Comma 4 mici HUD without wavy speed_bg):
      * Gated by PatchCanCleanMiciHud=1 (default 1), remove images/speed_bg.png wavy background, align current/SET
        speed + gear/gap/vNAVI into a clean bottom-left card, stack target/curve pills cleanly on the right
        above DM FACE, reduce debug text shadow blur, and display a live [L / R] lane-type badge at top-right.
  - Settings UI: Expand 5th tab "패치(실험)" to 4 subgroups / 21 live-tunable controls.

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
import os
import py_compile
import re
import shutil
import subprocess
from pathlib import Path

PATCH_VERSION = "2026.12.27-ioniq5n-v8.6"
DEFAULT_PATCH_REPO_URL = "https://github.com/Golgory/carrot-ioniq5n-patch.git"
DEFAULT_PATCH_DIR = "/data/carrot_patch"

REVERT_EXTRA_REL_FILES = [
    "opendbc_repo/opendbc/dbc/hyundai_canfd_corner_radar_180_generated.dbc",
    "opendbc_repo/opendbc/dbc/hyundai_canfd_corner_radar_235_generated.dbc",
    "openpilot/selfdrive/carrot/signal_road_policy.py",
]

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
    "opendbc_repo/opendbc/car/hyundai/hyundaicanfd.py",
    "openpilot/selfdrive/carrot/carrot_serv.py",
    "openpilot/selfdrive/carrot/carrot_functions.py",
    "openpilot/selfdrive/carrot/carrot_man.py",
    "openpilot/common/tbt_signal.py",
    "openpilot/common/indicator_display.py",
    "openpilot/selfdrive/controls/lib/desire_lib/atc_gap.py",
    "openpilot/selfdrive/controls/lib/desire_lib/side_state.py",
    "openpilot/selfdrive/car/hyundai_kick.py",
    "openpilot/selfdrive/controls/lib/desire_helper.py",
    "tools/jetlink/blink_tbt.py",
    "tools/jetlink/blink_source.py",
    "tools/jetlink/blink_display.py",
    "openpilot/selfdrive/controls/lib/lateral_planner.py",
    "openpilot/selfdrive/controls/lib/steer_ratio.py",
    "openpilot/selfdrive/controls/lib/latcontrol_torque.py",
    "openpilot/selfdrive/controls/controlsd.py",
    "openpilot/selfdrive/modeld/cheddar_model.py",
    "openpilot/selfdrive/ui/mici/onroad/hud_renderer.py",
    "openpilot/selfdrive/ui/mici/onroad/model_renderer.py",
    "openpilot/selfdrive/ui/mici/onroad/augmented_road_view.py",
    "openpilot/selfdrive/ui/mici/onroad/confidence_ball.py",
    "launch_chffrplus.sh",
]

# Files that upstream does not have. --revert deletes them.
PATCH_PULL_REL = "openpilot/selfdrive/carrot/web/js/patch_pull.js"
PATCH_DISPLAY_REL = "openpilot/selfdrive/ui/mici/patch_display.py"

# ---------------------------------------------------------------------------
# 1. DBC addition: 0x4DC (1244) — 0x4C1 dropped in v7.5 (0 consumers across 245 km)
# ---------------------------------------------------------------------------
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
# 2. car.capnp additions: four CarState fields on the next free ordinals after upstream's last one
# ---------------------------------------------------------------------------
CAPNP_FIELDS = (
    ("vehicleNaviTurnNextLanes", "UInt8", "[IONIQ5N_V80] lane count of target road from 0x4BF/0x4B9"),
    ("vehicleNaviSegmentSpeedLimit", "Float32", "segment speed limit from 0x4B9 byte3 upper 5 bits, kph"),
    ("tbtLeftRearBlocked", "Bool", "[IONIQ5N_V4] Left OEM BSD + 0x162/0x1EA rear 15m block"),
    ("vehicleNaviLinkClass", "UInt8", "[IONIQ5N_V4] Fresh HDA_INFO_4A3 LinkClass (1=highway, 2=IC, 3=JC, 5=arterial)"),
)

# ---------------------------------------------------------------------------
# 3. params_keys.h additions (33: 31 settings on the page, the text and the data of the lane-centre hint)
# ---------------------------------------------------------------------------
PARAMS_KEYS_ANCHOR = '    {"VehicleNaviJunctionAssist", {PERSISTENT, BOOL, "0"}},'
PARAMS_KEYS_ADD = """    {"PatchCanAtcEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanLeftAtcAutoLc", {PERSISTENT, BOOL, "1"}},
    {"PatchCanArterialForkAngle", {PERSISTENT, INT, "28"}},
    {"PatchCanLowSpeedManualTurn", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHighwayNooEnable", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHwExitLcDist", {PERSISTENT, INT, "2000"}},
    {"PatchCanRamp4dcEnable", {PERSISTENT, BOOL, "1"}},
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
    {"PatchCanTanhFrictionScale", {PERSISTENT, INT, "25"}},
    {"PatchCanClusterDashedLine", {PERSISTENT, BOOL, "1"}},
    {"PatchCanClusterRadarObjects", {PERSISTENT, INT, "1"}},
    {"PatchCanClusterRadarMaxDist", {PERSISTENT, INT, "60"}},
    {"PatchCanCleanMiciHud", {PERSISTENT, BOOL, "1"}},
    {"PatchCanCenterHint", {PERSISTENT, STRING, "0"}},
    {"PatchCanCenterData", {PERSISTENT, JSON}},
    {"PatchCanCurveCenter", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHudLane", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHudOffset", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHudTorque", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHudGap", {PERSISTENT, BOOL, "1"}},
    {"PatchCanHudFork", {PERSISTENT, BOOL, "1"}},
    {"PatchCanModeFade", {PERSISTENT, INT, "5"}},
    {"PatchCanCenterShown", {PERSISTENT, INT, "0"}},
    {"PatchCanPull", {PERSISTENT, INT, "0"}},"""

# ---------------------------------------------------------------------------
# 4. carrot_settings.json: Dedicated "패치(실험)" (PATCH_EXP) tab for ALL 24 personal controls
# ---------------------------------------------------------------------------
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
                    "ko": "차선변경 안전거리·클러스터 차선·콤마 UI 정돈",
                    "en": "Safe Gap, Cluster Lanes & Comma HUD",
                    "zh": "变道间距、仪表车道线与屏显整理",
                    "params": [
                        "PatchCanSideSafeGapSec",
                        "PatchCanNonHighwayCurve",
                        "PatchCanDistOffsetM",
                        "SteerRatioHighSpeedRate",
                        "PatchCanTanhFrictionScale",
                        "PatchCanClusterDashedLine",
                        "PatchCanClusterRadarObjects",
                        "PatchCanClusterRadarMaxDist",
                        "PatchCanCleanMiciHud",
                    ],
                },
                {
                    "id": "PATCH_CAN_CURVE_FADE",
                    "ko": "레인 모드 전환",
                    "en": "Lane mode changes",
                    "zh": "车道模式切换",
                    "params": ["PatchCanModeFade"],
                },
            ],
        },
        {
            "id": "PATCH_CAN_CENTER",
            "ko": "차로 중앙 추천값",
            "en": "Lane Centre Hint",
            "zh": "车道居中建议值",
            "groups": [
                {
                    "id": "PATCH_CAN_CENTER_CORE",
                    "ko": "보기 전용·조향에 영향 없음",
                    "en": "Read only, no effect on steering",
                    "zh": "仅显示，不影响转向",
                    "params": ["PatchCanCenterShown"],
                },
                {
                    "id": "PATCH_CAN_CENTER_CURVE",
                    "ko": "커브 안쪽 쏠림 보정",
                    "en": "Curve centring",
                    "zh": "弯道居中修正",
                    "params": ["PatchCanCurveCenter"],
                },
            ],
        },
        {
            "id": "PATCH_CAN_UPDATE",
            "ko": "패치 업데이트",
            "en": "Patch Update",
            "zh": "补丁更新",
            "groups": [
                {
                    "id": "PATCH_CAN_UPDATE_CORE",
                    "ko": "받기와 결과",
                    "en": "Get it, result",
                    "zh": "获取与结果",
                    "params": ["PatchCanPull"],
                }
            ],
        },
        {
            "id": "PATCH_CAN_DISPLAY",
            "ko": "화면 표시 항목",
            "en": "Values on the Screen",
            "zh": "画面显示项目",
            "groups": [
                {
                    "id": "PATCH_CAN_DISPLAY_VALUES",
                    "ko": "주행 화면에 표시할 값",
                    "en": "Values on the road screen",
                    "zh": "行驶画面显示的数值",
                    "params": [
                        "PatchCanHudLane",
                        "PatchCanHudOffset",
                        "PatchCanHudTorque",
                        "PatchCanHudGap",
                        "PatchCanHudFork",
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
        "descr": "업스트림 순정 내비 ATC(vNAVI 경로주행)에 더해 아이오닉 5 N 고속도로 IC/JC 분기(2km 차선변경)·국도 완만 분기·0x4DC 램프 곡률 보강 (외부 내비 연결 시 외부 내비 자동 우선)",
        "etitle": "Stock CAN NOO & Fork Extension",
        "edescr": "Supplements upstream stock ADASIS city turns (VehicleNaviRouteDrive) with Ioniq 5 N highway IC/JC exits, gentle arterial forks, and 0x4DC ramp curvature.",
        "ctitle": "原车CAN NOO与分流增强",
        "cdescr": "在原版市区转向基础上补充高速IC/JC分流、国道分流与0x4DC匝道曲率。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanLeftAtcAutoLc",
        "title": "좌회전·좌측 분기 자동 차선변경 및 깜박이",
        "descr": "좌회전(xTurnInfo=1) 및 좌측 분기(xTurnInfo=3)에서도 5중 안전게이트(백색 점선·좌측 BSD·0x162/0x1EA 좌후방 15m·속도연동 좌전방 레이더·1.0초 깜박이 예고) 통과 시 자동 차선변경 수행",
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
        "descr": "국도·간선도로(LinkClass=5)에서 Y자 갈림길을 분기(fork left/right)로 인식할 최소 각도 (실주행 검증 28° 오탐 0건)",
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
        "descr": "30km/h 미만 저속에서 운전자 수동 깜박이 + 핸들 45° 이상 조향 시 차선변경 대신 교차로 회전(turnLeft/turnRight)으로 세션 유지해 회전 중 풀림 방지",
        "etitle": "Low-Speed Manual Sharp Turn Latch (<30 km/h)",
        "edescr": "Promotes driver-blinker turns below 30 km/h with >=45 deg steering angle to latched Turn desire so sharp manual turns hold smoothly.",
        "ctitle": "低速手动打灯急转自动保持(<30km/h)",
        "cdescr": "30km/h以下手动打转向灯且方向盘转角>=45°时保持转向意图，防止弯中回正。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHighwayNooEnable",
        "title": "고속도로 IC/JC 자동 분기 (NOO)",
        "descr": "고속도로 본선(LinkClass=1) 주행 중 주경로(0x4BF 0xA9)가 JC/IC 램프(FOW=3,5,7)로 진입할 때만 분기(fork left/right) 발동 (직진 통과 IC 자동 무시)",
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
        "descr": "고속도로 본선(LinkClass=1)에서 IC/JC 분기까지 이 거리 이내 진입 시 진출 차로로 사전 이동 (감속은 600m 이내에서만 시작)",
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
        "descr": "아이오닉 5 N 전용 고속도로 램프 곡률(0x4DC, path_index=9) 활성화로 급커브 IC/JC 선제 감속 (직진 통과 IC 자동 차단)",
        "etitle": "Ioniq 5 N Dedicated Ramp Curvature (0x4DC)",
        "edescr": "Enables the Ioniq 5 N 0x4DC (path=9) highway ramp curvature parser for pre-emptive IC/JC slowdown.",
        "ctitle": "启用Ioniq 5 N专用匝道曲率(0x4DC)",
        "cdescr": "启用0x4DC(path=9)匝道曲率解析，实现高速急弯匝道提前减速。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "SteerRatioHighSpeedRate",
        "title": "고속 SR 배율(100)",
        "descr": "40km/h 이상부터 150km/h까지 선형적으로 SR 배율 적용\n(100: 변화 없음, 예: 120 → 95km/h 1.1배, 150km/h 1.2배)\n아이오닉 5 N은 100 권장: 100보다 크면 고속 커브에서 더 안쪽으로 조향합니다.",
        "etitle": "High-Speed SR Ratio(100)",
        "edescr": "Linearly apply SR multiplier from 40 km/h to 150 km/h\n(100: no change, e.g. 120 -> 1.1x at 95 km/h, 1.2x at 150 km/h)\nKeep 100 on the Ioniq 5 N: above 100 it steers further inside in fast curves.",
        "ctitle": "高速 SR 倍率(100)",
        "cdescr": "从 40km/h 到 150km/h 线性应用 SR 倍率\n(100: 无变化，例: 120 → 95km/h 1.1倍，150km/h 1.2倍)\nIoniq 5 N 建议保持 100: 大于 100 时高速弯道会更靠内侧。",
        "min": 50, "max": 150, "default": 100, "unit": 1,
        "display_unit": "percent",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanTanhFrictionScale",
        "title": "직선 미세조향 억제 tanh 비선형 마찰(25)",
        "descr": "0점 부근 직선 마찰·오차 램프를 C∞ tanh S-커브와 소프트 데드존으로 대체해 직선 미세조향 및 0점 스냅 완화 (0: OFF 순정, 기본 25=0.25m/s², 클수록 0점 부근이 더 부드러움)",
        "etitle": "Tanh Nonlinear Friction & Center Softening",
        "edescr": "Replaces the linear zero-crossing friction ramp with a smooth tanh S-curve and soft micro-deadzone (x0.01 m/s^2, 0: OFF, default 25 = 0.25 m/s^2) to eliminate straight-road micro-steering.",
        "ctitle": "直行微调抑制 tanh 非线性摩擦",
        "cdescr": "用平滑tanh S曲线与软死区替代零点线性摩擦斜坡，消除直行微调与顿挫(0: 关, 默认25=0.25m/s²)。",
        "min": 0, "max": 100, "default": 25, "unit": 5,
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanNooArmDist",
        "title": "고속도로 램프 커브 선제 감속 거리(600m)",
        "descr": "고속도로 IC/JC 분기 지점 기준 이 거리 이내 진입 시 0x4DC 램프 커브 감속 준비(Arm) (분기 속도는 순정 VehicleNaviAtcHighwaySpeed 사용)",
        "etitle": "Highway Ramp Curve Arm Distance (m)",
        "edescr": "Distance ahead of a highway exit where 0x4DC ramp curvature slowdown is armed (fork speed uses upstream VehicleNaviAtcHighwaySpeed).",
        "ctitle": "高速匝道弯道预备减速距离(m)",
        "cdescr": "距离高速分流出口此距离内提前预备0x4DC匝道曲率减速。",
        "min": 300, "max": 1000, "default": 600, "unit": 50, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAutoOvertakeEnable",
        "title": "고속도로 안전 자동 추월 (5중 게이트)",
        "descr": "고속도로 본선(LinkClass=1) 저속 앞차 감지 시 5중 게이트(좌측 백색 점선·좌BSD·0x162/0x1EA 좌후방 15m·좌전방 속도비례 여유·SPAS 좌측 깜박이 1.0초 예고) 통과 시 안전 추월 및 분기 2km 이내 자동 금지 (크루즈 작동 중에만 동작, CanfdBlinkerKick=1, AutoBlinkerControl=2 필요)",
        "etitle": "Highway Safe Auto Overtake (5-Gate)",
        "edescr": "Automatically overtakes slow lead vehicles on highways while cruise is on, after passing 5 safety gates and a 1.0s SPAS pre-signal. Vetoed within fork block distance.",
        "ctitle": "高速安全自动超车(5重门禁)",
        "cdescr": "高速主线遇慢车时通过5重安全门禁并提前1.0秒开启左转向灯安全超车；分流前2km自动禁用。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle", "risk": "high",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanAutoOvertakeReturn",
        "title": "추월 완료 후 우측 차로 안전 자동 복귀",
        "descr": "자동 추월 완료 후(최소 6초 경과) 우측 5중 안전게이트(백색 점선·우BSD·우후방 15m·우전방 속도비례 여유·우측 깜박이 1.0초 예고) 통과 시 원래 차로로 복귀",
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
        "descr": "현재 차량 속도가 이 값 이상일 때만 고속도로 자동 추월 허용 (정체 구간 잦은 차선변경 방지)",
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
        "descr": "크루즈 설정 속도 대비 앞차가 이 값 이상 느린 상태가 4초 이상 지속될 때만 자동 추월 검토",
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
        "descr": "고속도로 IC/JC 분기 또는 회전까지 남은 거리가 이 값 이하일 때 자동 추월 금지 및 진출 차로 이동 우선",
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
        "descr": "ATC/NOO/자동추월 차선변경 시 옆 차로 전방 차량과 확보할 최소 안전거리 계수(x0.1초, 기본 9=0.9초: 60km/h 최소 15m · 100km/h 최소 25m 미만 차단)",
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
        "descr": "기본 OFF(0)는 고속도로·IC(LinkClass 1,2)에서만 순정 커브 감속 작동, ON(1) 시 국도·간선(LinkClass=5) 55km/h 이하 급커브만 제한 허용",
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
        "descr": "2km 전방 수신 0x4BF 오프셋 적분 오차 미세 보정 (양수(+) 조기 시작, 음수(-) 지연 시작)",
        "etitle": "Stock CAN Turn Distance Trim (m)",
        "edescr": "Fine-tunes the 0x4BF turn distance countdown. Positive triggers earlier; negative triggers closer.",
        "ctitle": "原车CAN转向距离微调(m)",
        "cdescr": "微调0x4BF转向剩余距离。正值提前触发，负值延后触发。",
        "min": -30, "max": 30, "default": 0, "unit": 5, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanClusterDashedLine",
        "title": "클러스터·HUD 차선 종류(점선·실선) 구분 표시",
        "descr": "아이오닉 5 N 순정 클러스터 및 HUD(CcncClusterDisplay=1)에 백색·초록 점선(8/10), 백색 실선(2), 황색선·후측방 경고 주황 실선(4) 구분 표시",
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
        "descr": "순정 클러스터·HUD(CCNC_0x162) 빈 전방2번(FF_ALT) 및 좌/우전방(LF/RF) 슬롯을 레이더(최대 120~150m)로 보강 (0: OFF 순정 백업, 1: Auto 빈 슬롯만 보강·권장, 2: ON 레이더 우선 최대 표시, 재부팅 없이 1초 내 반영)",
        "etitle": "Cluster & HUD Radar Surround Objects",
        "edescr": "Enriches CCNC_0x162 FF_ALT & LF/RF cluster/HUD slots using openpilot radar tracks (0: OFF stock backup, 1: Auto fallback fill, 2: ON radar priority). Applies live within 1s.",
        "ctitle": "仪表与HUD雷达周边车辆补强",
        "cdescr": "用openpilot雷达轨迹补强CCNC_0x162的FF_ALT及LF/RF槽位（0: OFF原车备份，1: Auto空槽补强，2: ON雷达优先）。1秒内实时生效。",
        "min": 0, "max": 2, "default": 1, "unit": 1, "control": "select",
        "options": {
            "ko": ["OFF (순정 백업)", "Auto (빈 슬롯 레이더 보강)", "ON (레이더 우선 최대 표시)"],
            "en": ["OFF (Stock backup)", "Auto (Radar fallback)", "ON (Radar priority)"],
            "zh": ["OFF (原车备份)", "Auto (空槽雷达补强)", "ON (雷达优先最大显示)"],
        },
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanClusterRadarMaxDist",
        "title": "클러스터 레이더 보강 최대 표시 거리(60m)",
        "descr": "클러스터·HUD 레이더 주변차량 보강(LF/RF/FF_ALT) 시 표시할 최대 전방 거리 (40~150m, 기본 60m — 설정 거리 초과의 먼 차량은 필터링해 화면 혼잡 방지, 1초 내 즉시 반영)",
        "etitle": "Cluster Radar Max Display Distance (m)",
        "edescr": "Maximum forward distance (40..150 m, default 60 m) for enriched cluster/HUD radar surround objects (LF/RF/FF_ALT) to keep distant clutter off the display. Applies live.",
        "ctitle": "仪表雷达补强最大显示距离(m)",
        "cdescr": "仪表与HUD雷达周边车辆补强最大显示距离(40~150m，默认60m)，过滤远处杂乱车辆。实时生效。",
        "min": 40, "max": 150, "default": 60, "unit": 5, "display_unit": "distanceM",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanCleanMiciHud",
        "title": "콤마 4 화면 물결 무늬 제거 및 숫자·차선 정돈",
        "descr": "콤마 4(mici) 주행 화면 하단 물결 무늬 배경 제거 및 주행/설정속도·구간/커브 타깃·기어·간격·L/R 차선 종류 배지 비중첩 정렬",
        "etitle": "Clean Comma 4 HUD & Lane-Type Badge",
        "edescr": "Removes the wavy speed_bg overlay on Comma 4, aligns speed/target pills without overlap, and adds a compact L/R lane-type pill.",
        "ctitle": "清理Comma 4波浪背景并对齐数字与车道标",
        "cdescr": "移除Comma 4底部波浪底图，梳理车速与限速标签排版，并显示左右车道线类型标。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {'group': '패치(실험)',
     'egroup': 'PATCH_EXP',
     'cgroup': '补丁(实验)',
     'name': 'PatchCanCenterShown',
     'title': '차로 중앙 보정 추천값 (보기 전용)',
     'descr': '직선에서 차가 차로 중앙에서 벗어난 정도를 재서 PathOffset(차선치우침 좌우보정)에 넣을 값을 알려 드립니다\n'
              '보기 전용. 이 값만으로는 조향이 바뀌지 않음\n'
              '카메라가 본 차선이 기준. 카메라가 치우쳐 있으면 실제 중앙과 다르므로 눈으로 본 위치가 우선\n'
              "'4/10분 측정함'은 아직 추천값이 없다는 뜻\n"
              "'+2 cm'는 PathOffset을 2로 바꾸라는 뜻 (지금 값에 더하지 않음)\n"
              '최근 30분 주행만 사용\n'
              "'측정 전'을 고르면 처음부터 다시 측정 (다른 값은 골라도 되돌아감)",
     'etitle': 'Lane Centre Correction Hint (read only)',
     'edescr': 'Measures on straights how far the car sits from the lane centre and shows the value to enter for PathOffset.\n'
               'Read only: this value alone never changes the steering.\n'
               'It relies on the lane lines the camera sees. If the camera points to one side, the true centre is different: trust your eyes first.\n'
               "'4 of 10 min measured' means no recommendation yet.\n"
               "'+2 cm' means: set PathOffset to 2 (do not add it to the present value).\n"
               'Only the last 30 minutes of driving count.\n'
               "Choose 'Nothing yet' to measure anew (any other choice changes back).",
     'ctitle': '车道居中修正建议值（仅显示）',
     'cdescr': '在直道上测量车辆偏离车道中央的距离，并显示应填入 PathOffset 的数值。\n仅显示：该数值本身不会改变转向。\n以摄像头识别的车道线为准。若摄像头偏向一侧，与实际中央会有差异，请以目视为准。\n“已测量 4/10 分钟”表示尚无建议值。\n“+2 cm”表示将 PathOffset 设为 2（不要与当前值相加）。\n仅使用最近30分钟的行驶数据。\n选择“尚未测量”将重新测量（选择其他值会自动恢复）。',
     'min': 0,
     'max': 31,
     'default': 0,
     'unit': 1,
     'control': 'select',
     'options': {'ko': ['측정 전 (고르면 새로 측정)',
                        '0/10분 측정함',
                        '1/10분 측정함',
                        '2/10분 측정함',
                        '3/10분 측정함',
                        '4/10분 측정함',
                        '5/10분 측정함',
                        '6/10분 측정함',
                        '7/10분 측정함',
                        '8/10분 측정함',
                        '9/10분 측정함',
                        '-10 cm (왼쪽)',
                        '-9 cm (왼쪽)',
                        '-8 cm (왼쪽)',
                        '-7 cm (왼쪽)',
                        '-6 cm (왼쪽)',
                        '-5 cm (왼쪽)',
                        '-4 cm (왼쪽)',
                        '-3 cm (왼쪽)',
                        '-2 cm (왼쪽)',
                        '-1 cm (왼쪽)',
                        '0 cm',
                        '+1 cm (오른쪽)',
                        '+2 cm (오른쪽)',
                        '+3 cm (오른쪽)',
                        '+4 cm (오른쪽)',
                        '+5 cm (오른쪽)',
                        '+6 cm (오른쪽)',
                        '+7 cm (오른쪽)',
                        '+8 cm (오른쪽)',
                        '+9 cm (오른쪽)',
                        '+10 cm (오른쪽)'],
                 'en': ['Nothing yet (choose to measure anew)',
                        '0 of 10 min measured',
                        '1 of 10 min measured',
                        '2 of 10 min measured',
                        '3 of 10 min measured',
                        '4 of 10 min measured',
                        '5 of 10 min measured',
                        '6 of 10 min measured',
                        '7 of 10 min measured',
                        '8 of 10 min measured',
                        '9 of 10 min measured',
                        '-10 cm (left)',
                        '-9 cm (left)',
                        '-8 cm (left)',
                        '-7 cm (left)',
                        '-6 cm (left)',
                        '-5 cm (left)',
                        '-4 cm (left)',
                        '-3 cm (left)',
                        '-2 cm (left)',
                        '-1 cm (left)',
                        '0 cm',
                        '+1 cm (right)',
                        '+2 cm (right)',
                        '+3 cm (right)',
                        '+4 cm (right)',
                        '+5 cm (right)',
                        '+6 cm (right)',
                        '+7 cm (right)',
                        '+8 cm (right)',
                        '+9 cm (right)',
                        '+10 cm (right)'],
                 'zh': ['尚未测量（选择此项重新测量）',
                        '已测量 0/10 分钟',
                        '已测量 1/10 分钟',
                        '已测量 2/10 分钟',
                        '已测量 3/10 分钟',
                        '已测量 4/10 分钟',
                        '已测量 5/10 分钟',
                        '已测量 6/10 分钟',
                        '已测量 7/10 分钟',
                        '已测量 8/10 分钟',
                        '已测量 9/10 分钟',
                        '-10 cm（左）',
                        '-9 cm（左）',
                        '-8 cm（左）',
                        '-7 cm（左）',
                        '-6 cm（左）',
                        '-5 cm（左）',
                        '-4 cm（左）',
                        '-3 cm（左）',
                        '-2 cm（左）',
                        '-1 cm（左）',
                        '0 cm',
                        '+1 cm（右）',
                        '+2 cm（右）',
                        '+3 cm（右）',
                        '+4 cm（右）',
                        '+5 cm（右）',
                        '+6 cm（右）',
                        '+7 cm（右）',
                        '+8 cm（右）',
                        '+9 cm（右）',
                        '+10 cm（右）']},
     'related': ['PathOffset']},
    {'group': '패치(실험)',
     'egroup': 'PATCH_EXP',
     'cgroup': '补丁(实验)',
     'name': 'PatchCanPull',
     'title': '패치 받기 (패치 pull)',
     'descr': '새 패치를 받아 적용하고 결과를 보여 줍니다\n'
              '0: 대기\n'
              '1: 지금 받기 (주차 중에만). 30초쯤 뒤 브라우저를 새로고침하면 결과가 보임\n'
              '3: 완료. 재부팅해야 적용됨\n'
              '6: 새 패치가 맞지 않아 쓰던 패치를 그대로 둠\n'
              "8: 당근파일럿 업데이트 뒤 패치를 자동으로 다시 넣음. 업데이트 화면에서 '수정한 파일'이 있다고 하면 다시 시도해 계속하면 됨\n"
              '9: 패치가 새 버전과 맞지 않아 업데이트를 되돌림. 같은 버전을 한 번 더 설치하면 패치 없이 설치됨\n'
              '11: 실패. 터미널에서 tail -40 /data/carrot_patch_log.txt 로 확인\n'
              '12: 패치는 적용됨. 이 당근파일럿 버전에서는 패치 받기와 자동 유지가 동작하지 않으므로 새 패치는 기존 당근웹의 [패치 pull]로 받기',
     'etitle': 'Get the Patch (patch pull)',
     'edescr': 'Fetches and installs the newest patch and shows the result.\n'
               '0: Idle\n'
               '1: Get it now (only while parked). Reload the browser page after about 30 seconds to see the result\n'
               '3: Done, takes effect after a reboot\n'
               '6: The new patch does not fit, the present one stays\n'
               '8: After an update of CarrotPilot the patch was put back in by itself. If the update page reports edited files, try again and go on\n'
               '9: The patch does not fit the new version, the update was undone. Installing the same version once more keeps it, without the patch\n'
               '11: Failed. See tail -40 /data/carrot_patch_log.txt in the terminal\n'
               '12: The patch is applied, but this version of CarrotPilot does not start the helper of this page: get new patches with [patch pull] in the legacy web page',
     'ctitle': '获取补丁',
     'cdescr': '获取并安装最新补丁，并显示结果。\n'
               '0: 待机\n'
               '1: 立即获取（仅限驻车时）。约30秒后刷新浏览器页面查看结果\n'
               '3: 完成，重启后生效\n'
               '6: 新补丁不匹配，保留原补丁\n'
               '8: 更新 CarrotPilot 后已自动重新应用补丁。若更新页面提示有已修改文件，请重试并继续\n'
               '9: 补丁与新版本不匹配，已撤销更新。再次安装同一版本则不带补丁安装\n'
               '11: 失败，请在终端执行 tail -40 /data/carrot_patch_log.txt 查看\n'
               '12: 补丁已应用，但此版本不会启动本页的辅助程序：请在旧版网页中使用 [patch pull] 获取新补丁',
     'min': 0,
     'max': 12,
     'default': 0,
     'unit': 1,
     'control': 'select',
     'options': {'ko': ['대기',
                        '지금 받기',
                        '받는 중',
                        '완료 · 재부팅하세요',
                        '이미 최신 패치입니다',
                        '실패 · 인터넷 연결 확인',
                        '실패 · 새 패치가 맞지 않아 이전 패치 유지',
                        '실패 · 주차 후 다시 시도',
                        '업데이트 뒤 패치 다시 적용 · 재부팅하세요',
                        '업데이트를 되돌림 · 패치가 새 버전과 맞지 않음',
                        '패치 빠짐 · 이 버전과 맞지 않음',
                        '실패 · 기록 확인',
                        '적용됨 · 재부팅하세요 (이 버전에서는 패치 받기가 동작하지 않음)'],
                 'en': ['Idle',
                        'Get it now',
                        'Working',
                        'Done, reboot',
                        'Already the newest patch',
                        'Failed: check the internet',
                        'Failed: new patch does not fit, kept the present one',
                        'Failed: park first',
                        'Put back in after the update, reboot',
                        'Update undone: the patch does not fit the new version',
                        'Patch missing: does not fit this version',
                        'Failed: see the log',
                        'Applied, reboot (this page cannot get patches with this version)'],
                 'zh': ['待机', '立即获取', '处理中', '完成，请重启', '已是最新补丁', '失败：请检查网络', '失败：新补丁不匹配，保留原补丁', '失败：请先驻车', '更新后已重新应用补丁，请重启', '已撤销更新：补丁与新版本不匹配', '补丁缺失：与此版本不匹配', '失败：请查看记录', '已应用，请重启（此版本无法在此获取补丁）']}},
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanCurveCenter",
        "title": "커브 안쪽 쏠림 보정",
        "descr": "차로 모드에서 커브를 돌 때 차가 차로 안쪽으로 붙는 것을 줄입니다\nON: 주행 기록에서 측정한 값으로 계산합니다 (기본)\nOFF: v8.2와 똑같이 조향합니다\n바꾸면 1초 안에 적용됩니다. 직선과 차선을 쓰지 않는 구간의 조향은 바뀌지 않습니다",
        "etitle": "Curve Centring",
        "edescr": "Keeps the car from drifting to the inside of the lane in curves (lane mode).\nON: uses the value measured on drive logs (default).\nOFF: steers exactly like v8.2.\nApplies within a second. Straights and driving without lane lines are not affected.",
        "ctitle": "弯道居中修正",
        "cdescr": "车道模式下过弯时减少车辆偏向车道内侧。\nON：使用行驶记录中测得的数值（默认）。\nOFF：与 v8.2 的转向完全相同。\n更改后1秒内生效。直道和不使用车道线的路段不受影响。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
        "related": ["PathOffset"],
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHudLane",
        "title": "차로 중앙 위치",
        "descr": "차가 차로 한가운데에서 벗어난 거리입니다 (예: 좌 4cm, 우 3cm)\n양쪽 차선이 뚜렷할 때만 나오고, 차선변경 중에는 -- 로 표시됩니다\n다섯 값은 주행 화면의 속도 표시 오른쪽에 나오고, 바꾸면 2초 안에 적용됩니다\n'콤마 4 화면 물결 무늬 제거 및 숫자·차선 정돈'이 켜져 있어야 하며 조향과 속도에는 영향이 없습니다",
        "etitle": "Position in the Lane",
        "edescr": "Distance from the middle of the lane (좌 = left, 우 = right).\nNeeds two clear lane lines; -- during a lane change.\nAll five values appear right of the speed on the road screen while the clean HUD (PatchCanCleanMiciHud) is ON. Changes apply within 2 seconds. No effect on driving.",
        "ctitle": "车道内位置",
        "cdescr": "车辆偏离车道中央的距离（좌=左，우=右）。\n需要两侧车道线清晰；变道时显示 --。\n五个数值均显示于行驶画面车速右侧，需开启简洁HUD（PatchCanCleanMiciHud）。更改后2秒内生效，不影响驾驶。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
        "related": ["PatchCanCleanMiciHud"],
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHudOffset",
        "title": "차로 중앙 보정 추천값",
        "descr": "PathOffset(차로 중앙 보정)에 넣을 값을 보여줍니다 (예: +2cm)\n레인모드 직선 주행 10분이 모일 때까지는 '4/10분'처럼 잰 시간이 나옵니다\n값은 자동으로 적용되지 않습니다",
        "etitle": "Recommended PathOffset",
        "edescr": "The value to enter for PathOffset, e.g. +2cm.\nShows the measured time (4/10분) until 10 minutes of straight driving in lane mode are measured. It is never applied automatically.",
        "ctitle": "建议的居中修正值",
        "cdescr": "建议填入 PathOffset 的数值（例如 +2cm）。\n在车道模式直道行驶累计10分钟之前显示测量进度。不会自动应用。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHudTorque",
        "title": "조향 토크",
        "descr": "허용된 최대 조향 토크 중 지금 쓰는 비율입니다\n75%부터 주황색, 98%부터 빨간색입니다\n빨간색이면 핸들을 더 돌릴 힘이 없으니 직접 조향하세요",
        "etitle": "Steering Torque",
        "edescr": "Share of the largest allowed steering torque in use.\nOrange from 75 %, red from 98 %. Red means the car has no steering force left: steer yourself.",
        "ctitle": "转向扭矩",
        "cdescr": "当前使用的转向扭矩占允许最大值的比例。\n75%起橙色，98%起红色。红色表示已无更多转向力，请亲自转向。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHudGap",
        "title": "앞차 간격",
        "descr": "앞차와의 시간 간격입니다 (실제/목표, 예: 1.5/1.4초)\n목표에는 정지 거리가 들어 있어 TFollowGap 설정값보다 크게 나옵니다\n시속 11km보다 느리면 거리(m)로 표시합니다",
        "etitle": "Gap to the Car Ahead",
        "edescr": "Time gap to the car ahead, real/wanted, e.g. 1.5/1.4초 (seconds).\nThe wanted gap contains the standstill distance, so it is larger than TFollowGap. Below 11 km/h the distance in metres is shown.",
        "ctitle": "与前车的间距",
        "cdescr": "与前车的时间间距（实际/目标，例如 1.5/1.4초 即秒）。\n目标值包含停车距离，因此大于 TFollowGap 设置。低于11km/h时显示距离（米）。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanHudFork",
        "title": "분기 상태",
        "descr": "다음 분기의 방향과 남은 거리입니다 (예: 우 650m)\n분기 400m 안에서 핸들을 반대로 돌려 취소하면 '취소됨'으로 바뀝니다 (그보다 먼저 취소한 것은 표시되지 않음)\n분기가 없으면 '없음'입니다",
        "etitle": "Fork Status",
        "edescr": "Side and distance of the next fork (좌 = left, 우 = right).\nTurns to 취소됨 (cancelled) when the driver steers against it within the last 400 m; an earlier cancellation is not shown. 없음 = no fork.",
        "ctitle": "岔路状态",
        "cdescr": "下一个岔路的方向和距离（좌=左，우=右）。\n在岔路前400米内反向转动方向盘取消后显示 취소됨（已取消），更早的取消不会显示。없음=无岔路。",
        "min": 0, "max": 1, "default": 1, "unit": 1, "control": "toggle",
    },
    {
        "group": "패치(실험)", "egroup": "PATCH_EXP", "cgroup": "补丁(实验)",
        "name": "PatchCanModeFade",
        "title": "레인 모드 전환 부드럽게(5)",
        "descr": "레인 모드와 레인리스가 바뀔 때 핸들이 갑자기 움직이지 않도록 두 조향을 섞는 시간 (x0.1초)\n0: 끔. v8.5와 똑같이 조향\n5: 0.5초 (기본)\n60 km/h 미만에서만 작동. 방향지시등을 켜거나 차선변경·회전 중이거나 핸들을 직접 돌리거나 급커브에서 조향이 한계에 가까우면 곧(0.2~0.5초) 끝남\n값이 크면 더 부드럽지만 커브에서 차가 몇 cm 더 안쪽이나 바깥으로 갈 수 있음. 1초 안에 적용됨",
        "etitle": "Smooth Lane Mode Changes",
        "edescr": "Time to blend the steering when lane mode and laneless driving replace each other (x0.1 s).\n0: Off, steers exactly like v8.5\n5: 0.5 s (default)\nWorks below 60 km/h. It ends soon (0.2 to 0.5 s) with a turn signal, during lane changes and turns, when you steer yourself, and near the steering limit in sharp curves.\nLarger is smoother, but in curves the car can run a few cm further in or out. Applies within a second.",
        "ctitle": "车道模式切换平滑",
        "cdescr": "车道模式与无车道线模式互相切换时混合两种转向的时间（x0.1秒）。\n0: 关闭，与 v8.5 的转向完全相同\n5: 0.5秒（默认）\n仅在 60 km/h 以下工作。打转向灯、变道或转弯时、驾驶员转动方向盘时，以及急弯中接近转向极限时，会很快（0.2~0.5秒）结束。\n数值越大越平顺，但弯道中车辆可能向内或向外多偏几厘米。1秒内生效。",
        "min": 0, "max": 7, "default": 5, "unit": 1,
        "related": ["UseLaneLineSpeed", "UseLaneLineCurveSpeed"],
    },
]

# ---------------------------------------------------------------------------
# 5. carstate.py patches (v4: v3 + 20m L/R rear_lane_change_blocks + LinkClass + 120m fork dedup)
# ---------------------------------------------------------------------------
# The Modern web page joins the lines of a description unless they start with "<number>: ": show where each one begins.
for _item in PATCH_SETTING_PARAMS:
    for _text in ("descr", "edescr", "cdescr"):
        if not re.search(r"(?:^|\s)0:\s", _item[_text]):
            _item[_text] = _item[_text].replace("\n", "\n· ")

CARSTATE_OS_ANCHOR = "import math"
CARSTATE_OS_ADD = "import os  # [IONIQ5N_IMPORT_OS]"

CARSTATE_REAR_IMPORT_OLD = "from opendbc.car.hyundai.rear_gap import tbt_bsd_inputs"
CARSTATE_REAR_IMPORT_NEW = "from opendbc.car.hyundai.rear_gap import tbt_bsd_inputs, REAR_SOURCES, REAR_INPUT_MAX_AGE_NS  # [IONIQ5N_REAR_GAP]"

CARSTATE_CONST_ANCHOR = 'LEGACY_NAVI_RAMP_4DC_MSG = "NEW_MSG_4DC"      # GV80 PE ccIC uses the 0x098 ramp layout in an 8-byte frame.'
CARSTATE_CONST_ADD = """VEHICLE_NAVI_STUB_MPP_BRANCH_TYPE = 0xA9      # [IONIQ5N_CAN_ATC_NOO_PATCH] Ioniq 5 N MPP calculated-route continuation/turn stub
VEHICLE_NAVI_TURN_MAX_QUEUE = 16
VEHICLE_NAVI_HW_RAMP_FOWS = (3, 5, 7)         # 3=JC ramp, 5=IC ramp, 7=Rest/Toll ramp"""

CARSTATE_INIT_ANCHOR = "    self.navi_ramp_4b0 = None"
CARSTATE_INIT_ADD = """    self.navi_ramp_4dc = None  # [IONIQ5N_CAN_ATC_NOO_PATCH]
    self.vehicleNaviRamp4dcTimestamp = 0
    self.vehicleNaviExt4b9Timestamp = 0
    self.vehicleNaviExt4bfTimestamp = 0
    self.vehicleNaviExtResetTime = 0
    self.vehicleNaviTurns = []
    self.vehicleNaviSubExits = []
    self.vehicleNaviFowHorizon = []
    self.vehicleNaviCurrentFow = 0
    self.vehicleNaviSegmentSpeedLimit = 0.0
    self.vehicleNaviLastMppStub = None
    self._patch_params_counter = 0
    self.patchCanAtcEnable = True
    self.patchCanArterialForkAngle = 28.0
    self.patchCanHighwayNooEnable = True
    self.patchCanRamp4dcEnable = True
    self.patchCanNooArmDist = 600.0
    self.patchCanNonHighwayCurve = False
    self.patchCanDistOffsetM = 0.0"""

CARSTATE_CLEAR_ANCHOR = """  def _clear_vehicle_navi_curves(self):
    self.vehicleNaviCurves = []
    self.vehicleNaviRampCurves = []
    self.vehicleNaviJunctions = []"""
CARSTATE_CLEAR_ADD = """    self.vehicleNaviTurns = []  # [IONIQ5N_CLEAR_TURNS]
    self.vehicleNaviSubExits = []
    self.vehicleNaviLastMppStub = None
    self.vehicleNaviSegmentSpeedLimit = 0.0
    self.vehicleNaviFowHorizon = [x for x in getattr(self, "vehicleNaviFowHorizon", []) if x[0] <= self.totalDistance][-1:]"""

# (v7.0: CARSTATE_4B9_FF dropped — upstream commit b428e03f natively ignores all-FF 0x4B9 padding)

CARSTATE_4B9_TIMEOUT_OLD = """    route_owned_by_4b5 = alt_navi_arch and self.vehicleNaviSegment4b5Active"""
CARSTATE_4B9_TIMEOUT_NEW = """    route_owned_by_4b5 = (alt_navi_arch and self.vehicleNaviSegment4b5Active) or (self.vehicleNaviSegment4b9Seen and position_recent)  # [IONIQ5N_SPARSE_4B9_ROUTE]"""
# (v8.0: CARSTATE_CURVE_TIMEOUT dropped — upstream already sets both 4B5 and CURVE segment timeouts to 600s)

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
    self.patchCanArterialForkAngle = float(max(15, min(45, self._read_patch_int("PatchCanArterialForkAngle", 28))))
    self.patchCanHighwayNooEnable = bool(self._read_patch_int("PatchCanHighwayNooEnable", 1))
    self.patchCanRamp4dcEnable = bool(self._read_patch_int("PatchCanRamp4dcEnable", 1))
    self.patchCanNooArmDist = float(max(300, min(1000, self._read_patch_int("PatchCanNooArmDist", 600))))
    self.patchCanNonHighwayCurve = bool(self._read_patch_int("PatchCanNonHighwayCurve", 0))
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
    # v7.0: Forks only (city left/right turns 1/2 are now owned natively by upstream NaviTurn)
    dedup_m = 120.0 if abs(angle) < 60.0 else 50.0
    for item in self.vehicleNaviTurns:
      if abs(item["target"] - target) <= dedup_m and (item["turn_info"] == turn_info):
        item.update(target=min(item["target"], target), angle=angle, fow=fow, lanes=lanes)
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
    # v7.0: Highway IC/JC exits & gentle arterial forks (3/4) ONLY; upstream NaviTurn owns city turns (1/2)
    pf = self._navi_fow_before(target)
    comp_sub = next((s for s in self.vehicleNaviSubExits if abs(s["target"] - target) <= 30.0 and s["btype"] == 0x49), None)
    # 1. Highway mainline -> ramp (FOW 3=JC, 5=IC, 7=Rest/Toll)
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
    # 3. Gentle arterial Y-fork (<45 deg, below upstream NaviTurn city-turn range) or ramp-exit merge
    if ((self.patchCanArterialForkAngle <= abs(angle) < 45.0 and link_class == 5) or
        (20.0 <= abs(angle) < 45.0 and pf in (3, 5) and fow != pf)):
      self._navi_add_turn(target, 3 if angle < 0 else 4, angle, fow, lanes, is_hw_exit=(pf in (2, 3, 5)))

  def _consume_single_stub_values(self, stub_vals, link_class, active_path=None):
    off = int(stub_vals.get("STUB_OFFSET", 8191))
    pidx = int(stub_vals.get("STUB_PATH_INDEX", 63))
    spf = int(stub_vals.get("STUB_SUB_PATH_FLAGS", 7))
    btype = int(stub_vals.get("STUB_BRANCH_TYPE", 0xFF))
    rattr = int(stub_vals.get("STUB_ROAD_ATTR", 0))
    ang = float(stub_vals.get("STUB_TURN_ANGLE", 0.0))
    lfow = int(stub_vals.get("STUB_LANE_FOW", 0))
    if not (0 <= off <= 2500) or pidx in (0, 63):
      return
    _ap = active_path
    if _ap is None and getattr(self, "navi_turn", None) is None and self.vehicleNaviCurveRouteActive:
      _ap = self.vehicleNaviCurvePathIndex
    if _ap in (None, 0, 63) or pidx != _ap:
      return
    tgt = self.totalDistance + off
    fow, lanes = lfow & 0x0F, (lfow >> 4) & 0x0F
    if spf == 1 and btype in (0x49, 0x01):
      if not any(abs(s["target"] - tgt) <= 10.0 and s["btype"] == btype for s in self.vehicleNaviSubExits):
        self.vehicleNaviSubExits.append({"target": tgt, "angle": ang, "fow": fow, "btype": btype})
        del self.vehicleNaviSubExits[64:]
      if self.vehicleNaviLastMppStub is not None and abs(self.vehicleNaviLastMppStub["target"] - tgt) <= 30.0:
        m = self.vehicleNaviLastMppStub
        if m["calc_bit"]:
          self._navi_classify_mpp_stub(m["target"], m["angle"], m["fow"], m["lanes"], link_class)
    elif spf == 0 and btype == VEHICLE_NAVI_STUB_MPP_BRANCH_TYPE:
      calc_bit = bool(rattr & 0x08)
      if not calc_bit:
        self.vehicleNaviTurns = []
        self.vehicleNaviSubExits = []
        self.vehicleNaviLastMppStub = None
        return
      self.vehicleNaviLastMppStub = {"target": tgt, "angle": ang, "fow": fow, "lanes": lanes, "calc_bit": True}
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

    # 2. 0x4B9 FOW/lane & segment speed limit (timestamp-gated)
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

  def _consume_ioniq5n_noo_turns(self, cp, link_class, hda_fresh=False):
    # v7.1: Synchronize NOO fork queue lifecycle, liveness & explicit 0x2A3 TBT isolation with upstream NaviTurn
    self._refresh_ioniq5n_patch_params()
    now = getattr(cp, "_last_update_nanos", 0)
    tr = getattr(self, "navi_turn", None)
    pos_addr = getattr(tr, "position", 0x4B4) if tr is not None else 0x4B4
    pos_state = cp.message_states.get(pos_addr)
    pos_ts = pos_state.timestamps[-1] if pos_state is not None and pos_state.timestamps else 0
    pos_vals = cp.vl.get(pos_addr, {})
    live = bool(
      hda_fresh and pos_ts > 0 and 0 <= now - pos_ts <= 1_000_000_000 and
      int(pos_vals.get("POS_OFFSET", 8191)) != 8191 and
      int(pos_vals.get("POS_RANGE_AVG_SPEED", 511)) < 510
    )
    if tr is not None:
      if tr.reset_time != self.vehicleNaviExtResetTime:
        self.vehicleNaviExtResetTime = tr.reset_time
        self.vehicleNaviExt4bfTimestamp = tr.reset_time
        self.vehicleNaviTurns = []
        self.vehicleNaviSubExits = []
        self.vehicleNaviLastMppStub = None
      if not live or tr.path is None or tr.explicit_tbt_seen:
        self.vehicleNaviTurns = []
        self.vehicleNaviSubExits = []
        self.vehicleNaviLastMppStub = None
        self.vehicleNaviExt4bfTimestamp = max(self.vehicleNaviExt4bfTimestamp, tr.seen.get(tr.stub, 0))
        return False
      active_path = tr.path
      reset_cut = max(self.vehicleNaviExt4bfTimestamp, self.vehicleNaviRouteResetTimestamp, tr.reset_time)
    else:
      if not live or not self.vehicleNaviCurveRouteActive:
        self.vehicleNaviTurns = []
        self.vehicleNaviSubExits = []
        self.vehicleNaviLastMppStub = None
        return False
      active_path = self.vehicleNaviCurvePathIndex
      reset_cut = max(self.vehicleNaviExt4bfTimestamp, self.vehicleNaviRouteResetTimestamp)
    if self.navi_stub_09a is not None:
      latest_4bf = self.vehicleNaviExt4bfTimestamp
      for ts_4bf, vals_4bf in self._vehicle_navi_stub_batch(cp, self.navi_stub_msg):
        if ts_4bf <= reset_cut:
          continue
        latest_4bf = max(latest_4bf, ts_4bf)
        self._consume_single_stub_values(vals_4bf, link_class, active_path=active_path)
      self.vehicleNaviExt4bfTimestamp = latest_4bf
    return True

  def _update_ioniq5n_turn_output(self, ret, link_class=0, hda_fresh=False, live=None):
    self.vehicleNaviTurns = [t for t in self.vehicleNaviTurns if t["target"] >= self.totalDistance - 5.0]
    self.vehicleNaviSubExits = [s for s in self.vehicleNaviSubExits if s["target"] >= self.totalDistance - 30.0]
    if hasattr(ret, "vehicleNaviTurnNextLanes"):
      ret.vehicleNaviTurnNextLanes = 0
    if hasattr(ret, "vehicleNaviSegmentSpeedLimit"):
      ret.vehicleNaviSegmentSpeedLimit = float(self.vehicleNaviSegmentSpeedLimit)
    if hasattr(ret, "vehicleNaviLinkClass"):
      ret.vehicleNaviLinkClass = int(link_class) if hda_fresh else 0
    # Respect explicit 0x2A3 TBT (source==1) AND upstream NaviTurn city turns (turnInfo>=0) 100%!
    if int(getattr(ret, "vehicleNaviTurnSource", 0)) == 1 or int(getattr(ret, "vehicleNaviTurnInfo", -1)) >= 0:
      if self.vehicleNaviFowHorizon and hasattr(ret, "vehicleNaviTurnNextLanes"):
        ret.vehicleNaviTurnNextLanes = int(self.vehicleNaviFowHorizon[0][2])
      return
    tr = getattr(self, "navi_turn", None)
    _is_live = hda_fresh if live is None else bool(live)
    if not _is_live or not self.patchCanAtcEnable:
      return
    if tr is not None:
      if tr.path is None or tr.explicit_tbt_seen:
        return
    elif not self.vehicleNaviCurveRouteActive:
      return
    if self.vehicleNaviTurns:
      t0 = self.vehicleNaviTurns[0]
      _rem0 = t0["target"] - self.totalDistance - self.patchCanDistOffsetM
      ret.vehicleNaviTurnInfo = int(t0["turn_info"])
      ret.vehicleNaviTurnDistance = float(max(0.0, _rem0))
      if hasattr(ret, "vehicleNaviTurnNextLanes"):
        ret.vehicleNaviTurnNextLanes = int(t0["lanes"])
      if len(self.vehicleNaviTurns) > 1:
        t1 = self.vehicleNaviTurns[1]
        ret.vehicleNaviTurnNextDistance = float(max(0.0, t1["target"] - self.totalDistance - self.patchCanDistOffsetM))
"""

CARSTATE_EMIT_PROMO_OLD = "        self._emit_vehicle_navi_curve(ret, [(curve, True) for curve in self.vehicleNaviPromotedCurves])"
CARSTATE_EMIT_PROMO_NEW = "        self._emit_vehicle_navi_curve(ret, [(curve, True) for curve in self.vehicleNaviPromotedCurves], link_class=link_class)  # [IONIQ5N_V61_EMIT_PROMO]"

CARSTATE_LC5_SHARP_OLD = """    self._emit_vehicle_navi_curve(ret, candidates_raw)

  def _emit_vehicle_navi_curve(self, ret, candidates_raw):
    candidates = []
    for curve, is_ramp in candidates_raw:
      if curve["speed"] >= 250.0:
        continue"""
CARSTATE_LC5_SHARP_NEW = """    self._emit_vehicle_navi_curve(ret, candidates_raw, link_class=link_class)  # [IONIQ5N_V61_LC5_SHARP]

  def _emit_vehicle_navi_curve(self, ret, candidates_raw, link_class=0):
    candidates = []
    for curve, is_ramp in candidates_raw:
      if curve["speed"] >= 250.0:
        continue
      if link_class == 5 and not is_ramp and curve["speed"] > 55.0:
        continue"""

CARSTATE_PARSER_ANCHOR = "    pt_parser = register_vehicle_gps(CANParser(DBC[CP.carFingerprint][Bus.pt], msgs, CAN.ECAN, dbc_overlay=pt_overlay))"
CARSTATE_PARSER_ADD = """    if (LEGACY_NAVI_RAMP_4DC_MSG in getattr(getattr(pt_parser, "dbc", None), "name_to_msg", {}) and
        0x4DC not in getattr(pt_parser, "message_states", {})):  # [IONIQ5N_OPT_PARSER]
      pt_parser._add_message(LEGACY_NAVI_RAMP_4DC_MSG, math.nan)"""

CARSTATE_READ_ANCHOR = '              add_and_cache(self.cp, LEGACY_NAVI_RAMP_4B0_MSG, "navi_ramp_4b0")'
CARSTATE_READ_ADD = """              if LEGACY_NAVI_RAMP_4DC_MSG in getattr(getattr(self.cp, "dbc", None), "name_to_msg", {}):  # [IONIQ5N_READ_4DC]
                add_and_cache(self.cp, LEGACY_NAVI_RAMP_4DC_MSG, "navi_ramp_4dc")"""

CARSTATE_CALL_ANCHOR = "    self._update_vehicle_navi_curve_output(ret, link_class, frw_info, hda_fresh, now_ns=now_ns, tbt_pending=tbt_pending)"
CARSTATE_CALL_ADD = "    self._consume_ioniq5n_navi_extensions(cp, link_class)  # [IONIQ5N_V70_EXT_CONSUME]"

CARSTATE_TURN_OUT_OLD = """      if ret.vehicleNaviTurnSource == 0:
        ret.vehicleNaviTurnSource = 2
        if turn is not None:
          ret.vehicleNaviTurnInfo, ret.vehicleNaviTurnDistance = turn
    return camera_active"""
CARSTATE_TURN_OUT_NEW = """      if ret.vehicleNaviTurnSource == 0:
        ret.vehicleNaviTurnSource = 2
        if turn is not None:
          ret.vehicleNaviTurnInfo, ret.vehicleNaviTurnDistance = turn
    # [IONIQ5N_V74_NOO_OUTPUT] Populate naviMotorway from fresh 0x4A3/0x364 LinkClass==1 & sync NOO forks
    _lc_ext, _, _hda_ext = self._vehicle_navi_hda_state(cp)
    ret.naviMotorway = bool(_hda_ext and _lc_ext == 1)
    _live_ext = self._consume_ioniq5n_noo_turns(cp, _lc_ext, _hda_ext)
    self._update_ioniq5n_turn_output(ret, _lc_ext, _hda_ext, live=_live_ext)
    return camera_active"""

CARSTATE_CURVE_GATE_OLD = "    curve_road_allowed = hda_fresh and link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES"
CARSTATE_CURVE_GATE_NEW = "    curve_road_allowed = hda_fresh and (link_class in VEHICLE_NAVI_CURVE_ALLOWED_LINK_CLASSES or (self.patchCanNonHighwayCurve and link_class == 5))  # [IONIQ5N_CURVE_GATE]"

CARSTATE_RAMP_ARM_OLD = """    direct_arm = bool(self.vehicleNaviRampCurveControl and not both_blinkers and in_ramp_zone and
                      (tbt_matches_exit or blinker_matches_exit))"""
CARSTATE_RAMP_ARM_NEW = """    _tr_arm = getattr(self, "navi_turn", None)
    _turn_src = int(getattr(ret, "vehicleNaviTurnSource", 0))
    noo_exit_armed = bool(
      self.patchCanAtcEnable and self.patchCanRamp4dcEnable and hda_fresh and
      _turn_src != 1 and
      not getattr(_tr_arm, "explicit_tbt_seen", False) and
      (_tr_arm is None or _tr_arm.path is not None) and
      any(t["is_hw_exit"] and 0.0 <= t["target"] - self.totalDistance <= self.patchCanNooArmDist
          for t in getattr(self, "vehicleNaviTurns", []))
    )
    # On Ioniq 5 N highway mainline (LinkClass==1, not yet on ramp), a right blinker for a lane change
    # or 1.9 km NOO pre-lane-change must not prematurely arm an intermediate off-ramp 0x4DC curve.
    _is_i5n_mainline = (
      getattr(getattr(self, "CP", None), "carFingerprint", None) == CAR.HYUNDAI_IONIQ_5_N and
      link_class == 1 and _turn_src != 1 and not noo_exit_armed
    )
    _blinker_ok = blinker_matches_exit and (
      on_ramp or not (self.patchCanAtcEnable and self.patchCanRamp4dcEnable and _is_i5n_mainline)
    )
    direct_arm = bool(self.vehicleNaviRampCurveControl and not both_blinkers and
                      (noo_exit_armed or (in_ramp_zone and (tbt_matches_exit or _blinker_ok))))  # [IONIQ5N_V792_RAMP_ARM]"""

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
CARROT_SERV_FORK_DIST_OLD = """    start_fork_dist = np.interp(self.nRoadLimitSpeed, [30, 50, 100], [160, 200, 350])
    start_turn_dist = np.interp(self.nTBTNextRoadWidth, [5, 10], [43, 60])"""
CARROT_SERV_FORK_DIST_NEW = """    start_fork_dist = np.interp(self.nRoadLimitSpeed, [30, 50, 100], [160, 200, 350])  # [IONIQ5N_V63_EARLY_TURN_BLINK]
    _plc_hw = getattr(self, "_patch_hw_link_class", 0)
    _ext_navi_on = bool(getattr(self, "carrot_navi_active", False))
    _ext_rc = int(getattr(self, "roadcate", 8))
    _is_hw_serv = (_ext_rc in (0, 1)) if _ext_navi_on else (_plc_hw == 1)
    if x_turn_info in (3, 4) and _is_hw_serv:
      start_fork_dist = max(start_fork_dist, getattr(self, "_patch_hw_exit_lc_dist", 2000.0))
    elif x_turn_info in (3, 4) and _plc_hw == 2:
      start_fork_dist = max(start_fork_dist, min(1000.0, getattr(self, "_patch_hw_exit_lc_dist", 2000.0)))
    elif x_turn_info in (1, 2):
      start_fork_dist = max(start_fork_dist, 350.0)
    start_turn_dist = np.interp(self.nTBTNextRoadWidth, [5, 10], [43, 60])
    if x_turn_info in (1, 2):
      # Only expand turn-signal horizon to 85..110 m when ALREADY in the target outermost/innermost lane
      # (or latched once already in turn phase), AND unlatch after 0.30s continuous dashed turn pocket!
      _want_turn_type = "turn left" if x_turn_info == 1 else "turn right"
      _early_latched = bool(check_steer and getattr(self, "atcType", "") == _want_turn_type and 0.0 <= float(x_dist_to_turn) <= 115.0)
      _in_target_lane = False
      _dashed_pocket_open = False
      if sm is not None:
        try:
          _cs_t = sm["carState"] if (isinstance(sm, dict) and "carState" in sm) else (sm["carState"] if getattr(sm, "valid", {}).get("carState", False) else None)
          if _cs_t is not None:
            _tl_code = int(getattr(_cs_t, "leftLaneLine" if x_turn_info == 1 else "rightLaneLine", 0))
            _tl_is_dashed = (_tl_code in (10, 15, 30, 35))
            if _tl_is_dashed:
              if _early_latched:
                if float(x_dist_to_turn) > 50.0:
                  _now_d = time.monotonic()
                  _ds_prev = getattr(self, "_patch_dashed_since", None)
                  if _ds_prev is None:
                    self._patch_dashed_since = _now_d
                  elif (_now_d - _ds_prev) >= 0.30:
                    _dashed_pocket_open = True
                    _early_latched = False
                else:
                  self._patch_dashed_since = None
              else:
                if check_steer:
                  self._patch_dashed_since = None
                _dashed_pocket_open = True
            else:
              if check_steer:
                self._patch_dashed_since = None
              if not _early_latched:
                _adj_lane_open = False
                if _tl_code // 10 != 2:
                  _md_t = sm["modelV2"] if (isinstance(sm, dict) and "modelV2" in sm) else (sm["modelV2"] if getattr(sm, "valid", {}).get("modelV2", False) else None)
                  if _md_t is None and _tl_code == 0:
                    _adj_lane_open = True
                  elif _md_t is not None:
                    _m_meta = getattr(_md_t, "meta", None)
                    _lc_av = bool(getattr(_m_meta, "laneChangeAvailableLeft" if x_turn_info == 1 else "laneChangeAvailableRight", False)) if _m_meta is not None else False
                    _llp = getattr(_md_t, "laneLineProbs", None)
                    _outer_p = float(_llp[0 if x_turn_info == 1 else 3]) if (_llp is not None and len(_llp) > 3) else 0.0
                    if _lc_av or _outer_p > 0.35:
                      _adj_lane_open = True
                _in_target_lane = not _adj_lane_open
        except Exception:
          _in_target_lane = False
      if _dashed_pocket_open:
        start_turn_dist = min(float(start_turn_dist), 43.0)
      elif _early_latched:
        start_turn_dist = max(float(start_turn_dist), 115.0)
      elif _in_target_lane:
        start_turn_dist = max(float(start_turn_dist), min(110.0, max(85.0, float(v_ego_kph) / 3.6 * 5.0)))
    elif check_steer:
      self._patch_dashed_since = None"""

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
      self._patch_hw_exit_lc_dist = float(max(500, min(2000, _read_patch_i("PatchCanHwExitLcDist", 2000))))
    else:
      self._patch_serv_cnt -= 1

    self._patch_hw_link_class = int(getattr(CS, "vehicleNaviLinkClass", 0)) if CS is not None else 0
    if CS is not None and not self._external_route_connected() and getattr(self, "_patch_can_atc_en", True):
      can_seg_lim = float(getattr(CS, "vehicleNaviSegmentSpeedLimit", 0.0))
      if getattr(CS, "speedLimit", 0) <= 0 and can_seg_lim >= 30.0:
        self.nRoadLimitSpeed = int(can_seg_lim)
      if getattr(self, "vehicle_navi_tbt_active", False) and self.xTurnInfo in (1, 2, 3, 4):
        can_lanes = int(getattr(CS, "vehicleNaviTurnNextLanes", 0))
        self.nTBTNextRoadWidth = max(5.0, min(14.0, can_lanes * 3.5)) if can_lanes > 0 else 7.0
        if float(self.xDistToTurn) <= 2050.0:
          self.active_carrot = max(self.active_carrot, 6)
"""

CARROT_SERV_SEG_LIMIT_OLD = """      can_seg_lim = float(getattr(CS, "vehicleNaviSegmentSpeedLimit", 0.0))
      if getattr(CS, "speedLimit", 0) <= 0 and can_seg_lim >= 30.0:
        self.nRoadLimitSpeed = int(can_seg_lim)
"""
CARROT_SERV_SEG_LIMIT_NEW = """      # [IONIQ5N_V81_NO_SEG_LIMIT] vehicleNaviSegmentSpeedLimit is for the log only: an old value here raised the set speed.
"""

# (v8.0.2: Enforce VehicleNaviAtcHighwaySpeed ceiling across controlled_access LinkClass 1/2/3 so LC 1->2 gore transitions never step above 80)
CARROT_SERV_RAMP_HW_CAP_OLD = """    if ramp_fork_speed is not None:
      turn_speed = fork_speed = ramp_fork_speed
    elif highway and highway_speed > 0:"""
CARROT_SERV_RAMP_HW_CAP_NEW = """    if ramp_fork_speed is not None:  # [IONIQ5N_V802_RAMP_HW_CAP]
      turn_speed = fork_speed = min(ramp_fork_speed, highway_speed) if (controlled_access and highway_speed > 0) else ramp_fork_speed
    elif highway and highway_speed > 0:"""

CARROT_SERV_GAS_FLOOR_OLD = """    elif CS.gasPressed and not self.gas_pressed_state:
      self.gas_override_speed = max(v_ego_kph, self.gas_override_speed)
    else:
      self.gas_pressed_state = False"""
CARROT_SERV_GAS_FLOOR_NEW = """    elif source in ("atc", "hda_atc", "atc2", "vturn", "route", "hda_curve", "hda_ramp"):  # [IONIQ5N_V60_GAS_FLOOR_CLEAN]
      if CS.gasPressed:
        self.gas_override_speed = max(v_ego_kph, self.gas_override_speed)
      else:
        self.gas_override_speed = 0
        self.gas_pressed_state = False
    elif CS.gasPressed and not self.gas_pressed_state:
      self.gas_override_speed = max(v_ego_kph, self.gas_override_speed)
    else:
      self.gas_pressed_state = False"""

CARROT_SERV_TURN_FLOOR_ANCHOR = "  def _update_tbt(self):"
CARROT_SERV_TURN_FLOOR_METHOD = """  def get_effective_curve_lower_limit(self, sm=None):  # [IONIQ5N_V802_TURN_FLOOR]
    base_floor = getattr(self, "autoCurveSpeedLowerLimit", 30)
    if getattr(self, "_unwind_active", False):
      return base_floor
    _atc = getattr(self, "atcType", "none")
    _td_now = float(getattr(self, "xDistToTurn", 0.0))
    _steer_prev = float(getattr(self, "_unwind_prev_abs", 0.0))
    _sm_desire = ""
    if sm is not None:
      try:
        if sm.valid['modelV2']:
          _sm_desire = str(sm['modelV2'].meta.desire)
      except Exception:
        _sm_desire = ""
    _post_turn_cleared = (
      _atc in ("turn left", "turn right")
      and _atc == getattr(self, "_unwind_turn_type", "")
      and getattr(self, "_unwind_had_turn_peak", False)
      and math.isfinite(_td_now)
      and _td_now <= min(45.0, getattr(self, "_unwind_turn_last_td", 999.0) + 15.0)
      and _steer_prev <= 35.0
      and _sm_desire == "none"
    )
    _past_turn_node = (
      _atc in ("turn left", "turn right")
      and math.isfinite(_td_now) and _td_now <= 0.0
      and _steer_prev <= 65.0
    )
    if _past_turn_node or _post_turn_cleared:
      return base_floor
    in_turn = (
      _atc in ("turn left", "turn right")
      and math.isfinite(_td_now)
      and ((0.0 < _td_now <= 45.0) or (_td_now <= 0.0 and _steer_prev > 65.0))
    )
    if not in_turn and _sm_desire in ("turnLeft", "turnRight"):
      in_turn = True
    if in_turn:
      _use_vnavi = hasattr(self, "_use_vehicle_navi_atc_settings") and self._use_vehicle_navi_atc_settings()
      turn_spd = int((getattr(self, "vehicleNaviAtcTurnSpeed", 20) if _use_vnavi else getattr(self, "autoTurnControlSpeedTurn", 20)) or 0)
      turn_floor = max(15, turn_spd if turn_spd > 0 else 20)
      return min(base_floor, turn_floor)
    return base_floor
"""

CARROT_SERV_SPEED_SOURCES_OLD = """    if self.turnSpeedControlMode in [1,2]:
      speed_n_sources.append((max(abs(vturn_speed), self.autoCurveSpeedLowerLimit), "vturn"))

    route_speed = max(route_speed * self.mapTurnSpeedFactor, self.autoCurveSpeedLowerLimit)
    if self.turnSpeedControlMode == 2:
      if -500 < self.xDistToTurn < 500:
        speed_n_sources.append((route_speed, "route"))
    elif self.turnSpeedControlMode in [3, 4]:
      speed_n_sources.append((route_speed, "route"))
      #speed_n_sources.append((self.calculate_current_speed(dist, speed * self.mapTurnSpeedFactor, 0, 1.2), "route"))

    desired_speed, source = min(speed_n_sources, key=lambda x: x[0])"""
CARROT_SERV_SPEED_SOURCES_NEW = """    _eff_curve_floor = self.get_effective_curve_lower_limit(sm)  # [IONIQ5N_V60_CURVE_AND_UNWIND]
    if self.turnSpeedControlMode in [1,2]:
      speed_n_sources.append((max(abs(vturn_speed), _eff_curve_floor), "vturn"))

    route_speed = max(route_speed * self.mapTurnSpeedFactor, _eff_curve_floor)
    if self.turnSpeedControlMode == 2:
      if -500 < self.xDistToTurn < 500:
        speed_n_sources.append((route_speed, "route"))
    elif self.turnSpeedControlMode in [3, 4]:
      speed_n_sources.append((route_speed, "route"))
      #speed_n_sources.append((self.calculate_current_speed(dist, speed * self.mapTurnSpeedFactor, 0, 1.2), "route"))

    _uw_active = False
    _uw_abs = 0.0
    _uw_peak = 0.0
    if CS is not None:
      _uw_steer = float(getattr(CS, "steeringAngleDeg", 0.0))
      _uw_fin = math.isfinite(_uw_steer)
      _uw_abs = abs(_uw_steer) if _uw_fin else 0.0
      _uw_sgn = (1 if _uw_steer > 0.0 else (-1 if _uw_steer < 0.0 else 0)) if _uw_fin else 0
      _uw_peak = getattr(self, "_unwind_peak_steer", 0.0)
      _uw_prev_sgn = getattr(self, "_unwind_sign", 0)
      _uw_prev_abs = getattr(self, "_unwind_prev_abs", 0.0)
      _uw_was_unwinding = getattr(self, "_unwind_active", False)
      if not _uw_fin or _uw_abs < 15.0 or (_uw_prev_sgn != 0 and _uw_sgn != _uw_prev_sgn):
        _uw_peak = 0.0
        _uw_prev_sgn = _uw_sgn if (_uw_fin and _uw_abs >= 15.0) else 0
        _uw_was_unwinding = False
      elif _uw_was_unwinding and _uw_abs > _uw_prev_abs + 4.0:
        _uw_peak = 0.0
        _uw_was_unwinding = False
      else:
        if _uw_prev_sgn == 0:
          _uw_prev_sgn = _uw_sgn
        if _uw_abs > _uw_peak:
          _uw_peak = _uw_abs
      _uw_yaw_falling = False
      _uw_desire_now = ""
      try:
        if sm is not None and sm.valid['modelV2']:
          _uw_desire_now = str(sm['modelV2'].meta.desire)
          _uw_yr = sm['modelV2'].orientationRate.z
          if len(_uw_yr) > 15:
            _yr0 = float(_uw_yr[0])
            _yr5 = float(_uw_yr[5])
            _yr15 = float(_uw_yr[15])
            if math.isfinite(_yr0) and math.isfinite(_yr5) and math.isfinite(_yr15):
              _uw_yaw_falling = (abs(_yr15) < abs(_yr5) * 0.80) and (_yr15 * _yr0 >= 0.0)
      except Exception:
        _uw_yaw_falling = False
      _uw_active = (
        _uw_fin and _uw_abs >= 15.0 and _uw_sgn != 0 and _uw_sgn == _uw_prev_sgn and
        _uw_peak >= 55.0 and _uw_abs <= _uw_peak * 0.85 and _uw_abs <= _uw_prev_abs + 2.0 and
        _uw_yaw_falling
      )
      self._unwind_peak_steer = _uw_peak
      self._unwind_sign = _uw_prev_sgn
      self._unwind_prev_abs = _uw_abs
      self._unwind_active = _uw_active
    else:
      _uw_desire_now = ""
    _uw_td = float(self.xDistToTurn)
    _uw_in_atc_turn = self.atcType in ("turn left", "turn right")
    if (not _uw_in_atc_turn or self.atcType != getattr(self, "_unwind_turn_type", "") or
        not math.isfinite(_uw_td) or _uw_td > getattr(self, "_unwind_turn_last_td", 999.0) + 15.0):
      self._unwind_had_turn_peak = False
    if _uw_in_atc_turn and _uw_abs >= 55.0:
      self._unwind_had_turn_peak = True
    self._unwind_turn_type = self.atcType if _uw_in_atc_turn else ""
    self._unwind_turn_last_td = _uw_td if (_uw_in_atc_turn and math.isfinite(_uw_td)) else 999.0
    _post_turn_done = (
      _uw_in_atc_turn and getattr(self, "_unwind_had_turn_peak", False) and
      _uw_abs <= 35.0 and math.isfinite(_uw_td) and _uw_td <= 45.0 and _uw_desire_now == "none"
    )
    _exit_release = _uw_active or _post_turn_done or (_uw_in_atc_turn and math.isfinite(_uw_td) and _uw_td <= 0.0 and _uw_abs <= max(45.0, _uw_peak * 0.85))
    if _exit_release:
      _rel_td_lim = 45.0 if _post_turn_done else 25.0
      speed_n_sources = [
        (max(cand_spd, v_ego_kph + 15.0 if (_uw_active or _post_turn_done) else v_ego_kph), cand_src)
        if (cand_src == "vturn" or (cand_src in ("atc", "hda_atc") and math.isfinite(_uw_td) and _uw_td <= _rel_td_lim))
        else (cand_spd, cand_src)
        for cand_spd, cand_src in speed_n_sources
      ]

    desired_speed, source = min(speed_n_sources, key=lambda x: x[0])"""

CARROT_SERV_NEXT_CURVE_OLD = """      speed_n_sources = [
        (max(cand_spd, v_ego_kph + 15.0 if (_uw_active or _post_turn_done) else v_ego_kph), cand_src)
        if (cand_src == "vturn" or ("""
CARROT_SERV_NEXT_CURVE_NEW = """      # [IONIQ5N_V81_NEXT_CURVE] Release only the curve the car is leaving. vturn_speed is signed (+ right, - left);
      # the other sign is the next curve, and the car must be free to slow down for it.
      _uw_side = -_uw_sgn if _uw_active else (-1 if self.atcType == "turn left" else 1)
      _uw_next_curve = vturn_speed * _uw_side < 0
      speed_n_sources = [
        (max(cand_spd, v_ego_kph + 15.0 if (_uw_active or _post_turn_done) else v_ego_kph), cand_src)
        if ((cand_src == "vturn" and not _uw_next_curve) or ("""

# ---------------------------------------------------------------------------
# 6b. carrot_man.py (v5.0: Dynamic intersection-only lower limit for vturn_speed)
# ---------------------------------------------------------------------------
CARROT_SERV_CAMERA_EVEN_ANCHOR = "  def _external_navigation_connected(self):"
CARROT_SERV_CAMERA_EVEN_METHOD = """  def _even_camera_speed(self, speed, left_dist, limit_kph, v_kph):  # [IONIQ5N_V82_CAMERA_EVEN]
    # Car above the profile: ask only for the even braking (v^2 - vf^2) / 2d that reaches the limit 5 s before the camera.
    # Never below the old target, so never earlier or harder than before. A camera seen late needs the old, stronger request:
    # the softening fades out between 1.0 and 1.6 m/s^2 of needed braking.
    v, vf = v_kph / 3.6, limit_kph / 3.6
    room = left_dist - vf * min(self.autoNaviSpeedCtrlEnd, 5.0)
    if speed < v_kph and room > 0:
      need = (v * v - vf * vf) / (2 * room)
      even = (v - 2.8 * need) * 3.6
      speed += max(0.0, even - speed) * min(1.0, max(0.0, (1.6 - need) / 0.6))
    return speed
"""
CARROT_SERV_CAMERA_CALL_OLD = """      vehicle_camera_speed = self.calculate_current_speed(CS.speedLimitDistance,
                                                          CS.speedLimit * self.autoNaviSpeedSafetyFactor,
                                                          self.autoNaviSpeedCtrlEnd,
                                                          self.autoNaviSpeedDecelRate)"""
CARROT_SERV_CAMERA_CALL_NEW = CARROT_SERV_CAMERA_CALL_OLD + """
      clu_ratio = getattr(CS, "vCluRatio", 1.0)  # [IONIQ5N_V82_CAMERA_CALL]
      vehicle_camera_speed = self._even_camera_speed(vehicle_camera_speed, CS.speedLimitDistance,
                                                     CS.speedLimit * self.autoNaviSpeedSafetyFactor,
                                                     v_ego_kph / (clu_ratio if 0.5 < clu_ratio < 1.2 else 1.0))"""

CHEDDAR_IMPORT_ANCHOR = "import numpy as np"
CHEDDAR_IMPORT_ADD = """
from openpilot.common.big_model_catalog import internal_failed  # [IONIQ5N_V82_KMODEL_IMPORT]"""
CHEDDAR_INIT_OLD = "  signal_shadow = None  # The optional observer's CD210 feature contract is incompatible."
CHEDDAR_INIT_NEW = CHEDDAR_INIT_OLD + """
  produced = False  # [IONIQ5N_V82_KMODEL_STATE] True after the first complete live result."""
CHEDDAR_RUN_OLD = """      validate_compiled_output(result, self.output_count)
    except BaseException:
      self.close()
      raise"""
CHEDDAR_RUN_NEW = """      validate_compiled_output(result, self.output_count)
      self.produced = True
    except BaseException as exc:  # [IONIQ5N_V82_KMODEL_FALLBACK]
      self.close()
      if getattr(self, 'k_navigation', False) and not self.produced and isinstance(exc, Exception):
        # The K-model loads but cannot answer its first frame in time on this device. A restarted modeld would
        # repeat that for the whole drive, so CD210 takes over for the rest of this boot. Scarab is not affected.
        internal_failed()
      raise"""

CARROT_FN_RED_STOP_OLD = """    if stopping_active and stop_dist < 300.0:
      stop_dist_soft = max(stop_dist - 1.0, 0.0)
"""
CARROT_FN_RED_STOP_NEW = """    if stopping_active and stop_dist < 300.0:
      # [IONIQ5N_V82_RED_STOP] With 30-80 m to go the model's stop point lies 12-20 m too far and closes in late, so the
      # braking built up at the end. Show the planner a nearer target (up to 10.6 % at 50 km/h). Only this output changes:
      # all states above, stops behind a radar lead, below 20 km/h, from 80 km/h up and the last 10 m stay as they were.
      if self.xState == XState.e2eStop and not lead_detected and self.user_stop_distance < 0:
        stop_dist *= 1.0 - float(np.interp(v_ego_kph, [20, 50, 80], [0.0, 0.106, 0.0]) * np.interp(stop_dist, [10, 42], [0.0, 1.0]))
      stop_dist_soft = max(stop_dist - 1.0, 0.0)
"""

LP_CENTER_CLASS_OLD = '''class LateralPlanner:
  def __init__(self, CP, debug=False):
'''
LP_CENTER_CLASS_NEW = '''class CenterHint:  # [IONIQ5N_V82_CENTER_HINT]
  """Display only: which PathOffset would hold the car in the lane centre? The planner never reads the answer.

  Every 30 s of steady straight driving in lane mode give one value in mm (+ = right): the lateral distance from the
  car to the line it is told to follow. That already contains the PathOffset in use and LP.offset_total, so neither a
  changed PathOffset nor an offset the lane planner wants is learned. Shown is the median of the last 30 min.
  """
  TEXT, DATA = "PatchCanCenterHint", "PatchCanCenterData"
  SETTLE, BLOCK, SAVE = 60, 600, 1200  # model frames, 20 Hz: 3 s steady before measuring, 30 s per value, 60 s between writes
  KEEP, ENOUGH = 60, 20  # values: 30 min are kept, nothing is recommended before 10 min
  LIMIT = 10  # cm

  def __init__(self, params):
    self.params = params
    self.trim = params.get_int("CameraYawTrimDeg")
    self.path_offset = None
    self.frame = self.steady = 0
    self.samples, self.blocks = [], []
    self.changed = True
    try:
      data = params.get(self.DATA)
      if data["trim"] == self.trim:
        self.blocks = [int(x) for x in data["mm"]][-self.KEEP:]
        self.changed = False
    except Exception:
      pass  # first drive or damaged data: measure anew
    np.median([0.0])  # the first call loads numpy.ma (30 ms): do it now, not while driving
    self.save()

  def save(self):
    shown = self.params.get(self.TEXT)
    if shown == "0":  # the default: first drive, or the user pressed "Default" on the settings page
      self.samples, self.blocks, self.changed = [], [], True
    n = len(self.blocks)
    if n < self.ENOUGH:
      text = f"{n // 2}/{self.ENOUGH // 2} min"
    else:
      cm = int(np.clip(round(float(np.median(self.blocks)) * 0.1), -self.LIMIT, self.LIMIT))
      text = f"{'+' if cm > 0 else ''}{cm} cm ({n // 2} min)"
    if self.changed:
      self.params.put_nonblocking(self.DATA, {"trim": self.trim, "mm": self.blocks})
      self.changed = False
    if text != shown:
      self.params.put_nonblocking(self.TEXT, text)

  def update(self, sm, LP, path_offset, lane_mode):
    self.frame += 1
    if self.frame % 20 == 0:
      trim = self.params.get_int("CameraYawTrimDeg")
      if trim != self.trim:  # the camera sees another centre now: the old values are worthless
        self.trim, self.samples, self.blocks, self.changed = trim, [], [], True
        self.steady = -300
    if path_offset != self.path_offset:  # let the car move over first
      self.path_offset = path_offset
      self.steady = -300

    CS, controls = sm['carState'], sm['controlsState']
    left, right = float(LP.lll_y[0]), float(LP.rll_y[0])
    target = (left + right) / 2 + LP.offset_total + path_offset
    # lane_mode is off during any desire (lane change, turn) and ATC, and for 1 s after them
    if (lane_mode and controls.activeLaneLine and not controls.parallaxSteeringActive and sm['carControl'].latActive and
        sm['modelV2'].meta.laneChangeState == log.LaneChangeState.off and
        not (CS.steeringPressed or CS.leftBlinker or CS.rightBlinker) and 40 < CS.vEgo * 3.6 < 130 and
        abs(controls.curvature) < 3e-4 and LP.l_prob > 0.7 and LP.r_prob > 0.7 and 2.6 < right - left < 4.2 and abs(target) < 0.5):
      self.steady += 1
      if self.steady > self.SETTLE:
        self.samples.append(target)
        if len(self.samples) >= self.BLOCK:
          self.blocks = [*self.blocks, round(float(np.median(self.samples)) * 1000)][-self.KEEP:]
          self.samples, self.changed = [], True
    else:
      self.steady = min(self.steady, 0)

    if self.frame % self.SAVE == 0:
      self.save()


class LateralPlanner:
  def __init__(self, CP, debug=False):
'''
LP_CENTER_INIT_OLD = '''    self.laneless_only = True

  def reset_mpc(self, x0=None):
'''
LP_CENTER_INIT_NEW = '''    self.laneless_only = True
    try:  # [IONIQ5N_V82_CENTER_INIT] display only, the planner works without it
      self.center_hint = CenterHint(self.params)
    except Exception:
      self.center_hint = None

  def reset_mpc(self, x0=None):
'''
LP_CENTER_CALL_OLD = '''    pm.send('lateralPlan', plan_send)
'''
LP_CENTER_CALL_NEW = '''    pm.send('lateralPlan', plan_send)

    if self.center_hint is not None:  # [IONIQ5N_V82_CENTER_CALL] after sending: it can neither change nor delay the plan
      try:
        self.center_hint.update(sm, self.LP, self.pathOffset, self.lanelines_active and plan_send.valid)
      except Exception:
        self.center_hint = None
        cloudlog.exception("center hint off")
'''

LP_CURVE_PARAM_OLD = '''      self.lateralPathCost = self.params.get_float("LatMpcPathCost") * 0.01
'''
LP_CURVE_PARAM_NEW = '''      try:  # [IONIQ5N_V83_CURVE_CENTER_PARAM] before the reboot after an update the old Params build does not know the key
        self.curve_center = self.params.get_bool("PatchCanCurveCenter")
      except Exception:
        self.curve_center = False
      self.lateralPathCost = self.params.get_float("LatMpcPathCost") * 0.01
'''
LP_CURVE_RADIUS_OLD = '''    p = np.column_stack([self.v_plan, lateral_factor])
'''
LP_CURVE_RADIUS_NEW = '''    if self.curve_center:  # [IONIQ5N_V83_CURVE_CENTER] how far the camera swings outwards per yaw rate, measured on drive logs
      lateral_factor = np.clip(1.85 - 0.0013 * self.v_plan**2, 0.0, np.inf)
    p = np.column_stack([self.v_plan, lateral_factor])
'''

CM_VTURN_OLD = """  def vturn_speed(self, CS, sm):
    result = curve_speed(sm['modelV2'], CS.vEgo, self.autoCurveSpeedFactor,
                         self.carrot_serv.autoCurveSpeedLowerLimit,
                         speed_ratio=CS.vCluRatio, a_ego=CS.aEgo)"""
CM_VTURN_NEW = """  def vturn_speed(self, CS, sm):  # [IONIQ5N_V50_CM_VTURN]
    result = curve_speed(sm['modelV2'], CS.vEgo, self.autoCurveSpeedFactor,
                         self.carrot_serv.get_effective_curve_lower_limit(sm),
                         speed_ratio=CS.vCluRatio, a_ego=CS.aEgo)"""

# ---------------------------------------------------------------------------
# 7. (v6.0: signal_road_policy.py dropped — upstream 40d6e529 ships navi_motorway + carState.naviMotorway)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# 8. tbt_signal.py (v4: Support BOTH left (1) and right (2) native TBT/overtake lamp lease)
# ---------------------------------------------------------------------------
TBT_SIGNAL_FULL = '''"""Short native lamp permissions; the persistent lamp-isolation mask remains."""
# [IONIQ5N_V60_TBT_SIGNAL]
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


def bluetooth_lane_direction(journal, now):
  """Only a fresh, accepted remote tap can promote its own real lamp to driver input."""
  stamp, direction = journal.get('time'), journal.get('direction')
  request, mask = journal.get('bluetooth_lane_request'), journal.get('mask', 0)
  if (type(stamp) in (int, float) and math.isfinite(stamp) and 0 <= now-stamp < .2 and
      type(direction) is int and direction in (1, 2) and type(mask) is int and mask in (1, 2, 3) and mask & direction and
      isinstance(request, str) and 0 < len(request) <= 100):
    return direction
  return 0
'''

# ---------------------------------------------------------------------------
# 9. atc_gap.py (v6.0: Preserve upstream target_front_clear + speed-scaled L/R front gap)
# ---------------------------------------------------------------------------
ATC_GAP_FULL = '''"""Shared speed-scaled front-gap admission for ATC / NOO / Auto-Overtake (Left & Right)."""
# [IONIQ5N_V60_ATC_GAP]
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
        continue  # Rear admission is handled by OEM BSD + 0x162/0x1EA 15m rear gate.
      relative_speed = lead.vRel
      if not math.isfinite(relative_speed):
        return False
      if distance < min_now or (distance + relative_speed * FRONT_PREDICT_SEC) < min_pred:
        return False
    return True
  except (AttributeError, TypeError, ValueError):
    return False


def target_front_clear(radar, *, left=False, v_ego=None, gap_sec=DEFAULT_GAP_SEC, cs=None):
  return side_front_clear(radar, 'left' if left else 'right', v_ego=v_ego, gap_sec=gap_sec, cs=cs)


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
DH_IMPORT_TBT_OLD = "from openpilot.common.tbt_signal import lane_request, bluetooth_lane_direction"
DH_IMPORT_TBT_NEW = "from openpilot.common.tbt_signal import lane_request, lane_request_direction, bluetooth_lane_direction  # [IONIQ5N_V60_DH_IMPORT]"

DH_IMPORT_GAP_OLD = "from openpilot.selfdrive.controls.lib.desire_lib.atc_gap import target_front_clear"
DH_IMPORT_GAP_NEW = "from openpilot.selfdrive.controls.lib.desire_lib.atc_gap import target_front_clear, right_front_clear, left_front_clear, side_front_clear  # [IONIQ5N_V60_DH_GAP]"

DH_INIT_OLD = "    self.tbt_lane_signal = False"
DH_INIT_NEW = """    self.tbt_lane_signal = False  # [IONIQ5N_V50_DH_INIT]
    self.tbt_lane_signal_dir = BLINKER_NONE
    self.tbt_lamp_lit_dir = BLINKER_NONE
    self.tbt_lamp_lit_since = 0.0
    self.atc_repeat_time = 0.0
    self._tbt_admitted = False
    self._turn_peak_steer = 0.0
    self._turn_yaw_accum = 0.0
    self._turn_end_confirm = 0
    self._atc_turn_gate_open = False
    self._atc_turn_gate_type = ""
    self._atc_turn_gate_last_td = 999.0
    self._turn_pulse_timer = 0.0
    self._turn_pulse_frames = 0
    self._turn_pulse_wait_s = 0.0
    self._turn_gentle_end_confirm = 0
    self._manual_turn_promo_dir = BLINKER_NONE
    self.patchCanLeftAtcAutoLc = True
    self.patchCanLowSpeedManualTurn = True
    self.patchCanSideSafeGapSec = 0.9
    self.patchCanKickEnabled = False"""

DH_PARAMS_TBT_OLD = "      self.tbt_lane_signal = bool(self.kick_supported and kick and mode == 2 and lane_request(journal, now))"
DH_PARAMS_TBT_NEW = """      _tbt_req, _tbt_dir = lane_request_direction(journal, now) if (self.kick_supported and kick and mode == 2) else (None, 0)  # [IONIQ5N_V4_DH_TBT]
      self.tbt_lane_signal = bool(_tbt_req)
      self.tbt_lane_signal_dir = (BLINKER_LEFT if _tbt_dir == 1 else BLINKER_RIGHT if _tbt_dir == 2 else BLINKER_NONE)
      self.patchCanKickEnabled = bool(self.kick_supported and kick and mode == 2)"""

DH_PARAMS_100_ANCHOR = "      self.laneChangeLeverWait = self.params.get_bool(\"LaneChangeLeverWait\")"
DH_PARAMS_100_ADD = """      def _dh_read_patch_int(k, dflt):  # [IONIQ5N_V791_DH_PARAMS]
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
      self.patchCanLowSpeedManualTurn = bool(_dh_read_patch_int("PatchCanLowSpeedManualTurn", 1))
      self.patchCanSideSafeGapSec = max(0.5, min(1.5, float(_dh_read_patch_int("PatchCanSideSafeGapSec", 9)) * 0.1))
      self.patchCanDistOffsetM = max(-20.0, min(20.0, float(_dh_read_patch_int("PatchCanDistOffsetM", 0))))"""

DH_TURN_HOLD_OLD = """    if maneuver_type == "turn" and abs(carstate.steeringAngleDeg) > 80 and orientation_rate_future < orientation_rate:
      self.turn_disable_count = int(10.0 / DT_MDL)
    else:
      self.turn_disable_count = max(0, self.turn_disable_count - 1)"""
DH_TURN_HOLD_NEW = """    _steer_raw = float(getattr(carstate, "steeringAngleDeg", 0.0))  # [IONIQ5N_V802_TURN_HOLD_STURN]
    _steer_abs = abs(_steer_raw) if math.isfinite(_steer_raw) else 0.0
    _v_turn_now = float(getattr(carstate, "vEgo", 0.0))
    _turn_moving = math.isfinite(_v_turn_now) and _v_turn_now > 0.3
    if maneuver_type == "turn":
      if math.isfinite(_steer_raw):
        if _steer_abs >= getattr(self, "_turn_peak_steer", 0.0) and _steer_abs >= 20.0:
          self._turn_peak_sign = 1 if _steer_raw > 0.0 else -1
        self._turn_peak_steer = max(getattr(self, "_turn_peak_steer", 0.0), _steer_abs)
      if _turn_moving:
        _gyro_yr = getattr(carstate, "yawRate", None)
        if _gyro_yr is not None and math.isfinite(float(_gyro_yr)) and (abs(float(_gyro_yr)) > 1e-4 or _steer_abs < 20.0):
          _yr_meas = abs(float(_gyro_yr))
        else:
          _yr_meas = abs(float(modeldata.orientationRate.z[0])) if len(modeldata.orientationRate.z) > 0 else 0.0
        if math.isfinite(_yr_meas):
          self._turn_yaw_accum = getattr(self, "_turn_yaw_accum", 0.0) + _yr_meas * DT_MDL
    else:
      self._turn_peak_steer = 0.0
      self._turn_peak_sign = 0
      self._turn_yaw_accum = 0.0
    _yr0_now = abs(float(modeldata.orientationRate.z[0])) if len(modeldata.orientationRate.z) > 0 else 0.0
    _yr10_1s = abs(float(modeldata.orientationRate.z[10])) if len(modeldata.orientationRate.z) > 10 else orientation_rate_future
    _yr_fin = math.isfinite(_yr0_now) and math.isfinite(_yr10_1s)
    # Port of PR #608 turn_done: after 60 deg real accumulated yaw (vEgo > 0.3 m/s), hold until 1s-ahead
    # planned yaw rate eases below max(40% current, 5 deg/s) (exit lane lined up), or hard cap at 150 deg.
    _model_eased = _yr_fin and (_yr10_1s < max(0.40 * _yr0_now, math.radians(5.0)))
    _turn_done = (self._turn_yaw_accum >= math.radians(150.0)) or (self._turn_yaw_accum >= math.radians(60.0) and _model_eased)
    _done_high_steer = (_turn_done and _steer_abs > 80.0 and orientation_rate_future < orientation_rate)
    _done_unwound = (_turn_done and self._turn_peak_steer >= 55.0 and _steer_abs <= max(45.0, self._turn_peak_steer * 0.65))
    _done_gentle = (
      self._turn_peak_steer >= 55.0 and self._turn_yaw_accum >= math.radians(38.0) and
      _steer_abs <= 25.0 and _yr_fin and _yr10_1s < math.radians(4.0)
    )
    if maneuver_type == "turn" and _turn_moving and (_done_high_steer or _done_unwound):
      self._turn_end_confirm = getattr(self, "_turn_end_confirm", 0) + 1
    else:
      self._turn_end_confirm = 0
    if maneuver_type == "turn" and _turn_moving and _done_gentle:
      self._turn_gentle_end_confirm = getattr(self, "_turn_gentle_end_confirm", 0) + 1
    else:
      self._turn_gentle_end_confirm = 0
    _prev_turn_dis = self.turn_disable_count
    if self._turn_end_confirm >= round(0.35 / DT_MDL) or self._turn_gentle_end_confirm >= round(0.45 / DT_MDL):
      self.turn_disable_count = int(6.0 / DT_MDL)
      if _prev_turn_dis == 0:
        self._turn_done_sign = getattr(self, "_turn_peak_sign", 0)
        self._turn_rev_confirm = 0
        self._turn_rev_seen = False
    else:
      self.turn_disable_count = max(0, self.turn_disable_count - 1)
    _done_sgn = getattr(self, "_turn_done_sign", 0)
    if self.turn_disable_count > 0 and _done_sgn != 0 and _turn_moving and math.isfinite(_steer_raw):
      _opp_steer = _steer_raw * _done_sgn
      if _opp_steer <= -25.0:
        self._turn_rev_confirm = getattr(self, "_turn_rev_confirm", 0) + 1
        if self._turn_rev_confirm >= round(0.25 / DT_MDL):
          self._turn_rev_seen = True
      else:
        self._turn_rev_confirm = 0
      _atc_cur = getattr(self, "atc_type", "")
      _atc_opp = ((_done_sgn > 0 and _atc_cur == "turn right") or (_done_sgn < 0 and _atc_cur == "turn left"))
      _atc_same = ((_done_sgn > 0 and _atc_cur == "turn left") or (_done_sgn < 0 and _atc_cur == "turn right"))
      _last_td = float(getattr(self, "_atc_turn_gate_last_td", 999.0))
      _td_ok = (not _atc_same) or (math.isfinite(_last_td) and _last_td > 0.0)
      if getattr(self, "_turn_rev_seen", False) and (_atc_opp or (_opp_steer >= 20.0 and _td_ok)):
        self.turn_disable_count = 0
        self._turn_peak_steer = 0.0
        self._turn_peak_sign = 0
        self._turn_yaw_accum = 0.0
        self._turn_end_confirm = 0
        self._turn_gentle_end_confirm = 0
        self._turn_done_sign = 0
        self._turn_rev_confirm = 0
        self._turn_rev_seen = False
    elif self.turn_disable_count == 0:
      self._turn_done_sign = 0
      self._turn_rev_confirm = 0
      self._turn_rev_seen = False"""

DH_TBT_ADMIT_OLD = """    requested = self.bluetooth_lane_signal or (BLINKER_RIGHT if self.tbt_lane_signal else BLINKER_NONE)
    if (requested and valid and lamps == requested and st == BLINKER_NONE and
        self._manual_signal_direction == BLINKER_NONE and carstate.vEgo >= LANE_CHANGE_SPEED_MIN and
        (self.bluetooth_lane_signal or not carstate.steeringPressed) and not getattr(carstate, 'blinkerLever', 0) and
        getattr(carstate, 'turnSignalDriverValid', False) and getattr(carstate, 'turnSignalDriverDirection', 0) == 0):
      st = requested
      self.tbt_lane_input = bool(self.tbt_lane_signal and not self.bluetooth_lane_signal)"""
DH_TBT_ADMIT_NEW = """    _now_sig = time.monotonic()  # [IONIQ5N_V72_PRE_SIGNAL]
    self._tbt_admitted = False
    if lamps in (BLINKER_LEFT, BLINKER_RIGHT):
      if self.tbt_lamp_lit_dir != lamps:
        self.tbt_lamp_lit_dir = lamps
        self.tbt_lamp_lit_since = _now_sig
    else:
      self.tbt_lamp_lit_dir = BLINKER_NONE
      self.tbt_lamp_lit_since = 0.0
    _tbt_dir_req = self.tbt_lane_signal_dir if self.tbt_lane_signal_dir in (BLINKER_LEFT, BLINKER_RIGHT) else BLINKER_NONE
    requested = self.bluetooth_lane_signal or _tbt_dir_req
    if (requested and valid and lamps == requested and st == BLINKER_NONE and
        self._manual_signal_direction == BLINKER_NONE and carstate.vEgo >= LANE_CHANGE_SPEED_MIN and
        (self.bluetooth_lane_signal or not carstate.steeringPressed) and not getattr(carstate, 'blinkerLever', 0) and
        getattr(carstate, 'turnSignalDriverValid', False) and getattr(carstate, 'turnSignalDriverDirection', 0) == 0):
      if self.bluetooth_lane_signal:
        st = self.bluetooth_lane_signal
      elif self.tbt_lamp_lit_dir == _tbt_dir_req and self.tbt_lamp_lit_since > 0.0 and (_now_sig - self.tbt_lamp_lit_since) >= 1.0:
        # Require visible physical blinker pre-signal (>= 1.0s) before admitting auto lane change steering!
        st = _tbt_dir_req
        self._tbt_admitted = True
        self.tbt_lane_input = True"""

DH_MANUAL_LEFT_OLD = """    atc_lane_change_manual_only = (
      atc_lane_change_requested and
      not driver_enabled and
      self.atc_type in ("fork left", "atc left")
    )"""
DH_MANUAL_LEFT_NEW = """    atc_lane_change_manual_only = (  # [IONIQ5N_V74_LEFT_AUTO]
      atc_lane_change_requested and
      not driver_enabled and
      self.atc_type in ("fork left", "atc left") and
      not self.patchCanLeftAtcAutoLc
    )"""

DH_DASHED_CLEAR_OLD = """    atc_inputs_clear = (
      right_atc_lane_change and
      self.lane_change_state == LaneChangeState.preLaneChange and self.laneChangeNeedTorque == 0 and
      (not self.next_lane_change or self.atc_repeat_crossed) and
      atc_valid and lateral_active and carstate.canValid and not trailer_maneuver_blocked and
      math.isfinite(v_ego) and not below_lane_change_speed and not carstate.steeringPressed and not self.desire_disable_count and
      not getattr(carstate, 'cruiseCancelState', False) and str(getattr(carstate, 'gearShifter', '')) == 'drive' and
      not getattr(carstate, 'steerFaultTemporary', True) and not getattr(carstate, 'steerFaultPermanent', True) and
      line_stamp > 0 and 0 <= atc_now - line_stamp < .35 and
      side.lane_change_available and side.bsd_hold_counter == 0 and not side.side_object_detected and
      not target_bsd and getattr(carstate, 'tbtRearInputsAvailable', False) and target_front_clear(radarState, left=target_left)
    )
    # Only known white/blue dashed and inner-dashed lines qualify for continuous retry.
    atc_dashed_clear = atc_inputs_clear and side.lane_line_info_raw in (10, 15, 30, 35)"""
DH_DASHED_CLEAR_NEW = """    _is_left_atc = (self.atc_type in ('fork left', 'atc left'))  # [IONIQ5N_V81_SAFE_GATE]
    _side_name = 'left' if _is_left_atc else 'right'
    _rear_blk = getattr(carstate, 'tbtLeftRearBlocked', True) if _is_left_atc else getattr(carstate, 'tbtRightRearBlocked', True)
    _bsd_now = getattr(carstate, 'leftBlindspot', True) if _is_left_atc else getattr(carstate, 'rightBlindspot', True)
    _exp_lamp = BLINKER_LEFT if _is_left_atc else BLINKER_RIGHT
    # The lamp must still be driven: carState reports it for about 0.5 s after its request ended.
    _lamp_pre_ok = (self.tbt_lamp_lit_dir == _exp_lamp and self.tbt_lamp_lit_since > self.atc_repeat_time and (atc_now - self.tbt_lamp_lit_since) >= 1.0 and
                    0. <= atc_now - self.indicator_journal_time < .2)
    # Upstream changes lanes to the right by itself without a lamp when the kick is off; to the left it never does.
    _lamp_ok = _lamp_pre_ok or (not self.patchCanKickEnabled and not _is_left_atc)
    _atc_dir_allowed = right_atc_lane_change or (self.atc_type in ('fork right', 'atc right')) or (self.patchCanLeftAtcAutoLc and _is_left_atc)
    _atc_no_enterable_lane = (
      atc_lane_change_only and side is not None and
      self.lane_change_state in (LaneChangeState.off, LaneChangeState.preLaneChange) and
      (self._is_last_lane(side) or side.lane_line_info_raw not in (10, 15, 30, 35))
    )
    _manual_driver_enabled = driver_enabled and not getattr(self, "_tbt_admitted", False)
    _outer_edge_clear = False
    try:
      _re_idx = 0 if self.atc_type == 'turn left' else 1
      if len(modeldata.roadEdges) > _re_idx and len(modeldata.roadEdges[_re_idx].y) > 0:
        _re_y0 = float(modeldata.roadEdges[_re_idx].y[0])
        if math.isfinite(_re_y0) and abs(_re_y0) >= 3.3:
          _outer_edge_clear = True
    except Exception:
      _outer_edge_clear = False
    _confirmed_outer_lane = (
      side is not None and
      getattr(getattr(side, "lane_exist_count", None), "counter", 0) > int(0.2 / DT_MDL) and
      (side.lane_line_info_raw // 10 in (1, 3)) and side.lane_width >= 2.6 and
      (side.lane_available or _outer_edge_clear)
    )
    _atc_wrong_lane_turn = (
      not _manual_driver_enabled and self.atc_type in ('turn left', 'turn right') and side is not None and
      self.turn_direction == TurnDirection.none and (
        (_confirmed_outer_lane and v_ego > (8.0 / 3.6)) or
        (v_ego > (35.0 / 3.6) and (side.lane_line_info_raw // 10 in (1, 3)) and
         (side.lane_available or side.edge_available) and side.lane_width >= 2.6)
      )
    )
    _td_can = float(getattr(carrotMan, 'xDistToTurn', 0.0)) if carrotMan is not None else 0.0
    _ti_can = int(getattr(carrotMan, 'xTurnInfo', 0)) if carrotMan is not None else 0
    _ext_route_on = bool(getattr(carrotMan, 'externalRouteActive', False)) if carrotMan is not None else False
    _pure_can_atc_turn = (
      not _manual_driver_enabled and self.atc_type in ('turn left', 'turn right') and
      _ti_can in (1, 2) and not _ext_route_on
    )
    _prev_gate_td = getattr(self, '_atc_turn_gate_last_td', 999.0)
    if (self.atc_type not in ('turn left', 'turn right') or self.turn_disable_count > 0 or
        self.atc_type != getattr(self, '_atc_turn_gate_type', '') or
        not math.isfinite(_td_can) or _td_can > 130.0 or _td_can > _prev_gate_td + 15.0):
      self._atc_turn_gate_open = False
    self._atc_turn_gate_type = self.atc_type if self.atc_type in ('turn left', 'turn right') else ''
    self._atc_turn_gate_last_td = _td_can if (self._atc_turn_gate_type and math.isfinite(_td_can)) else 999.0
    _atc_turn_early_block = False
    if _pure_can_atc_turn:
      _dist_off_raw = float(getattr(self, 'patchCanDistOffsetM', 0.0))
      _dist_off = max(-20.0, min(20.0, _dist_off_raw)) if math.isfinite(_dist_off_raw) else 0.0
      _td_eff = (_td_can - _dist_off) if math.isfinite(_td_can) else math.nan
      _gate_steer = float(getattr(carstate, 'steeringAngleDeg', 0.0))
      _gate_steer_fin = math.isfinite(_gate_steer)
      if not getattr(self, '_atc_turn_gate_open', False) and math.isfinite(_td_eff):
        _ve_gate = float(v_ego) if math.isfinite(v_ego) else 0.0
        _gate_hit = False
        if self.atc_type == 'turn right':
          if _td_eff <= max(32.0, _ve_gate * 1.8):
            _gate_hit = True
          elif 0.0 < _td_can <= 46.0:
            if _gate_steer_fin and _gate_steer <= -25.0:
              _gate_hit = True
            else:
              try:
                if len(modeldata.roadEdges) > 1:
                  _re1 = modeldata.roadEdges[1].y
                  if len(_re1) > 8:
                    _re1_0, _re1_8 = float(_re1[0]), float(_re1[8])
                    if math.isfinite(_re1_0) and math.isfinite(_re1_8) and (_re1_8 - _re1_0) >= 2.2 and _re1_8 >= 5.5:
                      _gate_hit = True
              except Exception:
                pass
        elif self.atc_type == 'turn left':
          if _td_eff <= max(35.0, _ve_gate * 1.8):
            _gate_hit = True
          elif 0.0 < _td_can <= 48.0:
            if _gate_steer_fin and _gate_steer >= 25.0:
              _gate_hit = True
            else:
              try:
                if len(modeldata.roadEdges) > 0:
                  _re0 = modeldata.roadEdges[0].y
                  if len(_re0) > 8:
                    _re0_0, _re0_8 = float(_re0[0]), float(_re0[8])
                    if math.isfinite(_re0_0) and math.isfinite(_re0_8) and (_re0_0 - _re0_8) >= 2.5 and _re0_8 <= -7.0:
                      _gate_hit = True
              except Exception:
                pass
        if _gate_hit:
          self._atc_turn_gate_open = True
      if not getattr(self, '_atc_turn_gate_open', False):
        if self.turn_direction != TurnDirection.none and math.isfinite(_td_eff) and _td_eff > 48.0 and (not _gate_steer_fin or abs(_gate_steer) < 45.0):
          self.turn_direction = TurnDirection.none
        if self.turn_direction == TurnDirection.none:
          _atc_turn_early_block = True
    if _atc_no_enterable_lane or _atc_wrong_lane_turn or _atc_turn_early_block:
      desire_enabled = False
    _promo_dir_chk = getattr(self, "_manual_turn_promo_dir", BLINKER_NONE)
    if (_promo_dir_chk != BLINKER_NONE and (
      not getattr(self, "patchCanLowSpeedManualTurn", True) or
      not lateral_active or not _manual_driver_enabled or not desire_enabled or side is None or
      blinker_state != _promo_dir_chk or self.turn_disable_count > 0 or self.desire_disable_count > 0 or
      self.lane_change_timer > LANE_CHANGE_TIME_MAX or trailer_maneuver_blocked or
      not math.isfinite(v_ego) or v_ego >= (40.0 / 3.6)
    )):
      self._manual_turn_promo_dir = BLINKER_NONE
    atc_inputs_clear = (
      atc_lane_change_only and not _atc_no_enterable_lane and _atc_dir_allowed and side is not None and _lamp_ok and
      self.lane_change_state == LaneChangeState.preLaneChange and self.laneChangeNeedTorque == 0 and
      (not self.next_lane_change or self.atc_repeat_crossed) and
      atc_valid and lateral_active and carstate.canValid and not trailer_maneuver_blocked and
      math.isfinite(v_ego) and not below_lane_change_speed and not carstate.steeringPressed and not self.desire_disable_count and
      not getattr(carstate, 'cruiseCancelState', False) and str(getattr(carstate, 'gearShifter', '')) == 'drive' and
      not getattr(carstate, 'steerFaultTemporary', True) and not getattr(carstate, 'steerFaultPermanent', True) and
      line_stamp > 0 and 0 <= atc_now - line_stamp < .35 and
      side.lane_change_available and side.bsd_hold_counter == 0 and not side.side_object_detected and
      not _bsd_now and getattr(carstate, 'tbtRearInputsAvailable', False) and
      not _rear_blk and side_front_clear(radarState, _side_name, v_ego=v_ego, gap_sec=self.patchCanSideSafeGapSec, cs=carstate)
    )
    atc_dashed_clear = atc_inputs_clear and side.lane_line_info_raw in (10, 15, 30, 35)"""

DH_TURN_PULSE_OLD = """      elif self.lane_change_state == LaneChangeState.laneChangeStarting and atc_lane_change_only:
        self.auto_turn_signal = self.lane_change_direction
        self.auto_turn_signal_lane_change = True
    return self.desire"""
DH_TURN_PULSE_NEW = """      elif self.lane_change_state == LaneChangeState.laneChangeStarting and atc_lane_change_only:
        self.auto_turn_signal = self.lane_change_direction
        self.auto_turn_signal_lane_change = True
    # [IONIQ5N_V74_TURN_PULSE] Refresh model turn desire (0.15 s / 3-frame pulse every 3.5 s + standstill launch) ONLY while straight
    if self.turn_direction != TurnDirection.none and self.desire in (log.Desire.turnLeft, log.Desire.turnRight):
      _tp_steer = abs(float(getattr(carstate, "steeringAngleDeg", 0.0)))
      _tp_steer_ok = math.isfinite(_tp_steer) and _tp_steer < 20.0
      _tp_yaw_ok = getattr(self, "_turn_yaw_accum", 0.0) < math.radians(15.0)
      _tp_v = float(v_ego) if math.isfinite(v_ego) else 0.0
      _tp_v_ok = _tp_v > 0.35
      if not _tp_v_ok:
        self._turn_pulse_wait_s = getattr(self, "_turn_pulse_wait_s", 0.0) + DT_MDL
      if getattr(self, "_turn_pulse_frames", 0) > 0:
        self._turn_pulse_frames -= 1
        if _tp_steer_ok and _tp_yaw_ok and _tp_v_ok:
          self.desire = log.Desire.none
        else:
          self._turn_pulse_frames = 0
      else:
        self._turn_pulse_timer = getattr(self, "_turn_pulse_timer", 0.0) + DT_MDL
        _launch_refresh = (_tp_v_ok and getattr(self, "_turn_pulse_wait_s", 0.0) >= 2.0)
        if _tp_steer_ok and _tp_yaw_ok and _tp_v_ok and (self._turn_pulse_timer >= 3.5 or _launch_refresh):
          self._turn_pulse_timer = 0.0
          self._turn_pulse_wait_s = 0.0
          self._turn_pulse_frames = max(1, round(0.15 / DT_MDL) - 1)
          self.desire = log.Desire.none
        elif _tp_v_ok:
          self._turn_pulse_wait_s = 0.0
    else:
      self._turn_pulse_timer = 0.0
      self._turn_pulse_frames = 0
      self._turn_pulse_wait_s = 0.0
    return self.desire"""

DH_MANUAL_TURN_PROMO_OLD = """      if self.maneuver_type == "lane_change" and new_type == "turn" and self.lane_change_state not in (
        LaneChangeState.preLaneChange, LaneChangeState.laneChangeStarting
      ):
        self.maneuver_type = "turn"
        self.lane_change_state = LaneChangeState.off"""
DH_MANUAL_TURN_PROMO_NEW = """      _mst_steer = float(getattr(carstate, "steeringAngleDeg", 0.0))  # [IONIQ5N_V81_MANUAL_TURN_PROMO]
      _promo_dir = getattr(self, "_manual_turn_promo_dir", BLINKER_NONE)
      if (_promo_dir != BLINKER_NONE and (
        not getattr(self, "patchCanLowSpeedManualTurn", True) or
        not _manual_driver_enabled or not desire_enabled or side is None or
        blinker_state != _promo_dir or self.turn_disable_count > 0 or
        trailer_maneuver_blocked or not math.isfinite(v_ego) or v_ego >= (40.0 / 3.6)
      )):
        _promo_dir = BLINKER_NONE
      _manual_sharp_turn = (
        getattr(self, "patchCanLowSpeedManualTurn", True) and
        _manual_driver_enabled and desire_enabled and side is not None and
        not trailer_maneuver_blocked and self.turn_disable_count == 0 and
        self.maneuver_type in ("none", "lane_change") and
        self.lane_change_state in (LaneChangeState.off, LaneChangeState.preLaneChange, LaneChangeState.laneChangeStarting) and
        # openpilot itself holds 45 deg on a tight curve. Only the driver's own steering starts this turn; the latch above keeps it.
        carstate.steeringPressed and
        math.isfinite(v_ego) and v_ego < (30.0 / 3.6) and math.isfinite(_mst_steer) and (
          (blinker_state == BLINKER_LEFT and _mst_steer >= 45.0 and carstate.steeringTorque > 0) or
          (blinker_state == BLINKER_RIGHT and _mst_steer <= -45.0 and carstate.steeringTorque < 0)
        )
      )
      if _manual_sharp_turn:
        _promo_dir = blinker_state
      self._manual_turn_promo_dir = _promo_dir
      if _promo_dir != BLINKER_NONE:
        new_type = "turn"
      if _manual_sharp_turn or _promo_dir != BLINKER_NONE or (self.maneuver_type == "lane_change" and new_type == "turn" and self.lane_change_state not in (
        LaneChangeState.preLaneChange, LaneChangeState.laneChangeStarting
      )):
        self.maneuver_type = "turn"
        self.lane_change_state = LaneChangeState.off"""

# v8.1: the turn gates (_atc_turn_early_block, _atc_wrong_lane_turn) keep the state in off, so upstream's blind-spot/front check
# before an automatic turn (preLaneChange only) was skipped. Below 30 km/h upstream does not check either; that is unchanged.
DH_PENDING_TURN_OLD = """        side is not None and self.lane_change_state == LaneChangeState.preLaneChange and
        self.atc_type == ("turn left" if target_left else "turn right") and 0. <= turn_distance <= 40.
      )
      if pending_turn and new_type == "turn":"""
DH_PENDING_TURN_NEW = """        side is not None and (self.lane_change_state == LaneChangeState.preLaneChange or (  # [IONIQ5N_V81_PENDING_FROM_OFF]
          self.lane_change_state == LaneChangeState.off and self.turn_direction == TurnDirection.none and not below_lane_change_speed)) and
        self.atc_type == ("turn left" if target_left else "turn right") and -50. <= turn_distance <= 40.
      )
      # Holding a turn the driver already steers into would start a lane change by driver torque instead.
      _driver_turns_in = carstate.steeringPressed and ((carstate.steeringTorque > 0) if target_left else (carstate.steeringTorque < 0))
      if pending_turn and new_type == "turn" and not _driver_turns_in and turn_distance < 0.:
        new_type = "lane_change"  # past the turn point: a held turn must not start late, even when the way is clear now
      if pending_turn and new_type == "turn" and not _driver_turns_in:"""

# After a confirmed crossing, a new navigation signal (lamp lit >= 1.0 s) may make the next change like a lever press does.
DH_SIGNALLED_REPEAT_OLD = """            if self.next_lane_change and driver_enabled and stalk_press == blinker_state:"""
DH_SIGNALLED_REPEAT_NEW = """            if self.next_lane_change and driver_enabled and (stalk_press == blinker_state or  # [IONIQ5N_V81_SIGNALLED_REPEAT]
                                                             (self._tbt_admitted and self.atc_repeat_crossed and
                                                              self.tbt_lamp_lit_since > self.atc_repeat_time)):"""
# The permission of the finished change is still valid for 1-2 frames. Only a lamp lit after that change asks for the next one.
DH_REPEAT_TIME_OLD = """              self.atc_repeat_crossed = crossed
"""
DH_REPEAT_TIME_NEW = """              self.atc_repeat_crossed = crossed
              self.atc_repeat_time = atc_now  # [IONIQ5N_V81_REPEAT_TIME] the next signal must be lit after this
"""

# Seal auto_lane_change_trigger bypass so pure ATC never crosses solid lines or skips rear/front radar!
DH_SEAL_BYPASS_OLD = """              if can_start and atc_lane_change_only and not torque_applied:
                oem_bsd = getattr(carstate, "leftBlindspotOem" if target_left else "rightBlindspotOem", False)
                can_start = not earlier_exit and not oem_bsd
                # Raw 0 also occurs on cars without OEM lane-type input. Retain their geometry path.
                if right_atc_lane_change and side.lane_line_info_raw != 0:
                  can_start = can_start and (atc_dashed_ready if side.lane_line_info_mod in (0, 5) else atc_inputs_clear)"""
DH_SEAL_BYPASS_NEW = """              # [IONIQ5N_V81_NO_BYPASS] Never allow pure ATC or native TBT/overtake auto-LC to cross solid lines or skip radar/BSD safety!
              if can_start and (right_atc_lane_change or atc_lane_change_only) and not torque_applied:
                oem_bsd = getattr(carstate, "leftBlindspotOem" if target_left else "rightBlindspotOem", False)
                can_start = (not earlier_exit) and (not oem_bsd) and atc_dashed_ready
              if can_start and self.tbt_lane_signal_dir in (BLINKER_LEFT, BLINKER_RIGHT) and driver_enabled and not torque_applied and side is not None:
                _tside = 'left' if self.tbt_lane_signal_dir == BLINKER_LEFT else 'right'
                _trear = getattr(carstate, 'tbtLeftRearBlocked', True) if _tside == 'left' else getattr(carstate, 'tbtRightRearBlocked', True)
                _tbsd = getattr(carstate, 'leftBlindspot', True) if _tside == 'left' else getattr(carstate, 'rightBlindspot', True)
                if (side.lane_line_info_raw not in (10, 15, 30, 35) or _tbsd or _trear or (earlier_exit and _tside in self.atc_type) or not atc_valid or
                    not (line_stamp > 0 and 0 <= atc_now - line_stamp < .35) or self.atc_type.endswith('canceled') or
                    getattr(carstate, _tside + 'BlindspotOem', False) or not getattr(carstate, 'tbtRearInputsAvailable', False) or
                    side.bsd_hold_counter > 0 or side.side_object_detected or
                    not side_front_clear(radarState, _tside, v_ego=v_ego, gap_sec=self.patchCanSideSafeGapSec, cs=carstate)):
                  can_start = False"""

# ---------------------------------------------------------------------------
# 13. tools/jetlink/blink_tbt.py (v4: Symmetric L+R TBT Blinker + Safe Highway Auto-Overtake!)
# ---------------------------------------------------------------------------
BLINK_TBT_FULL = '''"""TBT (Left & Right) + Safe Highway Auto-Overtake physical SPAS indicator controller."""
# [IONIQ5N_V50_BLINK_TBT]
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
DRIVER_REARM_SEC = 4.0
SOFT_REARM_MAX = 2
DRIVER_TOUCH_REARM_MAX = 3
GEOM_FLICKER_GRACE_SEC = 0.20
GEOM_FLICKER_BUDGET_SEC = 0.25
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
      if not (meta.laneChangeAvailableLeft and 2.35 < meta.laneWidthLeft < 5.0):
        return False
      if not all(math.isfinite(model.roadEdges[0].y[i]) and
                 model.laneLines[1].y[i] - model.roadEdges[0].y[i] >= 2.5 for i in (0, 4, 8)):
        return False
      _wide_left_edge = all(model.laneLines[1].y[i] - model.roadEdges[0].y[i] >= 2.65 for i in (0, 4, 8))
      if not (model.laneLineProbs[1] > .5 and (model.laneLineProbs[0] > .25 or _wide_left_edge)):
        return False
      # Strictly dashed white (10, 15) or blue (30, 35) — NEVER yellow center line (2x) or solid!
      return cs.leftLaneLine in (10, 15, 30, 35)
    else:
      if getattr(cs, 'rightBlindspot', True) or getattr(cs, 'tbtRightRearBlocked', True):
        return False
      if not getattr(cs, 'tbtRearInputsAvailable', False):
        return False
      if not (meta.laneChangeAvailableRight and 2.35 < meta.laneWidthRight < 5.0):
        return False
      if not all(math.isfinite(model.roadEdges[1].y[i]) and
                 model.roadEdges[1].y[i] - model.laneLines[2].y[i] >= 2.5 for i in (0, 4, 8)):
        return False
      _wide_right_edge = all(model.roadEdges[1].y[i] - model.laneLines[2].y[i] >= 2.65 for i in (0, 4, 8))
      if not (model.laneLineProbs[2] > .5 and (model.laneLineProbs[3] > .25 or _wide_right_edge)):
        return False
      return cs.rightLaneLine in (10, 15, 30, 35)
  except (AttributeError, IndexError, TypeError, ValueError):
    return False


def side_hard_safety_ok(cs, side):
  """Check hard vehicle & safety gates (BSD, rear radar, dashed line, CAN/fault/gear/speed) that NEVER use flicker grace."""
  try:
    if not (math.isfinite(cs.vEgo) and cs.vEgo >= INDICATOR_SPEED_MIN and
            str(cs.gearShifter) == 'drive' and cs.canValid and not cs.trailerConnected and
            not cs.steeringPressed and not cs.steerFaultTemporary and not cs.steerFaultPermanent):
      return False
    if side == 'left':
      return (not getattr(cs, 'leftBlindspot', True) and not getattr(cs, 'tbtLeftRearBlocked', True) and
              getattr(cs, 'tbtRearInputsAvailable', False) and cs.leftLaneLine in (10, 15, 30, 35))
    return (not getattr(cs, 'rightBlindspot', True) and not getattr(cs, 'tbtRightRearBlocked', True) and
            getattr(cs, 'tbtRearInputsAvailable', False) and cs.rightLaneLine in (10, 15, 30, 35))
  except (AttributeError, TypeError, ValueError):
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
    self.geom_drop_since = None
    self.geom_drop_total = 0.0
    self.started = 0.0
    self.completed = 0.0
    self.cancelled_at = 0.0
    self.cancelled_hard = False
    self.cancel_reason = ''
    self.soft_rearm_count = 0
    self.driver_rearm_count = 0
    self.last_distance = None
    self.last_time = None
    self.reason = 'idle'
    self.display_only = False
    self.side = 'right'

  def _reset_maneuver(self, reason):
    self.phase, self.ready_since, self.geom_drop_since, self.last_distance = 'idle', None, None, None
    self.geom_drop_total = 0.0
    self.cancelled_hard = False
    self.cancel_reason = ''
    self.soft_rearm_count = 0
    self.driver_rearm_count = 0
    self.reason = reason

  def cancel(self, reason, now=0.0, hard=False):
    was_hard = (self.phase == 'cancelled' and self.cancelled_hard)
    self.phase, self.ready_since, self.geom_drop_since, self.reason = 'cancelled', None, None, reason
    self.geom_drop_total = 0.0
    self.cancelled_at = now
    self.cancelled_hard = bool(hard) or was_hard
    self.cancel_reason = reason
    return None

  def update(self, now, *, enabled, valid, cs, model, nav, manual=False, busy=False,
             front_clear=False, front_clear_left=False, left_enabled=False,
             distance_limit=TBT_DISTANCE_MAX_M):
    prev_time = self.last_time
    gap = prev_time is not None and not 0 <= now - prev_time <= .35
    dt = max(0.0, min(0.35, now - prev_time)) if (prev_time is not None and not gap) else 0.05
    self.last_time = now
    if not enabled or not math.isfinite(distance_limit) or not 0 < distance_limit <= RIGHT_LANE_CHANGE_MAX_M:
      self._reset_maneuver('disabled')
      return None
    if not valid or gap:
      self.ready_since, self.geom_drop_since, self.geom_drop_total = None, None, 0.0
      return self.cancel('inputs', now, hard=False) if self.phase in ('waiting', 'changing', 'finishing') else None

    # A change that has begun goes on after a touch or a route change, so its signal stays on too. Counter-steering refuses it.
    # "busy" does not matter here: a push along the change makes DesireHelper ask for the same signal through the ATC source.
    state, direction = str(model.meta.laneChangeState), str(model.meta.laneChangeDirection)
    crossing = (self.phase in ('waiting', 'changing', 'finishing') and now - self.started <= MANEUVER_TIMEOUT_SEC and
                state in ('laneChangeStarting', 'laneChangeFinishing') and direction == self.side)
    countered = cs.steeringPressed and (cs.steeringTorque < 0 if self.side == 'left' else cs.steeringTorque > 0)
    if crossing and not (countered or manual or (cs.rightBlinker if self.side == 'left' else cs.leftBlinker)):
      self.phase = self.reason = 'finishing' if state == 'laneChangeFinishing' else 'changing'
      return ('tbt_display' if self.display_only else 'lane', self.side)

    distance = nav.xDistToTurn
    if nav.xTurnInfo in (2, 4):
      req_side = 'right'
      side_front_ok = front_clear
    elif left_enabled and nav.xTurnInfo in (1, 3):
      req_side = 'left'
      side_front_ok = front_clear_left
    else:
      self._reset_maneuver('route')
      return None

    if not math.isfinite(distance) or distance <= 0 or distance > distance_limit:
      self._reset_maneuver('route')
      return None
    if req_side != self.side and self.phase in ('idle', 'cancelled', 'cooldown'):
      self.side = req_side
      self._reset_maneuver('idle')
    elif req_side != self.side:
      return self.cancel('side_changed', now, hard=False)

    if str(getattr(model.meta, 'desire', 'none')) in ('turnLeft', 'turnRight'):
      return self.cancel('turn_started', now, hard=True)
    previous, self.last_distance = self.last_distance, distance
    if previous is not None and distance > previous + 30:
      if self.phase in ('waiting', 'changing', 'finishing'):
        return self.cancel('route_jump', now, hard=False)
      if self.phase == 'cancelled' and self.cancel_reason in ('turn_started', 'driver_opposite'):
        self._reset_maneuver('route_next')
      elif self.phase == 'idle':
        self.ready_since, self.geom_drop_since, self.geom_drop_total = None, None, 0.0
    if str(nav.atcType).endswith('canceled'):  # the driver refused this fork, not the next route point
      return self.cancel('driver_opposite', now, hard=True)
    opp_blinker = cs.rightBlinker if self.side == 'left' else cs.leftBlinker
    if manual or opp_blinker:
      if self.phase == 'idle':
        self.ready_since, self.geom_drop_since, self.geom_drop_total, self.reason = None, None, 0.0, 'driver'
        return None
      return self.cancel('driver', now, hard=True)
    if cs.steeringPressed:
      if self.phase == 'idle':
        self.ready_since, self.geom_drop_since, self.geom_drop_total, self.reason = None, None, 0.0, 'driver'
        return None
      if self.phase == 'cancelled':
        if not self.cancelled_hard:
          self.cancelled_at = now
        return None
      # Counter-steering during the change refuses it. Any other touch may be tried again.
      refused = countered and (crossing or self.phase in ('changing', 'finishing'))
      return self.cancel('driver_opposite' if refused else 'driver', now, hard=refused)
    if busy and self.phase in ('waiting', 'changing', 'finishing'):
      return self.cancel('atc', now, hard=False)

    state, direction = str(model.meta.laneChangeState), str(model.meta.laneChangeDirection)
    active = state in ('laneChangeStarting', 'laneChangeFinishing')
    if self.phase == 'cancelled':
      if self.cancelled_hard or active or cs.leftBlinker or cs.rightBlinker:
        return None
      if now - self.cancelled_at < DRIVER_REARM_SEC:
        return None
      if self.cancel_reason == 'driver':
        if self.driver_rearm_count >= DRIVER_TOUCH_REARM_MAX:
          self.cancelled_hard = True
          return None
        self.driver_rearm_count += 1
      else:
        if self.soft_rearm_count >= SOFT_REARM_MAX:
          self.cancelled_hard = True
          return None
        self.soft_rearm_count += 1
      self.phase, self.ready_since, self.geom_drop_since, self.geom_drop_total = 'idle', None, None, 0.0
      self.reason = 'rearmed'

    if self.phase in ('waiting', 'changing', 'finishing'):
      if now - self.started > MANEUVER_TIMEOUT_SEC or (active and direction != self.side):
        return self.cancel('maneuver', now, hard=False)
      if active:
        self.phase = 'finishing' if state == 'laneChangeFinishing' else 'changing'
      elif self.phase == 'finishing':
        self.phase, self.completed, self.ready_since, self.geom_drop_since = 'cooldown', now, None, None
        self.geom_drop_total = 0.0
        self.soft_rearm_count = 0
        self.driver_rearm_count = 0
        self.reason = 'completed'
        return None
      elif self.phase == 'changing':
        return self.cancel('interrupted', now, hard=True)
      elif now - self.started >= START_TIMEOUT_SEC and not self.display_only:
        return self.cancel('start_timeout', now, hard=False)
      elif not side_front_ok:
        return self.cancel('front', now, hard=False)
      elif not candidate(cs, model, nav, distance_limit, side=self.side):
        return self.cancel('start', now, hard=False)
      self.reason = self.phase
      return ('tbt_display' if self.display_only else 'lane', self.side)

    if self.phase == 'cooldown' and now - self.completed < REPEAT_DELAY_SEC:
      return None
    expected_atc = ('atc left', 'fork left') if self.side == 'left' else ('atc right', 'fork right')
    preparing = (state == 'preLaneChange' and direction == self.side and nav.atcType in expected_atc)
    _side_mask_bit = 1 if self.side == 'left' else 2
    if cs.vEgo >= LANE_CHANGE_SPEED_MIN and (getattr(model.meta, 'indicatorIsolationMask', 0) & _side_mask_bit):
      self.ready_since, self.geom_drop_since, self.geom_drop_total, self.reason = None, None, 0.0, 'isolation'
      return None
    if not (math.isfinite(cs.vEgo) and cs.vEgo >= INDICATOR_SPEED_MIN):
      self.ready_since, self.geom_drop_since, self.geom_drop_total = None, None, 0.0
      self.reason = 'idle'
      return None
    hard_block = (state != 'off' and not preparing) or cs.leftBlinker or cs.rightBlinker or busy or not side_front_ok or not side_hard_safety_ok(cs, self.side)
    if hard_block:
      self.ready_since, self.geom_drop_since, self.geom_drop_total = None, None, 0.0
      self.reason = 'waiting_conditions'
      return None
    if not candidate(cs, model, nav, distance_limit, side=self.side):
      # Allow brief <= 0.20s outer-line/taper flicker (cumulative budget <= 0.25s) ONLY when hard safety is OK
      if self.ready_since is not None:
        self.geom_drop_since = now if self.geom_drop_since is None else self.geom_drop_since
        self.geom_drop_total += dt
        if (now - self.geom_drop_since <= GEOM_FLICKER_GRACE_SEC and
            self.geom_drop_total <= GEOM_FLICKER_BUDGET_SEC):
          self.reason = 'confirming'
          return None
      self.ready_since, self.geom_drop_since, self.geom_drop_total = None, None, 0.0
      self.reason = 'waiting_conditions'
      return None
    self.geom_drop_since = None
    self.ready_since = now if self.ready_since is None else self.ready_since
    if now - self.ready_since < CONFIRM_SEC:
      self.reason = 'confirming'
      return None
    self.geom_drop_total = 0.0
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

  def _crossing(self, now, cs, model):
    # The change has begun. It goes on after a touch, gas, brake or route change, so its signal must stay on too.
    if (cs is None or model is None or now - self.started > MANEUVER_TIMEOUT_SEC or
        self.phase not in ('waiting', 'changing', 'finishing', 'returning_wait', 'returning')):
      return False
    returning = self.phase in ('returning_wait', 'returning')
    if cs.leftBlinker if returning else cs.rightBlinker:
      return False
    if cs.steeringPressed and (cs.steeringTorque > 0 if returning else cs.steeringTorque < 0):
      return False  # the driver counter-steers: DesireHelper stops the change
    return (str(model.meta.laneChangeState) in ('laneChangeStarting', 'laneChangeFinishing') and
            str(model.meta.laneChangeDirection) == ('right' if returning else 'left'))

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
             manual=False, busy=False, gap_sec=0.9, cruise=True):
    gap = self.last_time is not None and not 0 <= now - self.last_time <= .35
    self.last_time = now
    crossing = not manual and self._crossing(now, cs, model)
    if not enabled or not valid or gap or cs is None or model is None or radar is None or not (cruise or crossing):
      self.slow_since = self.ready_since = None
      if self.phase in ('waiting', 'changing', 'finishing', 'returning_wait', 'returning'):
        return self._abort('disabled', now, 5.0)
      self.phase, self.reason = 'idle', 'disabled'
      return None

    if crossing:
      returning = self.phase in ('returning_wait', 'returning')
      self.phase = self.reason = 'returning' if returning else (
        'finishing' if str(model.meta.laneChangeState) == 'laneChangeFinishing' else 'changing')
      return ('lane', 'right' if returning else 'left')

    # Read live-tunable overtake thresholds
    allow_return = bool(_read_param_int(params, 'PatchCanAutoOvertakeReturn', 1))
    min_spd_ms = max(60, min(110, _read_param_int(params, 'PatchCanOvertakeMinSpeed', 70))) / 3.6
    spd_diff_ms = max(10, min(30, _read_param_int(params, 'PatchCanOvertakeSpeedDiff', 15))) / 3.6
    block_dist = float(max(500, min(2500, _read_param_int(params, 'PatchCanOvertakeBlockDist', 2000))))

    # HARD VETO #1: Highway mainline only (LinkClass == 1)
    if int(getattr(cs, 'vehicleNaviLinkClass', 0)) != 1:
      self.slow_since = self.ready_since = None
      return self._abort('not_highway', now, 3.0) if self.phase != 'idle' else None

    # HARD VETO #2: Upcoming highway fork / turn within block_dist (default 2000m) -> NEVER overtake!
    # Read the car's own route too: with VehicleNaviRouteDrive off it does not reach carrotMan.
    turns = [(getattr(cs, 'vehicleNaviTurnInfo', -1), getattr(cs, 'vehicleNaviTurnDistance', 0.0))]
    if nav is not None:
      turns.append((nav.xTurnInfo, nav.xDistToTurn))
    if any(info in (1, 2, 3, 4, 7) and 0 < float(dist) <= block_dist for info, dist in turns):
      self.slow_since = self.ready_since = None
      if self.phase != 'idle':
        return self._abort('fork_veto_2km', now, 5.0)
      self.reason = 'fork_veto_2km'
      return None

    # HARD VETO #3: Driver input / fault / brake / sharp curve
    if (manual or cs.steeringPressed or cs.brakePressed or cs.gasPressed or
        not cs.canValid or cs.trailerConnected or str(cs.gearShifter) != 'drive' or
        cs.steerFaultTemporary or cs.steerFaultPermanent or abs(float(cs.steeringAngleDeg)) > 15.0):
      self.slow_since = self.ready_since = None  # confirm the slow car again after a driver input
      return self._abort('driver_or_fault', now, 8.0) if self.phase != 'idle' else None

    v_ego = float(cs.vEgo)
    v_cruise = float(getattr(cs, 'vCruise', 0.0)) / 3.6 if float(getattr(cs, 'vCruise', 0.0)) > 1.0 else float(cs.cruiseState.speed)
    curv_tgt = float(getattr(cs, 'vehicleNaviCurveTargetSpeed', 0.0))
    if curv_tgt > 0 and curv_tgt < v_cruise * 3.6 - 5.0:
      self.slow_since = self.ready_since = None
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

BS_UPDATE_OLD = """    stock_atc_settings = (auto_fresh and getattr(sm['carrotMan'], 'vehicleNaviAtcActive', False) and
                          params.get_bool('VehicleNaviAtcSeparateSettings'))
    atc_mode = params.get_int('VehicleNaviAtcMode' if stock_atc_settings else 'AutoTurnControl')
    tbt_distance = right_lane_change_distance(params, highway=confirmed_highway(sm, now), stock_navi=stock_atc_settings)
    tbt_enabled = mode == 2 and atc_mode in (1, 2) and tbt_distance > 0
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
BS_UPDATE_NEW = """    stock_atc_settings = (auto_fresh and getattr(sm['carrotMan'], 'vehicleNaviAtcActive', False) and  # [IONIQ5N_V60_BS_UPD]
                          params.get_bool('VehicleNaviAtcSeparateSettings'))
    atc_mode = params.get_int('VehicleNaviAtcMode' if stock_atc_settings else 'AutoTurnControl')
    _is_hw_now = confirmed_highway(sm, now)
    _lc_now = int(getattr(cs, 'vehicleNaviLinkClass', 0))
    _patch_atc_en = bool(_read_param_int(params, 'PatchCanAtcEnable', 1))
    _patch_hw_noo = bool(_read_param_int(params, 'PatchCanHighwayNooEnable', 1))
    _hw_exit_d = max(500, min(2000, _read_param_int(params, 'PatchCanHwExitLcDist', 2000)))
    _nav_cur = sm['carrotMan'] if auto_fresh else None
    _ti_cur = int(getattr(_nav_cur, 'xTurnInfo', 0)) if _nav_cur is not None else 0
    _rlim_cur = float(getattr(_nav_cur, 'nRoadLimitSpeed', 60.0)) if _nav_cur is not None else 60.0
    _local_fork_d = 160.0 if _rlim_cur <= 30.0 else (
      160.0 + (_rlim_cur - 30.0) * 2.0 if _rlim_cur <= 50.0 else (
        200.0 + (_rlim_cur - 50.0) * 3.0 if _rlim_cur <= 100.0 else 350.0
      )
    )
    tbt_distance = right_lane_change_distance(params, highway=_is_hw_now, stock_navi=stock_atc_settings)
    # Align TbtBlinker arming horizon 1:1 with carrot_serv start_fork_dist across all LinkClass & xTurnInfo values
    # Only extend when user has enabled AutoTurnControlRightLaneChange (> 0) so OFF (0) or out-of-range stays disabled.
    if tbt_distance > 0:
      if _ti_cur in (1, 2) and _patch_atc_en:
        tbt_distance = 350.0
      elif _ti_cur in (3, 4):
        if _is_hw_now and (_patch_atc_en or _patch_hw_noo):
          tbt_distance = max(tbt_distance, float(_hw_exit_d))
        elif _lc_now == 2 and (_patch_atc_en or _patch_hw_noo):
          tbt_distance = min(1000.0, float(_hw_exit_d))
        elif not _is_hw_now and _patch_atc_en:
          tbt_distance = _local_fork_d
      elif _is_hw_now and (_patch_atc_en or _patch_hw_noo):
        tbt_distance = max(tbt_distance, float(_hw_exit_d))
      elif _lc_now == 2 and (_patch_atc_en or _patch_hw_noo):
        tbt_distance = max(tbt_distance, min(1000.0, float(_hw_exit_d)))
      elif not _is_hw_now and _patch_atc_en and tbt_distance < 350.0:
        tbt_distance = 350.0
    _gap_sec = max(0.5, min(1.5, _read_param_int(params, 'PatchCanSideSafeGapSec', 9) * 0.1))
    _left_tbt_en = bool(_read_param_int(params, 'PatchCanLeftAtcAutoLc', 1))
    _overtake_en = bool(_read_param_int(params, 'PatchCanAutoOvertakeEnable', 1))
    tbt_enabled = (mode == 2 and atc_mode in (1, 2) and tbt_distance > 0)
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
    _ot_auto = overtake.update(now, enabled=(mode == 2 and _overtake_en and _radar_fresh),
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

BS_OVERTAKE_ACC_OLD = """                               valid=_tbt_valid, cs=cs,
"""
BS_OVERTAKE_ACC_NEW = """                               # [IONIQ5N_V81_OVERTAKE_ACC] latActive stays on without cruise (AlwaysLateral)
                               valid=_tbt_valid, cruise=sm['carControl'].enabled, cs=cs,
"""

BS_LEASE_OLD = """                        'tbt_lane_request': (hold['id'] if kick and hold and not voice_hold and
                          tbt_auto == ('lane', 'right') and hold['source'] == 'lane' and hold['direction'] == 'right' else None),"""
BS_LEASE_NEW = """                        'tbt_lane_request': (hold['id'] if kick and hold and not voice_hold and
                          tbt_auto in (('lane', 'left'), ('lane', 'right')) and hold['source'] == 'lane' and hold['direction'] == tbt_auto[1] else None),  # [IONIQ5N_V4_LEASE_LR]"""

BS_DISPLAY_OLD = "      automatic=automatic, tbt=tbt, tbt_enabled=tbt_enabled and auto_fresh, front_clear=front_clear,"
BS_DISPLAY_NEW = "      automatic=automatic, tbt=tbt, tbt_enabled=tbt_enabled and auto_fresh, front_clear=front_clear, front_clear_left=front_clear_left,  # [IONIQ5N_V50_BS_DISP]"

# ---------------------------------------------------------------------------
# 14b. tools/jetlink/blink_display.py & openpilot/common/indicator_display.py (v5.0 Symmetric L/R TBT Banner)
# ---------------------------------------------------------------------------
BD_SIG_OLD = """  def update(self, now, *, mode, ok, cs, meta, hold, activated, peer, automatic, tbt, tbt_enabled,
             front_clear, observed_source, auto_valid, atc_type):"""
BD_SIG_NEW = """  def update(self, now, *, mode, ok, cs, meta, hold, activated, peer, automatic, tbt, tbt_enabled,
             front_clear, front_clear_left=True, observed_source, auto_valid, atc_type):  # [IONIQ5N_V50_BD_LR]"""

BD_TBT_OLD = """        elif tbt_enabled and tbt.phase in ('idle', 'cooldown') and tbt.reason in ('confirming', 'waiting_conditions'):
          reason = tbt.reason
          if reason == 'waiting_conditions':
            reason = 'bsd' if cs.rightBlindspot else 'front' if not front_clear else reason
          value = {'origin': 'tbt', 'direction': 'right', 'state': 'prepare', 'reason': reason}"""
BD_TBT_NEW = """        elif tbt_enabled and tbt.phase in ('idle', 'cooldown') and tbt.reason in ('confirming', 'waiting_conditions'):  # [IONIQ5N_V50_BD_TBT]
          _side = getattr(tbt, 'side', 'right')
          _side = _side if _side in ('left', 'right') else 'right'
          reason = tbt.reason
          if reason == 'waiting_conditions':
            _bsd = bool(getattr(cs, 'leftBlindspot', False)) if _side == 'left' else bool(getattr(cs, 'rightBlindspot', False))
            _fclear = bool(front_clear_left) if _side == 'left' else bool(front_clear)
            reason = 'bsd' if _bsd else 'front' if not _fclear else reason
          value = {'origin': 'tbt', 'direction': _side, 'state': 'prepare', 'reason': reason}"""

IND_ORIGINS_OLD = "ORIGINS = {'turn': 'TBT 턴', 'lane': 'ATC 차선변경', 'tbt': 'TBT 우측',"
IND_ORIGINS_NEW = "ORIGINS = {'turn': 'TBT 턴', 'lane': 'ATC 차선변경', 'tbt': 'TBT 차선',  # [IONIQ5N_V50_IND_ORIGIN]"

IND_LINES_OLD = """def lines(value):
  direction = '좌' if value['direction'] == 'left' else '우'
  lamp = {'left': '좌 ON', 'right': '우 ON', 'both': '양쪽 ON', 'off': 'OFF', 'unknown': '미확인'}[value['lamp']]
  return (f"{direction} · {ORIGINS[value['origin']]} · {STATES[value['state']]}",
          f"{REASONS[value['reason']]} / 차량 램프 {lamp}")"""
IND_LINES_NEW = """def lines(value):  # [IONIQ5N_V50_IND_LINES]
  direction = '좌' if value['direction'] == 'left' else '우'
  lamp = {'left': '좌 ON', 'right': '우 ON', 'both': '양쪽 ON', 'off': 'OFF', 'unknown': '미확인'}[value['lamp']]
  reason_text = ('좌측 BSD 감지' if value['reason'] == 'bsd' and value['direction'] == 'left'
                 else REASONS[value['reason']])
  return (f"{direction} · {ORIGINS[value['origin']]} · {STATES[value['state']]}",
          f"{reason_text} / 차량 램프 {lamp}")"""

# ---------------------------------------------------------------------------
# 15. hyundaicanfd.py (v4.2: Ioniq 5 N CCNC Cluster & HUD Dashed/Solid/Color Lane Display)
# ---------------------------------------------------------------------------
HCANFD_OS_ANCHOR = "import math"
HCANFD_OS_ADD = "import os  # [IONIQ5N_V42_HCANFD_OS]"

HCANFD_CARS_OLD = "NON_DBC_CLUSTER_VALUE_CARS = (CAR.HYUNDAI_IONIQ_5_PE, CAR.HYUNDAI_AZERA_7TH_GEN, CAR.KIA_EV4)"
HCANFD_CARS_NEW = "NON_DBC_CLUSTER_VALUE_CARS = (CAR.HYUNDAI_IONIQ_5_PE, CAR.HYUNDAI_IONIQ_5_N, CAR.HYUNDAI_AZERA_7TH_GEN, CAR.KIA_EV4)  # [IONIQ5N_V42_CLUSTER_CARS]"

HCANFD_PARAM_OLD = """  if not hasattr(create_ccnc_messages, '_lane_line_check') or frame % 100 == 0:
    params = Params()
    create_ccnc_messages._lane_line_check = params.get_int("LaneLineCheck")
    # opt-in cluster display keys; 0 turns off only their own items (see the CcncClusterDisplay section above)
    create_ccnc_messages._cluster_display = params.get_int("CcncClusterDisplay") > 0
    create_ccnc_messages._traffic_background = params.get_int("CcncTrafficBackground") > 0
  if not hasattr(create_ccnc_messages, '_camera_sync'):
    create_ccnc_messages._camera_sync = CameraSync()
  lane_line_check = create_ccnc_messages._lane_line_check
  cluster_display = create_ccnc_messages._cluster_display"""

HCANFD_PARAM_NEW = """  if not hasattr(create_ccnc_messages, '_lane_line_check') or frame % 100 == 0:  # [IONIQ5N_V45_CLUSTER_PARAM]
    params = Params()
    create_ccnc_messages._lane_line_check = params.get_int("LaneLineCheck")
    # opt-in cluster display keys; 0 turns off only their own items (see the CcncClusterDisplay section above)
    create_ccnc_messages._cluster_display = params.get_int("CcncClusterDisplay") > 0
    create_ccnc_messages._traffic_background = params.get_int("CcncTrafficBackground") > 0
    _cdl_raw = None
    try:
      _cdl_raw = params.get("PatchCanClusterDashedLine")
    except Exception:
      _cdl_raw = None
    if _cdl_raw is None:
      try:
        if os.path.exists("/data/params/d/PatchCanClusterDashedLine"):
          with open("/data/params/d/PatchCanClusterDashedLine", "r", encoding="utf-8") as _fh:
            _cdl_raw = _fh.read()
      except Exception:
        _cdl_raw = None
    if _cdl_raw is None:
      create_ccnc_messages._cluster_dashed_line = True
    elif isinstance(_cdl_raw, bool):
      create_ccnc_messages._cluster_dashed_line = _cdl_raw
    else:
      _cdl_txt = _cdl_raw.decode("utf-8", errors="ignore").strip() if isinstance(_cdl_raw, (bytes, bytearray)) else str(_cdl_raw).strip()
      create_ccnc_messages._cluster_dashed_line = _cdl_txt.lower() not in ("0", "false", "off", "no")
    _cro_raw = None
    try:
      _cro_raw = params.get("PatchCanClusterRadarObjects")
    except Exception:
      _cro_raw = None
    if _cro_raw is None:
      try:
        if os.path.exists("/data/params/d/PatchCanClusterRadarObjects"):
          with open("/data/params/d/PatchCanClusterRadarObjects", "r", encoding="utf-8") as _fh:
            _cro_raw = _fh.read()
      except Exception:
        _cro_raw = None
    if _cro_raw is None:
      create_ccnc_messages._cluster_radar_mode = 1
    else:
      try:
        _cro_txt = _cro_raw.decode("utf-8", errors="ignore").strip() if isinstance(_cro_raw, (bytes, bytearray)) else str(_cro_raw).strip()
        create_ccnc_messages._cluster_radar_mode = max(0, min(2, int(float(_cro_txt))))
      except Exception:
        create_ccnc_messages._cluster_radar_mode = 1
    _cmd_raw = None  # [IONIQ5N_V78_CLUSTER_PARAM]
    try:
      _cmd_raw = params.get("PatchCanClusterRadarMaxDist")
    except Exception:
      _cmd_raw = None
    if _cmd_raw is None:
      try:
        if os.path.exists("/data/params/d/PatchCanClusterRadarMaxDist"):
          with open("/data/params/d/PatchCanClusterRadarMaxDist", "r", encoding="utf-8") as _fh:
            _cmd_raw = _fh.read()
      except Exception:
        _cmd_raw = None
    if _cmd_raw is None:
      create_ccnc_messages._cluster_radar_max_dist = 60.0
    else:
      try:
        _cmd_txt = _cmd_raw.decode("utf-8", errors="ignore").strip() if isinstance(_cmd_raw, (bytes, bytearray)) else str(_cmd_raw).strip()
        create_ccnc_messages._cluster_radar_max_dist = float(max(40, min(150, int(float(_cmd_txt)))))
      except Exception:
        create_ccnc_messages._cluster_radar_max_dist = 60.0
  if not hasattr(create_ccnc_messages, '_camera_sync'):
    create_ccnc_messages._camera_sync = CameraSync()
  lane_line_check = create_ccnc_messages._lane_line_check
  cluster_display = create_ccnc_messages._cluster_display
  cluster_dashed_line = getattr(create_ccnc_messages, '_cluster_dashed_line', True)
  cluster_radar_mode = getattr(create_ccnc_messages, '_cluster_radar_mode', 1)
  cluster_radar_max_dist = getattr(create_ccnc_messages, '_cluster_radar_max_dist', 60.0)"""

HCANFD_LANES_OLD = """          lane_color = 6 if md is not None and md.meta.laneChangeAvailableLeft else 2
          if lane_line_check >= 1:
            lane_line_warn_left = CS.out.leftLaneLine % 10 not in (0, 5)
          else:
            lane_line_warn_left = CS.out.leftLaneLine // 10 == 2
          lane_color = 4 if lane_line_warn_left or CS.out.leftBlindspot else lane_color
          if hud_control.leftLaneDepart:
            values["LANELINE_LEFT"] = 4 if (frame // 50) % 2 == 0 else 1
          elif stock_lane_lines is not None and stock_lane_lines[0] is not None and (lane_color == 2 or stock_lane_lines[0] == 4):
            # Existing departure/BSD/boundary and availability colors win;
            # stock orange also takes priority over the green availability cue.
            values["LANELINE_LEFT"] = stock_lane_lines[0]
          elif lane_display:
            values["LANELINE_LEFT"] = _dashed_lane_line(lane_color, CS.out.leftLaneLine, car) if left_seen or lane_color == 4 else LANE_LINE_UNSEEN  # orange stays
          else:
            values["LANELINE_LEFT"] = lane_color if hud_control.leftLaneVisible else 0

          lane_color = 6 if md is not None and md.meta.laneChangeAvailableRight else 2
          if lane_line_check >= 1:
            lane_line_warn_right = CS.out.rightLaneLine % 10 not in (0, 5)
          else:
            lane_line_warn_right = CS.out.rightLaneLine // 10 == 2
          lane_color = 4 if lane_line_warn_right or CS.out.rightBlindspot else lane_color
          if hud_control.rightLaneDepart:
            values["LANELINE_RIGHT"] = 4 if (frame // 50) % 2 == 0 else 1
          elif stock_lane_lines is not None and stock_lane_lines[1] is not None and (lane_color == 2 or stock_lane_lines[1] == 4):
            values["LANELINE_RIGHT"] = stock_lane_lines[1]
          elif lane_display:
            values["LANELINE_RIGHT"] = _dashed_lane_line(lane_color, CS.out.rightLaneLine, car) if right_seen or lane_color == 4 else LANE_LINE_UNSEEN
          else:
            values["LANELINE_RIGHT"] = lane_color if hud_control.rightLaneVisible else 0"""

HCANFD_LANES_NEW = """          _cluster_lane_car = car if (car != CAR.HYUNDAI_IONIQ_5_N or cluster_dashed_line) else None  # [IONIQ5N_V42_CLUSTER_LANES]
          lane_color = 6 if md is not None and md.meta.laneChangeAvailableLeft else 2
          if car == CAR.HYUNDAI_IONIQ_5_N and cluster_dashed_line and lane_line_check == 0:
            if CS.out.leftLaneLine // 10 in (1, 3) and CS.out.leftLaneLine % 10 in (1, 4):
              lane_color = 2
          if lane_line_check >= 1:
            lane_line_warn_left = CS.out.leftLaneLine % 10 not in (0, 5)
          else:
            lane_line_warn_left = CS.out.leftLaneLine // 10 == 2
          lane_color = 4 if lane_line_warn_left or CS.out.leftBlindspot else lane_color
          if hud_control.leftLaneDepart:
            values["LANELINE_LEFT"] = 4 if (frame // 50) % 2 == 0 else 1
          elif stock_lane_lines is not None and stock_lane_lines[0] is not None and (lane_color == 2 or stock_lane_lines[0] == 4):
            # Existing departure/BSD/boundary and availability colors win;
            # stock orange also takes priority over the green availability cue.
            values["LANELINE_LEFT"] = stock_lane_lines[0]
          elif lane_display:
            values["LANELINE_LEFT"] = _dashed_lane_line(lane_color, CS.out.leftLaneLine, _cluster_lane_car) if left_seen or lane_color == 4 else LANE_LINE_UNSEEN  # orange stays
          else:
            values["LANELINE_LEFT"] = lane_color if hud_control.leftLaneVisible else 0

          lane_color = 6 if md is not None and md.meta.laneChangeAvailableRight else 2
          if car == CAR.HYUNDAI_IONIQ_5_N and cluster_dashed_line and lane_line_check == 0:
            if CS.out.rightLaneLine // 10 in (1, 3) and CS.out.rightLaneLine % 10 in (1, 4):
              lane_color = 2
          if lane_line_check >= 1:
            lane_line_warn_right = CS.out.rightLaneLine % 10 not in (0, 5)
          else:
            lane_line_warn_right = CS.out.rightLaneLine // 10 == 2
          lane_color = 4 if lane_line_warn_right or CS.out.rightBlindspot else lane_color
          if hud_control.rightLaneDepart:
            values["LANELINE_RIGHT"] = 4 if (frame // 50) % 2 == 0 else 1
          elif stock_lane_lines is not None and stock_lane_lines[1] is not None and (lane_color == 2 or stock_lane_lines[1] == 4):
            values["LANELINE_RIGHT"] = stock_lane_lines[1]
          elif lane_display:
            values["LANELINE_RIGHT"] = _dashed_lane_line(lane_color, CS.out.rightLaneLine, _cluster_lane_car) if right_seen or lane_color == 4 else LANE_LINE_UNSEEN
          else:
            values["LANELINE_RIGHT"] = lane_color if hud_control.rightLaneVisible else 0"""

HCANFD_RADAR_HELPER_ANCHOR = """  values["FF_DISTANCE"] = clip_float(lead.dRel, 0.1, 204.5)
  # Match the OEM object using current geometry, independently of display lag.
  values["FF_LATERAL"] = clip_float(lateral if hud_lateral is None else hud_lateral, -6.4, 6.3)"""

HCANFD_RADAR_HELPER_ADD = """

def _iter_radar_slot_candidates(radar_state, single_name, list_name):  # [IONIQ5N_V78_CLUSTER_RADAR_HELPER]
  if radar_state is None:
    return
  single = getattr(radar_state, single_name, None)
  if single is not None:
    yield single
  items = getattr(radar_state, list_name, None)
  if items is not None:
    for item in items:
      if item is not None:
        yield item


def _apply_ccnc_radar_objects(values, radar_state, model_v2, mode, *, ccnc=True, max_dist=120.0):
  \"\"\"Enrich CCNC_0x162 / ADRV_0x1ea LF/RF and FF_ALT slots from radarState.
  mode=0: OFF (100% stock pass-through backup)
  mode=1: Auto (fill only empty/missed OEM slots with radar tracks)
  mode=2: ON (prefer radar geometry when present; keep OEM class on close match)
  max_dist: maximum forward distance in meters (40..150, clamped per slot).
  \"\"\"
  if mode <= 0 or radar_state is None:
    return
  _side_max = max(40.0, min(120.0, float(max_dist)))
  _alt_max = max(40.0, min(150.0, float(max_dist)))

  def _pick_side(single_name, list_name, side_sign):
    best = None
    for cand in _iter_radar_slot_candidates(radar_state, single_name, list_name):
      if not getattr(cand, "status", True):
        continue
      d = float(getattr(cand, "dRel", 0.0))
      y = float(getattr(cand, "yRel", 0.0))
      if not (math.isfinite(d) and math.isfinite(y) and 1.0 <= d <= _side_max):
        continue
      lat = float(_display_lead_lateral(cand, model_v2))
      if not math.isfinite(lat):
        continue
      # side_sign: -1 for left (lat < 0), +1 for right (lat > 0)
      if lat * side_sign < 1.1 or abs(lat) > 5.2:
        continue
      if best is None or d < best[0]:
        best = (d, abs(lat))
    return best

  for side, single_name, list_name, side_sign in (
    ("LF", "leadLeft", "leadsLeft", -1.0),
    ("RF", "leadRight", "leadsRight", 1.0),
  ):
    det_k = f"{side}_DETECT"
    dist_k = f"{side}_DETECT_DISTANCE"
    lat_k = f"{side}_DETECT_LATERAL"
    if det_k not in values or dist_k not in values or lat_k not in values:
      continue
    stock_det = int(values[det_k])
    stock_dist = float(values[dist_k])
    stock_present = (stock_det != 0) or (0.1 <= stock_dist < 204.0)
    if mode == 1 and stock_present:
      continue
    picked = _pick_side(single_name, list_name, side_sign)
    if picked is None:
      continue
    cand_d, cand_abs_lat = picked
    if mode == 2 and stock_present and abs(stock_dist - cand_d) <= 4.0 and stock_det >= (3 if ccnc else 1):
      values[det_k] = stock_det
    else:
      values[det_k] = 3 if ccnc else 1
    values[dist_k] = clip_float(cand_d, 0.1, 204.5)
    # Verified on real Ioniq 5 N 0x162 logs: both LF & RF lateral are positive magnitudes (~1.3..4.5 m).
    values[lat_k] = clip_float(cand_abs_lat, 1.3, 4.5)

  if not ccnc or "FF_DETECT_ALT" not in values or "FF_DISTANCE_ALT" not in values or "FF_LATERAL_ALT" not in values:
    return
  ff_det = int(values.get("FF_DETECT", 0))
  ff_dist = float(values.get("FF_DISTANCE", 0.0)) if ff_det != 0 else 0.0
  alt_det = int(values["FF_DETECT_ALT"])
  alt_dist = float(values["FF_DISTANCE_ALT"])
  stock_alt_present = (alt_det != 0) and (0.1 <= alt_dist < 204.0)
  if mode == 1 and stock_alt_present:
    return
  best_alt = None
  min_alt_d = max(ff_dist + 6.0, 4.0)
  for cand in _iter_radar_slot_candidates(radar_state, "leadTwo", "leadsCenter"):
    if not getattr(cand, "status", True):
      continue
    d = float(getattr(cand, "dRel", 0.0))
    y = float(getattr(cand, "yRel", 0.0))
    if not (math.isfinite(d) and math.isfinite(y) and min_alt_d <= d <= _alt_max):
      continue
    lat = float(_display_lead_lateral(cand, model_v2))
    if not (math.isfinite(lat) and abs(lat) <= 2.0):
      continue
    if best_alt is None or d < best_alt[0]:
      best_alt = (d, lat)
  if best_alt is None:
    return
  cand_d, cand_lat = best_alt
  if mode == 2 and stock_alt_present and abs(alt_dist - cand_d) <= 4.0 and alt_det >= 3:
    values["FF_DETECT_ALT"] = alt_det
  else:
    values["FF_DETECT_ALT"] = 3
  values["FF_DISTANCE_ALT"] = clip_float(cand_d, 0.1, 204.5)
  values["FF_LATERAL_ALT"] = clip_float(cand_lat, -6.4, 6.3)"""

HCANFD_1EA_RADAR_OLD = """        _apply_cluster_lane_lines(values, CS, lat_active, desire)
        _normalize_cluster_corner_objects(values)"""

HCANFD_1EA_RADAR_NEW = """        _apply_cluster_lane_lines(values, CS, lat_active, desire)
        _normalize_cluster_corner_objects(values)
        _apply_ccnc_radar_objects(values, getattr(CS, "radarState", None), getattr(CS, "modelV2", None), cluster_radar_mode, ccnc=False, max_dist=cluster_radar_max_dist)  # [IONIQ5N_V78_1EA_RADAR]"""

HCANFD_162_RADAR_OLD = """        _convert_ccnc_front_box_to_car(values)
        _apply_ccnc_lead(values, getattr(CS, "radarState", None), CC.enabled, getattr(CS, "modelV2", None), hud_lateral)"""

HCANFD_162_RADAR_NEW = """        _convert_ccnc_front_box_to_car(values)
        _apply_ccnc_lead(values, getattr(CS, "radarState", None), CC.enabled, getattr(CS, "modelV2", None), hud_lateral)
        _apply_ccnc_radar_objects(values, getattr(CS, "radarState", None), getattr(CS, "modelV2", None), cluster_radar_mode, ccnc=True, max_dist=cluster_radar_max_dist)  # [IONIQ5N_V78_162_RADAR]"""

# ---------------------------------------------------------------------------
# 16. mici/onroad/model_renderer.py (v4.2 bus lane 3x + v4.4 Lane vs Laneless path color)
# ---------------------------------------------------------------------------
MMODEL_LANE_PATH_COLORS_ANCHOR = """NO_THROTTLE_COLORS = [
  rl.Color(242, 242, 242, 102), # HSLF(148/360, 0.0, 0.95, 0.4)
  rl.Color(242, 242, 242, 89),  # HSLF(112/360, 0.0, 0.95, 0.35)
  rl.Color(242, 242, 242, 0),   # HSLF(112/360, 0.0, 0.95, 0.0)
]"""

MMODEL_LANE_PATH_COLORS_ADD = """
LANE_THROTTLE_COLORS = [  # [IONIQ5N_V44_LANE_PATH_COLORS]
  rl.Color(0, 175, 255, 130),    # Vivid Cyan-Blue (Lane Mode active)
  rl.Color(45, 225, 255, 105),
  rl.Color(45, 225, 255, 0),
]

LANE_NO_THROTTLE_COLORS = [
  rl.Color(145, 210, 255, 110),  # Soft Ice-Blue (Lane Mode coasting)
  rl.Color(145, 210, 255, 85),
  rl.Color(145, 210, 255, 0),
]"""

MMODEL_RENDER_KEY_OLD = """  def _render(self, rect: rl.Rectangle):
    state = self._overlay_state
    self._overlay.draw(rect, self._paint, state.key if state else None,
                       enabled=state is not None and state.enabled, urgent=state is not None and state.urgent)"""

MMODEL_RENDER_KEY_NEW = """  def _render(self, rect: rl.Rectangle):
    state = self._overlay_state
    _sm_m = getattr(ui_state, "sm", None)
    _active_ll = bool(
      _sm_m is not None and getattr(_sm_m, "valid", {}).get("controlsState", False)
      and getattr(_sm_m["controlsState"], "activeLaneLine", False)
    )  # [IONIQ5N_V451_MODEL_KEY]
    _key = (state.key, _active_ll) if state is not None else None
    self._overlay.draw(rect, self._paint, _key,
                       enabled=state is not None and state.enabled, urgent=state is not None and state.urgent)"""

MMODEL_LANE_COLOR_OLD = "        color = rl.Color(218, 202, 37, 220) if code >= 20 else rl.Color(255, 255, 255, 220)"
MMODEL_LANE_COLOR_NEW = "        color = rl.Color(64, 175, 255, 225) if code >= 30 else rl.Color(218, 202, 37, 220) if code >= 20 else rl.Color(255, 255, 255, 220)  # [IONIQ5N_V42_LANE_COLOR]"

MMODEL_DRAW_PATH_OLD = """      # Blend throttle/no throttle colors based on transition
      blend_factor = round(self._blend_filter.x * 100) / 100
      blended_colors = self._blend_colors(NO_THROTTLE_COLORS, THROTTLE_COLORS, blend_factor)"""

MMODEL_DRAW_PATH_NEW = """      # Blend throttle/no throttle colors based on transition (Lane=Cyan-Blue, Laneless=Green)  # [IONIQ5N_V451_LANE_PATH]
      _active_ll = bool(
        getattr(sm, "valid", {}).get("controlsState", False)
        and getattr(sm["controlsState"], "activeLaneLine", False)
      )
      blend_factor = round(self._blend_filter.x * 100) / 100
      _no_throt_cols = LANE_NO_THROTTLE_COLORS if _active_ll else NO_THROTTLE_COLORS
      _throt_cols = LANE_THROTTLE_COLORS if _active_ll else THROTTLE_COLORS
      blended_colors = self._blend_colors(_no_throt_cols, _throt_cols, blend_factor)"""

# ---------------------------------------------------------------------------
# 17. mici/onroad/hud_renderer.py (v4.2: Remove wavy speed_bg, align numbers, add L/R lane-type pill)
# ---------------------------------------------------------------------------
MHUD_OS_ANCHOR = "import json"
MHUD_OS_ADD = "import os  # [IONIQ5N_V42_MHUD_OS]"

MHUD_INIT_ANCHOR = "    self._cruise_speed_animation_time = -1"
MHUD_INIT_ADD = """    self._patch_clean_mici_hud = True  # [IONIQ5N_V42_CLEAN_HUD_INIT]
    self._patch_hud_param_next_t = 0.0
    self._patch_left_lane_line = -1
    self._patch_right_lane_line = -1
    self._patch_active_lane_line = False
    self._patch_params = Params()"""

MHUD_UPDATE_OLD = """  def _update_state(self) -> None:
    \"\"\"Update HUD state based on car state and controls state.\"\"\"
    # Expiry/colour changes are evaluated on every UI frame, including reuse.
    self._traffic_light_info = self._get_traffic_light_info()
    self._wheel_alpha_filter.update(255 * 0.95)
    self._wheel_y_filter.update(0)
    sm = ui_state.sm
    if sm.recv_frame["carState"] < ui_state.started_frame:
      self.is_cruise_set = False
      self.set_speed = SET_SPEED_NA
      self.speed = 0.0
      return

    controls_state = sm['controlsState']
    car_state = sm['carState']"""

MHUD_UPDATE_NEW = """  def _read_patch_clean_hud(self) -> bool:
    raw = None
    for getter in (getattr(ui_state, "params", None), getattr(self, "_patch_params", None)):
      if getter is not None:
        try:
          raw = getter.get("PatchCanCleanMiciHud")
        except Exception:
          raw = None
        if raw is not None:
          break
    if raw is None:
      try:
        p = "/data/params/d/PatchCanCleanMiciHud"
        if os.path.exists(p):
          with open(p, "r", encoding="utf-8") as fh:
            raw = fh.read()
      except Exception:
        raw = None
    if raw is None:
      return True
    if isinstance(raw, bool):
      return raw
    txt = raw.decode("utf-8", errors="ignore").strip() if isinstance(raw, (bytes, bytearray)) else str(raw).strip()
    return txt.lower() not in ("0", "false", "off", "no")

  def _update_state(self) -> None:
    '''Update HUD state based on car state and controls state.'''
    _now_hud = time.monotonic()  # [IONIQ5N_V42_HUD_UPDATE]
    if _now_hud >= getattr(self, "_patch_hud_param_next_t", 0.0):
      self._patch_hud_param_next_t = _now_hud + 1.5
      self._patch_clean_mici_hud = self._read_patch_clean_hud()
    # Expiry/colour changes are evaluated on every UI frame, including reuse.
    self._traffic_light_info = self._get_traffic_light_info()
    self._wheel_alpha_filter.update(255 * 0.95)
    self._wheel_y_filter.update(0)
    sm = ui_state.sm
    if sm.recv_frame["carState"] < ui_state.started_frame:
      self.is_cruise_set = False
      self.set_speed = SET_SPEED_NA
      self.speed = 0.0
      self._patch_left_lane_line = -1
      self._patch_right_lane_line = -1
      self._patch_active_lane_line = False
      return

    controls_state = sm['controlsState']
    car_state = sm['carState']
    self._patch_left_lane_line = int(getattr(car_state, "leftLaneLine", -1))
    self._patch_right_lane_line = int(getattr(car_state, "rightLaneLine", -1))
    self._patch_active_lane_line = bool(getattr(controls_state, "activeLaneLine", False))"""

MHUD_RENDER_KEY_OLD = "    key = (state.key if state else None, self._traffic_light_info, self._can_draw_top_icons, self._show_wheel_critical)"
MHUD_RENDER_KEY_NEW = """    key = (
      state.key if state else None, self._traffic_light_info, self._can_draw_top_icons, self._show_wheel_critical,
      self._patch_clean_mici_hud,
      self._patch_left_lane_line if self._patch_clean_mici_hud else -1,
      self._patch_right_lane_line if self._patch_clean_mici_hud else -1,
      self._patch_active_lane_line if self._patch_clean_mici_hud else False,
      int(round(self.speed)) if self._patch_clean_mici_hud else -1,
    )  # [IONIQ5N_V42_HUD_KEY]"""

MHUD_ANIM_OLD = """    panel_x = rect.x + 10.0
    panel_y = rect.y + rect.height - self._txt_speed_bg.height - 10.0
    start_x = rect.x + rect.width * 0.5
    start_y = rect.y + rect.height * 0.45
    target_x = panel_x + self._txt_speed_bg.width * 0.76
    target_y = panel_y + self._txt_speed_bg.height * 0.33"""

MHUD_ANIM_NEW = """    start_x = rect.x + rect.width * 0.5  # [IONIQ5N_V42_CLEAN_ANIM]
    start_y = rect.y + rect.height * 0.45
    if getattr(self, "_patch_clean_mici_hud", False):
      target_x = rect.x + 158.0
      target_y = rect.y + rect.height - 82.0
    else:
      panel_x = rect.x + 10.0
      panel_y = rect.y + rect.height - self._txt_speed_bg.height - 10.0
      target_x = panel_x + self._txt_speed_bg.width * 0.76
      target_y = panel_y + self._txt_speed_bg.height * 0.33"""

MHUD_WHEEL_RESERVE_OLD = """    # Reserve the right status column (128px link badge plus an 8px gap).
    self._draw_wheel_side_info(wheel_txt, pos_x, pos_y, info_right=rect.x + rect.width - 24 - 128 - 8)"""

MHUD_WHEEL_RESERVE_NEW = """    # Reserve space for right-side status pill without squeezing debug text unnecessarily.  # [IONIQ5N_V42_WHEEL_RESERVE]
    _reserve = (156 if self._egpu_badge_visible() else 128) if getattr(self, "_patch_clean_mici_hud", False) else (24 + 128 + 8)
    self._draw_wheel_side_info(wheel_txt, pos_x, pos_y, info_right=rect.x + rect.width - _reserve)"""

MHUD_SIDE_INFO_OLD = """  def _draw_wheel_side_info(self, wheel_txt, pos_x: int, pos_y: int, info_right=None) -> None:
    now = datetime.now()"""

MHUD_SIDE_INFO_NEW = """  @staticmethod
  def _egpu_badge_visible() -> bool:
    return bool(
      getattr(ui_state, 'jetlink_badge', None) or getattr(ui_state, 'usbgpu_delivery_badge', None) or
      getattr(ui_state, 'usbgpu_present', False) or getattr(ui_state, 'usbgpu_active', False) or
      getattr(ui_state, 'usbgpu_loading', False) or getattr(ui_state, 'usbgpu_startup_failed', False)
    )

  def _draw_wheel_side_info_clean(self, wheel_txt, pos_x: int, pos_y: int, info_right=None) -> None:
    now = datetime.now()
    try:
      show_date_time = int(ui_state.show_date_time)
    except Exception:
      show_date_time = 1
    try:
      show_debug_ui = int(ui_state.show_debug_ui)
    except Exception:
      show_debug_ui = 0

    time_x = pos_x + wheel_txt.width / 2 + 12
    time_block_right = time_x
    if show_date_time != 0:
      weekdays_ko = ["일", "월", "화", "수", "목", "금", "토"]
      weekday = weekdays_ko[(now.weekday() + 1) % 7]
      time_text = now.strftime("%H:%M")
      date_text = now.strftime(f"%m-%d({weekday})")
      if show_date_time == 1:
        t_font = int(wheel_txt.height * 0.96)
        d_font = max(18, int(t_font * 0.54))
        t_size = measure_text_cached(self._font_display, time_text, t_font)
        d_size = measure_text_cached(self._font_display, date_text, d_font)
        block_w = max(t_size.x, d_size.x)
        base_y = pos_y - (t_size.y + 2 + d_size.y) / 2
        draw_text_ui_style(time_text, time_x + (block_w - t_size.x) / 2, base_y, t_font,
                           rl.Color(255, 255, 255, 235), font=self._font_display,
                           border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
        draw_text_ui_style(date_text, time_x + (block_w - d_size.x) / 2, base_y + t_size.y + 2, d_font,
                           rl.Color(255, 255, 255, 220), font=self._font_display,
                           border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
        time_block_right = time_x + block_w
      elif show_date_time == 2:
        t_font = int(wheel_txt.height * 1.0)
        t_size = measure_text_cached(self._font_display, time_text, t_font)
        draw_text_ui_style(time_text, time_x, pos_y - t_size.y / 2, t_font,
                           rl.Color(255, 255, 255, 235), font=self._font_display,
                           border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
        time_block_right = time_x + t_size.x
      elif show_date_time == 3:
        d_font = int(wheel_txt.height * 0.56)
        d_size = measure_text_cached(self._font_display, date_text, d_font)
        draw_text_ui_style(date_text, time_x, pos_y - 5 - d_size.y / 2, d_font,
                           rl.Color(255, 255, 255, 225), font=self._font_display,
                           border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
        time_block_right = time_x + d_size.x

    traffic_x = int(time_block_right + 10)
    if self._draw_traffic_light_info(traffic_x, int(pos_y)):
      return
    if show_debug_ui == 0:
      return

    info_x = time_block_right + 10
    available = (info_right - info_x) if info_right is not None else 120
    if available < 42:
      return

    try:
      ds = ui_state.sm['deviceState']
      temps = getattr(ds, 'cpuTempC', None)
      cpu_val = f"{sum(float(t) for t in temps) / len(temps):.0f}°C" if temps and len(temps) > 0 else "--°C"
    except Exception:
      cpu_val = "--°C"
    try:
      sr_val = f"SR {float(ui_state.sm['liveParameters'].steerRatio):.1f}"
    except Exception:
      sr_val = "SR --"

    side_font = 16
    while side_font > 13 and max(measure_text_cached(self._font_display, cpu_val, side_font).x,
                                  measure_text_cached(self._font_display, sr_val, side_font).x) > available:
      side_font -= 1

    c_sz = measure_text_cached(self._font_display, cpu_val, side_font)
    s_sz = measure_text_cached(self._font_display, sr_val, side_font)
    gap = 2
    base_y = (pos_y - 5) - (c_sz.y + gap + s_sz.y) / 2
    draw_text_ui_style(cpu_val, info_x, base_y, side_font, rl.Color(220, 230, 240, 220),
                       font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
    draw_text_ui_style(sr_val, info_x, base_y + c_sz.y + gap, side_font, rl.Color(220, 230, 240, 220),
                       font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)

  @staticmethod
  def _lane_visual_style(code: int, avail: bool):
    if code < 10:
      return rl.Color(150, 158, 168, 210), False, False, "-"
    col_k = code // 10
    typ_k = code % 10
    is_dashed = typ_k in (0, 5)
    is_double = typ_k in (4, 5)
    if col_k == 2:
      color = rl.Color(255, 205, 45, 245)
    elif col_k == 3:
      color = rl.Color(70, 180, 255, 245)
    elif is_dashed and avail:
      color = rl.Color(0, 255, 95, 245)
    else:
      color = rl.Color(245, 248, 252, 245)
    tag = "점" if is_dashed else ("이" if is_double else "실")
    return color, is_dashed, is_double, tag

  def _draw_mini_lane_type_badge(self, rect: rl.Rectangle) -> None:
    bw, bh = 104, 30
    bx = int(rect.x + rect.width - bw - 18)
    by = int(rect.y + 10)
    badge = rl.Rectangle(bx, by, bw, bh)
    rl.draw_rectangle_rounded(badge, 0.35, 8, rl.Color(8, 12, 18, 170))
    rl.draw_rectangle_rounded_lines_ex(badge, 0.35, 8, 1.5, rl.Color(95, 112, 132, 185))
    rl.draw_line_ex(rl.Vector2(bx + bw * 0.5, by + 6), rl.Vector2(bx + bw * 0.5, by + bh - 6),
                    1.0, rl.Color(95, 112, 132, 150))

    avail_l = avail_r = False
    try:
      if ui_state.started and ui_state.sm.valid['modelV2']:
        _meta = ui_state.sm['modelV2'].meta
        avail_l = bool(getattr(_meta, "laneChangeAvailableLeft", False))
        avail_r = bool(getattr(_meta, "laneChangeAvailableRight", False))
    except Exception:
      pass

    for side_lbl, code, avail, sx in (
      ("L", self._patch_left_lane_line, avail_l, bx + 6),
      ("R", self._patch_right_lane_line, avail_r, bx + 56),
    ):
      draw_text_ui_style(side_lbl, sx, by + 7, 14, rl.Color(175, 185, 198, 230),
                         font=self._font_display, border_width=0.0, shadow_offset=1.0, align="left_top", y_offset=0.0)
      color, is_dashed, is_double, tag = self._lane_visual_style(code, avail)
      gx = sx + 14
      gy0 = by + 6
      gy1 = by + bh - 6
      if tag != "-":
        offsets = (0, 4) if is_double else (0,)
        for dx in offsets:
          lx = gx + dx
          if is_dashed:
            for seg_y in (gy0, gy0 + 7, gy0 + 14):
              rl.draw_line_ex(rl.Vector2(lx, seg_y), rl.Vector2(lx, seg_y + 4), 2.5, color)
          else:
            rl.draw_line_ex(rl.Vector2(lx, gy0), rl.Vector2(lx, gy1), 2.5, color)
      tx = gx + (11 if is_double else 8)
      draw_text_ui_style(tag, tx, by + 7, 14, color,
                         font=self._font_display, border_width=0.0, shadow_offset=1.0, align="left_top", y_offset=0.0)

  def _draw_wheel_side_info(self, wheel_txt, pos_x: int, pos_y: int, info_right=None) -> None:
    if getattr(self, "_patch_clean_mici_hud", False):  # [IONIQ5N_V42_CLEAN_WHEEL_SIDE]
      self._draw_wheel_side_info_clean(wheel_txt, pos_x, pos_y, info_right=info_right)
      return
    now = datetime.now()"""

MHUD_SET_SPEED_OLD = """  def _draw_set_speed(self, rect: rl.Rectangle) -> None:
    \"\"\"
    Bottom-left speed panel (like your 3rd image)
    - Background: images/speed_bg.png
    - Overlays: current speed, set speed, traffic light, cruise gap (1~4), gear (D/P/R/N)
    \"\"\"
    ov = self._set_speed_override.compute(ui_state.sm, float(self.set_speed))"""

MHUD_SET_SPEED_NEW = """  def _draw_set_speed_clean(self, rect: rl.Rectangle) -> None:
    ov = self._set_speed_override.compute(ui_state.sm, float(self.set_speed))

    if ui_state.started and not self._egpu_badge_visible():
      self._draw_mini_lane_type_badge(rect)

    card_w, card_h = 186, 122
    card_x = int(rect.x + 10)
    card_y = int(rect.y + rect.height - card_h - 10)
    # Compact Lane vs Laneless mode pill cleanly above the speed card (no overlap with top wheel or card)
    _ll_active = bool(getattr(self, "_patch_active_lane_line", False))
    _lat_on = ui_state.status != UIStatus.DISENGAGED
    _lm_pill = rl.Rectangle(card_x, card_y - 26, 78, 22)
    if _lat_on and _ll_active:
      _lm_bg, _lm_bd, _lm_fg, _lm_txt = (
        rl.Color(6, 22, 38, 175), rl.Color(0, 195, 255, 240), rl.Color(95, 225, 255, 250), "레인모드"
      )
    elif _lat_on:
      _lm_bg, _lm_bd, _lm_fg, _lm_txt = (
        rl.Color(6, 28, 16, 175), rl.Color(18, 245, 115, 235), rl.Color(115, 255, 150, 250), "레인리스"
      )
    else:
      _lm_bg, _lm_bd, _lm_fg, _lm_txt = (
        rl.Color(10, 14, 20, 145), rl.Color(135, 145, 158, 165), rl.Color(175, 185, 198, 200),
        "레인모드" if _ll_active else "레인리스",
      )
    rl.draw_rectangle_rounded(_lm_pill, 0.35, 6, _lm_bg)
    rl.draw_rectangle_rounded_lines_ex(_lm_pill, 0.35, 6, 1.5, _lm_bd)
    draw_text_ui_style(_lm_txt, _lm_pill.x + _lm_pill.width * 0.5, _lm_pill.y + _lm_pill.height * 0.5, 14,
                       _lm_fg, font=self._font_display, border_width=0.0, shadow_offset=1.0, align="center", y_offset=0.0)
    card = rl.Rectangle(card_x, card_y, card_w, card_h)
    rl.draw_rectangle_rounded(card, 0.22, 8, rl.Color(8, 12, 18, 145))
    rl.draw_rectangle_rounded_lines_ex(card, 0.22, 8, 1.0, rl.Color(255, 255, 255, 38))

    try:
      mode_text, mode_color = self._get_driving_mode_text_and_color()
    except Exception:
      mode_text, mode_color = "", rl.Color(255, 255, 255, 200)
    if self._debug_speed_panel:
      mode_text, mode_color = "safe", rl.Color(0, 255, 0, 230)
    if mode_text:
      draw_text_ui_style(mode_text, card_x + 10, card_y + 6, 18, mode_color,
                         font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)

    cur_speed_int = 123 if self._debug_speed_panel else int(round(self.speed))
    cur_text = str(cur_speed_int)
    cur_font = 56 if cur_speed_int >= 100 else 64
    draw_text_ui_style(cur_text, card_x + 10, card_y + 24, cur_font, rl.WHITE,
                       font=self._font_display, border_width=1.5, shadow_offset=2.0, align="left_top", y_offset=0.0)

    show_set = self._engaged and self.is_cruise_set
    if self._debug_speed_panel:
      set_text = "123"
      show_set = True
    elif show_set:
      set_speed = self.set_speed * (1.0 if ui_state.is_metric else KM_TO_MILE)
      set_text = str(int(round(set_speed)))
    else:
      set_text = "--"

    set_cx = card_x + 150
    set_color = rl.Color(0, 255, 90, 240) if show_set else rl.Color(160, 170, 180, 200)
    draw_text_ui_style("SET", set_cx, card_y + 18, 14, rl.Color(175, 190, 205, 220),
                       font=self._font_display, border_width=0.5, shadow_offset=1.0, align="center_top", y_offset=0.0)
    set_font = 30 if len(set_text) >= 3 else 34
    draw_text_ui_style(set_text, set_cx, card_y + 38, set_font, set_color,
                       font=self._font_display, border_width=1.0, shadow_offset=2.0, align="center_top", y_offset=0.0)

    strip_y = card_y + card_h - 30
    gear = self._get_gear_text()
    gear_rect = rl.Rectangle(card_x + 8, strip_y, 28, 24)
    rl.draw_rectangle_rounded(gear_rect, 0.25, 6, rl.Color(0, 0, 0, 150))
    rl.draw_rectangle_rounded_lines_ex(gear_rect, 0.25, 6, 2.0, rl.Color(0, 235, 80, 230))
    g_sz = measure_text_cached(self._font_display, gear, 19)
    rl.draw_text_ex(self._font_display, gear,
                    rl.Vector2(gear_rect.x + (gear_rect.width - g_sz.x) * 0.5, gear_rect.y + (gear_rect.height - g_sz.y) * 0.5),
                    19, 0, rl.WHITE)

    gap = self._get_cruise_gap()
    gap_rect = rl.Rectangle(card_x + 41, strip_y, 40, 24)
    rl.draw_rectangle_rounded(gap_rect, 0.25, 6, rl.Color(0, 0, 0, 150))
    rl.draw_rectangle_rounded_lines_ex(gap_rect, 0.25, 6, 1.5, rl.Color(130, 210, 255, 210))
    draw_text_ui_style(f"G{gap}", gap_rect.x + gap_rect.width * 0.5, gap_rect.y + gap_rect.height * 0.5, 16,
                       rl.WHITE, font=self._font_display, border_width=0.5, shadow_offset=1.0, align="center", y_offset=0.0)

    try:
      carrot_man = ui_state.sm['carrotMan']
      vehicle_navi_available = bool(getattr(carrot_man, "vehicleNaviAvailable", False))
      remote_str = getattr(carrot_man, "remote", "")
      curve_speed = float(getattr(carrot_man, "vehicleNaviCurveCurrentSpeed", 0.0))
      curve_is_ramp = bool(getattr(carrot_man, "vehicleNaviCurveIsRamp", False))
      junction_badge = format_vehicle_navi_junction(
        int(getattr(carrot_man, "vehicleNaviJunctionType", 0) or 0),
        int(getattr(carrot_man, "vehicleNaviJunctionSide", 0) or 0),
        float(getattr(carrot_man, "vehicleNaviJunctionDistance", 0) or 0),
      )
    except Exception:
      vehicle_navi_available = False
      remote_str = ""
      curve_speed = 0.0
      curve_is_ramp = False
      junction_badge = ""

    try:
      carrot_navi_connected = bool(
        ui_state.sm.alive['carrotNavi'] and ui_state.sm.valid['carrotNavi']
        and getattr(ui_state.sm['carrotNavi'], "connected", False)
      )
    except Exception:
      carrot_navi_connected = False

    navi_status = navigation_status_presentation(
      vehicle_navi_available, external_navigation_connected(remote_str, carrot_navi_connected)
    )
    if navi_status is not None:
      navi_label, navi_mode = navi_status
      navi_color = rl.Color(199, 125, 255, 235) if navi_mode == 3 else rl.Color(244, 172, 54, 235)
      draw_text_ui_style(navi_label, card_x + 88, strip_y + 3, 17, navi_color,
                         font=self._font_display, border_width=0.5, shadow_offset=1.5, align="left_top", y_offset=0.0)

    navi_lavender = rl.Color(199, 125, 255, 235)
    if junction_badge:
      draw_text_ui_style(junction_badge, card_x + card_w + 8, strip_y + 3, 17, navi_lavender,
                         font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)

    # Right-side vertical target speed pills (cleanly between top badge and DM FACE, leaving center road free)
    pill_w, pill_h = 104, 34
    pill_x = int(rect.x + rect.width - (198 if getattr(ui_state, "share_data", False) else 118))
    pill_y = int(rect.y + 46)
    _label_ko = {
      "section": "구간", "cam": "단속", "bump": "방지턱", "curve": "커브",
      "ramp": "램프", "school": "스쿨", "turn": "회전", "vturn": "회전",
      "eco": "ECO", "gas": "가속", "model": "모델", "apply": "목표",
    }

    if ov.active or self._debug_speed_panel:
      if self._debug_speed_panel:
        ov_text, ov_lbl, ov_col = "111", "회전", rl.Color(255, 165, 0, 235)
      else:
        ov_spd = ov.speed_kph * (1.0 if ui_state.is_metric else KM_TO_MILE)
        ov_text = str(int(round(ov_spd)))
        ov_lbl = _label_ko.get(ov.label.lower(), ov.label[:4])
        ov_col = {
          1: rl.Color(0, 255, 90, 235),
          2: rl.Color(255, 165, 0, 235),
          3: rl.Color(199, 125, 255, 235),
          4: rl.Color(244, 172, 54, 235),
        }.get(ov.speed_color_mode, rl.Color(0, 255, 90, 235))
      pill = rl.Rectangle(pill_x, pill_y, pill_w, pill_h)
      rl.draw_rectangle_rounded(pill, 0.3, 8, rl.Color(10, 14, 22, 165))
      rl.draw_rectangle_rounded_lines_ex(pill, 0.3, 8, 1.5, ov_col)
      draw_text_ui_style(ov_lbl, pill_x + 8, pill_y + 9, 15, ov_col,
                         font=self._font_display, border_width=0.0, shadow_offset=1.0, align="left_top", y_offset=0.0)
      draw_text_ui_style(ov_text, pill_x + pill_w - 8, pill_y + 4, 25, ov_col,
                         font=self._font_display, border_width=0.5, shadow_offset=1.5, align="right_top", y_offset=0.0)
      pill_y += 40

    # [IONIQ5N_V81_CLEAN_SET_SPEED] The pill above already shows this curve once it limits the speed.
    _curve_shown = ov.active and ov.label in ("curve", "ramp") and abs(ov.speed_kph - curve_speed) < 1.5
    if 0.0 < curve_speed < 250.0 and not _curve_shown:
      disp_curve = curve_speed * (1.0 if ui_state.is_metric else KM_TO_MILE)
      curve_text = str(int(round(disp_curve)))
      curve_lbl = "램프" if curve_is_ramp else "커브"
      pill = rl.Rectangle(pill_x, pill_y, pill_w, pill_h)
      rl.draw_rectangle_rounded(pill, 0.3, 8, rl.Color(10, 14, 22, 165))
      rl.draw_rectangle_rounded_lines_ex(pill, 0.3, 8, 1.5, navi_lavender)
      draw_text_ui_style(curve_lbl, pill_x + 8, pill_y + 9, 15, navi_lavender,
                         font=self._font_display, border_width=0.0, shadow_offset=1.0, align="left_top", y_offset=0.0)
      draw_text_ui_style(curve_text, pill_x + pill_w - 8, pill_y + 4, 25, navi_lavender,
                         font=self._font_display, border_width=0.5, shadow_offset=1.5, align="right_top", y_offset=0.0)

  def _draw_set_speed(self, rect: rl.Rectangle) -> None:
    if getattr(self, "_patch_clean_mici_hud", False):  # [IONIQ5N_V42_CLEAN_SET_SPEED]
      self._draw_set_speed_clean(rect)
      return
    ov = self._set_speed_override.compute(ui_state.sm, float(self.set_speed))"""

MHUD_IND_RECT_OLD = """    from openpilot.common.indicator_display import draw as draw_indicator
    badge_width = min(500, rect.width * .62)
    draw_indicator(rect.x + (rect.width-badge_width)/2, rect.y+rect.height*.16,
                   badge_width, self._font_display, 26 if rect.width > 1200 else 19)"""
MHUD_IND_RECT_NEW = """    from openpilot.common.indicator_display import draw as draw_indicator
    if getattr(self, "_patch_clean_mici_hud", False) and rect.width <= 600:  # [IONIQ5N_V50_MICI_IND_RECT]
      _ind_right = rect.x + rect.width - (204 if getattr(ui_state, "share_data", False) else 126)
      _dt_mode = int(getattr(ui_state, "show_date_time", 3) or 0)
      if _dt_mode == 1:
        _ind_x = rect.x + 202
        _ind_y = rect.y + 66
        _ind_w = max(144, _ind_right - _ind_x)
        _ind_sz = 14
      else:
        _ind_x = rect.x + 96
        _ind_y = rect.y + 66
        _ind_w = max(168, _ind_right - _ind_x)
        _ind_sz = 15
      draw_indicator(_ind_x, _ind_y, _ind_w, self._font_display, _ind_sz)
    else:
      badge_width = min(500, rect.width * .62)
      draw_indicator(rect.x + (rect.width-badge_width)/2, rect.y+rect.height*.16,
                     badge_width, self._font_display, 26 if rect.width > 1200 else 19)"""

MHUD_VALUES_IMPORT_ADD = '''try:  # [IONIQ5N_V84_VALUES_IMPORT]
  from openpilot.selfdrive.ui.mici.patch_display import ValuePanel
except Exception:
  ValuePanel = None'''
MHUD_VALUES_IMPORT_ANCHOR = "from openpilot.selfdrive.ui.mici.onroad import blend_colors"
MHUD_VALUES_INIT_ANCHOR = "    self._patch_params = Params()"
MHUD_VALUES_INIT_ADD = "    self._patch_values = ValuePanel() if ValuePanel is not None else None  # [IONIQ5N_V84_VALUES_INIT]"
MHUD_WHOLE_OLD = '''  def set_wheel_critical_icon(self, critical: bool):
'''
MHUD_WHOLE_NEW = '''  @property
  def whole_display(self) -> bool:  # [IONIQ5N_V84_WHOLE_DISPLAY] only the OBD rows still need the black column at the right
    return self._patch_clean_mici_hud and not ui_state.obd_ble_dongle

  def set_wheel_critical_icon(self, critical: bool):
'''
MHUD_VALUES_DRAW_OLD = '''      draw_text_ui_style(junction_badge, card_x + card_w + 8, strip_y + 3, 17, navi_lavender,
                         font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
'''
MHUD_VALUES_DRAW_NEW = '''      draw_text_ui_style(junction_badge, card_x + card_w + 8, strip_y + 3, 17, navi_lavender,
                         font=self._font_display, border_width=1.0, shadow_offset=1.5, align="left_top", y_offset=0.0)
    if self._patch_values is not None and self._can_draw_top_icons and rect.width <= 600:  # [IONIQ5N_V84_VALUES_DRAW]
      self._patch_values.draw(rect, self._font_display, bool(junction_badge))
'''

# mici/onroad/augmented_road_view.py and confidence_ball.py: the road view uses the whole display
MROAD_RECT_OLD = '''      self.rect.width - SIDE_PANEL_WIDTH,
      self.rect.height,
    )
'''
MROAD_RECT_NEW = '''      self.rect.width - (0 if full else SIDE_PANEL_WIDTH),
      self.rect.height,
    )
'''
MROAD_FULL_OLD = '''    # Create inner content area with border padding
'''
MROAD_FULL_NEW = '''    full = self._hud_renderer.whole_display is True  # [IONIQ5N_V84_FULL_WIDTH] no black column at the right

    # Create inner content area with border padding
'''
MROAD_FADE_OLD = '''      rl.draw_texture_ex(self._fade_texture, rl.Vector2(self._content_rect.x, self._content_rect.y), 0.0, 1.0, rl.WHITE)
'''
MROAD_FADE_NEW = '''      if full:  # [IONIQ5N_V84_FULL_FADE]
        rl.draw_texture_pro(self._fade_texture, rl.Rectangle(0, 0, self._fade_texture.width, self._fade_texture.height),
                            self._content_rect, rl.Vector2(0, 0), 0.0, rl.WHITE)
      else:
        rl.draw_texture_ex(self._fade_texture, rl.Vector2(self._content_rect.x, self._content_rect.y), 0.0, 1.0, rl.WHITE)
'''
MROAD_HUD_OLD = '''    self._hud_renderer.render(self._content_rect)
    self._vision_renderer.render(self._content_rect)
'''
MROAD_HUD_NEW = '''    hud_rect = vision_rect = self._content_rect
    if full:  # [IONIQ5N_V84_FULL_HUD]
      self._draw_behind_texts()
      hud_rect = rl.Rectangle(self.rect.x, self.rect.y, self.rect.width - 38, self.rect.height)  # the upper right pills end left of the ball
      if ui_state.share_data:
        vision_rect = hud_rect
    self._hud_renderer.render(hud_rect)
    self._vision_renderer.render(vision_rect)
'''
MROAD_BEHIND_OLD = '''  def close(self):
    self._model_renderer._overlay.close()
'''
MROAD_BEHIND_NEW = '''  def _draw_behind_texts(self):
    # [IONIQ5N_V84_FULL_BEHIND] whole display: the ball lies behind all texts and warnings
    if not self._traffic_light.is_visible():
      self._confidence_ball.render(self.rect)
    sm = ui_state.sm
    if sm.alive['carState'] and sm['carState'].rightBlindspot and not ui_state.share_data:  # dark ground: the yellow warning must not vanish in the ball
      rl.draw_rectangle_rounded(rl.Rectangle(self.rect.x + self.rect.width - 50, self.rect.y + 74, 48, 64), 0.25, 6, rl.Color(0, 0, 0, 170))

  def close(self):
    self._model_renderer._overlay.close()
'''
MROAD_FACE_OLD = '''    self._driver_state_renderer.draw_onroad(self.rect, alert_to_render is not None)
'''
MROAD_FACE_NEW = '''    # [IONIQ5N_V84_FULL_FACE] whole display: further to the lower right corner
    face_rect = rl.Rectangle(self.rect.x + 60, self.rect.y + 9, self.rect.width, self.rect.height) if full else self.rect
    self._driver_state_renderer.draw_onroad(face_rect, alert_to_render is not None)
'''
MROAD_BALL_OLD = '''    if not self._traffic_light.is_visible():
      self._confidence_ball.render(self.rect)

    self._bookmark_icon'''
MROAD_BALL_NEW = '''    if not full and not self._traffic_light.is_visible():  # [IONIQ5N_V84_FULL_BALL]
      self._confidence_ball.render(self.rect)

    self._bookmark_icon'''
MBALL_OLD = '''import math
import pyray as rl
from openpilot.selfdrive.ui.mici.onroad import SIDE_PANEL_WIDTH
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.lib.application import gui_app
from openpilot.common.filter_simple import FirstOrderFilter


def draw_circle_gradient(center_x: float, center_y: float, radius: int,
                         top: rl.Color, bottom: rl.Color) -> None:
  # Draw a square with the gradient
  rl.draw_rectangle_gradient_v(int(center_x - radius), int(center_y - radius),
                               radius * 2, radius * 2,
                               top, bottom)

  # Paint over square with a ring
  outer_radius = math.ceil(radius * math.sqrt(2)) + 1
  rl.draw_ring(rl.Vector2(int(center_x), int(center_y)), radius, outer_radius,
               0.0, 360.0,
               20, rl.BLACK)


'''
MBALL_NEW = '''import pyray as rl
from openpilot.selfdrive.ui.mici.onroad import SIDE_PANEL_WIDTH
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.lib.application import gui_app
from openpilot.common.filter_simple import FirstOrderFilter


_circles: dict[tuple, rl.Texture] = {}  # one picture for each colour


def draw_circle_gradient(center_x: float, center_y: float, radius: int,
                         top: rl.Color, bottom: rl.Color) -> None:
  # [IONIQ5N_V84_ROUND_BALL] A round picture instead of a square with a black ring: the road lies behind it now.
  key = (radius, top.r, top.g, top.b, bottom.r, bottom.g, bottom.b)
  if key not in _circles:
    size = 4 * radius
    image = rl.gen_image_gradient_linear(size, size, 0, rl.Color(*key[1:4], 255), rl.Color(*key[4:], 255))
    mask = rl.gen_image_color(size, size, rl.BLACK)
    rl.image_draw_circle(mask, size // 2, size // 2, size // 2 - 1, rl.WHITE)
    rl.image_alpha_mask(image, mask)
    _circles[key] = rl.load_texture_from_image(image)
    rl.set_texture_filter(_circles[key], rl.TextureFilter.TEXTURE_FILTER_BILINEAR)
    rl.unload_image(mask)
    rl.unload_image(image)
  texture = _circles[key]
  rl.draw_texture_pro(texture, rl.Rectangle(0, 0, texture.width, texture.height),
                      rl.Rectangle(int(center_x) - radius, int(center_y) - radius, 2 * radius, 2 * radius),
                      rl.Vector2(0, 0), 0.0, rl.Color(255, 255, 255, top.a))


'''

# The whole new file mici/patch_display.py
PATCH_DISPLAY_PY = '''"""[IONIQ5N_V84_DISPLAY] Values of the Ioniq 5 N patch on the road view of the comma.

Display only: no driving code reads anything from here. Every value has its own switch, all of them on one page of the
Carrot web: settings > 패치(실험) > 화면 표시 항목.
"""
import math
import time

import pyray as rl

from openpilot.cereal import log
from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import font_fallback
from openpilot.system.ui.lib.text_draw import draw_text_ui_style
from openpilot.system.ui.lib.text_measure import measure_text_cached

LANE, OFFSET, TORQUE, GAP, FORK = "PatchCanHudLane", "PatchCanHudOffset", "PatchCanHudTorque", "PatchCanHudGap", "PatchCanHudFork"
ITEMS = (  # switch, name on the screen, share of the width in a line with other values
  (LANE, "차로", 98),
  (OFFSET, "보정", 86),
  (TORQUE, "토크", 78),
  (GAP, "간격", 104),
  (FORK, "분기", 92),
)

# Free part of the screen: right of the speed card, below the car ahead, up to the right edge. The driver's face is at the lower right.
LEFT, SPACE = 202, 3
FULL_EDGES = (532, 452, 170)  # right edge, left edge and top of the face when the road view uses the whole display
EDGES = (472, 392, 161)  # the same with the black column at the right
LINES = {1: (1,), 2: (2,), 3: (1, 2), 4: (2, 2), 5: (3, 2)}  # number of values -> values in each line

NORMAL = rl.Color(255, 255, 255, 240)
DIM = rl.Color(170, 180, 192, 220)
AMBER = rl.Color(255, 180, 40, 250)
RED = rl.Color(255, 80, 70, 255)
NONE = ("--", DIM)


def _message(sm, name):
  return sm[name] if sm.alive[name] else None


def lane_offset_cm(sm):
  """How far the car is from the middle between both lane lines, + = right. None without two clear lines or in a lane change."""
  model = _message(sm, "modelV2")
  if model is None or model.meta.laneChangeState != log.LaneChangeState.off:
    return None
  probs, lines = model.laneLineProbs, model.laneLines
  if len(probs) < 4 or len(lines) < 4 or not (probs[1] > 0.7 and probs[2] > 0.7):
    return None
  offset = -50.0 * (lines[1].y[0] + lines[2].y[0])
  return offset if math.isfinite(offset) else None


def torque_percent(sm):
  """Share of the largest steering torque the car is allowed to ask for. None while the car does not steer."""
  control, output = _message(sm, "carControl"), _message(sm, "carOutput")
  if control is None or output is None or not control.latActive:
    return None
  torque = output.actuatorsOutput.torque
  return 100.0 * abs(torque) if math.isfinite(torque) else None


def lane_text(cm):
  if cm is None:
    return NONE
  value = round(cm)
  side = "우 " if value > 0 else "좌 " if value < 0 else ""
  return f"{side}{abs(value)}cm", AMBER if abs(value) >= 30 else NORMAL


def offset_text(hint):
  """The text the lane planner writes: "0" (nothing yet), "4/10 min" (measuring) or "+2 cm (12 min)"."""
  if " cm" in hint:
    return hint.split(" cm")[0] + "cm", NORMAL
  if "/" in hint:
    return hint.split(" ")[0] + "분", DIM
  return "측정 전", DIM


def torque_text(percent):
  if percent is None:
    return NONE
  value = round(percent)
  return f"{value}%", RED if value >= 98 else AMBER if value >= 75 else NORMAL


def gap_text(sm):
  """Time gap to the car ahead / the gap the planner wants (that one contains the distance kept at a standstill)."""
  radar, car = _message(sm, "radarState"), _message(sm, "carState")
  if radar is None or car is None or not radar.leadOne.status:
    return NONE
  distance, speed = radar.leadOne.dRel, car.vEgo
  if not speed >= 3.0:
    return f"{distance:.0f}m", NORMAL
  gap = min(distance / speed, 9.9)
  control, plan = _message(sm, "carControl"), _message(sm, "longitudinalPlan")
  if control is None or plan is None or not control.longActive or not plan.desiredDistance > 0:
    return f"{gap:.1f}초", NORMAL
  wanted = min(plan.desiredDistance / speed, 9.9)
  return f"{gap:.1f}/{wanted:.1f}초", AMBER if gap < 0.7 * wanted else NORMAL


def fork_text(sm):
  """The next fork of the route, and whether the driver has cancelled following it."""
  man = _message(sm, "carrotMan")
  if man is None:
    return NONE
  kind = man.atcType
  if not kind.startswith("fork"):
    return "없음", DIM
  side = "좌" if "left" in kind else "우"
  if "canceled" in kind:
    return side + " 취소됨", AMBER
  distance = max(0, man.xDistToTurn)
  text = f"{distance / 1000:.1f}km" if distance >= 1000 else f"{distance // 10 * 10}m"
  return f"{side} {text}", DIM if "prepare" in kind else NORMAL


def tiles(shares, full=True, junction_text=False, vision_card=False):
  """One box (x, y, width, height) for each value. shares: the shares of the width of the values.
  The junction text of the navigation takes the bottom line, the vision card (ShareData) reaches further down than the speed pills."""
  right, face_left, face_top = FULL_EDGES if full else EDGES
  top, bottom = 136 if vision_card else 121, 200 if junction_text else 230
  if vision_card and not full:  # too low above the face: both lines end left of it
    right, face_top = face_left, bottom
  middle = min(face_top, (top + bottom - SPACE) / 2)
  rows = ((right, top, middle), (face_left, middle + SPACE, bottom))  # right edge, top, bottom of the two lines
  lines = LINES[len(shares)]
  boxes, first = [], 0
  for n, (edge, y, end) in zip(lines, rows[-len(lines):], strict=True):
    line, x = shares[first:first + n], LEFT
    for share in line:
      width = (edge - LEFT - SPACE * (n - 1)) * share / sum(line)
      boxes.append((x, y, width, end - y))
      x += width + SPACE
    first += n
  return boxes


def draw_text(text, x, y, size, room, color, font):
  width = measure_text_cached(font_fallback(font, text), text, size).x
  if width > room:
    size *= room / width
  draw_text_ui_style(text, x, y, size, color, font=font, border_width=0.0, shadow_offset=1.5, align="center", y_offset=0.0)


class ValuePanel:
  def __init__(self):
    self._params = Params()
    self._switched_on = ()
    self._hint = "0"
    self._rows = ()
    self._lane = self._torque = None
    self._params_at = self._sampled_at = self._lane_at = self._text_at = float("-inf")
    self._error_logged = False

  def _is_on(self, key):
    try:
      return self._params.get_bool(key)
    except Exception:
      return False  # before the reboot after an update the old Params build does not know the key

  def _read_params(self):
    self._switched_on = tuple(key for key, _, _ in ITEMS if self._is_on(key))
    if OFFSET in self._switched_on:
      self._hint = str(self._params.get("PatchCanCenterHint") or "0")

  def _sample(self, sm, now):
    dt = now - self._sampled_at
    self._sampled_at = now
    if not 0 <= dt < 1.0:  # first use, or an alert covered the panel: do not go on from the old values
      self._lane = self._torque = None
      self._text_at = float("-inf")

    lane = lane_offset_cm(sm) if LANE in self._switched_on else None
    if lane is not None:
      self._lane = lane if self._lane is None else self._lane + (lane - self._lane) * min(1.0, dt / 0.7)
      self._lane_at = now
    elif now - self._lane_at > 1.0:
      self._lane = None

    torque = torque_percent(sm) if TORQUE in self._switched_on else None
    self._torque = torque if torque is None or self._torque is None else self._torque + (torque - self._torque) * min(1.0, dt / 0.3)

  def _update(self, now):
    if not 0 <= now - self._params_at < 1.5:
      self._params_at = now
      self._read_params()
    if not self._switched_on:
      self._rows = ()
      return
    if 0 <= now - self._sampled_at < 0.1:
      return
    sm = ui_state.sm
    self._sample(sm, now)
    if 0 <= now - self._text_at < 0.3:  # numbers that change faster cannot be read
      return
    self._text_at = now
    text = {
      LANE: lambda: lane_text(self._lane),
      OFFSET: lambda: offset_text(self._hint),
      TORQUE: lambda: torque_text(self._torque),
      GAP: lambda: gap_text(sm),
      FORK: lambda: fork_text(sm),
    }
    self._rows = tuple((name, *text[key](), share) for key, name, share in ITEMS if key in self._switched_on)

  def draw(self, rect, font, junction_text=False):
    try:
      self._update(time.monotonic())
      if not self._rows:
        return
      # The road view passes a wider rectangle when it uses the whole display.
      boxes = tiles([row[3] for row in self._rows], rect.width > 476, junction_text, bool(getattr(ui_state, "share_data", False)))
      for (name, value, color, _), (x, y, width, height) in zip(self._rows, boxes, strict=True):
        rl.draw_rectangle_rounded(rl.Rectangle(rect.x + x, rect.y + y, width, height), 0.25, 8, rl.Color(8, 12, 18, 125))
        small = 8 + 0.1 * height
        middle, below = rect.x + x + 0.5 * width, height - small - 3
        draw_text(name, middle, rect.y + y + 2 + 0.5 * small, small, width - 8, DIM, font)
        draw_text(value, middle, rect.y + y + small + 2 + 0.5 * below, min(34.0, below), width - 10, color, font)
    except Exception:  # the rest of the screen must not depend on this panel
      self._rows = ()
      if not self._error_logged:
        self._error_logged = True
        cloudlog.exception("patch value panel")
'''

# ---------------------------------------------------------------------------
# 18. CarrotPilot Web UI "패치 pull" button + backend action
# ---------------------------------------------------------------------------
ACTIONS_ANCHOR = '  "git_pull",'
ACTIONS_ADD = '  "patch_git_pull",  # [IONIQ5N_CAN_ATC_NOO_PATCH]'

DISPATCHER_LOCK_OLD = '  return (action.startswith("git_") and action not in ("git_log", "git_reset_repo_preview")) or action == "rebuild_all" or ('
DISPATCHER_LOCK_NEW = '  return (action.startswith("git_") and action not in ("git_log", "git_reset_repo_preview")) or action in ("rebuild_all", "patch_git_pull") or (  # [IONIQ5N_REPO_LOCK]'

DISPATCHER_AFTER_GITPULL_ANCHOR = '      result = jobs.result_from_log(job, rc, update_summary=update_summary, summary_key="git_result_pull_done") if update_summary else jobs.result_from_log(job, rc)\n      jobs.finish(job, ok=rc == 0, result=result)\n      return'
DISPATCHER_AFTER_GITPULL_NEW = '''      result = jobs.result_from_log(job, rc, update_summary=update_summary, summary_key="git_result_pull_done") if update_summary else jobs.result_from_log(job, rc)
      if rc == 0:  # [IONIQ5N_V76_FB_CLEAR]
        for _fb_st in ("/data/scons_cache/.ioniq5n_fastboot_build_stamp", "/tmp/scons_cache/.ioniq5n_fastboot_build_stamp"):
          try:
            if os.path.exists(_fb_st):
              os.remove(_fb_st)
          except OSError:
            pass
      if os.path.exists("/data/carrot_patch/apply_patch.py"):  # [IONIQ5N_V86_PATCH_RESULT]
        # The reset above removed the patch, so it has to go back in even when the update itself failed.
        jobs.append(job, "\\n$ re-applying Ioniq5N patch after git pull...\\n")
        patch_cmd = ["python3", "/data/carrot_patch/apply_patch.py", "--repo", repo_dir]
        rc_patch = await jobs.stream_exec(job, [*patch_cmd, "--check"], cwd=repo_dir, timeout=45)
        if rc_patch == 0:
          rc_patch = await jobs.stream_exec(job, patch_cmd, cwd=repo_dir, timeout=45)
        if rc_patch != 0:
          jobs.append(job, "\\n[WARN] full patch failed on this upstream version; keeping UI Patch Pull hook only.\\n")
          await jobs.stream_exec(job, [*patch_cmd, "--ui-only"], cwd=repo_dir, timeout=30)
          # A green result would offer a reboot into the version without the patch. The web page shows the end of the log,
          # and with an update_summary it would show "New Updates" instead of the failure, so leave that out.
          patch_error = "패치가 적용되지 않았습니다. 지금 재부팅하면 패치 없이 동작합니다. 새 패치가 나온 뒤 '패치 pull'을 누르세요. (patch not applied)"
          jobs.append(job, "\\n" + patch_error)
          jobs.finish(job, ok=False, result={"ok": False, "error": patch_error, "error_code": "PATCH_NOT_APPLIED"})
          return
        if rc != 0:
          jobs.append(job, "\\n업데이트는 실패했고, 이전 버전에 패치를 다시 적용했습니다. Git 오류는 위 로그를 보세요. (update failed, see the Git error above)")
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
        rc1 = await jobs.stream_exec(job, ["bash", "-lc", f"cp {patch_dir}/apply_patch.py /tmp/carrot_patch_prev.py; git -C {patch_dir} fetch origin && git -C {patch_dir} reset --hard origin/main"], cwd=patch_dir, timeout=120)
      if rc1 != 0:
        jobs.finish(job, ok=False, result=jobs.result_from_log(job, rc1))
        return
      jobs.progress(job, message="clean previous patch", current=2, total=4)
      jobs.append(job, f"\\n$ python3 {patch_dir}/apply_patch.py --repo {repo_dir} --revert\\n")
      if os.path.isfile("/tmp/carrot_patch_prev.py"):  # the installed version knows every file it changed
        await jobs.stream_exec(job, ["python3", "/tmp/carrot_patch_prev.py", "--repo", repo_dir, "--revert"], cwd=repo_dir, timeout=45)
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

PATCH_WORKER_REL = "scripts/ioniq5n_patch_worker.sh"
PATCH_WORKER_SH = r'''#!/usr/bin/env bash
# [IONIQ5N_V86_WORKER] What the web pages cannot do for the Ioniq 5 N patch. launch_chffrplus.sh starts one per boot.
#  - PatchCanPull = 1 ("get it now"): fetch the newest patch and install it. If it does not fit, the present one stays.
#  - The updater of the Modern web page replaces the checkout: put the patch back in. If it does not fit the new version,
#    go back to the version before. Installing that same version once more then keeps it, without the patch.
#  - PatchCanCenterHint is a text and the Modern web page shows numbers only: mirror it in PatchCanCenterShown.
#  - Keep a copy of the patch settings: one boot without the patch deletes them.
# It ends by itself when rollback.sh has put an older patch in. No file of the checkout changes while the car is on. The copy is never deleted.
set -u
REPO=${1:-/data/openpilot} PATCH=/data/carrot_patch P=/data/params/d COPY=/data/carrot_patch_settings LOG=/data/carrot_patch_log.txt
LOCK=${CARROT_REPO_LOCK_PATH:-/tmp/carrot_repo_update.lock}
NATIVE=/dev/shm/carrot_web_native  # there while the Modern web page runs. The other page puts the patch back in by itself.
KEYS=$REPO/openpilot/common/params_keys.h SELF=$REPO/scripts/ioniq5n_patch_worker.sh
STAGE=${P%/*}/.tmp_ioniq5n_$$       # next to the settings folder, like Params: a file in the folder can be cleared as an unknown key
export GIT_TERMINAL_PROMPT=0
SHOWN='' REFUSED='' COMMIT='' BRANCH='' REPLY='' NAMES='' RESULT='' SKIPPED='' HOLD=0 GONE=0 TRIES=0

say() { printf '%(%F %T)T %s\n' -1 "$*" >> "$LOG"; }
value() { REPLY=''; [ -r "$P/$1" ] && read -r REPLY < "$P/$1"; }
parked() { value IsOnroad; [ "$REPLY" = 0 ]; }
publish() {  # name: move the complete staged file into the settings, or leave everything as it was
  if sync "$STAGE" && [ -s "$STAGE" ] && mv -f "$STAGE" "$P/$1"; then return 0; fi
  rm -f "$STAGE"
  HOLD=$((SECONDS + 60))            # disk full: do not try again every 2 seconds
  return 1
}
put() {
  if printf '%s' "$2" > "$STAGE"; then chmod --reference="$P/PathOffset" "$STAGE" || true; else : > "$STAGE"; fi 2> /dev/null
  publish "$1"
}
result() { RESULT=$1; put PatchCanPull "$1" && RESULT=''; }  # the main loop repeats what could not be written
commit() {  # reads two small files, no process
  local head=''
  BRANCH='' COMMIT=''
  read -r head < "$REPO/.git/HEAD" 2> /dev/null
  case $head in
    ref:*) BRANCH=${head#ref: }; [ ! -r "$REPO/.git/$BRANCH" ] || read -r COMMIT < "$REPO/.git/$BRANCH" ;;
    *) COMMIT=$head ;;
  esac
  [ -n "$COMMIT" ] || COMMIT=$(git -C "$REPO" rev-parse -q --verify HEAD 2> /dev/null)  # a packed ref
}

run_patch() { timeout 120 python3 "$1" --repo "$REPO" "${@:2}" >> "$LOG" 2>&1; }
complete() {  # every place of this patch is in the checkout, and the file that --ui-only leaves out
  local out
  [ -f "$SELF" ] && out=$(timeout 120 python3 "$1" --repo "$REPO" --check 2>&1) || return 1
  ! grep -qE -- '-> applied|ERROR' <<< "$out" || return 1
  SKIPPED=''
  ! grep -q -- '-> skipped' <<< "$out" || SKIPPED=12  # this version starts no worker any more: say so
}
fits() { run_patch "$1" --check && run_patch "$1" && complete "$1"; }
space() { [ "$(df -Pk "$REPO" | awk 'NR == 2 {print $4}')" -ge 100000 ]; }  # 100 MB, for the files of the patch and of git
alone() {  # someone may be applying the patch by hand in a terminal
  for _ in {1..60}; do pgrep -f 'apply_patch[.]py' > /dev/null || break; sleep 1; done
}

names() {  # the patch settings that this version knows; empty in a checkout without the patch
  local text=''
  [ ! -r "$KEYS" ] || text=$(< "$KEYS")      # read once: the first and the last key of the patch prove that it is complete
  if [[ $text != *'"PatchCanAtcEnable"'* || $text != *'"PatchCanPull"'* ]]; then NAMES=''; return; fi
  NAMES=$(grep -oE '^ *\{"(PatchCan[A-Za-z0-9]+|SteerRatioHighSpeedRate)"' <<< "$text" | grep -oE '[A-Za-z][A-Za-z0-9]+' | grep -vxE 'PatchCanPull|PatchCanCenterShown')
}
save_copy() {
  local f k
  [ -n "$NAMES" ] || return 0
  mkdir -p "$COPY"
  for k in $NAMES; do
    if [ ! -s "$P/$k" ] || cmp -s "$P/$k" "$COPY/$k"; then continue; fi
    if cp -p "$P/$k" "$COPY/.new" 2> /dev/null && cmp -s "$P/$k" "$COPY/.new"; then mv -f "$COPY/.new" "$COPY/$k"; else rm -f "$COPY/.new"; fi
  done
  for f in "$COPY"/*; do  # a setting that this version does not know any more
    [ ! -e "$f" ] || grep -qx -- "${f##*/}" <<< "$NAMES" || rm -rf "$f"
  done
}
restore_copy() {  # before the manager writes the defaults
  local k
  for k in $NAMES; do
    if [ ! -s "$COPY/$k" ] || [ -e "$P/$k" ]; then continue; fi
    if ! cp -p "$COPY/$k" "$STAGE" 2> /dev/null || ! cmp -s "$COPY/$k" "$STAGE"; then : > "$STAGE"; fi
    publish "$k" || break
    say "setting put back: $k"
  done
}

mirror() {  # 0 nothing yet, 1..10 = 0..9 of 10 minutes measured, 11..31 = -10..+10 cm
  local code=0
  value PatchCanCenterHint
  if [[ $REPLY =~ ^([+-]?)([0-9]|10)\ cm ]]; then code=$((21 + ${BASH_REMATCH[1]/+/}${BASH_REMATCH[2]}))
  elif [[ $REPLY =~ ^([0-9])/10 ]]; then code=$((1 + BASH_REMATCH[1])); fi
  value PatchCanCenterShown
  if [ "$REPLY" != "$code" ]; then
    if [ "$REPLY" = 0 ] && [ -n "$SHOWN" ] && [ "$SHOWN" = "$code" ]; then  # the user chose "measure anew"
      put PatchCanCenterHint 0 || return
      code=0
    fi
    [ "$REPLY" = "$code" ] || put PatchCanCenterShown "$code" || return
  fi
  SHOWN=$code
}

pull() {
  local dir rc=11
  parked || { result 7; return; }
  put PatchCanPull 2 || return      # disk full: the request stays and is tried again later
  say "== patch pull"
  dir=$(mktemp -d) || { result 11; return; }
  if ! timeout 180 git -C "$PATCH" fetch -q origin +main:refs/remotes/origin/main >> "$LOG" 2>&1; then rc=5
  elif git -C "$PATCH" show origin/main:apply_patch.py > "$dir/new.py" 2>> "$LOG" && [ -s "$dir/new.py" ]; then
    exec 7>> "$LOCK"
    if ! space; then say "less than 100 MB free"
    elif flock -w 30 7; then
      alone
      if ! cp "$PATCH/apply_patch.py" "$dir/old.py"; then :
      elif cmp -s "$dir/new.py" "$dir/old.py" && complete "$dir/old.py"; then rc=4
      elif ! parked; then rc=7
      else
        save_copy
        run_patch "$dir/old.py" --revert
        if fits "$dir/new.py" && git -C "$PATCH" reset -q --hard origin/main >> "$LOG" 2>&1; then rc=${SKIPPED:-3}
        else
          run_patch "$dir/new.py" --revert
          fits "$dir/old.py" && rc=6
        fi
        names
        sync
      fi
    fi
    exec 7>&-
  fi
  rm -rf "$dir"
  say "== result $rc"
  result "$rc"
}

keep() {  # the checkout moved
  local rc
  parked || return 0                # the next rounds try again
  exec 7>> "$LOCK"
  if ! flock -w 900 7; then exec 7>&-; return; fi  # the updater holds it until the files are complete
  alone
  commit
  if [ -e "$REPO/.git/carrot-update" ] || [ -z "$COMMIT" ] || ! parked; then exec 7>&-; return; fi
  if ! grep -q '"PatchCanPull"' "$PATCH/apply_patch.py"; then  # rollback.sh put an older patch in: that is wanted, leave it alone
    HEAD0=$COMMIT BRANCH0=$BRANCH TRIES=0
    exec 7>&-
    return
  fi
  if ! space; then
    say "less than 100 MB free, the patch waits"
    HOLD=$((SECONDS + 60))
    exec 7>&-
    return
  fi
  if [ "$COMMIT" != "$HEAD0" ]; then
    save_copy
    say "== the checkout moved from ${HEAD0:0:9} to ${COMMIT:0:9}"
    if fits "$PATCH/apply_patch.py"; then rc=${SKIPPED:-8}
    elif [ "$TRIES" -lt 5 ] && run_patch "$PATCH/apply_patch.py" --check; then  # it fits, only the writing failed: again in a minute
      TRIES=$((TRIES + 1)) HOLD=$((SECONDS + 60))
      exec 7>&-
      return
    elif [ "$BRANCH" = "$BRANCH0" ] && [ "$COMMIT" != "$REFUSED" ]; then
      REFUSED=$COMMIT
      git -C "$REPO" -c core.hooksPath=/dev/null reset -q --hard "$HEAD0" >> "$LOG" 2>&1 && fits "$PATCH/apply_patch.py" && rc=9 || rc=10
      commit
    else rc=10; fi
    rm -f /data/scons_cache/.ioniq5n_fastboot_build_stamp /tmp/scons_cache/.ioniq5n_fastboot_build_stamp
    sync
    say "== result $rc"
    result "$rc"
  fi
  HEAD0=$COMMIT BRANCH0=$BRANCH TRIES=0
  exec 7>&-
}

older_patch() {  # rollback.sh is through: an older patch without this worker, and nobody is working on the checkout
  local rc=1
  exec 7>> "$LOCK"
  if flock -n 7 && [ ! -e "$SELF" ] && [ ! -e "$REPO/.git/carrot-update" ] && ! pgrep -f 'apply_patch[.]py' > /dev/null; then
    grep -q '"PatchCanPull"' "$KEYS" || ! grep -q '"PatchCanAtcEnable"' "$KEYS" || rc=0
  fi
  exec 7>&-
  return "$rc"
}

main() {
  exec 8>> /tmp/ioniq5n_patch_worker.lock
  flock -n 8 || exit 0
  [ -f "$PATCH/apply_patch.py" ] || exit 0
  [ "$(stat -c %s "$LOG" 2> /dev/null || echo 0)" -lt 500000 ] || mv -f "$LOG" "$LOG.old"
  rm -f "${P%/*}"/.tmp_ioniq5n_*
  names
  restore_copy
  save_copy
  value PatchCanPull
  case $REPLY in 6 | 9 | 10 | 11) ;; 2) result 11 ;; *) [ "$REPLY" = 0 ] || result 0 ;; esac  # "done, reboot" ends with the boot
  commit
  HEAD0=$COMMIT BRANCH0=$BRANCH
  while sleep 2 8>&-; do
    if [ "$SECONDS" -ge "$HOLD" ]; then
      mirror
      if [ "$SECONDS" -ge "$HOLD" ]; then
        value PatchCanPull
        case $REPLY in
          1) RESULT='' && pull ;;
          2) result "${RESULT:-0}" ;;   # left over from a failed write, or chosen by the user
          *) [ -z "$RESULT" ] || result "$RESULT" ;;
        esac
      fi
    fi
    commit
    [ "$COMMIT" = "$HEAD0" ] || if [ ! -e "$NATIVE" ]; then HEAD0=$COMMIT BRANCH0=$BRANCH; elif [ "$SECONDS" -ge "$HOLD" ]; then keep; fi
    if [ -e "$SELF" ]; then GONE=0
    elif older_patch; then
      GONE=$((GONE + 1))
      if [ "$GONE" -ge 3 ]; then  # about 6 s
        say "== an older patch is in the checkout, the worker ends"
        exit 0
      fi
    else GONE=0; fi
  done
}
main
exit'''

LAUNCH_WORKER_OLD = '''    start_carrot_web
  )
'''
LAUNCH_WORKER_NEW = '''    start_carrot_web
    # [IONIQ5N_V86_WORKER] patch pull and patch keeping for the Modern web page
    [ ! -f "$DIR/scripts/ioniq5n_patch_worker.sh" ] || setsid nice -n 10 bash "$DIR/scripts/ioniq5n_patch_worker.sh" "$DIR" >> /tmp/ioniq5n_patch_worker.log 2>&1 < /dev/null &
  )
'''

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
    has_1244 = bool(re.search(r"^BO_\s+1244\s+", text, re.M))
    if has_1244:
        return text, "already"
    out = text.rstrip() + "\n" + DBC_4DC_BLOCK
    return out, "applied"


# ---------------------------------------------------------------------------
# 18. openpilot/selfdrive/controls/lib/steer_ratio.py & controlsd.py (v4.7 High-Speed SR Multiplier)
# ---------------------------------------------------------------------------
STEER_RATIO_FULL = '''import math  # [IONIQ5N_V47_HS_SR]


DEFAULT_STEER_RATIO_RATE = 100.0
MIN_STEER_RATIO_RATE = 30.0
MAX_STEER_RATIO_RATE = 200.0
DEFAULT_HIGH_SPEED_SR_RATE = 100.0
MIN_HIGH_SPEED_SR_RATE = 50.0
MAX_HIGH_SPEED_SR_RATE = 150.0
HIGH_SPEED_SR_V_MIN_KPH = 40.0
HIGH_SPEED_SR_V_MAX_KPH = 150.0
MIN_STEER_RATIO = 0.1


def apply_high_speed_steer_ratio(base_steer_ratio: float, high_speed_rate: float, v_ego: float) -> float:
  sr = max(base_steer_ratio, MIN_STEER_RATIO)
  if not math.isfinite(high_speed_rate) or not MIN_HIGH_SPEED_SR_RATE <= high_speed_rate <= MAX_HIGH_SPEED_SR_RATE:
    high_speed_rate = DEFAULT_HIGH_SPEED_SR_RATE
  if abs(high_speed_rate - DEFAULT_HIGH_SPEED_SR_RATE) < 1e-6 or not math.isfinite(v_ego):
    return sr
  v_kph = v_ego * 3.6
  if v_kph <= HIGH_SPEED_SR_V_MIN_KPH:
    return sr
  t = min(1.0, (v_kph - HIGH_SPEED_SR_V_MIN_KPH) / (HIGH_SPEED_SR_V_MAX_KPH - HIGH_SPEED_SR_V_MIN_KPH))
  mult = 1.0 + t * (high_speed_rate * 0.01 - 1.0)
  return max(sr * mult, MIN_STEER_RATIO)


def resolve_vehicle_model_steer_ratio(live_steer_ratio: float, steer_ratio_rate: float,
                                      custom_steer_ratio: float,
                                      high_speed_rate: float = DEFAULT_HIGH_SPEED_SR_RATE,
                                      v_ego: float = 0.0) -> float:
  live_steer_ratio = max(live_steer_ratio, MIN_STEER_RATIO)
  custom_steer_ratio *= 0.1
  if math.isfinite(custom_steer_ratio) and custom_steer_ratio > 1.0:
    base_sr = custom_steer_ratio
  else:
    if not math.isfinite(steer_ratio_rate) or not MIN_STEER_RATIO_RATE <= steer_ratio_rate <= MAX_STEER_RATIO_RATE:
      steer_ratio_rate = DEFAULT_STEER_RATIO_RATE
    base_sr = max(live_steer_ratio * steer_ratio_rate * 0.01, MIN_STEER_RATIO)

  return apply_high_speed_steer_ratio(base_sr, high_speed_rate, v_ego)
'''

CONTROLSD_SR_OLD = """    sr = resolve_vehicle_model_steer_ratio(lp.steerRatio,
                                           self.params.get_float("SteerRatioRate"),
                                           self.params.get_float("CustomSR"))"""
CONTROLSD_SR_NEW = """    try:  # [IONIQ5N_V47_CONTROLSD_SR]
      _hs_sr_rate = self.params.get_float("SteerRatioHighSpeedRate")
    except Exception:
      _hs_sr_rate = 100.0
    sr = resolve_vehicle_model_steer_ratio(lp.steerRatio,
                                           self.params.get_float("SteerRatioRate"),
                                           self.params.get_float("CustomSR"),
                                           _hs_sr_rate,
                                           float(getattr(CS, "vEgo", 0.0)))"""

# ---------------------------------------------------------------------------
# 18b. v8.1 Non-finite curvature guard (controlsd.py) & v7.7 Tanh Nonlinear Friction (latcontrol_torque.py)
# ---------------------------------------------------------------------------
# v8.1: the v7.7-v7.9.3 S-curve filter was removed. It added lag inside the lane-path loop, which is
# weakly damped, and fed target wobble to the wheel. Upstream's filter is used again. Only a
# non-finite guard is kept: upstream lets NaN latch in self.desired_curvature and in the torque integrator,
# and rate-limits an infinite target into a full turn. Finite inputs give exactly the upstream command.
CONTROLSD_LAT_INPUTS_OLD = """    CC.latActive = CC.latActive and lateral_ready
"""
CONTROLSD_LAT_INPUTS_NEW = """    # [IONIQ5N_V81_LAT_INPUTS] self.curvature contains angle, speed, roll and steer ratio. NaN would stay in the
    # torque integrator for the whole drive, so do not steer on such a frame.
    lat_inputs_ok = math.isfinite(self.curvature) and math.isfinite(CS.vEgo)
    CC.latActive = CC.latActive and lateral_ready and lat_inputs_ok
"""
CONTROLSD_CURV_HOLD_OLD = """    self.desired_curvature, curvature_limited = clip_curvature(CS.vEgo, self.desired_curvature, new_desired_curvature, lp.roll)"""
CONTROLSD_CURV_HOLD_NEW = """    # [IONIQ5N_V81_CURV_HOLD] Hold the last curvature while the target is not finite, for at most 0.5 s (when a silent
    # model also counts as dead). Then turn lateral off and follow the wheel until the target is finite again.
    self._bad_target_frames = 0 if math.isfinite(new_desired_curvature) else getattr(self, "_bad_target_frames", 0) + 1
    if self._bad_target_frames > 50:
      if self._bad_target_frames == 51:
        cloudlog.error("lateral off: curvature target not finite")
      CC.latActive = False
      new_desired_curvature = self.curvature
    curvature_limited = False
    if lat_inputs_ok and math.isfinite(new_desired_curvature):
      self.desired_curvature, curvature_limited = clip_curvature(CS.vEgo, self.desired_curvature, new_desired_curvature, lp.roll)"""

CONTROLSD_FADE_CLASS_OLD = '''class Controls:
  def __init__(self) -> None:
'''
CONTROLSD_FADE_CLASS_NEW = '''MODE_FADE_MAX_SPEED = 60.0 / 3.6        # m/s
MODE_FADE_MAX_ACCEL = 0.9               # m/s^2, a larger difference (wrong lane line) goes away as fast as without a fade
MODE_FADE_MAX_CURVATURE = 0.015         # 1/m, the same for low speeds
MODE_FADE_MAX_COMMAND = 2.6             # m/s^2, no fade from here on: near the limit of the steering torque a late command costs room
MODE_FADE_CANCEL_T = 0.2                # s, for the rest of a fade when it is not allowed any more


class ModeFade:  # [IONIQ5N_V86_MODE_FADE]
  """Lane mode and laneless driving want different curvatures. Keeps the difference at a change and lets it go to zero."""
  def __init__(self):
    self.frame, self.lane = -2, None
    self.off = self.step = self.base = 0.0

  def start(self, frame, lane, target, desired, seconds, tau, v_ego, allowed):
    """Call before the smoothing with time constant tau. Returns the value that the smoothing continues from: without a fade the last command."""
    if not (math.isfinite(target) and math.isfinite(desired)):
      self.off = 0.0
      return desired   # the frame is not counted, so there is no fade right after the gap
    fresh, changed = frame - self.frame == 1, lane != self.lane
    self.frame, self.lane = frame, lane
    if not fresh or seconds <= 0.0 or (changed and not allowed):
      self.off = 0.0
    elif changed:
      most = min(MODE_FADE_MAX_CURVATURE, MODE_FADE_MAX_ACCEL / max(v_ego, 5.0) ** 2)
      self.off = min(max(desired - target, -most), most)
      self.base = desired - self.off
      self.step = abs(self.off) * DT_CTRL / max(seconds, 2.0 * tau)   # never steeper than the smoothing alone
    elif self.off and not allowed:
      self.step = max(self.step, abs(self.off) * DT_CTRL / max(MODE_FADE_CANCEL_T, 2.0 * tau))
    return self.base if self.off else desired

  def mix(self, smoothed):
    """Call after the smoothing. Returns the new target."""
    if not self.off:
      return smoothed
    self.base = smoothed
    self.off = math.copysign(max(abs(self.off) - self.step, 0.0), self.off)
    return smoothed + self.off

  def limit(self, desired):
    """Call when the command was limited: the smoothing must not run away from it."""
    if self.off:
      self.base = desired - self.off


class Controls:
  def __init__(self) -> None:
'''
CONTROLSD_FADE_INIT_OLD = '''    self.px_steering = ParallaxSteering()
'''
CONTROLSD_FADE_INIT_NEW = '''    self.mode_fade = ModeFade()  # [IONIQ5N_V86_MODE_FADE_INIT]
    self.mode_fade_time = 0.0
    self.px_steering = ParallaxSteering()
'''
CONTROLSD_FADE_READ_OLD = '''    if not CC.latActive:
      new_desired_curvature = self.curvature
    elif use_px_steering:
'''
CONTROLSD_FADE_READ_NEW = '''    if self.sm.frame % 50 == 0:  # [IONIQ5N_V86_MODE_FADE_PARAM] an old Params build does not know the key before the reboot
      try:
        self.mode_fade_time = min(max(self.params.get_int("PatchCanModeFade"), 0), 7) * 0.1
      except Exception:
        self.mode_fade_time = 0.0
    mode_fade_ok = CS.vEgo < MODE_FADE_MAX_SPEED and abs(self.desired_curvature) * CS.vEgo ** 2 < MODE_FADE_MAX_COMMAND and \\
                   not (CS.leftBlinker or CS.rightBlinker or CS.steeringPressed) and model_v2.meta.desire == log.Desire.none
    if not CC.latActive:
      new_desired_curvature = self.curvature
    elif use_px_steering:
'''
CONTROLSD_FADE_USE_OLD = '''        curvature = get_lag_adjusted_curvature(self.CP, CS.vEgo, lat_plan.psis, lat_plan.curvatures, steer_actuator_delay + lat_smooth_seconds, lat_plan.distances)
        new_desired_curvature = smooth_value(curvature, self.desired_curvature, lat_smooth_seconds)
    else:
      target_curvature = model_v2.action.desiredCurvature
      laneless_tau = laneless_curvature_smooth_tau(CS.vEgo, target_curvature, self.desired_curvature)
      new_desired_curvature = smooth_value(target_curvature, self.desired_curvature, laneless_tau)
'''
CONTROLSD_FADE_USE_NEW = '''        curvature = get_lag_adjusted_curvature(self.CP, CS.vEgo, lat_plan.psis, lat_plan.curvatures, steer_actuator_delay + lat_smooth_seconds, lat_plan.distances)
        fade_from = self.mode_fade.start(self.sm.frame, True, curvature, self.desired_curvature, self.mode_fade_time, lat_smooth_seconds, CS.vEgo, mode_fade_ok)  # [IONIQ5N_V86_MODE_FADE_USE]
        new_desired_curvature = self.mode_fade.mix(smooth_value(curvature, fade_from, lat_smooth_seconds))
    else:
      target_curvature = model_v2.action.desiredCurvature
      laneless_tau = laneless_curvature_smooth_tau(CS.vEgo, target_curvature, self.desired_curvature)
      fade_from = self.mode_fade.start(self.sm.frame, False, target_curvature, self.desired_curvature, self.mode_fade_time, laneless_tau, CS.vEgo, mode_fade_ok)
      new_desired_curvature = self.mode_fade.mix(smooth_value(target_curvature, fade_from, laneless_tau))
'''
CONTROLSD_FADE_LIMIT_OLD = '''    actuators.curvature = float(self.desired_curvature)
'''
CONTROLSD_FADE_LIMIT_NEW = '''    if self.desired_curvature != new_desired_curvature:  # [IONIQ5N_V86_MODE_FADE_LIMIT] by the jerk, the acceleration or the curvature
      self.mode_fade.limit(self.desired_curvature)
    actuators.curvature = float(self.desired_curvature)
'''

LATTORQUE_INIT_ANCHOR = "    self.friction_default = self.torque_params.friction"
LATTORQUE_INIT_ADD = "    self._tanh_fric_scale = 0.0  # [IONIQ5N_V77_TANH_INIT]"

LATTORQUE_PARAM_ANCHOR = "      self.lateralTorqueCustom = lateralTorqueCustom"
LATTORQUE_PARAM_ADD = """      try:  # [IONIQ5N_V781_TANH_PARAM]
        _raw_tfs = self.params.get("PatchCanTanhFrictionScale") if hasattr(self.params, "get") else None
        if _raw_tfs is None and hasattr(self.params, "get_default_value"):
          _raw_tfs = self.params.get_default_value("PatchCanTanhFrictionScale")
        if _raw_tfs is not None:
          _txt_tfs = _raw_tfs.decode("utf-8", errors="ignore").strip() if isinstance(_raw_tfs, (bytes, bytearray)) else str(_raw_tfs).strip()
          _tfs = int(float(_txt_tfs)) if _txt_tfs else 25
        else:
          _tfs = int(self.params.get_int("PatchCanTanhFrictionScale"))
        self._tanh_fric_scale = max(0.0, min(1.0, _tfs * 0.01))
      except Exception:
        self._tanh_fric_scale = 0.0"""

LATTORQUE_FF_OLD = """        ff = self.torque_from_lateral_accel(LatControlInputs(gravity_adjusted_lateral_accel, roll_compensation, CS.vEgo, CS.aEgo), self.torque_params,
                                            friction_input, lateral_accel_deadzone, friction_compensation=True,
                                            gravity_adjusted=True)"""
LATTORQUE_FF_NEW = """        if getattr(self, "_tanh_fric_scale", 0.0) > 0.0:  # [IONIQ5N_V793_TANH_FF]
          ff = self.torque_from_lateral_accel(LatControlInputs(gravity_adjusted_lateral_accel, roll_compensation, CS.vEgo, CS.aEgo), self.torque_params,
                                              0.0, 0.0, friction_compensation=False,
                                              gravity_adjusted=True)
          _e = float(friction_input) if math.isfinite(friction_input) else 0.0
          _v = max(0.0, float(CS.vEgo)) if math.isfinite(CS.vEgo) else 0.0
          _spd_frac = min(1.0, _v / 8.33)
          _s_base = float(self._tanh_fric_scale)
          _s = max(min(_s_base, 0.06), _s_base * _spd_frac, 1e-3)
          _dz_floor = 0.008 + 0.022 * _spd_frac
          _dz = max(float(lateral_accel_deadzone), _dz_floor) if math.isfinite(lateral_accel_deadzone) else _dz_floor
          _em = abs(_e)
          _soft_gate = (_em * _em) / (_em * _em + _dz * _dz)
          ff += float(self.torque_params.friction) * math.tanh(_e / _s) * _soft_gate
          # v7.9.3: Speed-gated straight-road center P-noise attenuation ONLY above 43 km/h (12..18 m/s ramp, max -35%).
          # Zero attenuation below 43 km/h so low-speed traffic-jam steering authority (low_speed_factor) is 100% preserved.
          _hi_w = 0.0 if _v <= 12.0 else (1.0 if _v >= 18.0 else (_v - 12.0) / 6.0)
          if _hi_w > 0.0:
            _pe_gate = (_em * _em) / (_em * _em + 0.0016)
            pid_log.error = float(pid_log.error * (1.0 - _hi_w * 0.35 * (1.0 - _pe_gate)))
        else:
          ff = self.torque_from_lateral_accel(LatControlInputs(gravity_adjusted_lateral_accel, roll_compensation, CS.vEgo, CS.aEgo), self.torque_params,
                                              friction_input, lateral_accel_deadzone, friction_compensation=True,
                                              gravity_adjusted=True)"""


# ---------------------------------------------------------------------------
# 19. launch_chffrplus.sh (v7.6 Hash-Guarded Fast-Boot Optimization)
# ---------------------------------------------------------------------------
LAUNCH_PYDEPS_START_OLD = """function bootstrap_runtime_dependencies {
  if ! ensure_python_package serial pyserial 1 || \\"""
LAUNCH_PYDEPS_START_NEW = """function bootstrap_runtime_dependencies {
  # [IONIQ5N_V76_FASTBOOT_PYDEPS] Hash-guarded wheel stamp cache (skips 17x serial python3 checks when unchanged)
  local _fb_pydeps_stamp="$PYDEPS/.ioniq5n_pydeps_stamp"
  local _fb_pydeps_key
  _fb_pydeps_key="$( {
    cat /VERSION 2>/dev/null || true
    python3 -V 2>&1 || true
    sha256sum "$DIR/launch_chffrplus.sh" 2>/dev/null || true
    ls -1 "$DIR/third_party/wheels" 2>/dev/null || true
  } | sha256sum | awk '{print $1}' )"
  if [ -n "$_fb_pydeps_key" ] && [ -d "$PYDEPS" ] && [ -f "$_fb_pydeps_stamp" ] \\
     && [ "$(cat "$_fb_pydeps_stamp" 2>/dev/null || true)" = "$_fb_pydeps_key" ] \\
     && [ -n "$(find "$PYDEPS" -maxdepth 1 -mindepth 1 ! -name '.*' -print -quit 2>/dev/null)" ]; then
    echo "Runtime dependencies cached (fast-boot)."
    return 0
  fi

  if ! ensure_python_package serial pyserial 1 || \\"""

LAUNCH_PYDEPS_END_OLD = """  ensure_python_package shapely shapely 0
}"""
LAUNCH_PYDEPS_END_NEW = """  ensure_python_package shapely shapely 0
  # [IONIQ5N_V76_FASTBOOT_PYDEPS_WRITE]
  if [ -n "$_fb_pydeps_key" ] && [ -d "$PYDEPS" ]; then
    printf '%s\\n' "$_fb_pydeps_key" > "$_fb_pydeps_stamp.tmp" && mv -f "$_fb_pydeps_stamp.tmp" "$_fb_pydeps_stamp"
  fi
}"""

LAUNCH_NATIVE_OLD = """function invalidate_native_build_if_needed {
  local missing=0
  local path

  for path in "$DIR/openpilot/system/loggerd/loggerd" "$DIR/openpilot/system/loggerd/encoderd" "$DIR/openpilot/system/camerad/camerad"; do
    if [ ! -x "$path" ]; then
      echo "Missing native binary: $path"
      missing=1
    fi
  done

  if [ "$missing" = "1" ]; then
    FORCE_REBUILD=1
  fi

  # A prebuilt checkout can retain params_pyx.so from before new keys were
  # added. Check the loaded registry, not just the presence of native binaries.
  if ! python3 "$DIR/openpilot/system/manager/params_check.py"; then
    FORCE_REBUILD=1
  fi
}"""
LAUNCH_NATIVE_NEW = """function _ioniq5n_fastboot_build_key {  # [IONIQ5N_V76_FASTBOOT_NATIVE]
  local _f
  {
    cat /VERSION 2>/dev/null || true
    git -C "$DIR" --no-optional-locks rev-parse HEAD 2>/dev/null || true
    sha256sum \\
      "$DIR/SConstruct" \\
      "$DIR/openpilot/common/params_keys.h" \\
      "$DIR/openpilot/common/params_pyx.so" \\
      "$DIR/opendbc_repo/opendbc/car/car.capnp" \\
      "$DIR/openpilot/cereal/log.capnp" \\
      "$DIR/openpilot/cereal/custom.capnp" \\
      "$DIR/openpilot/cereal/deprecated.capnp" \\
      "$DIR/opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc" \\
      "$DIR/opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc" \\
      /data/carrot_patch/apply_patch.py 2>/dev/null || true
    while IFS= read -r _f; do
      case "$_f" in
        *.c|*.cc|*.cpp|*.h|*.hpp|*.pyx|*.pxd|*.capnp|*.dbc|*SConstruct|*SConscript)
          sha256sum "$DIR/$_f" 2>/dev/null || true
          ;;
      esac
    done < <(git -C "$DIR" --no-optional-locks diff --name-only 2>/dev/null || true)
  } | sha256sum | awk '{print $1}'
}

function invalidate_native_build_if_needed {
  local missing=0
  local path

  for path in "$DIR/openpilot/system/loggerd/loggerd" "$DIR/openpilot/system/loggerd/encoderd" "$DIR/openpilot/system/camerad/camerad" "$DIR/openpilot/selfdrive/pandad/pandad"; do
    if [ ! -x "$path" ]; then
      echo "Missing native binary: $path"
      missing=1
    fi
  done
  if [ ! -f "$DIR/openpilot/common/params_pyx.so" ]; then
    echo "Missing native module: $DIR/openpilot/common/params_pyx.so"
    missing=1
  fi

  if [ "$missing" = "1" ]; then
    FORCE_REBUILD=1
    _FB_BUILD_VALID=0
  fi

  # Skip redundant params_check.py only when the post-build fast-boot stamp matches
  # the exact current params_keys.h + params_pyx.so + HEAD + native-file hashes.
  if [ "${_FB_BUILD_VALID:-0}" != "1" ]; then
    if ! python3 "$DIR/openpilot/system/manager/params_check.py"; then
      FORCE_REBUILD=1
    fi
  fi
}"""

LAUNCH_BUILD_OLD = """  FORCE_REBUILD=0
  # A reset before the Params build must still force the full build below.
  [ "$BUILD_STATE_RESET" = "1" ] && FORCE_REBUILD=1
  # Freeze both model choices before preparing either backend.
  flock /tmp/big_model_selection.lock python3 -m openpilot.common.big_model_catalog || exit 1
  prepare_big_model_if_needed
  invalidate_modeld_build_if_needed
  invalidate_native_build_if_needed


  rm -f openpilot/selfdrive/pandad/*.so
  # write tmux scrollback to a file
  tmux capture-pane -pq -S-1500 > /tmp/launch_log

  # start manager
  cd openpilot/system/manager
  if [ "$FORCE_REBUILD" = "1" ] || [ ! -f $DIR/prebuilt ]; then
    # C4: missing binaries or a reset can force a real build even with unchanged inputs.
    if [ "$FORCE_REBUILD" = "1" ] && [ ! -f "$BUILD_MARKER" ]; then
      arm_build_marker
    fi
    if ! run_startup_command ./build.py; then
      echo "openpilot build failed, not starting manager."
      show_startup_failure "openpilot build failed"
    fi
    if [ "$FORCE_REBUILD" = "1" ]; then
      mkdir -p "$DIR/openpilot/selfdrive/modeld/models"
      echo -n "$MODEL_BUILD_STAMP_VALUE" > "$DIR/openpilot/selfdrive/modeld/models/.build_stamp"
      if [ -n "$BIG_MODEL_SHA" ] && big_model_artifact_ready; then
        echo -n "$BIG_MODEL_SHA" > "$DIR/openpilot/selfdrive/modeld/models/.big_model_build_stamp"
      fi
    fi
  fi
  finish_build_marker
  # Never start driving services if a rebuild left the Params registry stale.
  if ! run_startup_command python3 "$DIR/openpilot/system/manager/params_check.py"; then
    echo "Native Params still do not match this checkout; not starting manager."
    show_startup_failure "Native Params do not match this checkout"
  fi"""
LAUNCH_BUILD_NEW = """  FORCE_REBUILD=0
  # A reset before the Params build must still force the full build below.
  [ "$BUILD_STATE_RESET" = "1" ] && FORCE_REBUILD=1
  # Freeze both model choices before preparing either backend.
  flock /tmp/big_model_selection.lock python3 -m openpilot.common.big_model_catalog || exit 1
  prepare_big_model_if_needed
  invalidate_modeld_build_if_needed

  # [IONIQ5N_V76_FASTBOOT_BUILD] Verify build-input stamp in $SCONS_CACHE (keeps is_prebuilt() untouched)
  _FB_BUILD_STAMP="$SCONS_CACHE/.ioniq5n_fastboot_build_stamp"
  _FB_BUILD_KEY="$(_ioniq5n_fastboot_build_key)"
  _FB_BUILD_VALID=0
  if [ "$FORCE_REBUILD" = "0" ] && [ -n "$_FB_BUILD_KEY" ] && [ -f "$_FB_BUILD_STAMP" ] \\
     && [ "$(cat "$_FB_BUILD_STAMP" 2>/dev/null || true)" = "$_FB_BUILD_KEY" ]; then
    _FB_BUILD_VALID=1
  fi
  invalidate_native_build_if_needed


  rm -f openpilot/selfdrive/pandad/*.so
  # write tmux scrollback to a file
  tmux capture-pane -pq -S-1500 > /tmp/launch_log

  # start manager
  cd openpilot/system/manager
  if [ "$FORCE_REBUILD" = "1" ] || { [ ! -f "$DIR/prebuilt" ] && [ "$_FB_BUILD_VALID" != "1" ]; }; then
    # C4: missing binaries or a reset can force a real build even with unchanged inputs.
    if [ "$FORCE_REBUILD" = "1" ] && [ ! -f "$BUILD_MARKER" ]; then
      arm_build_marker
    fi
    if ! run_startup_command ./build.py; then
      echo "openpilot build failed, not starting manager."
      show_startup_failure "openpilot build failed"
    fi
    if [ "$FORCE_REBUILD" = "1" ]; then
      mkdir -p "$DIR/openpilot/selfdrive/modeld/models"
      echo -n "$MODEL_BUILD_STAMP_VALUE" > "$DIR/openpilot/selfdrive/modeld/models/.build_stamp"
      if [ -n "$BIG_MODEL_SHA" ] && big_model_artifact_ready; then
        echo -n "$BIG_MODEL_SHA" > "$DIR/openpilot/selfdrive/modeld/models/.big_model_build_stamp"
      fi
    fi
  else
    echo "Build artifacts cached (fast-boot)."
  fi
  finish_build_marker
  # Never start driving services if a rebuild left the Params registry stale.
  if [ "$_FB_BUILD_VALID" != "1" ]; then
    if ! run_startup_command python3 "$DIR/openpilot/system/manager/params_check.py"; then
      echo "Native Params still do not match this checkout; not starting manager."
      show_startup_failure "Native Params do not match this checkout"
    fi
    _FB_BUILD_KEY="$(_ioniq5n_fastboot_build_key)"
    if [ -n "$_FB_BUILD_KEY" ] && [ -d "$SCONS_CACHE" ]; then
      printf '%s\\n' "$_FB_BUILD_KEY" > "$_FB_BUILD_STAMP.tmp" && mv -f "$_FB_BUILD_STAMP.tmp" "$_FB_BUILD_STAMP"
    fi
  fi"""


def patch_car_capnp(text: str) -> tuple[str, str]:
    present = [name for name, _, _ in CAPNP_FIELDS if re.search(rf"\b{name} @\d+", text)]
    if len(present) == len(CAPNP_FIELDS):
        return text, "already"
    if present:
        raise RuntimeError(f"car.capnp has only some of the patch fields: {present}")
    m = re.search(r"^struct CarState\b.*?(?=^\})", text, re.M | re.S)
    if not m:
        raise RuntimeError("struct CarState not found in car.capnp")
    # Upstream keeps adding CarState fields, so follow its last one instead of assuming a number.
    # Fields must stay contiguous: capnp rejects gaps and duplicates when the schema is compiled.
    fields = [(int(f.group(1)), f) for f in re.finditer(r"^  \w+ @(\d+) ?:[^\n]*$", m.group(0), re.M)]
    last, tail = max(fields, key=lambda f: f[0])
    if last != max(int(x) for x in re.findall(r"@(\d+)\b", m.group(0))):
        raise RuntimeError("highest car.capnp CarState ordinal is not a top-level field")
    lines = [f"  {name} @{last + 1 + i} :{typ}; # {note}" for i, (name, typ, note) in enumerate(CAPNP_FIELDS)]
    pos = m.start() + tail.end()
    return text[:pos] + "\n" + "\n".join(lines) + text[pos:], "applied"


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

    # Ensure SteerRatioHighSpeedRate lives ONLY in PATCH_EXP (not duplicated in stock STEER_FEEL)
    def _prune_hs_sr(nodes):
        nonlocal changed
        for node in nodes:
            if node.get("id") == "STEER_FEEL" and isinstance(node.get("params"), list):
                if "SteerRatioHighSpeedRate" in node["params"]:
                    node["params"] = [k for k in node["params"] if k != "SteerRatioHighSpeedRate"]
                    changed = True
            if isinstance(node.get("groups"), list):
                _prune_hs_sr(node["groups"])
    _prune_hs_sr(menu)

    params = data.setdefault("params", [])
    patch_names = {item["name"] for item in PATCH_SETTING_PARAMS}
    seen_patch: set[str] = set()
    deduped_params = []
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
        deduped_params.append(p)
    if len(deduped_params) != len(params):
        params[:] = deduped_params

    by_name = {p.get("name"): idx for idx, p in enumerate(params) if p.get("name")}
    renderer = params[by_name["CarrotUiRenderer"]] if "CarrotUiRenderer" in by_name else {}  # see patch_params_keys
    if renderer.get("default") == 1:
        renderer["default"] = 0
        for field, old, new in (("title", "(1)", "(0)"), ("etitle", "(1)", "(0)"), ("ctitle", "(1)", "(0)"),
                                ("descr", "(복구용)", "(기본)"), ("descr", "모던(기본)", "모던(패치 표시값 없음)"),
                                ("edescr", "(recovery)", "(default)"), ("edescr", "Modern (default)", "Modern (without the values of the patch)"),
                                ("cdescr", "（恢复用）", "（默认）"), ("cdescr", "现代（默认）", "现代（不显示补丁数值）")):
            renderer[field] = renderer.get(field, "").replace(old, new)
        changed = True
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
        raise RuntimeError(f"Duplicate param names in carrot_settings.json: {dups}")

    if not changed:
        return text, "already"
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n", "applied"


def patch_params_keys(text: str) -> tuple[str, str]:
    obsolete = ('"PatchCanCityTurnEnable"', '"PatchCanTurnMinAngle"', '"PatchCanDestStopEnable"', '"PatchCanNooForkMaxSpeed"', '"PatchCanSmoothSteerCurve"')
    lines = text.splitlines(keepends=True)
    kept = [ln for ln in lines if not any(k in ln for k in obsolete)]
    if '"PatchCanPull"' not in text:  # the key list of an older patch: replace it as a whole
        kept = [ln for ln in kept if ln.rstrip("\n") not in PARAMS_KEYS_ADD.split("\n")]
    pruned = len(kept) != len(lines)
    cur = "".join(kept)
    out, st = insert_after(cur, PARAMS_KEYS_ANCHOR, PARAMS_KEYS_ADD, '"PatchCanPull"')
    if pruned and st == "already":
        st = "applied"
    # The Modern road screen does not show the patch: "reset settings" must not switch it on.
    renderer = '{"CarrotUiRenderer", {PERSISTENT, INT, "1"}}'
    if renderer in out:
        out, st = out.replace(renderer, renderer.replace('"1"', '"0"')), "applied"
    return out, st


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
        elif path.suffix == ".sh" and os.name != "nt" and shutil.which("bash"):
            subprocess.run(["bash", "-n", str(path)], check=True)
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
                ("dispatcher:patch_git_pull", lambda t: replace_once(t, DISPATCHER_AFTER_GITPULL_ANCHOR, DISPATCHER_AFTER_GITPULL_NEW, "[IONIQ5N_V86_PATCH_RESULT]")),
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

    keys_h = repo / "openpilot/common/params_keys.h"
    if ui_only and keys_h.exists() and PARAMS_KEYS_ANCHOR in keys_h.read_text(encoding="utf-8"):
        # The manager deletes every setting whose key is not registered. Keep the keys, so the values survive until the patch fits again.
        plan.append((keys_h, [("params_keys:keep_settings", patch_params_keys)]))

    if not ui_only:
        gen_dbc = repo / "opendbc_repo/opendbc/dbc/generator/hyundai/hyundai_canfd.dbc"
        if gen_dbc.exists():
            plan.append((gen_dbc, [("dbc_gen:0x4DC", patch_dbc_by_id)]))
        plan.extend([
            (
                repo / "opendbc_repo/opendbc/dbc/hyundai_canfd_generated.dbc",
                [("dbc_out:0x4DC", patch_dbc_by_id)],
            ),
            (
                repo / "opendbc_repo/opendbc/car/car.capnp",
                [("capnp:vehicleNaviTurn+V80", patch_car_capnp)],
            ),
            (
                repo / "openpilot/common/params_keys.h",
                [("params_keys:PatchCan*(33)+HS_SR", patch_params_keys)],
            ),
            (
                repo / "openpilot/selfdrive/carrot_settings.json",
                [("settings_json:PATCH_EXP(31 shown)", patch_carrot_settings_json)],
            ),
            (
                repo / "opendbc_repo/opendbc/car/hyundai/carstate.py",
                [
                    ("carstate:import_os", lambda t: insert_after(t, CARSTATE_OS_ANCHOR, CARSTATE_OS_ADD, "[IONIQ5N_IMPORT_OS]")),
                    ("carstate:rear_gap_imp", lambda t: replace_once(t, CARSTATE_REAR_IMPORT_OLD, CARSTATE_REAR_IMPORT_NEW, "[IONIQ5N_REAR_GAP]")),
                    ("carstate:consts", lambda t: insert_after(t, CARSTATE_CONST_ANCHOR, CARSTATE_CONST_ADD, "VEHICLE_NAVI_STUB_MPP_BRANCH_TYPE")),
                    ("carstate:init", lambda t: insert_after(t, CARSTATE_INIT_ANCHOR, CARSTATE_INIT_ADD, "self.navi_ramp_4dc")),
                    ("carstate:clear", lambda t: insert_after(t, CARSTATE_CLEAR_ANCHOR, CARSTATE_CLEAR_ADD, "[IONIQ5N_CLEAR_TURNS]")),
                    ("carstate:4b9_route_age", lambda t: replace_once(t, CARSTATE_4B9_TIMEOUT_OLD, CARSTATE_4B9_TIMEOUT_NEW, "[IONIQ5N_SPARSE_4B9_ROUTE]")),
                    ("carstate:helpers", lambda t: insert_before(t, CARSTATE_HELPER_ANCHOR, CARSTATE_HELPER_METHODS, "def _consume_ioniq5n_navi_extensions")),
                    ("carstate:parsers_opt", lambda t: insert_after(t, CARSTATE_PARSER_ANCHOR, CARSTATE_PARSER_ADD, "[IONIQ5N_OPT_PARSER]")),
                    ("carstate:read_vl", lambda t: insert_after(t, CARSTATE_READ_ANCHOR, CARSTATE_READ_ADD, "[IONIQ5N_READ_4DC]")),
                    ("carstate:call", lambda t: insert_before(t, CARSTATE_CALL_ANCHOR, CARSTATE_CALL_ADD, "[IONIQ5N_V70_EXT_CONSUME]")),
                    ("carstate:turn_out", lambda t: replace_once(t, CARSTATE_TURN_OUT_OLD, CARSTATE_TURN_OUT_NEW, "[IONIQ5N_V74_NOO_OUTPUT]")),
                    ("carstate:curve_gate", lambda t: replace_once(t, CARSTATE_CURVE_GATE_OLD, CARSTATE_CURVE_GATE_NEW, "[IONIQ5N_CURVE_GATE]")),
                    ("carstate:emit_promo", lambda t: replace_once(t, CARSTATE_EMIT_PROMO_OLD, CARSTATE_EMIT_PROMO_NEW, "[IONIQ5N_V61_EMIT_PROMO]")),
                    ("carstate:ramp_arm", lambda t: replace_once(t, CARSTATE_RAMP_ARM_OLD, CARSTATE_RAMP_ARM_NEW, "[IONIQ5N_V792_RAMP_ARM]")),
                    ("carstate:lc5_sharp_only", lambda t: replace_once(t, CARSTATE_LC5_SHARP_OLD, CARSTATE_LC5_SHARP_NEW, "[IONIQ5N_V61_LC5_SHARP]")),
                    ("carstate:rear_15m_lr", lambda t: replace_once(t, CARSTATE_TBT_REAR_OLD, CARSTATE_TBT_REAR_NEW, "[IONIQ5N_V4_REAR_15M]")),
                ],
            ),
            (
                repo / "opendbc_repo/opendbc/car/hyundai/hyundaicanfd.py",
                [
                    ("hyundaicanfd:import_os", lambda t: insert_after(t, HCANFD_OS_ANCHOR, HCANFD_OS_ADD, "[IONIQ5N_V42_HCANFD_OS]")),
                    ("hyundaicanfd:cluster_cars", lambda t: replace_once(t, HCANFD_CARS_OLD, HCANFD_CARS_NEW, "[IONIQ5N_V42_CLUSTER_CARS]")),
                    ("hyundaicanfd:radar_helper", lambda t: insert_after(t, HCANFD_RADAR_HELPER_ANCHOR, HCANFD_RADAR_HELPER_ADD, "[IONIQ5N_V78_CLUSTER_RADAR_HELPER]")),
                    ("hyundaicanfd:cluster_param", lambda t: replace_once(t, HCANFD_PARAM_OLD, HCANFD_PARAM_NEW, "[IONIQ5N_V78_CLUSTER_PARAM]")),
                    ("hyundaicanfd:cluster_lanes", lambda t: replace_once(t, HCANFD_LANES_OLD, HCANFD_LANES_NEW, "[IONIQ5N_V42_CLUSTER_LANES]")),
                    ("hyundaicanfd:1ea_radar", lambda t: replace_once(t, HCANFD_1EA_RADAR_OLD, HCANFD_1EA_RADAR_NEW, "[IONIQ5N_V78_1EA_RADAR]")),
                    ("hyundaicanfd:162_radar", lambda t: replace_once(t, HCANFD_162_RADAR_OLD, HCANFD_162_RADAR_NEW, "[IONIQ5N_V78_162_RADAR]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/carrot/carrot_serv.py",
                [
                    ("carrot_serv:gas_floor_clean", lambda t: replace_once(t, CARROT_SERV_GAS_FLOOR_OLD, CARROT_SERV_GAS_FLOOR_NEW, "[IONIQ5N_V60_GAS_FLOOR_CLEAN]")),
                    ("carrot_serv:turn_floor_fn", lambda t: insert_before(t, CARROT_SERV_TURN_FLOOR_ANCHOR, CARROT_SERV_TURN_FLOOR_METHOD, "[IONIQ5N_V802_TURN_FLOOR]")),
                    ("carrot_serv:ramp_hw_cap", lambda t: replace_once(t, CARROT_SERV_RAMP_HW_CAP_OLD, CARROT_SERV_RAMP_HW_CAP_NEW, "[IONIQ5N_V802_RAMP_HW_CAP]")),
                    ("carrot_serv:hw_2km_fork", lambda t: replace_once(t, CARROT_SERV_FORK_DIST_OLD, CARROT_SERV_FORK_DIST_NEW, "[IONIQ5N_V63_EARLY_TURN_BLINK]")),
                    ("carrot_serv:pause_400m", lambda t: replace_once(t, CARROT_SERV_PAUSE_OLD, CARROT_SERV_PAUSE_NEW, "[IONIQ5N_V4_PAUSE_400M]")),
                    ("carrot_serv:can_atc_bridge", lambda t: insert_before(t, CARROT_SERV_ANCHOR, CARROT_SERV_BRIDGE, "IONIQ5N_CAN_ATC_NOO_PATCH")),
                    ("carrot_serv:no_seg_limit", lambda t: replace_once(t, CARROT_SERV_SEG_LIMIT_OLD, CARROT_SERV_SEG_LIMIT_NEW, "[IONIQ5N_V81_NO_SEG_LIMIT]")),
                    ("carrot_serv:curve_unwind", lambda t: replace_once(t, CARROT_SERV_SPEED_SOURCES_OLD, CARROT_SERV_SPEED_SOURCES_NEW, "[IONIQ5N_V60_CURVE_AND_UNWIND]")),
                    ("carrot_serv:next_curve", lambda t: replace_once(t, CARROT_SERV_NEXT_CURVE_OLD, CARROT_SERV_NEXT_CURVE_NEW, "[IONIQ5N_V81_NEXT_CURVE]")),
                    ("carrot_serv:camera_even", lambda t: insert_before(t, CARROT_SERV_CAMERA_EVEN_ANCHOR, CARROT_SERV_CAMERA_EVEN_METHOD, "[IONIQ5N_V82_CAMERA_EVEN]")),
                    ("carrot_serv:camera_call", lambda t: replace_once(t, CARROT_SERV_CAMERA_CALL_OLD, CARROT_SERV_CAMERA_CALL_NEW, "[IONIQ5N_V82_CAMERA_CALL]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/carrot/carrot_functions.py",
                [("carrot_functions:red_stop", lambda t: replace_once(t, CARROT_FN_RED_STOP_OLD, CARROT_FN_RED_STOP_NEW, "[IONIQ5N_V82_RED_STOP]"))],
            ),
            (
                repo / "openpilot/selfdrive/carrot/carrot_man.py",
                [
                    ("carrot_man:vturn_floor", lambda t: replace_once(t, CM_VTURN_OLD, CM_VTURN_NEW, "[IONIQ5N_V50_CM_VTURN]")),
                ],
            ),
            (
                repo / "openpilot/common/tbt_signal.py",
                [("tbt_signal:lr_support", lambda t: replace_whole(t, TBT_SIGNAL_FULL, "[IONIQ5N_V60_TBT_SIGNAL]"))],
            ),
            (
                repo / "openpilot/common/indicator_display.py",
                [
                    ("ind_disp:origin_tbt", lambda t: replace_once(t, IND_ORIGINS_OLD, IND_ORIGINS_NEW, "[IONIQ5N_V50_IND_ORIGIN]")),
                    ("ind_disp:lines_bsd_lr", lambda t: replace_once(t, IND_LINES_OLD, IND_LINES_NEW, "[IONIQ5N_V50_IND_LINES]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/desire_lib/atc_gap.py",
                [("atc_gap:speed_scaled_lr", lambda t: replace_whole(t, ATC_GAP_FULL, "[IONIQ5N_V60_ATC_GAP]"))],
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
                    ("desire:imp_tbt", lambda t: replace_once(t, DH_IMPORT_TBT_OLD, DH_IMPORT_TBT_NEW, "[IONIQ5N_V60_DH_IMPORT]")),
                    ("desire:imp_gap", lambda t: replace_once(t, DH_IMPORT_GAP_OLD, DH_IMPORT_GAP_NEW, "[IONIQ5N_V60_DH_GAP]")),
                    ("desire:init", lambda t: replace_once(t, DH_INIT_OLD, DH_INIT_NEW, "[IONIQ5N_V50_DH_INIT]")),
                    ("desire:params_tbt", lambda t: replace_once(t, DH_PARAMS_TBT_OLD, DH_PARAMS_TBT_NEW, "[IONIQ5N_V4_DH_TBT]")),
                    ("desire:params_100", lambda t: insert_after(t, DH_PARAMS_100_ANCHOR, DH_PARAMS_100_ADD, "[IONIQ5N_V791_DH_PARAMS]")),
                    ("desire:turn_hold_yaw", lambda t: replace_once(t, DH_TURN_HOLD_OLD, DH_TURN_HOLD_NEW, "[IONIQ5N_V802_TURN_HOLD_STURN]")),
                    ("desire:pre_signal_1.0s", lambda t: replace_once(t, DH_TBT_ADMIT_OLD, DH_TBT_ADMIT_NEW, "[IONIQ5N_V72_PRE_SIGNAL]")),
                    ("desire:left_auto_lc", lambda t: replace_once(t, DH_MANUAL_LEFT_OLD, DH_MANUAL_LEFT_NEW, "[IONIQ5N_V74_LEFT_AUTO]")),
                    ("desire:safe_gate_lr", lambda t: replace_once(t, DH_DASHED_CLEAR_OLD, DH_DASHED_CLEAR_NEW, "[IONIQ5N_V81_SAFE_GATE]")),
                    ("desire:pending_from_off", lambda t: replace_once(t, DH_PENDING_TURN_OLD, DH_PENDING_TURN_NEW, "[IONIQ5N_V81_PENDING_FROM_OFF]")),
                    ("desire:manual_turn_promo", lambda t: replace_once(t, DH_MANUAL_TURN_PROMO_OLD, DH_MANUAL_TURN_PROMO_NEW, "[IONIQ5N_V81_MANUAL_TURN_PROMO]")),
                    ("desire:signalled_repeat", lambda t: replace_once(t, DH_SIGNALLED_REPEAT_OLD, DH_SIGNALLED_REPEAT_NEW, "[IONIQ5N_V81_SIGNALLED_REPEAT]")),
                    ("desire:repeat_time", lambda t: replace_once(t, DH_REPEAT_TIME_OLD, DH_REPEAT_TIME_NEW, "[IONIQ5N_V81_REPEAT_TIME]")),
                    ("desire:seal_bypass", lambda t: replace_once(t, DH_SEAL_BYPASS_OLD, DH_SEAL_BYPASS_NEW, "[IONIQ5N_V81_NO_BYPASS]")),
                    ("desire:turn_pulse", lambda t: replace_once(t, DH_TURN_PULSE_OLD, DH_TURN_PULSE_NEW, "[IONIQ5N_V74_TURN_PULSE]")),
                ],
            ),
            (
                repo / "tools/jetlink/blink_tbt.py",
                [("blink_tbt:lr+overtake", lambda t: replace_whole(t, BLINK_TBT_FULL, "[IONIQ5N_V50_BLINK_TBT]"))],
            ),
            (
                repo / "tools/jetlink/blink_source.py",
                [
                    ("blink_src:imp", lambda t: replace_once(t, BS_IMPORT_OLD, BS_IMPORT_NEW, "[IONIQ5N_V4_BS_IMP]")),
                    ("blink_src:init", lambda t: replace_once(t, BS_INIT_OLD, BS_INIT_NEW, "[IONIQ5N_V4_BS_INIT]")),
                    ("blink_src:update", lambda t: replace_once(t, BS_UPDATE_OLD, BS_UPDATE_NEW, "[IONIQ5N_V60_BS_UPD]")),
                    ("blink_src:overtake_acc", lambda t: replace_once(t, BS_OVERTAKE_ACC_OLD, BS_OVERTAKE_ACC_NEW, "[IONIQ5N_V81_OVERTAKE_ACC]")),
                    ("blink_src:lease_lr", lambda t: replace_once(t, BS_LEASE_OLD, BS_LEASE_NEW, "[IONIQ5N_V4_LEASE_LR]")),
                    ("blink_src:disp_lr", lambda t: replace_once(t, BS_DISPLAY_OLD, BS_DISPLAY_NEW, "[IONIQ5N_V50_BS_DISP]")),
                ],
            ),
            (
                repo / "tools/jetlink/blink_display.py",
                [
                    ("blink_disp:sig_lr", lambda t: replace_once(t, BD_SIG_OLD, BD_SIG_NEW, "[IONIQ5N_V50_BD_LR]")),
                    ("blink_disp:tbt_lr", lambda t: replace_once(t, BD_TBT_OLD, BD_TBT_NEW, "[IONIQ5N_V50_BD_TBT]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/lateral_planner.py",
                [
                    ("lateral_planner:center_class", lambda t: replace_once(t, LP_CENTER_CLASS_OLD, LP_CENTER_CLASS_NEW, "[IONIQ5N_V82_CENTER_HINT]")),
                    ("lateral_planner:center_init", lambda t: replace_once(t, LP_CENTER_INIT_OLD, LP_CENTER_INIT_NEW, "[IONIQ5N_V82_CENTER_INIT]")),
                    ("lateral_planner:center_call", lambda t: replace_once(t, LP_CENTER_CALL_OLD, LP_CENTER_CALL_NEW, "[IONIQ5N_V82_CENTER_CALL]")),
                    ("lateral_planner:curve_param", lambda t: replace_once(t, LP_CURVE_PARAM_OLD, LP_CURVE_PARAM_NEW, "[IONIQ5N_V83_CURVE_CENTER_PARAM]")),
                    ("lateral_planner:curve_radius", lambda t: replace_once(t, LP_CURVE_RADIUS_OLD, LP_CURVE_RADIUS_NEW, "[IONIQ5N_V83_CURVE_CENTER]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/steer_ratio.py",
                [("steer_ratio:high_speed_rate", lambda t: replace_whole(t, STEER_RATIO_FULL, "[IONIQ5N_V47_HS_SR]"))],
            ),
            (
                repo / "openpilot/selfdrive/controls/lib/latcontrol_torque.py",
                [
                    ("lattorque:tanh_init", lambda t: insert_after(t, LATTORQUE_INIT_ANCHOR, LATTORQUE_INIT_ADD, "[IONIQ5N_V77_TANH_INIT]")),
                    ("lattorque:tanh_param", lambda t: insert_after(t, LATTORQUE_PARAM_ANCHOR, LATTORQUE_PARAM_ADD, "[IONIQ5N_V781_TANH_PARAM]")),
                    ("lattorque:tanh_ff", lambda t: replace_once(t, LATTORQUE_FF_OLD, LATTORQUE_FF_NEW, "[IONIQ5N_V793_TANH_FF]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/controls/controlsd.py",
                [
                    ("controlsd:high_speed_sr", lambda t: replace_once(t, CONTROLSD_SR_OLD, CONTROLSD_SR_NEW, "[IONIQ5N_V47_CONTROLSD_SR]")),
                    ("controlsd:lat_inputs", lambda t: replace_once(t, CONTROLSD_LAT_INPUTS_OLD, CONTROLSD_LAT_INPUTS_NEW, "[IONIQ5N_V81_LAT_INPUTS]")),
                    ("controlsd:curv_hold", lambda t: replace_once(t, CONTROLSD_CURV_HOLD_OLD, CONTROLSD_CURV_HOLD_NEW, "[IONIQ5N_V81_CURV_HOLD]")),
                    ("controlsd:fade_class", lambda t: replace_once(t, CONTROLSD_FADE_CLASS_OLD, CONTROLSD_FADE_CLASS_NEW, "class ModeFade:  # [IONIQ5N_V86_MODE_FADE]")),
                    ("controlsd:fade_init", lambda t: replace_once(t, CONTROLSD_FADE_INIT_OLD, CONTROLSD_FADE_INIT_NEW, "[IONIQ5N_V86_MODE_FADE_INIT]")),
                    ("controlsd:fade_param", lambda t: replace_once(t, CONTROLSD_FADE_READ_OLD, CONTROLSD_FADE_READ_NEW, "[IONIQ5N_V86_MODE_FADE_PARAM]")),
                    ("controlsd:fade_use", lambda t: replace_once(t, CONTROLSD_FADE_USE_OLD, CONTROLSD_FADE_USE_NEW, "[IONIQ5N_V86_MODE_FADE_USE]")),
                    ("controlsd:fade_limit", lambda t: replace_once(t, CONTROLSD_FADE_LIMIT_OLD, CONTROLSD_FADE_LIMIT_NEW, "[IONIQ5N_V86_MODE_FADE_LIMIT]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/modeld/cheddar_model.py",
                [
                    ("cheddar:import", lambda t: insert_after(t, CHEDDAR_IMPORT_ANCHOR, CHEDDAR_IMPORT_ADD, "[IONIQ5N_V82_KMODEL_IMPORT]")),
                    ("cheddar:state", lambda t: replace_once(t, CHEDDAR_INIT_OLD, CHEDDAR_INIT_NEW, "[IONIQ5N_V82_KMODEL_STATE]")),
                    ("cheddar:kmodel_fallback", lambda t: replace_once(t, CHEDDAR_RUN_OLD, CHEDDAR_RUN_NEW, "[IONIQ5N_V82_KMODEL_FALLBACK]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/ui/mici/onroad/model_renderer.py",
                [
                    ("mici_model:lane_path_cols", lambda t: insert_after(t, MMODEL_LANE_PATH_COLORS_ANCHOR, MMODEL_LANE_PATH_COLORS_ADD, "[IONIQ5N_V44_LANE_PATH_COLORS]")),
                    ("mici_model:render_key", lambda t: replace_once(t, MMODEL_RENDER_KEY_OLD, MMODEL_RENDER_KEY_NEW, "[IONIQ5N_V451_MODEL_KEY]")),
                    ("mici_model:lane_colors", lambda t: replace_once(t, MMODEL_LANE_COLOR_OLD, MMODEL_LANE_COLOR_NEW, "[IONIQ5N_V42_LANE_COLOR]")),
                    ("mici_model:draw_path_ll", lambda t: replace_once(t, MMODEL_DRAW_PATH_OLD, MMODEL_DRAW_PATH_NEW, "[IONIQ5N_V451_LANE_PATH]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/ui/mici/onroad/hud_renderer.py",
                [
                    ("mici_hud:import_os", lambda t: insert_after(t, MHUD_OS_ANCHOR, MHUD_OS_ADD, "[IONIQ5N_V42_MHUD_OS]")),
                    ("mici_hud:init", lambda t: insert_after(t, MHUD_INIT_ANCHOR, MHUD_INIT_ADD, "[IONIQ5N_V42_CLEAN_HUD_INIT]")),
                    ("mici_hud:update_state", lambda t: replace_once(t, MHUD_UPDATE_OLD, MHUD_UPDATE_NEW, "[IONIQ5N_V42_HUD_UPDATE]")),
                    ("mici_hud:render_key", lambda t: replace_once(t, MHUD_RENDER_KEY_OLD, MHUD_RENDER_KEY_NEW, "[IONIQ5N_V42_HUD_KEY]")),
                    ("mici_hud:anim_target", lambda t: replace_once(t, MHUD_ANIM_OLD, MHUD_ANIM_NEW, "[IONIQ5N_V42_CLEAN_ANIM]")),
                    ("mici_hud:wheel_reserve", lambda t: replace_once(t, MHUD_WHEEL_RESERVE_OLD, MHUD_WHEEL_RESERVE_NEW, "[IONIQ5N_V42_WHEEL_RESERVE]")),
                    ("mici_hud:side_info_clean", lambda t: replace_once(t, MHUD_SIDE_INFO_OLD, MHUD_SIDE_INFO_NEW, "[IONIQ5N_V42_CLEAN_WHEEL_SIDE]")),
                    ("mici_hud:set_speed_clean", lambda t: replace_once(t, MHUD_SET_SPEED_OLD, MHUD_SET_SPEED_NEW, "[IONIQ5N_V81_CLEAN_SET_SPEED]")),
                    ("mici_hud:ind_rect_clean", lambda t: replace_once(t, MHUD_IND_RECT_OLD, MHUD_IND_RECT_NEW, "[IONIQ5N_V50_MICI_IND_RECT]")),
                    ("mici_hud:values_import", lambda t: insert_after(t, MHUD_VALUES_IMPORT_ANCHOR, MHUD_VALUES_IMPORT_ADD, "[IONIQ5N_V84_VALUES_IMPORT]")),
                    ("mici_hud:values_init", lambda t: insert_after(t, MHUD_VALUES_INIT_ANCHOR, MHUD_VALUES_INIT_ADD, "[IONIQ5N_V84_VALUES_INIT]")),
                    ("mici_hud:whole_display", lambda t: replace_once(t, MHUD_WHOLE_OLD, MHUD_WHOLE_NEW, "[IONIQ5N_V84_WHOLE_DISPLAY]")),
                    ("mici_hud:values_draw", lambda t: replace_once(t, MHUD_VALUES_DRAW_OLD, MHUD_VALUES_DRAW_NEW, "[IONIQ5N_V84_VALUES_DRAW]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/ui/mici/onroad/augmented_road_view.py",
                [
                    ("mici_road:rect", lambda t: replace_once(t, MROAD_RECT_OLD, MROAD_RECT_NEW, "(0 if full else SIDE_PANEL_WIDTH)")),
                    ("mici_road:full", lambda t: replace_once(t, MROAD_FULL_OLD, MROAD_FULL_NEW, "[IONIQ5N_V84_FULL_WIDTH]")),
                    ("mici_road:fade", lambda t: replace_once(t, MROAD_FADE_OLD, MROAD_FADE_NEW, "[IONIQ5N_V84_FULL_FADE]")),
                    ("mici_road:hud", lambda t: replace_once(t, MROAD_HUD_OLD, MROAD_HUD_NEW, "[IONIQ5N_V84_FULL_HUD]")),
                    ("mici_road:behind", lambda t: replace_once(t, MROAD_BEHIND_OLD, MROAD_BEHIND_NEW, "[IONIQ5N_V84_FULL_BEHIND]")),
                    ("mici_road:face", lambda t: replace_once(t, MROAD_FACE_OLD, MROAD_FACE_NEW, "[IONIQ5N_V84_FULL_FACE]")),
                    ("mici_road:ball", lambda t: replace_once(t, MROAD_BALL_OLD, MROAD_BALL_NEW, "[IONIQ5N_V84_FULL_BALL]")),
                ],
            ),
            (
                repo / "openpilot/selfdrive/ui/mici/onroad/confidence_ball.py",
                [
                    ("mici_ball:round", lambda t: replace_once(t, MBALL_OLD, MBALL_NEW, "[IONIQ5N_V84_ROUND_BALL]")),
                ],
            ),
            (
                repo / "launch_chffrplus.sh",
                [
                    ("launch:fastboot_pydeps_chk", lambda t: replace_once(t, LAUNCH_PYDEPS_START_OLD, LAUNCH_PYDEPS_START_NEW, "[IONIQ5N_V76_FASTBOOT_PYDEPS]")),
                    ("launch:fastboot_pydeps_wrt", lambda t: replace_once(t, LAUNCH_PYDEPS_END_OLD, LAUNCH_PYDEPS_END_NEW, "[IONIQ5N_V76_FASTBOOT_PYDEPS_WRITE]")),
                    ("launch:fastboot_native_chk", lambda t: replace_once(t, LAUNCH_NATIVE_OLD, LAUNCH_NATIVE_NEW, "[IONIQ5N_V76_FASTBOOT_NATIVE]")),
                    ("launch:fastboot_build_skip", lambda t: replace_once(t, LAUNCH_BUILD_OLD, LAUNCH_BUILD_NEW, "[IONIQ5N_V76_FASTBOOT_BUILD]")),
                    ("launch:patch_worker", lambda t: replace_once(t, LAUNCH_WORKER_OLD, LAUNCH_WORKER_NEW, "[IONIQ5N_V86_WORKER]")
                     if LAUNCH_WORKER_OLD in t or "[IONIQ5N_V86_WORKER]" in t else (t, "skipped")),  # the driving code does not depend on it
                ],
            ),
        ])

    for fpath, _ in plan:
        if not fpath.exists():
            print(f"ERROR: Missing target file: {fpath}")
            return 2

    if not ui_only:
        # Blocks of another patch version are not replaced by the new ones and would keep running next to them.
        known = set(re.findall(r"\[IONIQ5N_\w+\]", Path(__file__).read_text(encoding="utf-8")))
        for fpath, _ in plan:
            foreign = set(re.findall(r"\[IONIQ5N_\w+\]", fpath.read_text(encoding="utf-8"))) - known
            if foreign:
                print(f"ERROR: {fpath} contains another patch version {sorted(foreign)}. Run --revert first.")
                return 1

    backups = {}
    any_applied = False
    try:
        for fpath, ops in plan:
            backups[fpath] = fpath.read_text(encoding="utf-8")
            sts = patch_file(fpath, ops, check_only=check_only)
            for name, st in sts:
                if st == "applied":
                    any_applied = True
                print(f"  [{'CHECK' if check_only else 'APPLY'}] {name:30s} -> {st}")
        js_path = repo / PATCH_PULL_REL
        if not check_only:
            js_path.parent.mkdir(parents=True, exist_ok=True)
            js_path.write_text(PATCH_PULL_JS, encoding="utf-8", newline="\n")
            if not ui_only:
                display_path = repo / PATCH_DISPLAY_REL
                display_path.write_text(PATCH_DISPLAY_PY, encoding="utf-8", newline="\n")
                py_compile.compile(str(display_path), doraise=True)
                worker_path = repo / PATCH_WORKER_REL
                worker_path.parent.mkdir(exist_ok=True)  # deploy.sh tries the patch on a tree with the patched files only
                if worker_path.exists():
                    worker_path.unlink()  # a running copy keeps its own file
                worker_path.write_text(PATCH_WORKER_SH, encoding="utf-8", newline="\n")
                prebuilt = repo / "prebuilt"
                if prebuilt.exists():
                    prebuilt.unlink()
                    print("  [APPLY] removed prebuilt marker (triggers C++ scons rebuild on next boot)")
                if any_applied and repo.resolve() == Path("/data/openpilot").resolve():
                    for fb_st in (Path("/data/scons_cache/.ioniq5n_fastboot_build_stamp"), Path("/tmp/scons_cache/.ioniq5n_fastboot_build_stamp")):
                        if fb_st.exists():
                            fb_st.unlink()
                            print(f"  [APPLY] cleared fast-boot stamp: {fb_st}")
        print(f"  [{'CHECK' if check_only else 'APPLY'}] {'web:js/patch_pull.js':30s} -> {'ok' if check_only else 'written'}")
        if not ui_only:
            print(f"  [{'CHECK' if check_only else 'APPLY'}] {'mici/patch_display.py':30s} -> {'ok' if check_only else 'written'}")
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
        existing = [rel for rel in (*PATCHED_REL_FILES, *REVERT_EXTRA_REL_FILES) if (repo / rel).exists()]
        if existing:
            subprocess.run(["git", "checkout", "--", *existing], cwd=str(repo), check=True)
        for rel in (PATCH_PULL_REL, PATCH_DISPLAY_REL, PATCH_WORKER_REL):
            if (repo / rel).exists():
                (repo / rel).unlink()
        if repo.resolve() == Path("/data/openpilot").resolve():
            for fb_st in (Path("/data/scons_cache/.ioniq5n_fastboot_build_stamp"), Path("/tmp/scons_cache/.ioniq5n_fastboot_build_stamp")):
                if fb_st.exists():
                    fb_st.unlink()
        print(f"Reverted {len(existing)} patched files cleanly.")
        return 0
    return apply_all(repo, ui_only=args.ui_only, check_only=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
