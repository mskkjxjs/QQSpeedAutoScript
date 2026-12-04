Deploy:
  Git:
    # URL of QQSpeedAutoScript repository
    Repository: {{repository}}
    # Branch of QQSpeedAutoScript
    Branch: main
    # Filepath of git executable `git.exe`
    GitExecutable: {{gitExecutable}}
    # Set git proxy
    GitProxy: null
    # Set SSL Verify
    SSLVerify: true
    # Update QQSpeedAutoScript at startup
    AutoUpdate: true
    # Whether to keep local changes during update
    KeepLocalChanges: false

  Python:
    # Filepath of python executable `python.exe`
    PythonExecutable: {{pythonExecutable}}
    # URL of pypi mirror
    PypiMirror: https://pypi.tuna.tsinghua.edu.cn/simple
    # Install dependencies at startup
    InstallDependencies: true
    # Path to requirements.txt
    RequirementsFile: requirements.txt

  Adb:
    # Filepath of ADB executable `adb.exe`
    AdbExecutable: {{adbExecutable}}
    # Whether to replace ADB
    ReplaceAdb: false
    # Brute-force connect to all available emulator instances
    AutoConnect: true
    # Re-install uiautomator2
    InstallUiautomator2: false

  Ocr:
    UseOcrServer: false
    StartOcrServer: false
    OcrServerPort: 22268
    OcrClientAddress: 127.0.0.1:22268

  Update:
    EnableReload: true
    CheckUpdateInterval: 5
    AutoRestartTime: 03:50

  Misc:
    DiscordRichPresence: false

  RemoteAccess:
    EnableRemoteAccess: false
    SSHUser: null
    SSHServer: null
    SSHExecutable: ssh

  Webui:
    WebuiHost: 127.0.0.1
    WebuiPort: 22267
    Language: {{language}}
    Theme: {{theme}}
    DpiScaling: true
    Password: null
    CDN: false
    Run: null
    WebuiSSLKey: null
    WebuiSSLCert: null
    AppAsarUpdate: false
    NoSandbox: false
    SilentStart: false
