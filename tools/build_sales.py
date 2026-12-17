"""業務版 Demo 產生器：從 unixecure-ui-kit 的 HEAD 取樣式與元件，頁面內容與虛構資料都在這支檔案裡。
用法：ESBUILD=<esbuild 路徑> python3 tools/build_sales.py [輸出資料夾]
虛構情境：銀河市政府（示範用，非真實機關），IP 一律 192.0.2.x"""
import re, os, sys, subprocess, tarfile, io, shutil, math
KIT=os.environ.get('KIT','/home/user/unixecure-ui-kit'); ES=os.environ.get('ESBUILD','esbuild')
OUT=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else os.path.abspath(os.path.join(os.path.dirname(__file__),'..','site'))
VERSION='v0.1'
def head(repo,*paths):
    t=tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',repo,'archive','HEAD',*paths])))
    return {m.name:t.extractfile(m).read().decode() for m in t.getmembers() if m.isfile()}
kit=head(KIT,'tokens.css','examples/assets')
def es(code,loader):
    return subprocess.run([ES,f'--loader={loader}','--minify-whitespace','--legal-comments=none','--charset=utf8'],input=code,capture_output=True,text=True,check=True).stdout
def rep(s,pairs,name):
    for a,b in pairs:
        if a not in s: sys.exit(f'[停] {name} 找不到：{a[:60]}')
        s=s.replace(a,b)
    return s

# ---------------- 虛構資料 ----------------
import json as _json
UNITS=['資訊處','民政處','警務處','衛生處','教育處','財政處','工務處','交通處']
SEV=[('嚴重','critical'),('高','danger'),('中','warning'),('低','success'),('資訊','info')]
SEVC={k:f'var(--{c}-500)' for k,c in SEV}
def tag(sev): c=dict(SEV)[sev]; return f'<span class="tag tag-{c}">{sev}</span>'

# ---------------- 元件小工具 ----------------
TOOLS={'table':'<i class="fa-solid fa-table-cells" title="切換表格檢視"></i>','pie':'<i class="fa-solid fa-chart-pie" title="切換圖表檢視"></i>','col':'<i class="fa-solid fa-chart-column" title="切換圖表檢視"></i>','line':'<i class="fa-solid fa-chart-line" title="切換圖表檢視"></i>','exp':'<i class="fa-solid fa-up-right-and-down-left-from-center" title="展開"></i>','more':'<i class="fa-solid fa-ellipsis-vertical" title="更多"></i>'}
def tools(*k): return '<div class="tools">'+''.join(TOOLS[x] for x in k)+'</div>'
def head_toggle(titles,gid):
    """卡片標題用 stat-toggle：第一個是目前，其餘是可切換標題"""
    items=[]
    for i,t in enumerate(titles):
        if i: items.append('<span class="stat-toggle-sep">｜</span>')
        items.append(f'<span class="stat-toggle-item{" active" if i==0 else ""}" data-panel="{gid}{i}">{t}</span>')
    return '<div class="stat-toggle" data-tab-group="%s">'%gid+''.join(items)+'</div>'
def panels(gid,bodies):
    return ''.join(f'<div class="tab-panel" data-tab-group="{gid}" data-panel-id="{gid}{i}"{"" if i==0 else " hidden"}>{b}</div>' for i,b in enumerate(bodies))
def card(span,title,tl,body,toggle=None,cls='chart-card'):
    h=toggle if toggle else f'<h3>{title}</h3>'
    return f'<div class="{cls} span-{span}"><div class="chart-head">{h}{tl}</div>{body}</div>'
def legend(items): return '<div class="inline-legend">'+''.join(f'<span><i style="background:{c}"></i>{n}</span>' for n,c in items)+'</div>'
SEVLEG=legend([(k,SEVC[k]) for k,_ in SEV])
def kpi(label,*lines,sub=None):
    ls=''.join(f'<div class="kpi-line"><span class="kpi-num {c}">{n}</span><span class="kpi-unit">{u}</span>'+(f'<span class="kpi-sub">{s}</span>' if s else '')+'</div>' for n,u,c,s in lines)
    return f'<div class="kpi"><span class="kpi-label">{label}</span>{ls}</div>'
def kpis(*k,cls=''): return f'<div class="kpi-row raised {cls}">'+''.join(k)+'</div>'
def stacked(labels,data,colors,ymax,h=168):
    cols=''
    for lb,vals in zip(labels,data):
        tot=sum(vals); segs=''.join(f'<i style="flex:{v};background:{c}"></i>' for v,c in zip(vals,colors) if v)
        cols+=f'<div class="col"><div class="stk" style="height:{tot/ymax*100:.1f}%">{segs}</div><span class="lbl">{lb}</span></div>'
    return f'<div class="chart-bars is-stacked" style="height:{h}px">{cols}</div>'
def area(series,colors,w=600,h=180,ymax=None,stack=False):
    n=len(series[0]); ymax=ymax or max(max(s) for s in series)*1.15
    out=''.join(f'<line class="grid" x1="0" y1="{h*i/4:.0f}" x2="{w}" y2="{h*i/4:.0f}"></line>' for i in range(1,4))
    for s,c in zip(series,colors):
        pts=[(w*i/(n-1),h-v/ymax*h) for i,v in enumerate(s)]
        line=' '.join(f'{x:.0f},{y:.0f}' for x,y in pts)
        out+=f'<polygon points="0,{h} {line} {w},{h}" fill="{c}" opacity=".25"></polygon><polyline points="{line}" fill="none" stroke="{c}" stroke-width="2"></polyline>'
    return f'<svg class="chart-area" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{out}</svg>'
def pie(parts,donut=True,size=132):
    acc=0; stops=[]
    tot=sum(v for _,v,_ in parts)
    for n,v,c in parts: stops.append(f'{c} {acc/tot*100:.1f}% {(acc+v)/tot*100:.1f}%'); acc+=v
    cls='chart-donut' if donut else 'pie'
    lg=''.join(f'<span class="lg"><span class="dot" style="background:{c}"></span>{n}<span class="val">{v:,}</span></span>' for n,v,c in parts)
    return f'<div class="chart-donut-wrap"><div class="{cls}" style="width:{size}px;height:{size}px;background:conic-gradient({", ".join(stops)})"></div><div class="chart-legend">{lg}</div></div>'
def table(cols,rows,widths=None,actions=False):
    cg=''
    if widths: cg='<colgroup>'+''.join(f'<col style="width:{w}">' if w else '<col>' for w in widths)+'</colgroup>'
    th=''.join(f'<th>{c} <i class="fa-solid fa-sort"></i></th>' if not c.startswith('~') else f'<th>{c[1:]}</th>' for c in cols)
    tb=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)
    return f'<div class="table cols-fixed scroll-y" style="--table-max-h:260px"><table>{cg}<thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'
def mitre():
    rows=['檔案','IP 位置','郵件群','郵件','郵件信箱','程序','註冊表','安全群組','網址','使用者']
    pat=[[3,3,3,3,0,6,10,14,0,5,0,2,0,3],[0,0,0,0,1,0,1,21,0,1,12,0,0,0],[9,9,9,9,0,3,0,3,0,3,0,0,4,9],[0,0,0,0,0,0,0,0,3,3,1,0,0,0],[2,2,2,2,0,14,0,10,0,0,0,0,3,2],[1,1,1,1,0,0,17,24,0,0,0,7,6,1],[0,0,0,0,2,0,0,3,0,5,1,5,0,0],[13,13,13,13,11,11,2,3,0,0,0,1,2,13],[4,4,4,4,0,0,1,0,0,4,0,0,0,4],[3,3,3,3,8,3,0,0,0,9,4,0,0,3]]
    cc=['var(--chart-1)','var(--chart-2)','var(--chart-3)','var(--chart-4)','var(--chart-5)','var(--chart-6)','var(--chart-7)','var(--chart-8)','var(--chart-9)','var(--chart-10)','var(--chart-11)','var(--chart-12)','var(--chart-13)','var(--chart-14)']
    g=''
    for r,p in zip(rows,pat):
        g+=f'<span class="mt-l">{r}</span>'+''.join(f'<span class="mt-c" style="background:{cc[i]}">{v}</span>' if v else '<span class="mt-c is-empty"></span>' for i,v in enumerate(p))
    tac=['偵查','資源開發','初始訪問','執行','權限維持','權限提升','防禦規避','憑證存取','探索','橫向移動','收集','命令與控制','數據滲漏','影響']
    return f'<div class="mitre">{g}</div>'+legend([(t,cc[i]) for i,t in enumerate(tac)])
def radar(labels,vals):
    n=len(labels); cx=cy=110; R=80
    pt=lambda i,r:(cx+r*math.sin(2*math.pi*i/n),cy-r*math.cos(2*math.pi*i/n))
    rings=''.join('<polygon points="'+' '.join('%.0f,%.0f'%pt(i,R*k/4) for i in range(n))+'" fill="none" stroke="var(--border-table)"/>' for k in range(1,5))
    spokes=''.join('<line x1="110" y1="110" x2="%.0f" y2="%.0f" stroke="var(--border-table)"/>'%pt(i,R) for i in range(n))
    poly=' '.join('%.0f,%.0f'%pt(i,R*v) for i,v in enumerate(vals))
    txt=''.join('<text x="%.0f" y="%.0f" text-anchor="middle" font-size="9" fill="var(--text-disable)">%s</text>'%(pt(i,R+14)[0],pt(i,R+14)[1]+3,l) for i,l in enumerate(labels))
    return f'<svg class="chart-radar" viewBox="0 0 220 220">{rings}{spokes}<polygon points="{poly}" fill="var(--chart-1)" opacity=".25"/><polygon points="{poly}" fill="none" stroke="var(--chart-1)" stroke-width="2"/>{txt}</svg>'

# ---------------- 頁面外框 ----------------
TABS=[('overview','總覽'),('alerts','警示儀表板'),('devices','裝置儀表板'),('vans','VANS 儀表板'),('risk','曝險儀表板')]
BUILT=set()
def tabbar(active):
    return '<div class="page-tabs">'+''.join(f'<a class="page-tab{" active" if k==active else ""}" href="{k}.html">{n}</a>' for k,n in TABS)+'</div>'
def chip(label,vals,cur):
    return f'<span class="chip setting" data-field="{label}">{label}：{cur} <i class="fa-solid fa-sort"></i><div class="chip-menu">'+''.join(f'<div{" class=current" if v==cur else ""}>{v}</div>' for v in vals)+'</div></span>'
def chipm(label,opts,checked=()):
    return f'<span class="chip setting" data-field="{label}">{label}{("：" + "、".join(checked)) if checked else ""} <i class="fa-solid fa-sort"></i><div class="chip-menu">'+''.join(f'<label><input type="checkbox"{" checked" if o in checked else ""}> {o}</label>' for o in opts)+'</div></span>'
def tgl(label,on):
    return f'<span class="chip tgl{" on" if on else ""}" data-field="{label}">{label}<i class="tgl-dot"></i></span>'
def filters(kind='full',cbs=(('僅顯示上架裝置',1),('包含子單位',0))):
    unit=chip('單位',['全部']+UNITS,'全部'); date=chip('日期範圍',['7 天','30 天','90 天','本年度'],'30 天')
    sc='<div class="view-toggle deselectable" style="display:none"></div>'
    cb=''.join(f'<label class="checkbox-row"><input type="checkbox"{" checked" if c else ""}> {l}</label>' for l,c in cbs)
    tg='<div class="view-toggle"><button class="btn btn-sm btn-primary">CVSS</button><button class="btn btn-sm btn-secondary">EPSS</button></div>' if kind=='score' else ''
    return f'<div class="dash-filters filter-chips">{tg}{date}{unit}{cb}<span class="spacer"></span><button class="btn btn-secondary btn-icon btn-sm" title="進階篩選" aria-label="進階篩選"><i class="fa-solid fa-filter"></i></button></div>'
PAGE_CSS='''
.dash-filters .chip.setting{background:var(--bg-default);color:var(--text-color);padding:2px var(--space-xxs);font:var(--weight-semibold) var(--text-caption2)}.dash-filters .chip.setting.open{background:var(--bg-actived);color:var(--text-color)}.dash-filters .chip.setting :is(.fa-solid,svg){font-size:8px}.dash-filters .chip.tgl{background:var(--bg-default);color:var(--text-color);padding:2px var(--space-xxs);font:var(--weight-semibold) var(--text-caption2);cursor:pointer;display:inline-flex;align-items:center;gap:var(--space-xxs)}.tgl-dot{width:12px;height:12px;border-radius:50%;box-sizing:border-box;border:1px dashed var(--text-disable);position:relative}.chip.tgl.on .tgl-dot{border:0;background:var(--text-color)}.chip.tgl.on .tgl-dot::after{content:"";position:absolute;left:4px;top:2px;width:3px;height:6px;border:solid var(--bg-default);border-width:0 1.5px 1.5px 0;transform:rotate(45deg)}
.app.is-slim{grid-template-columns:64px 1fr}.is-slim .menu-base{justify-content:center;padding:0;gap:0;cursor:pointer}.is-slim .menu-base .logo{width:auto}.is-slim .brand-text,.is-slim .menu-base .collapse,.is-slim .menu-item .label,.is-slim .menu-item .chevron,.is-slim .menu-item.child{display:none}.is-slim .menu-item{justify-content:center;padding-left:0;padding-right:0}.is-slim .menu-item :is(.fa-solid,svg):first-child{width:auto;font-size:16px}.is-slim .menu-list{overflow-x:hidden}
.content>.page-tabs{margin:calc(-1*var(--space-m)) calc(-1*var(--space-m)) var(--space-m);padding:0 var(--space-m);background:var(--bg-default);box-shadow:var(--shadow-nav)}
.content>.page-tabs .page-tab{margin-bottom:0;padding:var(--space-s) 2px}
.table.scroll-x td{white-space:nowrap}
.inline-legend{display:flex;flex-wrap:wrap;gap:var(--space-xxs) var(--space-s);font:var(--weight-regular) var(--text-caption2);color:var(--text-color);margin-top:var(--space-xs)}
.inline-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px}
.chart-bars.is-stacked .stk{width:100%;display:flex;flex-direction:column-reverse;border-radius:2px 2px 0 0;overflow:hidden}
.pie{border-radius:50%;flex-shrink:0}
.mitre{display:grid;grid-template-columns:72px repeat(14,minmax(0,1fr));gap:3px;align-items:center}
.mitre .mt-l{font:var(--weight-regular) var(--text-cap3);text-align:right;padding-right:var(--space-xs);color:var(--text-color)}
.mitre .mt-c{height:20px;border-radius:2px;color:var(--bg-default);font:var(--weight-semibold) var(--text-cap3);display:flex;align-items:center;justify-content:center}
.mitre .mt-c.is-empty{background:var(--bg-hover)}
.chart-radar{width:100%;max-height:260px;display:block;margin:0 auto}
.kpi .kpi-line + .kpi-line{margin-top:0}
.kpi{justify-content:space-between}.brand-logo{display:block;height:32px;width:auto}.sidebar .logo{gap:var(--space-xs)}.brand-text{font:var(--weight-semibold) 24px/32px var(--font-family,inherit);color:#fff;letter-spacing:.5px}.nav>.page-tabs{margin:0;padding:0;background:none;box-shadow:none;height:52px;align-items:stretch;border:0}.nav>.page-tabs .page-tab{padding:0 var(--space-s);display:flex;align-items:center}.sidebar .brand{display:none}.dash-filters .input-native{width:200px;flex:none}.sidebar .logo{display:flex;align-items:center;width:auto;height:auto;font-size:0}
.kpi-row.raised>.kpi{box-shadow:none}.chart-card,.card{min-width:0;overflow:hidden}.chart-bars{min-width:0}.chart-bars .col{min-width:0}.chart-bars .col .lbl{font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:clip;max-width:100%}.chart-bars{gap:var(--space-xxs)}
.menu-item.grp .chevron{transition:transform .15s}.menu-item.grp:not(.is-open) .chevron{transform:rotate(180deg)}
.kpi-row.is-wrap{flex-wrap:wrap}
.dash-note{font:var(--weight-regular) var(--text-caption2);color:var(--text-disable)}
.menu-item:not(a){opacity:.45;cursor:not-allowed}
.drawer .table td,.drawer .table th{white-space:nowrap}
'''
MENU='''[
{icon:'fa-chart-line',label:'資產狀態總覽',page:'dashboard',href:'overview.html'},
{icon:'fa-bell',label:'資安通報',page:'incident',href:'incident-list.html'},
{icon:'fa-file-lines',label:'報表專區',page:'report',href:'report.html'},
{icon:'fa-box-archive',label:'資訊資產管理',chevron:'up'},
{child:true,label:'裝置列表',page:'devlist',href:'device-list.html'},{child:true,label:'警示列表',page:'alertlist',href:'alert-list.html'},{child:true,label:'軟體列表',page:'swlist',href:'software-list.html'},{child:true,label:'安全性更新紀錄',page:'mslist',href:'ms-update-list.html'},{child:true,label:'CVE 列表',page:'cvelist',href:'cve-list.html'},
{icon:'fa-shield-halved',label:'VANS 管理',chevron:'down'},
{child:true,label:'風險報告',page:'vansreport',href:'vans-report.html'},{child:true,label:'VANS 設定',page:'vansset',href:'vans-settings.html'},{child:true,label:'通知設定',page:'vansnotify',href:'vans-notify.html'},{child:true,label:'介接日誌',page:'vanslog',href:'vans-log.html'},
{icon:'fa-gear',label:'系統管理',chevron:'down'},
{child:true,label:'組織管理',page:'org',href:'org.html'},{child:true,label:'群組管理',page:'group',href:'group.html'},{child:true,label:'重設密碼',page:'resetpw',href:'reset-password.html'},{child:true,label:'修改個人資料',page:'profile',href:'profile.html'},{child:true,label:'人員基本資料管理',page:'staff',href:'staff.html'},{child:true,label:'操作紀錄',page:'oplog',href:'op-log.html'},{child:true,label:'系統健康狀態檢查',page:'health',href:'system-health.html'},{child:true,label:'關於本系統',page:'about',href:'about.html'}]'''
LOGO_HTML='<img class="brand-logo" src="../assets/raven-mark.svg" alt=""><span class="brand-text">RAVEN</span>'
def page(key,title,body,extra_css='',extra_js='',after='',pg='dashboard',crumbs=None,tabs=True):
    BUILT.add(key); crumbs=crumbs if crumbs is not None else ([] if tabs else ['資產狀態總覽'])
    return f'''<!DOCTYPE html>
<html lang="zh-Hant" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RAVEN｜{title}</title>
<link rel="stylesheet" href="../assets/tokens.css">
<link rel="stylesheet" href="../assets/kit.css">
<script src="https://kit.fontawesome.com/ad292225f2.js" crossorigin="anonymous"></script>
<style>{PAGE_CSS}{EXTRA_CSS}{CSS_RISK_TOP}{extra_css}</style>
</head>
<body data-page="{pg}">
<main class="content" hidden>
{tabbar(key) if tabs else ''}
{body}
</main>
{after}
<script>window.uiShell={{brand:'',logo:{LOGO_HTML!r},menu:{MENU},pages:{{{pg}:{{crumbs:{crumbs!r}}}}},footer:{{left:'RAVEN 示範版 {VERSION}　智慧資安科技股份有限公司 © 2026',showTime:true}}}};</script>
<script src="../assets/shell.js"></script>
<script src="../assets/kit.js"></script>
<script>(function(){{var bar=document.querySelector('.dash-filters');if(!bar)return;var UN={UNITS_JSON};
var DW={{'7 天':.25,'30 天':1,'90 天':2.5,'本年度':5,'1 個月':.3,'3 個月':.65,'6 個月':1,'1 年':1.8}};
function chipVal(f){{var c=bar.querySelector('.chip.setting[data-field="'+f+'"]');if(!c)return null;var t=c.firstChild.nodeValue;return t.slice(t.indexOf('：')+1).trim()}}
var d0=DW[chipVal('資料日期範圍')]||1;
function num(t){{return /^[\\d,]+$/.test(t.trim())?parseInt(t.replace(/,/g,''),10):null}}
function fmt(n){{return n.toLocaleString('en-US')}}
var nodes=[];[].forEach.call(document.querySelectorAll('.kpi-num,.chart-donut-wrap .val,.legend .val'),function(e){{if(e.children.length)return;nodes.push([e,e.textContent])}});
function sc(t,f,whole){{if(whole){{var n=num(t);return n===null?t:fmt(Math.round(n*f))}}return t.replace(/(^|[^\\d.,])(\\d[\\d,]*)(?![\\d.,%])/g,function(m,a,b){{return a+fmt(Math.round(parseInt(b.replace(/,/g,''),10)*f))}})}}
function tog(){{var f=1;[].forEach.call(bar.querySelectorAll('.view-toggle .btn-primary,.view-toggle .active,.view-toggle .is-active'),function(b){{var t=b.textContent.trim();if(t=='EPSS')f*=.6;if(t=='CVSS'&&bar.textContent.indexOf('綜合指標')>-1)f*=.85}});return f}}
function sel(f){{if(f=='單位'){{var v=chipVal('單位');return v&&v!='全部'?[v]:[]}}var c=bar.querySelector('.chip.setting[data-field="'+f+'"]');return c?[].map.call(c.querySelectorAll('.chip-menu input:checked'),function(i){{return i.parentNode.textContent.trim()}}):[]}}
function run(){{var d=(DW[chipVal('資料日期範圍')]||1)/d0,us=sel('單位'),uf=1;if(us.length){{uf=0;us.forEach(function(n){{uf+=.25+.06*Math.max(UN.indexOf(n),0)}});uf=Math.min(uf,1)}}
var f=d*uf*tog();var sub=bar.querySelector('.chip.tgl[data-field="包含子單位"]');if(!us.length&&sub&&!sub.classList.contains('on'))f*=.85;
nodes.forEach(function(x){{x[0].textContent=sc(x[1],f,x[0].classList.contains('kpi-num')||x[0].classList.contains('val'))}});
[].forEach.call(document.querySelectorAll('.table'),function(w){{var ths=[].slice.call(w.querySelectorAll('thead th'));var k=-1;ths.forEach(function(h,i){{if(k<0&&h.textContent.trim().indexOf('單位名稱')==0)k=i}});if(k<0)return;[].forEach.call(w.querySelectorAll('tbody>tr'),function(r){{var c=r.children[k];if(!c)return;r.style.display=(!us.length||us.indexOf(c.textContent.trim())>-1)?'':'none'}})}})}}
document.addEventListener('click',function(e){{var t=e.target.closest('.dash-filters .chip.tgl');if(t){{t.classList.toggle('on');setTimeout(run,0);return}}if(e.target.closest('.dash-filters .chip-menu div,.dash-filters .chip-menu label,.dash-filters .view-toggle .btn'))setTimeout(run,0)}});
bar.addEventListener('change',function(){{setTimeout(run,0)}})}})()</script>
{chart_js()}
<script>(function(){{var vt=[].filter.call(document.querySelectorAll('.view-toggle'),function(v){{return /綜合指標/.test(v.textContent)&&/CVSS/.test(v.textContent)}})[0];if(!vt)return;var TAGS={{'嚴重':'critical','高':'danger','中':'warning','低':'success'}};
var tb=document.querySelector('.table tbody');if(!tb)return;var cells=[];[].forEach.call(tb.querySelectorAll('.tag'),function(t){{var m=/^(嚴重|高|中|低)\\s+([\\d.]+)$/.exec(t.textContent.trim());if(m)cells.push([t,t.textContent,t.className,parseFloat(m[2])])}});
var rows=[].filter.call(tb.children,function(r){{return !r.classList.contains('subrow')&&!r.classList.contains('group-row')}});var orig=rows.slice();
function lv(v){{return v>=9?'嚴重':v>=7?'高':v>=4?'中':'低'}}
function apply(cv){{cells.forEach(function(c){{var t=c[0];if(!cv){{t.textContent=c[1];t.className=c[2];return}}var v=Math.round(c[3]*.85*10)/10,l=lv(v);t.textContent=l+' '+v;t.className='tag tag-'+TAGS[l]}});
var key=function(r){{var t=r.querySelector('.tag');var m=t&&/([\\d.]+)$/.exec(t.textContent.trim());return cv&&m?parseFloat(m[1]):0}};
var list=cv?rows.slice().sort(function(a,b){{return key(b)-key(a)}}):orig;list.forEach(function(r){{var sub=r.nextElementSibling&&r.nextElementSibling.classList.contains('subrow')?r.nextElementSibling:null;tb.appendChild(r);if(sub)tb.appendChild(sub)}});
tb.style.opacity='.35';setTimeout(function(){{tb.style.transition='opacity .25s';tb.style.opacity=''}},30)}}
vt.addEventListener('click',function(e){{var b=e.target.closest('.btn');if(!b)return;if(!b.classList.contains('btn-primary')){{[].forEach.call(vt.children,function(x){{x.classList.remove('btn-primary');x.classList.add('btn-secondary')}});b.classList.remove('btn-secondary');b.classList.add('btn-primary')}}setTimeout(function(){{apply(/CVSS/.test(vt.querySelector('.btn-primary').textContent))}},0)}})}})()</script>
<script>(function(){{[].forEach.call(document.querySelectorAll('.table'),function(w){{var hs=[].slice.call(w.querySelectorAll('thead th.sticky-l'));if(!hs.length)return;var off={{}},x=0;hs.forEach(function(h){{off[h.cellIndex]=x;x+=h.getBoundingClientRect().width}});[].forEach.call(w.querySelectorAll('.sticky-l'),function(c){{c.style.left=off[c.cellIndex]+'px'}})}})}})()</script>
<script>(function(){{var K='rv_slim',app=document.querySelector('.app');if(!app)return;var mb=document.querySelector('.menu-base');
function set(v){{app.classList.toggle('is-slim',v);localStorage.setItem(K,v?'1':'')}}
[].forEach.call(document.querySelectorAll('.menu-list>.menu-item:not(.child)'),function(m){{var l=m.querySelector('.label');if(l)m.title=l.textContent}});
if(localStorage.getItem(K))set(true);
document.addEventListener('click',function(e){{var c=e.target.closest('.menu-base .collapse');if(c){{e.preventDefault();set(true);return}}
if(app.classList.contains('is-slim')){{if(e.target.closest('.menu-base')){{set(false);return}}
var m=e.target.closest('.menu-list>.menu-item:not(.child)');if(m&&m.tagName!='A'){{var n=m.nextElementSibling;if(n&&n.classList.contains('child')&&n.href){{e.stopImmediatePropagation();e.preventDefault();location.href=n.href}}}}}}}},true)}})()</script>
<script>(function(){{var K='rv_pp';function tbl(chip){{var bar=chip.closest('.toolbar,.bulk-bar,.toolbar-flow,.dash-filters')||chip.parentElement,el=bar.nextElementSibling;while(el&&!(el.classList.contains('table')||el.querySelector('.table')))el=el.nextElementSibling;return el&&(el.classList.contains('table')?el:el.querySelector('.table'))}}
function lim(chip,n){{var t=tbl(chip);if(!t)return;[].slice.call(t.querySelectorAll('tbody>tr')).filter(function(r){{return !r.classList.contains('subrow')&&!r.classList.contains('group-row')}}).forEach(function(r,i){{r.style.display=i<n?'':'none'}})}}
function chips(){{return document.querySelectorAll('.chip.setting[data-field="每頁顯示"]')}}
var n=parseInt(localStorage.getItem(K)||'',10);
if(n)chips().forEach(function(c){{var tn=c.firstChild;if(tn&&tn.nodeType==3)tn.nodeValue='每頁顯示：'+n+' 筆 ';[].forEach.call(c.querySelectorAll('.chip-menu div'),function(d){{d.classList.toggle('current',d.textContent.trim()==n+' 筆')}});lim(c,n)}});
document.addEventListener('click',function(e){{var d=e.target.closest('.chip-menu div'),c=d&&d.closest('.chip.setting[data-field="每頁顯示"]');if(c){{var v=parseInt(d.textContent,10);if(v)lim(c,v)}}}})}})()</script>
<script>(function(){{var t=document.querySelector(".content>.page-tabs"),n=document.querySelector(".nav"),b=n&&n.querySelector(".breadcrumb");if(t&&b){{b.replaceWith(t)}}}})()</script>
<script>(function(){{var G=[];document.querySelectorAll('.menu-list>.menu-item').forEach(function(el){{if(!el.classList.contains('child'))G.push({{h:el,k:[]}});else if(G.length)G[G.length-1].k.push(el)}});
G.forEach(function(g){{var h=g.h;if(!g.k.length){{if(h.tagName!='A')h.title='示範版未開放';return}}h.classList.add('grp');h.style.opacity=1;h.style.cursor='pointer';var open=g.k.some(function(k){{return k.classList.contains('current')}});function set(o){{g.k.forEach(function(k){{k.style.display=o?'':'none'}});h.classList.toggle('is-open',o)}}set(open);h.addEventListener('click',function(e){{e.preventDefault();open=!open;set(open)}})}})}})()</script>
{extra_js}
</body>
</html>
'''

# ---------------- 虛構資料（銀河市政府）----------------
import random
random.seed(7)

# 全站共用的 13 台裝置：名稱、單位、系統、CVSS、EPSS(%)、KEV、關鍵性、Agent 狀態
DEVX=[('yh-pc-0231','資訊處','Windows 11',9.8,100,'是','高','正常'),('yh-sv-0007','衛生處','Linux',8.7,99.9,'是','高','正常'),('yh-sv-0102','警務處','Windows Server 2016',7.4,88.8,'否','高','正常'),('yh-pc-0455','教育處','Windows 11',6.1,28,'是','中','正常'),('yh-pc-0788','民政處','Windows 10',5.0,55.5,'是','中','離線'),('yh-sv-0210','資訊處','Windows Server 2019',4.9,12.2,'否','中','正常'),('yh-pc-0512','工務處','Windows 11',4.3,1,'是','普','正常'),('yh-pc-0340','交通處','Windows 10',4.0,55.9,'是','普','離線'),('yh-nb-0912','財政處','macOS 14',3.9,12.1,'否','普','正常'),('yh-pc-0166','警務處','Windows 11',2.5,0,'是','普','正常'),('yh-pc-0620','民政處','Windows 10',2.0,3,'否','普','正常'),('yh-nb-0075','衛生處','macOS 14',1.2,1,'否','普','正常'),('yh-pc-0803','教育處','Windows 11',0.8,0,'否','普','正常')]
def lvl(c): return '嚴重' if c>=9.5 else '高' if c>=7 else '中' if c>=4 else '低'
def dip(n): return int(n.split('-')[-1])%200+10
ALERTN={}
HOSTS_OLD=[('yh-pc-0231','資訊處','192.0.2.31','Windows 11',14,'高'),('yh-sv-0102','警務處','192.0.2.102','Windows Server 2016',6,'低'),('yh-pc-0788','民政處','192.0.2.88','Windows 10',2,'中'),('yh-sv-0007','衛生處','192.0.2.7','Linux',32,'嚴重'),('yh-pc-0455','教育處','192.0.2.55','Windows 11',23,'高'),('yh-pc-0912','財政處','192.0.2.112','Windows Server 2019',34,'高')]
HOSTS=[(d[0],d[1],'192.0.2.%d'%dip(d[0]),d[2],[14,32,6,23,2,9,3,5,4,2,1,1,0][i],lvl(d[3])) for i,d in enumerate(DEVX)]
import random as _rr
_r=_rr.Random(20261215)
_w=[9,8,7,6,5,5,4,3]
ALERTS=[]
for _ in range(300):
    _u=_r.choices(range(8),weights=_w)[0]
    _hs=[i for i,d in enumerate(DEVX) if d[1]==UNITS[_u]] or [0]
    ALERTS.append([min(89,int(_r.expovariate(1/38))),_u,_r.choices(range(5),weights=[5,14,28,35,18])[0],_r.randrange(6),_r.choices(range(4),weights=[8,5,6,3])[0],_r.choice(_hs)])
ALERTS.sort(key=lambda a:a[0])
N30=sum(1 for a in ALERTS if a[0]<30)
ACCTS=[('資訊處','user0023@example.org',14,'高'),('民政處','svc-backup@example.org',6,'低'),('警務處','user0235@example.org',2,'中'),('衛生處','user0453@example.org',32,'嚴重'),('教育處','admin-edu@example.org',23,'高'),('財政處','user0912@example.org',34,'高')]
def dev_table(pre_cols=True):
    return table(['項','單位名稱','裝置名稱','IP','作業系統','警示數','風險等級'],[[i+1,u,n,ip,os,a,tag(s)] for i,(n,u,ip,os,a,s) in enumerate(HOSTS)],['48px','96px',None,'120px','150px','80px','96px'])
def acct_table():
    return table(['項','單位名稱','信箱名稱／編號','警示數','風險等級'],[[i+1,u,m,a,tag(s)] for i,(u,m,a,s) in enumerate(ACCTS)],['48px','96px',None,'80px','96px'])
UNITS_JSON=_json.dumps(UNITS,ensure_ascii=False)
DAYS=['11/01','11/02','11/03','11/04','11/05','11/06','11/07','11/08','11/09','11/10']
ALERT_DAY=[[1,1,0,0,0],[0,1,2,0,0],[0,0,1,0,0],[0,0,1,1,0],[0,0,0,0,2],[0,0,0,0,0],[0,3,0,0,0],[0,0,0,0,0],[0,0,2,0,0],[0,0,1,1,0]]
SEVCOL=[SEVC[k] for k,_ in SEV]
CH=[f'var(--chart-{i})' for i in range(1,16)]
def tabs_table(gid,titles,tables): return head_toggle(titles,gid),panels(gid,tables)
def dash(*rows): return '<div class="dash-grid">'+''.join(rows)+'</div>'
def ctog(span,gid,titles,tl,bodies): return card(span,'',tl,panels(gid,bodies),toggle=head_toggle(titles,gid))
def tcard(gid,titles,bodies,tl): return card(6 if False else 3,'',tl,panels(gid,bodies),toggle=head_toggle(titles,gid),cls='card')
UT=lambda: [(n,CH[i]) for i,n in enumerate(UNITS)]

def lab_filters(cbs=(('僅顯示上架裝置',1),('包含子單位',0))):
    return '<div class="dash-filters filter-chips">'+'<div class="view-toggle"><button class="btn btn-sm btn-primary">CVSS</button><button class="btn btn-sm btn-secondary">EPSS</button></div>'+chip('資料日期範圍',['7 天','30 天','90 天'],'30 天')+chip('單位',['全部']+UNITS,'全部')+''.join(tgl(l,c) for l,c in cbs)+'<span class="spacer"></span><button class="btn btn-secondary btn-icon btn-sm" title="內容篩選" aria-label="內容篩選"><i class="fa-solid fa-filter"></i></button></div>'

def wire(body,kpimap):
    for lbl,idn in kpimap:
        body=body.replace(f'<div class="kpi"><span class="kpi-label">{lbl}</span>',f'<div class="kpi" data-open="#{idn}" style="cursor:pointer"><span class="kpi-label">{lbl}</span>')
    body=re.sub(r'(<td[^>]*>)(yh-(?:pc|sv)-\d+)(</td>)',r'\1<span class="row-action detail" data-open="#devDrawer">\2</span>\3',body)
    return body
def wire_alert_names(h): return h
def ch(h,key):
    return re.sub(r'<(div|svg) class="(chart-bars is-stacked|chart-area|chart-donut-wrap)"',lambda m:f'<{m.group(1)} data-ch="{key}" class="{m.group(2)}"',h,count=1)
def chart_js():
    oss=[]
    for d in DEVX:
        if d[2] not in oss: oss.append(d[2])
    sv={'嚴重':0,'高':1,'中':2,'低':3}
    r=_rr.Random(7)
    devs=[[UNITS.index(d[1]),oss.index(d[2]),min(3,sv[lvl(d[3])]),int(d[3]**2/3*r.random()),int(d[3]*8*r.random()),int(d[3]*12*r.random()),int(d[3]*10*r.random()+3),d[7]=='離線',d[3],d[4] if False else d[4]] for d in DEVX]
    data=_json.dumps({'units':UNITS,'alerts':ALERTS,'devs':devs,'srcs':['AAD','MDO','MDE','MDI'],'cats':['探索','憑證存取','威脅管理','外流','資訊控管','初始存取'],'oss':oss},ensure_ascii=False,separators=(',',':'))
    return '<script>'+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'dash_charts.js'),encoding='utf-8').read().replace('__DATA__',data)+'</script>'
