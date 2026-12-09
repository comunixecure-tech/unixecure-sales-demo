"""業務版 Demo 產生器：從 unixecure-ui-kit 的 HEAD 取樣式與元件，頁面內容與虛構資料都在這支檔案裡。
用法：ESBUILD=<esbuild 路徑> python3 tools/build_sales.py [輸出資料夾]
虛構情境：星河市政府（示範用，非真實機關），IP 一律 192.0.2.x"""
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
TABS=[('overview','總覽'),('alerts','警示儀表板'),('devices','裝置儀表板'),('av','防毒軟體儀表板'),('traffic','流量告警儀表板'),('risk','風險儀表板'),('userportal','UserPortal'),('heis','HEIS')]
BUILT=set()
def tabbar(active):
    return '<div class="page-tabs">'+''.join(f'<a class="page-tab{" active" if k==active else ""}" href="{k}.html">{n}</a>' for k,n in TABS)+'</div>'
def chip(label,vals,cur):
    return f'<span class="chip setting" data-field="{label}">{label}：{cur} <i class="fa-solid fa-sort"></i><div class="chip-menu">'+''.join(f'<div{" class=current" if v==cur else ""}>{v}</div>' for v in vals)+'</div></span>'
def filters(kind='full',cbs=(('僅顯示上架裝置',1),('包含子單位',0))):
    unit=chip('單位',['全部']+UNITS,'全部'); date=chip('日期範圍',['7 天','30 天','90 天','本年度'],'30 天')
    sc='<div class="view-toggle deselectable" style="display:none"></div>'
    cb=''.join(f'<label class="checkbox-row"><input type="checkbox"{" checked" if c else ""}> {l}</label>' for l,c in cbs)
    tg='<div class="view-toggle"><button class="btn btn-sm btn-primary">CVSS</button><button class="btn btn-sm btn-secondary">EPSS</button></div>' if kind=='score' else ''
    return f'<div class="dash-filters filter-chips">{tg}{date}{unit}{cb}<span class="spacer"></span><button class="btn btn-secondary btn-icon btn-sm" title="進階篩選" aria-label="進階篩選"><i class="fa-solid fa-filter"></i></button></div>'
