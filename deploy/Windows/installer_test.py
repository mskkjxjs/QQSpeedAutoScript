import time

from deploy.Windows.logger import logger

output = r"""
Process: [ 0% ]
./toolkit/Lib/site-packages/requests/sessions.py trust_env already patched
./toolkit/Lib/site-packages/pip/_vendor/requests/sessions.py trust_env already patched
./toolkit/Lib/site-packages/uiautomator2/init.py minicap_urls no need to patch
./toolkit/Lib/site-packages/uiautomator2/init.py appdir already patched
./toolkit/Lib/site-packages/adbutils/mixin.py apkutils2 no need to patch
Process: [ 5% ]
==================== SHOW DEPLOY CONFIG ====================
Repository: https://github.com/mskkjxjs/QQSpeedAutoScript
Branch: main
PypiMirror: https://pypi.tuna.tsinghua.edu.cn/simple
Language: zh-CN
Rest of the configs are the same as default
Process: [ 10% ]
+---------------------------------------------------------------+
|                    UPDATE QQSPEEDAUTOSCRIPT                   |
+---------------------------------------------------------------+
==================== GIT INIT ====================
"D:/QQSpeedAutoScript/toolkit/Git/mingw64/bin/git.exe" -c safe.directory=* init
Reinitialized existing Git repository in D:/QQSpeedAutoScript/.git/
[ success ]
Process: [ 15% ]
==================== SET GIT PROXY ====================
Git config http.proxy = None
Git config https.proxy = None
Git config http.sslVerify = true
Process: [ 18% ]
==================== SET GIT REPOSITORY ====================
Git config remote "origin".url = https://github.com/mskkjxjs/QQSpeedAutoScript
Process: [ 20% ]
==================== FETCH REPOSITORY BRANCH ====================
"D:/QQSpeedAutoScript/toolkit/Git/mingw64/bin/git.exe" -c safe.directory=* fetch origin main
From https://github.com/mskkjxjs/QQSpeedAutoScript
 * branch              main    -> FETCH_HEAD
[ success ]
Process: [ 40% ]
==================== PULL REPOSITORY BRANCH ====================
"D:/QQSpeedAutoScript/toolkit/Git/mingw64/bin/git.exe" -c safe.directory=* reset --hard origin/main
HEAD is now at 0000000 Release v0.1.0
[ success ]
Process: [ 45% ]
"D:/QQSpeedAutoScript/toolkit/Git/mingw64/bin/git.exe" -c safe.directory=* checkout main
Already on 'main'
Your branch is up to date with 'origin/main'.
[ success ]
Process: [ 48% ]
==================== SHOW VERSION ====================
"D:/QQSpeedAutoScript/toolkit/Git/mingw64/bin/git.exe" -c safe.directory=* --no-pager log --no-merges -1
commit 0000000000000000000000000000000000000000 (HEAD -> main, origin/main)
Author: mskkjxjs
Date:   Fri Dec 4 12:00:00 2026 +0800

    Release v0.1.0
[ success ]
Process: [ 50% ]
+----------------------------------------------------------+
|                    KILL EXISTING ALAS                    |
+----------------------------------------------------------+
List process
Found 264 processes
Process: [ 60% ]
+-----------------------------------------------------------+
|                    UPDATE DEPENDENCIES                    |
+-----------------------------------------------------------+
All dependencies installed
Process: [ 70% ]
+--------------------------------------------------+
|                    UPDATE APP                    |
+--------------------------------------------------+
Old file: D:\AlasRelease\AzurLaneAutoScript\toolkit\WebApp\resources\app.asar
New version: 0.3.7
New file: D:\AlasRelease\AzurLaneAutoScript\toolkit\lib\site-packages\alas_webapp\app.asar
app.asar is already up to date
Process: [ 75% ]
+---------------------------------------------------------+
|                    START ADB SERVICE                    |
+---------------------------------------------------------+
==================== REPLACE ADB ====================
No need to replace
Process: [ 90% ]
==================== ADB CONNECT ====================
-------------------- ADB DEIVCES --------------------
D:/AlasRelease/AzurLaneAutoScript/toolkit/Lib/site-packages/adbutils/binaries/adb.exe devices
DataAdbDevice(serial='127.0.0.1:16384', status='device')
DataAdbDevice(serial='127.0.0.1:16480', status='device')
DataAdbDevice(serial='127.0.0.1:7555', status='device')
Process: [ 92% ]
-------------------- BRUTE FORCE CONNECT --------------------
already connected to 127.0.0.1:7555
already connected to 127.0.0.1:16384
already connected to 127.0.0.1:16480
already connected to 127.0.0.1:7555
Process: [ 98% ]
-------------------- ADB DEIVCES --------------------
D:/AlasRelease/AzurLaneAutoScript/toolkit/Lib/site-packages/adbutils/binaries/adb.exe devices
DataAdbDevice(serial='127.0.0.1:16384', status='device')
DataAdbDevice(serial='127.0.0.1:16480', status='device')
DataAdbDevice(serial='127.0.0.1:7555', status='device')
Process: [ 100% ]
中文测试，！@#nfoir
"""


def run():
    for row in output.split('\n'):
        time.sleep(0.05)
        if row:
            logger.info(row)


if __name__ == '__main__':
    run()