def p_overview():
    k=kpis(kpi('今日警示',('5','高風險','is-danger','總數 35')),
           kpi('總警示數',('35','高風險','is-danger','總數 3,454')),
           kpi('裝置總數',('11','高曝險','is-danger','總數 13')),
           kpi('Agent 狀態',('2','異常','is-danger','總數 13')))
    dist=card(3,'警示數量分佈',tools('table','pie','exp'),ch(stacked(DAYS,ALERT_DAY,SEVCOL,5,200),'alertday')+SEVLEG)
    trend=card(3,'警示數量趨勢圖',tools('table','exp'),ch(area([[1,2,3,2,4,1,2,3],[0,1,0,2,3,4,1,0],[1,1,2,3,1,2,2,1]],[SEVC['資訊'],SEVC['高'],SEVC['中']],h=200),'alerttrend')+SEVLEG)
    ev=[('Unfamiliar sign-in properties','214','高','初始存取','AAD Identity Protection','帳戶 1'),('External user file activity','232','低','初始存取','MDO','信箱 1'),('Unfamiliar sign-in properties','352','中','資訊控管','AAD Identity Protection','帳戶 1'),('External user file activity','923','嚴重','資訊控管','MDO','信箱 1')]
    tt=table(['項','警示名稱','事件編號','風險等級','類別','偵測來源','受影響'],[[i+1,'<span class="row-action detail" data-open="#alertDrawer2">'+a_+'</span>',b_,tag(c_),d_,e_,f_] for i,(a_,b_,c_,d_,e_,f_) in enumerate(ev)],['48px',None,'96px','96px','110px','190px','96px'])
    alist=ctog(3,'ova',['警示資料列表','受影響裝置'],tools('exp'),[dtbl(tt),dev_table()]).replace('chart-card','card',1)
    heat=card(3,'MITRE ATT&CK 攻擊技術類型',tools('exp'),mitre())
    src=card(3,'警示來源類型分布',tools('table','pie','exp'),ch(stacked(['AAD','MDO','MDE','MDI'],[[8],[5],[6],[3]],[CH[1]],9,200),'alertsrc'))
    osd=card(3,'作業系統及版本分佈',tools('table','pie','exp'),ch(pie([('MacOS Sequoia',4,CH[0]),('MacOS Golden Gate',2,CH[1]),('MacOS Sonoma',1,CH[2]),('MacOS Tahoe',2,CH[3]),('MacOS Ventura',1,CH[4]),('Windows 11',3,CH[5])],donut=False,size=160),'osdist'))
    trend=trend.replace('<div class="chart-card"','<div class="chart-card" data-open="#alertDrawer2" style="cursor:pointer"',1) if '<div class="chart-card"' in trend else trend
    osd=osd.replace('<div class="chart-donut-wrap"','<div class="chart-donut-wrap" data-open="#chartDrawer" style="cursor:pointer"',1)
    return page('overview','資產狀態總覽',wire(lab_filters()+k+dash(dist,trend,alist,heat,src,osd),[('今日警示','alertDrawer'),('總警示數','alertDrawer'),('裝置總數','kpiDev'),('Agent 狀態','kpiDev')]),'',after=risk_overlays())

LAB2_CSS='.lab2{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-xs);align-items:start}.lab2>div{display:flex;flex-direction:column;gap:var(--space-xs);min-width:0}.lab2 .kpi-row{margin:0}'
def p_alerts():
    k=kpis(kpi('今日警示',('5','高風險','is-danger','總數 35')),kpi('總警示數',('35','高風險','is-danger','總數 3,454')))
    ev=[('Unfamiliar sign-in properties','214','高','初始存取','AAD Identity Protection','帳戶 1'),('External user file activity','232','低','初始存取','MDO','信箱 1'),('Unfamiliar sign-in properties','352','中','資訊控管','AAD Identity Protection','帳戶 1'),('External user file activity','923','嚴重','資訊控管','MDO','信箱 1')]
    tt=dtbl(table(['項','警示名稱','事件編號','嚴重性','類別','偵測來源','受影響'],[[i+1,'<span class="row-action detail" data-open="#alertDrawer2">'+a_+'</span>',b_,tag(c_),d_,e_,f_] for i,(a_,b_,c_,d_,e_,f_) in enumerate(ev)],['48px',None,'96px','96px','110px','190px','96px']))
    typ=card(3,'',tools('table','pie','exp'),panels('at',[
        ch(stacked(['探索','憑證存取','威脅管理','外流','資訊控管','初始存取'],[[3.3],[3.3],[2.5],[5.9],[3.3],[4.2]],[CH[0]],7,170).replace('is-stacked','is-stacked is-mono'),'alerttype'),
        ch(stacked(['AAD','MDO','MDE','MDI'],[[8],[5],[6],[3]],[CH[1]],9,170),'alertsrc')]),toggle=head_toggle(['警示類型分佈圖','警示來源類型分布'],'at'))
    trend=card(3,'警示數量趨勢圖',tools('table','exp'),ch(area([[1,2,3,2,4,1,2,3],[0,1,0,2,3,4,1,0],[1,1,2,3,1,2,2,1]],[SEVC['資訊'],SEVC['高'],SEVC['中']],h=170),'alerttrend')+SEVLEG)
    dist=card(3,'警示數量分佈圖',tools('table','pie','exp'),ch(stacked(DAYS,ALERT_DAY,SEVCOL,5,200),'alertday')+SEVLEG)
    lst=card(3,'',tools('exp'),panels('al',[tt,dev_table()]),toggle=head_toggle(['警示資料列表','受影響裝置'],'al'),cls='card')
    body=f'<div class="lab2"><div>{k}{typ}{trend}</div><div>{dist}{lst}</div></div>'
    return page('alerts','警示儀表板',wire(lab_filters(cbs=(('僅顯示上架裝置',1),('包含子單位',0)))+body,[('今日警示','alertDrawer'),('總警示數','alertDrawer')]),LAB2_CSS,after=risk_overlays())

def p_devices():
    k=kpis(kpi('裝置總數',('13','','',None)),kpi('高曝險裝置數',('11','高曝險','is-danger',None)),kpi('高風險軟體數',('23','','is-danger','總數 1,762')),kpi('Agent 狀態',('2','異常','is-danger','總數 13')))
    c1=card(2,'',tools('table','pie','exp'),panels('dv',[pie([('銀河市政府',100,CH[0])],donut=False,size=150),pie([('Nova Browser',60,CH[0]),('Nova Office',40,CH[2])],donut=False,size=150)]),toggle=head_toggle(['高曝險裝置數量分佈','高風險軟體分佈'],'dv'))
    c2=card(2,'弱點年度數量統計圖',tools('table','exp'),area([[2,5,40,60,30],[5,20,90,140,270],[10,30,150,430,470],[0,2,10,25,20]],[CH[0],CH[1],CH[2],CH[3]],h=170)+legend([('低',CH[0]),('中',CH[1]),('高',CH[2]),('嚴重',CH[3])]))
    c3=card(2,'作業系統及版本分佈',tools('table','pie','exp'),ch(stacked(['銀河市政府'],[[3,2,2,2,1,3]],[CH[0],CH[1],CH[2],CH[3],CH[4],CH[5]],15,170),'devos')+legend([('MacOS Sequoia',CH[0]),('MacOS Golden Gate',CH[1]),('MacOS Sonoma',CH[2]),('MacOS Tahoe',CH[3]),('MacOS Ventura',CH[4]),('Windows 11',CH[5])]))
    c4=card(3,'弱點風險指數分佈圖',tools('table','pie','exp'),ch(stacked(['低','中','高','嚴重'],[[120],[80],[40],[12]],[CH[0]],140,200),'devrisk'))
    c5=ctog(3,'dt',['高曝險裝置','高風險軟體'],tools('exp'),[dev_table(),dev_table()]).replace('chart-card','card',1)
    return page('devices','裝置儀表板',wire(lab_filters()+k+dash(c1,c2,c3,c4,c5),[('高曝險裝置數','kpiDev'),('高風險軟體數','kpiSw'),('Agent 狀態','kpiDev')]),'',after=risk_overlays())

def p_av():
    f=filters('plain',(('僅顯示上架裝置',0),('含子單位',1)))
    big=lambda a,b,l1,l2: f'<div class="kpi-line" style="margin-bottom:var(--space-xs)"><span class="kpi-num">{a}</span><span class="kpi-unit">{l1}</span><span class="kpi-num is-danger" style="margin-left:var(--space-m)">{b}</span><span class="kpi-unit">{l2}</span><span class="kpi-sub" style="margin-left:auto">更新率 71%</span></div>'
    upd=[[3600,200],[3000,400],[2800,0],[600,1200],[4800,0],[4500,0],[4000,900],[800,300]]
    c1=ctog(3,'a1',['防毒軟體更新分佈','防毒軟體安裝分布'],tools('table','pie','exp','more'),[big('2,454','1,000','已更新','未更新')+stacked(UNITS,upd,[CH[0],CH[2]],5200,120),big('2,454','1,000','已安裝','未安裝')+stacked(UNITS,upd,[CH[0],CH[2]],5200,120)])
    c2=ctog(3,'a2',['防毒軟體安裝趨勢','防毒軟體更新趨勢'],tools('table','exp','more'),[area([[0,70,70,64,82,82,82,82],[100]*8],[CH[0],CH[2]],h=200),area([[0,60,66,70,78,80,82,82],[100]*8],[CH[0],CH[2]],h=200)])
    c3=ctog(3,'a3',['防毒軟體安裝分布','防毒軟體更新分布'],tools('table','pie','exp','more'),[big('2,454','1,000','已安裝','未安裝')+stacked(UNITS,upd,[CH[0],CH[2]],5200,120),big('2,454','1,000','已更新','未更新')+stacked(UNITS,upd,[CH[0],CH[2]],5200,120)])
    c4=card(3,'',tools('table','col','exp','more'),panels('a4',[pie([('1.1.18700.4',70,CH[0]),('1.303.25.0',30,CH[2])],donut=False,size=160),stacked(['1.1.18700.4','1.303.25.0'],[[70],[30]],[CH[0]],80)]),toggle=head_toggle(['病毒碼版本分佈','防毒軟體版本分佈','防毒軟體引擎版本分佈'],'a4'))
    hs=[(n,u,ip,os,'4.18.2306.7','1.1.18700.4','1.393.1342.0') for n,u,ip,os,_,_ in HOSTS[:5]]
    tbl=lambda: table(['項','單位名稱','裝置名稱','IP','作業系統','防毒軟體版本','防毒軟體引擎','病毒碼版本'],[[i+1,u,n,ip,os,a,b,c] for i,(n,u,ip,os,a,b,c) in enumerate(hs)],['48px','90px','110px','110px','150px','110px','110px','110px'])
    c5=ctog(6,'a5',['防毒軟體未更新裝置','防毒軟體未安裝裝置'],tools('pie','exp'),[tbl(),tbl()]).replace('chart-card','card',1)
    return page('av','防毒軟體儀表板',f+dash(c1,c2,c3,c4,c5),'')


def drawer(i,title,body,foot,wide=False):
    return f'<div class="overlay" id="{i}" style="justify-content:flex-end"><div class="drawer{" drawer-wide" if wide else ""}"><div class="drawer-header">{title}<button class="close" data-close title="關閉" aria-label="關閉"><i class="fa-solid fa-xmark"></i></button></div><div class="drawer-body">{body}</div><div class="drawer-footer">{foot}</div></div></div>'
CLOSE='<button class="btn btn-secondary" data-close>關閉</button>'
FIRST_FOOT='<button class="btn btn-secondary">MDE <i class="fa-solid fa-arrow-up-right-from-square"></i></button><button class="btn btn-secondary">詳細資訊</button>'+CLOSE
DETAIL_CLOSE='<button class="btn btn-secondary">詳細資訊</button>'+CLOSE
def dl(*pairs): return '<dl class="def-list cols-2">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a,b in pairs)+'</dl>'
def sevtags(*t): return ''.join(f'<span class="tag tag-{c}">{n}</span> ' for n,c in t)
def dtbl(h):
    h=h.replace('table cols-fixed scroll-y" style="--table-max-h:260px"','table scroll-x"')
    return re.sub(r'<colgroup>.*?</colgroup>','',h)
def rel_dev(): return dtbl(table(['單位','裝置名稱','風險等級／分數','裝置關鍵性'],[[u,f'<span class="row-action detail" data-open="#devDrawer">{n}</span>',tag(s),'高' if i<3 else '中'] for i,(n,u,ip,os,a,s) in enumerate(HOSTS)],['80px',None,'120px','90px']))
def rel_cve(): return dtbl(table(['弱點名稱','風險等級／分數','CVSS','EPSS','KEV'],[[f'<span class="row-action detail" data-open="#cveDrawer">CVE-2023-4567{i}</span>',tag(['高','高','高','中','中'][i]),c,e,k_] for i,(c,e,k_) in enumerate([('10','98%','是'),('9.1','71%','否'),('9','82%','是'),('8.1','2%','是'),('5','55%','否')])],[None,'120px','70px','70px','60px']))
def rel_sw(): return dtbl(table(['軟體名稱','版本','廠商','風險等級／分數'],[[f'<span class="row-action detail" data-open="#swDrawer">Threat Analyzer Pro</span>','1.2.3','CyberDyne Systems',tag(['高','高','高','中','中'][i])] for i in range(5)],[None,'70px','140px','120px']))
def sec(title,count,tags,tbl): return f'<div class="section"><h3 class="section-title">{title}</h3><p style="margin-bottom:var(--space-xs)">{count} {tags}</p>{tbl}</div>'
def risk_overlays():
    o=''
    def kd(i,title,label,num,tot,name):
        tb=table(['排名',name,'風險等級／分數','CVSS','EPSS'],[[j+1,f'<span class="row-action detail" data-open="#cveDrawer">CVE-2023-4567{j}</span>',tag(['高','高','高','中','中','中','低','低','低','中'][j]),c,e] for j,(c,e) in enumerate([('10','100%'),('9.1','99.9%'),('9','88.8%'),('8.1','28%'),('5','55.5%'),('4.5','12.2%'),('3.2','1%'),('2.8','55.9%'),('1.5','12.1%'),('1','0%')])],['64px',None,'120px','70px','80px'])
        return drawer(i,title,f'<h3 class="section-title">{label}</h3><p style="margin-bottom:var(--space-xs)"><span class="kpi-num is-warning" style="font:var(--weight-semibold) var(--text-heading)">{num}</span> <span class="dash-note">總數 {tot}</span></p><p style="margin-bottom:var(--space-m)">{sevtags(("嚴重 0","critical"),("高 0","danger"),("中 0","warning"),("低 0","success"))}</p><h3 class="section-title">Top 10 {name}</h3>{tb}',FIRST_FOOT)
    o+=kd('kpiDev','高風險裝置','高風險裝置數','3','13','弱點')+kd('kpiSw','高風險軟體','高風險軟體數','23','1,762','弱點')+kd('kpiKev','KEV 指數','KEV 弱點數','412','10,277','弱點')
    o+=drawer('chartDrawer','作業系統及版本分佈 － 圖表詳細資訊',dl(('作業系統','WindowServer2019'),('單位','資訊處'),('數量','20'))+'<div class="section"><h3 class="section-title">裝置</h3>'+table(['IP','裝置名稱','風險等級','警示編號'],[['192.0.2.'+str(30+i),f'<span class="row-action detail" data-open="#devDrawer">yh-pc-0{230+i}</span>','–','da63'+str(i)] for i in range(5)],['120px',None,'90px','100px'])+'</div>','<button class="btn btn-secondary" data-close>返回</button>'+CLOSE)
    o2=drawer('cveDrawer','CVE-2023-45678',dl(('風險等級',tag('嚴重').replace('嚴重','嚴重 20')),('KEV','<span class="tag tag-info">是</span>'),('CVSS','<span class="tag tag-danger">10.0</span>'),('EPSS','<span class="tag tag-critical">98%</span> <span style="color:var(--tag-red-text)">+99.1%</span>'))+sec('關聯裝置','34',sevtags(('高 4','danger'),('中 15','warning'),('低 15','success')),rel_dev())+sec('關聯軟體','100',sevtags(('高 25','danger'),('中 50','warning'),('低 25','success')),rel_sw()),DETAIL_CLOSE)
    o2+=drawer('devDrawer','yh-sv-0007',dl(('單位','衛生處'),('作業系統','Windows Server 2016'),('風險等級','<span class="tag tag-danger">高 17</span>'),('KEV','<span class="tag tag-info">是</span>'),('CVSS','<span class="tag tag-danger">10.0</span>'),('EPSS','<span class="tag tag-critical">98%</span> <span style="color:var(--tag-red-text)">+99.1%</span>'),('裝置關鍵性','<span class="tag tag-danger">高</span>'))+sec('關聯軟體','100',sevtags(('高 25','danger'),('中 50','warning'),('低 25','success')),rel_sw())+sec('關聯弱點','23,493',sevtags(('高 10,432','danger'),('中 305','warning'),('低 234,304','success')),rel_cve()),DETAIL_CLOSE)
    o2+=drawer('swDrawer','windows_server_2022',dl(('廠商','microsoft'),('資產版本','10.0.20348.2113'),('風險等級','<span class="tag tag-danger">高 17</span>'),('KEV','<span class="tag tag-info">是</span>'),('CVSS','<span class="tag tag-danger">10.0</span>'),('EPSS','<span class="tag tag-critical">98%</span> <span style="color:var(--tag-red-text)">+99.1%</span>'))+sec('關聯裝置','100',sevtags(('高 25','danger'),('中 50','warning'),('低 25','success')),rel_dev())+sec('關聯弱點','23,493',sevtags(('高 10,432','danger'),('中 305','warning'),('低 234,304','success')),rel_cve()),DETAIL_CLOSE)
    o+=drawer('filterDrawer','內容篩選','<div class="field"><label>關鍵字</label><input class="input" placeholder="請輸入關鍵字"></div><div class="field"><label>資料日期範圍</label><div class="selector"><span>30 天</span><i class="fa-solid fa-angle-down"></i></div></div><div class="field"><label>單位</label><div class="selector"><span class="dash-note">請選擇單位</span><i class="fa-solid fa-angle-down"></i></div></div><div class="field"><label>群組</label><div class="selector"><span class="dash-note">請選擇群組</span><i class="fa-solid fa-angle-down"></i></div></div><div class="field"><label>自訂標籤</label><div class="selector"><span class="dash-note">請選擇標籤</span><i class="fa-solid fa-angle-down"></i></div></div><div class="choice-group"><label class="checkbox-row"><input type="checkbox"> 僅顯示上架裝置</label><label class="checkbox-row"><input type="checkbox"> 包含子單位</label></div><div class="section"><h3 class="section-title">風險模型</h3><div class="choice-group"><label class="radio-row"><input type="radio" name="rm"> CVSS</label><label class="radio-row"><input type="radio" name="rm" checked> EPSS</label></div></div>','<span class="footer-left"><button class="btn btn-text">清空</button></span><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close>確認</button>')
    sc=table(['嚴重程度','CVSS 分數級距','EPSS 分數級距（軟體、弱點）','EPSS 分數級距（裝置）'],[['<span class="tag tag-info">None 無</span>']+['0 – 0']*3,['<span class="tag tag-success">Low 低</span>']+['0.1 – 3.9']*3,['<span class="tag tag-warning">Medium 中</span>']+['4 – 6.9']*3,['<span class="tag tag-danger">High 高</span>']+['7 – 8.9']*3,['<span class="tag tag-critical">Critical 嚴重</span>']+['9 – 10']*3])
    o+=f'<div class="overlay" id="scoreModal"><div class="modal" style="width:720px"><div class="modal-header">風險等級分數表</div><div class="modal-body">{sc}</div><div class="modal-footer"><button class="btn btn-primary" data-close>關閉</button></div></div></div>'
    atb=table(['排名','風險等級','事件編號','類別','偵測來源'],[[j+1,tag(a),f'<span class="row-action detail" data-open="#alertDrawer2">{e}</span>',c,'XDR Agent'] for j,(a,e,c) in enumerate([('高','1212','Malware'),('高','12124','Initial Access'),('高','34343','Malware'),('中','1305','Exfiltration'),('中','1288','Discovery'),('低','1190','Malware'),('低','1177','Initial Access'),('低','1160','Discovery'),('低','1142','Malware'),('低','1131','Discovery')])],['64px','90px','100px',None,'130px'])
    o+=drawer('alertDrawer','警示',f'<h3 class="section-title">總警示數</h3><p style="margin-bottom:var(--space-xs)"><span class="kpi-num is-warning" style="font:var(--weight-semibold) var(--text-heading)">3</span> <span class="dash-note">總數 33,454</span></p><p style="margin-bottom:var(--space-m)">{sevtags(("嚴重 0","critical"),("高 3","danger"),("中 0","warning"),("低 0","success"))}</p><h3 class="section-title">Top 10 警示</h3>{atb}',FIRST_FOOT)
    atb2=table(['IP','裝置名稱','風險等級','警示編號'],[['192.0.2.'+str(30+i),f'<span class="row-action detail" data-open="#devDrawer">yh-pc-0{230+i}</span>','–','da63'+str(i)] for i in range(5)],['120px',None,'90px','100px'])
    o1b=drawer('alertDrawer2','警示趨勢 － 圖表詳細資訊',dl(('事件編號','1116'),('風險等級','<span class="tag tag-critical">嚴重</span>'),('類別','Malware'),('偵測來源','XDR Agent'),('上次活動','2026/12/10 16:23:02'))+'<div class="section"><h3 class="section-title">受影響裝置</h3>'+atb2+'</div>','<button class="btn btn-secondary" data-close>返回</button>'+CLOSE)
    for d_,pg in (('devDrawer','device-detail'),('swDrawer','software-detail'),('cveDrawer','cve-detail')):
        o1b=o1b.replace(f'<span class="row-action detail" data-open="#{d_}">',f'<span class="row-action detail" data-go="{pg}.html">')
        o2=o2.replace(f'<span class="row-action detail" data-open="#{d_}">',f'<span class="row-action detail" data-go="{pg}.html">')
    return o+o1b+o2+'<script>document.addEventListener("click",function(e){var a=e.target.closest("[data-go]");if(a)location.href=a.getAttribute("data-go")})</script>'

def wide_tbl(h,minw=1700,sticky=(0,1)):
    h=h.replace('table cols-fixed scroll-y" style="--table-max-h:260px"','table scroll-x"')
    h=re.sub(r'<colgroup>.*?</colgroup>','',h).replace('<table>',f'<table style="min-width:{minw}px">',1)
    def row(m):
        k=[0]
        def c(x):
            i=k[0];k[0]+=1
            return x.group(0).replace(x.group(1),x.group(1)+' class="sticky-l"',1) if i in sticky else x.group(0)
        return re.sub(r'<t[hd](?=>)',lambda y:y.group(0),m.group(0)) if False else re.sub(r'<(t[hd])>',lambda y:(f'<{y.group(1)} class="sticky-l">' if (k.__setitem__(0,k[0]+1) or k[0]-1) in sticky else f'<{y.group(1)}>'),m.group(0))
    return re.sub(r'<tr>.*?</tr>',row,h,flags=re.S)
def p_risk():
    f=filters('score',(('',0),)).replace('<label class="checkbox-row"><input type="checkbox"> </label>','')
    donut=card(2,'曝險弱點總覽',tools('exp'),ch(pie([('嚴重',8800,SEVC['嚴重']),('高',21000,SEVC['高']),('中',9400,SEVC['中']),('低',5254,SEVC['低'])]),'vulsev'))
    k=kpis(kpi('高曝險裝置',('3','','is-warning','總數 13')),kpi('高曝險軟體',('23','','is-warning','總數 1,762')),kpi('KEV 指數',('412','','','總數 10,277')),kpi('EPSS ≥ 88%',('306','','is-danger','總數 10,277')),cls='is-wrap')
    top=[('CVE-2023-45678','嚴重 20',None,10.0,'100%','+0%'),('CVE-2023-45679','嚴重 19','KEV',9.99,'99.9%','+99.1%'),('CVE-2023-45680','高 17.8','KEV',9.98,'88.8%','−2%'),('CVE-2023-45681','高 17','KEV',8.0,'28%','−2%'),('CVE-2023-45682','中 15','KEV',5,'55.2%','+3.2%'),('CVE-2023-45683','中 13',None,4.9,'12.2%','+10.5%'),('CVE-2023-45684','中 10','KEV',4.3,'1%','+0%'),('CVE-2023-45685','中 8','KEV',4,'55.9%','−34.5%'),('CVE-2023-45686','低 3',None,3.9,'12.1%','+3.2%'),('CVE-2023-45687','低 2','KEV',0.1,'0%','−9.5%')]
    def cve(i,t):
        c,sv,kev,cv,ep,d=t; lv=sv.split()[0]; col=dict(SEV)[lv]
        return f'<div class="cve-card"><div class="cve-top"><b>{i+1}</b><span class="row-action detail" data-open="#cveDrawer">{c}</span></div><div class="cve-row"><span class="dash-note">風險等級</span><span class="tag tag-{col}">{sv}</span>'+('<span class="tag tag-info">KEV</span>' if kev else '')+f'</div><div class="cve-row"><span class="dash-note">影響裝置</span>23,493</div><div class="cve-row"><span class="tag tag-gray">CVSS {cv}</span><span class="tag tag-gray">EPSS {ep}</span><span class="dash-note">{d}</span></div></div>'
    cves='<div class="cve-grid">'+''.join(cve(i,t) for i,t in enumerate(top))+'</div>'
    sec1=card(6,'',tools(),cves,toggle=head_toggle(['Top 10 弱點','Top 10 弱點 EPSS 變動率'],'r1'),cls='card')
    drows=[[i+1,f'<span class="row-action detail" data-open="#devDrawer">{d[0]}</span>',d[1],d[2],tag(lvl(d[3])),f'{d[3]}',f'{d[4]}%',d[5],d[6]] for i,d in enumerate(sorted(DEVX,key=lambda x:-x[3])[:10])]
    dt=lambda: table(['排名','裝置名稱','單位名稱','作業系統','風險等級／分數','CVSS','EPSS','KEV','裝置關鍵性'],drows[:10],['64px',None,'110px','160px','130px','80px','90px','70px','110px'])
    sec2=card(6,'',tools('exp'),panels('r2',[dt(),dt()]),toggle=head_toggle(['Top 10 裝置曝險評分','Top 10 裝置 EPSS 變動率'],'r2'),cls='card')
    SW=[('Threat Analyzer Pro','CyberDyne Systems'),('Malware Interceptor X','StellarGuard Technologies'),('Ransomware Shield','NetSphere Solutions'),('Data Breach Monitor','NovaTech Industries'),('Network Intrusion Guard','Apex Cybernetics'),('Vulnerability Scanner','Zenith Security Group'),('Endpoint Sentinel','Veridian Dynamics'),('Firewall Defender','Ironclad Defense Corp'),('Security Event Logger','Guardian AI'),('Compliance Auditor','Sentinel Prime')]
    srows=[[i+1,f'<span class="row-action detail" data-open="#swDrawer">{n}</span>',v,'Windows 10',tag(['高','高','高','中','中','中','低','低','低','低'][i]),f'{cv}',ep,kev] for i,((n,v),cv,ep,kev) in enumerate(zip(SW,[9.9,9.1,9,8.1,5,4.9,4.3,4.3,3.9,0.1],['100%','99.9%','88.8%','28%','55.5%','12.2%','1%','55.9%','12.1%','0'],['是','否','是','是','是','否','否','否','否','否']))]
    st=lambda: table(['排名','軟體名稱','廠商','版本','風險等級／分數','CVSS','EPSS','KEV'],srows,['64px',None,'200px','140px','130px','80px','90px','70px'])
    sec3=card(6,'',tools('exp'),panels('r3',[st(),st()]),toggle=head_toggle(['Top 10 軟體曝險評分','Top 10 軟體 EPSS 變動率'],'r3'),cls='card')
    css='.cve-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:var(--space-xs)}.cve-card{background:var(--bg-hover);border-radius:var(--radius-card);padding:var(--space-xs) var(--space-s);display:flex;flex-direction:column;gap:var(--space-xxs)}.cve-top{display:flex;align-items:center;gap:var(--space-xs)}.cve-top b{font:var(--weight-semibold) var(--text-button)}.cve-row{display:flex;align-items:center;gap:var(--space-xs);font:var(--weight-regular) var(--text-caption)}.risk-top{display:grid;grid-template-columns:2fr 4fr;gap:var(--space-xs)}.risk-top .kpi-row{flex-wrap:wrap}.risk-top .kpi-row>.kpi{flex:1 1 40%}'
    f=f.replace('title="進階篩選" aria-label="進階篩選"','title="內容篩選" aria-label="內容篩選" data-open="#filterDrawer"').replace('<span class="spacer"></span>','<span class="spacer"></span><button class="btn btn-sm btn-secondary" data-open="#scoreModal">風險等級分數表</button>')
    for lbl,idn in (('高曝險裝置','kpiDev'),('高曝險軟體','kpiSw'),('KEV 指數','kpiKev')):
        k=k.replace(f'<div class="kpi"><span class="kpi-label">{lbl}</span>',f'<div class="kpi" data-open="#{idn}" style="cursor:pointer"><span class="kpi-label">{lbl}</span>')
    donut=donut.replace('<div class="chart-donut-wrap">','<div class="chart-donut-wrap" data-open="#chartDrawer" style="cursor:pointer">')
    sel=lambda o,c:'<select class="input-native input-sm">'+''.join(f'<option{" selected" if x==c else ""}>{x}</option>' for x in o)+'</select>'
    f='<div class="dash-filters filter-chips">'+'<div class="view-toggle"><button class="btn btn-sm btn-primary">CVSS</button><button class="btn btn-sm btn-secondary">EPSS</button></div>'+chip('資料日期範圍',['1 個月','3 個月','6 個月','1 年'],'6 個月')+chip('單位',['全部']+UNITS,'全部')+'<span class="spacer"></span><button class="btn btn-sm btn-secondary" data-open="#scoreModal">風險等級分數表</button><button class="btn btn-secondary btn-icon btn-sm" title="內容篩選" aria-label="內容篩選" data-open="#filterDrawer"><i class="fa-solid fa-filter"></i></button></div>'
    crit=card(6,'關鍵性設備',tools('exp'),wide_tbl(table(['單位名稱','端點名稱','IP','公共 IP 地址','操作系統','端點類型','曝險等級','Agent 狀態','運行狀態','CVSS','EPSS','KEV','裝置關鍵性','裝置報到時間'],[[u,f'<span class="row-action detail" data-open="#devDrawer">{n}</span>',ip,'203.0.113.'+ip.split('.')[-1],os,'伺服器' if 'sv' in n else '工作站',tag(sv),'正常','運行中',cv,ep,kv,kr,'2026/12/15 0'+str(8+i)+':'+str(10+i*7)] for i,((n,u,ip,os,a,sv),cv,ep,kv,kr) in enumerate(zip(HOSTS,['10.0','9.8','8.1','9.9','7.5','6.8'],['100%','88.8%','28%','99.9%','55.5%','12.2%'],['是','否','是','是','否','否'],['高','高','中','高','中','普']))],widths=None)),cls='card')
    top2=f'<div class="risk-top">{donut.replace("span-2","")}{k}</div>'
    return page('risk','曝險儀表板',f+top2+dash(crit)+dash(sec1,sec2,sec3),css,after=risk_overlays())

PAGER='<div class="pagination"><button class="page" disabled><i class="fa-solid fa-angles-left"></i></button><button class="page" disabled><i class="fa-solid fa-angle-left"></i></button><button class="page current">1</button>'+''.join(f'<button class="page">{i}</button>' for i in range(2,6))+'<button class="page"><i class="fa-solid fa-angle-right"></i></button><button class="page"><i class="fa-solid fa-angles-right"></i></button><span class="jump">跳至 <span class="mini-input">1 <i class="fa-solid fa-angle-down"></i></span> 頁</span></div>'
def bar(pct,color): return f'<span class="mini-bar"><span style="width:{pct}%;background:{color}"></span></span>'
EXTRA_CSS='.mini-bar{display:block;height:12px;border-radius:2px;background:var(--bg-hover);min-width:96px}.mini-bar span{display:block;height:100%;border-radius:2px}.statlist{display:flex;flex-direction:column;gap:var(--space-xs)}.statlist .st{display:flex;gap:var(--space-xs);align-items:flex-start;font:var(--weight-regular) var(--text-caption)}.statlist .st .ok{color:var(--tag-green-text)}.statlist .st .bad{color:var(--tag-red-text)}.statlist .st small{display:block;color:var(--text-disable);font-size:var(--text-caption2)}.flex2{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-xs)}'
def p_traffic():
    f=filters('plain',(('僅顯示上架裝置',0),))
    k=kpi('高風險警示數',('4,545','','is-danger',None))
    r1=f'<div class="risk-top" style="grid-template-columns:1fr 3fr">{kpis(k)}'+card(6,'各縣市警示趨勢',tools(),area([[2,4,3,6,8,5,9,7],[1,2,5,3,2,4,3,2]],[CH[3],CH[0]],h=140)).replace('span-6','')+'</div>'
    IPS=[('192.0.2.18',262034),('192.0.2.41',262000),('192.0.2.73',171000),('192.0.2.90',99000),('192.0.2.133',62000),('192.0.2.201',31000)]
    donuts=''.join(card(1,t,tools('exp'),pie([(ip,v,CH[i]) for i,(ip,v) in enumerate(IPS)][:4],size=120)).replace('span-1','span-3 donut') for t in ['十大來源 IP','十大目標 IP','十大來源埠','十大目標埠'])
    donuts='<div class="four">'+donuts.replace('dash-grid','')+'</div>'
    lv1=card(3,'風險等級',tools(),stacked(['05/02','05/03','05/04','05/05','05/06','05/07','05/08'],[[10,5],[12,8],[30,10],[8,20],[25,12],[18,9],[22,14]],[CH[0],CH[2]],50,150)+legend([('P1',CH[0]),('P3',CH[2])]))
    lv2=card(3,'風險等級（累計）',tools(),stacked(['05/02','05/03','05/04','05/05','05/06','05/07','05/08'],[[20,5],[22,8],[34,10],[18,20],[35,12],[28,9],[32,14]],[CH[0],CH[2]],60,150)+legend([('P1',CH[0]),('P3',CH[2])]))
    ev=[['2026-10-06 17:34:00','銀河市','Q0','TW','192.0.2.22','0','192.0.2.102','0','remotecode-exec'] for _ in range(6)]
    t1=card(6,'警示資料表',tools('exp'),table(['警示時間','城市','單位代碼','來源國','來源 IP','來源埠','目標 IP','目標埠','警示標題'],ev,['150px','80px','80px','70px','110px','70px','110px','70px',None])+PAGER,cls='card')
    st=''.join(f'<div class="st"><i class="fa-solid {"fa-circle-check ok" if i!=1 else "fa-heart-crack bad"}"></i><div>銀河市（B{i}）AD 警示偵測 alert<small>{"ALERTING for 6 months" if i==1 else "OK for a year"}</small></div></div>' for i in range(7))
    panel=card(2,'高風險警示狀態',tools('exp'),f'<div class="statlist">{st}</div>',cls='card')
    mini=''.join(card(2,f'銀河市（B{i%3}）AD 警示偵測',tools('exp'),'<div class="dash-note" style="padding:var(--space-m) 0;text-align:center">No data</div>' if i%2 else area([[0,1,3,1,0]],[CH[0]],h=70),cls='card') for i in range(6))
    ad=card(6,'AD 警示',tools('exp'),table(['警示時間','城市','單位代碼','來源 IP','來源埠','目標 IP','目標埠','紀錄類型','訊息'],[['2026-10-06 17:34:00','銀河市','Q0','192.0.2.22','0','192.0.2.102','0','eventlog','User account locked out'] for _ in range(6)],['150px','80px','80px','110px','70px','110px','70px','90px',None])+PAGER,cls='card')
    return page('traffic','流量告警儀表板',f+r1+dash(lv1,lv2)+'<div style="height:8px"></div>'+donuts+dash(t1)+'<div class="flex2" style="grid-template-columns:1fr 3fr;margin-top:8px"><div>'+panel.replace('span-2','')+'</div><div class="dash-grid">'+mini+'</div></div>'+dash(ad),EXTRA_CSS+CSS_RISK_TOP+'.four{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--space-xs)}.four .chart-card{grid-column:auto}.four .chart-donut-wrap{flex-direction:column}')
CSS_RISK_TOP='.risk-top{display:grid;grid-template-columns:2fr 4fr;gap:var(--space-xs);margin-bottom:var(--space-xs)}.risk-top .kpi-row{flex-wrap:wrap}.risk-top .kpi-row>.kpi{flex:1 1 40%}'
def p_userportal():
    f='<div class="dash-filters filter-chips">'+chip('日期範圍',['當日','7 天','30 天'],'當日：2026/01/12 – 2026/01/12')+chip('位置',['銀河市政府 A 棟','銀河市政府 B 棟'],'銀河市政府 A 棟')+'<span class="spacer"></span><button class="btn btn-secondary btn-icon btn-sm"><i class="fa-solid fa-filter"></i></button></div>'
    def ev(lbl,c,a,b): return kpi(lbl,(a,'已結案',c,None),(b,'未結案',c,'總數 3,454'))
    row1=kpis(ev('嚴重事件 Critical','is-critical','1,800','2,832'),ev('高風險事件 High','is-danger','18','2'),ev('中風險事件 Warning','is-warning','18','2'),ev('低風險事件 Info','is-success','18','2'),cls='')
    row2=kpis(kpi('已結案',('854','','',None)),kpi('未結案',('2,838','','',None)),kpi('平均處理時間',('999+','分鐘','',None)),kpi('平均通報時間',('999+','分鐘','',None)))
    donut=card(2,'嚴重程度百分比',tools(),pie([(k,v,SEVC[k]) for k,v in [('嚴重',8800),('高',21000),('中',9400),('低',5254)]]))
    top=f'<div class="risk-top" style="grid-template-columns:4fr 1.3fr"><div>{row1}<div style="height:8px"></div>{row2}</div>{donut.replace("span-2","")}</div>'
    t=ctog(6,'up1',['觸發規則來源帳號','觸發規則來源 IP','觸發規則來源工作來源'],tools('pie','exp'),[dev_table(),dev_table(),dev_table()]).replace('chart-card','card',1)
    trend=card(6,'案件趨勢',tools('table','exp','more'),'<div class="dash-filters filter-chips">'+chip('開始日期',['2026/01/01'],'2026/01/01')+'至'+chip('結束日期',['2026/01/12'],'2026/01/12')+chip('區間',['區間匯總 – 日','區間匯總 – 週'],'區間匯總 – 日')+'<button class="btn btn-sm btn-primary">送出</button></div>'+area([[1,2,3,2,4,1,2,3,2,3],[0,1,0,2,3,4,1,0,2,1],[1,1,2,3,1,2,2,1,3,2]],[SEVC['資訊'],SEVC['高'],SEVC['中']],h=220)+SEVLEG,cls='card')
    return page('userportal','UserPortal',f+top+dash(t,trend),CSS_RISK_TOP)
