import {app} from 'electron';
import {webuiArgs, webuiPath} from '/@/config';
import {PyShell} from '/@/pyshell';
import type {CallbackFun} from '/@/coreService';
import logger from '/@/logger';

const CLEAN_EXIT_CODE = 42;

export const createAlas: CallbackFun = async ctx => {
  let alas: PyShell | null = null;
  try {
    alas = new PyShell(webuiPath, webuiArgs);
  } catch (e) {
    ctx.onError(e);
  }

  alas?.childProcess?.on('exit', code => {
    logger.info(`alas childProcess exited with code: ${code}`);
    if (code === CLEAN_EXIT_CODE && !ctx.isClosing) {
      logger.info('Clean software shutdown requested by scheduler (exit code 42)');
      ctx.isClosing = true;
      app.exit(0);
    }
  });

  alas?.on('error', function (err: unknown) {
    if (!err || ctx.isClosing) return;
    const msg = err instanceof Error ? err.message : String(err);
    logger.error('alas.error:' + msg);
    ctx.sendLaunchLog(msg);
  });

  alas?.end(function (err: unknown) {
    if (!err || ctx.isClosing) return;
    const msg = err instanceof Error ? err.message : String(err);
    logger.info('alas.end:' + msg);
    ctx.sendLaunchLog(msg);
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
    const text = String(message ?? '');
    ctx.sendLaunchLog(text);
    if (isReady(text)) {
      detachLogListeners();
    }
  });

  alas?.on('message', function (message: string) {
    const text = String(message ?? '');
    ctx.sendLaunchLog(text);
    if (isReady(text)) {
      detachLogListeners();
    }
  });

  alas?.on('stderr', function (message: string) {
    const text = String(message ?? '');
    ctx.sendLaunchLog(text);
    if (isReady(text)) {
      detachLogListeners();
    }
  });

  alas?.on('pythonError', (err: unknown) => {
    if (ctx.isClosing) return;
    ctx.onError('alas pythonError:' + String(err));
  });

  return alas;
};
