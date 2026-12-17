"""Prepare local dependencies. No student credentials or site access required."""
import os
from pathlib import Path
import subprocess
import sys
import venv
from importlib.metadata import version, PackageNotFoundError

HERE = Path(__file__).resolve().parent
ENV = Path.home()/'.cache'/'sdmpu-pingjiao'/f'py{sys.version_info.major}{sys.version_info.minor}'
PYTHON = ENV/('Scripts/python.exe' if os.name=='nt' else 'bin/python')

def ready():
    try:
        major,minor=map(int,version('playwright').split('.')[:2])
        return major==1 and minor>=51
    except (PackageNotFoundError,ValueError):
        return False

def setup():
    if sys.version_info < (3,10):
        sys.exit('需要 Python 3.10 或更高版本。')
    os.environ.pop('PJ_PASSWORD',None)
    os.environ.pop('PJ_STUDENT_ID',None)
    if not ready():
        if not PYTHON.exists():
            venv.create(ENV,with_pip=True)
        subprocess.run([str(PYTHON),'-m','pip','install','-r',str(HERE/'requirements.txt')],check=True)
        if Path(sys.executable)==PYTHON:
            sys.exit('请检查 Playwright 版本。')
        subprocess.run([str(PYTHON),'-B',__file__],check=True)
        return
    from playwright.sync_api import sync_playwright
    from runtime import launch_browser
    with sync_playwright() as pw:
        try:
            browser=launch_browser(pw,'auto')
        except RuntimeError:
            subprocess.run([sys.executable,'-m','playwright','install','chromium'],check=True)
            browser=launch_browser(pw,'chromium')
        browser.close()
    print('环境可用。后续请用以下 Python 运行技能脚本。')
    print(sys.executable)
    subprocess.run([sys.executable,'-B',str(HERE/'selftest.py')],check=True)

if __name__=='__main__':
    setup()