def p_heis():
    yrs=lambda: '<span class="chip setting" data-field="年">2026 <i class="fa-solid fa-sort"></i><div class="chip-menu"><div>2025</div><div class="current">2026</div></div></span>'
    mons=['01/21','02/21','03/21','04/21','05/21','06/21','07/21','08/21','09/21','10/21','11/21']
    c1=card(3,'風險控制',tools('table','exp','more'),'<div style="margin-bottom:var(--space-xs)">'+yrs()+'</div>'+area([[13,13,13,16,16,16,10,10,20,22,26]],[CH[0]],h=200,ymax=50),cls='card')
    c2=card(3,'觸發比例',tools('table','exp','more'),'<div style="margin-bottom:var(--space-xs)">'+yrs()+'</div>'+area([[10,18,14,10,20,12,48,30,36,20,32],[5,12,6,8,10,16,22,14,18,10,12],[10,5,3,8,12,16,20,12,14,8,6]],[CH[0],CH[2],CH[6]],h=200,ymax=50)+legend([('開啟信件',CH[0]),('點擊連結',CH[2]),('開啟附件',CH[6])]),cls='card')
    drows=[['資訊處','18','安全 20%（19 人）',bar(60,'var(--danger-500)'),bar(60,'var(--danger-500)'),'13.33'],['民政處','20','安全 80%（16 人）',bar(20,'var(--warning-500)'),bar(20,'var(--warning-500)'),'20.5'],['衛生處','6','安全 80%（16 人）',bar(20,'var(--warning-500)'),bar(14,'var(--warning-500)'),'14.7'],['教育處','2','安全 83%（5 人）',bar(2,'var(--danger-500)'),bar(0,'var(--danger-500)'),'0']]
    top=card(6,'Top 10 部門風險值',tools(),'<p class="dash-note" style="margin-bottom:var(--space-xs)">「危險人數」指部門內觸發高風險行為（點擊連結、開啟附件、釣魚觸發）的人數；「平均風險值」為綜合指標，經由加權平均得出</p>'+table(['部門名稱','人數','風險比例（人數）','~','~','平均風險值'],drows,[None,'80px','200px','200px','200px','120px']),cls='card')
    kp=kpis(kpi('寄送成功',('0%','0 封','is-success',None)),kpi('待寄送',('0%','0 封','is-warning',None)),kpi('寄送失敗',('100%','6 封','is-danger',None)),kpi('演練受測人數',('2','','',None)))
    people=[('張阿花','行政處','ADM003@example.org','Four hours to walk off pizza calories'),('陳小安','行政處','ADM003@example.org','Four hours to walk off pizza calories'),('趙美美','行政處','ADM003@example.org','Help Desk Notice'),('李小龍','行政處','ADM003@example.org','Help Desk Notice'),('黃曉雅','行政處','ADM003@example.org','FedEx Shipment Update')]
    dl='<dl class="def-list is-stacked" style="margin-bottom:var(--space-m);grid-template-columns:1fr"><div><dt>任務開始時間</dt><dd>2026-02-26 09:00:00</dd></div><div><dt>任務結束時間</dt><dd>2026-04-30 09:00:00</dd></div><div><dt>每日通知時間</dt><dd>–</dd></div></dl>'
    tk=card(6,'演練任務名稱：行政處＿長期演練',tools(),f'<div class="risk-top" style="grid-template-columns:1fr 2fr">{dl}{kp}</div><h3 style="margin:var(--space-xs) 0">任務狀態明細</h3>'+table(['姓名','部門','Email','信件主旨','寄送時間','狀態'],[[a,b,c,d,'2026-02-26 10:45:00','<span class="tag tag-danger">寄送失敗</span>'] for a,b,c,d in people],['90px','90px','190px',None,'170px','110px'])+PAGER,cls='card')
    return page('heis','HEIS',dash(c1,c2,top,tk),CSS_RISK_TOP)


DEVS=[(d[0],d[1],'198.51.100.%d'%dip(d[0]),'192.0.2.%d'%dip(d[0]),d[2],'%s %s'%(lvl(d[3]),d[3]),d[7],d[7],'未啟用') for d in DEVX]
def sevtag_score(v):
    lv,sc=v.split(); c=dict(SEV)[lv]; return f'<span class="tag tag-{c}">{v}</span>'
def stat_tag(v): return f'<span class="tag tag-{"danger" if v=="離線" else "info" if v=="正常" else "gray"}">{v}</span>'
SEL_CSS='''.bulk-mark .dropdown{left:auto;right:0;min-width:160px}.bm-item{position:relative;justify-content:space-between;cursor:pointer}.bm-sub{display:none;position:absolute;right:100%;top:calc(-1*var(--space-xs));margin-right:4px;min-width:160px;background:var(--bg-default);border:1px solid var(--border-hover);border-radius:var(--radius-btn);padding:var(--space-xs) 0;box-shadow:var(--shadow-normal)}.bm-item:hover>.bm-sub{display:block}
.table tbody tr.sel td{background:var(--bg-focus)}.msg .spin{display:inline-block;width:12px;height:12px;border:2px solid currentColor;border-top-color:transparent;border-radius:50%;animation:sp .8s linear infinite}@keyframes sp{to{transform:rotate(360deg)}}.msg .msg-act{margin-left:var(--space-s);cursor:pointer;text-decoration:underline}'''
SEL_JS='''function selInit(cb){var tb=document.querySelector('.table tbody'),all=document.querySelector('.table thead input[type=checkbox]');function upd(){var n=tb.querySelectorAll('input[type=checkbox]:checked').length;tb.querySelectorAll('tr').forEach(function(r){var c=r.querySelector('input[type=checkbox]');r.classList.toggle('sel',!!(c&&c.checked))});if(all){all.checked=n>0&&n==tb.querySelectorAll('input[type=checkbox]').length;all.indeterminate=n>0&&!all.checked}cb(n)}
tb.addEventListener('change',upd);if(all)all.addEventListener('change',function(){tb.querySelectorAll('input[type=checkbox]').forEach(function(c){c.checked=all.checked});upd()});upd();return {clear:function(){tb.querySelectorAll('input[type=checkbox]').forEach(function(c){c.checked=false});if(all)all.checked=false;upd()},names:function(){return Array.from(tb.querySelectorAll('input:checked')).map(function(c){return c.closest('tr').dataset.n})}}}
document.addEventListener('click',function(e){var b=e.target.closest('.bulk-mark>button');document.querySelectorAll('.bulk-mark.open').forEach(function(m){if(!b||m!==b.parentNode)m.classList.remove('open')});if(b&&!b.disabled)b.parentNode.classList.toggle('open')});'''
def confirm_modal(id,okid): return f'<div class="overlay" id="{id}"><div class="modal modal-confirm"><div class="modal-body"><div class="confirm-title" id="{id}T"></div></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="{okid}" data-close>確定</button></div></div></div>'
def av_js(): return '<script>(function(){'+toast_js()+SEL_JS+'''var S=selInit(function(n){document.querySelectorAll('.av-act').forEach(function(b){b.disabled=n==0})}),names=[];
document.querySelectorAll('.av-act').forEach(function(b){b.addEventListener('click',function(){if(b.dataset.a!='掃描'){toast('示範版尚未開放「'+b.dataset.a+'」','info');return}names=S.names();document.getElementById('scCT').textContent='確定要建立 '+names.length+' 個項目的防毒軟體掃描嗎？';openOv('#scC')})});
document.getElementById('scOk').addEventListener('click',function(){var m=toast('設備「'+names[0]+'」的防毒軟體掃描請求發送中…','info',1800);m.querySelector('i').className='spin';var t=setTimeout(function(){var d=new Date(),p=function(n){return String(n).padStart(2,'0')};toast(d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds())+' 防毒軟體掃描成功');S.clear()},1800)})})();</script>'''
def p_devlist():
    togg='<div class="view-toggle"><button class="btn btn-sm btn-primary">CVSS</button><button class="btn btn-sm btn-secondary">EPSS</button></div><div class="view-toggle multi-select"><button class="btn btn-sm btn-primary">Windows</button><button class="btn btn-sm btn-secondary">Linux</button><button class="btn btn-sm btn-primary">macOS</button><button class="btn btn-sm btn-secondary">無法判定</button></div>'
    chips=chip('日期範圍',['7 天','30 天','90 天'],'30 天')+chip('單位',['全部']+UNITS,'全部')+chip('每頁顯示',['10 筆','20 筆','50 筆','100 筆'],'100 筆')
    sub=lambda t,opts:f'<div class="dropdown-option bm-item">{t}<i class="fa-solid fa-angle-right"></i><div class="bm-sub"><div class="dropdown-hint">選擇{t}的變更內容</div>'+''.join(f'<div class="dropdown-option bm-opt" data-f="{t}">{o}</div>' for o in opts)+'</div></div>'
    bm='<span class="bulk-mark"><button class="btn btn-sm btn-secondary" id="bmBtn" disabled>批次變更 <i class="fa-solid fa-angle-down"></i></button><div class="dropdown">'+sub('裝置類別',['使用者電腦','資通系統'])+sub('裝置關鍵性',['高','中','低'])+sub('裝置單位',UNITS[:6])+'</div></span>'
    ud='<span class="bulk-mark"><button class="btn btn-sm btn-secondary">上傳／下載 <i class="fa-solid fa-angle-down"></i></button><div class="dropdown"><div class="dropdown-option" data-open="#upM">上傳裝置資料</div><div class="dropdown-option" id="dlBtn">下載裝置資料</div><div class="dropdown-option" id="dlTpl">下載上傳範本</div></div></span>'
    sel=lambda o,c:'<select class="input-native input-sm" style="width:160px">'+''.join(f'<option{" selected" if x==c else ""}>{x}</option>' for x in o)+'</select>'
    row1='<div class="toolbar"><div class="toolbar-left"><span>請選擇資料日期範圍</span>'+sel(['7 天','30 天','90 天'],'30 天')+'<div class="view-toggle"><button class="btn btn-sm btn-primary">綜合指標</button><button class="btn btn-sm btn-secondary">CVSS</button></div></div><div class="toolbar-actions"><button class="btn btn-sm btn-secondary" data-open="#fieldM">欄位說明</button><button class="btn btn-sm btn-secondary" data-open="#scoreModal">風險等級分數表</button>'+bm+'</div></div>'
    row2='<div class="toolbar"><div class="toolbar-left"><div class="filter-chips">'+chip('每頁顯示',['10 筆','20 筆','50 筆','100 筆'],'10 筆')+'</div><span class="count-note">共 13 筆</span></div><div class="toolbar-actions"><button class="btn btn-sm btn-secondary" id="dlBtn">下載</button><button class="btn btn-sm btn-secondary btn-icon" title="內容篩選" aria-label="內容篩選" data-open="#filterDrawer"><i class="fa-solid fa-filter"></i></button></div></div>'
    tb=row1+row2
    hours=[f'{h:02d}:00' for h in range(13,25)]
    chart=f'<div class="section"><div class="chart-head"><h3 class="section-title" style="margin:0">高風險軟體分佈</h3>{tools("exp")}</div>'+stacked(hours,[[0],[0],[0],[1,1],[0],[3,1],[3],[1],[0],[0],[1],[1]],[SEVC['低']],5,120)+legend([('低：36',SEVC['低']),('中：4',SEVC['中']),('高：3',SEVC['高'])])+'</div>'
    hdr=['單位名稱','端點名稱','IP','公共 IP 地址','操作系統','支援狀態','端點類型','曝險等級／分數']
    th='<th class="cb-col"><input type="checkbox"></th>'+''.join(f'<th>{h} <i class="fa-solid fa-sort"></i></th>' for h in hdr)+'<th class="col-actions sticky-r">操作</th>'
    rows=''
    for n,u,eip,iip,os,ex,m1,m2,av in DEVS:
        sup='已停止支援' if ('2016' in os or '10' in os) else '支援中'
        ip=iip if len(iip)<14 else iip
        rows+=f'<tr data-n="{n}"><td class="cb-col"><input type="checkbox"></td><td>{u}</td><td>{n}</td><td>{ip}</td><td>{eip}</td><td>{os}</td><td>{sup}</td><td>使用者電腦</td><td>{sevtag_score(ex)}</td><td class="col-actions sticky-r"><div class="row-actions"><a class="row-action detail" href="device-detail.html">詳細資訊</a></div></td></tr>'
    table_=f'<div class="table scroll-x"><table style="min-width:1100px"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>'
    up='<div class="overlay" id="upM"><div class="modal"><div class="modal-header">上傳裝置資料</div><div class="modal-body"><div class="upload-drop" id="upDrop"><i class="fa-solid fa-cloud-arrow-up"></i><div>拖曳檔案到這裡，或點擊選擇</div><div class="help">支援 .xlsx、.csv，檔案大小上限 10 MB，可先下載上傳範本</div></div><div class="upload-file" id="upFile" hidden><span class="name">device-import.xlsx</span><span class="size">18 KB</span><button class="btn btn-link btn-sm" id="upRm">移除</button></div></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="upOk" data-close disabled>上傳</button></div></div></div>'
    after=up+confirm_modal('bmC','bmOk')+risk_overlays()+'<div class="overlay" id="fieldM"><div class="modal" style="width:900px"><div class="modal-header">欄位說明</div><div class="modal-body">'+table(['欄位名稱','欄位說明','同步頻率'],[['裝置報到時間','Agent 取得裝置資訊時間','每 15 分鐘更新此欄位資訊'],['裝置軟體資訊同步時間','Agent 將裝置軟體資訊同步至 XDR 的時間，依官方說明，Agent 安裝後會於 24 小時內完成資訊回報','每 15 分鐘更新此欄位資訊'],['軟體資訊完成同步時間','RAVEN 裝置軟體資訊同步完成時間','每日 04:00 － 12:00']],['180px',None,'200px'])+table(['欄位名稱','欄位說明'],[['OS 更新狀態','顯示 LORE 提供的 OS 更新判定，適用 Windows、Linux 與 macOS；無法判定或資料不足時顯示「–」']],['180px',None])+'<p class="dash-note" style="margin-top:var(--space-m)">下次 RAVEN 軟體資訊同步時間：2026/12/10 04:00:00</p></div><div class="modal-footer"><button class="btn btn-primary" data-close>關閉</button></div></div></div>'
    js='<script>(function(){'+toast_js()+SEL_JS+'''var S=selInit(function(n){document.getElementById('bmBtn').disabled=n==0}),pend=null;
document.addEventListener('click',function(e){var o=e.target.closest('.bm-opt');if(!o)return;pend=[o.dataset.f,o.textContent];document.querySelectorAll('.bulk-mark.open').forEach(function(m){m.classList.remove('open')});document.getElementById('bmCT').textContent='確定要將 '+S.names().length+' 台裝置的'+pend[0]+'變更為「'+pend[1]+'」嗎？';openOv('#bmC')});
document.getElementById('bmOk').addEventListener('click',function(){toast('變更成功');S.clear()});
document.getElementById('dlBtn').addEventListener('click',function(){toast('已開始下載裝置資料','info')});
})();</script>'''
    return page('devlist','裝置列表',f'<div class="sheet">{tb}{table_}{pager(13,10)}</div>',SEL_CSS,extra_js=js,after=after,pg='devlist',crumbs=['資訊資產管理','裝置列表'],tabs=False)

def ltable(cols,rows,widths=None):
    return table(cols,rows,widths).replace(' cols-fixed scroll-y" style="--table-max-h:260px"','"')
def labtbl(cols,rows,total,per='5 筆',extra=''):
    """標籤頁內的列表：每頁顯示 chip＋共 N 筆＋表格＋分頁（對照 lab 詳細頁）"""
    return ('<div class="toolbar adv-sec"><div class="toolbar-left"><div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],per)+'</div><span class="count-note">共 '+str(total)+' 筆</span></div></div>'+extra+ltable(cols,rows)+pager(total,int(per.split()[0])))
def ipcell(*ips): return '、'.join(ips)
DEV_ROWS=[('yh-pc-0231','198.51.100.31',('192.0.2.31',),'使用者電腦','Windows 11','資訊處','嚴重 9.8','普'),('yh-sv-0007','198.51.100.7',('192.0.2.7','192.0.2.107'),'伺服器','Linux','衛生處','高 8.7','高'),('yh-sv-0102','198.51.100.102',('192.0.2.102',),'伺服器','Windows Server 2016','警務處','高 7.4','高'),('yh-pc-0455','198.51.100.55',('192.0.2.55',),'使用者電腦','Windows 11','教育處','中 6.1','普'),('yh-pc-0388','198.51.100.88',('192.0.2.88',),'使用者電腦','Windows 10','資訊處','中 5.5','普')]
def sc2(lv,v): return f'<span class="tag tag-{dict(SEV)[lv]}">{lv} {v}</span>'
def _scs(t):
    a,b=t.split(); return sc2(a,b)
def crit(v): return f'<span class="tag tag-{"danger" if v=="高" else "success" if v=="普" else "warning"}">{v}</span>'
def dev_tab_rows(sev_only=False):
    rows=[]
    for n,pub,ips,typ,os_,u,lv,cr in DEV_ROWS:
        rows.append([lnk(n,'device-detail.html'),pub,ipcell(*ips),typ,os_,u,_scs(lv),crit(cr)])
    return rows

def p_devdetail():
    dd=lambda x: ''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a,b in x)
    L=[('單位名稱','銀河市政府－資訊處'),('端點名稱','yh-pc-0231'),('IP','192.0.2.31、192.0.2.131'),('公共 IP 地址','198.51.100.31'),('端點類型','使用者電腦'),('第一次發現時間','2026-06-04 16:01:11'),('裝置報到時間','2026-12-09 12:51:55'),('作業系統版本','10.0.26200.9974'),('OS 更新狀態','<span class="tag tag-gray">未更新</span>'),('隔離狀態','<span class="tag tag-success">正常</span>'),('隔離時間','–'),('作業系統','Windows 11'),('內容狀態','已是最新版本'),('Agent 狀態','已斷線')]
    R=[('運行狀態','已防護'),('Domain','WORKGROUP'),('掃描狀態','無'),('內容發布時間戳','2026-11-18 22:38:30'),('最後內容更新時間','2026-11-25 13:48:48'),('內容版本','2520-44320'),('曝險等級／分數','<span class="tag tag-critical">嚴重 9.8</span>'),('EPSS','<span class="tag tag-danger">100%</span>'),('KEV','<span class="tag tag-info">是</span>'),('裝置關鍵性','<span class="tag tag-success">普</span>'),('裝置報到時間','2026/12/09 12:51:55'),('裝置軟體資訊回報時間','2026/12/09 09:47:22'),('軟體資訊完成同步時間','2026/12/09 12:00:47')]
    info=f'<div class="col-split"><dl class="def-list">{dd(L)}</dl><dl class="def-list">{dd(R)}</dl></div>'
    cvecell=lambda n,k: f'{n} <span class="tag tag-danger">KEV {k}</span>'
    def pk(name,cur,fix): return f'<div class="pk-name">{name}</div><div class="pk-ver">已安裝版本 <code>{cur}</code></div><div class="pk-ver"><span class="tag tag-info">修補版本</span> <code>{fix}</code></div>'
    tp=[['第三方套件','更新',pk('Nova Runtime','1.5.0-1+build20250509','1.8.2'),cvecell(31,2),'否'],['第三方套件','更新',pk('Nova Browser','118.0.5993','124.0.6367'),cvecell(31,2),'否'],['第三方套件','更新',pk('Nova Reader','11.2.0','11.4.1'),cvecell(31,2),'否'],['第三方套件','更新',pk('Nova Archive','5.1.0','5.3.0'),cvecell(31,2),'否'],['第三方套件','更新',pk('Nova Codec','2.4.7','2.6.1'),cvecell(31,2),'否']]
    cols=['分類','類型','處置建議','可修補 CVE','重新開機']
    osrows=[['作業系統','更新','套用安全性更新。 <button class="btn btn-sm btn-secondary" data-open="#osUpd">查看 2 筆升級</button>',cvecell('1,206',15),'是']]
    upd=ltable(['KB／套件','已安裝版本','修補版本'],[['Nova OS 累積更新','10.0.26200.9974','10.0.26200.9988'],['Nova OS 安全性更新','10.0.26200.9974','10.0.26200.9985']],None)
    adv=('<dl class="def-list adv-sum"><dt>資料取得時間</dt><dd>2026-12-09 13:00:06</dd><dt>作業系統</dt><dd>主機尚有 2 項系統更新可安裝至 Nova OS 11 25H2；完成系統更新後須重新開機。</dd></dl>'
      '<div class="adv-bar"><div class="view-toggle" data-view-group="adv"><button class="btn btn-sm btn-primary" data-view="tp">第三方套件</button><button class="btn btn-sm btn-secondary" data-view="os">作業系統</button></div>'
      '<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div></div>'
      '<div data-view-panel="tp" data-view-group="adv"><span class="count-note adv-count">共 19 筆</span>'+ltable(cols,tp,['12%','10%','44%','18%','10%'])+PAGER+'</div>'
      '<div data-view-panel="os" data-view-group="adv" hidden><span class="count-note adv-count">共 1 筆</span>'+ltable(cols,osrows,['12%','10%','44%','18%','10%'])+PAGER+'</div>'
      +drawer('osUpd','更新',upd,CLOSE))
    sw=labtbl(['軟體名稱','Cpe23','資產版本','供應商名稱','曝險等級／分數'],[['Windows 11','cpe:2.3:o:nova:os:10.0.26200.9711:*:*:*:*:*:*:x64:*','10.0.26200.9974','Nova Labs',sc2('低','0.0')],['Nova Meet','–','5.16.2 (22807)','Nova Labs','–'],['Nova Code 1.17.9','–','1.17.9','Nova Labs','–'],['Nova Python 3.11 (64-bit)','–','2023.07-2','Nova Labs','–'],['Nova Chat','–','9.1.2.3379','Nova Labs','–']],59)
    desc=['The email module of Nova Python through 3.11.3 incorrectly parses e-mail addresses that contain a special character. The wron…','The legacy email.utils.parseaddr function in Nova Python through 3.11.4 allows attackers to trigger RecursionError: maximum …','An issue was discovered in Nova Python through 3.11.4. If a path containing bytes is passed to os.path.normpath(), …','An issue was discovered in Nova Python before 3.8.18, 3.9.x before 3.9.18, 3.10.x before 3.10.13, and 3.11.x before 3.11.5. I…','The incremental HTML parser (html.parser.HTMLParser) allows for CPU denial-of-service through repeated unterminated mark…']
    cv=labtbl(['CVE 編號','描述','發布日期','曝險等級／分數','類型'],[[lnk(c,'cve-detail.html'),f'<span class="cve-desc">{d}</span>',dt,sc2('低',v),'software'] for (c,dt,v),d in zip([('CVE-2023-27043','2023-04-19 00:15:07','0.1'),('CVE-2023-36632','2023-06-25 18:15:09','0.1'),('CVE-2023-41105','2023-08-23 07:15:08','0.2'),('CVE-2023-40217','2023-08-25 01:15:09','0.0'),('CVE-2026-15308','2026-07-09 17:16:58','0.1')],desc)],1424)
    kb=labtbl(['KB ID','更新種類','嚴重等級','建議安裝','已被取代','發布日期'],[[lnk('KB5135566','ms-update-detail.html'),'安全性更新',tag('嚴重'),yn2('是'),'–','2026-12-08'],[lnk('KB5135659','ms-update-detail.html'),'熱修補',tag('嚴重'),yn2('是'),'–','2026-12-08'],[lnk('KB5132057','ms-update-detail.html'),'預覽版','未分級',yn2('否'),'由 KB5135566 涵蓋','2026-11-19'],[lnk('KB5135385','ms-update-detail.html'),'獨立更新',tag('高'),yn2('是'),'–','2026-11-10'],[lnk('KB5141820','ms-update-detail.html'),'獨立更新',tag('高'),yn2('是'),'–','2026-12-08']],5)
    return detail_page('devdetail','devlist','device-list.html','裝置列表','yh-pc-0231 的詳細資訊','yh-pc-0231',[('詳細資訊',info),('處置建議',adv),('軟體列表',sw),('CVE 列表',cv),('未安裝的安全性更新',kb)],'.adv-sum{margin:0 0 var(--space-m)}.adv-bar{display:flex;align-items:center;gap:var(--space-s);margin-bottom:var(--space-xs)}.adv-bar .filter-chips{margin:0}.adv-count{display:block;margin-bottom:var(--space-xs)}.pk-name{margin-bottom:var(--space-xxs)}.pk-ver{margin-top:var(--space-xxs);font:var(--weight-regular) var(--text-caption2)}.pk-ver code{font-family:ui-monospace,Menlo,monospace}.cve-desc{text-decoration:underline;display:block;max-width:560px}.adv-sec{margin-bottom:var(--space-xs)}.adv-sec .toolbar-left{align-items:center}')


def yn2(v): return f'<span class="tag tag-{"danger" if v=="是" else "gray"}">{v}</span>'

LV={'極高':'critical','高':'danger','中':'warning','低':'success'}
def sc(lv,v): return f'<span class="tag tag-{LV[lv]}">{lv} {v}</span>'
def num(v,c=None):
    f=float(str(v).rstrip('%'))
    cls='critical' if f>=9 else 'danger' if f>=7 else 'warning' if f>=4 else 'success'
    return f'<span class="tag tag-{cls}">{v}</span>'
def pct(v):
    f=float(v.rstrip('%')); cls='critical' if f>=90 else 'danger' if f>=70 else 'warning' if f>=40 else 'success'
    return f'<span class="tag tag-{cls}">{v}</span>'
def yn(v): return f'<span class="tag tag-{"info" if v=="是" else "gray"}">{v}</span>'
def lnk(t,href='#'): return f'<a class="row-action detail" href="{href}">{t}</a>'

def gen_filter():
    f=lambda l,c:f'<div class="field"><label>{l}</label>{c}</div>'
    sel=lambda o:'<select class="input-native" style="width:100%">'+''.join(f'<option>{x}</option>' for x in o)+'</select>'
    body=f('關鍵字','<input class="input" placeholder="請輸入關鍵字">')+f('資料日期範圍',sel(['30 天','7 天','90 天']))+f('單位',sel(['請選擇單位']+UNITS))+f('曝險等級',sel(['請選擇曝險等級','嚴重','高','中','低']))+'<label class="checkbox-row"><input type="checkbox"> 包含子單位</label> <label class="checkbox-row"><input type="checkbox" checked> 僅顯示上架裝置</label> <label class="checkbox-row"><input type="checkbox"> KEV</label>'
    return drawer('genFilter','內容篩選',body,'<span class="footer-left"><button class="btn btn-text" data-close>清空</button></span><button class="btn btn-secondary" data-close>關閉</button><button class="btn btn-primary" data-close>確認</button>')
def toolbar(left,right=''): return f'<div class="toolbar"><div class="toolbar-left">{left}</div><div class="toolbar-actions">{right}<button class="btn btn-sm btn-secondary btn-icon" title="內容篩選" data-open="#genFilter"><i class="fa-solid fa-filter"></i></button></div></div>'
def cfg_chips(n=100,total=43): return f'<div class="filter-chips">'+chip('日期範圍',['7 天','30 天','90 天'],'30 天')+chip('單位',['全部']+UNITS,'全部')+chip('每頁顯示',['10 筆','20 筆','50 筆','100 筆'],f'{n} 筆')+f'</div><span class="count-note">共 {total} 筆</span>'
def list_page(key,fname,title,crumbs,cols,rows,left,right='',cb=True,minw=1200,drawer=None,hasact=True,js='',css=''):
    th=('<th class="cb-col"><input type="checkbox"></th>' if cb else '')+''.join(f'<th>{c} <i class="fa-solid fa-sort"></i> <i class="fa-solid fa-filter"></i></th>' for c in cols)+('<th class="col-actions">操作</th>' if hasact else '')
    tb=''
    for r in rows:
        tb+=f'<tr data-n="{re.sub("<[^>]+>","",str(r[1])) if len(r)>1 else ""}">'+('<td class="cb-col"><input type="checkbox"></td>' if cb else '')+''.join(f'<td>{c}</td>' for c in r)+('<td class="col-actions"><div class="row-actions"><span class="row-action detail" data-open="#rowDrawer">詳細資訊</span></div></td>' if hasact else '')+'</tr>'
    dr=drawer or ''
    return page(key,title,f'<div class="sheet">{toolbar(left,right)}<div class="table scroll-x"><table style="min-width:{minw}px"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>{PAGER}</div>',css,extra_js=js,after=dr+gen_filter(),pg=key,crumbs=crumbs,tabs=False)
def row_drawer(title,cols,row):
    return drawer('rowDrawer',title,dl(*zip(cols,row)),DETAIL_CLOSE)
CR=lambda t:['資訊資產管理',t]
def p_avmgmt():
    cols=['單位名稱','設備名稱','外部 IP','內部 IP','作業系統','類別','防毒啟用狀態','防毒狀態','防毒軟體版本','引擎版本','病毒碼版本','病毒碼前次更新時間','前次掃描時間','前次掃描結果']
    off='<span class="tag tag-danger">未啟用</span>'; on='<span class="tag tag-info">啟用</span>'; up='<span class="tag tag-danger">待更新</span>'
    rows=[]
    for i,(n,u,eip,iip,os,ex,m1,m2,av) in enumerate(DEVS):
        e=i%3!=0
        rows.append([u,n,eip,iip,os,'使用者電腦' if e else '資通系統',on if e else off,up if e else '–','4.18.2302.%d'%(2+i) if e else '–','1.1.2000%d.%d'%(2+i,2+i) if e else '–','1.383.37%d.%d'%(2+i,2+i) if e else '–','2026/11/06 15:35:20','2026/11/06 15:35:20' if not e else '–','–' if not e else f'<span class="row-action action">0</span>'])
    left=cfg_chips(10,len(rows)*7)
    return list_page('avmgmt','av-mgmt','防毒軟體管理',CR('防毒軟體管理'),cols,rows,left,''.join(f'<button class="btn btn-sm btn-secondary av-act" data-a="{a}" disabled>{a}</button>' for a in ['套用群組','套用標籤','排程設定','掃描']),minw=1500,drawer=row_drawer('yh-pc-0231',cols,rows[1])+confirm_modal('scC','scOk'),js=av_js(),css=SEL_CSS)
def p_cpe():
    units=[(0,'銀河市政府',True,''),(1,'資訊處',True,'127.0.0.1'),(2,'子部門',None,''),(2,'子部門',None,''),(2,'子部門',None,''),(1,'民政處',False,''),(1,'警務處',False,'127.0.0.1'),(1,'衛生處',False,''),(1,'教育處',False,''),(1,'財政處',False,'127.0.0.1'),(1,'工務處（標記刪除）',False,''),(0,'銀河市教育局',False,'')]
    rows=''
    for lv,n,ex,ip in units:
        ic='' if ex is None else f'<i class="fa-solid fa-angle-{"down" if ex else "right"}" style="width:16px;display:inline-block"></i> '
        gray=' style="color:var(--text-disable)"' if '刪除' in n else ''
        rows+=f'<tr><td style="padding-left:{16+lv*24}px"{gray}>{ic}{n}</td><td>{ip}</td><td><button class="btn btn-sm btn-secondary">下載 <i class="fa-solid fa-angle-down"></i></button></td></tr>'
    body=f'<div class="sheet" style="max-width:880px;margin:0 auto"><div class="table"><table><thead><tr><th>組織名稱 <i class="fa-solid fa-sort"></i> <i class="fa-solid fa-filter"></i></th><th>拋轉器 IP <i class="fa-solid fa-sort"></i></th><th>操作</th></tr></thead><tbody>{rows}</tbody></table></div></div>'
    return page('cpe','軟體 CPE 列表',body,'',pg='cpe',crumbs=CR('軟體 CPE 列表'),tabs=False)
SW=[('log4j','apache','–','極高',20,'10','98%','是'),('log4j','apache','–','極高',18,'9.1','71%','否'),('jdk','oracle','cpe:2.3:a:oracle:jdk:1.5.0:-:*:*:*:*:*:*','高',17.8,'8.1','55%','是'),('jdk','oracle','cpe:2.3:a:oracle:jdk:1.5.0:-:*:*:*:*:*:*','中',17,'5','1%','否'),('jre','oracle','oracle','低',10,'3.9','0','否')]

def lab_list(key,fname,title,crumbs,cols,rows,row1,row2,score=False,minw=1100,op='<span class="row-action detail" data-open="#rowDrawer">詳細資訊</span>'):
    th=''.join(f'<th>{c} <i class="fa-solid fa-sort"></i></th>' for c in cols)+'<th class="col-actions sticky-r">操作</th>'
    tb=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+f'<td class="col-actions sticky-r"><div class="row-actions">{o}</div></td></tr>' for r,o in rows)
    body=f'<div class="sheet">{row1}{row2}<div class="table scroll-x"><table style="min-width:{minw}px"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>{PAGER}</div>'
    first=[c for c in rows[0][0]]
    after=row_drawer(title,cols,first)+(risk_overlays() if score else gen_filter())
    return page(key,title,body,'',extra_js=DEMO_JS,after=after,pg=key,crumbs=crumbs,tabs=False)
def lab_sel(c,o=('7 天','30 天','90 天')): return '<select class="input-native input-sm" style="width:160px">'+''.join(f'<option{" selected" if x==c else ""}>{x}</option>' for x in o)+'</select>'
MODEL='<div class="view-toggle"><button class="btn btn-sm btn-primary">綜合指標</button><button class="btn btn-sm btn-secondary">CVSS</button></div>'
def fbtn(score): return f'<button class="btn btn-sm btn-secondary btn-icon" title="內容篩選" aria-label="內容篩選" data-open="#{"filterDrawer" if score else "genFilter"}"><i class="fa-solid fa-filter"></i></button>'
SCOREBTN='<button class="btn btn-sm btn-secondary" data-open="#scoreModal">風險等級分數表</button>'
DLBTN='<button class="btn btn-sm btn-secondary" data-demo="下載">下載</button>'
def cnt(n,pp): return '<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆','100 筆'],f'{pp} 筆')+f'</div><span class="count-note">共 {n} 筆</span>'
def p_alertlist():
    names=['Unfamiliar sign-in properties','External user file activity','Suspicious process','Impossible travel','Malware detected','Password spray']
    st={'已解決':'info','未解決':'danger','解決中':'warning'}
    import datetime as _dt
    CATS=['探索','憑證存取','威脅管理','外流','資訊控管','初始存取']; SRCS=['AAD Identity Protection','MDO','MDE','MDI']; SVN=['嚴重','高','中','低','資訊']
    ssn=['已解決','未解決','解決中']
    sel=[a for a in ALERTS if a[0]<30]
    rows=[]
    for k,a in enumerate(sel):
        d=_dt.datetime(2026,12,15,9,0,0)-_dt.timedelta(days=a[0],minutes=k*7%600)
        ss_=ssn[(k*5+a[2])%3]
        rows.append(([DEVX[a[5]][0],str(1000+k*37%9000),names[(k+a[3])%6],tag(SVN[a[2]]),CATS[a[3]],f'<span class="tag tag-{st[ss_]}">{ss_}</span>',SRCS[a[4]],'–',d.strftime('%Y/%m/%d %H:%M:%S')],'<a class="row-action detail" href="alert-detail.html">詳細資訊</a>'))
    r1='<div class="toolbar"><div class="toolbar-left">'+cnt(len(sel),10)+'</div><div class="toolbar-actions">'+DLBTN+fbtn(False)+'</div></div>'
    return lab_list('alertlist','alert-list','警示列表',CR('警示列表'),['主機名稱','事件編號','警示名稱','風險等級','類別','警示狀態','偵測來源','指定處理者','警示建立時間'],rows,r1,'',minw=1300)
def swdev(names):
    if len(names)<=3: return '、'.join(names)
    return '、'.join(names[:3])+'<br><span class="row-action detail">更多 <i class="fa-solid fa-caret-down"></i></span>'
def p_swlist():
    D=[d[0] for d in DEVS]
    data=[('Nova Office','1.1.0 (38)','Nova Software','OS_WINDOWS','–','–','–',D[:1]),('Nova Browser','17.6','Nova Software','OS_MAC','中 5.7','8.58%','否',D[1:3]),('Orion Archive 26.03 (x64)','26.03','Orion Systems','OS_WINDOWS','–','–','–',D[:5]),('Helix Console','–','–','OS_MAC','–','–','–',D[3:4]),('log4j','–','apache','OS_LINUX','極高 20','98%','是',D[4:5])]
    rows=[([n,v,vd,pf,(sc(sv.split()[0],sv.split()[1]) if sv!='–' else '–'),(pct(e) if e!='–' else '–'),(yn(k) if k!='–' else '–'),swdev(dv)],'<a class="row-action detail" href="software-detail.html">詳細資訊</a>') for n,v,vd,pf,sv,e,k,dv in data]
    r1='<div class="toolbar"><div class="toolbar-left"><span>請選擇資料日期範圍</span>'+lab_sel('30 天')+MODEL+'</div><div class="toolbar-actions">'+SCOREBTN+'<button class="btn btn-sm btn-secondary" data-demo="下載">下載 <i class="fa-solid fa-angle-down"></i></button></div></div>'
    r2='<div class="toolbar"><div class="toolbar-left">'+cnt(1762,5)+'</div><div class="toolbar-actions">'+fbtn(True)+'</div></div>'
    return lab_list('swlist','software-list','軟體列表',CR('軟體列表'),['軟體名稱','資產版本','供應商名稱','軟體平台','曝險等級／分數','EPSS','KEV','裝置列表'],rows,r1,r2,score=True,minw=1300)
