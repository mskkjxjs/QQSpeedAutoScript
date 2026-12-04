import {webuiArgs, webuiPath} from '/@/config';
import {PyShell} from '/@/pyshell';
import type {CallbackFun} from '/@/coreService';
import logger from '/@/logger';

export const createAlas: CallbackFun = async ctx => {
  let alas: PyShell | null = null;
  try {
    alas = new PyShell(webuiPath, webuiArgs);
  } catch (e) {
    ctx.onError(e);
  }

  alas?.on('error', function (err: string) {
    if (!err) return;
    logger.error('alas.error:' + err);
    ctx.sendLaunchLog(err);
  });
  alas?.end(function (err: string) {
    if (!err) return;
    logger.info('alas.end:' + err);
    ctx.sendLaunchLog(err);
    throw err;
  });
  const isReady = (message: string) =>
    message.includes('Application startup complete') ||
    message.includes('Uvicorn running on') ||
    message.includes('bind on address');

  const detachLogListeners = () => {
    alas?.removeAllListeners('stderr');
    alas?.removeAllListeners('message');
    alas?.removeAllListeners('stdout');
  };

  alas?.on('stdout', function (message: string) {
    ctx.sendLaunchLog(message);
    if (isReady(message)) {
      detachLogListeners();
    }
  });

  alas?.on('message', function (message: string) {
    ctx.sendLaunchLog(message);
    if (isReady(message)) {
      detachLogListeners();
    }
  });
  alas?.on('stderr', function (message: string) {
    ctx.sendLaunchLog(message);
    /**
     * Receive logs, judge if QQSpeedAutoScript WebUI is ready
     * `INFO:     Uvicorn running on http://127.0.0.1:22267 (Press CTRL+C to quit)`
     * `INFO:     Application startup complete.`
     * Or backend has started already:
     * `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 22267): `
     */
    if (isReady(message)) {
      detachLogListeners();
    }
  });

  alas?.on('pythonError', err => {
    ctx.onError('alas pythonError:' + err);
  });
  return alas;
};
