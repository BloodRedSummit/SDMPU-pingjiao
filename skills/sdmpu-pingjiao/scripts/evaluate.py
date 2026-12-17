"""One student session. Read-only unless --submit-all is explicit."""
import argparse
from getpass import getpass
import json
import os
from pathlib import Path
import re
import sys

from playwright.sync_api import sync_playwright, Error
from forms import visible, require
from workflow import inventory, run_all
from runtime import launch_browser

BASE='http://211.87.241.44:8080/'
ALLOWED=(BASE,'http://211.87.241.44:8089/')

def login(browser,student,password):
    require(student.isascii() and student.isdigit() and password,'请输入有效学号和密码')
    p=browser.new_page(viewport={'width':430,'height':900},locale='zh-CN',service_workers='block')
    p.set_default_timeout(12000)
    p.route("**/*",lambda r:r.continue_() if r.request.url.startswith(ALLOWED) else r.abort())
    p.goto(BASE+'pj-mobile/#/?role=1')
    require(p.url.startswith(BASE+'pj-mobile/'),'登录入口变化')
    p.get_by_placeholder('请输入学号').fill(student)
    p.get_by_placeholder('请输入密码').fill(password)
    p.get_by_text(re.compile(r'^登\s*录$')).click()
    visible(p,'学生评教').click()
    visible(p,'未评教').wait_for()
    return p

def main():
    a=argparse.ArgumentParser(description="学生评教。默认只读，网站仅通过 HTTP 验证，建议仅在可信网络下使用。")
    a.add_argument('--submit-all',action='store_true',help='正式提交本学期全部待评教师和课程')
    a.add_argument('--term',help='正式提交必须精确匹配只读清单里的 term')
    a.add_argument('--comments',type=Path,help='UTF-8 JSON 课程名到评语的映射')
    a.add_argument('--log',type=Path,help='本地 JSONL，包含课程、分数与评语')
    a.add_argument('--browser',choices=['auto','chrome','msedge','chromium'],default='auto')
    a.add_argument('--ask-password',action='store_true',help='单独隐藏输入密码')
    args=a.parse_args()
    if args.submit_all and not args.term:
        a.error('正式提交需要 --term')
    comments=json.loads(args.comments.read_text(encoding='utf-8-sig')) if args.comments else {}
    print('该站使用 HTTP，连接未加密。模式为'+('正式提交全部待评项' if args.submit_all else '只读清点'),flush=True)
    student=os.environ.pop('PJ_STUDENT_ID',None)
    password=os.environ.pop('PJ_PASSWORD',None)
    if (not student or (args.ask_password and not password)) and not sys.stdin.isatty():
        sys.exit('请使用交互终端隐藏输入，或通过受保护的环境变量提供登录信息。')
    student=student or getpass('请输入学号（隐藏） ')
    password=password or (getpass('请输入密码（隐藏） ') if args.ask_password else student)
    with sync_playwright() as pw:
        browser=launch_browser(pw,args.browser)
        try:
            p=login(browser,student,password)
            baseline=inventory(p,args.log)
            if args.submit_all:
                require(args.term==baseline[0],'学期不匹配，停止提交')
                run_all(p,baseline,comments,args.log)
        finally:
            browser.close()

if __name__=='__main__':
    try:
        main()
    except (Error,OSError,ValueError,RuntimeError) as e:
        print(str(e) if type(e) in (ValueError,RuntimeError) else type(e).__name__+'，请检查文件、浏览器、登录和网络。',file=sys.stderr)
        sys.exit('已停止。若提交状态不明，先只读核对，勿直接重试。')
