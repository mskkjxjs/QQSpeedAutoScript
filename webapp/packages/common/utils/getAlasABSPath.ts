import {app} from 'electron';
import {isMacintosh} from './env';
import fs from 'fs';

/**
 * Get the absolute path of the project root directory.
 * Checks fast direct ancestors from both process.execPath and process.cwd()
 * before falling back to globbing, avoiding slow scans over toolkit/site-packages.
 */
const getAlasABSPath = (
  files: string[] = ['**/config/deploy.yaml', '**/config/deploy.template.yaml'],
  rootName: string | string[] = [
    'QQSpeedAutoScript',
    'QQSpeed',
    'AzurLaneAutoScript',
    'Alas',
    'StarRailCopilot',
    'SRC',
  ],
) => {
  const path = require('path');
  const sep = path.sep;

  const baseDirs: string[] = [];
  if (process.execPath) {
    baseDirs.push(path.dirname(process.execPath));
  }
  baseDirs.push(process.cwd());
  if (isMacintosh && import.meta.env.PROD && app?.getAppPath) {
    baseDirs.unshift(app.getAppPath());
  }

  const relativeLookups = ['.', '..', '../..', '../../..', '../../../..'];
  for (const configFile of ['./config/deploy.yaml', './config/deploy.template.yaml']) {
    for (const base of baseDirs) {
      for (const rel of relativeLookups) {
        const candidate = path.resolve(base, rel);
        if (fs.existsSync(path.join(candidate, configFile))) {
          return candidate.endsWith(sep) ? candidate : candidate + sep;
        }
      }
    }
  }

  // Fallback to ancestor scan
  const fg = require('fast-glob');
  let appAbsPath = process.cwd();
  if (isMacintosh && import.meta.env.PROD) {
    appAbsPath = app?.getAppPath() || process.execPath;
  }

  while (fs.existsSync(appAbsPath) && fs.lstatSync(appAbsPath).isFile()) {
    appAbsPath = appAbsPath.split(sep).slice(0, -1).join(sep);
  }

  let alasABSPath = '';
  let hasRootName = false;
  if (typeof rootName === 'string') {
    hasRootName = appAbsPath.includes(rootName);
  } else if (Array.isArray(rootName)) {
    hasRootName = rootName.some(item =>
      appAbsPath.toLocaleLowerCase().includes(item.toLocaleLowerCase()),
    );
  }

  let step = hasRootName ? 6 : 4;
  const appAbsPathArr = appAbsPath.split(sep);
  while (step > 0 && appAbsPathArr.length > 0 && !alasABSPath) {
    const cwd = appAbsPathArr.join(sep);
    if (cwd) {
      const entries = fg.sync(files, {
        dot: true,
        cwd,
        ignore: ['**/toolkit/**', '**/node_modules/**', '**/.venv/**'],
      });
      if (entries.length > 0) {
        alasABSPath = cwd;
        break;
      }
    }
    step--;
    appAbsPathArr.pop();
  }

  const resolved = alasABSPath || process.cwd();
  return resolved.endsWith(sep) ? resolved : resolved + sep;
};

export default getAlasABSPath;
