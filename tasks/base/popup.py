from typing import Iterable, Optional, Tuple

from module.base.base import ModuleBase
from module.base.button import ClickButton
from module.logger import logger
from tasks.base.assets.assets_base_popup import (
    POPUP_CHECKIN_CLAIM,
    POPUP_CLAIM_SUCCESS,
    POPUP_CLOSE_X,
)
from tasks.base.cross_detector import find_cross_in_roi
from tasks.base.ocr_helper import ocr_find_text


class PopupHandler(ModuleBase):
    """Reusable ALAS handle_* popup handlers for QQ Speed Mobile."""

    def handle_claim_success(self, interval: float = 2.0) -> bool:
        """
        Dismiss the golden '领取成功 / 点击任意空白处关闭弹窗' reward overlay.
        """
        if self.appear(POPUP_CLAIM_SUCCESS, interval=interval):
            logger.info('Popup: claim success (template)')
            self.device.click(POPUP_CLAIM_SUCCESS)
            return True

        # OCR fallback for slight style variations of 领取成功
        if self.interval_is_reached(POPUP_CLAIM_SUCCESS, interval=interval):
            hit = ocr_find_text(
                self.device.image,
                targets=('领取成功', '点击任意空白处关闭弹窗', '恭喜获得'),
                roi=(400, 80, 880, 670),
                min_score=0.75,
            )
            if hit is not None:
                logger.info(f'Popup: claim success (OCR: {hit.text})')
                self.device.click(POPUP_CLAIM_SUCCESS)
                self.interval_reset(POPUP_CLAIM_SUCCESS, interval=interval)
                return True
        return False

    def handle_checkin_claim(self, interval: float = 2.0) -> bool:
        """
        Claim daily 7-day check-in popup ('领取' yellow button, NOT '补签').
        """
        if self.match_template_color(POPUP_CHECKIN_CLAIM, threshold=25):
            if self.interval_is_reached(POPUP_CHECKIN_CLAIM, interval=interval):
                # Verify OCR actually says '领取' and not '补签'
                hit = ocr_find_text(
                    self.device.image,
                    targets=('领取',),
                    roi=(540, 615, 825, 690),
                    exclude=('补签', '已领取'),
                    min_score=0.70,
                )
                if hit is not None:
                    logger.info('Popup: 7-day check-in claim')
                    self.device.click(POPUP_CHECKIN_CLAIM)
                    self.interval_reset(POPUP_CHECKIN_CLAIM, interval=interval)
                    return True
        return False

    def handle_popup_x(
        self,
        roi: Tuple[int, int, int, int] = (1160, 15, 1270, 125),
        allow_geometric: bool = False,
        interval: float = 2.0,
    ) -> bool:
        """
        Dismiss popups via top-right X button (multi-frame template first;
        optional strict bright-white geometric X fallback when explicitly enabled).
        """
        if self.appear_then_click(POPUP_CLOSE_X, similarity=0.80, interval=interval):
            logger.info('Popup: close X (template)')
            return True

        if allow_geometric and self.interval_is_reached(POPUP_CLOSE_X, interval=interval):
            cross = find_cross_in_roi(self.device.image, roi=roi)
            if cross is not None:
                logger.info(f'Popup: close X (geometric @ {cross.area})')
                self.device.click(cross)
                self.interval_reset(POPUP_CLOSE_X, interval=interval)
                return True
        return False

    def handle_text_popup(
        self,
        keywords: Iterable[str] = ('关闭', '暂不使用', '以后再说', '取消'),
        roi: Optional[Tuple[int, int, int, int]] = (200, 120, 1080, 680),
        exclude: Iterable[str] = ('关闭弹窗', '取消锁定'),
        interval: float = 2.5,
        timer_key: str = 'TEXT_POPUP',
    ) -> bool:
        """
        Dismiss modal text buttons (关闭 / 暂不使用 / 以后再说 / 取消) via OCR.
        """
        if not self.interval_is_reached(timer_key, interval=interval):
            return False
        hit = ocr_find_text(
            self.device.image,
            targets=keywords,
            roi=roi,
            exact=True,
            exclude=exclude,
            min_score=0.80,
        )
        if hit is not None:
            logger.info(f'Popup: click text "{hit.text}" @ {hit.box}')
            self.device.click(hit.to_button(name=f'POPUP_{hit.text}'))
            self.interval_reset(timer_key, interval=interval)
            return True
        return False

    def handle_glory_medal_confirm(self, interval: float = 2.0) -> bool:
        """
        Handle the '确认' dialog occasionally shown when claiming Glory Medal rewards.
        """
        timer_key = 'GLORY_MEDAL_CONFIRM'
        if not self.interval_is_reached(timer_key, interval=interval):
            return False
        hit = ocr_find_text(
            self.device.image,
            targets=('确认', '确定'),
            roi=(220, 520, 1060, 695),
            exact=True,
            min_score=0.80,
        )
        if hit is not None:
            logger.info(f'Popup: confirm dialog "{hit.text}" @ {hit.box}')
            self.device.click(hit.to_button(name='POPUP_CONFIRM'))
            self.interval_reset(timer_key, interval=interval)
            return True
        return False

    def handle_generic_popup(self, allow_checkin: bool = False) -> bool:
        """
        Combined popup handler safe to call during UI transitions and login cleanup.
        """
        if self.handle_claim_success():
            return True
        if allow_checkin and self.handle_checkin_claim():
            return True
        if self.handle_popup_x():
            return True
        if self.handle_text_popup():
            return True
        return False
