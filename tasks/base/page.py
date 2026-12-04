import traceback

from tasks.base.assets.assets_base_page import *
from tasks.base.assets.assets_base_popup import POPUP_CLOSE_X
from tasks.race.assets.assets_race import BATTLE_CREATE_ROOM


class Page:
    # Insertion order defines detection priority (overlays checked before dimmed parent pages)
    all_pages = {}

    @classmethod
    def clear_connection(cls):
        for page in cls.all_pages.values():
            page.parent = None

    @classmethod
    def init_connection(cls, destination):
        """
        Initialize BFS shortest-path routing among pages toward `destination`.
        """
        cls.clear_connection()

        visited = {destination}
        while True:
            new = visited.copy()
            for page in visited:
                for link in cls.iter_pages():
                    if link in visited:
                        continue
                    if page in link.links:
                        link.parent = page
                        new.add(link)
            if len(new) == len(visited):
                break
            visited = new

    @classmethod
    def iter_pages(cls):
        return cls.all_pages.values()

    def __init__(self, check_button):
        self.check_button = check_button
        self.links = {}
        (_, _, _, text) = traceback.extract_stack()[-2]
        self.name = text[:text.find('=')].strip()
        self.parent = None
        Page.all_pages[self.name] = self

    def __eq__(self, other):
        return isinstance(other, Page) and self.name == other.name

    def __hash__(self):
        return hash(self.name)

    def __str__(self):
        return self.name

    def link(self, button, destination):
        self.links[destination] = button


# Overlay / modal pages registered FIRST so ui_get_current_page matches them
# before any dimmed parent page visible in the background.

# 选择赛道 overlay inside a race room
page_track_select = Page(TRACK_SELECT_CHECK)

# 模式选择 (MODE SELECTION) overlay on top of 对战房间
page_mode_selection = Page(MODE_SELECTION_CHECK)

# 个人竞速赛 room
page_race_room = Page(RACE_ROOM_CHECK)

# 对战房间 (BATTLE ROOM) list
page_battle_room = Page(BATTLE_ROOM_CHECK)

# 赛事直播 (左侧栏 赛事 -> 直播)
page_esports_live = Page(ESPORTS_LIVE_CHECK)

# 活动中心 (福利 / 回馈 / 日常 / 赛事 / 公告)
page_activity = Page(ACTIVITY_CHECK)

# 任务中心 (橘子小助手 / 荣耀勋章 / 极速计划)
page_task_hub = Page(TASK_HUB_CHECK)

# 主界面大厅
page_main = Page(MAIN_GOTO_BATTLE)

# -------------------- Page Navigation Graph --------------------
# 主界面 <-> 对战房间
page_main.link(MAIN_GOTO_BATTLE, destination=page_battle_room)
page_battle_room.link(BACK_ARROW, destination=page_main)

# 对战房间 <-> 模式选择弹窗
page_battle_room.link(BATTLE_CREATE_ROOM, destination=page_mode_selection)
page_mode_selection.link(BACK_ARROW, destination=page_battle_room)

# 个人竞速赛房间 -> 对战房间
page_race_room.link(BACK_ARROW, destination=page_battle_room)

# 选择赛道弹窗 -> 个人竞速赛房间
page_track_select.link(POPUP_CLOSE_X, destination=page_race_room)

# 主界面 <-> 赛事直播
page_main.link(MAIN_GOTO_ESPORTS_LIVE, destination=page_esports_live)
page_esports_live.link(ESPORTS_LIVE_BACK, destination=page_main)

# 主界面 <-> 活动中心
page_main.link(MAIN_GOTO_ACTIVITY, destination=page_activity)
page_activity.link(BACK_ARROW, destination=page_main)

# 主界面 <-> 任务中心（橘子小助手）
page_main.link(MAIN_GOTO_TASK, destination=page_task_hub)
page_task_hub.link(BACK_ARROW, destination=page_main)
