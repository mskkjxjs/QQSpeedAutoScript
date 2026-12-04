"""
This file stores server and package definitions for QQ Speed Mobile (QQ飞车手游).
Use 'import module.config.server as server' to import, don't use 'from xxx import xxx'.
"""
lang = 'cn'
server = 'CN-Official'

VALID_LANG = ['cn']
VALID_SERVER = {
    'CN-Official': 'com.tencent.tmgp.speedmobile',
}
VALID_PACKAGE = set(list(VALID_SERVER.values()))
VALID_CLOUD_SERVER = {}
VALID_CLOUD_PACKAGE = set()

DICT_PACKAGE_TO_ACTIVITY = {
    'com.tencent.tmgp.speedmobile': 'com.tencent.gcloud.msdk.core.policy.MSDKPolicyActivity',
}


def set_lang(lang_: str):
    """
    Change language and this will affect globally,
    including assets and language specific methods.
    """
    global lang
    lang = lang_

    from module.base.resource import release_resources
    release_resources()


def to_server(package_or_server: str, before: str = '') -> str:
    """
    Convert package/server to server.
    """
    for key, value in VALID_SERVER.items():
        if value == package_or_server:
            return key
        if key == package_or_server:
            return key
    for key, value in VALID_CLOUD_SERVER.items():
        if value == package_or_server:
            return key
        if key == package_or_server:
            return key

    raise ValueError(f'Package invalid: {package_or_server}')


def to_package(package_or_server: str, is_cloud=False) -> str:
    """
    Convert package/server to package.
    """
    if is_cloud:
        for key, value in VALID_CLOUD_SERVER.items():
            if value == package_or_server:
                return value
            if key == package_or_server:
                return value
    else:
        for key, value in VALID_SERVER.items():
            if value == package_or_server:
                return value
            if key == package_or_server:
                return value

    raise ValueError(f'Server invalid: {package_or_server}')
