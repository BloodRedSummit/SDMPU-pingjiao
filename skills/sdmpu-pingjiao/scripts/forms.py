import re
from decimal import Decimal
import unicodedata

def require(ok, message):
    if not ok:
        raise ValueError(message)

def clean(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC",text))

def best(options):
    parsed=[]
    for i,text in enumerate(options):
        m=re.fullmatch(r"([A-Z])\((\d+(?:\.\d{1,2})?)[~—–-](\d+(?:\.\d{1,2})?)分\)",clean(text))
        require(m, "未识别评分区间")
        key,lo,hi=m.groups()
        require(Decimal(lo)<=Decimal(hi)<=100,"区间不合法")
        parsed.append((Decimal(hi),key,i))
    require(len(parsed)>=2 and len({x[1] for x in parsed})==len(parsed),"选项缺失或重复")
    top,key,i=max(parsed)
    require(sum(x[0]==top for x in parsed)==1,"最高分不唯一")
    return i,key,format(top,'.2f')

def visible(p,text):
    return p.get_by_text(text,exact=True).filter(visible=True)

def fill(p,course,teacher=None,comment=None):
    visible(p,'提交').wait_for()
    p.locator("textarea:visible").wait_for()
    p.locator(".mint-indicator:visible").wait_for(state='hidden')
    p.locator("input.mint-field-core:visible").nth(7 if teacher else 0).wait_for()
    p.wait_for_timeout(350)
    require(visible(p,course).count()==1,'课程不符')
    scores=p.locator("input.mint-field-core:visible")
    memo=p.locator("textarea:visible")
    groups=p.locator(".mint-radiolist:visible")
    require(memo.count()==1 and memo.input_value()=='','意见框已有内容或缺失')
    plan=[]
    if teacher:
        require(clean(p.locator(".lesson-info .info:visible").inner_text())==clean("教师："+teacher),"教师不符")
        items=p.locator(".evaluation:visible")
        require(items.count()==9 and groups.count()==scores.count()==8 and
                clean(items.last.inner_text()).startswith('9.意见和建议'),"教师表结构有变")
        for j in range(8):
            row=items.nth(j)
            labels=row.locator(".mint-radiolist-label:visible")
            index,key,val=best(labels.all_inner_texts())
            plan.append((labels.nth(index),row.locator("input.mint-field-core:visible"),key,val))
        require(sum(Decimal(item[3]) for item in plan)==100,"分值合计不等于100")
        comment=''
    else:
        body=clean(p.locator("body").inner_text())
        require('非常满意:A' in body and '满分100分' in body and '3.对该课程的意见和建议' in body and
                groups.count()==scores.count()==1,"课程表结构有变")
        require(isinstance(comment,str) and len(clean(comment))>=20,"课程评语不足20字")
        label=groups.locator('.mint-radiolist-label').filter(has_text=re.compile(r'^\s*A\s*$'))
        require(label.count()==1,'满意度选项不唯一')
        plan.append((label,scores,'A','100.00'))
    for label,field,key,val in plan:
        label.click()
        field.fill(val)
        field.blur()
    if comment:
        memo.fill(comment)
        memo.blur()
    p.wait_for_timeout(250)
    for label,field,key,val in plan:
        require(label.locator('input[type=radio]').is_checked() and field.input_value()==val,'选项或分数回读失败')
    require(memo.input_value()==comment,'意见回读失败')
    return [key+val for _,_,key,val in plan]
