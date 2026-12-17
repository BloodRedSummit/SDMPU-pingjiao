from forms import visible, require, clean, fill
from datetime import datetime
import json

def tab(p,title):
    item=visible(p,title)
    item.wait_for()
    active=p.locator('.mint-tab-item.is-selected:visible')
    if active.inner_text().strip()!=title:
        item.click()
    p.wait_for_timeout(1400)
    p.wait_for_load_state('networkidle')
    p.locator('.mint-indicator:visible').wait_for(state='hidden')
    p.locator('.class-name:visible, :text-is("暂时木有内容哇~~"):visible').first.wait_for()
    require(active.inner_text().strip()==title,'标签未切换')
    require(not p.locator('.mint-msgbox:visible').count(),'列表出现提示')
    names=[s.strip() for s in p.locator('.class-name:visible').all_inner_texts()]
    if not names:
        p.wait_for_timeout(950)
        names=[s.strip() for s in p.locator('.class-name:visible').all_inner_texts()]
        require(names or visible(p,'暂时木有内容哇~~').count()==1,'尚未加载列表')
    require(len(names)==len(set(names)) and all(names),'课程名称重复或为空')
    return names

def row(p,name):
    return p.locator('.list:visible').filter(has=visible(p,name))

def expand(p,name):
    r=row(p,name)
    labels=r.locator('.teacherList label.el-radio:visible')
    if not labels.count():
        r.locator('.class-name').click()
    labels.first.wait_for()
    pairs=labels.evaluate_all("""els=>els.map(e=>[e.innerText.trim(),e.querySelector('input').value])""")
    unique=dict(pairs)
    require(all(unique) and all(k and unique[n]==k for n,k in pairs),'同名教师标识不同或缺失')
    return list(unique)

def teachers(p,section='未评教'):
    return [(course,t) for course in tab(p,section) for t in expand(p,course)]

def courses(p):
    states={s:row(p,s).locator('.right:visible,.rightsuccess:visible').inner_text().strip() for s in tab(p,'课程评价')}
    require(all(v in ('未评价','已评价') for v in states.values()),'存在未知课程状态')
    return states

def record(log,**data):
    line=json.dumps(dict(time=datetime.now().isoformat(timespec="seconds"),**data),ensure_ascii=False)
    if log:
        with open(log,'a',encoding='utf-8') as out:
            print(line,file=out)
    print(line,flush=True)

def submit(p):
    visible(p,'提交').click()
    msg=p.locator('.mint-msgbox-message:visible')
    msg.wait_for(timeout=15000)
    require(clean(msg.inner_text())=='保存成功!','未确认保存成功，须核对列表')
    p.locator('.mint-msgbox-confirm:visible').click()
    visible(p,'未评教').wait_for(timeout=15000)
    p.wait_for_timeout(900)

def save_one(p,idx,s,t,comment,log):
    if t:
        require(t in expand(p,s),'教师不在未评教中')
        row(p,s).get_by_text(t,exact=True).filter(visible=True).first.click()
    else:
        require(row(p,s).locator('.right:visible').inner_text().strip()=='未评价','课程不在待评列表')
        row(p,s).locator('.class-name').click()
    result=fill(p,s,t,comment)
    detail=dict(item=idx,course=s,kind="教师" if t else "课程")
    record(log,**detail,state='已回读',scores=result,comment=comment)
    submit(p)
    record(log,**detail,state='保存成功')

def inventory(p,log):
    todo=teachers(p)
    term=p.locator('body').inner_text().strip().splitlines()[0].strip()
    done=teachers(p,'已评教')
    rows=sum(row(p,s).locator('.teacherList label.el-radio:visible').count() for s in dict.fromkeys(c for c,_ in done))
    statuses=courses(p)
    require(not set(todo).intersection(done),'已评与待评列表重叠')
    record(log,term=term,pending=len(todo),completed=len(done),completed_rows=rows,
           pending_courses=[s for s,v in statuses.items() if v=='未评价'],courses=statuses)
    return term,todo,done,statuses

def run_all(p,initial,comments,log):
    term,planned,done,statuses=initial
    pending=[s for s,v in statuses.items() if v=='未评价']
    require(isinstance(comments,dict) and all(isinstance(comments.get(s),str)
            and len(clean(comments[s]))>=20 for s in pending),'待评课程有评语缺失或不足20字')
    require(len({clean(comments[s]) for s in pending})==len(pending),'不同课程需分别写评语')
    current=teachers(p)
    require(set(current)==set(planned),'待评列表变化，请重新清点')
    count=0
    while current:
        course,teacher=current[0]
        count+=1
        visible(p,term).wait_for()
        save_one(p,count,course,teacher,'',log)
        new=teachers(p)
        require(set(new)<=set(current) and (course,teacher) not in new,'教师状态未更新或范围变化，停止并核对')
        current=new
    require(set(planned+done)<=set(teachers(p,'已评教')),'已评教记录不完整')
    live=courses(p)
    require(live==statuses,'课程状态已变化，请重新清点')
    for s in pending:
        visible(p,term).wait_for()
        count+=1
        save_one(p,count,s,None,comments[s],log)
        live=courses(p)
        require(live.get(s)=='已评价','课程尚未核实，停止提交')
    end,unrated,finished,final=inventory(p,log)
    require(term==end and not unrated and set(planned+done)<=set(finished) and
            set(final)==set(statuses) and all(v=='已评价' for v in final.values()),'最终列表不符')
    record(log,state='已核对全部列表',submissions=count)
