import type {CallbackFun} from '/@/coreService';
import {PyShell} from '/@/pyshell';
import {installerArgs, installerPath} from '/@/config';
import {ALAS_RELAUNCH_ARGV} from '@common/constant/config';
import logger from '/@/logger';

export const createInstaller: CallbackFun = async (ctx, next) => {
  if (process.argv.includes(ALAS_RELAUNCH_ARGV)) {
    return next();
  }
  let installer: PyShell | null = null;
  try {
    installer = new PyShell(installerPath, installerArgs);
  } catch (err) {
    ctx.onError(err);
  }

  installer?.on('error', function (err: unknown) {
    if (!err || ctx.isClosing) return;
    const msg = err instanceof Error ? err.message : String(err);
    logger.error('installer.error:' + msg);
    ctx.sendLaunchLog(msg);
  });

  installer?.end(function (err: unknown) {
    if (!err || ctx.isClosing) return;
    const msg = err instanceof Error ? err.message : String(err);
    logger.info('installer.end:' + msg);
    ctx.sendLaunchLog(msg);
  });

  installer?.on('stdout', function (message: unknown) {
    ctx.sendLaunchLog(message);
  });

  installer?.on('message', function (message: unknown) {
    ctx.sendLaunchLog(message);
  });

  installer?.on('stderr', function (message: unknown) {
    ctx.sendLaunchLog(message);
  });

  installer?.on('pythonError', (err: unknown) => {
    if (ctx.isClosing) return;
    ctx.onError('installer pythonError :' + String(err));
  });

  return installer;
};