PAGE_CSS='''
.page-tabs{margin:calc(-1*var(--space-m)) calc(-1*var(--space-m)) var(--space-m);padding:0 var(--space-m);background:var(--bg-default);box-shadow:var(--shadow-nav)}
.page-tabs .page-tab{margin-bottom:0;padding:var(--space-s) 2px}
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
.kpi-row.is-wrap{flex-wrap:wrap}
.dash-note{font:var(--weight-regular) var(--text-caption2);color:var(--text-disable)}
.menu-item:not(a){opacity:.45;cursor:not-allowed}
'''
MENU='''[
{icon:'fa-chart-line',label:'資產狀態總覽',page:'dashboard',href:'overview.html'},
{icon:'fa-box-archive',label:'資訊資產管理',chevron:'down'},
{icon:'fa-bell',label:'資安通報'},{icon:'fa-list',label:'案件清單'},{icon:'fa-desktop',label:'設備總覽'},
{icon:'fa-file-lines',label:'統計報表',chevron:'down'},{icon:'fa-sliders',label:'進階控制',chevron:'down'},
{icon:'fa-shield-halved',label:'Cortex XDR',chevron:'down'},{icon:'fa-bug',label:'威脅情報'},
{icon:'fa-gear',label:'系統管理',chevron:'down'},{icon:'fa-diagram-project',label:'關聯性分析'},
{icon:'fa-cloud',label:'雲端日誌'},{icon:'fa-chart-pie',label:'安全基準'}]'''
def page(key,title,body,extra_css='',extra_js=''):
    BUILT.add(key)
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
<style>{PAGE_CSS}{extra_css}</style>
</head>
<body data-page="dashboard">
<main class="content" hidden>
{tabbar(key)}
{body}
</main>
<script>window.uiShell={{menu:{MENU},pages:{{dashboard:{{crumbs:['資產狀態總覽']}}}},footer:{{left:'RAVEN 示範版 {VERSION}　智慧資安科技股份有限公司 © 2026',showTime:true}}}};</script>
<script src="../assets/shell.js"></script>
<script src="../assets/kit.js"></script>
<script>document.querySelectorAll('.menu-item:not(a)').forEach(function(b){{b.title='示範版未開放'}})</script>
{extra_js}
</body>
</html>
'''

# ---------------- 虛構資料（星河市政府）----------------
import random
random.seed(7)
HOSTS=[('xh-pc-0231','資訊處','192.0.2.31','Windows 11',14,'高'),('xh-sv-0102','警務處','192.0.2.102','Windows Server 2016',6,'低'),('xh-pc-0788','民政處','192.0.2.88','Windows 10',2,'中'),('xh-sv-0007','衛生處','192.0.2.7','Linux',32,'嚴重'),('xh-pc-0455','教育處','192.0.2.55','Windows 11',23,'高'),('xh-pc-0912','財政處','192.0.2.112','Windows Server 2019',34,'高')]
ACCTS=[('資訊處','user0023@example.org',14,'高'),('民政處','svc-backup@example.org',6,'低'),('警務處','user0235@example.org',2,'中'),('衛生處','user0453@example.org',32,'嚴重'),('教育處','admin-edu@example.org',23,'高'),('財政處','user0912@example.org',34,'高')]
def dev_table(pre_cols=True):
    return table(['項','單位名稱','裝置名稱','IP','作業系統','警示數','風險等級'],[[i+1,u,n,ip,os,a,tag(s)] for i,(n,u,ip,os,a,s) in enumerate(HOSTS)],['48px','96px',None,'120px','150px','80px','96px'])
def acct_table():
    return table(['項','單位名稱','信箱名稱／編號','警示數','風險等級'],[[i+1,u,m,a,tag(s)] for i,(u,m,a,s) in enumerate(ACCTS)],['48px','96px',None,'80px','96px'])
DAYS=['11/01','11/02','11/03','11/04','11/05','11/06','11/07','11/08','11/09','11/10']
ALERT_DAY=[[1,1,0,0,0],[0,1,2,0,0],[0,0,1,0,0],[0,0,1,1,0],[0,0,0,0,2],[0,0,0,0,0],[0,3,0,0,0],[0,0,0,0,0],[0,0,2,0,0],[0,0,1,1,0]]
SEVCOL=[SEVC[k] for k,_ in SEV]
CH=[f'var(--chart-{i})' for i in range(1,16)]
def tabs_table(gid,titles,tables): return head_toggle(titles,gid),panels(gid,tables)
def dash(*rows): return '<div class="dash-grid">'+''.join(rows)+'</div>'
def ctog(span,gid,titles,tl,bodies): return card(span,'',tl,panels(gid,bodies),toggle=head_toggle(titles,gid))
def tcard(gid,titles,bodies,tl): return card(6 if False else 3,'',tl,panels(gid,bodies),toggle=head_toggle(titles,gid),cls='card')
UT=lambda: [(n,CH[i]) for i,n in enumerate(UNITS)]

def p_overview():
    k=kpis(kpi('今日警示',('37','高風險','is-danger','總數 3,454')),
           kpi('高風險／高曝險裝置數',('18','高風險','is-danger',None),('96','高曝險','is-warning','總數 3,454')),
           kpi('帳號總數',('18','高風險','is-danger','總數 2,310')),
           kpi('電子郵件總數',('3','高風險','is-danger','總數 2,980')),
           kpi('高風險軟體',('1,094','','is-warning','總數 33,454')),
           kpi('KEV 指數',('4,234','','','EPSS ≥ 88%')))
    heat=card(3,'MITRE ATT&CK 攻擊技術類型',tools('exp','more'),mitre())
    rad=card(3,'UberAgent ESA 指標',tools('exp','more'),radar(['Antivirus','Certificate','Firewall','LocalUsers','Network','PowerShell','Service','WindowsConfig','File','Image','Network','Process','Registry'],[.9,.3,.8,.7,.75,.6,.3,.35,.5,.5,.4,.3,.4]))
    dist=card(2,'警示數量分佈',tools('table','exp','more'),stacked(DAYS,ALERT_DAY,SEVCOL,5)+SEVLEG)
    osd=card(2,'作業系統及版本分佈',tools('table','pie','exp','more'),stacked(UNITS,[[24,3],[20,6],[20,0],[4,8],[40,0],[2,0],[14,10],[6,1]],[CH[0],CH[2]],42)+legend([('Windows 11',CH[0]),('Windows 10',CH[2])]))
    trend=card(2,'警示趨勢',tools('table','exp','more'),area([[1,2,3,2,4,1,2,3],[0,1,0,2,3,4,1,0],[1,1,2,3,1,2,2,1]],[SEVC['資訊'],SEVC['高'],SEVC['中']])+SEVLEG)
    t1=ctog(3,'ovd',['高風險裝置','高曝險裝置'],tools('pie','exp'),[dev_table(),dev_table()]).replace('chart-card','card',1)
    t2=ctog(3,'ova',['高風險帳號','高風險電子郵件'],tools('pie','exp'),[acct_table(),acct_table()]).replace('chart-card','card',1)
    return page('overview','資產狀態總覽',filters('score')+k+dash(heat,rad,dist,osd,trend,t1,t2),'')

def p_alerts():
    f=filters('plain',(('僅顯示上架裝置',0),('含子單位',1)))
    k=kpis(kpi('今日警示',('0','無風險','',None)),kpi('總警示數',('35','高風險','is-danger','總數 3,454')))
    left_top=card(3,'',tools('table','pie','exp','more'),panels('at',[
        stacked(['探索','憑證存取','威脅管理','外流','資訊控管','初始存取'],[[3.3],[3.3],[2.5],[5.9],[3.3],[4.2]],[CH[0]],7).replace('is-stacked','is-stacked is-mono'),
        stacked(['AAD','MDO','MDE','MDI'],[[8],[5],[6],[3]],[CH[1]],9)]),toggle=head_toggle(['警示類型分佈','警示來源類型分布'],'at'))
    ev=[('Unfamiliar sign-in properties','214','高','初始存取','AAD Identity Protection','帳戶 1'),('External user file activity','232','低','初始存取','MDO','信箱 1'),('Unfamiliar sign-in properties','352','中','資訊控管','AAD Identity Protection','帳戶 1'),('External user file activity','923','嚴重','初始存取','AAD Identity Protection','信箱 1')]
    tt=table(['警示名稱','事件編號','嚴重性','類別','偵測來源','受影響'],[[a,b,tag(c),d,e,f_] for a,b,c,d,e,f_ in ev],[None,'96px','96px','110px','190px','96px'])
    left_bot=card(3,'',tools('pie','exp'),panels('al',[tt,dev_table(),acct_table(),acct_table()]),toggle=head_toggle(['警示資料','高風險裝置','高風險帳號','高風險電子郵件'],'al'),cls='card')
    r1=card(3,'警示數量分佈',tools('table','exp','more'),stacked(DAYS,ALERT_DAY,SEVCOL,5,200)+SEVLEG)
    r2=card(3,'警示數量趨勢',tools('table','exp','more'),area([[1,2,3,2,4,1,2,3],[0,1,0,2,3,4,1,0],[1,1,2,3,1,2,2,1]],[SEVC['資訊'],SEVC['高'],SEVC['中']],h=200)+SEVLEG)
    return page('alerts','警示儀表板',f+k+dash(left_top,r1,left_bot,r2),'')

def p_devices():
    f=filters('plain',(('僅顯示上架裝置',0),('含子單位',1)))
    k=kpis(kpi('裝置總數',('3,454','','',None)),kpi('高風險／高曝險裝置數',('18','高風險','is-danger',None),('96','高曝險','is-warning',None)),kpi('高風險軟體數',('1,094','','is-warning','總數 3,454')),kpi('Agent 狀態',('86','異常','is-danger',None)))
    upd=[[3600,200],[3000,400],[2800,0],[600,1200],[4800,0],[4500,0],[4000,900],[800,300]]
    big=lambda a,b,r: f'<div class="kpi-line" style="margin-bottom:var(--space-xs)"><span class="kpi-num">{a}</span><span class="kpi-unit">已更新</span><span class="kpi-num is-danger" style="margin-left:var(--space-m)">{b}</span><span class="kpi-unit">未更新</span><span class="kpi-sub" style="margin-left:auto">更新率 {r}</span></div>'
    c1=card(3,'',tools('table','col','exp','more'),panels('dv',[pie([(n,v,CH[i]) for i,(n,v) in enumerate(zip(UNITS,[52,10,8,6,6,5,5,8]))]),stacked(UNITS,[[75,25]]*8,[CH[0],CH[2]],100),pie([('Office 2019',60,CH[0]),('Office 2016',40,CH[2])])]),toggle=head_toggle(['高風險裝置數量分佈','作業系統更新率分佈','高風險軟體分佈'],'dv'))
    c2=card(3,'',tools('table','pie','exp','more'),panels('du',[big('2,454','1,000','71%')+stacked(UNITS,upd,[CH[0],CH[2]],5200,150)+legend([('更新',CH[0]),('未更新',CH[2])]),stacked(UNITS,[[24,3],[20,6],[20,0],[4,8],[40,0],[2,0],[14,10],[6,1]],[CH[0],CH[2]],42,150)]),toggle=head_toggle(['作業系統更新分佈','作業系統及版本分佈'],'du'))
    c3=card(3,'作業系統更新趨勢',tools('table','exp','more'),area([[0,80,80,72,95,95,95,95],[100,100,100,100,100,100,100,100]],[CH[0],CH[2]],h=200)+legend([('更新',CH[0]),('未更新',CH[2])]))
    c4=ctog(3,'dt',['高風險裝置','軟體安全性建議','高風險軟體'],tools('pie','exp'),[dev_table(),dev_table(),dev_table()]).replace('chart-card','card',1)
    return page('devices','裝置儀表板',f+k+dash(c1,c2,c3,c4),'')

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

def p_risk():
    f=filters('score',(('',0),)).replace('<label class="checkbox-row"><input type="checkbox"> </label>','')
    donut=card(2,'風險總覽',tools('exp'),pie([('嚴重',8800,SEVC['嚴重']),('高',21000,SEVC['高']),('中',9400,SEVC['中']),('低',5254,SEVC['低'])]))
    k=kpis(kpi('高風險裝置',('18','','is-warning','總數 3,454')),kpi('高風險軟體',('1,094','','is-warning','總數 3,454')),kpi('KEV 指數',('4,234','','','總數 3,454')),kpi('EPSS ≥ 88%',('1,494','','is-danger','總數 3,454')),cls='is-wrap')
    top=[('CVE-2023-45678','嚴重 20',None,10.0,'100%','+0%'),('CVE-2023-45679','嚴重 19','KEV',9.99,'99.9%','+99.1%'),('CVE-2023-45680','高 17.8','KEV',9.98,'88.8%','−2%'),('CVE-2023-45681','高 17','KEV',8.0,'28%','−2%'),('CVE-2023-45682','中 15','KEV',5,'55.2%','+3.2%'),('CVE-2023-45683','中 13',None,4.9,'12.2%','+10.5%'),('CVE-2023-45684','中 10','KEV',4.3,'1%','+0%'),('CVE-2023-45685','中 8','KEV',4,'55.9%','−34.5%'),('CVE-2023-45686','低 3',None,3.9,'12.1%','+3.2%'),('CVE-2023-45687','低 2','KEV',0.1,'0%','−9.5%')]
    def cve(i,t):
        c,sv,kev,cv,ep,d=t; lv=sv.split()[0]; col=dict(SEV)[lv]
        return f'<div class="cve-card"><div class="cve-top"><b>{i+1}</b><a href="#" class="row-action detail">{c}</a></div><div class="cve-row"><span class="dash-note">風險等級</span><span class="tag tag-{col}">{sv}</span>'+('<span class="tag tag-info">KEV</span>' if kev else '')+f'</div><div class="cve-row"><span class="dash-note">影響裝置</span>23,493</div><div class="cve-row"><span class="tag tag-gray">CVSS {cv}</span><span class="tag tag-gray">EPSS {ep}</span><span class="dash-note">{d}</span></div></div>'
    cves='<div class="cve-grid">'+''.join(cve(i,t) for i,t in enumerate(top))+'</div>'
    sec1=card(6,'',tools(),cves,toggle=head_toggle(['Top 10 弱點','Top 10 弱點 EPSS 變動率'],'r1'),cls='card')
    drows=[[i+1,n,u,os,tag(s),f'{cv}',ep,kev,'高' if i<3 else '中' if i<5 else '普'] for i,((n,u,ip,os,a,s),cv,ep,kev) in enumerate(zip(HOSTS*2,[10.0,9.99,9.98,8.0,5,4.9,4.3,4,3.9,0.1],['100%','99.9%','88.8%','28%','55.5%','12.2%','1%','55.9%','12.1%','0'],['否','是','否','是','是','否','是','是','否','是']))]
    dt=lambda: table(['排名','裝置名稱','單位名稱','作業系統','風險等級／分數','CVSS','EPSS','KEV','裝置關鍵性'],drows[:10],['64px',None,'110px','160px','130px','80px','90px','70px','110px'])
    sec2=card(6,'',tools('exp'),panels('r2',[dt(),dt()]),toggle=head_toggle(['Top 10 裝置風險','Top 10 裝置 EPSS 變動率'],'r2'),cls='card')
    SW=[('Threat Analyzer Pro','CyberDyne Systems'),('Malware Interceptor X','StellarGuard Technologies'),('Ransomware Shield','NetSphere Solutions'),('Data Breach Monitor','NovaTech Industries'),('Network Intrusion Guard','Apex Cybernetics'),('Vulnerability Scanner','Zenith Security Group'),('Endpoint Sentinel','Veridian Dynamics'),('Firewall Defender','Ironclad Defense Corp'),('Security Event Logger','Guardian AI'),('Compliance Auditor','Sentinel Prime')]
    srows=[[i+1,n,v,'Windows 10',tag(['高','高','高','中','中','中','低','低','低','低'][i]),f'{cv}',ep,kev] for i,((n,v),cv,ep,kev) in enumerate(zip(SW,[9.9,9.1,9,8.1,5,4.9,4.3,4.3,3.9,0.1],['100%','99.9%','88.8%','28%','55.5%','12.2%','1%','55.9%','12.1%','0'],['是','否','是','是','是','否','否','否','否','否']))]
    st=lambda: table(['排名','軟體名稱','廠商','版本','風險等級／分數','CVSS','EPSS','KEV'],srows,['64px',None,'200px','140px','130px','80px','90px','70px'])
    sec3=card(6,'',tools('exp'),panels('r3',[st(),st()]),toggle=head_toggle(['Top 10 軟體風險','Top 10 軟體 EPSS 變動率'],'r3'),cls='card')
    css='.cve-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:var(--space-xs)}.cve-card{background:var(--bg-hover);border-radius:var(--radius-card);padding:var(--space-xs) var(--space-s);display:flex;flex-direction:column;gap:var(--space-xxs)}.cve-top{display:flex;align-items:center;gap:var(--space-xs)}.cve-top b{font:var(--weight-semibold) var(--text-button)}.cve-row{display:flex;align-items:center;gap:var(--space-xs);font:var(--weight-regular) var(--text-caption)}.risk-top{display:grid;grid-template-columns:2fr 4fr;gap:var(--space-xs)}.risk-top .kpi-row{flex-wrap:wrap}.risk-top .kpi-row>.kpi{flex:1 1 40%}'
    top2=f'<div class="risk-top">{donut.replace("span-2","")}{k}</div>'
    return page('risk','風險儀表板',f+top2+dash(sec1,sec2,sec3),css)

# ---------------- 產生 ----------------
def build():
    F={}
    F['assets/tokens.css']=es(kit['tokens.css'],'css'); F['assets/kit.css']=es(kit['examples/assets/kit.css'],'css')
    F['assets/kit.js']=es(kit['examples/assets/kit.js'],'js')
    sh=kit['examples/assets/shell.js']
    sh=rep(sh,[('王小明 Peter｜系統管理員','示範帳號｜系統管理員')],'shell')
    i=sh.index('var items = ['); j=sh.index('];',i)
    sh=sh[:i]+"var items = [\n      { n: '高風險漏洞', t: '2026/09/09 08:12', unread: true, b: 'xh-sv-0007 出現被實際利用中的漏洞，請優先處理。' },\n      { n: '裝置離線', t: '2026/09/08 19:05', b: 'xh-pc-0455 的防毒軟體離線超過 24 小時。' },\n      { n: '週報完成', t: '2026/09/08 09:00', b: '上週的告警彙整報表已產生。' }\n    "+sh[j:]
    F['assets/shell.js']=es(sh,'js')
    pages=[p_overview(),p_alerts(),p_devices(),p_av(),p_risk()]
    names=['overview','alerts','devices','av','risk']
    for n,p in zip(names,pages): F[f'raven/{n}.html']=re.sub(r'\n\s*\n+','\n',p)
    # 還沒做的分頁連到第一頁，之後補
    F['index.html']='<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="UTF-8"><meta name="robots" content="noindex, nofollow"><meta http-equiv="refresh" content="0;url=raven/overview.html"><title>RAVEN 示範</title></head><body></body></html>\n'
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for p,s in F.items():
        q=os.path.join(OUT,p); os.makedirs(os.path.dirname(q),exist_ok=True); open(q,'w',encoding='utf8').write(s)
    bad=[(p,m[0]) for p,s in F.items() for m in re.finditer(r'<!--|Peter|王小明|10\.1\.|10\.2\.|60\.234|台北|新北|Figma|Aimi|主管',s)]
    print('輸出',OUT,len(F),'檔；殘留',bad)
build()
