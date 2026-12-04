from module.base.timer import Timer
from module.logger import logger
from tasks.base.ui import UI
from tasks.race.assets.assets_race import (
    HUD_BTN_NITRO,
    HUD_BTN_RESET,
    HUD_BTN_RIGHT,
    HUD_DRIFT_CHECK,
    SETTLEMENT_RETURN,
)


class Daemon(UI):
    """Background assist daemon for manual play."""

    def run(self):
        logger.hr('QQSpeed Daemon', level=1)
        nitro_timer = Timer(3.0).start()
        right_timer = Timer(6.0).start()
        reset_timer = Timer(30.0).start()

        while True:
            self.device.screenshot()
            self.device.stuck_record_clear()
            self.device.click_record_clear()

            if self.config.Daemon_AutoClosePopup:
                if self.handle_claim_success(interval=2):
                    continue
                if self.handle_checkin_claim(interval=2):
                    continue
                if self.handle_popup_x(interval=2.5):
                    continue
                if self.handle_text_popup(interval=2.5):
                    continue

            if self.config.Daemon_AutoRaceAssist:
                if self.appear_then_click(SETTLEMENT_RETURN, interval=3):
                    continue
                if self.appear(HUD_DRIFT_CHECK, similarity=0.72):
                    if nitro_timer.reached_and_reset():
                        self.device.click(HUD_BTN_NITRO, control_check=False)
                        continue
                    if right_timer.reached_and_reset():
                        self.device.click(HUD_BTN_RIGHT, control_check=False)
                        continue
                    if reset_timer.reached_and_reset():
                        self.device.click(HUD_BTN_RESET, control_check=False)
                        continue
