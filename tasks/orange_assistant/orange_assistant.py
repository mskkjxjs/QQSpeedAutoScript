from module.base.timer import Timer
from module.logger import logger
from tasks.base.assets.assets_base_page import BACK_ARROW, MAIN_GOTO_MAIL
from tasks.base.ocr_helper import ocr_find_text
from tasks.base.page import page_task_hub
from tasks.base.ui import UI
from tasks.orange_assistant.assets.assets_orange_assistant import (
    ORANGE_ONE_KEY_CLAIM,
    ORANGE_TAB_ACTIVE,
    ORANGE_TAB_INACTIVE,
    ORANGE_TITLE,
)


class OrangeAssistant(UI):
    """
    Orange Assistant (橘子小助手) task:
    Main -> 任务 -> 橘子小助手 -> 一键领取 (covers 荣耀勋章 / 超值 / 寻宝 / 极速计划 /
    庄园通行证 / 收集 / 车库 / 排位赛 / 邮件 / 车队) -> handle 确认 & 领取成功 -> Return home.
    """

    def _goto_orange_assistant(self) -> bool:
        logger.hr('Enter Orange Assistant (橘子小助手)', level=2)
        self.ui_ensure(page_task_hub, skip_first_screenshot=True)

        timeout = Timer(15).start()
        self.interval_clear([ORANGE_TAB_INACTIVE])
        while True:
            self.device.screenshot()

            if self.appear(ORANGE_TITLE, similarity=0.80) or self.match_template_color(
                ORANGE_TAB_ACTIVE, similarity=0.80, threshold=30
            ):
                logger.info('Arrived at 橘子小助手')
                return True

            if timeout.reached():
                logger.warning('Timed out switching to 橘子小助手')
                return False

            if self.handle_claim_success(interval=2):
                continue
            if self.handle_glory_medal_confirm(interval=2):
                continue

            if self.appear_then_click(ORANGE_TAB_INACTIVE, similarity=0.75, interval=2):
                logger.info('Task hub: click 橘子小助手 tab (template)')
                continue

            if self.interval_is_reached(ORANGE_TAB_INACTIVE, interval=2):
                hit = ocr_find_text(
                    self.device.image,
                    targets=('橘子小助手',),
                    roi=(0, 80, 220, 200),
                    min_score=0.70,
                )
                if hit is not None:
                    logger.info(f'Task hub: click 橘子小助手 tab (OCR @ {hit.box})')
                    self.device.click(hit.to_button('ORANGE_TAB_OCR'))
                    self.interval_reset(ORANGE_TAB_INACTIVE, interval=2)
                    continue

    def _claim_one_key(self):
        logger.hr('Orange Assistant One-Key Claim (一键领取)', level=2)
        confirm_timer = Timer(5.5, count=5).start()
        max_timer = Timer(45).start()
        claimed_any = False
        onekey_clicked = False
        self.interval_clear([ORANGE_ONE_KEY_CLAIM])

        while True:
            self.device.screenshot()

            if max_timer.reached():
                logger.warning('Orange Assistant claim loop reached max time')
                break

            if self.handle_claim_success(interval=1.5):
                claimed_any = True
                confirm_timer.reset()
                continue
            if self.handle_glory_medal_confirm(interval=2):
                claimed_any = True
                confirm_timer.reset()
                continue
            if self.handle_popup_x(interval=2.5):
                confirm_timer.reset()
                continue

            if not onekey_clicked and self.match_template_color(ORANGE_ONE_KEY_CLAIM, similarity=0.78, threshold=35):
                if self.interval_is_reached(ORANGE_ONE_KEY_CLAIM, interval=4):
                    logger.info('Orange Assistant: click 一键领取 (template)')
                    self.device.click(ORANGE_ONE_KEY_CLAIM)
                    self.interval_reset(ORANGE_ONE_KEY_CLAIM, interval=4)
                    claimed_any = True
                    onekey_clicked = True
                    confirm_timer.reset()
                    continue
            elif not claimed_any and self.interval_is_reached(ORANGE_ONE_KEY_CLAIM, interval=4):
                hit = ocr_find_text(
                    self.device.image,
                    targets=('一键领取', '键领取'),
                    roi=(960, 590, 1270, 705),
                    min_score=0.75,
                )
                if hit is not None:
                    logger.info(f'Orange Assistant: click 一键领取 (OCR @ {hit.box})')
                    self.device.click(hit.to_button('ORANGE_ONE_KEY_OCR'))
                    self.interval_reset(ORANGE_ONE_KEY_CLAIM, interval=4)
                    claimed_any = True
                    onekey_clicked = True
                    confirm_timer.reset()
                    continue

            if confirm_timer.reached():
                logger.info('Orange Assistant: no more rewards or popups')
                break

    def _claim_mail_fallback(self):
        logger.hr('Lobby Mail Rewards', level=2)
        self.ui_goto_main(skip_first_screenshot=False)
        self.device.click(MAIN_GOTO_MAIL)
        self.device.sleep(2.0)

        confirm_timer = Timer(3.0, count=3).start()
        max_timer = Timer(20).start()
        self.interval_clear(['MAIL_CLAIM'])
        while not max_timer.reached():
            self.device.screenshot()
            if self.handle_claim_success(interval=1.8):
                confirm_timer.reset()
                continue
            if self.interval_is_reached('MAIL_CLAIM', interval=2.5):
                hit = ocr_find_text(
                    self.device.image,
                    targets=('全部领取', '一键领取'),
                    roi=(100, 520, 1240, 700),
                    min_score=0.75,
                    log=True,
                )
                if hit is not None:
                    self.device.click(hit.to_button('MAIL_CLAIM_ALL'))
                    self.interval_reset('MAIL_CLAIM', interval=2.5)
                    confirm_timer.reset()
                    continue
            if confirm_timer.reached():
                break

        if self.appear(BACK_ARROW, similarity=0.75):
            self.device.click(BACK_ARROW)

    def run(self):
        logger.hr('Orange Assistant', level=1)
        if self.config.OrangeAssistant_ClaimOneKey:
            if self._goto_orange_assistant():
                self._claim_one_key()

        if self.config.OrangeAssistant_ClaimMail:
            self._claim_mail_fallback()

        self.ui_goto_main(skip_first_screenshot=False)
        self.config.task_delay(server_update=True)