def p_cvelist():
    desc=['Nova Browser allows remote attackers to obtain sensitive information via a crafted web s…','Orion Explorer 11 and Nova Browser allow remote attackers to spoof web cont…','The RegEx class in the XSS filter in Nova Browser allows remote attackers to conduct cro…','The PDF library in Nova Browser; Nova OS 8.1; Nova Server 2012 and R2 allows remote…','Nova Explorer 11 and Nova Browser allow remote attackers to spoof web cont…']
    lv=[('低',1.6,'36.77%'),('低',0.4,'8.58%'),('低',2.6,'41.80%'),('低',2.3,'31.23%'),('低',0.4,'9.15%')]
    rows=[([f'CVE-2017-00{11+i}',f'<a class="row-action detail" href="cve-detail.html" style="text-decoration:underline">{d}</a>',sc(l,v),pct(e),yn('否'),'software','2017-03-17<br>00:59:00.0'],'<a class="row-action detail" href="cve-detail.html">詳細資訊</a>') for i,(d,(l,v,e)) in enumerate(zip(desc,lv))]
    r='<div class="toolbar"><div class="toolbar-left">'+MODEL+cnt(10277,10)+'</div><div class="toolbar-actions">'+SCOREBTN+DLBTN+fbtn(True)+'</div></div>'
    return lab_list('cvelist','cve-list','CVE 列表',CR('CVE 列表'),['CVE 編號','描述','曝險等級／分數','EPSS','KEV','類型','發布日期'],rows,r,'',score=True,minw=1200)
def p_mslist():
    dv=['yh-pc-0231']*5
    kb=[('KB5054156','2025-12-03 00:00:00.0',''),('KB5121794','',''),('KB5127694','',''),('KB5132688','2026-11-11 00:00:00.0',''),('KB5047486','2025-07-16 00:00:00.0','https://go.microsoft.com/fwlink/?linkid=2181179&amp;clcid=0x409')]
    rows=[([d,k,t,(f'<a class="row-action action" href="#">{u}</a>' if u else '')],'<a class="row-action detail" href="ms-update-detail.html">詳細資訊</a>') for d,(k,t,u) in zip(dv,kb)]
    r1='<div class="toolbar"><div class="toolbar-left"><span>請選擇資料日期範圍</span>'+lab_sel('30 天')+'</div><div class="toolbar-actions"><button class="btn btn-sm btn-secondary" data-demo="匯出當前">匯出當前 <i class="fa-solid fa-angle-down"></i></button>'+fbtn(False)+'</div></div>'
    r2='<div class="toolbar"><div class="toolbar-left">'+cnt(81,5)+'</div></div>'
    return lab_list('mslist','ms-update-list','安全性更新紀錄',CR('安全性更新紀錄'),['裝置名稱','安全性更新編號','安裝時間','安全性更新說明連結'],rows,r1,r2,minw=1000)
def p_linuxadv():
    cols=['公告編號','供應商','標題','嚴重程度','發行日期','受影響套件']
    sv=[('高','danger'),('未知','gray'),('中','warning'),('低','success'),('低','success')]
    pk='<span class="tag tag-gray">git</span> <span class="tag tag-gray">mongodb</span> <span class="tip" data-tip="另有 2 個套件"><span class="row-action detail">+2</span></span>'
    rows=[[lnk('8064-1'),'Ubuntu',t,f'<span class="tag tag-{c}">{l}</span>','2026/11/06',pk] for t,(l,c) in zip(['MongoDB vulnerabilities']*3+['Linux kernel (FIPS) vulnerabilities']*2,sv)]
    left='<div class="view-toggle multi-select"><button class="btn btn-sm btn-primary">Ubuntu</button><button class="btn btn-sm btn-secondary">RedHat</button><button class="btn btn-sm btn-primary">Debian</button></div><div class="input input-sm toolbar-search"><input type="text" placeholder="公告編號、標題、描述等"><i class="fa-solid fa-magnifying-glass"></i></div><div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span>'
    return list_page('linuxadv','linux-advisory-list','Linux 安全公告',CR('Linux 安全公告'),cols,rows,left,cb=False,minw=1100,hasact=False)


def p_baseline():
    def card_pair(name):
        c1=card(2,name,tools('table','exp','more'),pie([('通過',71,CH[0]),('未通過',29,CH[2])],donut=False,size=150)+'<div class="dash-note" style="text-align:right">通過率 71%</div>')
        c2=card(4,f'安全基準通過率趨勢 － {name}',tools('exp'),area([[0,63,56,52,66,78,77,77],[100]*8],[CH[0],CH[2]],h=170)+legend([('通過',CH[0]),('未通過',CH[2])]))
        return c1+c2
    t=table(['配置名稱','基準類型','基準名稱','系統平台','通過裝置','狀態','合規等級'],[['demo-win11','CIS','v2.0.0-windows_11-10.0.22621','Windows 11','0 / 3','<span class="tag tag-gray">啟動</span>','Level 2 －－ Member Server'],['demo-srv2012','CIS','v3.0.0-windows_server_2012_r2_ms','Windows Server 2012 R2','4 / 11','<span class="tag tag-gray">啟動</span>','Level 2 －－ Member Server']],[None,'90px',None,'180px','100px','80px','200px'])
    return page('baseline','安全基準',dash(card_pair('demo-win11'),card_pair('demo-srv2012'),card(6,'',tools(),t,toggle='<h3>配置清單</h3>',cls='card')),'',pg='baseline',crumbs=['安全基準'],tabs=False)
def p_swpolicy():
    k=kpis(kpi('啟用中政策',('22','個','',None),),kpi('檢查裝置總數',('1,248','台','',None)),kpi('違規裝置數',('312','台','is-danger',None)),kpi('關注裝置數',('276','台','is-warning',None)))
    cols=['政策名稱','政策類型','軟體名稱','供應商','版本條件','影響裝置數','狀態','最後回報時間']
    ty=lambda t:f'<span class="tag tag-gray">{t}</span>'
    st=lambda t:f'<span class="tag tag-{"danger" if t=="未啟用" else "info"}">{t}</span>'
    data=[('禁止 AbcDesk','禁止軟體','AbcDesk','AbcDesk Software','–','523','未啟用'),('關注 TestViewer','關注軟體','TestViewer','TestViewer GmbH','–','312','啟用'),('Chrome 最低版本 140','最低版本','Google Chrome','Google LLC','>= 140.0.7339.80','1,032','啟用'),('關注 9-Zip','關注軟體','9-Zip','Igor Page','–','892','啟用'),('禁止 uTable','禁止軟體','uTable','BitTable, Inc','–','98','未啟用')]
    rows=[[a,ty(b),c,d,e,f_,st(g),'2026/11/20 10:30'] for a,b,c,d,e,f_,g in data]
    left='<div class="filter-chips">'+chip('每頁顯示',['10 筆','50 筆','100 筆'],'100 筆')+chip('政策類型',['全部','禁止軟體','關注軟體','最低版本'],'全部')+chip('狀態',['全部','啟用','未啟用'],'全部')+'</div><span class="count-note">共 28 筆</span>'
    right='<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增軟體政策報表</button><button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增政策</button>'
    th=''.join(f'<th>{c} <i class="fa-solid fa-sort"></i> <i class="fa-solid fa-filter"></i></th>' for c in cols)+'<th class="col-actions">操作</th>'
    tb=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'<td class="col-actions"><div class="row-actions"><span class="row-action detail" data-open="#rowDrawer">詳細資訊</span><span class="row-action action">編輯</span><span class="row-action danger">刪除</span></div></td></tr>' for r in rows)
    body=f'<div class="sheet">{toolbar(left,right)}{k}<div style="height:16px"></div><div class="table scroll-x"><table style="min-width:1200px"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>{PAGER}</div>'
    return page('swpolicy','軟體管理政策',body,'',after=row_drawer('禁止 AbcDesk',cols,rows[0]),pg='swpolicy',crumbs=['軟體管理','軟體管理政策'],tabs=False)
def p_incident_old(): pass


def simple_list(key,fname,title,cols,rows,chart,left,right='',minw=1400,rowtitle='詳細資訊',act=None,after='',js=''):
    th='<th class="cb-col"><input type="checkbox"></th>'+''.join(f'<th>{c} <i class="fa-solid fa-sort"></i> <i class="fa-solid fa-filter"></i></th>' for c in cols)+('<th class="col-actions sticky-r">操作</th>' if act else '')
    tb=''.join('<tr><td class="cb-col"><input type="checkbox"></td>'+''.join(f'<td>{c}</td>' for c in r)+(f'<td class="col-actions sticky-r"><div class="row-actions">{act}</div></td>' if act else '')+'</tr>' for r in rows)
    body=f'<div class="sheet">{toolbar(left,right)}{chart}<div class="table scroll-x"><table style="min-width:{minw}px"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>{PAGER}</div>'
    return page(key,title,body,'',extra_js=js,after=row_drawer(rowtitle,cols,rows[0])+after+gen_filter(),pg=key,crumbs=[title],tabs=False)
def chart_sec(title,inner,tl='exp'): return f'<div class="section"><div class="chart-head"><h3 class="section-title" style="margin:0">{title}</h3>{tools(*tl.split(","))}</div>{inner}</div>'
EXPORT='<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-download"></i> 案件匯出</button>'
def p_devoverview():
    cols=['設備名稱','設備狀態','最後事件時間','Organization','Type','Service','DLC','Direction','Frequency','IP','備註']
    ok='<span class="tag tag-success">成功</span>'
    rows=[['Defender For Cloud',ok,'2026/11/06 15:35:20','銀河市政府',tp,'Cloud Service','1.2.3',os_,fr,ip,'<span class="row-action detail" data-open="#rmk">備註</span>'] for tp,os_,fr,ip in [('–','Windows 10','資通系統','–'),('<span class="tag tag-danger">待更新</span>','Windows Server 2016','使用者電腦','4.18.2302.2'),('–','Windows 10','資通系統','–'),('<span class="tag tag-danger">待更新</span>','Windows 10','使用者電腦','4.18.2302.4'),('<span class="tag tag-danger">待更新</span>','Windows 10','資通系統','4.18.2302.6')]]
    ch=chart_sec('設備狀態分布',stacked(['11/02','11/03','11/04','11/05','11/06'],[[8,1],[9,0],[8,2],[9,1],[8,3]],[SEVC['低'],SEVC['高']],12,120)+legend([('成功',SEVC['低']),('待更新',SEVC['高'])]),'exp')
    left='<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span>'
    note='1 – VPN：相同帳號多次登入失敗\n發現超過 3 小時沒有日誌的設備\n共有 2 個設備異常\n事件單號：2634\n風險等級：低'
    m=f'<div class="overlay" id="rmk"><div class="modal" style="width:640px"><div class="modal-header">備註</div><div class="modal-body"><textarea class="input" id="rmkIn" rows="8" aria-label="備註">{note}</textarea></div><div class="modal-footer"><div class="footer-left"><button class="btn btn-text" id="rmkClr">清空</button></div><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="rmkOk" data-close>儲存</button></div></div></div>'
    js='<script>(function(){'+toast_js()+'''var t=document.getElementById('rmkIn'),c=document.getElementById('rmkClr');function u(){c.disabled=!t.value}t.addEventListener('input',u);u();c.addEventListener('click',function(){t.value='';u();t.focus()});document.getElementById('rmkOk').addEventListener('click',function(){toast('備註已儲存')})})();</script>'''
    return simple_list('devoverview','device-overview','設備總覽',cols,rows,ch,left,EXPORT,1500,after=m,js=js)
def p_threatintel():
    cols=['編號','IP','Risk','VT_Value','VT_Total','Create Date','Update Date','Reg Org','Reg Country','Reg Name']
    rk=lambda v:f'<span class="tag tag-{"danger" if v>=80 else "warning" if v>=10 else "success"}">{v}</span>'
    data=[(440,'198.51.100.14',100,0,95,'BIZZ-ID','Indonesia','APNIC'),(441,'198.51.100.27',10,13,95,'Example Networks','United States','ARIN'),(442,'198.51.100.33',100,12,95,'Sample Technology Co.','Italy','RIPE'),(445,'198.51.100.58',10,9,5,'–','Taiwan','APNIC'),(554,'198.51.100.91',3,0,35,'Example Networks','EU','RIPE')]
    rows=[[str(a),b,rk(r),str(v),str(t),'2026/11/05','2026/11/05',o,c,n] for a,b,r,v,t,o,c,n in data]
    ch=chart_sec('風險等級分布',stacked(['11/02','11/03','11/04','11/05','11/06'],[[6,2,1],[5,1,0],[7,2,2],[4,3,1],[6,2,1]],[SEVC['低'],SEVC['中'],SEVC['高']],12,120)+legend([('低',SEVC['低']),('中',SEVC['中']),('高',SEVC['高'])]),'exp')
    left='<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span>'
    return simple_list('threatintel','threat-intel','威脅情報',cols,rows,ch,left,EXPORT,1500)
def p_caselist():
    cols=['事件編號','主單號','廠商','終端客戶','區域','群組','事件描述','威脅等級','帳號','事件來源','目的 IP']
    th=lambda v:f'<span class="tag tag-{"critical" if v>=9 else "danger" if v>=7 else "warning" if v>=4 else "success"}">{v}</span>'
    d=[('–','–',10,'–'),('4.18.34','1.1.20002.2',9.1,'198.51.100.37'),('–','–',8.1,'–'),('4.18.34','1.1.20004.4',5,'198.51.100.38'),('4.18.34','1.1.20008.8',3.9,'198.51.100.39')]
    rows=[[a,b,'示範廠商','銀河市政府','台北' if False else '銀河市','資訊處群組','偵測到異常登入行為',th(l),'user%04d'%(23+i),['Windows 10','Windows Server 2016','Windows 10','Windows 10','Windows 10'][i],ip] for i,(a,b,l,ip) in enumerate(d)]
    ch=chart_sec('高風險警示數',stacked(['05/02','05/03','05/04','05/05','05/06','05/07','05/08','05/09','05/10','05/11'],[[6,2],[3],[10],[3,4],[10],[1,9],[10],[6,2],[3],[10]],[CH[0],SEVC['中']],10,120)+legend([('P3',CH[0]),('P4',SEVC['中'])]),'exp')
    left='<div class="filter-chips">'+chip('開始日期',['2026/11/01'],'2026/11/01')+chip('結束日期',['2026/11/11'],'2026/11/11')+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span>'
    return simple_list('caselist','case-list','案件清單',cols,rows,ch,left,EXPORT+'<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-rotate"></i> 資料同步</button>',1700,act='<a class="row-action detail" href="case-detail.html">詳細資訊</a>')


def p_alertdetail():
    L=[('單位名稱','銀河市政府－資訊處'),('設備名稱','yh-pc-0231'),('設備類別','使用者電腦'),('警示編號','da638019275453519159_1532348593'),('警示名稱','Unfamiliar sign-in properties'),('警示描述','使用者從不常見的位置登入'),('事件編號','643'),('調查編號','1015'),('調查狀態','<span class="tag tag-info">Benign</span>'),('指定處理者','–'),('警示建立時間','2026-10-27 10:34:30'),('事件最後觸發時間','2026-10-27 10:34:30'),('事件首次觸發時間','2026-10-27 10:34:30'),('警示前次更新時間','2026-10-27 10:34:30'),('解決時間','2026-10-27 10:34:30')]
    R=[('設備群組名稱','–'),('偵測技術','T1036、T1543.003、T1569.002、T1547.011'),('嚴重等級',tag('中')),('警示狀態','<span class="tag tag-info">已解決</span>'),('警示誤確分類','–'),('警示分類','–'),('警示類型','Persistence'),('偵測來源','WindowDefenderAtp'),('威脅家族名稱','–'),('威脅名稱','–'),('MDE 設備名稱','cfe6f3cde603d2e1e73e8625eb62a9852fc70b6'),('設備名稱','yh-pc-0231.example.org'),('AzureAD 編號','a71b61b1-708c-50f4-9dc50bc9894cd353'),('觸擊檢測器編號','a71b61b1-708c-50f4-9dc50bc9894cd353')]
    dd=lambda x: ''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a,b in x)
    users=table(['使用者名稱','使用者網域'],[['user0023','YH'],['user0045','YH']])
    notes=table(['Evidence Creation Time','建立者','建立時間'],[['–','–','–']])
    ev=[('ActorProcessInstanceId','Adswl05eNrYAABAUAAAAAA=='),('CausalityActorProcessExecutionTimeDateTime','C:\\WINDOWS\\system32\\svchost.exe -k LocalServiceAndNoImpersonation -p -s FDResPub'),('ActorProcessImageMd5','6d32c214dff967fc889a705d0b77cfa0'),('CausalityActorProcessImageSha256','89c291326e2017e25a206a4ed135267adbb5839cdf730936f3d4af948195256e'),('ContainsFeaturedUser','No'),('CausalityActorProcessImageName','System'),('CausalityActorProcessSignatureVendor','Microsoft Corporation'),('CausalityActorProcessCommandLine','C:\\WINDOWS\\system32\\svchost.exe -k LocalServiceAndNoImpersonation -p -s FDResPub')]
    evt=table(['欄位','值'],[[f'<b>{a}</b>',b] for a,b in ev],['35%',None])
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>yh-pc-0231 的詳細資訊</h1></div></div><div class="col-split"><dl class="def-list">{dd(L)}</dl><dl class="def-list">{dd(R)}</dl></div><div class="section"><h3 class="section-title">關聯使用者</h3>{users}</div><div class="section"><h3 class="section-title">警示備註內容</h3>{notes}</div><div class="section"><h3 class="section-title">證據清單</h3>{evt}</div><div class="sheet-footer"><a class="btn btn-secondary" href="alert-list.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    return page('alertdetail','警示詳細資訊',body,'.col-split dl{margin:0}',pg='alertlist',crumbs=['資訊資產管理',{'label':'警示列表','href':'alert-list.html'},'yh-pc-0231 的詳細資訊'],tabs=False)


def detail_page(key,pg,back,listname,title,crumb,tabs,extra_css=''):
    bar='<div class="page-tabs">'+''.join(f'<button class="page-tab{" active" if i==0 else ""}" data-panel="t{i}">{t}</button>' for i,(t,_) in enumerate(tabs))+'</div>'
    pn=''.join(f'<section class="tab-panel" data-panel-id="t{i}"{"" if i==0 else " hidden"}>{h}</section>' for i,(_,h) in enumerate(tabs))
    head=f'<div class="page-head"><div class="page-head-row"><h1>{title}</h1></div></div>' if title else ''
    body=f'<div class="sheet">{head}{bar}{pn}<div class="sheet-footer"><a class="btn btn-secondary" href="{back}"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    return page(key,title or crumb,body,'.col-split dl{margin:0}.ext-link{margin-right:var(--space-m)}'+extra_css,pg=pg,crumbs=['資訊資產管理',{'label':listname,'href':back},crumb],tabs=False)
def ddl(pairs): return '<dl class="def-list">'+''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a,b in pairs)+'</dl>'
EXT=lambda t:f'<a class="row-action detail ext-link" href="#"><i class="fa-solid fa-arrow-up-right-from-square"></i> {t}</a>'
def aff_dev_table(): return table(['單位','裝置名稱','裝置類別','作業系統','風險等級／分數'],[[u,lnk(n),'使用者電腦' if 'pc' in n else '伺服器',os_,tag(sv)] for n,u,ip,os_,a,sv in HOSTS],None)
def devcols(): return ['裝置名稱','公共 IP 地址','IP','裝置類型','作業系統','組織名稱','曝險等級／分數','裝置關鍵性']
def p_swdetail():
    L=ddl([('軟體名稱','log4j'),('供應商名稱','apache'),('資產版本','2.13.1.0'),('軟體平台','OS_WINDOWS'),('軟體官網','–'),('解除安裝路徑','–')])
    R=ddl([('軟體更新資訊','–'),('曝險等級／分數',sc2('嚴重','20')),('CVSS',num('10')),('EPSS',pct('98%')),('KEV',yn('是'))])
    info=f'<div class="col-split">{L}{R}</div>'
    dv=labtbl(devcols(),dev_tab_rows(),5)
    cve=labtbl(['CVE 編號','描述','發布日期','曝險等級／分數','CVSS V3','CVSS V2','類型'],[[lnk(f'CVE-2021-4422{i}','cve-detail.html'),'<span class="cve-desc">Apache Log4j2 JNDI features do not protect against attacker controlled LDAP and other JNDI related endpoints.</span>','2021-12-10 10:15:09',sc2('嚴重','20'),num('10'),num('9.3'),'software'] for i in range(2)],2)
    return detail_page('swdetail','swlist','software-list.html','軟體列表','log4j','log4j',[('詳細資訊',info),('裝置列表',dv),('CVE 列表',cve)],'.cve-desc{text-decoration:underline;display:block;max-width:420px}.adv-sec{margin-bottom:var(--space-xs)}.adv-sec .toolbar-left{align-items:center}')
def p_cvedetail():
    L=ddl([('CVE 編號','CVE-2021-44228'),('描述','<textarea class="input" rows="6" readonly>Apache Log4j2 JNDI features do not protect against attacker controlled LDAP and other JNDI related endpoints. An attacker who can control log messages or log message parameters can execute arbitrary code loaded from LDAP servers.</textarea>'),('曝險等級／分數',sc2('嚴重','20'))])
    R=ddl([('EPSS',pct('98%')),('KEV',yn('是')),('更新時間','2026-11-06 15:35:20.0'),('發布日期','2021-12-10 10:15:09.0')])
    info=f'<div class="col-split">{L}{R}</div>'
    dv=labtbl(devcols(),dev_tab_rows(),19)
    sw=labtbl(['軟體名稱','Cpe23','供應商名稱','資產版本','曝險等級／分數'],[['log4j','cpe:2.3:a:apache:log4j:2.13.1:*:*:*:*:*:*:*','apache','2.13.1.0',sc2('嚴重','20')],['log4j','cpe:2.3:a:apache:log4j:2.14.0:*:*:*:*:*:*:*','apache','2.14.0',sc2('嚴重','20')],['log4j','cpe:2.3:a:apache:log4j:2.15.0:*:*:*:*:*:*:*','apache','2.15.0',sc2('高','17.8')],['log4j','cpe:2.3:a:apache:log4j:2.12.1:*:*:*:*:*:*:*','apache','2.12.1',sc2('嚴重','20')],['log4j','cpe:2.3:a:apache:log4j:2.11.2:*:*:*:*:*:*:*','apache','2.11.2',sc2('嚴重','20')]],16)
    return detail_page('cvedetail','cvelist','cve-list.html','CVE 列表','CVE-2021-44228 的詳細資訊','CVE-2021-44228',[('詳細資訊',info),('裝置列表',dv),('軟體列表',sw)],'.adv-sec{margin-bottom:var(--space-xs)}.adv-sec .toolbar-left{align-items:center}')
def p_msdetail():
    info=ddl([('裝置名稱','yh-pc-0231'),('安全性更新編號','KB5054156')])
    rows=[[lnk(n,'device-detail.html'),pub,ipcell(*ips),typ,'<span class="tag tag-critical">嚴重</span>',os_,u] for n,pub,ips,typ,os_,u,lv,cr in DEV_ROWS[:2]]
    dv=labtbl(['裝置名稱','公共 IP 地址','IP','裝置類型','嚴重等級','作業系統','組織名稱'],rows,2)
    return detail_page('msdetail','mslist','ms-update-list.html','安全性更新紀錄','','詳細資訊',[('詳細資訊',info),('裝置列表',dv)],'.adv-sec{margin-bottom:var(--space-xs)}.adv-sec .toolbar-left{align-items:center}')
def p_linuxdetail():
    rel=''.join(f'<tr><td><i class="fa-solid fa-angle-right"></i> 24.04 noble</td></tr>' for _ in range(3))
    pk=table(['Ubuntu 發行版'],[['24.04 noble'],['22.04 jammy'],['20.04 focal']],None)
    info=ddl([('公告編號','8064-1'),('供應商','Ubuntu'),('標題','MongoDB vulnerabilities'),('嚴重程度',tag('中')),('發布日期','2026-10-27 10:34:30'),('描述','Unspecified vulnerability in a Linux component. 此為示範用的說明文字。')])+'<div class="section"><h3 class="section-title">受影響套件</h3>'+pk+'</div>'+ddl([('參考資料',EXT('原廠公告'))])
    cve=table(['CVE 編號','曝險等級／分數','CVSS V3','EPSS','KEV'],[[lnk(f'CVE-2026-3001{i}'),sc('中',17),num('5'),pct('1%'),yn('否')] for i in range(3)],None)
    return detail_page('linuxdetail','linuxadv','linux-advisory-list.html','Linux 安全公告','8064-1 的詳細資訊','詳細資訊',[('詳細資訊',info),('受影響裝置列表',aff_dev_table()),('關聯 CVE 列表',cve)])

# ---------------- 軟體政策：新增／編輯、詳細資訊 ----------------
SWP_SW=[('Nova Browser 3','Nova Labs','macOS'),('Nova Browser 4','Nova Labs','macOS'),('Nova Browser 5','Nova Labs','Linux'),('Nova Browser 6','Nova Labs','Windows')]
SWP_KW=[('軟體名稱','快傳',12),('供應商','FastShare',8)]
SWP_CR=['軟體管理',{'label':'軟體管理政策','href':'software-policy.html'}]
def th_sf(c,f=True): return f'<th>{c} <i class="fa-solid fa-sort"></i>'+(' <i class="fa-solid fa-filter"></i>' if f else '')+'</th>'
def mtable(cols,rows,act=None,idattr='',sf=True):
    h=''.join(th_sf(c,sf) for c in cols)+('<th class="col-actions">操作</th>' if act else '')
    b=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+(f'<td class="col-actions"><div class="row-actions">{act}</div></td>' if act else '')+'</tr>' for r in rows)
    return f'<div class="table"{idattr}><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'
def verdict(v): return f'<span class="tag tag-{"danger" if v=="違規" else "warning" if v=="已安裝" else "gray"}">{v}</span>'
SWP_DEV=['yh-pc-0231','yh-pc-0788','yh-pc-0455','yh-sv-0102','yh-pc-0912']
def swp_kpis(a,b,c):
    return '<div class="kpi-row">'+''.join(kpi(l,(n,u,cl,None)) for l,n,u,cl in (a,b,c))+'</div>'
def p_swpedit():
    DEL='<span class="row-action danger" data-del>刪除</span>'
    sw_rows=[[n,v,o] for n,v,o in SWP_SW]
    kw_rows=[[f,k,str(c)] for f,k,c in SWP_KW]
    op=lambda v:f'<select class="input-native input-sm" style="width:88px"><option{" selected" if v==">=" else ""}>&gt;=</option><option{" selected" if v==">" else ""}>&gt;</option><option>=</option></select>'
    mv_rows=[[n,v,o,op('>='),f'<input class="input input-sm" value="140.0.7339.80" style="width:160px">'] for n,v,o in SWP_SW[1:]]
    sw_t=mtable(['軟體名稱','供應商','作業系統'],sw_rows,DEL,' id="swT"')
    kw_t=mtable(['比對欄位','關鍵字','目前符合軟體數'],kw_rows,DEL,' id="kwT"')
    mv_t=mtable(['軟體名稱','供應商','作業系統','運算子','政策版本號'],mv_rows,DEL,' id="mvT"')
    match=lambda kind:mtable(['裝置名稱','符合軟體','判定結果'],[[d,['快傳網盤','Nova Browser 5、快傳輸入法','快傳網盤','Nova Browser 4、快傳輸入法','Nova Browser 6、快傳輸入法'][i],verdict('無法判斷' if i==2 else kind)] for i,d in enumerate(SWP_DEV)])
    mvres=mtable(['裝置名稱','軟體名稱','目前版本','最低版本','判定結果'],[[d,'Nova Browser '+str(4+i%3),['139.0.7258.12','140.0.7339.10','無法解析','140.0.7339.20','139.0.7258.12'][i],'>= 140.0.7339.80',verdict('無法判斷' if i==2 else '違規')] for i,d in enumerate(SWP_DEV)])
    prev=(f'<div class="swp-prev" data-kind="DENY" hidden><h3 class="section-title">執行結果預估</h3>{swp_kpis(("檢查裝置數","1,032","台",""),("檢查軟體總數","34,034","套",""),("預估違規","276","台","is-danger"))}<div style="height:16px"></div>{match("違規")}{PAGER}</div>'
          f'<div class="swp-prev" data-kind="WATCH" hidden><h3 class="section-title">執行結果預估</h3>{swp_kpis(("檢查裝置數","1,032","台",""),("檢查軟體總數","34,034","套",""),("已安裝","276","台","is-warning"))}<div style="height:16px"></div>{match("已安裝")}{PAGER}</div>'
          f'<div class="swp-prev" data-kind="MIN_VERSION" hidden><h3 class="section-title">執行結果預估</h3>{swp_kpis(("已安裝裝置數","1,032","台",""),("預估違規","276","台","is-danger"),("無法判斷","3","台",""))}<div style="height:16px"></div>{mvres}{PAGER}</div>')
    hint={'DENY':'禁止安裝的軟體，裝置上有安裝就判定為違規','WATCH':'關注軟體的安裝狀況，不進行攔截或限制','MIN_VERSION':'規範軟體需達到指定最低版本'}
    form=f'''<p class="required-note"><span class="req">*</span> 為必填欄位</p>
<form class="form-ll" onsubmit="return false">
<div class="section"><div class="section-title">基本資訊</div>
<div class="ff"><label>政策名稱 <span class="req">*</span></label><div class="ff-control"><input class="input" id="pName" placeholder="請輸入政策名稱"></div></div>
<div class="ff"><label>狀態</label><div class="ff-control"><div class="choice-group"><label class="radio-row"><input type="radio" name="st" checked> 啟用</label><label class="radio-row"><input type="radio" name="st"> 不啟用</label></div></div></div>
<div class="ff"><label>政策說明</label><div class="ff-control"><textarea class="input" id="pDesc" placeholder="請輸入政策說明"></textarea></div></div>
</div>
<div class="section"><div class="section-title">政策條件</div>
<div class="ff"><label>政策類型 <span class="req">*</span></label><div class="ff-control"><select class="input-native" id="pType" style="width:100%"><option value="DENY">禁止軟體（DENY）</option><option value="WATCH" selected>關注軟體（WATCH）</option><option value="MIN_VERSION">最低版本（MIN_VERSION）</option></select><p class="help" id="pHint">{hint["WATCH"]}</p></div></div>
<div class="ff wide"><label>對應條件 <span class="req">*</span></label><div class="ff-control">
<div style="display:flex;gap:var(--space-xs)"><button type="button" class="btn btn-secondary" data-open="#addSw"><i class="fa-solid fa-plus"></i> 新增指定軟體</button><button type="button" class="btn btn-secondary swp-kw" data-open="#addKw"><i class="fa-solid fa-plus"></i> 新增關鍵字條件</button></div>
<div class="swp-list swp-sw"><h4 class="swp-sub">指定軟體清單</h4>{sw_t}</div>
<div class="swp-list swp-kw"><h4 class="swp-sub">關鍵字條件</h4>{kw_t}</div>
<div class="swp-list swp-mv"><h4 class="swp-sub">軟體條件清單</h4>{mv_t}</div>
<div style="margin-top:var(--space-m)"><button type="button" class="btn btn-secondary" id="runPrev">執行結果預估</button></div>
</div></div>
</div>
{prev}
</form>'''
    foot='<div class="sheet-footer"><a class="btn btn-secondary" href="software-policy.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><span class="swp-note" hidden>此政策被 2 份報表使用，修改後下次產出會記錄變更</span><button class="btn btn-primary" id="saveBtn" data-open="#savedMsg">新增政策</button></div></div>'
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1 id="pTitle">新增政策</h1></div></div>{form}{foot}</div>'
    pick=''.join(f'<tr><td class="cb-cell"><input type="checkbox" class="row-cb"></td><td>{n}</td><td>{v}</td><td>{o}</td></tr>' for n,v,o in SWP_SW+[('Nova Browser 7','Nova Labs','Windows')])
    m_sw=f'''<div class="overlay" id="addSw"><div class="modal modal-wide" style="width:640px"><div class="modal-header">新增指定軟體</div><div class="modal-body">
<div class="toolbar"><div class="toolbar-left"><div class="input input-sm toolbar-search"><input type="text" placeholder="關鍵字"><i class="fa-solid fa-magnifying-glass"></i></div><span class="count-note" id="pickNote">共 5 筆</span></div></div>
<div class="table"><table><thead><tr><th class="cb-cell"><input type="checkbox"></th>{th_sf("軟體名稱")}{th_sf("供應商")}{th_sf("作業系統")}</tr></thead><tbody>{pick}</tbody></table></div>
</div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="pickAdd" data-close>新增</button></div></div></div>'''
    res=''.join(f'<tr><td>{n}</td><td>{v}</td><td>{o}</td></tr>' for n,v,o in SWP_SW)
    m_kw=f'''<div class="overlay" id="addKw"><div class="modal" style="width:640px"><div class="modal-header">新增關鍵字條件</div><div class="modal-body">
<div class="field"><label>比對欄位</label><div class="choice-group"><label class="radio-row"><input type="radio" name="kf" value="軟體名稱" checked> 軟體名稱</label><label class="radio-row"><input type="radio" name="kf" value="供應商"> 供應商名稱</label></div></div>
<div class="field"><label>關鍵字</label><div style="display:flex;gap:var(--space-xs)"><input class="input" id="kwIn" placeholder="例如：Nova"><button class="btn btn-secondary" id="kwQ" disabled>查詢</button></div></div>
<hr class="swp-hr"><h4 class="swp-sub" id="kwCnt">符合的軟體（0 套）</h4><p class="help" style="margin:0 0 var(--space-xs)">之後新出現的符合軟體也會自動納入</p>
<div class="table"><table><thead><tr>{th_sf("軟體名稱")}{th_sf("供應商")}{th_sf("作業系統")}</tr></thead><tbody id="kwRes"><tr class="swp-empty"><td colspan="3">輸入關鍵字後按查詢</td></tr></tbody></table></div>
</div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="kwAdd" disabled data-close>新增</button></div></div></div>
<template id="kwTpl">{res}</template>'''
    msg='<div class="overlay" id="savedMsg"><div class="modal modal-confirm"><div class="modal-body"><p class="confirm-title">政策已儲存</p><p>示範版不會真的寫入資料</p></div><div class="modal-footer"><a class="btn btn-primary" href="software-policy-detail.html">查看政策</a></div></div></div>'
    js='''<script>(function(){
var q=new URLSearchParams(location.search),edit=q.get('mode')==='edit';
var hint=%s;var T=document.getElementById('pType');
function apply(){var k=T.value;document.getElementById('pHint').textContent=hint[k];
 document.querySelectorAll('.swp-kw').forEach(function(e){e.hidden=k==='MIN_VERSION'});
 document.querySelector('.swp-sw').hidden=k==='MIN_VERSION';document.querySelector('.swp-mv').hidden=k!=='MIN_VERSION';
 document.querySelectorAll('.swp-prev').forEach(function(p){if(p.dataset.kind!==k)p.hidden=true});
 document.querySelectorAll('.swp-list').forEach(function(l){var n=l.querySelectorAll('tbody tr').length;if(!l.hidden)l.style.display=n?'':'none'});
}
T.addEventListener('change',apply);
if(edit){document.getElementById('pTitle').textContent='編輯政策';document.getElementById('pName').value='禁止 AbcDesk';T.value='DENY';
 document.getElementById('pDesc').value='禁止在所有裝置上安裝與使用 AbcDesk';document.getElementById('saveBtn').textContent='儲存';document.querySelector('.swp-note').hidden=false;
 var w=document.createTreeWalker(document.querySelector('.nav')||document.body,NodeFilter.SHOW_TEXT);while(w.nextNode()){if(w.currentNode.nodeValue.trim()==='新增政策'){w.currentNode.nodeValue='編輯政策';break}};document.title='RAVEN｜編輯政策'}
else{['swT','kwT','mvT'].forEach(function(i){document.querySelector('#'+i+' tbody').innerHTML=''})}
apply();
document.getElementById('runPrev').onclick=function(){document.querySelectorAll('.swp-prev').forEach(function(p){p.hidden=p.dataset.kind!==T.value});document.querySelector('.swp-prev[data-kind="'+T.value+'"]').scrollIntoView({behavior:'smooth'})};
document.addEventListener('click',function(e){var d=e.target.closest('[data-del]');if(d){d.closest('tr').remove();apply()}});
var pick=document.querySelector('#addSw');pick.addEventListener('change',function(){var n=pick.querySelectorAll('tbody .row-cb:checked').length;document.getElementById('pickNote').textContent='共 5 筆'+(n?' · 已選取 '+n+' 筆':'')});
var DEL='<td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del>刪除</span></div></td>';
document.getElementById('pickAdd').addEventListener('click',function(){var mv=T.value==='MIN_VERSION';
 pick.querySelectorAll('tbody .row-cb:checked').forEach(function(c){var td=[].slice.call(c.closest('tr').children,1).map(function(x){return '<td>'+x.textContent+'</td>'}).join('');
  var tr=document.createElement('tr');tr.innerHTML=td+(mv?'<td><select class="input-native input-sm" style="width:88px"><option>&gt;=</option><option>&gt;</option><option>=</option></select></td><td><input class="input input-sm" placeholder="版本號" style="width:160px"></td>':'')+DEL;
  document.querySelector((mv?'#mvT':'#swT')+' tbody').appendChild(tr);c.checked=false;c.closest('tr').classList.remove('selected')});apply()});
var kin=document.getElementById('kwIn'),kq=document.getElementById('kwQ'),ka=document.getElementById('kwAdd');
kin.addEventListener('input',function(){kq.disabled=!kin.value.trim()});
kq.addEventListener('click',function(){document.getElementById('kwRes').innerHTML=document.getElementById('kwTpl').innerHTML;document.getElementById('kwCnt').textContent='符合的軟體（12 套）';ka.disabled=false});
ka.addEventListener('click',function(){var f=document.querySelector('input[name=kf]:checked').value;var tr=document.createElement('tr');tr.innerHTML='<td>'+f+'</td><td>'+kin.value.replace(/</g,'&lt;')+'</td><td>12</td>'+DEL;document.querySelector('#kwT tbody').appendChild(tr);apply();
 kin.value='';kq.disabled=true;ka.disabled=true;document.getElementById('kwRes').innerHTML='<tr class="swp-empty"><td colspan="3">輸入關鍵字後按查詢</td></tr>';document.getElementById('kwCnt').textContent='符合的軟體（0 套）'});
})();</script>'''%(repr(hint).replace("'",'"'))
    css='.swp-sub{font:var(--weight-semibold) var(--text-body);margin:var(--space-m) 0 var(--space-xs)}.swp-hr{border:0;border-top:1px solid var(--border-default);margin:var(--space-m) 0}.swp-empty td{color:var(--text-disable);text-align:center;height:120px}.swp-prev{margin-top:var(--space-big)}.swp-note{font:var(--weight-regular) var(--text-caption);color:var(--text-disable);align-self:center}.modal .field+.field{margin-top:var(--space-m)}.kpi-row{display:flex;gap:var(--space-xs)}.kpi-row>.kpi{flex:1}'
    return page('swpedit','新增政策',body,css,extra_js=js,after=m_sw+m_kw+msg,pg='swpolicy',crumbs=SWP_CR+['新增政策'],tabs=False)
