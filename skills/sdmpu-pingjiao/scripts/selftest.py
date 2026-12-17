"""Only local HTML. No account, login or external requests."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
import workflow as w
from forms import best

def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('应该停止')

assert best(['A(0-8分)','B（8.00-10.00分）'])==(1,'B','10.00')
rejected(lambda:best(['A(0-8分)','B(0-8分)']))
rejected(lambda:best(['A(0-8分)','B']))
html="""<!doctype html><html lang="zh"><meta charset="utf-8"><body><script>
let saved=[], courseDone=false, calls=0, phase='', t='';
const data={'甲课':['甲','甲'],'乙课':['甲','乙']};
function list(tab='未评教'){
  phase=tab;
  let content='';
  for (const [course,ts] of Object.entries(data)) {
    const isCourse=tab==='课程评价', selected=ts.filter(x=>saved.includes(x)===(tab==='已评教'));
    const ok=course==='甲课'||courseDone;
    if(!isCourse&&!selected.length)continue;
    content+='<div class="list"><b class="class-name" onclick="expand(this)">'+course+'</b>'+
    (isCourse?'<span class="'+(ok?'rightsuccess':'right')+'">'+(ok?'已评价':'未评价')+'</span>':
     '<div hidden class="teacherList">'+selected.map(x=>'<label class="el-radio" onclick="openForm(this)"><input type="radio" value="'+x+'"><span>'+x+'</span></label>').join('')+'</div>')+'</div>';
  }
  document.body.innerHTML='<h2>模拟学期评教</h2>'+['未评教','已评教','课程评价'].map(x=>'<button onclick="list(this.innerText)" class="mint-tab-item '+(tab===x?'is-selected':'')+'">'+x+'</button>').join('')+(content||'<div>暂时木有内容哇~~</div>');
}
function expand(el){if(phase==='课程评价')paper(el.innerText,'');else el.nextElementSibling.hidden=false}
function openForm(el){paper(el.closest('.list').querySelector('b').innerText,el.innerText.trim())}
function paper(course,teacher){
 t=teacher;
 let ui='<h3>'+course+'</h3>'+(t?'<div class="lesson-info"><div class="info">教师：'+t+'</div></div>':'非常满意:A 满分100分');
 for(const [i,n] of (t?[10,5,15,15,15,10,15,15]:[100]).entries()){
   ui+='<div class="evaluation"><div class="mint-radiolist">'+(t?['B(0-1分)','A(1-'+n+'分)']:['A','B']).map(v=>'<label class="mint-radiolist-label"><input type="radio" name="r'+i+'">'+v+'</label>').join('')+'</div><input type="text" class="mint-field-core"></div>';
 }
 document.body.innerHTML=ui+'<div class="evaluation">'+(t?'9.意见和建议':'3.对该课程的意见和建议')+'<textarea></textarea></div><button onclick="save()">提交</button>'
}
function save(){
 calls++;
 let correct=[...document.querySelectorAll(':checked')].every(x=>x.parentElement.innerText.trim().startsWith('A'));
 let scores=[...document.querySelectorAll('.mint-field-core')].map(x=>x.value).join(',');
 let note=document.querySelector('textarea').value;
 if(!correct||scores!==(t?'10.00,5.00,15.00,15.00,15.00,10.00,15.00,15.00':'100.00')||(t?note!=='':note.length<20))throw Error();
 if(t)saved.push(t);else courseDone=true;
 document.body.innerHTML='<div class="mint-msgbox-message">保存成功!</div><button class="mint-msgbox-confirm" onclick="list(phase)">确定</button>';
}
list();
</script></body></html>"""
with sync_playwright() as pw:
    from runtime import launch_browser
    b=launch_browser(pw,'auto')
    p=b.new_page()
    p.route('**/*',lambda r:r.abort())
    p.set_default_timeout(3000)
    p.set_content(html)
    p.wait_for_timeout=lambda ms:None
    initial=w.inventory(p,None)
    assert len(initial[1])==3
    rejected(lambda:w.run_all(p,initial,{},None))
    assert p.evaluate('calls')==0
    # 模拟首份已由网站保存，浏览器还没处理成功提示便中断。
    comments={'乙课':'课程注重基本概念之间的联系，内容条理清楚，有助于加深对学科知识的理解。'}
    real_submit=w.submit
    def interrupted(page):
        w.visible(page,'提交').click()
        raise ValueError('反馈中断')
    w.submit=interrupted
    rejected(lambda:w.run_all(p,initial,comments,None))
    assert p.evaluate('calls')==1
    w.submit=real_submit
    p.evaluate('list()')
    resumed=w.inventory(p,None)
    assert len(resumed[1])==1 and len(resumed[2])==2
    w.run_all(p,resumed,comments,None)
    assert p.evaluate('calls')==3
    w.run_all(p,w.inventory(p,None),{},None)
    assert p.evaluate('calls')==3
    b.close()
print('PASS')
