import re
import time
from typing import Optional

from module.base.button import ClickButton
from module.base.timer import Timer
from module.logger import logger
from tasks.base.ocr_helper import ocr_detect_in_roi, ocr_find_text
from tasks.base.page import (
    page_battle_room,
    page_mode_selection,
    page_race_room,
    page_track_select,
)
from tasks.base.ui import UI
from tasks.race.assets.assets_race import (
    HUD_BTN_NITRO,
    HUD_BTN_RESET,
    HUD_BTN_RIGHT,
    HUD_DRIFT_CHECK,
    LOCK_ROOM_CHECKED,
    LOCK_ROOM_UNCHECKED,
    MODE_PERSONAL_SPEED,
    ROOM_START,
    ROOM_TRACK_RANDOM,
    ROOM_TRACK_SLOT,
    SETTLEMENT_RETURN,
    TRACK_CONFIRM,
    TRACK_TAB_ALL_ACTIVE,
    TRACK_TAB_ALL_INACTIVE,
)


# Fixed HUD helper areas on 1280x720
HUD_BTN_LEFT = ClickButton(area=(64, 506, 156, 612), name='HUD_BTN_LEFT')
HUD_BTN_MINI_BOOST = ClickButton(area=(935, 435, 1000, 500), name='HUD_BTN_MINI_BOOST')
HUD_BTN_SETTINGS = ClickButton(area=(1222, 22, 1264, 64), name='HUD_BTN_SETTINGS')
# Minimap progress percentage bar ROI (e.g. "52%" below minimap on right side)
MINIMAP_PROGRESS_ROI = (1040, 270, 1265, 325)
_RE_PERCENT = re.compile(r'(\d{1,3})\s*%')


