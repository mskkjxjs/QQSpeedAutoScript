import type {PyShell} from '/@/pyshell';
import {createAlas, createInstaller} from '/@/serviceLogic';
import {ALAS_LOG, UPDATE_APP} from '@common/constant/eventNames';
import {BrowserWindow} from 'electron';
import logger from '/@/logger';
import relaunchApp from '/@/relaunchApp';

export interface CoreServiceOption {
  appABSPath?: string;
  isFirstRun?: boolean;
  theme?: 'light' | 'dark';
  mainWindow: Electron.BrowserWindow | null;
}

const defOptions = {
  appABSPath: '',
  theme: 'light',
  isFirstRun: false,
  mainWindow: BrowserWindow.getAllWindows()[0] || null,
};

export type CallbackFun<T = any> = (
  coreService: CoreService,
  next: (...args: any[]) => Promise<PyShell | null>,
  ...args1: (any | T)[]
) => Promise<PyShell | null>;

export class CoreService {
  public appABSPath: string;
  public theme = 'light';
  public mainWindow: Electron.BrowserWindow | null = null;
  public isClosing = false;
  private currentService: PyShell | null = null;
  private eventQueue: Array<CallbackFun> = [createInstaller, createAlas];
  private stepIndex = 0;

  constructor(options?: CoreServiceOption) {
    const {appABSPath, theme, mainWindow} = Object.assign(defOptions, options || {});
    this.appABSPath = appABSPath;
    this.theme = theme;
    this.mainWindow = mainWindow;
  }

  async run(...rags: any[]) {
    logger.info('---------------run---------------');
    logger.info('stepIndex:' + this.stepIndex);
    const cb = this.eventQueue[this.stepIndex++];
    const next = (...rags1: any[]) => {
      return this.run(...rags1);
    };
    try {
      cb && (this.currentService = await cb(this, next, ...rags));
    } catch (e) {
      logger.error('currentService:' + String(e));
    }
    return this.curService;
  }

  async next(...rags: any[]) {
    return this.run(...rags);
  }

  get curService() {
    return this.currentService;
  }

  onError(e: Error | any) {
    if (this.isClosing) return;
    logger.error(`currentServiceIndex:${this.stepIndex} ` + String(e));
  }

  reset() {
    this.stepIndex = 0;
  }

  sendLaunchLog(message: unknown) {
    if (this.isClosing) return;
    const text =
      typeof message === 'string'
        ? message
        : message instanceof Error
        ? message.message || String(message)
        : String(message ?? '');
    if (!text) return;

    if (text.includes(UPDATE_APP)) {
      relaunchApp();
    }
    if (!this.mainWindow || this.mainWindow.isDestroyed()) return;
    logger.info(`pyShellLaunch:   ${text}`);
    this.mainWindow?.webContents.send(ALAS_LOG, text);
  }

  kill(callback?: () => void) {
    this.isClosing = true;
    const cb = callback || this.cb;
    if (!this.curService) {
      cb();
      return;
    }
    try {
      this.curService.kill(cb);
    } catch (e) {
      logger.warn('kill coreService error: ' + String(e));
      cb();
    }
  }

  cb() {
    /**
     *
     */
  }
}
