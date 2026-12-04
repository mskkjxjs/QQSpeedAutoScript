from module.base.button import ClickButton
from module.base.decorator import run_once
from module.base.timer import Timer
from module.exception import GameNotRunningError, GamePageUnknownError
from module.logger import logger
from tasks.base.assets.assets_base_page import (
    BACK_ARROW,
    MAIN_CHECK_GARAGE,
    MAIN_GOTO_BATTLE,
)
from tasks.base.page import (
    Page,
    page_battle_room,
    page_main,
    page_mode_selection,
    page_race_room,
    page_track_select,
)
from tasks.base.popup import PopupHandler
from tasks.login.assets.assets_login import LOGIN_ENTER_GAME
from tasks.race.assets.assets_race import HUD_DRIFT_CHECK, SETTLEMENT_RETURN


class UI(PopupHandler):
    ui_current: Page

    def is_in_main(self, interval: float = 0) -> bool:
        """
        Strict color-aware lobby detection so a dimmed lobby behind an event popup
        is NEVER mistaken for the active main lobby.
        """
        if interval and not self.interval_is_reached(MAIN_GOTO_BATTLE, interval=interval):
            return False
        in_main = (
            self.match_template_color(MAIN_GOTO_BATTLE, similarity=0.80, threshold=30)
            and self.match_template_color(MAIN_CHECK_GARAGE, similarity=0.80, threshold=30)
        )
        if in_main and interval:
            self.interval_reset(MAIN_GOTO_BATTLE, interval=interval)
        return in_main

    def ui_page_appear(self, page: Page, interval: float = 0) -> bool:
        if page == page_main:
            return self.is_in_main(interval=interval)
        if page in (page_battle_room, page_race_room, page_track_select, page_mode_selection):
            if interval and not self.interval_is_reached(page.check_button, interval=interval):
                return False
            matched = self.match_template_color(page.check_button, similarity=0.80, threshold=35)
            if matched and interval:
                self.interval_reset(page.check_button, interval=interval)
            return matched
        return self.appear(page.check_button, similarity=0.80, interval=interval)

    def ui_additional(self) -> bool:
        """
        Handle transient overlays, settlement screens, login screens, or popups
        encountered while navigating between pages.
        """
        if self.handle_claim_success():
            return True
        if self.handle_checkin_claim():
            return True
        if self.appear_then_click(LOGIN_ENTER_GAME, interval=5):
            logger.info('UI additional: clicked LOGIN_ENTER_GAME')
            return True
        if self.appear_then_click(SETTLEMENT_RETURN, interval=3):
            logger.info('UI additional: clicked SETTLEMENT_RETURN')
            return True
        if self.handle_popup_x(interval=2):
            return True
        if self.handle_text_popup(interval=2.5):
            return True
        return False

    def ui_get_current_page(self, skip_first_screenshot: bool = True) -> Page:
        logger.info('UI get current page')

        @run_once
        def app_check():
            if not self.device.app_is_running():
                raise GameNotRunningError('Game not running')

        @run_once
        def rotation_check():
            self.device.get_orientation()

        timeout = Timer(15, count=25).start()
        while True:
            if skip_first_screenshot:
                skip_first_screenshot = False
                if not hasattr(self.device, 'image') or self.device.image is None:
                    self.device.screenshot()
            else:
                self.device.screenshot()

            if timeout.reached():
                break

            for page in Page.iter_pages():
                if page.check_button is None:
                    continue
                if self.ui_page_appear(page=page):
                    logger.attr('UI', page.name)
                    self.ui_current = page
                    return page

            if self.appear(HUD_DRIFT_CHECK, similarity=0.72):
                logger.info('Currently in active race, waiting for race end')
                timeout.reset()
                self.device.sleep(2)
                continue

            if self.ui_additional():
                timeout.reset()
                continue

            if self.appear(BACK_ARROW, similarity=0.80):
                if self.interval_is_reached(BACK_ARROW, interval=2.5):
                    logger.info('Unknown subpage with BACK_ARROW, clicking back')
                    self.device.click(BACK_ARROW)
                    self.interval_reset(BACK_ARROW, interval=2.5)
                    timeout.reset()
                    continue

            app_check()
            rotation_check()

        logger.warning('Unknown ui page')
        raise GamePageUnknownError

    def ui_goto(self, destination: Page, skip_first_screenshot: bool = True):
        Page.init_connection(destination)
        self.interval_clear(list(Page.all_pages.values()))
        logger.hr(f'UI goto {destination}')
        recovery_timer = Timer(3.5).start()

        while True:
            if skip_first_screenshot:
                skip_first_screenshot = False
                if not hasattr(self.device, 'image') or self.device.image is None:
                    self.device.screenshot()
            else:
                self.device.screenshot()

            if self.ui_page_appear(destination):
                logger.info(f'Page arrive: {destination}')
                self.ui_current = destination
                break

            if destination != page_track_select and self.handle_claim_success():
                recovery_timer.reset()
                continue

            clicked = False
            for page in Page.iter_pages():
                if page == destination or page.parent is None:
                    continue
                if self.ui_page_appear(page):
                    recovery_timer.reset()
                    button = page.links[page.parent]
                    if self.interval_is_reached(button, interval=2.5):
                        logger.info(f'Page switch: {page} -> {page.parent}')
                        if page == page_mode_selection and page.parent == page_battle_room:
                            self.device.click(ClickButton(area=(50, 12, 95, 44), name='CLOSE_MODE_SELECTION'))
                        else:
                            self.device.click(button)
                        self.interval_reset(button, interval=2.5)
                    clicked = True
                    break
            if clicked:
                continue

            if self.ui_additional():
                recovery_timer.reset()
                continue

            if recovery_timer.reached() and self.appear(BACK_ARROW, similarity=0.80):
                if self.interval_is_reached(BACK_ARROW, interval=2.5):
                    logger.info('UI goto recovery: click BACK_ARROW')
                    self.device.click(BACK_ARROW)
                    self.interval_reset(BACK_ARROW, interval=2.5)
                    recovery_timer.reset()
                    continue

        self.interval_clear([destination.check_button])

    def ui_ensure(self, destination: Page, skip_first_screenshot: bool = True) -> bool:
        logger.hr(f'UI ensure {destination}')
        self.ui_current = self.ui_get_current_page(skip_first_screenshot=skip_first_screenshot)
        if self.ui_current == destination:
            logger.info(f'Already at {destination}')
            return False
        self.ui_goto(destination, skip_first_screenshot=True)
        return True

    def ui_goto_main(self, skip_first_screenshot: bool = True) -> bool:
        return self.ui_ensure(page_main, skip_first_screenshot=skip_first_screenshot)
