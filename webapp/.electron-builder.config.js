/**
 * But currently electron-builder doesn't support ESM configs
 * @see https://github.com/develar/read-config-file/issues/10
 */

/**
 * @type {() => import('electron-builder').Configuration}
 * @see https://www.electron.build/configuration/configuration
 */
module.exports = async function () {
  const {getVersion} = await import('./version/getVersion.mjs');

  return {
    appId: 'com.mskkjxjs.qqspeedautoscript',
    productName: 'QQSpeedAutoScript',
    directories: {
      output: 'dist',
      buildResources: 'buildResources',
    },
    files: ['packages/**/dist/**'],
    extraMetadata: {
      version: getVersion() || '0.1.0',
    },
    win: {
      target: 'dir',
      icon: 'buildResources/icon.ico',
    },
    // Specify linux target just for disabling snap compilation
    linux: {
      target: 'deb',
    },
  };
};
