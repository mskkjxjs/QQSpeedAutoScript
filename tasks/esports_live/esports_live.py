import time

from module.base.timer import Timer
from module.logger import logger
from tasks.base.page import page_esports_live
from tasks.base.ui import UI


class EsportsLive(UI):
    """
    Esports Live Stream (赛事直播) task:
    Enter left-sidebar '赛事' -> '直播' stream, watch for configured duration
    with periodic popup dismissal and presence verification, then return home.
    """

    def run(self):
        logger.hr('Esports Live Watch', level=1)
        duration_min = max(1, int(self.config.EsportsLive_WatchDuration))
        check_interval = max(5, int(self.config.EsportsLive_CheckInterval))
        total_seconds = duration_min * 60

        progress = self.config.stored.EsportsLiveProgress
        if progress.is_expired():
            progress.set(0, total=duration_min)
        else:
            progress.total = duration_min

        self.ui_ensure(page_esports_live, skip_first_screenshot=True)

        start_ts = time.monotonic()
        last_reported_min = -1
        check_timer = Timer(check_interval).start()

        logger.info(f'Watching esports live stream for {duration_min} min (check every {check_interval}s)')

        while True:
            elapsed = time.monotonic() - start_ts
            elapsed_min = int(elapsed // 60)
            if elapsed_min != last_reported_min:
                last_reported_min = elapsed_min
                progress.set(min(elapsed_min, duration_min), total=duration_min)
                logger.info(f'Esports live watch progress: {min(elapsed_min, duration_min)}/{duration_min} min')

            if elapsed >= total_seconds:
                logger.info(f'Esports live watch completed ({duration_min} min)')
                break

            self.device.stuck_record_clear()
            self.device.click_record_clear()

            if check_timer.reached_and_reset():
                self.device.screenshot()
                if self.handle_claim_success(interval=2):
                    continue
                if self.handle_popup_x(interval=2):
                    continue
                if self.handle_text_popup(interval=2.5):
                    continue
                if not self.ui_page_appear(page_esports_live):
                    logger.warning('Left esports live page unexpectedly during watch, re-entering')
                    self.ui_ensure(page_esports_live, skip_first_screenshot=True)
                    continue

            remaining = total_seconds - (time.monotonic() - start_ts)
            self.device.sleep(min(2.0, max(0.2, remaining)))

        progress.set(duration_min, total=duration_min)
        self.ui_goto_main(skip_first_screenshot=False)
        self.config.task_delay(server_update=True)