def p_swpdetail():
    info=ddl([('政策類型','禁止軟體（DENY）'),('建立者','admin'),('建立時間','2026/11/20 10:30'),('狀態','<span class="tag tag-info">啟用</span>'),('最後更新者','admin'),('最後更新時間','2026/11/20 10:30'),('描述','禁止在所有裝置上安裝與使用 AbcDesk，避免未經核准的遠端連線工具成為入侵管道。')])
    right=f'<div><h3 class="swp-sub" style="margin-top:0">指定軟體清單</h3>{mtable(["軟體名稱","供應商"],[[n,v] for n,v,o in SWP_SW])}<h3 class="swp-sub">關鍵字條件</h3>{mtable(["比對欄位","關鍵字"],[[f,k] for f,k,c in SWP_KW])}</div>'
    t1=f'<div class="col-split">{info}{right}</div>'
    dev=mtable(['裝置名稱','軟體名稱','目前版本','判定結果'],[[d,'AbcDesk',['8.2.1','8.3.0','無法解析','8.3.0','8.2.1'][i],verdict('無法判斷' if i==2 else '違規')] for i,d in enumerate(SWP_DEV)])
    t2=swp_kpis(('檢查裝置數','1,032','台',''),('檢查軟體總數','34,034','套',''),('違規','276','台','is-danger'))+f'<div style="height:16px"></div>{dev}{PAGER}<p class="help" style="text-align:right">資料檢查時間：2026/11/20 10:30</p>'
    t3=mtable(['報表名稱','已排程週期','政策相關違規數','最後產出'],[['每週全市軟體報表','每週五 8:00','312','2026/11/06 15:35:20'],['各處室月報表','每月 1 號 8:00','312','2026/11/06 15:35:20']],'<span class="row-action detail">詳細資訊</span>')
    tabs=[('詳細資訊',t1),('影響裝置',t2),('相關報表',t3)]
    bar='<div class="page-tabs">'+''.join(f'<button class="page-tab{" active" if i==0 else ""}" data-panel="t{i}">{t}</button>' for i,(t,_) in enumerate(tabs))+'</div>'
    pn=''.join(f'<section class="tab-panel" data-panel-id="t{i}"{"" if i==0 else " hidden"}>{h}</section>' for i,(_,h) in enumerate(tabs))
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>禁止 AbcDesk</h1><div class="page-head-actions"><a class="btn btn-primary" href="software-policy-edit.html?mode=edit"><i class="fa-solid fa-pen"></i> 編輯</a></div></div></div>{bar}{pn}<div class="sheet-footer"><a class="btn btn-secondary" href="software-policy.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    css='.col-split dl{margin:0}.swp-sub{font:var(--weight-semibold) var(--text-body);margin:var(--space-m) 0 var(--space-xs)}.kpi-row{display:flex;gap:var(--space-xs)}.kpi-row>.kpi{flex:1}'
    return page('swpdetail','禁止 AbcDesk',body,css,pg='swpolicy',crumbs=SWP_CR+['禁止 AbcDesk'],tabs=False)

# ---------------- 資安通報：詳細、編輯／新增（AI 建議）、發送、來源管理 ----------------
INC_ID='CHR2026121601002'
INC_CR=['資訊資產管理',{'label':'資安通報','href':'incident-list.html'}]
INC_DESC='使用者 user0023 於 yh-pc-0231 連續嘗試登入 11 次失敗，隨後由不常見的地點登入成功，疑似帳號密碼遭猜測'
INC_SRC=[('','192.0.2.31','','','','來源'),('yh.example.org','192.0.2.102','Windows 10 64-bit','yh-pc-0231','','目的'),('yh.example.org','192.0.2.88','Windows 11 64-bit','yh-pc-0788','','目的')]
LVL={'機密性衝擊':['非核心業務資料遭洩漏','非屬密級或敏感之核心業務資料遭洩漏','密級或敏感公務資料遭洩漏','國家機密資料遭洩漏'],
     '完整性衝擊':['非核心業務資料或系統遭竄改','核心業務系統或資料遭輕微竄改','核心業務系統或資料遭嚴重竄改','國家機密資料或關鍵系統遭竄改'],
     '可用性衝擊':['非核心業務運作遭影響或短暫停頓','核心業務運作遭影響或系統效率降低，於可容忍中斷時間內回復正常運作','核心業務運作遭影響或系統停頓，無法於可容忍中斷時間內回復正常運作','關鍵基礎設施運作遭影響或停頓']}
def lvtag(n): return f'<span class="tag tag-{["success","success","warning","danger"][n-1]}">{n} 級</span>'
def src_table(act=False,ip_note=True):
    return mtable(['網域名稱','IP 位址','作業系統名稱','名稱','序號'],[[a,f'{b} <span class="dash-note">{f}</span>' if ip_note else b,c,d,e] for a,b,c,d,e,f in INC_SRC],'<span class="row-action danger" data-del>刪除</span>' if act else None)
SUGG='<ol class="inc-ol"><li>請確認該行為是否為內部同仁的合法行為</li><li>請將受影響帳號變更為高強度密碼並啟用多因素驗證</li></ol>'
INC_CSS='''.inc-sec{margin-top:var(--space-big);padding-top:var(--space-big);border-top:1px solid var(--border-default)}.inc-sec:first-of-type{margin-top:0;padding-top:0;border:0}
.inc-ol{margin:0;padding-left:20px;color:var(--tag-red-text)}.inc-lv{display:flex;gap:var(--space-xs);align-items:center}
.sheet+.sheet{margin-top:0}.sheet-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:var(--space-m)}.sheet-head .section-title{margin:0}
.inc-note-hint{color:var(--text-link);font:var(--weight-regular) var(--text-caption);margin:calc(-1*var(--space-s)) 0 var(--space-m)}
.inc-files{display:flex;flex-wrap:wrap;gap:var(--space-xs)}.inc-thread{display:flex;flex-direction:column;gap:var(--space-xs);margin-top:var(--space-m)}
.inc-thread .talk{display:flex;gap:var(--space-s);background:var(--bg-hover);border-radius:var(--radius-card);padding:var(--space-s) var(--space-m)}.inc-thread .talk.reply{margin-left:var(--space-huge,48px)}
.avatar{width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font:var(--weight-semibold) var(--text-caption);flex:none;background:var(--chart-1)}.avatar.b{background:var(--chart-4)}
.ai-mark{color:var(--text-link);margin-left:var(--space-xxs)}.dash-note{color:var(--text-disable)}'''
def ffw(label,ctl,req=False,cls='wide'): return f'<div class="ff {cls}"><label>{label}{" <span class=\"req\">*</span>" if req else ""}</label><div class="ff-control">{ctl}</div></div>'
def ffro(label,val): return f'<div class="ff mid"><label>{label}</label><div class="ff-control"><span class="auto-value">{val}</span></div></div>'
def lvl_sel(name,cur=None):
    o=''.join(f'<option value="{i+1}"{" selected" if cur==i+1 else ""}>{i+1} 級：{t}</option>' for i,t in enumerate(LVL[name]))
    return f'<select class="input-native" data-ai="{name}" style="width:100%"><option value="">請選擇</option>{o}</select>'
def radios(name,opts,cur=None): return '<div class="choice-group" style="align-items:center">'+''.join(f'<label class="radio-row"><input type="radio" name="{name}" value="{o}"{" checked" if o==cur else ""}> {o}</label>' for o in opts)+'<input class="input input-sm" placeholder="其他，請輸入" style="width:180px"></div>'
def toast_js(): return '''function toast(t,k,ms){var s=document.querySelector('.msg-stack');if(!s){s=document.createElement('div');s.className='msg-stack';document.body.appendChild(s)}var m=document.createElement('div');m.className='msg msg-'+(k||'success');m.innerHTML='<i class="fa-solid fa-'+({success:'circle-check',error:'circle-exclamation',info:'circle-exclamation',warning:'triangle-exclamation'}[k||'success'])+'"></i>'+t;s.appendChild(m);setTimeout(function(){m.remove()},ms||2400);return m}
function openOv(id){document.querySelector(id).classList.add('open')}function closeOv(id){document.querySelector(id).classList.remove('open')}'''
def p_incedit():
    basic=f'''<div class="section inc-sec"><div class="section-title">基本資料</div>
{ffro("編號",'<span id="fId">'+INC_ID+'</span>')}{ffw("單位",'<input class="input" data-k="unit" value="銀河市政府資訊處">',cls='')}{ffw("窗口",'<input class="input" data-k="win" placeholder="請輸入窗口姓名">',cls='')}{ffw("Email",'<input class="input" data-k="mail" placeholder="name@example.org">',cls='')}{ffw("電話",'<input class="input" placeholder="請輸入電話">',cls='')}{ffw("Tenant Name",'<input class="input" placeholder="請輸入 Tenant Name">',cls='')}{ffro("填報時間",'<span id="fTime">2026/11/06 15:35:20</span>')}</div>
<div class="section inc-sec"><div class="section-title">發生資訊安全之單位聯絡資料</div>{ffw("單位名稱",'<input class="input" data-k="ounit" placeholder="請輸入單位名稱">',cls='')}{ffw("聯絡人",'<input class="input" data-k="contact" placeholder="請輸入聯絡人">',cls='')}{ffw("電話",'<input class="input" placeholder="請輸入電話">',cls='')}</div>'''
    ev=f'''<div class="section inc-sec"><div class="section-title">資安事件通報事項</div>
{ffw("資料來源",'<select class="input-native" style="width:100%"><option>MDE</option><option>Cortex</option></select>',True,'')}
{ffw("事件編號",'<input class="input" id="evNo" value="254545" placeholder="請輸入事件編號，並點擊「套用」"><div class="row" style="margin-top:var(--space-xs)"><button type="button" class="btn btn-secondary" id="evApply" disabled>已套用</button><button type="button" class="btn btn-secondary">查看關聯分析圖</button><span class="help" style="margin:0">套用後點右下角「AI 建議」，自動填寫下方欄位的內容</span></div>',True)}
{ffro("事件發生時間 <span class=\"req\">*</span>",'<span id="evTime">2026/11/06 15:35:20</span>')}
{ffw("事件說明",f'<textarea class="input" id="evDesc" data-ai="事件說明">{INC_DESC}</textarea>',True)}
{ffw("監控人員",'<input class="input" placeholder="請輸入監控人員">','',)}
{ffw("來源",'<div class="row"><a class="btn btn-secondary" href="incident-sources.html" id="srcBtn"><i class="fa-solid fa-pen-to-square"></i> 管理</a><span class="help" style="margin:0" id="srcHint">新增後即可管理來源</span></div><div id="srcT" style="margin-top:var(--space-xs)">'+src_table()+'</div>')}
{ffw("可能影響範圍及損失評估",'<textarea class="input" data-ai="可能影響範圍及損失評估">帳號遭冒用，可能造成內部資料外洩</textarea>',True)}
{ffw("建議應變措施",'<textarea class="input" data-ai="建議應變措施">請確認該行為是否為內部同仁的合法行為\n請將受影響帳號變更為高強度密碼</textarea>',True)}</div>
<div class="section inc-sec"><div class="section-title">資通安全事件資料</div><p class="inc-note-hint">資安事件影響等級為機密性、完整性以及可用性衝擊最嚴重者，請分別評估資安事件造成之機密性、完整性以及可用性衝擊</p>
{ffw("機密性衝擊",lvl_sel("機密性衝擊"))}{ffw("完整性衝擊",lvl_sel("完整性衝擊"))}{ffw("可用性衝擊",lvl_sel("可用性衝擊"))}
{ffw("事件分類",radios("cat",["非法入侵","感染病毒","阻斷服務","其他"]))}{ffw("破壞程度",radios("dmg",["系統當機","資料庫毀損","阻斷服務","其他"]))}</div>
<div class="section inc-sec"><div class="sheet-head"><div class="section-title">附件</div><button type="button" class="btn btn-sm btn-secondary"><i class="fa-solid fa-upload"></i> 上傳</button></div><div class="inc-files">'''+''.join(f'<span class="tag tag-gray">{f} <i class="fa-solid fa-circle-xmark"></i></span>' for f in ['登入紀錄匯出.csv','事件處理說明.pdf'])+'</div></div>'
    foot='<div class="sheet-footer"><a class="btn btn-secondary" href="incident-detail.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><button class="btn btn-primary" id="saveInc">儲存</button></div></div>'
    chat='''<aside class="ai-panel" hidden><div class="ai-head">AI 智能助理</div><div class="ai-body" id="aiChat">
<div class="ai-msg"><b>AI 助理</b> <span class="dash-note">2026/11/06 15:22</span><p>歡迎使用資安通報。告訴我發生了什麼事，我會協助建議表單內容，例如：</p><ul><li>資安事件的簡要說明</li><li>關聯到哪些裝置、使用者</li><li>相關的跡證</li></ul><p class="dash-note">AI 自動回覆</p></div>
<div class="ai-msg me"><b>我</b> <span class="dash-note">2026/11/06 15:22</span><p>剛剛有同仁收到假冒的登入通知信，懷疑帳號被盜用，信箱是 user0023@example.org</p></div>
<div class="ai-msg"><b>AI 助理</b> <span class="dash-note">2026/11/06 15:22</span><p>以下是建議欄位</p><p>窗口：資訊處 林專員<br>Email：user0023@example.org<br>聯絡人：資訊處 林專員<br>MDE 編號：254545</p><div class="ai-actions"><button class="btn btn-primary btn-sm" id="chatApply">正確並套用</button><button class="btn btn-secondary btn-sm">重新輸入</button></div><p class="dash-note">AI 自動回覆</p></div>
</div><div class="ai-quick"><span class="chip-q">如何填寫通報單？</span><span class="chip-q">請解釋「資料來源」</span></div><div class="ai-input"><textarea class="input" placeholder="詢問此通報相關建議"></textarea><button class="btn btn-sm btn-link"><i class="fa-solid fa-paper-plane"></i> 傳送</button></div></aside>'''
    body=f'<div class="inc-wrap"><div class="sheet"><div class="page-head"><div class="page-head-row"><h1 id="pTitle">編輯 {INC_ID}</h1></div></div><p class="required-note"><span class="req">*</span> 為必填欄位</p><form class="form-ll" onsubmit="return false">{basic}{ev}</form>{foot}</div>{chat}</div><span class="tip tip-right ai-fab" id="aiTip" data-tip="立即使用 AI 建議功能"><button class="btn btn-widget" id="aiBtn"><i class="fa-solid fa-wand-magic-sparkles"></i> AI 建議</button></span>'
    fields=['事件說明','可能影響範圍及損失評估','建議應變措施','機密性衝擊','完整性衝擊','可用性衝擊','事件分類','破壞程度']
    ask=f'''<div class="overlay" id="aiAsk"><div class="modal"><div class="modal-header">AI 建議</div><div class="modal-body">
<div class="field"><label>MDE 事件編號</label><input class="input" id="aiNo" value="254545" readonly></div>
<div class="field"><label>查詢欄位 <span class="req">*</span></label><label class="checkbox-row"><input type="checkbox" id="aiAll" checked> 全選</label><div class="choice-group" style="margin-top:var(--space-xs)">'''+''.join(f'<label class="checkbox-row"><input type="checkbox" class="aiF" value="{f}" checked> {f}</label>' for f in fields)+'''</div></div>
<div class="field"><label>AI 模型</label><div class="choice-group"><label class="radio-row"><input type="radio" name="aiv" checked> 標準（推薦）</label><label class="radio-row"><input type="radio" name="aiv"> 進階</label></div></div>
</div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="aiGo">開始查詢</button></div></div></div>'''
    sug={'事件說明':(INC_DESC,'使用者 user0023 於 yh-pc-0231 在 10 分鐘內登入失敗 11 次，之後從不常見的國家登入成功，判斷為密碼猜測攻擊'),'可能影響範圍及損失評估':('帳號遭冒用，可能造成內部資料外洩','該帳號可存取資訊處共用資料夾與公文系統，若遭冒用可能造成內部文件外洩'),'建議應變措施':('請確認該行為是否為內部同仁的合法行為\n請將受影響帳號變更為高強度密碼','1. 立即重設 user0023 密碼\n2. 強制登出所有工作階段\n3. 啟用多因素驗證\n4. 檢查同時段其他帳號的登入紀錄'),'機密性衝擊':('（無）','2'),'完整性衝擊':('（無）','1'),'可用性衝擊':('（無）','1'),'事件分類':('（無）','非法入侵'),'破壞程度':('（無）','其他')}
    rows=''.join(f'<tr data-f="{k}" class="selected"><td class="cb-cell"><input type="checkbox" class="row-cb" checked></td><td>{k}</td><td><div class="dash-note">原內容：{o.replace(chr(10),"、")}</div><div style="color:var(--text-link)">AI 建議：{(v+" 級：" + LVL[k][int(v)-1]) if k in LVL else v.replace(chr(10),"<br>")}</div></td></tr>' for k,(o,v) in sug.items())
    res=f'''<div class="overlay" id="aiRes"><div class="modal modal-wide"><div class="modal-header">AI 建議查詢結果 － 254545</div><div class="modal-body"><div class="table" style="max-height:440px;overflow:auto"><table><thead><tr><th class="cb-cell"><input type="checkbox" checked></th><th style="width:200px">調整欄位</th><th>原內容與 AI 建議內容</th></tr></thead><tbody>{rows}</tbody></table></div></div>
<div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-secondary" id="aiRe"><i class="fa-solid fa-rotate-right"></i> 重新查詢</button><button class="btn btn-primary" id="aiApply"><i class="fa-solid fa-wand-magic-sparkles"></i> 套用所選內容</button></div></div></div>
<div class="overlay" id="aiConfirm"><div class="modal modal-confirm"><div class="modal-body"><p class="confirm-title">套用會覆蓋原本填寫的內容，確定要套用嗎？</p></div><div class="modal-footer"><button class="btn btn-secondary" id="aiBack">返回查詢結果</button><button class="btn btn-primary" id="aiOk">套用</button></div></div></div>
<div class="overlay" id="aiReConfirm"><div class="modal modal-confirm"><div class="modal-body"><p class="confirm-title">確定要重新查詢嗎？</p><p>目前的查詢結果會被取代</p></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="aiReOk">確定</button></div></div></div>'''
    import json
    SJ=json.dumps({k:v for k,(o,v) in sug.items()},ensure_ascii=False)
    js='''<script>(function(){%s
var q=new URLSearchParams(location.search),isNew=q.get('mode')==='new',S=%s,applied=!isNew;
var btn=document.getElementById('aiBtn'),tip=document.getElementById('aiTip'),no=document.getElementById('evNo'),ap=document.getElementById('evApply');
function setAi(){btn.disabled=!applied;tip.dataset.tip=applied?'立即使用 AI 建議功能':'套用 MDE 編號後，即可使用 AI 建議功能'}
if(isNew){document.getElementById('pTitle').textContent='新增資安通報';document.title='RAVEN｜新增資安通報';
 var w=document.createTreeWalker(document.querySelector('.nav')||document.body,NodeFilter.SHOW_TEXT);while(w.nextNode()){if(w.currentNode.nodeValue.indexOf('編輯 ')===0){w.currentNode.nodeValue='新增資安通報';break}}
 document.getElementById('fId').textContent='將於新增時由系統自動產生';document.getElementById('fTime').textContent='由系統於發送通報時自動產生';
 document.getElementById('evTime').textContent='套用事件編號時自動產生';no.value='';ap.textContent='套用';document.getElementById('srcT').hidden=true;document.getElementById('srcBtn').classList.add('disabled');
 document.querySelectorAll('[data-ai]').forEach(function(e){e.value=''});document.querySelector('[data-k=unit]').value='';document.getElementById('saveInc').textContent='新增通報';
 document.querySelector('.ai-panel').hidden=false;document.querySelector('.inc-wrap').classList.add('with-ai');document.querySelector('.sheet-footer a').href='incident-list.html'}
else document.getElementById('srcHint').textContent='排除不需列入通報的來源';
setAi();
no.addEventListener('input',function(){ap.disabled=!no.value.trim();ap.textContent='套用';applied=false;setAi()});
ap.addEventListener('click',function(){applied=true;ap.disabled=true;ap.textContent='已套用';document.getElementById('evTime').textContent='2026/11/06 15:35:20';document.getElementById('srcT').hidden=false;
 if(!document.getElementById('evDesc').value)document.getElementById('evDesc').value='使用者 user0023 嘗試登入 yh-pc-0231，猜測 11 次密碼';document.getElementById('aiNo').value=no.value;setAi();toast('已套用事件 '+no.value.replace(/</g,'')+' 的資料')});
btn.addEventListener('click',function(){openOv('#aiAsk')});
var all=document.getElementById('aiAll');all.addEventListener('change',function(){document.querySelectorAll('.aiF').forEach(function(c){c.checked=all.checked})});
document.querySelectorAll('.aiF').forEach(function(c){c.addEventListener('change',function(){var n=document.querySelectorAll('.aiF:checked').length,t=document.querySelectorAll('.aiF').length;all.checked=n===t;all.indeterminate=n>0&&n<t;document.getElementById('aiGo').disabled=!n})});
function run(){closeOv('#aiAsk');var m=toast('<i class="fa-solid fa-spinner fa-spin"></i> AI 建議查詢中，請稍候…','info',1400);
 var on=[].map.call(document.querySelectorAll('.aiF:checked'),function(c){return c.value});
 setTimeout(function(){document.querySelectorAll('#aiRes tbody tr').forEach(function(tr){var ok=on.indexOf(tr.dataset.f)>=0,cb=tr.querySelector('.row-cb');cb.checked=ok;cb.disabled=!ok;tr.classList.toggle('selected',ok);tr.style.opacity=ok?1:.5});openOv('#aiRes')},1400)}
document.getElementById('aiGo').addEventListener('click',run);
document.getElementById('aiRe').addEventListener('click',function(){openOv('#aiReConfirm')});
document.getElementById('aiReOk').addEventListener('click',function(){closeOv('#aiReConfirm');closeOv('#aiRes');openOv('#aiAsk')});
document.getElementById('aiApply').addEventListener('click',function(){openOv('#aiConfirm')});
document.getElementById('aiBack').addEventListener('click',function(){closeOv('#aiConfirm')});
var MARK='<i class="fa-solid fa-wand-magic-sparkles ai-mark" title="已套用 AI 建議內容"></i>';
document.getElementById('aiOk').addEventListener('click',function(){closeOv('#aiConfirm');closeOv('#aiRes');
 document.querySelectorAll('#aiRes tbody tr').forEach(function(tr){if(!tr.querySelector('.row-cb').checked)return;var f=tr.dataset.f,v=S[f],el=document.querySelector('[data-ai="'+f+'"]'),lab;
  if(el){el.value=v;lab=el.closest('.ff').querySelector('label')}
  else{var nm=f==='事件分類'?'cat':'dmg',r=document.querySelector('input[name='+nm+'][value="'+v+'"]');if(r){r.checked=true;lab=r.closest('.ff').querySelector('label')}}
  if(lab&&!lab.querySelector('.ai-mark'))lab.insertAdjacentHTML('beforeend',MARK)});
 toast('已填入 AI 建議內容')});
document.querySelector('form').addEventListener('input',function(e){var l=e.target.closest('.ff');if(l&&e.isTrusted){var m=l.querySelector('.ai-mark');if(m)m.remove()}});
var ca=document.getElementById('chatApply');if(ca)ca.addEventListener('click',function(){document.querySelector('[data-k=win]').value='資訊處 林專員';document.querySelector('[data-k=mail]').value='user0023@example.org';document.querySelector('[data-k=contact]').value='資訊處 林專員';no.value='254545';ap.disabled=false;ap.textContent='套用';toast('已填入 AI 助理建議的欄位，請按「套用」帶入事件資料')});
document.getElementById('saveInc').addEventListener('click',function(){toast(isNew?'通報已新增（示範版不會真的寫入）':'已儲存（示範版不會真的寫入）');setTimeout(function(){location.href='incident-detail.html'},1200)});
})();</script>'''%(toast_js(),SJ)
    css=INC_CSS+'''.ai-fab{position:fixed;right:var(--space-big);bottom:88px;z-index:40}body:has(.with-ai) .ai-fab{right:400px}.ai-msg ul{list-style:disc}.inc-wrap.with-ai{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:var(--space-m);align-items:start}
.ai-panel{background:var(--bg-default);border-radius:var(--radius-card);position:sticky;top:68px;margin:var(--space-m) var(--space-m) var(--space-m) 0;display:flex;flex-direction:column;max-height:calc(100vh - 100px)}
.ai-head{padding:var(--space-m);font:var(--weight-semibold) var(--text-button);color:var(--text-link);border-bottom:1px solid var(--border-default)}.ai-body{padding:var(--space-m);overflow:auto;display:flex;flex-direction:column;gap:var(--space-xs)}
.ai-msg{background:var(--bg-actived);border-radius:var(--radius-card);padding:var(--space-s) var(--space-m);font:var(--weight-regular) var(--text-caption)}.ai-msg b{color:var(--text-link)}.ai-msg.me{background:var(--bg-hover)}.ai-msg.me b{color:var(--text-color)}.ai-msg p{margin:var(--space-xxs) 0}.ai-msg ul{margin:0;padding-left:20px}
.ai-actions{display:flex;flex-direction:column;gap:var(--space-xs);margin:var(--space-xs) 0}.ai-quick{display:flex;flex-wrap:wrap;gap:var(--space-xs);justify-content:flex-end;padding:0 var(--space-m) var(--space-s)}
.chip-q{border:1px solid var(--btn-default);color:var(--text-link);border-radius:16px;padding:2px var(--space-s);font:var(--weight-regular) var(--text-caption);cursor:pointer}.ai-input{padding:var(--space-s) var(--space-m) var(--space-m);border-top:1px solid var(--border-default);display:flex;flex-direction:column;align-items:flex-end;gap:var(--space-xxs)}
.ai-input textarea{min-height:64px}.modal .field+.field{margin-top:var(--space-m)}.form-ll textarea.input{min-height:96px}'''
    return page('incedit','編輯資安通報',body,css,extra_js=js,after=ask+res,pg='incident',crumbs=INC_CR+[f'編輯 {INC_ID}'],tabs=False)
def p_incdetail():
    lv=lambda name,n:f'<div class="inc-lv">{lvtag(n)} {LVL[name][n-1]}</div>'
    S=lambda t,pairs,extra='':f'<div class="section inc-sec"><div class="section-title">{t}</div>{extra}{ddl(pairs)}</div>'
    files='<div class="inc-files">'+''.join(f'<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-download"></i> {f}</button>' for f in ['登入紀錄匯出.csv','事件處理說明.pdf','帳號異動紀錄.pdf'])+'</div>'
    main=(S('基本資料',[('編號',INC_ID),('單位','銀河市政府資訊處'),('窗口','資訊處 林專員'),('Email','soc-contact@example.org'),('電話','02-0000-0000'),('Tenant Name','–'),('填報時間','2026/12/16 15:40')])
      +f'<div class="section inc-sec"><div class="section-title">資安事件通報事項</div>'+ddl([('資料來源','MDE'),('事件發生時間','2026/12/16 15:35:20'),('事件說明',INC_DESC)])+f'<h4 class="swp-sub">來源</h4>{src_table()}'+ddl([('可能影響範圍及損失評估','帳號遭冒用，可能造成內部資料外洩'),('建議應變措施',SUGG)])+'</div>'
      +S('資通安全事件資料',[('機密性衝擊',lv('機密性衝擊',2)),('完整性衝擊',lv('完整性衝擊',2)),('可用性衝擊',lv('可用性衝擊',2)),('事件分類','非法入侵'),('破壞程度','其他')],'<p class="inc-note-hint">資安事件影響等級為機密性、完整性以及可用性衝擊最嚴重者</p>')
      +f'<div class="section inc-sec"><div class="section-title">附件</div>{files}</div>')
    head=f'<div class="page-head"><div class="page-head-row"><h1>{INC_ID} 詳細資訊</h1><div class="page-head-actions"><span class="dash-note" style="font-size:var(--text-caption2)">上次發送時間 2026/12/16 16:02</span></div></div></div>'
    s1=f'<div class="sheet">{head}{main}<div class="sheet-footer"><a class="btn btn-secondary" href="incident-list.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    st=lambda t,c:f'<span class="tag tag-{c}">{t}</span>'
    hist=mtable(['變更時間','人員','狀態'],[['2026/12/16 15:40','林專員｜資安服務台',st('待處理','info')],['2026/12/16 16:02','林專員｜資安服務台',st('已通知','gray')],['2026/12/16 17:15','陳工程師｜維運人員',st('處理中','warning')],['2026/12/17 10:20','林專員｜資安服務台',st('已完成','success')]])
    s2=f'<div class="sheet">{ddl([("分類",st("確認為真","success")),("狀態",st("已完成","success"))])}<div style="height:16px"></div>{hist}</div>'
    EDA='<span class="row-action action">編輯</span><span class="row-action danger">刪除</span>'
    notes=mtable(['新增時間','人員','處理註記'],[['2026/12/16 16:30','陳工程師｜維運人員','已重設 user0023 密碼並強制登出所有工作階段'],['2026/12/16 17:10','陳工程師｜維運人員','確認 192.0.2.31 為外部異常來源，已加入防火牆封鎖清單'],['2026/12/17 10:15','林專員｜資安服務台','與使用者確認登入行為非本人所為，結案']],EDA)
    s3=f'<div class="sheet"><div class="sheet-head"><div class="section-title">處理註記</div><button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增</button></div>{notes}</div>'
    rep=mtable(['新增時間','人員','報告說明'],[['2026/12/17 10:30','林專員｜資安服務台','本事件為密碼猜測攻擊，未發現資料外流'],['2026/12/17 11:00','王組長｜資安管理','已要求資訊處全面啟用多因素驗證']],EDA)
    s4=f'<div class="sheet"><div class="sheet-head"><div class="section-title">報告說明</div><button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增</button></div>{rep}</div>'
    def talk(av,cls,name,t,body,reply=False): return f'<div class="talk{" reply" if reply else ""}"><span class="avatar {cls}">{av}</span><div class="talk-main"><div class="talk-head"><span class="talk-name">{name}</span><span class="talk-time">{t}</span></div><div class="talk-body">{body}</div></div></div>'
    th='<div class="inc-thread">'+talk('林','','林專員｜資安服務台','2026/12/16 16:05','請問密碼已經重設了嗎？')+talk('陳','b','陳工程師｜維運人員','2026/12/16 16:32','已重設並強制登出，另外建議：<ol style="margin:0;padding-left:20px"><li>啟用多因素驗證</li><li>檢查同時段其他帳號</li></ol>',True)+talk('林','','林專員｜資安服務台','2026/12/16 16:40','收到，我再通知使用者，謝謝',True)+'<div class="talk reply" id="rpBox"><span class="avatar">示</span><div class="talk-main" style="flex:1"><div style="display:flex;gap:var(--space-xs);align-items:flex-start"><textarea class="input" id="rpIn" placeholder="請輸入新的留言" style="flex:1"></textarea><button class="btn btn-secondary" id="rpBtn">回覆</button></div></div></div></div>'
    s5=f'<div class="sheet"><div style="display:flex;gap:var(--space-xs);align-items:flex-start"><textarea class="input" id="noteIn" placeholder="輸入註記，新增後會寄信通知相關人員" style="flex:1"></textarea><button class="btn btn-secondary" id="noteAdd"><i class="fa-solid fa-plus"></i> 新增註記</button></div>{th}<p class="help">新增註記會寄送通知信給相關人員，<span class="row-action detail" data-open="#mailNote">查看通知信範例</span></p></div>'
    chg=f'<div class="overlay" id="chgSt"><div class="modal"><div class="modal-header">變更處理情形</div><div class="modal-body"><div class="field"><label>分類</label><select class="input-native" style="width:100%"><option>未設定</option><option selected>帳號安全</option><option>惡意程式</option><option>網路攻擊</option></select></div><div class="field"><label>狀態</label><select class="input-native" style="width:100%"><option>待處理</option><option>已通知</option><option>處理中</option><option selected>已完成</option></select></div></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close>儲存</button></div></div></div>'
    mail=f'<div class="overlay" id="mailNote"><div class="modal" style="width:640px"><div class="modal-header">註記通知信範例</div><div class="modal-body">{mail_note()}</div><div class="modal-footer"><button class="btn btn-secondary" data-close>關閉</button></div></div></div>'
    js='<script>(function(){'+toast_js()+'''document.getElementById('rpBtn').addEventListener('click',function(){var v=document.getElementById('rpIn').value.trim();if(!v)return;var d=document.createElement('div');d.className='talk reply';d.innerHTML='<span class="avatar">示</span><div class="talk-main"><div class="talk-head"><span class="talk-name">示範帳號｜系統管理員</span><span class="talk-time">剛剛</span></div><div class="talk-body"></div></div>';d.querySelector('.talk-body').textContent=v;var b=document.getElementById('rpBox');b.parentNode.insertBefore(d,b);document.getElementById('rpIn').value='';toast('已回覆')});document.getElementById('noteAdd').addEventListener('click',function(){var v=document.getElementById('noteIn').value.trim();if(!v)return;var d=document.createElement('div');d.className='talk';d.innerHTML='<span class="avatar">示</span><div class="talk-main"><div class="talk-head"><span class="talk-name">示範帳號｜系統管理員</span><span class="talk-time">剛剛</span></div><div class="talk-body"></div></div>';d.querySelector('.talk-body').textContent=v;document.querySelector('.inc-thread').prepend(d);document.getElementById('noteIn').value='';toast('已新增註記並通知相關人員')})})();</script>'''
    inner=lambda x:x[len('<div class="sheet">'):-6]
    T=[('基本資料',main),('處理情形',inner(s2)),('註記',inner(s5))]
    bar='<div class="page-tabs">'+''.join(f'<button class="page-tab{" active" if i==0 else ""}" data-panel="i{i}">{t}</button>' for i,(t,_) in enumerate(T))+'</div>'
    pn=''.join(f'<section class="tab-panel" data-panel-id="i{i}"{"" if i==0 else " hidden"}>{h}</section>' for i,(_,h) in enumerate(T))
    s1=f'<div class="sheet">{head}{bar}{pn}<div class="sheet-footer"><a class="btn btn-secondary" href="incident-list.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    return page('incdetail',f'{INC_ID} 詳細資訊',s1,INC_CSS+'.swp-sub{font:var(--weight-semibold) var(--text-caption);margin:var(--space-m) 0 var(--space-xs)}.mail .inc-ol{padding-left:20px}.modal .field+.field{margin-top:var(--space-m)}'+MAIL_CSS,extra_js=js,after=chg+mail,pg='incident',crumbs=INC_CR+[f'{INC_ID} 詳細資訊'],tabs=False)
MAIL_CSS='.mail{background:var(--bg-surface);padding:var(--space-big);font:var(--weight-regular) var(--text-caption);color:var(--text-color);border-radius:var(--radius-card)}.mail .m-tip{color:var(--text-disable);font-size:var(--text-caption2)}.mail .m-logo{text-align:center;font:var(--weight-semibold) var(--text-heading);letter-spacing:2px;margin:var(--space-m) 0 var(--space-xs)}.mail .m-logo i{color:var(--danger-500)}.mail h2{text-align:center;font:var(--weight-semibold) var(--text-subheading);margin:0 0 var(--space-m)}.mail h3{font:var(--weight-semibold) var(--text-button);margin:var(--space-m) 0 var(--space-xs)}.mail h4{font:var(--weight-semibold) var(--text-caption);margin:var(--space-s) 0 var(--space-xxs)}.mail hr{border:0;border-top:1px solid var(--border-default);margin:var(--space-m) 0}.mail .m-grid{display:grid;grid-template-columns:80px 1fr 96px 1fr;gap:var(--space-xs) var(--space-s)}.mail .m-grid b{font-weight:var(--weight-semibold)}.mail .m-foot{color:var(--text-disable);font-size:var(--text-caption2)}.mail .m-card{background:var(--bg-default);border-radius:var(--radius-card);padding:var(--space-s) var(--space-m);display:flex;gap:var(--space-s);margin:var(--space-s) 0}'
def mail_head(t): return f'<p class="m-tip">如無法檢視圖片，請登入系統查看，謝謝！</p><div class="m-logo"><i class="fa-solid fa-shield-halved"></i> RAVEN</div><h2>{t}</h2>'
def mail_note():
    return f'<div class="mail">{mail_head("RAVEN 系統通知")}<p>您好：<br>有關 2026/11/06 15:35:20 編號：{INC_ID} 帳號異常登入事件（MDE），有一則新註記：</p><div class="m-card"><span class="avatar">林</span><div><b>林專員｜資安服務台</b> <span class="m-tip">2026/11/06 16:05</span><br>請問密碼已經重設了嗎？</div></div><button class="btn btn-secondary"><i class="fa-solid fa-right-to-bracket"></i> 前往系統查看</button><hr><p class="m-foot">本郵件由系統自動寄發，請勿直接回覆。如有任何問題，請與我們聯繫。</p></div>'
