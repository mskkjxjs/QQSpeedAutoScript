import {app} from 'electron';
import {ALAS_RELAUNCH_ARGV} from '@common/constant/config';

export const isRelaunch = process.argv.includes(ALAS_RELAUNCH_ARGV);

function relaunchApp() {
  if (!isRelaunch) {
    app.relaunch({args: process.argv.slice(1).concat([ALAS_RELAUNCH_ARGV])});
    app.exit(0);
  }
}

export default relaunchApp;
