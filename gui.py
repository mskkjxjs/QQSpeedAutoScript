import os
import threading
import time
from multiprocessing import Event, Process

from module.base.console import disable_console_quick_edit
from module.logger import logger
from module.webui.setting import State

disable_console_quick_edit()

EXIT_FLAG_PATH = "./config/exitflag"
CLEAN_EXIT_CODE = 42


def _clear_exit_flag():
    try:
        if os.path.exists(EXIT_FLAG_PATH):
            os.remove(EXIT_FLAG_PATH)
    except OSError:
        pass


def _start_exit_flag_watcher():
    def _watch():
        while True:
            if os.path.exists(EXIT_FLAG_PATH):
                logger.info("Exit flag detected, shutting down QQSpeedAutoScript...")
                _clear_exit_flag()
                try:
                    from module.webui.app import clearup
                    clearup()
                except Exception as e:
                    logger.warning(f"Error during clearup before exit: {e}")
                os._exit(CLEAN_EXIT_CODE)
            time.sleep(1)

    t = threading.Thread(target=_watch, daemon=True)
    t.start()


def func(ev: threading.Event):
    import argparse
    import asyncio
    import sys

    import uvicorn

    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    State.restart_event = ev

    parser = argparse.ArgumentParser(description="QQSpeedAutoScript web service")
    parser.add_argument(
        "--host",
        type=str,
        help="Host to listen. Default to WebuiHost in deploy setting",
    )
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        help="Port to listen. Default to WebuiPort in deploy setting",
    )
    parser.add_argument(
        "-k", "--key", type=str, help="Password of alas. No password by default"
    )
    parser.add_argument(
        "--cdn",
        action="store_true",
        help="Use jsdelivr cdn for pywebio static files (css, js). Self host cdn by default.",
    )
    parser.add_argument(
        "--electron", action="store_true", help="Runs by electron client."
    )
    parser.add_argument(
        "--ssl-key", dest="ssl_key", type=str, help="SSL key file path for HTTPS support"
    )
    parser.add_argument(
        "--ssl-cert", type=str, help="SSL certificate file path for HTTPS support"
    )
    parser.add_argument(
        "--run",
        nargs="+",
        type=str,
        help="Run alas by config names on startup",
    )
    args, _ = parser.parse_known_args()

    host = args.host or State.deploy_config.WebuiHost or "127.0.0.1"
    port = args.port or int(State.deploy_config.WebuiPort) or 22267
    ssl_key = args.ssl_key or State.deploy_config.WebuiSSLKey
    ssl_cert = args.ssl_cert or State.deploy_config.WebuiSSLCert
    ssl = ssl_key is not None and ssl_cert is not None
    State.electron = args.electron

    logger.hr("Launcher config")
    logger.attr("Host", host)
    logger.attr("Port", port)
    logger.attr("SSL", ssl)
    logger.attr("Electron", args.electron)
    logger.attr("Reload", ev is not None)

    if State.electron:
        # https://github.com/LmeSzinc/AzurLaneAutoScript/issues/2051
        logger.info("Electron detected, remove log output to stdout")
        from module.logger.logger import console_hdlr
        logger.removeHandler(console_hdlr)

    if ssl_cert is None and ssl_key is not None:
        logger.error("SSL key provided without certificate. Please provide both SSL key and certificate.")
    elif ssl_key is None and ssl_cert is not None:
        logger.error("SSL certificate provided without key. Please provide both SSL key and certificate.")

    if ev is None:
        _start_exit_flag_watcher()

    if ssl:
        uvicorn.run("module.webui.app:app", host=host, port=port, factory=True, ssl_keyfile=ssl_key, ssl_certfile=ssl_cert)
    else:
        uvicorn.run("module.webui.app:app", host=host, port=port, factory=True)


if __name__ == "__main__":
    _clear_exit_flag()
    if State.deploy_config.EnableReload:
        should_exit = False
        exit_code = 0
        while not should_exit:
            event = Event()
            process = Process(target=func, args=(event,))
            process.start()
            try:
                while not should_exit:
                    if os.path.exists(EXIT_FLAG_PATH):
                        logger.info("Exit flag detected, shutting down QQSpeedAutoScript...")
                        _clear_exit_flag()
                        should_exit = True
                        exit_code = CLEAN_EXIT_CODE
                        break
                    try:
                        b = event.wait(1)
                    except KeyboardInterrupt:
                        should_exit = True
                        break
                    if b:
                        process.kill()
                        process.join(timeout=5)
                        break
                    elif process.is_alive():
                        continue
                    else:
                        should_exit = True
            finally:
                if should_exit and process.is_alive():
                    process.terminate()
                    process.join(timeout=3)
                    if process.is_alive():
                        process.kill()
        if exit_code:
            os._exit(exit_code)
    else:
        func(None)