def mail_report():
    lv=lambda n,k:f'<h4>{n}</h4>{lvtag(k)}<p style="margin:var(--space-xxs) 0">{LVL[n][k-1]}</p>'
    return (f'<div class="mail">{mail_head("資訊安全事件通報單")}<p>親愛的客戶您好：<br>有關 2026/11/06 15:35:20 編號：{INC_ID} 帳號異常登入事件（MDE），通報單如下，請依建議應變措施進行處置。如有任何問題請與資安服務台聯繫，我們將竭誠為您服務！</p><hr>'
      '<div class="m-grid"><b>編號</b><span>'+INC_ID+'</span><b>單位</b><span>銀河市政府資訊處</span><b>窗口</b><span>資訊處 林專員</span><b>Tenant Name</b><span>–</span><b>電話</b><span>02-0000-0000</span><b>填報時間</b><span>2026/11/06 15:40</span><b>Email</b><span>soc-contact@example.org</span></div><hr>'
      f'<h3>資安事件通報事項</h3><h4>事件發生時間</h4><p>2026/11/06 15:35:20（MDE）</p><h4>事件說明</h4><p>{INC_DESC}</p><h4>來源</h4>{src_table()}<h4>可能影響範圍及損失評估</h4><p>帳號遭冒用，可能造成內部資料外洩</p><h4>建議應變措施</h4>{SUGG}<hr>'
      f'<h3>資通安全事件資料</h3><p>資安事件影響等級為機密性、完整性以及可用性衝擊最嚴重者</p>{lv("機密性衝擊",2)}{lv("完整性衝擊",2)}{lv("可用性衝擊",2)}<h4>事件分類</h4><p>非法入侵</p><h4>破壞程度</h4><p>其他</p><hr>'
      '<h3>附件</h3><p>共 3 個附件</p><button class="btn btn-secondary"><i class="fa-solid fa-right-to-bracket"></i> 前往系統下載</button><hr><p class="m-foot">本郵件由系統自動寄發，請勿直接回覆。如有任何問題，請與我們聯繫。</p></div>')
def p_incsend():
    lst=mtable(['Email'],[['soc-contact@example.org'],['it-manager@example.org']],'<span class="row-action danger" data-del>刪除</span>',' id="mailT"')
    body=f'''<div class="sheet" style="max-width:880px;margin-left:auto;margin-right:auto"><div class="page-head"><div class="page-head-row"><h1>發送通報</h1></div></div>
<form class="form-ll" onsubmit="return false"><div class="ff"><label>Email</label><div class="ff-control"><div class="row"><input class="input" id="mIn" placeholder="name@example.org"><button type="button" class="btn btn-secondary" id="mAdd" disabled><i class="fa-solid fa-plus"></i> 新增</button></div></div></div></form>
<h3 class="swp-sub">寄件列表</h3>{lst}
<div class="sheet-footer"><a class="btn btn-secondary" href="incident-detail.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><button class="btn btn-primary" id="mSend"><i class="fa-solid fa-paper-plane"></i> 發送</button></div></div>
<h3 class="section-title" style="margin-top:var(--space-big)">預覽通報單</h3>{mail_report()}</div>'''
    js='<script>(function(){'+toast_js()+'''var i=document.getElementById('mIn'),a=document.getElementById('mAdd');i.addEventListener('input',function(){a.disabled=!/^\\S+@\\S+\\.\\S+$/.test(i.value)});
a.addEventListener('click',function(){var tr=document.createElement('tr');tr.innerHTML='<td></td><td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del>刪除</span></div></td>';tr.firstChild.textContent=i.value;document.querySelector('#mailT tbody').appendChild(tr);i.value='';a.disabled=true});
document.addEventListener('click',function(e){var d=e.target.closest('[data-del]');if(d)d.closest('tr').remove()});
document.getElementById('mSend').addEventListener('click',function(){var n=document.querySelectorAll('#mailT tbody tr').length;if(!n){toast('請先新增至少一個 Email','error');return}toast('已發送通報給 '+n+' 位收件人（示範版不會真的寄出）');setTimeout(function(){location.href='incident-detail.html'},1600)})})();</script>'''
    return page('incsend',f'發送 {INC_ID} 通報',body,INC_CSS+MAIL_CSS+'.swp-sub{font:var(--weight-semibold) var(--text-body);margin:var(--space-m) 0 var(--space-xs)}.form-ll .ff-control{max-width:none}',extra_js=js,pg='incident',crumbs=INC_CR+[{'label':f'{INC_ID} 詳細資訊','href':'incident-detail.html'},'發送通報'],tabs=False)
def p_incsrc():
    f=''.join(ffw(l,f'<input class="input srcIn" placeholder="請輸入{l}">',cls='') for l in ['網域名稱','IP 位址','作業系統名稱','名稱','序號'])
    t=mtable(['網域名稱','IP 位址','作業系統名稱','名稱','序號'],[['','192.0.2.45','','',''],['yh.example.org','192.0.2.46','Windows 10 64-bit','yh-pc-0412','']],'<span class="row-action danger" data-del>刪除</span>',' id="exT"')
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>編輯 {INC_ID} 的來源管理</h1></div></div><p class="page-desc">新增的項目會從通報單的來源列表中排除</p><form class="form-ll" onsubmit="return false">{f}<div class="ff"><label></label><div class="ff-control"><button type="button" class="btn btn-secondary" id="exAdd" disabled><i class="fa-solid fa-plus"></i> 新增</button></div></div></form><h3 class="section-title" style="margin-top:var(--space-big)">排除項目列表</h3>{t}<div class="sheet-footer"><a class="btn btn-secondary" href="incident-edit.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    js='<script>(function(){'+toast_js()+'''var ins=[].slice.call(document.querySelectorAll('.srcIn')),a=document.getElementById('exAdd');
document.addEventListener('input',function(){a.disabled=!ins.some(function(i){return i.value.trim()})});
a.addEventListener('click',function(){var ip=ins[1].value.trim();if(ip&&!/^\\d{1,3}(\\.\\d{1,3}){3}$/.test(ip)){toast('新增失敗：IP 位址格式不正確','error');return}
 var tr=document.createElement('tr');ins.forEach(function(i){var td=document.createElement('td');td.textContent=i.value;tr.appendChild(td);i.value=''});tr.insertAdjacentHTML('beforeend','<td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del>刪除</span></div></td>');document.querySelector('#exT tbody').appendChild(tr);a.disabled=true;toast('新增成功')});
document.addEventListener('click',function(e){var d=e.target.closest('[data-del]');if(d){d.closest('tr').remove();toast('刪除成功')}})})();</script>'''
    return page('incsrc',f'{INC_ID} 的來源管理',body,INC_CSS,extra_js=js,pg='incident',crumbs=INC_CR+[{'label':f'編輯 {INC_ID}','href':'incident-edit.html'},'來源管理'],tabs=False)

# ---------------- 案件清單詳細資訊 ----------------
CASE_IPS=['198.51.100.34','192.0.2.1','198.51.100.32','192.0.2.200','198.51.100.38','198.51.100.103','198.51.100.244']
def case_seq():
    W=1160;n=len(CASE_IPS);xs=[60+i*(W-120)/(n-1) for i in range(n)];rows=[]
    users=['sysadmin01','sysadmin1','sys_admin','sysadmin01','sysadmin1','sys_admin1','sysadmin1','sysadmin01','sys_admin','backupadmin','sysadmin01','sysadmin1']
    t=['06:59:54','06:59:54','06:57:51','06:57:51','06:56:12','06:54:34','06:51:35','06:51:14','06:49:41','06:48:24','06:47:02','06:44:26']
    y0=64;dy=36;H=y0+dy*len(users)+20
    s=f'<svg viewBox="0 0 {W} {H}" class="seq" role="img" aria-label="攻擊時序圖">'
    for x,ip in zip(xs,CASE_IPS): s+=f'<line x1="{x}" y1="36" x2="{x}" y2="{H}" stroke="var(--border-table)"/><rect x="{x-56}" y="8" width="112" height="28" rx="2" fill="var(--chart-1)"/><text x="{x}" y="27" text-anchor="middle" fill="#fff" font-size="12" font-weight="600">{ip}</text>'
    for i,(u,tt) in enumerate(zip(users,t)):
        y=y0+i*dy; a,b=(xs[0],xs[1]) if u!='backupadmin' else (xs[2],xs[1])
        s+=f'<line x1="{a}" y1="{y+8}" x2="{b}" y2="{y+8}" stroke="var(--text-link)" stroke-width="1.5" marker-end="url(#ar)"/><text x="{min(a,b)+8}" y="{y}" font-size="12"><tspan fill="var(--text-link)">Username: {u}</tspan><tspan fill="var(--text-color)"> &lt;Event: SSL user failed to logged in&gt; </tspan><tspan fill="var(--text-link)">[2026-11-06 {tt}]</tspan></text>'
    return s+'<defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0L8,4L0,8z" fill="var(--text-link)"/></marker></defs></svg>'
def p_casedetail():
    ipbox=lambda ip,vt,xf:f'<div class="ip-row"><i class="fa-solid fa-angle-right"></i> {ip}<span class="tag tag-{"success" if vt!="–" else "gray"}">VT：{vt}</span><span class="tag tag-{"success" if xf!="–" else "gray"}">X-Force：{xf}</span></div>'
    lst=lambda *a:'<div class="box-list">'+''.join(f'<div>{x}</div>' for x in a)+'</div>'
    L=ddl([('Offense ID','262497'),('Description','VPN: Brute Force: Password Spraying (Automatically adds Source IP to blacklist) containing SSL user failed to logged in'),('Rules','<span class="tag tag-success">低</span> ［認證類］VPN：相同來源使用不同帳號登入失敗（自動聯防）'),('Offense Type','Destination IP'),('Offense Source','192.0.2.1'),
      ('Source IPs','<div class="box-list">'+ipbox('198.51.100.34','0/93','10')+ipbox('198.51.100.32','–','–')+ipbox('198.51.100.38','0/93','10')+'</div>'),
      ('Destination IPs','<div class="box-list">'+ipbox('192.0.2.1','0/93','10')+'<div class="kv"><span>預設群組</span><span>關閉即時保護</span></div></div>'),
      ('Log Sources',lst('fw-edge-01','Custom Rule Engine :: siem-ep1')),('Events','75'),('Last Event','2026-11-06 06:59:54'),('Username','sys_admin<br>sys_admin2'),('Action','–'),('CVE','–'),('Source Workstation','–'),('Destination Workstation','–'),
      ('Source Geographic Location',lst('NorthAmerica.UnitedStates','Asia.Turkey','Europe.Germany')),('Destination Geographic Location','other'),('Tactics','TA0006-Credential Access'),('Techniques','–'),('Source Network','other'),('Destination Networks','yh.HQ_LAN')])
    resp='''<ol class="case-ol"><li>如來源 IP 為外部 IP，請確認外部 IP 對內部 IP 的連線行為，建議將此 IP 列入黑名單並確認是否封鎖。如來源 IP 為內部 IP，請確認來源 IP 對目的 IP 的連線行為，是否為使用者本人操作，如不是本人操作可能為惡意行為</li><li>本事件為相同 VPN 帳號於 10 分鐘內連線 VPN 失敗超過 10 次</li><li>請確認此 VPN 帳號的擁有者，是否有登入 VPN 失敗的狀況</li><li>VPN 登入安全防禦措施：<br>強化密碼原則：使用無規則且包含大小寫英文、數字的組合密碼<br>強化密碼原則：定期更換密碼</li></ol>
<ol class="case-ol"><li>If the source IP is an external IP, please verify the connection behavior of the external IP to the internal IP. It is recommended to add this IP to the blacklist and confirm whether it is blocked.</li><li>This incident involves the same VPN account, which failed to connect more than 10 times within 10 minutes.</li><li>Please confirm whether the owner of this VPN account has experienced any login failures.</li><li>VPN login security measures: use a complex password and change it regularly.</li></ol>'''
    t1=f'<div class="col-split"><div><h3 class="section-title">網路安全訊息與分析</h3>{L}</div><div><h3 class="section-title">事件回應</h3>{resp}</div></div>'
    R=lambda a,b,c='',d='':f'<tr><th>{a}</th><td{" colspan=3" if not c else ""}>{b}</td>'+(f'<th>{c}</th><td>{d}</td>' if c else '')+'</tr>'
    ticket=('<div class="ticket"><div class="t-title">資 安 調 查 事 件 單</div><div class="t-sub">此通報單包含重要的網路安全事件，請相關人員特別留意，並參考建議方案進行確認及處置</div><table>'
      '<tr class="t-sec"><td colspan=4>事件資訊</td></tr>'+R('客戶名稱','銀河市政府')+R('事件單號','case_15_824')+R('風險等級','<span class="tag tag-danger">高</span>','目前流程','信件通知')+R('發生時間','2026/11/06 01:03:59（UTC）<br>2026/11/06 09:03:59（UTC+8）','通報時間','')+
      '<tr class="t-sec"><td colspan=4>事件關聯彙整</td></tr>'+R('偵測設備名稱','fw-edge-01<br>DS:NGFW')+R('事件描述','Code-Execution (sh)')+R('日誌描述','1.Code-Execution (sh)')+R('事件類型','1.Vulnerability')+R('是否阻擋','BLOCKED_2','CVE 漏洞','[]')+R('來源 IP','198.51.100.216','目的 IP','192.0.2.84')+R('使用者帳號名稱','','威脅名稱','')+R('來源國家','TW','目的國家','NL')+R('來源網段','','目的網段','')+R('來源 Port','56818','目的 Port','443')+R('檔案路徑','')+R('URL','')+R('User Agent','')+R('Tactics','null')+R('Techniques','null')+
      '<tr class="t-sec"><td colspan=4>影響評估與處置建議</td></tr><tr><td colspan=4 style="height:32px"></td></tr></table><div class="t-foot">通報內容可能包含敏感資訊，請妥善保管與處理</div></div>')
    t2=f'<h3 class="section-title">預覽事件單</h3>{ticket}'
    keys=['security_category_count','sha256','type','local_destination_count','logon_guid','domain_name','inactive','destination_workstation','protected','log_description','source_address_ids','writetime','id','mitre_techniques','incident_url','policy_category_count','relevance','flow_count','alert_severity','rules','mitre_tactics','domain_id','risk_last_updated_date_time','credibility','virus_name','closing_reason_id','rule_name','close_time','destination_assethostname','first_activity_date_time','destination_networks','start_time','last_updated_time','category_count','event_name','status']
    vals={'security_category_count':'262497','domain_name':'75','relevance':'other','protected':'–','log_description':'–','writetime':'–','source_address_ids':'–'}
    half=len(keys)//2
    t3='<div class="col-split">'+ddl([(f'<code>{k}</code>',vals.get(k,'[]')) for k in keys[:half]])+ddl([(f'<code>{k}</code>',vals.get(k,'[]')) for k in keys[half:]])+'</div>'
    log='"&lt;185&gt;date=2026-11-06 time=06:36:15 devname="fw-edge-01" devid="FGT-DEMO-0001" tz="+0800" logid="0101039426" type="event" subtype="vpn" level="alert" logdesc="SSL VPN login fail" action="ssl-login-fail" tunneltype="ssl-web" remip=198.51.100.34 user="sysadmin01" reason="sslvpn_login_permission_denied" msg="SSL user failed to logged in"'
    t4='<div class="toolbar"><div class="toolbar-left"><div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span></div></div>'+mtable(['日誌'],[[f'<code class="log">{log}</code>']]*5,sf=False)+PAGER
    t5=mtable(['時間','類型','操作者','描述'],[['2026-11-06 05:38:50','offense','siem','首次時間'],['2026-11-06 06:59:54','offense','siem','發生時間'],['2026-11-06 17:21:06','offense','orchestrator','Capture Date'],['2026-11-06 17:35:14','incident','AUTO','開單時間']])
    t6='<div class="toolbar"><div class="toolbar-left"></div><div class="toolbar-actions"><button class="btn btn-sm btn-secondary" data-open="#caseReply"><i class="fa-solid fa-plus"></i> 新增回覆</button></div></div>'+mtable(['時間','人員','回覆內容'],[['2026-11-06 05:38:50','siem','首次時間'],['2026-11-06 06:59:54','siem','事件開始發生無法預期的錯誤'],['2026-11-06 17:21:06','orchestrator','Capture Date'],['2026-11-06 17:35:14','AUTO','系統在 2026/11/06 17:35:14 觸發警報']],idattr=' id="replyT"')
    stix=[('事件單編號','20261106-262497'),('事件主旨','［認證類］VPN：相同來源使用不同帳號登入失敗（自動聯防）'),('單位名稱',''),('單位代碼',''),('單位所屬領域／區域',''),('資安監控單位',''),('事件類別','設備-VPN, Authentication, TA0006-Credential Access 憑證存取, VPN 事件, 入侵嘗試'),('設備代號','fw-edge-01'),('設備廠商',''),('資安防護類型',''),('觸發規則','［認證類］VPN：相同來源使用不同帳號登入失敗（自動聯防）'),('觸發事件量','75'),('開始時間','2026-11-06 05:38:50'),('結束時間','2026-11-06 06:59:54'),('來源 IP','198.51.100.34'),('來源通訊埠',''),('目的 IP',''),('目的通訊埠','')]
    t7='<form class="form-ll" onsubmit="return false">'+''.join(ffw(k,f'<input class="input" value="{v}" placeholder="請輸入{k}">',cls='') for k,v in stix)+'</form>'
    rel=mtable(['編號','描述','關聯（帳號、來源 IP、目的 IP、威脅名稱、來源工作站）','開單時間'],[[str(97487+i),'［認證類］VPN：相同來源使用不同帳號登入失敗','Destination IP',f'2026-11-0{1+i} 20:40:14'] for i in range(6)])
    t8=rel.replace('</thead>','<tr class="search-row">'+''.join('<td><input class="input input-sm" placeholder="搜尋"></td>' for _ in range(4))+'</tr></thead>',1)
    t9=f'<div class="seq-wrap">{case_seq()}</div>'
    t10='<p class="dash-note" style="padding:var(--space-big) 0;text-align:center">目前沒有合併的關聯案件</p>'
    tabs=[('案件摘要',t1),('資安調查事件單',t2),('構建資訊',t3),('日誌',t4),('歷程記錄',t5),('案件回覆',t6),('STIX',t7),('相關聯案件',t8),('攻擊時序圖',t9),('合併關聯案件',t10)]
    bar='<div class="page-tabs">'+''.join(f'<button class="page-tab{" active" if i==0 else ""}" data-panel="t{i}">{t}</button>' for i,(t,_) in enumerate(tabs))+'</div>'
    pn=''.join(f'<section class="tab-panel" data-panel-id="t{i}"{"" if i==0 else " hidden"}>{h}</section>' for i,(_,h) in enumerate(tabs))
    title='262497 ｜ 198.51.100.34 的詳細資料'
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>{title}</h1></div></div>{bar}{pn}<div class="sheet-footer"><a class="btn btn-secondary" href="case-list.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    reply='<div class="overlay" id="caseReply"><div class="modal"><div class="modal-header">新增回覆</div><div class="modal-body"><div class="field"><label>回覆內容 <span class="req">*</span></label><textarea class="input" id="rpIn" placeholder="請輸入回覆內容"></textarea></div></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" id="rpOk" data-close>新增</button></div></div></div>'
    js='<script>(function(){'+toast_js()+'''document.getElementById('rpOk').addEventListener('click',function(){var v=document.getElementById('rpIn').value.trim();if(!v)return;var tr=document.createElement('tr');tr.innerHTML='<td>剛剛</td><td>示範帳號</td><td></td>';tr.lastChild.textContent=v;document.querySelector('#replyT tbody').appendChild(tr);document.getElementById('rpIn').value='';toast('已新增回覆')})})();</script>'''
    css='''.col-split dl{margin:0}.case-ol{padding-left:20px;margin:0 0 var(--space-m);font:var(--weight-regular) var(--text-caption)}.case-ol li{margin-bottom:var(--space-xxs)}
