from typing import List

from module.base.timer import Timer
from module.logger import logger
from tasks.activity.assets.assets_activity import (
    ACTIVITY_TAB_DAILY_ACTIVE,
    ACTIVITY_TAB_DAILY_INACTIVE,
    ACTIVITY_TAB_ESPORTS_ACTIVE,
    ACTIVITY_TAB_ESPORTS_INACTIVE,
    ACTIVITY_TAB_WELFARE_ACTIVE,
    ACTIVITY_TAB_WELFARE_INACTIVE,
)
from tasks.base.ocr_helper import ocr_find_text
from tasks.base.page import page_activity
from tasks.base.ui import UI


# Sub-tab vertical list on the left side of 活动中心
SUBTAB_ROI = (108, 100, 305, 695)
# Main content pane on the right side of 活动中心
CONTENT_ROI = (305, 85, 1265, 700)


def _parse_keywords(raw: str) -> List[str]:
    if not raw:
        return []
    lines = []
    for line in str(raw).replace('，', '\n').replace(',', '\n').splitlines():
        item = line.strip()
        if item and item not in lines:
            lines.append(item)
    return lines


class Activity(UI):
    """
    Activity Center (活动中心) task:
    Iterates configured tabs ('福利' / '日常' / '赛事'), finds matching sub-tabs
    via ROI-scoped OCR, and claims all available rewards.
    """

    def _switch_category(self, active_btn, inactive_btn, label: str) -> bool:
        logger.info(f'Activity: switch category -> {label}')
        timeout = Timer(12).start()
        self.interval_clear([inactive_btn])
        while True:
            self.device.screenshot()
            if self.match_template_color(active_btn, similarity=0.78, threshold=30):
                logger.info(f'Activity category active: {label}')
                return True
            if timeout.reached():
                logger.warning(f'Activity category switch timeout: {label}')
                return False
            if self.handle_claim_success(interval=2):
                continue
            if self.appear_then_click(inactive_btn, similarity=0.75, interval=2):
                continue
            if self.interval_is_reached(inactive_btn, interval=2.5):
                self.device.click(inactive_btn)
                self.interval_reset(inactive_btn, interval=2.5)

    def _claim_visible_rewards(self, max_clicks: int = 8):
        confirm_timer = Timer(2.0, count=2).start()
        clicks = 0
        box_retry_counts = {}
        self.interval_clear(['ACTIVITY_CLAIM'])

        while clicks < max_clicks:
            self.device.screenshot()

            if self.handle_claim_success(interval=1.5):
                confirm_timer.reset()
                box_retry_counts.clear()
                continue
            if self.handle_glory_medal_confirm(interval=2):
                confirm_timer.reset()
                continue

            if self.interval_is_reached('ACTIVITY_CLAIM', interval=1.8):
                hit = ocr_find_text(
                    self.device.image,
                    targets=('一键领取', '键领取'),
                    roi=CONTENT_ROI,
                    exclude=('已领取', '不可领取'),
                    min_score=0.75,
                    log=True,
                )
                if hit is None:
                    hit = ocr_find_text(
                        self.device.image,
                        targets=('领取',),
                        roi=CONTENT_ROI,
                        exact=True,
                        min_score=0.82,
                        log=True,
                    )
                if hit is not None:
                    key = (hit.box[0] // 10, hit.box[1] // 10)
                    if box_retry_counts.get(key, 0) >= 2:
                        logger.info(
                            f'Activity: button "{hit.text}" @ {hit.box} unchanged after 2 clicks (likely disabled), skipping'
                        )
                        break
                    box_retry_counts[key] = box_retry_counts.get(key, 0) + 1
                    self.device.click(hit.to_button(f'ACT_{hit.text}'))
                    self.interval_reset('ACTIVITY_CLAIM', interval=1.8)
                    confirm_timer.reset()
                    clicks += 1
                    continue

            if confirm_timer.reached():
                break

        if clicks:
            logger.info(f'Activity: clicked {clicks} reward button(s)')

    def _find_and_claim_subtabs(self, keywords: List[str], allow_scroll: bool = True):
        if not keywords:
            return

        remaining = list(keywords)
        for pass_idx in range(2 if allow_scroll else 1):
            self.device.screenshot()
            for kw in list(remaining):
                hit = ocr_find_text(
                    self.device.image,
                    targets=(kw,),
                    roi=SUBTAB_ROI,
                    min_score=0.70,
                    log=True,
                )
                if hit is None:
                    continue
                logger.info(f'Activity sub-tab hit: "{hit.text}" (keyword="{kw}")')
                self.device.click(hit.to_button(f'SUBTAB_{kw}'))
                self.device.sleep(1.5)
                self._claim_visible_rewards()
                remaining.remove(kw)
                self.device.screenshot()

            if not remaining:
                break

            if allow_scroll and pass_idx == 0:
                logger.info(f'Activity sub-tabs not yet found: {remaining}, scrolling sub-tab list')
                self.device.swipe_vector((0, -260), box=SUBTAB_ROI, name='SWIPE_ACTIVITY_SUBTAB')
                self.device.sleep(1.0)

    def run(self):
        logger.hr('Activity Center', level=1)
        self.ui_ensure(page_activity, skip_first_screenshot=True)

        # 1. 福利 tab (optional customizable keywords)
        if self.config.Activity_ClaimWelfare:
            keywords = _parse_keywords(self.config.Activity_WelfareKeywords)
            if keywords:
                logger.hr('Activity: 福利', level=2)
                if self._switch_category(ACTIVITY_TAB_WELFARE_ACTIVE, ACTIVITY_TAB_WELFARE_INACTIVE, '福利'):
                    self._find_and_claim_subtabs(keywords, allow_scroll=True)

        # 2. 日常 tab -> 活跃有好礼
        if self.config.Activity_ClaimDaily:
            logger.hr('Activity: 日常', level=2)
            if self._switch_category(ACTIVITY_TAB_DAILY_ACTIVE, ACTIVITY_TAB_DAILY_INACTIVE, '日常'):
                self._find_and_claim_subtabs(['活跃有好礼'], allow_scroll=True)

        # 3. 赛事 tab -> 观赛领好礼 / S联赛 etc.
        if self.config.Activity_ClaimEsports:
            keywords = _parse_keywords(self.config.Activity_EsportsKeywords)
            if keywords:
                logger.hr('Activity: 赛事', level=2)
                if self._switch_category(ACTIVITY_TAB_ESPORTS_ACTIVE, ACTIVITY_TAB_ESPORTS_INACTIVE, '赛事'):
                    self._find_and_claim_subtabs(keywords, allow_scroll=True)

        self.ui_goto_main(skip_first_screenshot=False)
        self.config.task_delay(server_update=True)