class Race(UI):
    """
    Personal Speed Race (个人竞速) daily task:
    Main -> 对战房间 -> 创建房间 (模式选择) -> 锁定房间 -> 个人竞速
    -> 选择赛道 (老街管道 / 全部随机) -> 循环跑图 -> 结算返回 -> 返回主界面.
    """

    def _enter_personal_speed_room(self, skip_first_screenshot: bool = True):
        logger.hr('Enter personal speed room', level=2)
        current = self.ui_get_current_page(skip_first_screenshot=skip_first_screenshot)
        if current == page_race_room:
            logger.info('Already inside personal speed room')
            return
        if current == page_track_select:
            self.ui_goto(page_race_room, skip_first_screenshot=True)
            return

        if current != page_mode_selection:
            self.ui_goto(page_mode_selection, skip_first_screenshot=True)

        lock_desired = bool(self.config.Race_LockRoom)
        self.interval_clear([LOCK_ROOM_UNCHECKED, LOCK_ROOM_CHECKED, MODE_PERSONAL_SPEED])

        while True:
            self.device.screenshot()

            if self.ui_page_appear(page_race_room):
                logger.info('Entered personal speed room')
                self.ui_current = page_race_room
                break

            if self.handle_generic_popup():
                continue

            if not self.ui_page_appear(page_mode_selection) and self.ui_page_appear(page_battle_room):
                self.ui_goto(page_mode_selection, skip_first_screenshot=True)
                continue

            # State-aware Lock Room checkbox (锁定房间)
            if lock_desired:
                if self.appear(LOCK_ROOM_UNCHECKED, similarity=0.80):
                    if not self.appear(LOCK_ROOM_CHECKED, similarity=0.82):
                        if self.interval_is_reached(LOCK_ROOM_UNCHECKED, interval=2):
                            logger.info('Lock room: unchecked -> clicking to lock')
                            self.device.click(LOCK_ROOM_UNCHECKED)
                            self.interval_reset(LOCK_ROOM_UNCHECKED, interval=2)
                            continue
            else:
                if self.appear(LOCK_ROOM_CHECKED, similarity=0.82):
                    if self.interval_is_reached(LOCK_ROOM_CHECKED, interval=2):
                        logger.info('Lock room: checked -> clicking to unlock')
                        self.device.click(LOCK_ROOM_CHECKED)
                        self.interval_reset(LOCK_ROOM_CHECKED, interval=2)
                        continue

            if self.appear_then_click(MODE_PERSONAL_SPEED, similarity=0.78, interval=2.5):
                logger.info('Select mode: 个人竞速')
                continue

    def _select_track(self, skip_first_screenshot: bool = True):
        """
        Configure room track based on `Race_TrackMode`:
        - `short_track`: open track picker -> click left '全部' tab (defaults to 1-star flat
          short track 老街管道) -> click '选择赛道'.
        - `random`: keep the room's default '全部随机' track.
        """
        if self.config.Race_TrackMode != 'short_track':
            logger.info(f'TrackMode={self.config.Race_TrackMode}, keeping room default track (全部随机)')
            return

        logger.hr('Select short track (老街管道)', level=2)
        self.interval_clear([ROOM_TRACK_SLOT, TRACK_TAB_ALL_INACTIVE, TRACK_CONFIRM])
        all_tab_selected = False

        while True:
            if skip_first_screenshot:
                skip_first_screenshot = False
            else:
                self.device.screenshot()

            if all_tab_selected and self.ui_page_appear(page_race_room):
                logger.info('Track selection confirmed, back in room')
                break

            if self.handle_claim_success(interval=2):
                continue

            if self.ui_page_appear(page_track_select):
                if self.match_template_color(TRACK_TAB_ALL_ACTIVE, similarity=0.80, threshold=30):
                    all_tab_selected = True
                    if self.appear_then_click(TRACK_CONFIRM, similarity=0.80, interval=2.5):
                        logger.info('Track picker: confirm 选择赛道')
                        continue
                else:
                    if self.appear_then_click(TRACK_TAB_ALL_INACTIVE, similarity=0.75, interval=2):
                        logger.info('Track picker: click left tab 全部')
                        continue
                    # Strict left-sidebar OCR fallback (never misclicks top filter dropdown)
                    if self.interval_is_reached(TRACK_TAB_ALL_INACTIVE, interval=2):
                        hit = ocr_find_text(
                            self.device.image,
                            targets=('全部',),
                            roi=(0, 200, 120, 290),
                            exact=True,
                            min_score=0.75,
                        )
                        if hit is not None:
                            logger.info(f'Track picker: click 全部 via OCR @ {hit.box}')
                            self.device.click(hit.to_button('TRACK_TAB_ALL_OCR'))
                            self.interval_reset(TRACK_TAB_ALL_INACTIVE, interval=2)
                            continue
                continue

            if self.ui_page_appear(page_race_room):
                if not self.appear(ROOM_TRACK_RANDOM, similarity=0.75):
                    hit_track = ocr_find_text(
                        self.device.image,
                        targets=('老街管道',),
                        roi=(20, 285, 220, 345),
                        min_score=0.70,
                    )
                    if hit_track is not None:
                        logger.info('Track 老街管道 already selected in room')
                        break
                if self.interval_is_reached(ROOM_TRACK_SLOT, interval=2.5):
                    logger.info('Room: click track slot to open track picker')
                    self.device.click(ROOM_TRACK_SLOT)
                    self.interval_reset(ROOM_TRACK_SLOT, interval=2.5)
                    continue

            if self.handle_popup_x(interval=2.5):
                continue

    def _is_settlement_return(self) -> bool:
        if self.match_template_color(SETTLEMENT_RETURN, similarity=0.80, threshold=30):
            return True
        hit = ocr_find_text(
            self.device.image,
            targets=('返回',),
            roi=(1030, 620, 1265, 705),
            exact=True,
            min_score=0.80,
        )
        return hit is not None

    def _read_race_progress_pct(self) -> Optional[int]:
        """
        Read minimap progress percentage (0..100) from the right-side minimap strip.
        Returns None if not readable on the current frame.
        """
        matches = ocr_detect_in_roi(self.device.image, roi=MINIMAP_PROGRESS_ROI, min_score=0.70)
        for m in matches:
            found = _RE_PERCENT.search(m.text)
            if found:
                val = int(found.group(1))
                if 0 <= val <= 100:
                    return val
        return None

    def _exit_stuck_race(self) -> bool:
        """
        Cleanly exit an unrecoverably stuck match via the in-race settings gear -> 退出比赛,
        returning to `page_race_room` without triggering a full game restart.
        """
        logger.warning('Attempting clean exit from stuck race via settings gear')
        timeout = Timer(25).start()
        self.interval_clear([HUD_BTN_SETTINGS, SETTLEMENT_RETURN, 'EXIT_RACE_BTN', 'EXIT_RACE_CONFIRM'])

        while not timeout.reached():
            self.device.screenshot()
            self.device.click_record_clear()
            self.device.stuck_record_clear()

            if self.ui_page_appear(page_race_room):
                logger.info('Exited stuck race and returned to room')
                return True

            if self._is_settlement_return():
                if self.interval_is_reached(SETTLEMENT_RETURN, interval=3):
                    self.device.click(SETTLEMENT_RETURN)
                    self.interval_reset(SETTLEMENT_RETURN, interval=3)
                continue

            # Confirm dialog ("确定" / "确认") after tapping 退出比赛
            if self.interval_is_reached('EXIT_RACE_CONFIRM', interval=2):
                confirm = ocr_find_text(
                    self.device.image,
                    targets=('确定', '确认'),
                    roi=(420, 380, 1020, 620),
                    exact=True,
                    min_score=0.80,
                    log=True,
                )
                if confirm is not None:
                    self.device.click(confirm.to_button('EXIT_RACE_CONFIRM'))
                    self.interval_reset('EXIT_RACE_CONFIRM', interval=2)
                    continue

            # Settings menu ("退出比赛" / "退出房间" / "退出")
            if self.interval_is_reached('EXIT_RACE_BTN', interval=2):
                exit_btn = ocr_find_text(
                    self.device.image,
                    targets=('退出比赛', '放弃比赛', '退出本局', '退出'),
                    roi=(180, 420, 1100, 690),
                    min_score=0.75,
                    log=True,
                )
                if exit_btn is not None:
                    self.device.click(exit_btn.to_button('EXIT_RACE_BTN'))
                    self.interval_reset('EXIT_RACE_BTN', interval=2)
                    continue

            # Still on track: tap top-right gear to open in-race settings menu
            if self.appear(HUD_DRIFT_CHECK, similarity=0.70):
                if self.interval_is_reached(HUD_BTN_SETTINGS, interval=3):
                    logger.info('Stuck race recovery: click top-right settings gear')
                    self.device.click(HUD_BTN_SETTINGS, control_check=False)
                    self.interval_reset(HUD_BTN_SETTINGS, interval=3)
                    continue

            if self.handle_generic_popup():
                continue

        logger.warning('Clean exit from stuck race timed out')
        return False

    def _run_one_race(self, race_index: int, total: int) -> bool:
        logger.hr(f'Race {race_index}/{total}', level=2)
        right_interval = max(1.0, float(self.config.Race_RightInterval))
        nitro_interval = max(1.0, float(self.config.Race_NitrogenInterval))
        reset_interval = max(5.0, float(self.config.Race_ResetInterval))
        max_duration = max(90.0, float(self.config.Race_MaxRaceDuration))

        # Phase 1: Click 开始 in room
        start_timeout = Timer(30).start()
        self.interval_clear([ROOM_START, SETTLEMENT_RETURN])
        while True:
            self.device.screenshot()

            if self.appear(HUD_DRIFT_CHECK, similarity=0.72):
                logger.info('Race HUD detected (in race)')
                break

            if not self.ui_page_appear(page_race_room):
                logger.info('Left room, loading into track')
                break

            if self.appear_then_click(ROOM_START, similarity=0.80, interval=3):
                logger.info('Room: click 开始')
                continue

            if self.handle_generic_popup():
                continue

            if start_timeout.reached():
                logger.warning('Start race timed out while still in room, retrying')
                return False

        # Phase 2: Driving loop until settlement '返回' appears
        # Start race_timer once on-track HUD actually appears (with a separate load timeout)
        load_timeout = Timer(60).start()
        race_timer = Timer(max_duration)
        right_timer = Timer(right_interval).start()
        nitro_timer = Timer(nitro_interval).start()
        reset_timer = Timer(reset_interval).start()
        progress_check_timer = Timer(5.0).start()
        popup_check_timer = Timer(4.0).start()
        in_race_seen = False
        race_timed_out = False

        # Per-race cached button coordinates (seeded on first successful recognition,
        # matching MAAQQSpeed's RacingTickReco design, with verified default fallbacks)
        cached_btns = {
            'reset': None,
            'right': None,
            'nitro': None,
        }

        # Stuck-car detection via minimap progress %
        last_pct: Optional[int] = None
        last_pct_change_ts = time.monotonic()
        same_pct_resets = 0
        STUCK_PROGRESS_SECONDS = 10.0

        self.device.screenshot_interval_set(self.config.Optimization_CombatScreenshotInterval)
        try:
            while True:
                self.device.screenshot()
                self.device.click_record_clear()
                self.device.stuck_record_clear()

                if self._is_settlement_return():
                    logger.info('Race finished: settlement screen detected')
                    break

                if in_race_seen and self.ui_page_appear(page_race_room):
                    logger.info('Race finished: already returned to room')
                    return True

                in_hud = self.appear(HUD_DRIFT_CHECK, similarity=0.72)
                if in_hud:
                    if not in_race_seen:
                        logger.info('On-track HUD active, starting auto controls')
                        in_race_seen = True
                        race_timer.start()
                        last_pct_change_ts = time.monotonic()

                    # Cache exact button positions on first recognition (handles slight HUD shifts)
                    if cached_btns['reset'] is None and self.appear(HUD_BTN_RESET, similarity=0.68):
                        cached_btns['reset'] = ClickButton(area=HUD_BTN_RESET.button, name='CACHED_HUD_RESET')
                        logger.info(f'Cached HUD reset button @ {cached_btns["reset"].area}')
                    if cached_btns['right'] is None and self.appear(HUD_BTN_RIGHT, similarity=0.68):
                        cached_btns['right'] = ClickButton(area=HUD_BTN_RIGHT.button, name='CACHED_HUD_RIGHT')
                        logger.info(f'Cached HUD right button @ {cached_btns["right"].area}')
                    if cached_btns['nitro'] is None and self.appear(HUD_BTN_NITRO, similarity=0.70):
                        cached_btns['nitro'] = ClickButton(area=HUD_BTN_NITRO.button, name='CACHED_HUD_NITRO')
                        logger.info(f'Cached HUD nitro button @ {cached_btns["nitro"].area}')

                    reset_btn = cached_btns['reset'] or HUD_BTN_RESET
                    right_btn = cached_btns['right'] or HUD_BTN_RIGHT
                    nitro_btn = cached_btns['nitro'] or HUD_BTN_NITRO

                    # Check race overtime only after HUD started
                    if race_timer.started() and race_timer.reached():
                        logger.warning(f'Race exceeded MaxRaceDuration={max_duration}s while still on track')
                        race_timed_out = True
                        break

                    # Active stuck-car detection via minimap progress % (every 5s)
                    if progress_check_timer.reached_and_reset():
                        pct = self._read_race_progress_pct()
                        now = time.monotonic()
                        if pct is not None:
                            if last_pct is None or pct != last_pct:
                                last_pct = pct
                                last_pct_change_ts = now
                                same_pct_resets = 0
                            elif now - last_pct_change_ts >= STUCK_PROGRESS_SECONDS:
                                same_pct_resets += 1
                                logger.warning(
                                    f'Car stuck at {pct}% for {now - last_pct_change_ts:.0f}s '
                                    f'(attempt #{same_pct_resets}), pressing RESET'
                                )
                                self.device.click(reset_btn, control_check=False)
                                # If wedged against a right-side obstacle (e.g. Old Street Pipe pillar),
                                # nudge left briefly after reset to steer back toward centerline
                                if same_pct_resets >= 2:
                                    self.device.sleep(0.4)
                                    self.device.click(HUD_BTN_LEFT, control_check=False)
                                reset_timer.reset()
                                last_pct_change_ts = now
                                continue

                    # Reactive nitro when N2O bottle lights up, plus periodic fallback
                    if self.appear(HUD_BTN_NITRO, similarity=0.72) and self.interval_is_reached(HUD_BTN_NITRO, interval=1.5):
                        self.device.click(nitro_btn, control_check=False)
                        self.interval_reset(HUD_BTN_NITRO, interval=1.5)
                        nitro_timer.reset()
                        continue
                    if nitro_timer.reached_and_reset():
                        self.device.click(nitro_btn, control_check=False)
                        self.device.click(HUD_BTN_MINI_BOOST, control_check=False)
                        continue
                    if right_timer.reached_and_reset():
                        self.device.click(right_btn, control_check=False)
                        continue
                    if reset_timer.reached_and_reset():
                        self.device.click(reset_btn, control_check=False)
                        continue
                else:
                    if not in_race_seen and load_timeout.reached():
                        logger.warning('Race loading timed out before HUD appeared')
                        return False
                    if race_timer.started() and race_timer.reached():
                        logger.warning(f'Race exceeded MaxRaceDuration={max_duration}s')
                        race_timed_out = True
                        break
                    if popup_check_timer.reached_and_reset():
                        if self.handle_text_popup(
                            keywords=('暂不使用', '以后再说', '取消'),
                            roi=(200, 150, 1080, 680),
                            interval=2,
                            timer_key='RACE_MID_POPUP',
                        ):
                            continue
        finally:
            self.device.screenshot_interval_set()

        # If timed out while still on track, cleanly exit the match instead of hanging in settlement wait
        if race_timed_out:
            self.device.screenshot()
            if self.appear(HUD_DRIFT_CHECK, similarity=0.70):
                self._exit_stuck_race()
                return False

        # Phase 3: Settlement return loop until positively back in page_race_room
        logger.info('Returning from race settlement to room')
        return_timeout = Timer(45).start()
        self.interval_clear([SETTLEMENT_RETURN])
        while True:
            self.device.screenshot()

            if self.ui_page_appear(page_race_room):
                logger.info('Returned to personal speed room')
                return True

            # Safety guard: if we are actually still on track, never sit waiting for settlement
            if self.appear(HUD_DRIFT_CHECK, similarity=0.72):
                logger.warning('Still in active race during settlement phase, exiting match')
                self._exit_stuck_race()
                return False

            if return_timeout.reached():
                logger.warning('Settlement return timed out, attempting UI recovery')
                return False

            if self._is_settlement_return():
                if self.interval_is_reached(SETTLEMENT_RETURN, interval=3):
                    logger.info('Settlement: click 返回')
                    self.device.click(SETTLEMENT_RETURN)
                    self.interval_reset(SETTLEMENT_RETURN, interval=3)
                    continue

            if self.handle_claim_success(interval=2):
                continue
            if self.handle_text_popup(
                keywords=('以后再说', '暂不使用', '取消', '关闭'),
                roi=(200, 120, 1080, 680),
                interval=2,
                timer_key='RACE_END_POPUP',
            ):
                continue
            if self.handle_popup_x(interval=2.5):
                continue

    def run(self):
        logger.hr('Personal Speed Race', level=1)
        target = max(1, int(self.config.Race_RaceCount))

        progress = self.config.stored.RaceProgress
        if progress.is_expired():
            progress.set(0, total=target)
        elif progress.total != target:
            progress.total = target

        completed = progress.value
        if completed >= target:
            logger.info(f'Daily race target already reached ({completed}/{target}), resetting for manual run')
            completed = 0
            progress.set(0, total=target)

        self._enter_personal_speed_room(skip_first_screenshot=True)
        self._select_track(skip_first_screenshot=True)

        consecutive_failures = 0
        while completed < target:
            ok = self._run_one_race(completed + 1, target)
            if ok:
                completed += 1
                consecutive_failures = 0
                progress.set(completed, total=target)
                logger.attr('RaceProgress', f'{completed}/{target}')
            else:
                consecutive_failures += 1
                logger.warning(f'Race attempt failed ({consecutive_failures}/3), recovering room state')
                if consecutive_failures >= 3:
                    break
                self._enter_personal_speed_room(skip_first_screenshot=False)
                self._select_track(skip_first_screenshot=True)

        self.ui_goto_main(skip_first_screenshot=False)
        self.config.task_delay(server_update=True)
