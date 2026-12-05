import hashlib
import json
import os
import re
import shutil
import tempfile

from deploy.Windows.config import DeployConfig
from deploy.Windows.logger import Progress, logger


def _read_asar_version(asar_path: str) -> str:
    """
    Read the embedded package.json version from an Electron app.asar archive
    without requiring external dependencies.
    """
    try:
        with open(asar_path, 'rb') as f:
            raw = f.read()
        # Look for package.json block matching our app name
        for pat in (
            rb'"name"\s*:\s*"qqspeed-auto-script"[^}]{0,300}"version"\s*:\s*"([^"]+)"',
            rb'"version"\s*:\s*"([^"]+)"[^}]{0,300}"name"\s*:\s*"qqspeed-auto-script"',
        ):
            m = re.search(pat, raw)
            if m:
                return m.group(1).decode('utf-8', errors='ignore')
    except OSError as e:
        logger.warning(f'Failed to inspect {asar_path}: {e}')
    return ''


def _read_repo_webapp_version(folder: str) -> str:
    pkg_path = os.path.join(folder, 'webapp', 'package.json')
    try:
        with open(pkg_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return str(data.get('version', '')).strip()
    except Exception as e:
        logger.info(f'Cannot read webapp/package.json version: {e}')
        return ''


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest().lower()


class AppManager(DeployConfig):
    def _requests_proxies(self):
        if self.GitProxy:
            return {'http': self.GitProxy, 'https': self.GitProxy}
        return None

    def _github_repo_slug(self) -> str:
        repo = str(self.Repository or '').strip()
        if repo.endswith('.git'):
            repo = repo[:-4]
        m = re.search(r'github\.com[:/]([^/]+/[^/]+)', repo)
        if m:
            return m.group(1)
        return 'mskkjxjs/QQSpeedAutoScript'

    def app_asar_update_from_release(self, folder, path='./toolkit/WebApp/resources/app.asar') -> bool:
        """
        Compare installed Electron app.asar version against webapp/package.json.
        If newer, download standalone `app.asar` (+ optional `app.asar.sha256`) from
        GitHub Release `v<version>` and replace (or stage as `app.asar.new` if locked).
        """
        source = os.path.abspath(os.path.join(folder, path))
        staged = source + '.new'

        if not os.path.exists(source):
            logger.info(f'{source} not exists, skip app.asar update')
            return False

        target_ver = _read_repo_webapp_version(folder)
        if not target_ver:
            logger.info('Target webapp version unknown, skip app.asar update')
            return False

        current_ver = _read_asar_version(source)
        logger.info(f'Electron app.asar version: current={current_ver or "unknown"}, target={target_ver}')
        if current_ver == target_ver:
            if os.path.exists(staged):
                try:
                    os.remove(staged)
                except OSError:
                    pass
            logger.info('app.asar is already up to date')
            return False

        # If already staged with matching version, try to apply it right away
        if os.path.exists(staged) and _read_asar_version(staged) == target_ver:
            logger.info(f'Found staged app.asar for v{target_ver}, attempting to apply')
            return self._apply_staged_asar(staged, source, target_ver)

        try:
            import requests
        except ImportError:
            logger.warning('requests not available, skip app.asar update')
            return False

        slug = self._github_repo_slug()
        base_url = f'https://github.com/{slug}/releases/download/v{target_ver}'
        asar_url = f'{base_url}/app.asar'
        sha_url = f'{base_url}/app.asar.sha256'
        proxies = self._requests_proxies()
        verify = bool(self.SSLVerify)

        expected_sha = ''
        try:
            r_sha = requests.get(sha_url, proxies=proxies, verify=verify, timeout=15)
            if r_sha.status_code == 200:
                expected_sha = r_sha.text.strip().split()[0].lower()
        except Exception as e:
            logger.info(f'Optional app.asar.sha256 fetch skipped: {e}')

        logger.info(f'Downloading Electron desktop update: {asar_url}')
        tmp_path = None
        try:
            with requests.get(asar_url, proxies=proxies, verify=verify, stream=True, timeout=60) as resp:
                if resp.status_code != 200:
                    logger.warning(f'app.asar download returned HTTP {resp.status_code}, skip update')
                    return False
                fd, tmp_path = tempfile.mkstemp(prefix='app_asar_', suffix='.tmp', dir=os.path.dirname(source))
                with os.fdopen(fd, 'wb') as out:
                    for chunk in resp.iter_content(chunk_size=1024 * 512):
                        if chunk:
                            out.write(chunk)

            if expected_sha:
                actual_sha = _sha256_file(tmp_path)
                if actual_sha != expected_sha:
                    logger.warning(f'app.asar SHA256 mismatch: expected {expected_sha}, got {actual_sha}')
                    os.remove(tmp_path)
                    return False
                logger.info(f'app.asar SHA256 verified: {actual_sha[:16]}...')

            os.replace(tmp_path, staged)
            tmp_path = None
        except Exception as e:
            logger.warning(f'Failed to download app.asar (network/proxy issue): {e}')
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            return False

        return self._apply_staged_asar(staged, source, target_ver)

    @staticmethod
    def _apply_staged_asar(staged: str, source: str, target_ver: str) -> bool:
        try:
            # On Windows, Electron may hold a handle on app.asar while running.
            # Try replacing directly first; if locked, leave `app.asar.new` for Launcher.exe on next start.
            os.replace(staged, source)
            # Keyword "Update app.asar" is checked by Electron CoreService to relaunch automatically
            logger.info(f'Update app.asar -> v{target_ver} ({source})')
            return True
        except PermissionError:
            try:
                old_bak = source + '.old'
                if os.path.exists(old_bak):
                    os.remove(old_bak)
                os.rename(source, old_bak)
                os.replace(staged, source)
                logger.info(f'Update app.asar -> v{target_ver} ({source})')
                return True
            except OSError:
                logger.info(
                    f'Downloaded app.asar v{target_ver} to {staged}; '
                    f'current app.asar is in use and will apply automatically on next launch.'
                )
                return False
        except OSError as e:
            logger.warning(f'Failed to replace app.asar: {e}')
            return False

    def app_update(self):
        logger.hr('Update app', 0)

        if not self.AppAsarUpdate:
            logger.info('AppAsarUpdate is disabled, skip')
            Progress.UpdateAlasApp()
            return False

        updated = self.app_asar_update_from_release(os.getcwd())
        Progress.UpdateAlasApp()
        return updated
