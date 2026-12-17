"""Choose a local browser without sharing the user's persistent profile."""
from playwright.sync_api import Error

def launch_browser(pw, browser):
    choices = ('chrome', 'msedge', 'chromium') if browser == 'auto' else (browser,)
    for channel in choices:
        try:
            return pw.chromium.launch(
                channel=None if channel == 'chromium' else channel,
                headless=True, args=['--no-proxy-server'])
        except Error:
            continue
    raise RuntimeError('没有可启动的浏览器。请运行 python -B scripts/setup.py 或检查系统浏览器和运行权限。')
