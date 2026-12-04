import {createMainWindow} from '/@/createMainWindow';
import {addIpcMainListener} from '/@/addIpcMainListener';
import {CoreService} from '/@/coreService';
import logger from '/@/logger';
import {app, nativeImage, Tray} from 'electron';
import {join} from 'node:path';
import {isMacintosh} from '@common/utils';
export const createApp = async () => {
  logger.info('-----createApp-----');
  logger.info('-----createMainWindow-----');
  const mainWindow = await createMainWindow();
  const coreService = new CoreService({mainWindow});

  // Hide menu
  const {Menu} = require('electron');
  Menu.setApplicationMenu(null);
  const icon = nativeImage.createFromPath(join(__dirname, './icon.png'));
  const dockerIcon = icon.resize({width: 16, height: 16});
  // Tray
  const tray = new Tray(isMacintosh ? dockerIcon : icon);
  const contextMenu = Menu.buildFromTemplate([
    {
      label: '显示主界面 / Show',
      click: function () {
        if (mainWindow?.isMinimized()) mainWindow?.restore();
        mainWindow?.show();
        mainWindow?.focus();
      },
    },
    {
      label: '隐藏到托盘 / Hide',
      click: function () {
        mainWindow?.hide();
      },
    },
    {
      label: '退出 / Exit',
      click: function () {
        let exited = false;
        const done = () => {
          if (exited) return;
          exited = true;
          app.exit(0);
        };
        coreService.kill(() => {
          logger.info('kill coreService');
          done();
        });
        setTimeout(done, 1500);
      },
    },
  ]);
  tray.setToolTip('QQSpeedAutoScript');
  tray.setContextMenu(contextMenu);
  tray.on('click', () => {
    if (mainWindow?.isVisible()) {
      if (mainWindow?.isMinimized()) {
        mainWindow?.restore();
        mainWindow?.show();
        mainWindow?.focus();
      } else {
        mainWindow?.hide();
      }
    } else {
      mainWindow?.show();
      mainWindow?.focus();
    }
  });
  tray.on('right-click', () => {
    tray.popUpContextMenu(contextMenu);
  });

  app.on('before-quit', () => {
    coreService.isClosing = true;
  });

  await addIpcMainListener(mainWindow, coreService);
  return {
    mainWindow,
    coreService,
  };
};
