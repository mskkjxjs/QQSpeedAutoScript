from module.base.timer import Timer
from module.exception import GameNotRunningError
from module.logger import logger
from tasks.base.ocr_helper import ocr_find_text
from tasks.base.ui import UI
from tasks.login.assets.assets_login import LOGIN_ENTER_GAME, LOGIN_LOGOUT


class Login(UI):
    """App start, login, and post-enter popup cleanup for QQ Speed Mobile."""

    def _handle_app_login(self) -> bool:
        """
        State loop from cold app launch through '进入游戏' and all stacked login popups
        until the bright, unobstructed main lobby is confirmed.
        """
        logger.hr('App login')
        orientation_timer = Timer(5)
        startup_card_timer = Timer(120).start()
        app_timer = Timer(15).start()
        # Require main lobby to remain unobstructed for 2.5s so delayed login banners are caught
        lobby_confirm_timer = Timer(2.5, count=4)
        self.device.stuck_record_clear()

        while True:
            self.device.screenshot()

            # Watchdog for app crash during startup
            if app_timer.reached():
                if not self.device.app_is_running():
                    logger.error('Game died during launch')
                    raise GameNotRunningError('Game not running')
                app_timer.reset()

            # Positive exit: bright, unobstructed main lobby
            if self.is_in_main():
                if not lobby_confirm_timer.started():
                    lobby_confirm_timer.start()
                if lobby_confirm_timer.reached():
                    logger.info('Login to main lobby confirmed')
                    break
                continue
            else:
                lobby_confirm_timer.clear()

            # Login screen: click yellow '进入游戏'
            if self.match_template_color(LOGIN_ENTER_GAME, similarity=0.80, threshold=35):
                if self.interval_is_reached(LOGIN_ENTER_GAME, interval=4):
                    logger.info('Login screen: click 进入游戏 (template)')
                    self.device.click(LOGIN_ENTER_GAME)
                    self.interval_reset(LOGIN_ENTER_GAME, interval=4)
                    self.device.stuck_record_clear()
                    continue

            # OCR fallback on login screen (when LOGIN_LOGOUT is visible or button style changed)
            if self.appear(LOGIN_LOGOUT, similarity=0.75) and self.interval_is_reached(LOGIN_ENTER_GAME, interval=4):
                hit = ocr_find_text(
                    self.device.image,
                    targets=('进入游戏',),
                    roi=(460, 560, 820, 680),
                    min_score=0.75,
                )
                if hit is not None:
                    logger.info(f'Login screen: click 进入游戏 (OCR @ {hit.box})')
                    self.device.click(hit.to_button('LOGIN_ENTER_GAME_OCR'))
                    self.interval_reset(LOGIN_ENTER_GAME, interval=4)
                    self.device.stuck_record_clear()
                    continue

            # Claim daily check-in reward and dismiss reward overlay BEFORE closing X
            if self.handle_claim_success(interval=2):
                self.device.stuck_record_clear()
                continue
            if self.handle_checkin_claim(interval=2):
                self.device.stuck_record_clear()
                continue

            # Dismiss event banners / notices via X (template + strict white geometric fallback) or text buttons
            if self.handle_popup_x(allow_geometric=True, interval=2):
                self.device.stuck_record_clear()
                continue
            if self.handle_text_popup(
                keywords=('关闭', '确定', '确认', '暂不使用', '以后再说', '取消'),
                roi=(200, 140, 1080, 680),
                interval=3,
            ):
                self.device.stuck_record_clear()
                continue

            # Keep orientation fresh and avoid stuck timeout while resource updater/loading runs
            if orientation_timer.reached():
                self.device.get_orientation()
                orientation_timer.reset()
            if not startup_card_timer.reached():
                loading = ocr_find_text(
                    self.device.image,
                    targets=('检查资源更新', '资源加载', '正在加载', '小提示', '正在登录'),
                    roi=(100, 600, 1180, 710),
                    min_score=0.70,
                )
                if loading is not None:
                    logger.info(f'Game loading: {loading.text}')
                    self.device.stuck_record_clear()

        return True

    def app_stop(self):
        logger.hr('App stop')
        self.device.app_stop()

    def app_start(self):
        logger.hr('App start')
        self.device.app_start()
        self._handle_app_login()

    def app_restart(self):
        logger.hr('App restart')
        self.device.app_stop()
        self.device.app_start()
        self._handle_app_login()
        self.config.task_delay(server_update=True)