.box-list{border:1px solid var(--border-default);border-radius:var(--radius-card)}.box-list>div{padding:var(--space-xxs) var(--space-xs)}.box-list>div+div{border-top:1px solid var(--border-table)}
.ip-row{display:flex;gap:var(--space-xs);align-items:center}.ip-row .tag:first-of-type{margin-left:auto}.kv{display:grid;grid-template-columns:1fr 1fr}
.ticket{max-width:720px;font:var(--weight-regular) var(--text-caption2)}.ticket .t-title{background:var(--gray-800,#222);color:#fff;text-align:center;font:var(--weight-semibold) var(--text-button);padding:var(--space-xs)}.ticket .t-sub{background:var(--bg-hover);text-align:center;padding:var(--space-xxs);margin-bottom:var(--space-m)}
.ticket table{width:100%;border-collapse:collapse}.ticket th,.ticket td{border:1px solid var(--border-default);padding:var(--space-xxs) var(--space-xs);text-align:left;vertical-align:top}.ticket th{width:120px;background:var(--bg-hover);font-weight:var(--weight-semibold)}.ticket .t-sec td{background:var(--gray-800,#222);color:#fff;font-weight:var(--weight-semibold)}.ticket .t-foot{text-align:center;padding:var(--space-s);border-bottom:8px solid var(--gray-800,#222)}
code{font-family:ui-monospace,Menlo,monospace;font-size:var(--text-caption2)}code.log{white-space:normal;word-break:break-all;display:block}.search-row td{padding:var(--space-xxs) var(--space-xs);background:var(--bg-default)}
.seq-wrap{overflow-x:auto}.seq{width:100%;min-width:1000px;font-family:inherit}.modal .field+.field{margin-top:var(--space-m)}'''
    return page('casedetail',title,body,css,extra_js=js,after=reply,pg='caselist',crumbs=[{'label':'案件清單','href':'case-list.html'},title],tabs=False)

# ---------------- 進階控制 ----------------
ADV_CR=lambda t:['進階控制',t]
ADV_CSS='''.xfer{display:grid;grid-template-columns:1fr 1fr;gap:var(--space-m);margin-top:var(--space-xs)}.xfer-box{background:var(--bg-default);border:1px solid var(--border-default);border-radius:var(--radius-card);overflow:hidden;display:flex;flex-direction:column}
.xfer-head{background:var(--table-title-bg);padding:var(--space-xxs) var(--space-xs);font:var(--weight-semibold) var(--text-caption2)}.xfer-search{padding:var(--space-xxs) var(--space-xs)}.xfer-list{height:200px;overflow:auto}
.xfer-item{padding:var(--space-xs);cursor:pointer;font:var(--weight-regular) var(--text-caption);border-top:1px solid var(--border-table)}.xfer-item:hover{background:var(--bg-hover)}.xfer-item.on{background:var(--bg-focus)}
.xfer-foot{display:flex;justify-content:space-around;background:var(--table-title-bg);padding:var(--space-xxs) 0}
.os-tags{display:flex;gap:var(--space-xs);flex-wrap:wrap;margin:var(--space-xs) 0}.narrow{max-width:720px;margin-left:auto;margin-right:auto}.auto-value{font:var(--weight-regular) var(--text-caption);color:var(--text-color)}.os-tags .tag{background:var(--btn-default);color:#fff}.hint{color:var(--text-disable);font:var(--weight-regular) var(--text-caption2);margin-top:var(--space-xxs)}'''
def xfer(units):
    items=''.join(f'<div class="xfer-item" data-v="{u}">{u}</div>' for u in units)
    box=lambda t,id,c,btns:f'<div class="xfer-box"><div class="xfer-head">{t}</div><div class="xfer-search"><div class="input input-sm"><input placeholder="篩選搜索" data-xs="{id}"><i class="fa-solid fa-magnifying-glass"></i></div></div><div class="xfer-list" id="{id}">{c}</div><div class="xfer-foot">{btns}</div></div>'
    return '<div class="xfer">'+box('未選擇清單','xl','' if False else items,'<button type="button" class="btn btn-sm btn-text" data-xa="all"><i class="fa-solid fa-angles-right"></i> 全部選擇</button><button type="button" class="btn btn-sm btn-text" data-xa="add"><i class="fa-solid fa-plus"></i> 選擇</button>')+box('已選擇清單','xr','','<button type="button" class="btn btn-sm btn-text" data-xa="rall"><i class="fa-solid fa-angles-left"></i> 全部取消選擇</button><button type="button" class="btn btn-sm btn-text" data-xa="rem"><i class="fa-solid fa-minus"></i> 取消選擇</button>')+'</div>'
XFER_JS='''var xl=document.getElementById('xl'),xr=document.getElementById('xr');
if(xl){document.addEventListener('click',function(e){var it=e.target.closest('.xfer-item');if(it){it.classList.toggle('on');return}var b=e.target.closest('[data-xa]');if(!b)return;var a=b.dataset.xa;
function mv(from,to,all){Array.from(from.querySelectorAll('.xfer-item')).forEach(function(i){if(all||i.classList.contains('on')){i.classList.remove('on');to.appendChild(i)}})}
if(a=='all')mv(xl,xr,1);if(a=='add')mv(xl,xr);if(a=='rall')mv(xr,xl,1);if(a=='rem')mv(xr,xl)});
document.querySelectorAll('[data-xs]').forEach(function(s){s.addEventListener('input',function(){var l=document.getElementById(s.dataset.xs);l.querySelectorAll('.xfer-item').forEach(function(i){i.hidden=i.textContent.indexOf(s.value)<0})})})}'''
ADV_UNITS=['銀河市政府－資訊處','銀河市政府－民政處','銀河市政府－警務處','銀河市政府－衛生處','銀河市政府－教育處','銀河市政府－財政處','銀河市政府－工務處']
CMDS={'Windows 防毒軟體資訊查詢':(['Windows10','Windows11','WindowsServer2016'],'Get-MpComputerStatus'),'Windows 網路連線資訊查詢':(['Windows10','Windows11'],'Get-NetTCPConnection'),'Windows 已安裝更新查詢':(['Windows10','Windows11','WindowsServer2016'],'Get-HotFix'),'Linux 套件清單查詢':(['Ubuntu 22.04','RHEL 9'],'dpkg -l')}
def adv_list(key,fname,title,cols,rows,chart,add_label,act):
    cc=''.join(th_sf(c) for c in cols)+'<th class="col-actions sticky-r">操作</th>'
    tb=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+f'<td class="col-actions sticky-r"><div class="row-actions">{act}</div></td></tr>' for r in rows)
    left='<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 482 筆</span>'
    body=f'<div class="sheet">{toolbar(left,add_label)}{chart}<div class="table scroll-x"><table style="min-width:1400px"><thead><tr>{cc}</tr></thead><tbody>{tb}</tbody></table></div>{PAGER}</div>'
    return body
def p_advctl():
    pc=lambda v:f'<span class="tag tag-gray">{v}</span>'
    rk=lambda v:f'<span class="tag tag-{"danger" if float(v)>=7 else "warning"}">{v}</span>'
    data=[(379,'Windows 防毒軟體資訊查詢','test','市府管理者','1','9.5000','10','2'),(378,'Windows 防毒軟體資訊查詢','測試','市府管理者','1','9.5000','10','2'),(377,'Windows 防毒軟體資訊查詢','test','市府管理者','1','7.2976','10','234'),(376,'Windows 已安裝更新查詢','test','市府管理者','1','7.2189','10','435'),(375,'Windows 防毒軟體資訊查詢','test','資訊處管理者','1','7.5045','10','456')]
    rows=[[str(a),'銀河市政府－資訊處',b,c,d,pc('100%'),e,rk(f_),rk(g),f'<a class="row-action detail" href="adv-control-detail.html">{h}</a>'] for a,b,c,d,e,f_,g,h in [(x[0],x[1],x[2],x[3],x[4],x[5],x[6],x[7]) for x in data]]
    ch=chart_sec('風險指數分佈圖',stacked(['0–2','2–4','4–6','6–8','8–10'],[[4],[9],[12],[30],[11]],[SEVC['高']],32,120),'exp')
    body=adv_list('advctl','adv-control','設備進階控制',['項次','派送指令單位','指令名稱','指令說明','派送人員','完成進度','總設備數量','風險指數','最高風險指數','弱點數'],rows,ch,'<a class="btn btn-sm btn-secondary" href="adv-control-add.html"><i class="fa-solid fa-plus"></i> 新增指令</a>','<a class="row-action detail" href="adv-control-detail.html">詳細資訊</a>')
    return page('advctl','設備進階控制',body,'',pg='advctl',crumbs=ADV_CR('設備進階控制'),tabs=False)
def p_advctldetail():
    st='<span class="tag tag-success">指令執行成功</span>'
    rows=[['1','資訊處','yh-pc-0231','Windows 10','x64','21H1',st],['2','資訊處','yh-pc-0102','Windows 11','x64','23H2',st],['3','民政處','yh-pc-0088','Windows 10','x64','21H2','<span class="tag tag-danger">指令執行失敗</span>']]
    rows=[[a,b,f'<a class="row-action detail" href="device-detail.html">{c}</a>',d,e,f_,g] for a,b,c,d,e,f_,g in rows]
    left='<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 3 筆</span>'
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>項次 379 的詳細資訊</h1></div></div><dl class="def-list is-stacked">'+''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a,b in [('指令名稱','Windows 防毒軟體資訊查詢'),('指令說明','test')])+f'</dl><div class="section"><h3 class="section-title">任務設備詳細資訊</h3>{toolbar(left)}{mtable(["項次","單位名稱","設備名稱","作業系統","處理器","版本","執行狀態"],rows)}{PAGER}</div><div class="sheet-footer"><a class="btn btn-secondary" href="adv-control.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a></div></div>'
    return page('advctldetail','項次 379 的詳細資訊',body,'',pg='advctl',crumbs=ADV_CR(''), tabs=False).replace('進階控制 </','進階控制</') if False else page('advctldetail','項次 379 的詳細資訊',body,'',pg='advctl',crumbs=['進階控制',{'label':'設備進階控制','href':'adv-control.html'},'項次 379 的詳細資訊'],tabs=False)
def cmd_fields(sel=None):
    opts=''.join(f'<option{" selected" if k==sel else ""}>{k}</option>' for k in CMDS)
    return ffw('指令名稱',f'<select class="input-native" id="cmd" style="width:100%"><option value="">請選擇指令名稱</option>{opts}</select><div class="os-tags" id="osTags"></div><select class="input-native" id="sub" style="width:100%" disabled><option>指令內容</option></select>',True)
def p_advctladd():
    cmds='{'+','.join(f'"{k}":["{ "|".join(v[0]) }","{v[1]}"]' for k,v in CMDS.items())+'}'
    form=('<form class="form-ll" onsubmit="return false"><p class="req-note"><span class="req">*</span>為必填選項</p>'+cmd_fields()
      +ffw('指令說明','<input class="input" id="desc" placeholder="請輸入指令說明">',True)
      +ffw('指派單位','<select class="input-native" style="width:100%"><option>銀河市政府</option></select>'+xfer(ADV_UNITS),True)+'</form>')
    js='<script>(function(){'+toast_js()+'var C='+cmds+'''; var cmd=document.getElementById('cmd'),sub=document.getElementById('sub'),tg=document.getElementById('osTags');
cmd.addEventListener('change',function(){var c=C[cmd.value];tg.innerHTML='';if(!c){sub.innerHTML='<option>指令內容</option>';return}c[0].split('|').forEach(function(o){var s=document.createElement('span');s.className='tag tag-primary';s.textContent=o;tg.appendChild(s)});sub.innerHTML='<option>'+c[1]+'</option>'});'''+XFER_JS+'''
document.getElementById('ok').addEventListener('click',function(){var m=[];if(!cmd.value)m.push('指令名稱');if(!document.getElementById('desc').value.trim())m.push('指令說明');if(!xr.children.length)m.push('指派單位');if(m.length){toast('請填寫：'+m.join('、'),'error');return}toast('已成功新增指令');setTimeout(function(){location.href='adv-control.html'},1200)})})();</script>'''
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>新增指令</h1></div></div>{form}<div class="sheet-footer"><a class="btn btn-secondary" href="adv-control.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><button class="btn btn-primary" id="ok">新增</button></div></div></div>'
    return page('advctladd','新增指令',body,ADV_CSS,extra_js=js,pg='advctl',crumbs=['進階控制',{'label':'設備進階控制','href':'adv-control.html'},'新增指令'],tabs=False)
def p_advsch():
    ok='<span class="tag tag-success">成功</span>'; bad='<span class="tag tag-danger">失敗（無對應執行設備）</span>'; en='<span class="tag tag-gray">啟用</span>'
    data=[(379,'test','每日','9:30',ok),(378,'測試','每日','15:35',bad),(377,'test','每日','8:29',ok),(376,'test','每日','13:00',ok),(375,'test','每日','0:00',ok)]
    rows=[[str(a),'銀河市政府－資訊處','Windows 防毒軟體資訊查詢',b,c,d,'UTC+08:00（Asia/Taipei）',en,'系統預設',e] for a,b,c,d,e in data]
    ch=chart_sec('狀態分佈圖',stacked(['啟用','停用'],[[18],[4]],[SEVC['低']],20,120),'exp')
    body=adv_list('advsch','adv-schedule','進階控制排程管理',['項次','單位名稱','指令名稱','指令說明','週期','排程時間','時區','狀態','類型','前次執行狀態'],rows,ch,'<a class="btn btn-sm btn-secondary" href="adv-schedule-add.html"><i class="fa-solid fa-plus"></i> 新增指令</a>','<a class="row-action detail" href="adv-schedule-edit.html">詳細資訊</a>')
    js='<script>(function(){'+toast_js()+'''if(location.search.indexOf('ok=1')>-1)toast('已成功新增指令')})();</script>'''
    return page('advsch','進階控制排程管理',body,'',extra_js=js,pg='advsch',crumbs=ADV_CR('進階控制排程管理'),tabs=False)
def sch_fields(edit):
    sel=lambda ph,opts,cur=None,w='100%':f'<select class="input-native" style="width:{w}"><option value="">{ph}</option>'+''.join(f'<option{" selected" if o==cur else ""}>{o}</option>' for o in opts)+'</select>'
    hr=[f'{h} 時' for h in range(24)]; mn=[f'{m} 分' for m in (0,15,30,45)]
    cyc=sel('請選擇週期',['每日','每週','每月'],'每日' if edit else None)
    tz=sel('請選擇時區',['UTC+08:00（Asia/Taipei）','UTC+00:00（UTC）'],'UTC+08:00（Asia/Taipei）' if edit else None)
    tm='<div style="display:flex;gap:var(--space-xs)">'+sel('請選擇時',hr,'9 時' if edit else None)+sel('請選擇分',mn,'30 分' if edit else None)+'</div>'
    stt=radios_plain('st',['啟用','不啟用'],'啟用' if edit else '不啟用')
    return cyc,tz,tm,stt
def radios_plain(name,opts,cur): return '<div class="choice-group">'+''.join(f'<label class="radio-row"><input type="radio" name="{name}"{" checked" if o==cur else ""}> {o}</label>' for o in opts)+'</div>'
def p_advschform(edit):
    cyc,tz,tm,stt=sch_fields(edit)
    if edit:
        top=ffro('指令名稱','Windows 防毒軟體資訊查詢<div class="os-tags"><span class="tag tag-primary">Windows10</span><span class="tag tag-primary">Windows11</span><span class="tag tag-primary">WindowsServer2016</span></div>')+ffro('指令說明','default')
        unit=ffro('指派單位','資訊處')
    else:
        top=cmd_fields()+ffw('指令說明','<input class="input" id="desc" placeholder="請輸入指令說明">',True)
        unit=ffw('指派單位','<select class="input-native" style="width:100%"><option>銀河市政府</option></select>'+xfer(ADV_UNITS),True)
    form='<form class="form-ll" onsubmit="return false"><p class="req-note"><span class="req">*</span>為必填選項</p>'+top+ffw('週期',cyc,True)+ffw('時區',tz)+ffw('排程時間',tm,True)+ffw('狀態',stt,True)+unit+'</form>'
    title='編輯' if edit else '新增'
    cmds='{'+','.join(f'"{k}":["{ "|".join(v[0]) }","{v[1]}"]' for k,v in CMDS.items())+'}'
    js='<script>(function(){'+toast_js()
    if edit: js+="document.getElementById('ok').addEventListener('click',function(){toast('已儲存排程設定')});"
    else: js+='var C='+cmds+'''; var cmd=document.getElementById('cmd'),sub=document.getElementById('sub'),tg=document.getElementById('osTags');cmd.addEventListener('change',function(){var c=C[cmd.value];tg.innerHTML='';if(!c){sub.innerHTML='<option>指令內容</option>';return}c[0].split('|').forEach(function(o){var s=document.createElement('span');s.className='tag tag-primary';s.textContent=o;tg.appendChild(s)});sub.innerHTML='<option>'+c[1]+'</option>'});'''+XFER_JS+"document.getElementById('ok').addEventListener('click',function(){if(!cmd.value||!document.getElementById('desc').value.trim()||!xr.children.length){toast('請填寫必填欄位','error');return}toast('已成功新增指令');setTimeout(function(){location.href='adv-schedule.html?ok=1'},1000)});"
    js+='})();</script>'
    body=f'<div class="sheet{" narrow" if edit else ""}"><div class="page-head"><div class="page-head-row"><h1>{title}</h1></div></div>{form}<div class="sheet-footer"><a class="btn btn-secondary" href="adv-schedule.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><button class="btn btn-primary" id="ok">{"儲存" if edit else "新增"}</button></div></div></div>'
    return page('advsch'+('edit' if edit else 'add'),title,body,ADV_CSS,extra_js=js,pg='advsch',crumbs=['進階控制',{'label':'進階控制排程管理','href':'adv-schedule.html'},title],tabs=False)
def p_aimodel():
    sw=lambda on:f'<label class="switch"><input type="checkbox"{" checked" if on else ""}><span class="track" data-on="使用" data-off="不使用"></span></label>'
    cn=lambda on:f'<span class="tag tag-{"success" if on else "gray"}">{"連接" if on else "未連接"}</span>'
    data=[(1,'示範供應商 A','nova-large-1','$0.0100',1,'2,000,000'),(0,'示範供應商 B','nova-mini-1','$0.0100',0,'不限制'),(1,'本機部署','local-llm-8b（Local）','$0.0100',1,'不限制')]
    rows=[[cn(a),b,c,d,sw(e),f_] for a,b,c,d,e,f_ in data]
    act='<a class="row-action action" href="ai-model-edit.html">編輯</a><span class="row-action danger" data-open="#delM">刪除</span>'
    left='<div class="filter-chips">'+chip('每頁顯示',['5 筆','10 筆','20 筆'],'5 筆')+'</div><span class="count-note">共 3 筆</span>'
    cc=''.join(th_sf(c) for c in ['連線狀態','供應商','模型名稱','費率估算 1k/Token','預設使用','月額度上限'])+'<th class="col-actions">操作</th>'
    tb=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+f'<td class="col-actions"><div class="row-actions">{act}</div></td></tr>' for r in rows)
    body=f'<div class="sheet">{toolbar(left,"<a class=\"btn btn-sm btn-secondary\" href=\"ai-model-edit.html?mode=new\"><i class=\"fa-solid fa-plus\"></i> 新增模型</a>")}<div class="table"><table><thead><tr>{cc}</tr></thead><tbody>{tb}</tbody></table></div></div>'
    dm='<div class="overlay" id="delM"><div class="modal modal-confirm"><div class="modal-body"><div class="confirm-title is-danger">確定要刪除此模型嗎？</div><p>刪除後，使用此模型的 AI 對話會改用預設模型</p></div><div class="modal-footer"><button class="btn btn-secondary" data-close>取消</button><button class="btn btn-danger" data-close id="delOk">刪除</button></div></div></div>'
    js='<script>(function(){'+toast_js()+"document.getElementById('delOk').addEventListener('click',function(){toast('刪除成功')})})();</script>"
    return page('aimodel','AI 模型設定',body,'',extra_js=js,after=dm,pg='aimodel',crumbs=ADV_CR('AI 模型設定'),tabs=False)
def p_aimodeledit():
    hp=lambda t:f'<div class="hint">{t}</div>'
    form=('<form class="form-ll" onsubmit="return false">'
      +ffw('供應商','<select class="input-native" style="width:100%"><option value="">請選擇供應商</option><option>示範供應商 A</option><option>示範供應商 B</option><option>本機部署</option></select>',True)
      +ffw('API 模型名稱','<input class="input" id="mn" placeholder="請輸入 API 模型名稱">'+hp('呼叫 API 時傳遞的模型參數，例如：nova-large-1'),True)
      +ffw('認證金鑰','<input class="input" type="password" id="mk" placeholder="請輸入認證金鑰">'+hp('若為空白代表不變更。系統已使用 AES-256-GCM 進行資料庫加密'),True)
      +ffw('推論溫度','<input class="input" placeholder="請輸入推論溫度">'+hp('值在 0～2 間。數值越接近 0 輸出越穩定，越大則越多隨機性'))
      +ffw('最大輸出限制','<input class="input" placeholder="請輸入最大輸出限制">'+hp('單次對話允許 AI 產出的字數上限，預防成本暴增'))
      +ffw('費率估算基數','<input class="input" placeholder="請輸入費率估算基數">'+hp('USD／1K Tokens，基於該模型定價設定，用於 AI 用量統計中推算大概成本'))
      +ffw('','<label class="checkbox-row"><input type="checkbox"> 設為預設模型，優先用於 AI 對話</label>')+'</form>')
    js='<script>(function(){'+toast_js()+'''var t=document.querySelector('.page-head h1');if(location.search.indexOf('mode=new')<0){t.textContent='編輯';var w=document.createTreeWalker(document.querySelector('.nav')||document.body,NodeFilter.SHOW_TEXT),n;while(n=w.nextNode()){if(n.nodeValue.trim()=='新增')n.nodeValue='編輯'}document.getElementById('mn').value='nova-large-1';document.getElementById('mk').value='';document.querySelector('select').selectedIndex=1;document.getElementById('ok').textContent='儲存'}
document.getElementById('ok').addEventListener('click',function(){var edit=t.textContent=='編輯';if(!document.querySelector('select').value||!document.getElementById('mn').value.trim()||(!edit&&!document.getElementById('mk').value)){toast('請填寫必填欄位','error');return}toast(edit?'已儲存模型設定':'已成功新增模型');setTimeout(function(){location.href='ai-model.html'},1000)})})();</script>'''
    body=f'<div class="sheet"><div class="page-head"><div class="page-head-row"><h1>新增</h1></div></div>{form}<div class="sheet-footer"><a class="btn btn-secondary" href="ai-model.html"><i class="fa-solid fa-arrow-left"></i> 回前頁</a><div class="right"><button class="btn btn-primary" id="ok">新增</button></div></div></div>'
    return page('aimodeledit','AI 模型設定',body,ADV_CSS,extra_js=js,pg='aimodel',crumbs=['進階控制',{'label':'AI 模型設定','href':'ai-model.html'},'新增'],tabs=False)

# ---------------- VANS 儀表板 ----------------
VV=['Nova Software','Orion Systems','Delta Browser Inc.','Helix Labs','Polar Soft']
def hbars(rows,mx):
    return '<div class="hb">'+''.join(f'<div class="hb-r"><span class="hb-l">{n}</span><span class="hb-t"><i style="width:{v/mx*100:.1f}%;background:{c}"></i></span></div>' for n,v,c in rows)+'</div>'
def tm_group(title,color,vals,flex):
    big=vals[0]; rest=vals[1:]
    small=''.join(f'<div class="tm-s" style="flex:{v};background:{color}"><b>{n}</b>{v}</div>' for n,v in rest)
    return f'<div class="tm-g" style="flex:{flex}"><div class="tm-h" style="background:{color}">{title}</div><div class="tm-b"><div class="tm-big" style="flex:3;background:{color}"><b>{big[0]}</b>{big[1]}</div><div class="tm-col" style="flex:2">{small}</div></div></div>'
def p_vans():
    k=kpis(kpi('資通系統數量',('0','','',None)),kpi('使用者電腦數量',('15','','',None)),kpi('安全性更新率',('0%','已更新：0　未更新：15','is-success',None)),kpi('高風險設備數量',('14','','is-danger',None)))
    sub=lambda titles,g: '<div style="margin:0 0 var(--space-xs)">'+head_toggle(titles,g)+'</div>'
    c1=card(1,'安全性更新情形',tools('col','exp'),pie([('更新',0,CH[0]),('未更新',15,CH[2])],donut=False,size=132))
    c2=card(1,'資產風險分佈',tools('exp'),sub(['平均','最高'],'v2')+panels('v2',[stacked(['無','低','中','高','嚴重'],[[5000],[40],[30],[20],[10]],[CH[8]],6000,140),stacked(['無','低','中','高','嚴重'],[[100],[600],[300],[200],[800]],[CH[8]],1000,140)]))
    c3=card(1,'裝置類別分佈',tools('exp'),pie([('資通系統',0,CH[3]),('使用者電腦',15,CH[0])],donut=False,size=132))
    c4=card(1,'裝置風險分佈',tools('exp'),stacked(['無','低','中','高','嚴重'],[[1],[0],[1],[2],[13]],[CH[0]],14,140))
    c5=card(3,'裝置作業系統分佈',tools('pie','exp'),stacked(['Windows 11','MacOS Ventura','MacOS Tahoe','MacOS Sonoma','MacOS Sequoia','MacOS Golden Gate'],[[3],[1],[4],[1],[4],[2]],[CH[0]],4,170))
    hb=hbars([(v,CH[0] if i==0 else CH[3]) for i,v in enumerate([])],1) if False else ''
    hv=lambda names:hbars([(n,v,CH[0] if i==0 else CH[3]) for i,(n,v) in enumerate(zip(names,[4200,1500,300,150,60]))],4500)
    c6=card(3,'弱點數量分析',tools('exp'),sub(['依廠商','依產品'],'v6')+panels('v6',[hv(['Apple Inc.','–','Microsoft Corporation','Mozilla Corporation','Google LLC']),hv(['Safari','macOS','Edge','Firefox','Chrome'])]))
    sv=SEVC
    tm='<div class="tm">'+tm_group('中：3042',sv['中'],[('Apple Inc.',1899),('–',767),('Microsoft',128),('Google',83),('Mozilla',48)],3042)+tm_group('高：2815',sv['高'],[('Apple Inc.',1829),('–',390),('Microsoft',258),('Mozilla',104),('Google',77)],2815)+'<div class="tm-g" style="flex:878;display:flex;flex-direction:column;gap:2px">'+tm_group('嚴重：499',sv['嚴重'],[('Apple Inc.',204),('–',163),('Mozilla',56)],499).replace('flex:499','flex:1')+tm_group('低：379',sv['低'],[('Apple Inc.',284),('–',66)],379).replace('flex:379','flex:1')+'</div></div>'
    c7=card(6,'弱點風險指數分佈',tools('exp'),sub(['依廠商','依產品'],'v7')+panels('v7',[tm,tm]))
    hd=table(['裝置','風險指數'],[[n,'10'] for n in ['yh-pc-0231','yh-pc-0102','yh-nb-0788','yh-pc-0455']],[None,'120px'])
    ha=table(['項','資產名稱','版本','廠商','裝置數量'],[[1,'MacOS Sequoia','15.7.3','–','1'],[2,'Safari','17.6 (19618.3.11.11.5)','Apple Inc.','1'],[3,'MacOS Ventura','13.7.2','–','1'],[4,'MacOS Tahoe','26.5.2','–','3']],['48px',None,'160px','110px','80px'])
    hv2=table(['項','CVE 編號','曝險等級／分數','裝置數量'],[[1,'CVE-2017-0011','低 1.6','3'],[2,'CVE-2017-0012','低 0.4','2'],[3,'CVE-2017-0017','低 2.6','1']],['48px',None,'140px','80px'])
    c8=ctog(3,'v8',['高風險設備','未完成安全性更新'],tools('exp'),[hd,hd]).replace('chart-card','card',1)
    c9=ctog(3,'v9',['高風險資產 Top5','高風險弱點 Top5'],tools('exp'),[ha,hv2]).replace('chart-card','card',1)
    css='.hb{display:flex;flex-direction:column;gap:var(--space-xs)}.hb-r{display:grid;grid-template-columns:140px 1fr;gap:var(--space-xs);align-items:center;font:var(--weight-regular) var(--text-caption2)}.hb-t{background:var(--bg-hover);height:16px;border-radius:2px;overflow:hidden}.hb-t i{display:block;height:100%}.tm{display:flex;gap:2px;height:240px}.tm-g{display:flex;flex-direction:column;gap:2px;min-width:0}.tm-h{color:#fff;font:var(--weight-semibold) var(--text-caption2);padding:2px var(--space-xs)}.tm-b{display:flex;gap:2px;flex:1;min-height:0}.tm-big,.tm-s{color:#fff;font:var(--weight-regular) var(--text-cap3);padding:var(--space-xxs);overflow:hidden}.tm-big b,.tm-s b{display:block;font-weight:400}.tm-col{display:flex;flex-direction:column;gap:2px;min-width:0}.tm-s{min-height:0}.vrow4{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--space-xs);margin-bottom:var(--space-xs)}.vrow4>.chart-card{grid-column:auto}'
    return page('vans','VANS 儀表板',k+'<div class="vrow4">'+c1+c2+c3+c4+'</div>'+dash(c5,c6,c7,c8,c9),css)

INC_ROWS=[('2026/12/16 15:40:00','CHR2026121601002','2026/12/16 15:35:20','使用者 user0023 於 yh-pc-0231 連續嘗試登入 11 次失敗，隨後由不常見的地點登入成功，疑似帳號密碼遭猜測','MDE',2,2,2,2,'已完成','非法入侵','其他'),
 ('2026/12/15 11:15:25','CHR2026121501001','2026/12/15 09:32:32','XDR Agent 在 yh-pc-0102 偵測到惡意程式「Local Analysis Malware」，已自動隔離檔案','Cortex',1,1,1,1,'已完成','其他 可疑活動','–'),
 ('2026/12/14 10:05:48','CHR2026121401003','2026/12/14 09:58:02','yh-sv-0007 對外連線至已知惡意網域，疑似遭植入後門程式，已阻斷連線並通知管理者','Cortex',3,3,2,2,'處理中','惡意程式','系統遭植入'),
 ('2026/12/12 14:22:31','CHR2026121201001','2026/12/12 13:47:10','yh-nb-0788 防竄改保護攔截 msconfig.exe 執行，請確認是否為正常使用之合規程式','Cortex',None,None,None,None,'已通知','其他 可疑活動','其他'),
 ('2026/12/10 08:31:05','CHR2026121001002','2026/12/10 02:13:44','yh-pc-0455 短時間內大量加密檔案，疑似勒索軟體行為，已自動中斷網路','MDE',4,3,3,4,'已完成','惡意程式','資料遭加密')]
def p_incident():
    LVC={1:'success',2:'success',3:'warning',4:'danger'}
    g=lambda n:f'<span class="tag tag-{LVC[n]}">{n} 級</span>' if n else '–'
    st=lambda s:f'<span class="tag tag-{"info" if s=="已完成" else "warning"}">{s}</span>' if s!='已通知' else s
    short=lambda t:t[:30]+'…' if len(t)>30 else t
    cols=['通報時間／系統事件編號','事件發生時間','事件說明','資料來源','通報等級','機密性','完整性','可用性','狀態','事件分類','破壞程度']
    rows=[[f'{a}<br>{b}',c,f'<span class="ev-desc" data-open="#evM" data-full="{d}">{short(d)}</span>',e,g(f),g(h),g(i),g(j),st(k),l,m] for a,b,c,d,e,f,h,i,j,k,l,m in INC_ROWS]
    act='<a class="row-action detail" href="incident-detail.html">詳細資訊</a>'
    t=lt(cols,[r+[act] for r in rows],minw=1700)
    flt=fdrawer('incFilter',[fld('關鍵字',inp('請輸入系統事件編號、事件編號、單位、監控人員等關鍵字')),fld('資料來源',nsel(['Cortex','MDE'],ph='請選擇資料來源')),fld('通報時間',drange('2026-12-01T00:00','2026-12-17T23:59')),fld('事件發生時間',drange('2026-12-01T00:00','2026-12-17T23:59')),fld('通報等級',nsel(['1 級','2 級','3 級','4 級'],ph='請選擇通報等級')),fld('機密性衝擊',nsel(['1 級','2 級','3 級','4 級'],ph='請選擇機密性衝擊')),fld('完整性衝擊',nsel(['1 級','2 級','3 級','4 級'],ph='請選擇完整性衝擊')),fld('可用性衝擊',nsel(['1 級','2 級','3 級','4 級'],ph='請選擇可用性衝擊')),fld('事件分類',nsel(['非法入侵','惡意程式','其他 可疑活動'],ph='請選擇事件分類')),fld('破壞程度',nsel(['系統遭植入','資料遭加密','其他'],ph='請選擇破壞程度'))])
    ev=modal('evM','事件說明','<p id="evTxt" style="white-space:pre-wrap"></p>','<button class="btn btn-primary" data-close>關閉</button>','640px')
    js='''<script>document.addEventListener('click',function(e){var d=e.target.closest('.ev-desc');if(d)document.getElementById('evTxt').textContent=d.dataset.full})</script>'''
    return lab_page('incident','資安通報',['資訊資產管理','資安通報'],sheet(ftool(count_chip(482,5,('5 筆','10 筆','20 筆')),fid='incFilter')+t+pager(482,5)),after=flt+ev,js=js)

# ---------------- 報表專區／VANS 管理／系統管理 ----------------
def pager(total,per):
    """分頁依筆數算頁數，不再固定顯示 5 頁"""
    n=max(1,-(-int(total)//int(per))); show=min(n,5); one=n==1
    d=' disabled' if one else ''
    return ('<div class="pagination"><button class="page" disabled><i class="fa-solid fa-angles-left"></i></button><button class="page" disabled><i class="fa-solid fa-angle-left"></i></button><button class="page current">1</button>'
        +''.join(f'<button class="page">{i}</button>' for i in range(2,show+1))
        +f'<button class="page"{d}><i class="fa-solid fa-angle-right"></i></button><button class="page"{d}><i class="fa-solid fa-angles-right"></i></button>'
        +('' if one else '<span class="jump">跳至 <span class="mini-input">1 <i class="fa-solid fa-angle-down"></i></span> 頁</span>')+'</div>')
def lt(cols,rows,act=True,sf=True,minw=900,tid=''):
    h=''.join(th_sf(c,sf) for c in cols)+('<th class="col-actions">操作</th>' if act else '')
    b=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r[:len(cols)])+(f'<td class="col-actions"><div class="row-actions">{r[len(cols)]}</div></td>' if act else '')+'</tr>' for r in rows)
    return f'<div class="table scroll-x"{tid}><table style="min-width:{minw}px"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'
RA_CLS={'edit':'action','delete':'danger'}
def ra(t,k='detail',attrs=''): return f'<span class="row-action {RA_CLS.get(k,k)}"{attrs or f" data-demo=\"{t}\""}>{t}</span>'
def ra_del(title,attrs=''): return f'<span class="row-action danger" data-del-row data-title="{title}" data-open="#delC"{attrs}>刪除</span>'
LAB_CSS='''.dropdown.fdd{position:fixed;top:0;left:0;min-width:160px}.dropdown.fdd.open{display:block}.dropdown.fdd .dropdown-option{cursor:pointer}
.ev-desc{color:var(--text-color);text-decoration:underline;cursor:pointer}.ev-desc:hover{color:var(--text-link)}
.lab-note{display:flex;align-items:center;gap:var(--space-xs);font:var(--weight-regular) var(--text-caption);color:var(--text-color);margin-bottom:var(--space-m)}.lab-note i,.lab-note svg{color:var(--tag-blue-text)}
.head-hint{font:var(--weight-regular) var(--text-caption);color:var(--text-color)}.head-hint .req{color:var(--tag-red-text)}
.add-row{display:flex;gap:var(--space-xs);align-items:flex-start}.add-row .input{flex:1}
.ff .err-hint{display:none;font:var(--weight-regular) var(--text-caption2);color:var(--tag-red-text);margin-top:var(--space-xxs)}.ff.error .err-hint{display:block}.ff.error .input{border-color:var(--danger-500)}
.empty-row td{text-align:center;color:var(--text-disable)}
.tr-new td{color:var(--text-disable)}
.op-x{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;cursor:pointer;color:var(--text-disable);margin-right:var(--space-xs);vertical-align:middle}.op-sub td{background:var(--bg-hover);white-space:normal;word-break:break-all;font:var(--weight-regular) var(--text-caption)}
.sec-save{display:flex;justify-content:flex-end;gap:var(--space-xs);margin-top:var(--space-m)}
.lab-sec+.lab-sec{margin-top:var(--space-big);padding-top:var(--space-big);border-top:1px solid var(--border-default)}
.health-foot{display:flex;justify-content:flex-end;align-items:center;gap:var(--space-m);margin-top:var(--space-big)}'''
LAB_JS='''(function(){
function req(f){var ok=[].every.call(f.querySelectorAll('[required]'),function(i){return i.value.trim()!==''});(f.closest('.modal')||f).querySelectorAll('[data-submit]').forEach(function(b){b.disabled=!ok||f.querySelector('.ff.error,.field.error')!=null})}
document.querySelectorAll('[data-req-form]').forEach(function(f){req(f);f.addEventListener('input',function(){req(f)})});
var pend=null;
document.addEventListener('click',function(e){
 var a=e.target.closest('[data-demo]');if(a){toast('示範版不會真的執行「'+a.dataset.demo+'」','info');return}
 var d=e.target.closest('[data-del-row]');if(d){pend=d.closest('tr');var t=document.getElementById('delCT');if(t)t.textContent=d.dataset.title||'確定要刪除嗎？';return}
 if(e.target.closest('#delOk')&&pend){var tb=pend.parentNode;pend.remove();pend=null;toast('已刪除');if(tb&&!tb.querySelector('tr')){tb.innerHTML='<tr class="empty-row"><td colspan="9">無資料</td></tr>'}document.dispatchEvent(new Event('rowsChanged'));return}
 var s=e.target.closest('[data-submit]');if(s&&!s.disabled){toast(s.dataset.msg||'已儲存');if(s.dataset.back){setTimeout(function(){location.href=s.dataset.back},700)}return}
 var t=e.target.closest('[data-dd]');var open=document.querySelector('.dropdown.fdd.open');
 if(t){var m=document.querySelector(t.dataset.dd);if(open&&open!==m)open.classList.remove('open');var r=t.getBoundingClientRect();m.style.top=(r.bottom+4)+'px';m.style.left=Math.min(r.left,innerWidth-200)+'px';m.classList.toggle('open');m._src=t;return}
 var o=e.target.closest('.dropdown.fdd .dropdown-option');if(o){var dd=o.closest('.dropdown');dd.classList.remove('open');dd.dispatchEvent(new CustomEvent('pick',{detail:{opt:o,src:dd._src}}));return}
 if(open&&!e.target.closest('.dropdown.fdd'))open.classList.remove('open');
});
window.addEventListener('scroll',function(){var o=document.querySelector('.dropdown.fdd.open');if(o)o.classList.remove('open')},true);
})();'''
DEMO_JS='<script>'+toast_js()+LAB_JS+'</script>'
DEL_C='<div class="overlay" id="delC"><div class="modal modal-confirm"><div class="modal-body"><div class="confirm-title is-danger" id="delCT">確定要刪除嗎？</div></div><div class="modal-footer"><button class="btn btn-secondary" data-close>關閉</button><button class="btn btn-danger" id="delOk" data-close>確定</button></div></div></div>'
def lab_page(key,title,crumbs,body,css='',after='',js='',pg=None):
    return page(key,title,body,LAB_CSS+css,extra_js=DEMO_JS+js,after=DEL_C+after,pg=pg or key,crumbs=crumbs,tabs=False)
def sheet(body): return f'<div class="sheet">{body}</div>'
def count_chip(total,n=10,opts=('5 筆','10 筆','20 筆','100 筆'),pre=''): return '<div class="filter-chips">'+chip('每頁顯示',list(opts),f'{n} 筆')+pre+f'</div><span class="count-note">{"共 "+str(total)+" 筆" if total else "查無資料"}</span>'
def ftool(left,right='',fid='genFilter'): return f'<div class="toolbar"><div class="toolbar-left">{left}</div><div class="toolbar-actions">{right}<button class="btn btn-sm btn-secondary btn-icon" title="內容篩選" aria-label="內容篩選" data-open="#{fid}"><i class="fa-solid fa-filter"></i></button></div></div>'
FOOT3='<span class="footer-left"><button class="btn btn-text" data-clear>清空</button></span><button class="btn btn-secondary" data-close>關閉</button><button class="btn btn-primary" data-close data-demo-ok>確認</button>'
def fld(label,ctl): return f'<div class="field">{f"<label>{label}</label>" if label else ""}{ctl}</div>'
def inp(ph,v='',t='text',extra=''): return f'<input class="input" type="{t}" placeholder="{ph}" value="{v}"{extra}>'
def nsel(opts,cur=None,ph=None,extra=''): return f'<select class="input-native" style="width:100%"{extra}>'+(f'<option value="">{ph}</option>' if ph else '')+''.join(f'<option{" selected" if o==cur else ""}>{o}</option>' for o in opts)+'</select>'
def drange(a,b): return f'<div class="field-row" style="align-items:center"><input class="input" type="datetime-local" value="{a}"><span>至</span><input class="input" type="datetime-local" value="{b}"></div>'
def fdrawer(i,fields): return drawer(i,'內容篩選','<div style="display:flex;flex-direction:column;gap:var(--space-m)">'+''.join(fields)+'</div>',FOOT3)
def modal(i,title,body,foot,w=''): return f'<div class="overlay" id="{i}"><div class="modal"{f" style=\"width:{w}\"" if w else ""}><div class="modal-header">{title}</div><div class="modal-body">{body}</div><div class="modal-footer">{foot}</div></div></div>'
def ll(fields,foot='',head=None,attrs=' data-req-form'):
    h=f'<div class="page-head"><div class="page-head-row"><h1>{head[0]}</h1>{"<span class=\"head-hint\"><span class=\"req\">*</span> 為必填選項</span>" if head[1] else ""}</div></div>' if head else ''
    return h+f'<form class="form-ll" onsubmit="return false"{attrs}>'+''.join(fields)+foot+'</form>'
def ff(label,ctl,req=False,cls='',hint=''): return f'<div class="ff {cls}"><label>{label}{" <span class=\"req\">*</span>" if req else ""}</label><div class="ff-control">{ctl}{hint}</div></div>'
def sfoot(back,primary): return f'<div class="sheet-footer">{f"<a class=\"btn btn-secondary\" href=\"{back}\"><i class=\"fa-solid fa-arrow-left\"></i> 回前頁</a>" if back else "<span></span>"}<div class="right">{primary}</div></div>'
def pbtn(t,msg='已儲存',back='',dis=True): return f'<button class="btn btn-primary" data-submit data-msg="{msg}"{f" data-back=\"{back}\"" if back else ""}{" disabled" if dis else ""}>{t}</button>'

# ---- 報表專區 ----
def p_report():
    rows=[]
    for m in range(1,13):
        if m in(1,2,6): st,t,a='<span class="tag tag-info">可下載</span>',f'2026/{m+1:02d}/19 18:3{m}:34',ra('下載 PDF','action',' data-dl')+ra('重新產生','delete',' data-regen')
        else: st,t,a='<span class="tag tag-gray">尚未產生</span>','–',ra('產生報表','delete',' data-gen')
        rows.append([f'2026年 {m:02d} 月 月報設定',st,t,a])
    lang='<button class="btn btn-secondary" data-dd="#langDd"><span id="langTxt">繁體中文</span> <i class="fa-solid fa-angle-down"></i></button>'
    top=f'<div class="page-head"><div class="page-head-row"><h1>報表專區</h1><div class="page-head-actions">{lang}<button class="btn btn-secondary" data-open="#rptSet"><i class="fa-solid fa-gear"></i> 報表設定</button></div></div><p class="page-desc">本報告係透過系統自動化機制，依據所彙整之原始資料產製，內容包含監控裝置數量、警示數量、資安事件、受影響裝置、高風險軟體等資訊，旨在提供資安態勢之初步參考。報告內容未經人工審核，部分指標可能受限於資料品質、收斂時間或偵測工具的特性，解讀時應注意其適用範圍與潛在誤差。針對資安事件之確認、研判與應處，仍應依賴資安監控團隊之專業分析與正式通報為準。</p></div>'
    sel='<div class="toolbar"><div class="toolbar-left"><div class="filter-chips">'+chip('年度',['2026 年','2025 年'],'2026 年')+'</div></div></div>'
    dd='<div class="dropdown fdd" id="langDd"><div class="dropdown-hint">請選擇報表語系</div><div class="dropdown-option current">繁體中文</div><div class="dropdown-option">English</div></div>'
    st=modal('rptSet','報表設定','<form class="form-ll" onsubmit="return false" data-req-form id="rptForm">'+ff('客戶名稱',inp('請輸入客戶名稱',extra=' required'),True)+ff('報告名稱',inp('請輸入報告名稱',extra=' required'),True)+'</form>','<button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close data-submit data-msg="報表設定已儲存" form="rptForm" disabled>儲存</button>','640px')
    js='''<script>(function(){var f=document.getElementById('rptForm'),b=document.querySelector('#rptSet [data-submit]');f.addEventListener('input',function(){b.disabled=[].some.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()})});
document.getElementById('langDd').addEventListener('pick',function(e){var o=e.detail.opt;this.querySelectorAll('.dropdown-option').forEach(function(x){x.classList.toggle('current',x===o)});document.getElementById('langTxt').textContent=o.textContent;toast('報表語系已切換為 '+o.textContent)});
function ts(){var d=new Date(),p=function(n){return(n<10?'0':'')+n};return d.getFullYear()+'/'+p(d.getMonth()+1)+'/'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds())}
document.addEventListener('click',function(e){var g=e.target.closest('[data-gen],[data-regen]'),r=g&&g.closest('tr');
 if(e.target.closest('[data-dl]')){toast('示範版不提供下載檔案','info');return}
 if(!g)return;var c=r.children;c[1].innerHTML='<span class="tag tag-warning">產生中</span>';c[3].querySelector('.row-actions').innerHTML='<span class="row-action disabled">產生中…</span>';
 setTimeout(function(){c[1].innerHTML='<span class="tag tag-info">可下載</span>';c[2].textContent=ts();c[3].querySelector('.row-actions').innerHTML='<span class="row-action action" data-dl>下載 PDF</span><span class="row-action danger" data-regen>重新產生</span>';toast(r.children[0].textContent.replace(' 月報設定','')+'月報已產生')},1500)});})();</script>'''
    return lab_page('report','報表專區',['統計報表','報表專區'],sheet(top+sel+lt(['月報設定','執行狀態','建立時間'],rows,minw=800)),after=dd+st,js=js)

# ---- VANS 管理 ----
def p_vansreport():
    t=lambda v:f'<span class="tag tag-{"danger" if float(v)>=7 else "warning" if float(v)>=4 else "success"}">{v}</span>'
    data=[('2026-10-15 16:51','7.70','10.0','0','15','11042','–'),('2026-09-24 09:34','8.25','10.0','0','13','10174','–'),('2026-09-14 14:59','7.71','10.0','0','14','8987','–'),('2026-06-30 11:02','6.82','9.8','0','13','7413','–'),('2026-02-09 10:29','6.04','10.0','1','3','6086','–')]
    dl='<span class="row-action action" data-dd="#dlDd">下載 <i class="fa-solid fa-angle-down"></i></span>'
    rows=[[d,t(a),t(b),c,e,f,g,(ra('上傳','detail',' data-open="#upC"') if i==0 else '')+dl+ra_del('確定要刪除此風險報告嗎？')] for i,(d,a,b,c,e,f,g) in enumerate(data)]
    left=count_chip(6,5,('5 筆','10 筆','20 筆'),chip('資料來源機關',['全部','銀河市政府'],'全部'))
    right='<button class="btn btn-sm btn-secondary" id="addRpt"><i class="fa-solid fa-plus"></i> 新增風險報告</button>'
    note='<div class="lab-note"><i class="fa-solid fa-circle-info"></i>新增風險報告因資料量，需耗時數分鐘到數十分鐘不等</div>'
    dd='<div class="dropdown fdd" id="dlDd">'+''.join(f'<div class="dropdown-option">{x}</div>' for x in ['資通系統資產清冊','使用者電腦資產清冊','資通系統弱點清冊','使用者電腦弱點清冊','資通系統安全性更新清冊','使用者電腦安全性更新清冊'])+'</div>'
    up=modal('upC','上傳至技服 VANS','<div class="confirm-title" style="margin-bottom:var(--space-m)">確定要上傳此資料至技服 VANS 嗎？</div><div class="field"><label>間隔時間</label>'+nsel(['1 小時','2 小時','3 小時','4 小時'],'2 小時')+'<div class="help">若收到「須待資產弱點比對完成後才可再上傳資產」信件，請調整間隔時間</div></div>','<button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close data-submit data-msg="已排入上傳，完成後會寄信通知">上傳</button>','440px')
    ok=modal('newOk','新增風險報告','<p>報告建立成功，資料轉換處理中</p>','<button class="btn btn-primary" data-close>關閉</button>','440px')
    flt=fdrawer('genFilter',[fld('關鍵字',inp('請輸入關鍵字'))])
    js='''<script>(function(){document.getElementById('dlDd').addEventListener('pick',function(e){toast('示範版不提供下載「'+e.detail.opt.textContent+'」','info')});
var b=document.getElementById('addRpt');b.addEventListener('click',function(){b.disabled=true;var tb=document.querySelector('.table tbody'),tr=document.createElement('tr');tr.className='tr-new';var d=new Date(),p=function(n){return(n<10?'0':'')+n};
tr.innerHTML='<td class="sticky-l">'+d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+' <span class="tag tag-gray">新增中 0%</span></td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td><td class="col-actions sticky-r"><div class="row-actions"><span class="row-action disabled">下載</span></div></td>';tb.prepend(tr);if(tb.children.length>5)tb.lastElementChild.remove();
var n=0,tg=tr.querySelector('.tag'),iv=setInterval(function(){n+=20;tg.textContent='新增中 '+n+'%';if(n>=100){clearInterval(iv);tr.className='';tg.remove();var c=tr.children;c[1].innerHTML='<span class="tag tag-danger">7.42</span>';c[2].innerHTML='<span class="tag tag-danger">10.0</span>';c[3].textContent='0';c[4].textContent='13';c[5].textContent='11208';c[7].querySelector('.row-actions').innerHTML='<span class="row-action action" data-dd="#dlDd">下載 <i class="fa-solid fa-angle-down"></i></span><span class="row-action danger" data-del-row data-title="確定要刪除此風險報告嗎？" data-open="#delC">刪除</span>';b.disabled=false;var cn=document.querySelector('.count-note');cn.textContent='共 7 筆';document.getElementById('newOk').querySelector('[data-close]');var o=document.getElementById('newOkOpen');o.click()}},700)})})();</script>'''
    opener='<button id="newOkOpen" data-open="#newOk" hidden></button>'
    return lab_page('vansreport','風險報告',['VANS 管理','風險報告'],sheet(ftool(left,right)+note+lt(['報告日期','風險指數','風險指數（最高）','資通系統資產數量','使用者電腦資產數量','弱點數量','處理情形'],rows,minw=1160)+pager(6,5)+opener),after=dd+up+ok+flt,js=js)
API_PARAM=[('ApiKey','機關 API Key'),('oid','機關 OID'),('orgName','機關名稱'),('identifier','資產識別碼'),('assetGroupCode','資產群組'),('assetName','資產名稱'),('brand','資產廠商'),('version','資產版本'),('cpe','CPE 2.3'),('cpeName','CPE 完整名稱')]
KB_PARAM=[('api_key','機關 API Key'),('oid','機關 OID'),('unit_name','機關名稱'),('identifier','資產識別碼'),('kbid','已安裝 KBID')]
RET=[('0101','上傳成功','上傳成功'),('0201','API KEY 錯誤','API KEY 錯誤'),('0202','使用的機關 IP 不存在','使用的機關 IP 不存在'),('0203','使用的 IP 尚未通過審核','使用的 IP 尚未通過審核'),('0301','JSON 檔案資料格式錯誤','JSON 檔案資料格式錯誤'),('0302','JSON 檔案資料欄位值未填寫','JSON 檔案資料內，第 n 筆資料的（機關 OID）欄位值未填寫'),('0303','JSON 檔案資料欄位值格式錯誤','JSON 檔案資料內，第 n 筆資料的（機關 OID）欄位值格式錯誤'),('0304','JSON 檔案資料欄位值大小超過限制','JSON 檔案資料內，第 n 筆資料的（機關 OID）欄位值大小超過限制'),('0305','JSON 檔案資料欄位值不存在本系統','JSON 檔案資料內，第 n 筆資料的（機關 OID）欄位值不存在本系統'),('0306','機關 OID 欄位值非機關 OID 或非其下屬機關 OID','JSON 檔案資料內，第 n 筆資料的（機關 OID）欄位值非機關 OID 或非其下屬機關 OID'),('0401','上傳資料筆數超過系統規定的上限值','JSON 檔案資料內的上傳資料筆數超過系統規定的上限值'),('0402','重複上傳相同的資訊資產','JSON 檔案資料內的第 n 筆資料重複上傳'),('0491','發生非預期錯誤','發生非預期錯誤'),('0501','系統停機中','VANS 系統已停機，正在執行例行性維護作業')]
def p_vansset():
    s1=ll([ff('VANS 機關 OID',inp('請輸入 VANS 機關 OID','2.16.886.101.90000')),ff('VANS 2.0 API Key',inp('VANS 2.0 API Key','••••••••••••••••',t='password')),ff('是否啟用介接技服 API 功能',radios_plain('a',['啟用','不啟用'],'啟用')),ff('是否自動傳送',radios_plain('b',['是','否'],'否')),ff('VANS API 版本',radios_plain('c',['2'],'2'))],'<div class="sec-save"><button class="btn btn-primary" data-submit data-msg="介接設定已儲存">儲存</button></div>',attrs='')
    s2=ll([ff('特殊符號',inp('','&quot;\\&#39;;&amp;'))],'<div class="sec-save"><button class="btn btn-primary" data-submit data-msg="其他設定已儲存">儲存</button></div>',attrs='')
    urls=[('API 網址','https://vans.example.org/vans2/'),('資訊資產（資通系統）','asset/InsertServerUnitproduct'),('資訊資產（使用者電腦）','asset/InsertPcUnitproduct'),('安全性更新（資通系統）','asset/InsertServerUnitKBID'),('安全性更新（使用者電腦）','asset/InsertPcUnitKBID')]
    s3=ll([ff(a,inp('',b)) for a,b in urls],'<div class="sec-save"><button class="btn btn-text" data-demo="回復初始設定"><i class="fa-solid fa-rotate-right"></i> 回復初始設定</button><button class="btn btn-primary" data-submit data-msg="API 網址已儲存">儲存</button></div>',attrs='')
    sch_row=f'<tr><td>{nsel(["每日","每週","每月"],"每月")}</td><td>{nsel([f"{d} 日" for d in range(1,29)],"2 日")}</td><td><div class="field-row" style="align-items:center">{nsel([str(h) for h in range(24)],"3")}<span>：</span>{nsel([f"{m:02d}" for m in range(0,60,5)],"00")}</div></td><td>{nsel(["1 小時","2 小時","3 小時","4 小時"],"2 小時")}</td><td>–</td><td class="col-actions"><div class="row-actions"><span class="row-action action" id="schAdd">新增</span></div></td></tr>'
    sch=f'<div class="table"><table class="cols-fixed"><colgroup><col style="width:160px"><col style="width:160px"><col style="width:220px"><col><col style="width:100px"><col style="width:120px"></colgroup><thead><tr><th>重複</th><th>日期／星期</th><th>時間</th><th>間隔時間</th><th>是否啟用</th><th class="col-actions">操作</th></tr></thead><tbody id="schBody">{sch_row}</tbody></table></div><p class="help">若收到「須待資產弱點比對完成後才可再上傳資產」信件，請調整間隔時間</p>'
    s4=f'<dl class="def-list cols-2">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a,b in API_PARAM)+'</dl>'
    s5=f'<dl class="def-list cols-2">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a,b in KB_PARAM)+'</dl>'
    s6=lt(['資訊資產回傳代號','已安裝 KBID 回傳代號','訊息描述說明','訊息描述範例'],[[f'AST-SERV／PC-{c}',f'KBID-SERV／PC-{c}',a,b] for c,a,b in RET],act=False,sf=False,minw=900)
    S=lambda t,b:f'<div class="lab-sec"><div class="section-head chart-head"><h3 class="section-title" style="margin:0">{t}</h3></div>{b}</div>'
    body=S('介接 VANS 系統設定',s1)+S('其他設定',s2)+S('介接 VANS API 網址設定',s3)+S('VANS 自動傳送排程設定',sch)+S('資訊資產 API 參數說明',s4)+S('KBID API 參數說明',s5)+S('回傳代號與訊息描述說明',s6)
    js='''<script>document.getElementById('schAdd').addEventListener('click',function(){var r=this.closest('tr'),v=[].map.call(r.querySelectorAll('select'),function(s){return s.value});var tr=document.createElement('tr');tr.innerHTML='<td>'+v[0]+'</td><td>'+v[1]+'</td><td>'+v[2]+'：'+v[3]+'</td><td>'+v[4]+'</td><td><span class="tag tag-info">啟用</span></td><td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del-row data-title="確定要刪除此排程嗎？" data-open="#delC">刪除</span></div></td>';r.parentNode.insertBefore(tr,r);toast('已新增排程')})</script>'''
    return lab_page('vansset','VANS 設定',['VANS 管理','VANS 設定'],sheet(body),js=js)
CVSS_RATE=[('None 無','gray','0－0'),('Low 低','success','0.1－3.9'),('Medium 中','warning','4.0－6.9'),('High 高','danger','7.0－8.9'),('Critical 嚴重','critical','9.0－10.0')]
def lvl_of(s): return 'Critical' if s>=9 else 'High' if s>=7 else 'Medium' if s>=4 else 'Low'
def p_vansnotify():
    C={'Low':'success','Medium':'warning','High':'danger','Critical':'critical'}
    data=[(4.0,True,['soc-team@example.org','it-admin@example.org']),(7.0,True,['soc-team@example.org']),(9.0,False,[])]
    rows=[[str(s),f'<span class="tag tag-{C[lvl_of(s)]}">{lvl_of(s)}</span>',f'<span class="tag tag-{"info" if on else "gray"}">{"啟用" if on else "不啟用"}</span>','、'.join(m) or '–',f'<span class="row-action action" data-open="#editScore" data-score="{s}" data-on="{int(on)}">編輯分數</span>'+lnk('管理信箱',f'vans-notify-mail.html?s={s}')+ra_del('確定要刪除此分數嗎？')] for s,on,m in data]
    right='<button class="btn btn-sm btn-secondary" data-open="#cvssM">查看 CvssRating</button><button class="btn btn-sm btn-secondary" data-open="#addScore"><i class="fa-solid fa-plus"></i> 新增分數</button>'
    tb='<div class="toolbar"><div class="toolbar-left"><span class="count-note" id="scoreCnt">共 3 種分數</span></div><div class="toolbar-actions">'+right+'</div></div>'
    sw=lambda on:f'<label class="switch"><input type="checkbox"{" checked" if on else ""}><span class="track" data-on="ON" data-off="OFF"></span></label>'
    num='<input class="input" type="number" min="0" max="10" step="0.1" placeholder="0.0－10" required>'
    add=modal('addScore','新增嚴重程度分數','<form class="form-ll" onsubmit="return false" data-req-form id="addF">'+ff('嚴重程度分數',num,hint='<div class="help">嚴重程度超過此分數時，將會自動傳送電子郵件通知</div>')+ff('是否啟用',sw(True))+'</form>','<button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close data-submit id="addOk" data-msg="已新增分數" disabled>新增分數</button>','640px')
    ed=modal('editScore','編輯嚴重程度分數','<form class="form-ll" onsubmit="return false" data-req-form id="edF">'+ff('嚴重程度分數',num.replace('placeholder','id="edNum" placeholder'),hint='<div class="help">嚴重程度超過此分數時，將會自動傳送電子郵件通知</div>')+ff('是否啟用',sw(True).replace('<input','<input id="edOn"'))+'</form>','<button class="btn btn-secondary" data-close>取消</button><button class="btn btn-primary" data-close data-submit id="edOk" data-msg="分數已儲存" disabled>儲存</button>','640px')
    cv=modal('cvssM','CvssRating',lt(['嚴重程度','分數級距'],[[f'<span class="tag tag-{c}">{n}</span>',r] for n,c,r in CVSS_RATE],act=False,sf=False,minw=400),'<button class="btn btn-primary" data-close>關閉</button>','640px')
    js='''<script>(function(){var C={Low:'success',Medium:'warning',High:'danger',Critical:'critical'};function lv(s){return s>=9?'Critical':s>=7?'High':s>=4?'Medium':'Low'}var cur=null,ed=document.getElementById('edNum'),eb=document.getElementById('edOk');
document.addEventListener('click',function(e){var b=e.target.closest('[data-score]');if(b){cur=b.closest('tr');ed.value=b.dataset.score;document.getElementById('edOn').checked=b.dataset.on=='1';eb.disabled=true}});
ed.addEventListener('input',function(){eb.disabled=!ed.value});document.getElementById('edOn').addEventListener('change',function(){eb.disabled=!ed.value});
eb.addEventListener('click',function(){if(!cur)return;var s=parseFloat(ed.value),on=document.getElementById('edOn').checked;var c=cur.children;c[0].textContent=s;c[1].innerHTML='<span class="tag tag-'+C[lv(s)]+'">'+lv(s)+'</span>';c[2].innerHTML='<span class="tag tag-'+(on?'info':'gray')+'">'+(on?'啟用':'不啟用')+'</span>';var k=cur.querySelector('[data-score]');k.dataset.score=s;k.dataset.on=on?1:0});
document.getElementById('addOk').addEventListener('click',function(){var f=document.getElementById('addF'),s=parseFloat(f.querySelector('input[type=number]').value),on=f.querySelector('input[type=checkbox]').checked;var tb=document.querySelector('.table tbody'),tr=document.createElement('tr');var em=tb.querySelector('.empty-row');if(em)em.remove();
tr.innerHTML='<td class="sticky-l">'+s+'</td><td><span class="tag tag-'+C[lv(s)]+'">'+lv(s)+'</span></td><td><span class="tag tag-'+(on?'info':'gray')+'">'+(on?'啟用':'不啟用')+'</span></td><td>–</td><td class="col-actions sticky-r"><div class="row-actions"><span class="row-action action" data-open="#editScore" data-score="'+s+'" data-on="'+(on?1:0)+'">編輯分數</span><a class="row-action detail" href="vans-notify-mail.html?s='+s+'">管理信箱</a><span class="row-action danger" data-del-row data-title="確定要刪除此分數嗎？" data-open="#delC">刪除</span></div></td>';tb.appendChild(tr);f.reset();cnt()});
function cnt(){document.getElementById('scoreCnt').textContent='共 '+document.querySelectorAll('.sheet .table tbody tr:not(.empty-row)').length+' 種分數'}document.addEventListener('rowsChanged',cnt)})();</script>'''
    return lab_page('vansnotify','通知設定',['VANS 管理','通知設定'],sheet(tb+lt(['分數','嚴重程度','是否啟用','電子郵件'],rows,minw=900)),after=add+ed+cv,js=js)
def p_vansmail():
    mails=['soc-team@example.org','it-admin@example.org']
    rows=''.join(f'<tr><td>{m}</td><td class="col-actions"><div class="row-actions">{ra_del("確定要刪除此電子郵件嗎？")}</div></td></tr>' for m in mails)
    tbl=f'<div class="table"><table><thead><tr><th>電子郵件</th><th class="col-actions">操作</th></tr></thead><tbody id="mailBody">{rows}</tbody></table></div>'
    form=ll([ff('嚴重程度分數','<span class="auto-value" id="mScore" style="color:var(--text-color)">4</span><div class="help">嚴重程度超過此分數時，將會自動傳送電子郵件通知</div>',cls='mid'),ff('新增電子郵件','<textarea class="input" id="mIn" placeholder="請輸入電子郵件，多筆請用「,」區隔" required></textarea><div class="err-hint">電子郵件格式錯誤</div><div style="margin-top:var(--space-xs)"><button class="btn btn-secondary" id="mAdd" disabled><i class="fa-solid fa-plus"></i> 新增</button></div>')],head=('管理信箱',False),attrs='')
    body=form+'<div class="section" style="margin-top:var(--space-big)"><div class="chart-head"><h3 class="section-title" style="margin:0">電子郵件列表</h3></div>'+tbl+'</div>'+sfoot('vans-notify.html','')
    js='''<script>(function(){var q=new URLSearchParams(location.search).get('s');if(q)document.getElementById('mScore').textContent=q;var i=document.getElementById('mIn'),b=document.getElementById('mAdd'),ff=i.closest('.ff'),re=/^[^@\\s,]+@[^@\\s,]+\\.[^@\\s,]+$/;
function list(){return i.value.split(',').map(function(x){return x.trim()}).filter(Boolean)}
i.addEventListener('input',function(){var l=list(),bad=l.some(function(x){return !re.test(x)});ff.classList.toggle('error',bad&&l.length>0);b.disabled=!l.length||bad});
b.addEventListener('click',function(){var tb=document.getElementById('mailBody');var em=tb.querySelector('.empty-row');if(em)em.remove();list().forEach(function(m){var tr=document.createElement('tr');tr.innerHTML='<td></td><td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del-row data-title="確定要刪除此電子郵件嗎？" data-open="#delC">刪除</span></div></td>';tr.firstChild.textContent=m;tb.appendChild(tr)});i.value='';b.disabled=true;toast('已新增電子郵件')})})();</script>'''
    return lab_page('vansmail','管理信箱',['VANS 管理',{'label':'通知設定','href':'vans-notify.html'},'管理信箱'],sheet(body),js=js,pg='vansnotify')
def p_vanslog():
    flt=fdrawer('genFilter',[fld('id',inp('請輸入 id',t='number')),fld('API',inp('請輸入 API')),fld('HTTP 方法',nsel(['GET','POST','PUT','DELETE'],ph='請選擇')),fld('執行狀態',nsel(['Success','Fail'],ph='請選擇')),fld('請求參數',inp('請輸入請求參數')),fld('回應',inp('請輸入回應')),fld('回應碼',inp('請輸入回應碼',t='number')),fld('IP 位置',inp('請輸入 IP 位置')),fld('執行時間',drange('2026-12-03T16:13','2026-12-09T16:13'))])
    empty='<tr class="empty-row"><td colspan="9">查無資料</td></tr>'
    t=lt(['id','API','HTTP 方法','執行狀態','請求參數','回應','回應碼','IP 位置','執行時間'],[],act=False,minw=1100).replace('<tbody></tbody>',f'<tbody>{empty}</tbody>')
    return lab_page('vanslog','介接日誌',['VANS 管理','介接日誌'],sheet(ftool(count_chip(0,100,('10 筆','20 筆','100 筆')))+t),after=flt)

# ---- 系統管理 ----
ORGS=[('銀河市政府','',0),('資訊處','銀河市政府',1),('主計室','銀河市政府',1)]
def orgname(n,lv): return f'<b style="color:var(--text-link)">{n}</b>' if lv==0 else f'<span style="padding-left:var(--space-big)">{n}</span>'
def p_org():
    rows=[[orgname(n,lv),p,lnk('新增子單位',f'org-edit.html?parent={n}')+f'<a class="row-action action" href="org-edit.html?edit={n}">編輯</a>'+(ra_del('確定要刪除此組織嗎？') if lv else ra('刪除','delete',' data-demo="刪除最上層組織"'))] for n,p,lv in ORGS]
    return lab_page('org','組織管理',['系統管理','組織管理'],sheet(lt(['組織名稱','上層組織名稱'],rows,sf=False,minw=800)))
def p_orgedit():
    fs=[ff('上層組織名稱','<span id="oParent">銀河市政府</span>',cls='mid pfield'),ff('組織名稱',inp('請輸入組織名稱',extra=' id="oName" required'),True),ff('是否啟用',radios_plain('on',['啟用','不啟用'],'啟用'))]
    body=ll(fs,sfoot('org.html',pbtn('新增','已新增組織','org.html').replace('<button','<button id="oBtn"')),head=('新增組織',True))
    js='''<script>(function(){var q=new URLSearchParams(location.search),e=q.get('edit');if(q.get('parent'))document.getElementById('oParent').textContent=q.get('parent');
if(e){document.querySelector('.page-head h1').textContent='編輯組織';document.querySelector('.pfield').remove();var n=document.getElementById('oName');n.value=e;var b=document.getElementById('oBtn');b.textContent='儲存';b.dataset.msg='組織已儲存';b.disabled=false;document.title='RAVEN｜編輯組織'}})();</script>'''
    return lab_page('orgedit','新增組織',['系統管理',{'label':'組織管理','href':'org.html'},'組織'],sheet(body),js=js,pg='org')
GROUPS={'銀河市政府':['192.0.2'],'資訊處':['192.0.2.1-100'],'主計室':[]}
def p_group():
    rows=[[orgname(n,lv),'、'.join(GROUPS[n]) or '–',f'<a class="row-action action" href="group-edit.html?org={n}">編輯</a>'] for n,p,lv in ORGS]
    return lab_page('group','群組管理',['系統管理','群組管理'],sheet(lt(['組織名稱','網段群組'],rows,sf=False,minw=800)))
def p_groupedit():
    fs=[ff('組織名稱','<span id="gOrg">銀河市政府</span>',True,'mid'),ff('網段群組',inp('請輸入網段群組',extra=' id="gIn"')+'<div class="err-hint">網段群組格式錯誤，參考格式：1.1、1.1.1、1.1.1-255、1.1.1.1-255</div><div style="margin-top:var(--space-xs)"><button class="btn btn-secondary" id="gAdd" disabled><i class="fa-solid fa-plus"></i> 新增</button></div>',True)]
    tbl='<div class="table"><table><thead><tr><th>網段群組</th><th class="col-actions">操作</th></tr></thead><tbody id="gBody"></tbody></table></div>'
    body=ll(fs,head=('編輯組織',True),attrs='')+f'<div class="section" style="margin-top:var(--space-big)"><div class="chart-head"><h3 class="section-title" style="margin:0">網段群組列表 <span class="req" style="color:var(--tag-red-text)">*</span></h3></div>{tbl}</div>'+sfoot('group.html','')
    js='''<script>(function(){var G='''+_json.dumps(GROUPS,ensure_ascii=False)+''',o=new URLSearchParams(location.search).get('org')||'銀河市政府';document.getElementById('gOrg').textContent=o;var tb=document.getElementById('gBody');
function row(v){var tr=document.createElement('tr');tr.innerHTML='<td></td><td class="col-actions"><div class="row-actions"><span class="row-action danger" data-del-row data-title="確定要刪除此網段群組嗎？" data-open="#delC">刪除</span></div></td>';tr.firstChild.textContent=v;tb.appendChild(tr)}
(G[o]||[]).forEach(row);if(!tb.children.length)tb.innerHTML='<tr class="empty-row"><td colspan="2">無資料</td></tr>';
var i=document.getElementById('gIn'),b=document.getElementById('gAdd'),ff=i.closest('.ff');function ok(v){var m=v.match(/^(\\d{1,3})(\\.\\d{1,3}){1,3}(-(\\d{1,3}))?$/);if(!m)return false;return v.split('-').join('.').split('.').every(function(n){return +n<=255})}
i.addEventListener('input',function(){var v=i.value.trim(),g=ok(v);ff.classList.toggle('error',!!v&&!g);b.disabled=!g});
b.addEventListener('click',function(){var em=tb.querySelector('.empty-row');if(em)em.remove();row(i.value.trim());i.value='';b.disabled=true;toast('已新增網段群組')})})();</script>'''
    return lab_page('groupedit','編輯組織',['系統管理',{'label':'群組管理','href':'group.html'},'編輯組織'],sheet(body),js=js,pg='group')
STAFF=[('demo01','示範使用者','demo01@example.org','組織管理者',0),('demo02','林小明','demo02@example.org','單位管理者',1),('demo03','陳小華','demo03@example.org','單位管理者',1),('demo04','王小美','demo04@example.org','組織管理者',1),('demo05','李小強','demo05@example.org','組織管理者',1),('demo06','張小芸','demo06@example.org','單位管理者',1),('demo07','黃小傑','demo07@example.org','組織管理者',1),('demo08','吳小婷','demo08@example.org','單位管理者',1)]
def p_staff():
    rows=[[a,b,c,d,'<span class="tag tag-info">使用中</span>',f'<a class="row-action action" href="staff-edit.html?u={a}">編輯</a>'+(ra_del('確定要刪除此帳號嗎？') if x else '')] for a,b,c,d,x in STAFF]
    flt=fdrawer('genFilter',[fld('組織名稱',nsel(['全部']+[n for n,_,_ in ORGS],'全部')),fld('登入帳號',inp('請輸入登入帳號')),fld('顯示名稱',inp('請輸入顯示名稱')),fld('電子郵件信箱',inp('請輸入電子郵件信箱')),fld('是否啟用',nsel(['全部','啟用','不啟用'],'全部'))])
    js='''<script>document.addEventListener('rowsChanged',function(){document.querySelector('.count-note').textContent='共 '+document.querySelectorAll('.sheet .table tbody tr:not(.empty-row)').length+' 筆'})</script>'''
    return lab_page('staff','人員基本資料管理',['系統管理','人員基本資料管理'],sheet(ftool(count_chip(len(STAFF),10,('10 筆','20 筆','50 筆')),'<a class="btn btn-sm btn-secondary" href="staff-edit.html"><i class="fa-solid fa-plus"></i> 新增人員</a>')+lt(['登入帳號','顯示名稱','電子郵件信箱','角色名稱','帳號狀態'],[r[:5]+[r[5]] for r in rows],minw=1000)+pager(len(STAFF),10)),after=flt,js=js)
def p_staffedit():
    cb='<div class="choice-group">'+''.join(f'<label class="checkbox-row"><input type="checkbox" name="role" value="{r}"> {r}</label>' for r in ['組織管理者','單位管理者'])+'</div>'
    fs=[ff('組織名稱',nsel([n for n,_,_ in ORGS],ph='請選擇組織名稱',extra=' required id="sOrg"'),True),ff('登入帳號',inp('請輸入登入帳號',extra=' required id="sAcc"'),True),ff('顯示名稱',inp('請輸入顯示名稱',extra=' required id="sName"'),True),ff('電子郵件信箱',inp('請輸入電子郵件信箱',t='email',extra=' required id="sMail"'),True),ff('時區',nsel(['UTC+08:00','UTC+09:00','UTC+00:00'],'UTC+08:00')),ff('權限',cb),ff('是否啟用',radios_plain('on',['啟用','不啟用'],'不啟用')),ff('新密碼',inp('請輸入新密碼',t='password',extra=' required autocomplete="new-password"'),True,'pw'),ff('再次輸入新密碼',inp('再次輸入新密碼',t='password',extra=' required autocomplete="new-password"'),True,'pw')]
    body=ll(fs,sfoot('staff.html',pbtn('儲存','已新增人員','staff.html').replace('<button','<button id="sBtn"')),head=('新增人員',True))
    js='''<script>(function(){var S='''+_json.dumps({a:[b,c,d] for a,b,c,d,x in STAFF},ensure_ascii=False)+''',u=new URLSearchParams(location.search).get('u');if(!u||!S[u])return;var s=S[u];
document.querySelector('.page-head h1').textContent='編輯人員';document.title='RAVEN｜編輯人員';var a=document.getElementById('sAcc');a.value=u;a.disabled=true;document.getElementById('sName').value=s[0];document.getElementById('sMail').value=s[1];document.getElementById('sOrg').value='銀河市政府';
document.querySelectorAll('input[name=role]').forEach(function(c){c.checked=c.value==s[2]});document.querySelectorAll('input[name=on]').forEach(function(r){r.checked=r.parentNode.textContent.trim()=='啟用'});
document.querySelectorAll('.ff.pw').forEach(function(f){f.querySelector('.req').remove();var i=f.querySelector('input');i.required=false;i.placeholder='不修改請留空'});var b=document.getElementById('sBtn');b.dataset.msg='人員資料已儲存';b.disabled=false})();</script>'''
    return lab_page('staffedit','新增人員',['系統管理',{'label':'人員基本資料管理','href':'staff.html'},'人員'],sheet(body),js=js,pg='staff')
def p_oplog():
    ok='<span class="tag tag-success">Success</span>'
    kinds=[('RunnableSyncCortexKbidListData','syncRunnableSyncCortexKbidListDataWithResult','Create','tenant: yh-demo; kbidCount: 128; result: synced'),('RunnableSyncSystemHealth','syncSystemHealth','Scan',None),('Mail','Send','SendMail','from: RAVEN 系統通知；recipients: soc-team@example.org；mailSubject: 系統健康檢查異常通知；內容：授權結束日期 2026/12/31，即將到期')]
    seq=[0,1,2,0,0,2,1,0,0,2,1,0,2,0,1,0,0,2,1,0]
    tb=''
    for i,k in enumerate(seq):
        a,b,c,inp_=kinds[k]
        x='<span class="op-x" data-x role="button" aria-label="展開輸入值"><i class="fa-solid fa-plus"></i></span>' if inp_ else '<span class="op-x"></span>'
        tb+=f'<tr><td>{x}{31898+i}</td><td>–</td><td>–</td><td>{a}</td><td>{b}</td><td>{c}</td><td>{ok}</td><td>2026/12/17 {8+i//4:02d}:{(i*7)%60:02d}</td></tr>'
        if inp_: tb+=f'<tr class="op-sub" hidden><td colspan="8"><b>輸入值：</b>{inp_}</td></tr>'
    h=''.join(th_sf(c,True) for c in ['id','使用者登入帳號','IP 位置','應用程式名稱','程式名稱','執行動作','執行狀態','執行時間'])
    t=f'<div class="table scroll-x"><table style="min-width:1300px"><thead><tr>{h}</tr></thead><tbody>{tb}</tbody></table></div>'
    flt=fdrawer('genFilter',[fld('id',inp('請輸入 id')),fld('應用程式名稱',inp('請輸入應用程式名稱')),fld('程式名稱',inp('請輸入程式名稱')),fld('輸入值',inp('請輸入輸入值')),fld('執行動作',nsel(['Create','Scan','SendMail'],ph='請選擇執行動作')),fld('執行狀態',nsel(['Success','Fail'],ph='請選擇執行狀態')),fld('IP 位置',inp('請輸入 IP 位置')),fld('雜湊值',inp('請輸入雜湊值')),fld('使用者登入帳號',inp('請輸入使用者登入帳號')),fld('執行時間',drange('2026-12-03T16:02','2026-12-09T16:02'))])
    js='''<script>document.addEventListener('click',function(e){var x=e.target.closest('[data-x]');if(!x)return;var s=x.closest('tr').nextElementSibling,open=s.hidden;s.hidden=!open;x.innerHTML='<i class="fa-solid fa-'+(open?'minus':'plus')+'"></i>'})</script>'''
    return lab_page('oplog','操作紀錄',['系統管理','操作紀錄'],sheet(ftool(count_chip(1142,100,('10 筆','20 筆','100 筆')))+t+pager(1142,100)),after=flt,js=js)
def p_health():
    ok='<span class="tag tag-success">正常</span>'
    def sec(t,rows): return f'<div class="lab-sec"><div class="chart-head"><h3 class="section-title" style="margin:0">{t}</h3></div>'+lt(['編號','項目','狀態','說明'],[[i+1,a,(ok if s else '–'),d] for i,(a,s,d) in enumerate(rows)],act=False,sf=False,minw=800)+'</div>'
    body=(sec('Cortex API',[('連線狀態',1,'–'),('授權配額狀態',1,'已使用：2805／授權配額：5396，每日重置'),('API 金鑰到期日',1,'無到期日'),('Tenant 授權到期日',1,'無到期日'),('呼叫狀態',1,'–')])
      +sec('系統資訊',[('硬碟空間',1,'總容量 95.9 GB，已使用 76.1 GB，使用率 79.4%'),('SSL 憑證到期日',1,'SSL 憑證到期日：2027/04/18')])
      +sec('授權資訊',[('系統版本',0,VERSION),('授權起始日期',0,'2026/01/02 00:00:00'),('授權結束日期',0,'2026/12/31 23:59:59'),('授權裝置數量',0,'20'),('已安裝數量',1,'13')])
      +'<div class="health-foot"><span class="dash-note" id="hTime">上次檢查時間：2026/12/17 08:00:12</span><button class="btn btn-primary" id="hRe"><i class="fa-solid fa-rotate"></i> 重新檢查</button></div>')
    js='''<script>document.getElementById('hRe').addEventListener('click',function(){var b=this;b.disabled=true;toast('檢查中…','info');setTimeout(function(){var d=new Date(),p=function(n){return(n<10?'0':'')+n};document.getElementById('hTime').textContent='上次檢查時間：'+d.getFullYear()+'/'+p(d.getMonth()+1)+'/'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());b.disabled=false;toast('檢查完成，各項目正常')},1200)})</script>'''
    return lab_page('health','系統健康狀態檢查',['系統管理','系統健康狀態檢查'],sheet(body),js=js)
def p_about():
    return lab_page('about','關於本系統',['系統管理','關於本系統'],sheet('<div class="page-head"><div class="page-head-row"><h1>關於本系統</h1></div></div>'+ddl([('授權起始日期','2026/01/02 00:00:00'),('授權結束日期','2026/12/31 23:59:59'),('授權裝置數量','20'),('已安裝數量','13')])))
def p_resetpw():
    pw=lambda p:inp(p,t='password',extra=' required autocomplete="new-password"')
    body=ll([ff('原密碼',pw('請輸入原密碼'),True),ff('新密碼',pw('請輸入新密碼'),True),ff('再次輸入新密碼',pw('請再次輸入新密碼'),True)],sfoot('',pbtn('修改密碼','示範版不會真的修改密碼')),head=('重設密碼',True))
    return lab_page('resetpw','重設密碼',['系統管理','重設密碼'],sheet(body))


def p_profile():
    i=lambda v,ph:f'<input class="input" value="{v}" placeholder="{ph}">'
    sel=lambda o,c:'<select class="input-native" style="width:100%">'+''.join(f'<option{" selected" if x==c else ""}>{x}</option>' for x in o)+'</select>'
    lk=lambda t:f'<span class="lk">{t}</span>'
    form=(ffw('顯示名稱',i('示範使用者','請輸入顯示名稱'),True,'')+ffw('電子郵件信箱',i('demo01@example.org','請輸入電子郵件信箱'),True,'')
      +ffw('時區',sel(['UTC+08:00','UTC+09:00','UTC+00:00'],'UTC+08:00'),cls='')+ffw('列表預設顯示數',sel(['5','10','20','100'],'10').replace('<select','<select id="ppSel"'),cls='')+ffw('風險視角',sel(['待處置弱點','全部弱點'],'待處置弱點'),cls='')
      +'<div class="prof-act"><button class="btn btn-primary" data-save>儲存</button></div>')
    def sec(title,state,steps):
        return (f'<div class="prof-sec"><div class="prof-head"><h2 class="section-title">{title}</h2><span class="tag tag-danger">{state}</span></div><ol class="prof-steps">'+''.join(f'<li>{x}</li>' for x in steps)+'</ol><div class="prof-act"><button class="btn btn-secondary" data-demo="啟用">啟用</button></div></div>')
    tfa=sec('雙因子認證目前狀態','不啟用雙因子認證',[f'按下 {lk("啟用")} 按鈕',f'將畫面 {lk("金鑰")} 或 {lk("QRCode")} 輸入於雙因子驗證掃碼器以取得 {lk("驗證碼")}。',f'於畫面 {lk("請輸入驗證碼")} 欄位，輸入從掃碼器取得的 {lk("驗證碼")}，並按下 {lk("送出")} 按鈕。','驗證成功後，雙因子認證開啟。',f'請務必安全保存 {lk("一次性救援碼")}，以便雙因子驗證裝置遺失時使用。'])
    ms=sec('微軟綁定','不啟用微軟綁定',[f'按下 {lk("啟用")} 按鈕','畫面會切換至登入微軟帳號頁面，請登入您的微軟帳號。','等待更新後會切換回本頁面。'])
    css='.prof-sec{border-top:1px solid var(--border-default);margin-top:var(--space-xl);padding-top:var(--space-xl)}.prof-head{display:flex;align-items:center;gap:var(--space-s);margin-bottom:var(--space-m)}.prof-head .section-title{margin:0}.prof-steps{margin:0 0 var(--space-m);padding-left:var(--space-xl);font:var(--weight-regular) var(--text-caption)}.prof-steps li{margin:0 0 var(--space-xs)}.prof-steps .lk{color:var(--text-link)}.prof-act{display:flex;justify-content:flex-end;margin-top:var(--space-m)}.prof-steps+.prof-act{margin-top:0}.prof-hint{font:var(--weight-regular) var(--text-caption);color:var(--text-color);margin-left:auto}'
    head='<div class="page-head"><div class="page-head-row"><h1>修改個人資料</h1><span class="prof-hint"><span class="req" style="color:var(--tag-red-text)">*</span>為必填選項</span></div></div>'
    js='<script>document.addEventListener("click",function(e){if(e.target.closest("[data-save]")){localStorage.setItem("rv_pp",document.getElementById("ppSel").value);toast("已儲存個人資料")}});var v=localStorage.getItem("rv_pp");if(v)document.getElementById("ppSel").value=v</script>'
    return page('profile','修改個人資料',sheet(head+'<form class="form-ll" onsubmit="return false">'+form+'</form>'+tfa+ms),css,extra_js=DEMO_JS+js,pg='profile',crumbs=['系統管理','修改個人資料'],tabs=False)


FREEZE={'device-list':[0,1,2],'alert-list':[0],'software-list':[0],'cve-list':[0],'ms-update-list':[0],'report':[0],'vans-report':[0],'vans-log':[0],'org':[0],'group':[0],'staff':[0],'incident-list':[0]}
def add_cls(attrs,c):
    m=re.search(r'class="([^"]*)"',attrs)
    if m:
        if c in m.group(1).split(): return attrs
        return attrs.replace(m.group(0),f'class="{m.group(1)} {c}"',1)
    return attrs+f' class="{c}"'
def freeze_main(html,left):
    """主表格：名稱欄（含它左邊的勾選欄）凍結在最左、操作欄凍結在最右"""
    i=html.find('<div class="table scroll-x"')
    if i<0: return html
    a=html.find('<table',i); b=html.find('</table>',a)
    t=html[a:b]
    def row(m):
        cells=[0]
        def cell(c):
            k=cells[0]; cells[0]+=1
            attrs=c.group(2)
            if k in left: attrs=add_cls(attrs,'sticky-l')
            if 'col-actions' in attrs: attrs=add_cls(attrs,'sticky-r')
            return f'<{c.group(1)}{attrs}>'
        return re.sub(r'<(th|td)([^>]*)>',cell,m.group(0))
    t=re.sub(r'<tr[^>]*>.*?</tr>',row,t,flags=re.S)
    return html[:a]+t+html[b:]

# ---------------- 產生 ----------------
def build():
    F={}
    F['assets/tokens.css']=es(kit['tokens.css'],'css'); F['assets/kit.css']=es(kit['examples/assets/kit.css'],'css')
    F['assets/raven-mark.svg']=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'raven-mark.svg')).read()
    F['assets/raven-logo.svg']=open('/tmp/raven_logo.svg').read() if os.path.exists('/tmp/raven_logo.svg') else open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'raven-logo.svg')).read()
    F['assets/kit.js']=es(kit['examples/assets/kit.js'],'js')
    sh=kit['examples/assets/shell.js']
    sh=rep(sh,[('王小明 Peter｜系統管理員','示範帳號｜系統管理員')],'shell')
    i=sh.index('var items = ['); j=sh.index('];',i)
    sh=sh[:i]+"var items = [\n      { n: '高風險漏洞', t: '2026/09/09 08:12', unread: true, b: 'yh-sv-0007 出現被實際利用中的漏洞，請優先處理。' },\n      { n: '裝置離線', t: '2026/09/08 19:05', b: 'yh-pc-0455 的防毒軟體離線超過 24 小時。' },\n      { n: '週報完成', t: '2026/09/08 09:00', b: '上週的告警彙整報表已產生。' }\n    "+sh[j:]
    F['assets/shell.js']=es(sh,'js')
    pages=[p_overview(),p_alerts(),p_devices(),p_av(),p_traffic(),p_risk(),p_userportal(),p_heis(),p_devlist(),p_devdetail(),p_avmgmt(),p_cpe(),p_alertlist(),p_swlist(),p_cvelist(),p_mslist(),p_linuxadv(),p_baseline(),p_swpolicy(),p_incident(),p_devoverview(),p_threatintel(),p_caselist(),p_alertdetail(),p_swdetail(),p_cvedetail(),p_msdetail(),p_linuxdetail(),p_swpedit(),p_swpdetail(),p_incedit(),p_incdetail(),p_incsend(),p_incsrc(),p_vans(),p_report(),p_vansreport(),p_vansset(),p_vansnotify(),p_vanslog(),p_org(),p_group(),p_staff(),p_oplog(),p_health(),p_about(),p_resetpw(),p_profile(),p_vansmail(),p_orgedit(),p_groupedit(),p_staffedit(),p_casedetail(),p_advctl(),p_advctldetail(),p_advctladd(),p_advsch(),p_advschform(False),p_advschform(True),p_aimodel(),p_aimodeledit()]
    names=['overview','alerts','devices','av','traffic','risk','userportal','heis','device-list','device-detail','av-mgmt','cpe-list','alert-list','software-list','cve-list','ms-update-list','linux-advisory-list','baseline','software-policy','incident-list','device-overview','threat-intel','case-list','alert-detail','software-detail','cve-detail','ms-update-detail','linux-advisory-detail','software-policy-edit','software-policy-detail','incident-edit','incident-detail','incident-send','incident-sources','vans','report','vans-report','vans-settings','vans-notify','vans-log','org','group','staff','op-log','system-health','about','reset-password','profile','vans-notify-mail','org-edit','group-edit','staff-edit','case-detail','adv-control','adv-control-detail','adv-control-add','adv-schedule','adv-schedule-add','adv-schedule-edit','ai-model','ai-model-edit']
    for n,p in zip(names,pages): F[f'raven/{n}.html']=re.sub(r'\n\s*\n+','\n',p)
    for n,l in FREEZE.items():
        if f'raven/{n}.html' in F: F[f'raven/{n}.html']=freeze_main(F[f'raven/{n}.html'],l)
    D='<span class="row-action detail" data-open="#rowDrawer">詳細資訊</span>'
    for n,h in [('software-list','software-detail.html'),('cve-list','cve-detail.html')]:
        k=f'raven/{n}.html'; F[k]=F[k].replace(D,f'<a class="row-action detail" href="{h}">詳細資訊</a>')
    for n,h,t in [('ms-update-list','ms-update-detail.html','KB5075838'),('linux-advisory-list','linux-advisory-detail.html','8064-1')]:
        k=f'raven/{n}.html'; F[k]=F[k].replace(f'<a class="row-action detail" href="#">{t}</a>',f'<a class="row-action detail" href="{h}">{t}</a>')
    k='raven/software-policy.html'; F[k]=F[k].replace(D,'<a class="row-action detail" href="software-policy-detail.html">詳細資訊</a>').replace('<span class="row-action action">編輯</span>','<a class="row-action action" href="software-policy-edit.html?mode=edit">編輯</a>').replace('<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增政策</button>','<a class="btn btn-sm btn-secondary" href="software-policy-edit.html"><i class="fa-solid fa-plus"></i> 新增政策</a>')
    k='raven/incident-list.html'; F[k]=F[k].replace(D,'<a class="row-action detail" href="incident-detail.html">詳細資訊</a>').replace('<span class="row-action action">編輯</span>','').replace('<button class="btn btn-sm btn-secondary"><i class="fa-solid fa-plus"></i> 新增通報</button>','')
    # 還沒做的分頁連到第一頁，之後補
    F['index.html']='<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="UTF-8"><meta name="robots" content="noindex, nofollow"><meta http-equiv="refresh" content="0;url=raven/overview.html"><title>RAVEN 示範</title></head><body></body></html>\n'
    DROP=['incident-edit','incident-send','incident-sources','av','traffic','userportal','heis','av-mgmt','cpe-list','linux-advisory-list','linux-advisory-detail','baseline','software-policy','software-policy-edit','software-policy-detail','device-overview','threat-intel','case-list','case-detail','adv-control','adv-control-detail','adv-control-add','adv-schedule','adv-schedule-add','adv-schedule-edit','ai-model','ai-model-edit']
    for n in DROP: F.pop(f'raven/{n}.html',None)
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for p,s in F.items():
        q=os.path.join(OUT,p); os.makedirs(os.path.dirname(q),exist_ok=True); open(q,'w',encoding='utf8').write(s)
    bad=[(p,m[0]) for p,s in F.items() for m in re.finditer(r'<!--|Peter|王小明|10\.1\.|10\.2\.|60\.234|台北|新北|Figma|Aimi|主管',s)]
    print('輸出',OUT,len(F),'檔；殘留',bad)
build()
