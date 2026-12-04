if (process.env.VITE_APP_VERSION === undefined) {
  process.env.VITE_APP_VERSION = '0.1.1';
}

/**
 * @type {import('electron-builder').Configuration}
 * @see https://www.electron.build/configuration/configuration
 */
const config = {
  appId: 'com.mskkjxjs.qqspeedautoscript',
  productName: 'QQSpeedAutoScript',
  directories: {
    output: 'dist',
    buildResources: 'buildResources',
  },
  files: ['packages/**/dist/**'],
  extraMetadata: {
    version: process.env.VITE_APP_VERSION,
  },
  win: {
    target: 'dir',
    icon: 'buildResources/icon.ico',
  },
};

module.exports = config;
