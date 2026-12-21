import sys,re,html,json,time,threading as th
from base64 import b85decode as b,b64decode as c
from urllib.parse import quote as Q;from zlib import decompress as Z
S,F,f,R,D,i=re.search,re.findall,re.finditer,re.sub,re.S,re.I;U=html.unescape;j,J=json.loads,json.dumps;T,z=time.time,time.sleep;Lock,Thread=th.Lock,th.Thread
sys.path.append('..');from base.spider import Spider;I=isinstance;L=len
class Spider(Spider):
 _C={};_G='';_B={};_S=None;_L=Lock();_P=0;_U=0;H='https://7mmtv.sx|https://www.7mmtv.sx|http://7mmtv.sx'.split('|');K=[x.split(',',1)for x in 'reducing-mosaic,無碼破解|chinese,中字AV|censored,有碼AV|amateurjav,素人AV|uncensored,無碼AV|amateur,國產影片|klive,韓國直播'.split('|')];_T={k:[x.split(',',1)for x in v.split('|')]for k,v in(p.split(':',1)for p in Z(b('c-n1O*={P!75$w=>IZi--#kS*N$x|A5-DGBl-!p{Nu-<MsUCnfHW=Gro6*Jt#$aaKz%i4Dk7;V?zsTCv4YtpTgv9RZ>Z-kW?Y-8jzx?!%fBp04pZ@xTX{??Sve;vm!JA{A-xu*)k&d%~ArHQ)hXM;4?(QMKDLMAit&RBZf`ts8c;t3YmCsj;1q&NI^|)G=@RiJTWVOVi2JF>*Om@r=c53zV$jmK67N-6Ni7YcsL+w4tYMq$@ny*r?G~W#R%P|uR$B)(PGczLwKH|*@Goyx@j#c`CnK8pXt74d3u(k|-o9C@LvrNN{pYq!lvn)f7%HnjwtRQ@-ubyjsZ<kr{zO^mvF|#6uOrN<s8Qw~YaZ{ddGYiXCi^v1BVupM<<iojJy=H+e+Fxv6(wu;~PSjzO=a(#C8EzuWvqcs_&MH+&A0UX`g<9^jK*$h-2EXZw!&?>z)AGmy3q%ZcwG^Em@9)c(3l_k}w=<E+vOvt>l>*P_SrEJKRb->hg5KF|cOARxB<GHu#$m{5&OO_aQ@lq0W*srkuwc;mOv?um<l!YEc9LVq?l^Xh1;d6J7S*I%I$157tJxmq<0Qd?5yP=}on+6k6ON79OFnIjt2qls@uKJ?>lj7os(+4ms@>(q919`e(>A|fvXF^cImdo-?7m}Pv5;kma#L<UIf)|{f@9^5c)|xk!$}Ub?@K>#A!O#E>?E$71m1@YQ9Iz-sw`ZxP{eS1mDOy3p!IW<!e7mn;&{M9F~c7YZyE0L2*)p;3jCzb!YHU>hj&^mY#C}W<&7Q-2Mj)Z6vZkFqX_N}RIAIvAzA@re1-`qvWFtSnoxoV9TvtxjGxtV56`ZB$impJbwU*pLCpDW*&eFIR5S-HqU*rj>5(rHoX~W{JEz!QPev(JpQ$t>D1`&t-96&>In*eNVE4N^c^N@9Ece9W{`w87{OZZ=H{mghM0G{eFgmDo&)XFzp5VO>Z!KALOBd(;5p5MU4S8D;XEPQ>?%Q>lne)^!iw69p!3p}ZIacw6IDchPB%*RCDwk?E!=hd;y4U>fk`F5^8h+<P6b<syLDpClS?QlqzM?VU#f17fwq>jq7h*D^1-ui8Atk9k_GB?MU$4pM6H&|ZT$aTGbXI)c6Y0F38AQDwtISAbhWMDpLWZn8xjDRn2jj77oU<6^qmHs*F>L=jT|Hl^MwP{M0f_bth=L9&m(}$FOvHXaK?Biza|^+zZdJVj6Zq9DsN~3dfq0MiVN#u!y53mW_~Re&hn8IQFjs8n)S!ZaD4?XFZbquv#S;Lbv!J5%PRj(IZJbhr77~atlwf0qHF)iSd^JtvVY-KPwJ!iVo_^Gu0_McHj-OuK)W;y31D-=z06sN3QSmVyuL<zuse)gQCIC?GH`UEjc3#y{83VCRsDy$|N*#`zw*a7)2UV{JDxSg<YP4<R2NRCu_SDX~-W~Wz8BO0)$Cy_5<I$MFNi;j)93~E8bPJQx_cGLD07toVsa+*#92BXxO`xL6mc{is%z&Zn5)~ub!2~qQ?Yg)-gBdc^a1Y3;-2*tH>+z569ug{92UH`VKD7tot_ftsh9dn6jzI2{`zo1%iIhL4v?qW`Iv+5U2}pG7Iew4NfQf3iD^m9`LvN#qGI_RI+`z<!`3pIEfeGfyoKO|r;*5gmyuu5=$A%#)_N1N;#N)Y!X9D^gBX0tr?(lf^LS~Ts^d<n~o`*a?hl#qL_EZ<l1$+y~@Q2N&54?mR0BR!ZeF9Wd>4IB@y8tw|eYl#JSI_VUpeFV+;-~`?o59EZU6DKHsU`+AxalMS-PEJM6f)Yllw)iej!@+8`L$jUStguIp7EX3I%5QMH>ZCB*KYayh{iFVOe$bG!*K!Qh<ndK-2`uk9iE!P#CeV{bl`xtKYzxb#x=LL3llvBHpswdz}R{rLafBTN}<#NS?;9GE5z&wN{1th_xcL}m3rzDm79Pmk*$bxw3r5^3z0z7KqV@O#}Q0;pX|%p6?6fLW{~H@p?if5Vx~`>?_$#6l;sEG^*I8acs>m_g^6A$4bj0qJ(@tKPoF=_gEk?e8KdHiyLOvU_72?wXp)mFUD*I8*$4W?@g&<1qHxZiA0SQO4?ysy<i<zX5CaH*(dExYnSmT3;Myz7_A5+epg6-}yRAM*h^Mj`1AMhgqF-Mvh7uTW0j*SN`~8fF5k!lC+CT8R1^8MmvvM+r7v4_jpV?B~##O6?4u@3QqK<?1Q{yh4Oj2QD`wS+0N{_T!0%WP1U7lXbOd3z{rkW=eQ9a-`sVy8#F|}G`DR~xv3waSmni(+ypYRvmtOWQW&K)2Iz>oY&JW0KO8<({gjG=@Rc@Zzc4AF5Q4lk5nefj&BfB*EKpa1sdzdr=lnlb3hQ&5}84^+EIg3wcJewP6JeC3HQbg$d1*D@(VU+t1=^K>F`=Y#MCboe5T8g!#jq6DrJ_jF2x`~MXa$n#sNOuXdwpJcJ-fxIW0G%)+p7U=5BM?zO$#}TOdf>y()r%4IbzE!M*7a!EPZe&k;Qm?#;G4w1{h}(mRTsk&<9BAh=8UO)Jz&9v+O&v=XUW+W8{|7BbM^`4XL^}9eT>?P&MGL9e_hJcf>&qwr<(qc##GEh103W_;1A=_eOoS|N%EsJC8`6U&NtR+&PA9ro*Wx5VY>jUb>~DUJOUMUG1Nd!JfcQEg^0c%Fpk#UkO)$EV9AWJyw~JZ?u7!oU7Al(8-_hyTTFXQ?gk^5nFtTP#oU2c(KsTA*Aq&*ua~}ZBr%B-1cbrR?AL2^fQr@T)bOp`j)(bc!)A%IL@6bwN<F}p>Gk&KHRMzjk5zF|I43pX|*8mmB>Oym4XhWmn4RyXJMr%W(AakGJz{o!7f!%znB*yXx4&d*zEil{vHWvDZk^prZ<}x>YhHmrO8N$G$V@kx$gKQ<}V&stlT}@sdoMeJUzQ_CEnmlmJdK(6%gRQ{kK3Rc7Ke7S<)MG@{yiY_RagTARa7J^I{T{!OON~3X`iw_rZYTj@?WPV^uXTQ(l!dlGY@yNR<-qL?wImU<lxUvPO$3dhQezg5crCKjLKaDP><jd&z7wR+#qrQd?%}%rMj|8>dKIkmiyuGzQeU*c=b_*?#1^tXvH{&w-qRE*xHT~mu6qP%p^?$`vbw~T$+7En@gpF7`X8)46<`')).decode().split(';'))};_K='萝莉|蘿莉|幼女|未成年|学生|學生|校园|校園|学校|學校|偷拍|偷窥|偷窺|强奸|強姦|乱伦|亂倫|近亲|近親|迷奸|迷姦|人兽|人獸|凌辱|teen|schoolgirl|incest|rape'.split('|')
 def getName(s):return '7MMTV'
 def init(s,extend=''):
  s.H=list(s.H);s.h=s.H[0];s.u='Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile';s.d={'User-Agent':s.u}
  try:
   if I(extend,dict):extend=extend.get('host','')
   e=str(extend or '').strip()
   if e.startswith('{'):e=j(e).get('host','')
   if e.startswith('http'):
    e=e.rstrip('/');s.H=[e]+[h for h in s.H if h!=e];s.h=e
  except:pass
  try:
   import requests;c=type(s)
   with c._L:
    if c._S is None:c._S=requests.Session()
   s.n=c._S
  except:s.n=None
 def _f(s,path,marker='',user=True,data=None):
  c=type(s)
  if user:c._U=T()
  if s.n is None:return ''
  key=path+'|'+J(data or{},sort_keys=True);ck='mmtv7:'+key
  with c._L:hit=c._C.get(key)
  if hit and T()-hit[0]<1800:return hit[1]
  hs=list(s.H)
  if c._G in hs:hs.remove(c._G);hs.insert(0,c._G)
  hs.sort(key=lambda h:c._B.get(h,0)>T());dl,rc=(T()+6,2.4)if user else(T()+3.5,1.5)
  for host in hs[:3]:
   rem=dl-T()
   if rem<1:break
   try:
    kw=dict(headers=dict(s.d,Referer=host+'/'),timeout=(1,max(.8,min(rc,rem-.5))),verify=False);r=s.n.post(host+path,data=data,**kw)if data is not None else s.n.get(host+path,**kw);t=r.text or ''
    if r.status_code==200 and L(t)>3000 and(not marker or marker in t)and 'Just a moment' not in t[:2000]:
     with c._L:c._G=host;c._B.pop(host,None);c._C[key]=(T(),t)
     s.h=host
     if user:
      try:s.setCache(ck,J(t,ensure_ascii=False))
      except:pass
     return t
    assert 0
   except:
    with c._L:
     c._B[host]=T()+60
     if c._G==host:c._G=''
  if hit:return hit[1]
  try:
   v=j(s.getCache(ck));return v if I(v,str)else ''
  except:return ''
 def _b(s,t):return any(w in(t or '').lower()for w in s._K)
 def _p(s,pic):
  pic=U((pic or '').strip())
  if pic.startswith('//'):pic='https:'+pic
  return pic.replace(' ','%20')+'@Referer='+s.h+'/'if pic.startswith('http')and'@'not in pic else pic
 def _n(s,pg):
  try:return max(1,int(pg))
  except:return 1
 def _pl(s,page):
  items=[];seen=set()
  for m in f(r"href=[\"'](?:https?://[^/\"']+)?/zh/([a-z-]+_content/[^\"']+)[\"'][^>]*>\s*<img[^>]+data-src=[\"']([^\"']+)[\"'][^>]*alt=[\"']([^\"']*)[\"']",page or ''):
   vid,pic,title=m.group(1),m.group(2),U(m.group(3)).strip()
   if vid in seen or not title or s._b(title):continue
   seen.add(vid);dm=S(r"text-muted'>\s*([\d-]+)\s*<",page[m.end():m.end()+900]);items.append({'vod_id':vid,'vod_name':title[:90],'vod_pic':s._p(pic),'vod_remarks':dm.group(1)if dm else ''})
   if L(items)>=24:break
  return items
 def homeContent(s,filter=False):
  s._sp();return{'class':[{'type_id':c,'type_name':n}for c,n in s.K],'filters':{sec:[{'key':'cat','name':'類別','value':[{'n':'全部','v':''}]+[{'n':n,'v':c}for c,n in cats]}]for sec,cats in s._T.items()},'list':[]}
 def homeVideoContent(s):
  r={'list':s._pl(s._f('/zh/reducing-mosaic_list/all/1.html','_content/'))};s._sp();return r
 def _sp(s):
  c=type(s)
  with c._L:
   if c._P or s.n is None:return
   c._P=1
  def run():
   fails=0;end=T()+25
   for sec,_ in s.K[:6]:
    if fails>=3 or T()>end:break
    path='/zh/%s_list/all/1.html'%sec
    with c._L:hit=c._C.get(path+'|{}')
    if hit and T()-hit[0]<1800:continue
    while T()-c._U<2 and T()<end:z(.2)
    fails=fails+1 if not s._f(path,'_content/',False)else 0;z(.15)
  try:Thread(target=run,daemon=True).start()
  except:pass
 def categoryContent(s,tid,pg=1,filter=False,extend=None):
  pg=s._n(pg);tid=str(tid or '').strip();tid={n:c for c,n in s.K}.get(tid,tid);cat=''
  try:cat=str((extend if I(extend,dict)else j(extend)if I(extend,str)and extend.strip().startswith('{')else{}).get('cat')or '')
  except:cat=''
  if ':' in tid:tid,cat=tid.split(':',1)
  if tid not in dict(s.K):tid,cat=s.K[0][0],''
  path='/zh/'+tid+('_category/'+cat+'/x/'if cat.isdigit()and tid in s._T else'_list/all/')+str(pg)+'.html';page=s._f(path,'_content/');items=s._pl(page);pages=[int(x)for x in F(tid+r'_(?:list|category)/[^"\']*?/(\d+)\.html',page)];pc=max(pages)if pages else pg;return{'page':pg,'pagecount':pc,'limit':20,'total':pc*20 if pc>pg else L(items),'list':items}
 def searchContent(s,key,quick=False,pg=1):
  pg=s._n(pg);key=str(key or '').strip()
  if not key or s._b(key):return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
  items=s._pl(s._f('/zh/searchform_search/all/index.html','_content/',True,{'search_keyword':key,'search_type':'searchall','op':'search'}));return{'page':pg,'pagecount':pg,'limit':20,'total':L(items),'list':items}
 def _ad(s,ct,key,iv):
  try:
   from Crypto.Cipher import AES;pt=AES.new(key,AES.MODE_CBC,iv).decrypt(ct)
  except:pt=_ac(ct,key,iv)
  if pt and 0<pt[-1]<=16:pt=pt[:-pt[-1]]
  return pt.decode('utf-8','ignore')
 def _di(s,enc,key,iv,base,xorv):
  b64=''.join(chr(int(x,base)^xorv)for x in enc.split(chr(base+97))if x);return s._ad(c(b64),key.encode(),iv.encode())
 def detailContent(s,ids):
  E={'list':[]};vid=ids[0]if I(ids,(list,tuple))and ids else ids if I(ids,str)else ''
  vid=str(vid or '').strip().lstrip('/')
  if vid.startswith('http'):vid=R(r'^https?://[^/]+/zh/','',vid)
  if '_content/' not in vid:return E
  page=s._f('/zh/'+Q(vid,safe='/._-'),'mvarr')
  if not page:return E
  tm=S(r'fullvideo-title[^>]*>(.*?)</h1>',page,D);title=U(R(r'<[^>]+>','',tm.group(1))).strip()if tm else vid
  if s._b(title):return E
  cm=S(r"content_main_cover.*?src=[\"']([^\"']+)",page,D)or S(r'"thumbnailUrl":\s*"([^"]+)"',page);g=lambda p:S(p,page);dm=g(r"text-muted me-3'>(\d{4}-\d{2}-\d{2})<");dur=g(r"text-muted me-3'>(\d+分)<");km,im,bm,xm=g(r"argdeqweqweqwe[^']*'([^']+)'"),g(r"hdddedg252[^']*'([^']+)'"),g(r'hcdeedg252\D+(\d+)'),g(r'hadeedg252\D+(\d+)');lines=[];A=lines.append
  if km and im:
   base=int(bm.group(1))if bm else 15;xorv=int(xm.group(1))if xm else 20;seen=set()
   for enc,prefix in F(r"\['a_iframe[^']*','([^']+)','<iframe[^']*','([^']*)'",page):
    try:real=s._di(enc,km.group(1),im.group(1),base,xorv)
    except:continue
    if not real or real in seen:continue
    seen.add(real)
    for pat,o,n,k in[('play.php',0,'SP','sp@@'),('mmvh',1,'VH','vh@@'),('vidhide',1,'VH','vh@@'),('mmsi',1,'SW','sw@@'),('streamwish',1,'SW','sw@@'),('playmogo',2,'DO','do@@'),('dood',2,'DO','do@@')]:
     if pat in prefix:A((o,n+'線路',k+(real if o==0 else prefix+real)));break
    else:
     if prefix.startswith('http'):A((2,'備用線路','do@@'+prefix+real))
  lines.sort(key=lambda x:x[0]);counts={}
  for _,n,_ in lines:counts[n]=counts.get(n,0)+1
  if any(v>1 for v in counts.values()):
   sn={}
   for idx,(o,n,i)in enumerate(lines):
    if counts[n]>1:sn[n]=sn.get(n,0)+1;lines[idx]=(o,'%s%d'%(n,sn[n]),i)
  if not lines:return E
  return{'list':[{'vod_id':vid,'vod_name':title[:100],'vod_pic':s._p(cm.group(1)if cm else ''),'vod_remarks':' '.join(x for x in[dm.group(1)if dm else '',dur.group(1)if dur else '']if x),'vod_play_from':'$$$'.join(n for _,n,_ in lines),'vod_play_url':'$$$'.join('播放$'+i for _,_,i in lines)}]}
 def playerContent(s,flag,id,vipFlags=None):
  pid=str(id or '').strip();header=dict(s.d,Referer=s.h+'/');ret=lambda p,u:{'parse':p,'playUrl':'','url':u,'header':J(header)};vm=lambda u:S(r'\.(?:m3u8|mp4|txt)(?:$|[?#])',u or '',i)
  if pid.startswith('sp@@'):
   page=s._f('/assets/js/play/play.php?id='+Q(pid[4:],safe=''),'m3u8');srcs=F(r"\{src:\s*'([^']+\.m3u8[^']*)'[^}]*size:\s*(\d+)",page)
   if srcs:url=max(srcs,key=lambda x:int(x[1]))[0]
   else:
    m=S(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',page);url=m.group(0)if m else ''
   if url and vm(url):return ret(0,url)
   return ret(1,s.h+'/assets/js/play/play.php?id='+pid[4:])
  if '@@' in pid:
   url=pid.split('@@',1)[1]
   if url.startswith('//'):url='https:'+url
   page=''
   if s.n:
    try:
     r=s.n.get(url,headers=dict(s.d,Referer=s.h+'/'),timeout=(1.5,3),verify=False)
     if r.status_code==200 and L(r.content or b'')>1000:page=r.text or ''
    except:pass
   text=_up(page)or page;play='';lm=S(r'links\s*=\s*(\{[^}]+\})',text or '')
   if lm:
    try:
     links=j(lm.group(1));play=links.get('hls3')or links.get('hls2')or ''
    except:play=''
   if not play:
    m=S(r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*',text or '');play=m.group(0)if m else ''
   if play and vm(play):
    if play.startswith('/'):play=url.split('/')[0]+'//'+url.split('/')[2]+play
    if '.txt' in play and '.m3u8' not in play:play+='#master.m3u8'
    header['Referer']=url;return ret(0,play)
   return ret(1,url)
  return ret(0,pid)
 def proxy(s,param):
  E=[404,'text/plain','',{}]
  try:
   if I(param,str):param=j(param)
   param=param or{};url=param.get('url','')
   if param.get('type')!='img' or not url:return E
   CD=('1024cdn.sx','1025cdn.sx','1026cdn.sx');cands=[url]+[url.replace(c,a)for c in CD for a in CD if c in url and a!=c];src=('ssl:' if url.startswith('https')else '')+url.split('://',1)[1].split('?')[0];cands+=['https://%s/?url=%s&w=400&output=jpg'%(d,Q(src,safe=''))for d in('images.weserv.nl','wsrv.nl')];import requests;getter=s.n.get if s.n else requests.get
   for u in cands:
    try:r=getter(u,headers=dict(s.d,Referer=s.h+'/'),timeout=(1.2,3),verify=False)
    except:continue
    c=r.content or b''
    if c[:3]==b'\xff\xd8\xff':return[200,'image/jpeg',c,{}]
    if c[:8]==b'\x89PNG\r\n\x1a\n':return[200,'image/png',c,{}]
    if c[:4]==b'RIFF' and c[8:12]==b'WEBP':return[200,'image/webp',c,{}]
   return E
  except:return E
 localProxy=proxy
 def isVideoFormat(s,url):return bool(S(r'\.(?:m3u8|mp4)(?:$|[?#])',str(url).split('?')[0].split('#')[0],i))
 def manualVideoCheck(s):return False
 def destroy(s):pass
def _up(page):
 m=S(r"eval\(function\(p,a,c,k,e,[dr]\)\{.*?\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)",page or '',D)
 if not m:return ''
 p,a,c=m.group(1),int(m.group(2)),int(m.group(3));k=m.group(4).split('|')
 def enc(n):return enc(n//a)+enc(n%a)if n>=a else chr(n+48 if n<10 else n+87 if n<36 else n+29)
 d={enc(i):k[i]if i<L(k)and k[i]else enc(i)for i in range(c)};return R(r'\b\w+\b',lambda mm:d.get(mm.group(0),mm.group(0)),p)
_SB=[];_IB=[];_RC=[1,2,4,8,16,32,64,128,27,54]
def _is():
 if _SB:return
 p=q=1;sb=[0]*256
 while True:
  p^=((p<<1)&255)^(27 if p&128 else 0);q^=q<<1;q^=q<<2;q^=q<<4;q&=255
  if q&128:q^=9
  q&=255;x=s=q
  for _ in range(4):x=((x<<1)|(x>>7))&255;s^=x
  sb[p]=(s^99)&255
  if p==1:break
 sb[0]=99;_SB.extend(sb);_IB.extend(sorted(range(256),key=sb.__getitem__))
def _ac(ct,key,iv):
 _is();nk=L(key)//4;nr=nk+6;w=[list(key[i*4:i*4+4])for i in range(nk)]
 for i in range(nk,4*(nr+1)):
  t=list(w[i-1])
  if i%nk==0:t=[_SB[t[1]]^_RC[i//nk-1],_SB[t[2]],_SB[t[3]],_SB[t[0]]]
  elif nk>6 and i%nk==4:t=[_SB[x]for x in t]
  w.append([w[i-nk][j]^t[j]for j in range(4)])
 def mul(a,b):return mul(a*2&255^(27 if a&128 else 0),b>>1)^(a if b&1 else 0)if b else 0
 def blk(b):
  s=list(b)
  def add(rnd):
   for i in range(16):s[i]^=w[rnd*4+i//4][i%4]
  def shift_sub():
   s[:]=[_IB[s[((c-r)%4)*4+r]]for c in range(4)for r in range(4)]
  add(nr)
  for rnd in range(nr-1,0,-1):
   shift_sub();add(rnd);M=(14,11,13,9)
   for c in range(4):
    a=s[c*4:c*4+4];s[c*4:c*4+4]=[mul(a[0],M[-r%4])^mul(a[1],M[(1-r)%4])^mul(a[2],M[(2-r)%4])^mul(a[3],M[(3-r)%4])for r in range(4)]
  shift_sub();add(0);return bytes(s)
 out=b'';prev=iv
 for i in range(0,L(ct)-15,16):
  b=ct[i:i+16];d=blk(b);out+=bytes(d[j]^prev[j]for j in range(16));prev=b
 return out

# --- Koreplay(K壳)兼容垫片:proxyUrl带siteKey走本地9978代理(echo-proxy siteKey),localProxy别名,init容错 ---
try:
 _k_orig_init=Spider.init
 def _k_init(self,extend='',*a,**kw):
  try:return _k_orig_init(self,extend)
  except TypeError:return _k_orig_init(self)
 Spider.init=_k_init
except Exception:pass
def _k_proxy_url(self,params=None):
 from urllib.parse import quote as _q
 _p=params or {}
 try:_items=list(_p.items())
 except Exception:_items=[]
 _qs='&'.join(str(_a)+'='+_q(str(_b),safe='') for _a,_b in _items)
 return 'http://127.0.0.1:9978/proxy?do=py&siteKey='+_q(str(getattr(self,'siteKey','') or ''),safe='')+(('&'+_qs) if _qs else '')
def _k_get_proxy_url(self,local=True):
 return 'http://127.0.0.1:9978/proxy?do=py'
Spider.proxyUrl=_k_proxy_url
Spider.getProxyUrl=_k_get_proxy_url
try:Spider.localProxy=Spider.proxy
except Exception:pass
