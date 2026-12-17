(function(){
var D=__DATA__;var bar=document.querySelector('.dash-filters');if(!bar)return;
var SEVC=['var(--critical-500)','var(--danger-500)','var(--warning-500)','var(--success-500)','var(--info-500)'];
var CH=function(i){return 'var(--chart-'+i+')'};
function chipVal(f){var c=bar.querySelector('.chip.setting[data-field="'+f+'"]');if(!c)return null;var t=c.firstChild.nodeValue;return t.slice(t.indexOf('：')+1).trim()}
function metric(){var b=bar.querySelector('.view-toggle .btn-primary');return b?b.textContent.trim():'CVSS'}
function days(){var v=chipVal('資料日期範圍')||'30 天';return {'7 天':7,'30 天':30,'90 天':90,'本年度':90,'1 個月':30,'3 個月':90,'6 個月':90,'1 年':90}[v]||30}
function unit(){var v=chipVal('單位');return v&&v!='全部'?D.units.indexOf(v):-1}
function fmt(n){return Math.round(n).toLocaleString('en-US')}
function stk(labels,data,colors,ymax,h){var cols='';labels.forEach(function(l,i){var v=data[i],t=v.reduce(function(a,b){return a+b},0),segs='';v.forEach(function(x,j){if(x)segs+='<i style="flex:'+x+';background:'+colors[j%colors.length]+'"></i>'});cols+='<div class="col"><div class="stk" style="height:'+(ymax?t/ymax*100:0).toFixed(1)+'%">'+segs+'</div><span class="lbl">'+l+'</span></div>'});return cols}
function areaS(series,colors,w,h){var n=series[0].length,mx=Math.max.apply(null,[].concat.apply([],series).concat([1]))*1.15,o='';for(var i=1;i<4;i++)o+='<line class="grid" x1="0" y1="'+Math.round(h*i/4)+'" x2="'+w+'" y2="'+Math.round(h*i/4)+'"></line>';series.forEach(function(s,k){var pts=s.map(function(v,i){return Math.round(w*i/(n-1))+','+Math.round(h-v/mx*h)}).join(' ');o+='<polygon points="0,'+h+' '+pts+' '+w+','+h+'" fill="'+colors[k]+'" opacity=".25"></polygon><polyline points="'+pts+'" fill="none" stroke="'+colors[k]+'" stroke-width="2"></polyline>'});return o}
function pieS(el,parts,size){var tot=parts.reduce(function(a,p){return a+p[1]},0)||1,acc=0,st=[];parts.forEach(function(p){st.push(p[2]+' '+(acc/tot*100).toFixed(1)+'% '+((acc+p[1])/tot*100).toFixed(1)+'%');acc+=p[1]});var d=el.querySelector('.chart-donut,.pie');if(d)d.style.background='conic-gradient('+st.join(', ')+')';var lg=el.querySelector('.chart-legend');if(lg)lg.innerHTML=parts.map(function(p){return '<span class="lg"><span class="dot" style="background:'+p[2]+'"></span>'+p[0]+'<span class="val">'+fmt(p[1])+'</span></span>'}).join('')}
function lab(dAgo){var t=new Date(2026,11,15);t.setDate(t.getDate()-dAgo);return ('0'+(t.getMonth()+1)).slice(-2)+'/'+('0'+t.getDate()).slice(-2)}
function alerts(){var d=days(),u=unit();return D.alerts.filter(function(a){return a[0]<d&&(u<0||a[1]==u)})}
function buckets(al,n){var d=days(),sz=Math.max(1,Math.ceil(d/n)),b=[];for(var i=0;i<n;i++)b.push([]);al.forEach(function(a){var k=n-1-Math.min(n-1,Math.floor(a[0]/sz));b[k].push(a)});return {b:b,sz:sz}}
function render(){
var al=alerts(),d=days(),n=d<=7?7:10;var bk=buckets(al,n);
var sevCnt=function(arr){var r=[0,0,0,0,0];arr.forEach(function(a){r[a[2]]++});return r};
var ymax=Math.max(1,Math.max.apply(null,bk.b.map(function(x){return x.length})));
[].forEach.call(document.querySelectorAll('[data-ch="alertday"]'),function(e){e.innerHTML=stk(bk.b.map(function(x,i){return lab((n-1-i)*bk.sz)}),bk.b.map(sevCnt),SEVC,ymax)});
[].forEach.call(document.querySelectorAll('[data-ch="alerttrend"]'),function(e){var m=Math.min(n,8),b2=buckets(al,m).b,h=e.viewBox.baseVal.height||200;e.innerHTML=areaS([b2.map(function(x){return sevCnt(x)[4]+sevCnt(x)[3]}),b2.map(function(x){return sevCnt(x)[1]+sevCnt(x)[0]}),b2.map(function(x){return sevCnt(x)[2]})],[SEVC[4],SEVC[1],SEVC[2]],600,h)});
var cnt=function(idx,k){var r=[];for(var i=0;i<k;i++)r.push(0);al.forEach(function(a){r[a[idx]]++});return r};
var sc=cnt(4,4),sm=Math.max.apply(null,sc.concat([1]));
[].forEach.call(document.querySelectorAll('[data-ch="alertsrc"]'),function(e){e.innerHTML=stk(D.srcs,sc.map(function(v){return [v]}),[CH(2)],sm)});
var tc=cnt(3,6),tm=Math.max.apply(null,tc.concat([1]));
[].forEach.call(document.querySelectorAll('[data-ch="alerttype"]'),function(e){e.innerHTML=stk(D.cats,tc.map(function(v){return [v]}),[CH(1)],tm)});
// 裝置
var u=unit(),dv=D.devs.filter(function(x){return u<0||x[0]==u});
var oc=D.oss.map(function(){return 0});dv.forEach(function(x){oc[x[1]]++});
[].forEach.call(document.querySelectorAll('[data-ch="osdist"]'),function(e){pieS(e,D.oss.map(function(o,i){return [o,oc[i],CH(i+1)]}),160)});
var em=metric()=='EPSS'?[.5,.7,1.1,1.4]:[1,1,1,1];
var vs=[0,0,0,0];dv.forEach(function(x){for(var i=0;i<4;i++)vs[i]+=x[3+i]*em[i]});
[].forEach.call(document.querySelectorAll('[data-ch="vulsev"]'),function(e){pieS(e,[['嚴重',vs[0],SEVC[0]],['高',vs[1],SEVC[1]],['中',vs[2],SEVC[2]],['低',vs[3],SEVC[3]]],132);var c=e.querySelector('.chart-donut');if(c){var t=e.querySelector('.donut-total,.chart-total');}});
[].forEach.call(document.querySelectorAll('[data-ch="devrisk"]'),function(e){var r=[0,0,0,0];dv.forEach(function(x){r[x[2]]++});e.innerHTML=stk(['低','中','高','嚴重'],[[r[3]],[r[2]],[r[1]],[r[0]]],[CH(1)],Math.max.apply(null,r.concat([1])))});
[].forEach.call(document.querySelectorAll('[data-ch="devos"]'),function(e){e.innerHTML=stk(['銀河市政府'],[oc],D.oss.map(function(o,i){return CH(i+1)}),Math.max(1,dv.length))});
// KPI：警示數
var tod=al.filter(function(a){return a[0]<1}).length;
[].forEach.call(document.querySelectorAll('.kpi'),function(k){var l=k.querySelector('.kpi-label');if(!l)return;var t=l.textContent.trim(),nn=k.querySelector('.kpi-num');if(!nn)return;
var sub=k.querySelector('.kpi-sub'),high=dv.filter(function(x){return x[8]>=7}).length,off=dv.filter(function(x){return x[7]}).length;
if(t=='總警示數'){nn.textContent=fmt(al.length);if(sub)sub.textContent='總數 '+D.alerts.length}
else if(t=='今日警示'){nn.textContent=fmt(tod);if(sub)sub.textContent='總數 '+D.alerts.length}
else if(t=='裝置總數'){var un=k.querySelector('.kpi-unit');if(un&&un.textContent.trim()=='高曝險'){nn.textContent=fmt(high);if(sub)sub.textContent='總數 '+dv.length}else nn.textContent=fmt(dv.length)}
else if(t=='高曝險裝置數'||t=='高曝險裝置'){nn.textContent=fmt(high);if(sub)sub.textContent='總數 '+dv.length}
else if(t=='Agent 狀態'){nn.textContent=fmt(off);if(sub)sub.textContent='總數 '+dv.length}});
// 風險儀表板：依指標重新排序 Top 10
if(document.querySelector('.cve-grid')){var m=metric();
var g=document.querySelector('.cve-grid'),cs=[].slice.call(g.children);
var val=function(el,key){var t=el.textContent,r=new RegExp(key+'\\s*([\\d.]+)').exec(t);return r?parseFloat(r[1]):0};
cs.sort(function(a,b){return val(b,m)-val(a,m)});cs.forEach(function(c,i){g.appendChild(c);var bb=c.querySelector('.cve-top b');if(bb)bb.textContent=i+1});
[].forEach.call(document.querySelectorAll('.risk-top ~ * .table table, .card .table table'),function(t){var hs=[].map.call(t.querySelectorAll('thead th'),function(h){return h.textContent.trim()}),ci=hs.indexOf(m);if(ci<0||hs[0]!='排名')return;var tb=t.querySelector('tbody'),rs=[].slice.call(tb.rows);var pv=function(r){return parseFloat(r.cells[ci].textContent)||0};rs.sort(function(a,b){return pv(b)-pv(a)});rs.forEach(function(r,i){tb.appendChild(r);r.cells[0].textContent=i+1});[].forEach.call(t.querySelectorAll('th'),function(h,i){h.style.fontWeight=i==ci?'700':''})})}
}
var go=function(){setTimeout(render,40)};
document.addEventListener('click',function(e){var b=e.target.closest('.dash-filters .view-toggle .btn');if(b&&!b.classList.contains('btn-primary')){[].forEach.call(b.parentNode.children,function(x){x.classList.remove('btn-primary');x.classList.add('btn-secondary')});b.classList.remove('btn-secondary');b.classList.add('btn-primary')}if(e.target.closest('.dash-filters'))go()});
bar.addEventListener('change',go);render();
})();
