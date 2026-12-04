from module.alas import AzurLaneAutoScript
from module.base.console import disable_console_quick_edit
from module.logger import logger

disable_console_quick_edit()


class QQSpeedAutoScript(AzurLaneAutoScript):
    def restart(self):
        from tasks.login.login import Login
        Login(self.config, device=self.device).app_restart()

    def start(self):
        from tasks.login.login import Login
        Login(self.config, device=self.device).app_start()

    def stop(self):
        from tasks.login.login import Login
        Login(self.config, device=self.device).app_stop()

    def goto_main(self):
        from tasks.login.login import Login
        from tasks.base.ui import UI
        if self.device.app_is_running():
            logger.info('App is already running, goto main page')
            UI(self.config, device=self.device).ui_goto_main()
        else:
            logger.info('App is not running, start app and goto main page')
            Login(self.config, device=self.device).app_start()
            UI(self.config, device=self.device).ui_goto_main()

    def race(self):
        from tasks.race.race import Race
        Race(config=self.config, device=self.device).run()

    def esports_live(self):
        from tasks.esports_live.esports_live import EsportsLive
        EsportsLive(config=self.config, device=self.device).run()

    def activity(self):
        from tasks.activity.activity import Activity
        Activity(config=self.config, device=self.device).run()

    def orange_assistant(self):
        from tasks.orange_assistant.orange_assistant import OrangeAssistant
        OrangeAssistant(config=self.config, device=self.device).run()

    def daemon(self):
        from tasks.base.daemon import Daemon
        Daemon(config=self.config, device=self.device, task='Daemon').run()

    def benchmark(self):
        from module.daemon.benchmark import run_benchmark
        run_benchmark(config=self.config)


if __name__ == '__main__':
    app = QQSpeedAutoScript('qqspeed')
    app.loop()
