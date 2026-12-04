import {isMacintosh} from '@common/utils/env';
import getAlasABSPath from '@common/utils/getAlasABSPath';
import {ALAS_INSTR_FILE} from '@common/constant/config';
import {validateConfigFile} from '@common/utils/validate';
import {join} from 'path';
import logger from '/@/logger';

const yaml = require('yaml');
const fs = require('fs');
const path = require('path');

function getAlasPath() {
  const baseDirs = [path.dirname(process.execPath), process.cwd()];
  const pathLookup = [
    // Current root directory
    './',
    // Running from QQSpeedAutoScript/toolkit/WebApp/QQSpeedAutoScript.exe
    '../../',
    // Running from QQSpeedAutoScript/webapp/dist/win-unpacked/QQSpeedAutoScript.exe
    '../../../',
    // Running from `npm run watch`
    './../',
  ];
  for (const configFile of ['./config/deploy.yaml', './config/deploy.template.yaml']) {
    for (const baseDir of baseDirs) {
      for (const rel of pathLookup) {
        const candidate = path.resolve(baseDir, rel);
        if (fs.existsSync(path.join(candidate, configFile))) {
          return candidate;
        }
      }
    }
  }
  return process.cwd();
}

function getLauncherPath(alasPath: string) {
  const pathLookup = [
    './QQSpeedAutoScript.exe',
    './Alas.exe',
    './Alas.bat',
    './deploy/launcher/Alas.bat',
  ];
  for (const i in pathLookup) {
    const file = path.join(alasPath, pathLookup[i]);
    if (fs.existsSync(file)) {
      return path.join(alasPath, pathLookup[i]);
    }
  }
  return path.join(alasPath, './QQSpeedAutoScript.exe');
}

function resolvePythonPath(alasRoot: string, configured: string | undefined): string {
  const candidates: string[] = [];
  if (configured) {
    candidates.push(path.isAbsolute(configured) ? configured : path.join(alasRoot, configured));
  }
  candidates.push(path.join(alasRoot, './toolkit/python.exe'));
  candidates.push(path.join(alasRoot, './.venv/Scripts/python.exe'));

  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return candidates[0] || 'python';
}

export const alasPath = isMacintosh && import.meta.env.PROD ? getAlasABSPath() : getAlasPath();

try {
  validateConfigFile(join(alasPath, '/config'));
} catch (e) {
  logger.error((e as unknown as any).toString());
}

const file = fs.readFileSync(path.join(alasPath, './config/deploy.yaml'), 'utf8');
const config = yaml.parse(file) as DefAlasConfig;
const PythonExecutable = config?.Deploy?.Python?.PythonExecutable;
const WebuiPort = (config?.Deploy?.Webui?.WebuiPort ?? 22267).toString();
const Theme = config?.Deploy?.Webui?.Theme || 'default';

export const ThemeObj: {[k in string]: 'light' | 'dark'} = {
  default: 'light',
  light: 'light',
  dark: 'dark',
  system: 'light',
};

export const pythonPath = resolvePythonPath(alasPath, PythonExecutable);
export const launcherPath = getLauncherPath(alasPath);
export const installerPath = ALAS_INSTR_FILE;
export const installerArgs = import.meta.env.DEV ? ['--print-test'] : [];
export const webuiUrl = `http://127.0.0.1:${WebuiPort}`;
export const webuiPath = 'gui.py';
export const webuiArgs = ['--port', WebuiPort, '--electron'];
export const dpiScaling =
  Boolean(config?.Deploy?.Webui?.DpiScaling) || config?.Deploy?.Webui?.DpiScaling === undefined;

export const webuiTheme = ThemeObj[Theme] || 'light';

export const noSandbox = Boolean(config?.Deploy?.Webui?.NoSandbox);

export const silentStart =
  Boolean(config?.Deploy?.Webui?.SilentStart) || process.argv.includes('--silent');
