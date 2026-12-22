# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# chiguabaoliao v12修复:player.php单独14s时限(唯一响应域名约9.3s,旧6s总时限等不到)+结果缓存;删详情12路并发扇出(旧17-21s无播放主因);两击拉黑45s不清好域名、好域名第一重试(拉黑期内除外);connect>=2s;页面/封面分池限流;无预取线程。enc地址未实测(避确认卡),仅mock验证逻辑。
import base64,html,json,re,sys,threading,time
from urllib.parse import quote as Q
sys.path.append('..')
from base.spider import Spider
U=html.unescape;T=time.time;F=re.findall;S=re.search;E=Exception
_S=[];_I=[];_D=None
def _gf(a,b):
 r=0
 while b:
  if b&1:r^=a
  a=((a<<1)^(27 if a&128 else 0))&255;b>>=1
 return r
def _sbox():
 if _S:return
 p=q=1;b=[0]*256
 while 1:
  p^=((p<<1)&255)^(27 if p&128 else 0);q^=(q<<1)&255;q^=(q<<2)&255;q^=(q<<4)&255;q&=255
  if q&128:q^=9
  x=s=q
  for _ in range(4):s=((s<<1)|(s>>7))&255;x^=s
  b[p]=(x^99)&255
  if p==1:break
 b[0]=99;_S.extend(b);v=[0]*256
 for i,x in enumerate(b):v[x]=i
 _I.extend(v)
def _td():
 global _D
 if _D:return _D
 _sbox();m={c:[_gf(i,c) for i in range(256)]for c in(9,11,13,14)};d=[[],[],[],[]]
 for x in range(256):
  v=_I[x];a,b,c,e=m[14][v],m[9][v],m[13][v],m[11][v]
  for i,w in enumerate(((a,b,c,e),(e,a,b,c),(c,e,a,b),(b,c,e,a))):d[i].append(w[0]<<24|w[1]<<16|w[2]<<8|w[3])
 _D=(d,m);return _D
def _aes(data,key,iv):
 d,m=_td();w=list(key)
 for i in range(4,44):
  t=w[(i-1)*4:i*4]
  if i%4==0:t=[_S[x]for x in t[1:]+t[:1]];t[0]^=(1,2,4,8,16,32,64,128,27,54)[i//4-1]
  w+=[w[(i-4)*4+j]^t[j]for j in range(4)]
 W=[int.from_bytes(bytes(w[i*4:i*4+4]),'big')for i in range(44)]
 def im(x):
  a,b,c,e=x>>24&255,x>>16&255,x>>8&255,x&255
  return(m[14][a]^m[11][b]^m[13][c]^m[9][e])<<24|(m[9][a]^m[14][b]^m[11][c]^m[13][e])<<16|(m[13][a]^m[9][b]^m[14][c]^m[11][e])<<8|(m[11][a]^m[13][b]^m[9][c]^m[14][e])
 rk=[W[40:]]+[[im(x)for x in W[r*4:r*4+4]]for r in range(9,0,-1)]+[W[:4]]
 out=bytearray();prev=int.from_bytes(iv,'big')
 for i in range(0,len(data)-15,16):
  blk=data[i:i+16];s=[int.from_bytes(blk[j*4:j*4+4],'big')^rk[0][j]for j in range(4)]
  for r in range(1,10):
   k=rk[r];s=[d[0][s[j]>>24&255]^d[1][s[(j-1)%4]>>16&255]^d[2][s[(j-2)%4]>>8&255]^d[3][s[(j-3)%4]&255]^k[j]for j in range(4)]
  k=rk[10];pl=bytearray()
  for j in range(4):
   word=bytes((_I[s[j]>>24&255],_I[s[(j-1)%4]>>16&255],_I[s[(j-2)%4]>>8&255],_I[s[(j-3)%4]&255]))
   pl+=(int.from_bytes(word,'big')^k[j]).to_bytes(4,'big')
  cur=int.from_bytes(blk,'big');out+=(int.from_bytes(pl,'big')^prev).to_bytes(16,'big');prev=cur
 return bytes(out)
class Spider(Spider):
 _C={};_R={};_G='';_B={};_BC={};_PC={};_IC={};_SE=None;_L=threading.Lock();_LU=0.;_PS=threading.BoundedSemaphore(2);_IS=threading.BoundedSemaphore(4)
 NAME='吃瓜爆料网';CP='chiguabaoliaov8:';IK=b'f5d965df75336270';IV=b'97b60394abc2fbe1';DS='/';ROOT=0;IDX=0;RF='https://hlcgw.com/'
 HS='hlcgw.com cgbl66.com a1.lcqvzvee.cc b2.lcqvzvee.cc barrier.gygpfoxkz.cc attempt.gygpfoxkz.cc'.split()  #2026-12-22实测hlcgw分类页最快(1.15s)置首,轮换子域保留兜底
 CL=[tuple(x.split(':'))for x in'zxcg:最新吃瓜|bkdg:吃瓜必看|meir-dasai:每日大赛|dywh:网黄专区|mxhl:明星网红|fcb:反差女神|cgsd:吃瓜速递|91sp:探花看片|cgzy:名人合集|dnydsj:AI短剧|aimg:AI魔改|tybg:优选投放区|onlyfans:猎奇重口|hlzy:寸止挑战'.split('|')]
 BL=tuple('萝莉|幼女|未成年|童颜|少女|学生|校园|偷拍|偷窥|监控|乱伦|强奸|换脸|去衣|私拍流出|私密视频流出|视频泄密|广告|推广|点击下载|下载APP|官方入口|注册送|海角|厕拍'.split('|'))
 UA='Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36'
 def getName(s):return s.NAME
 def init(s,extend=''):
  s.hosts=['https://'+h for h in s.HS];s.host=s.hosts[0]
  s.headers={'User-Agent':s.UA,'Accept':'text/html,application/xhtml+xml,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9','Accept-Encoding':'gzip'}
  try:
   if isinstance(extend,dict):extend=extend.get('host','')
   e=str(extend or'').strip()
   if e.startswith('{'):e=json.loads(e).get('host','')
   if e.startswith('http'):e=e.rstrip('/');s.hosts=[e]+[h for h in s.hosts if h!=e];s.host=e
  except E:pass
  try:
   import requests
   with type(s)._L:
    if type(s)._SE is None:type(s)._SE=requests.Session()
   s.session=type(s)._SE
  except E:s.session=None
 def _order(s):
  C=type(s);now=T();hs=list(s.hosts)
  good=[C._G]if C._G in hs and C._B.get(C._G,0)<=now else[]
  rest=[h for h in hs if h not in good and C._B.get(h,0)<=now]
  banned=[h for h in hs if h not in good and h not in rest]
  return good+rest+banned
 def _fail(s,host):
  #两击才拉黑45s;永不清好域名(_G只被成功域名替换),拉黑期满好域名恢复第一重试
  C=type(s)
  with C._L:
   C._BC[host]=C._BC.get(host,0)+1
   if C._BC[host]>=2:C._B[host]=T()+45;C._BC[host]=0
 def _fetch(s,path,user=1,referer=''):
  C=type(s)
  if user:C._LU=T()
  if s.session is None:return''
  pl=path.startswith('/player.php')
  ck=re.sub(r'([?&])g=\d+','',path)if pl else path  #player结果按enc缓存,时间戳不进缓存键
  with C._L:hit=C._C.get(ck)
  if hit and T()-hit[0]<1800:return hit[1]
  #时限分配:普通页7s;player.php唯一响应域名约9.3s,单独给14s且首选好域名读上限11s,快速失败(502等)才轮下一域名用剩余时限
  budget=14 if pl else(7 if user else 3.5);dl=T()+budget
  if not C._PS.acquire(timeout=4):return hit[1]if hit else''
  try:
   for i,host in enumerate(s._order()):
    rem=dl-T()
    if rem<1.2:break
    rc=(11 if i==0 else max(2.,rem-1))if pl else(3.2 if i==0 else 2.2)
    try:
     r=s.session.get(host+path,headers=dict(s.headers,Referer=referer or host+'/'),timeout=(2,max(.8,min(rc,rem-.5))),verify=False,stream=True)
     ch=[];sz=0
     #流式早停:分类页有用区~160KB/详情player-box+hex~102KB,尾部脚本不下载(条数/分页不削减,阈值留余量)
     cap=1500000 if pl else(150000 if path.startswith('/archives/') else(220000 if '/search' in path else 185000))
     for c in r.iter_content(65536):
      if c:ch.append(c);sz+=len(c)
      if T()>dl or sz>cap:break
     r.close();tx=b''.join(ch).decode('utf-8','ignore');low=tx[:4000].lower()
     if not(r.status_code==200 and len(tx)>500 and'checkpoint'not in low and'just a moment'not in low and('eval(function'in tx if pl else('/archives/'in tx or'post-card'in tx or'm3u8'in tx))):raise ValueError
     with C._L:C._G=host;C._B.pop(host,None);C._BC.pop(host,None);C._C[ck]=(T(),tx)
     s.host=host;return tx
    except E:s._fail(host)
  finally:C._PS.release()
  return hit[1]if hit else''
 @staticmethod
 def _clean(t):return U(re.sub(r'<[^>]+>','',t or'')).strip()
 def _blocked(s,t):return any(w in(t or'')for w in s.BL)
 @staticmethod
 def _pg(p):
  try:return max(1,int(p))
  except E:return 1
 def _pic(s,pic):
  pic=U((pic or'').strip());m=re.match(r'^(https?://[^/?#]+)([^?#]*)(.*)$',pic,re.S)
  if m:pic=m.group(1)+re.sub(r'/+','/',m.group(2))+m.group(3)
  if not pic.startswith('http'):return pic
  return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(Q(str(getattr(s,'siteKey','')or'chiguabaoliao'),safe=''),Q(pic,safe=''))
  return pic+'#v=5@Referer='+s.RF+'@User-Agent='+s.UA
 def _parse(s,page):
  it=[];seen=set();page=page or''
  def add(v,p,t):
   t=s._clean(t)
   if v in seen or not t or s._blocked(t):return
   seen.add(v);it.append({'vod_id':v,'vod_name':t[:80],'vod_pic':s._pic(U(p))if p else'','vod_remarks':''})
  pats=[(re.compile(r'href="(?:https?://[^"]*)?/archives/(\d+)(?:\.html|/)"[\s\S]{0,1500}?(?:[xz]-(?:bg|image)-loader-url="([^"]+)"|loadBannerDirect\(\'([^\']+)\')[\s\S]{0,3000}?post-card-(?:bottom-)?title"[^>]*>(?:\s*<p[^>]*>)?\s*([^<]+)<'),(2,3,4)),(re.compile(r'href="(?:https?://[^"]*)?/archives/(\d+)/"[\s\S]{0,1200}?z-image-loader-url="([^"]+)"[\s\S]{0,2500}?<h3[^>]*>([^<]+)</h3>'),(2,None,3))]
  for pat,(a,b,c)in pats:
   for m in pat.finditer(page):
    add(m.group(1),m.group(a)or(m.group(b)if b else'')or'',m.group(c))
    if len(it)>=24:return it
   if len(it)>=5:return it
  if len(it)<5:
   for m in re.finditer(r'href="/archives/(\d+)/"[\s\S]{0,800}?<img[^>]+(?:z-image-loader-url|src)="([^"]+)"[^>]*alt="([^"]+)"',page):
    add(m.group(1),m.group(2),m.group(3))
    if len(it)>=24:break
  if len(it)<5:
   for m in re.finditer(r'"@id":\s*"[^"]*/archives/(\d+)/?",\s*"name":\s*"([^"]+)"',page):add(m.group(1),'',m.group(2))
  return it[:24]
 def _slug(s,tid):
  tid=(''if tid is None else str(tid)).strip().strip('/')
  for a,n in s.CL:
   if tid in(a,n):return a
  if tid.isdigit()and int(tid)<len(s.CL):return s.CL[int(tid)][0]
  m=S(r'category/([A-Za-z0-9_-]+)',tid)
  if m:return m.group(1)
  h=tid.split('/')[0];return h if h in[c[0]for c in s.CL]else tid
 def _cp(s,slug,pg):
  if s.ROOT:return'/%s/'%slug if pg==1 else'/%s/page/%s/'%(slug,pg)
  return'/category/%s/'%slug if pg==1 else'/category/%s/%s/'%(slug,pg)
 def _cat(s,slug,pg,user=1):
  C=type(s);key='%s:%s'%(slug,pg)
  with C._L:hit=C._R.get(key)
  if hit and T()-hit[0]<1800:return hit[1],hit[2]
  page=s._fetch(s._cp(slug,pg),user=user);it=s._parse(page)
  if it:
   ps=[int(x)for x in F((r'/%s/page/(\d+)/'if s.ROOT else r'/category/%s/(\d+)/')%re.escape(slug),page)];pc=max(ps)if ps else pg
   with C._L:C._R[key]=(T(),it,pc)
   return it,pc
  if hit:return hit[1],hit[2]
  return[],pg
 def homeContent(s,filter=False):
    return{'class':[{'type_id':t,'type_name':n}for t,n in s.CL],'filters':{},'list':[]}
 def homeVideoContent(s):
  it,_=s._cat(s.CL[0][0],1);return{'list':it[:24]}
 def categoryContent(s,tid,pg=1,filter=False,extend=None):
  pg=s._pg(pg);it,pc=s._cat(s._slug(tid),pg);type(s)._LU=T()
  return{'list':it,'page':pg,'pagecount':pc,'limit':24,'total':pc*(len(it)or 20)}
 @staticmethod
 def _unpack(x):
  m=S(r"\}\('(.*)',(\d+),(\d+),'([^']*)'\.split\('\|'\)",x or'',re.S)
  if not m:return''
  p,a,c,k=m.group(1),int(m.group(2)),int(m.group(3)),m.group(4).split('|')
  def e(n):return(''if n<a else e(n//a))+(chr(n%a+29)if n%a>35 else'0123456789abcdefghijklmnopqrstuvwxyz'[n%a])
  d={e(i):(k[i]or e(i))for i in range(c)}
  return re.sub(r'\b\w+\b',lambda z:d.get(z.group(0),z.group(0)),p)
 @staticmethod
 def _cfg(cfgs):
  ad=set();lines=[];single=[]
  def hs(u):return set(F(r'/videos5/([0-9a-f]{32})/',str(u or'')))
  def cl(u):return re.sub(r'[\s\x00-\x1f]+','',U(str(u or'')).replace('\\/','/')).strip('"\'')
  for d in cfgs:
   for k,v in d.items():
    if'ad'in k:ad|=hs(json.dumps(v,ensure_ascii=False))
  for d in cfgs:
   v=d.get('video')or{};urls=[x.get('url')for x in(v.get('urls')or[])if isinstance(x,dict)]
   if urls:
    for i,u0 in enumerate(urls):
     u=cl(u0)
     if not(u.startswith('http')and'.m3u8'in u)or hs(u)&ad:continue
     while len(lines)<=i:lines.append([])
     if u not in lines[i]:lines[i].append(u)
   elif v.get('url'):
    u=cl(v['url'])
    if u.startswith('http')and'.m3u8'in u and not(hs(u)&ad)and u not in single:single.append(u)
  lines=[l for l in lines if l]
  if single:lines.append(single)
  return lines,ad
 def _play(s,page,vid):
  C=type(s)
  with C._L:hit=C._PC.get(vid)
  if hit and T()-hit[0]<1800:return hit[1]
  cfgs=[]
  for c in F(r"(?:data-config|config)='(\{.*?\})'",page or'',re.S):
   try:cfgs.append(json.loads(U(c)))
   except E:pass
  lines,ad=s._cfg(cfgs)
  if lines:
   with C._L:C._PC[vid]=(T(),lines)
   return lines
  #详情不阻塞player.php enc(实测单域名约9s级,详情曾14.4s无播放):把enc令牌作播放id,playerContent点击时再解析
  try:
   box=S(r'player-box-([0-9a-f]+)',page or'');hexes=F(r'\b[0-9a-f]{200,}\b',page or'')
   if box and hexes:
    return[['enc:%s:%s:%s'%(vid,box.group(1),max(hexes,key=len))]]
  except E:pass
  return[]

 def _ids(s,page,vid):
  ids=[]
  for m in re.finditer(r'href="[^"]*/archives/(\d+)(?:\.html|/)"[^>]*>([\s\S]{0,120}?)</a>',(page or'').split('上一篇')[0]):
   t=s._clean(m.group(2)).replace('点击查看完整爆料','').replace('点击查看-','').strip(' -')
   if m.group(1)!=vid and all(x[0]!=m.group(1) for x in ids) and '点击查看完整版'not in t and not s._blocked(t):ids.append((m.group(1),re.sub(r'[$#]','',t)[:30]))
   if len(ids)>=12:break
  return ids
 def detailContent(s,ids):
  try:
   vid=ids[0]if isinstance(ids,(list,tuple))else ids;m=S(r'(\d+)',str(vid or''));vid=m.group(1)if m else str(vid or'')
   page=s._fetch('/archives/%s%s'%(vid,s.DS))
   if not page:return{'list':[]}
   tm=S(r'<title>(.*?)</title>',page,re.S);title=s._clean(tm.group(1)).split('|')[0].strip()if tm else''
   pm=S(r'property="og:image"\s+content="([^"]+)"',page);pic=U(pm.group(1))if pm else''
   if not pic:
    pm=S(r'[xz]-(?:bg|image)-loader-url="([^"]+)"',page);pic=U(pm.group(1))if pm else''
   dm=S(r'property="og:description"\s+content="([^"]*)"',page);desc=s._clean(dm.group(1))if dm else''
   lines=s._play(page,vid);eps=[]  #不再扇出抓关联文章:旧版失败后12路并发x2轮是详情17-21s且抢连接级联拉黑的主因
   return{'list':[{'vod_id':vid,'vod_name':title,'vod_pic':s._pic(pic),'type_name':s.NAME,'vod_year':'','vod_remarks':'','vod_content':desc,'vod_play_from':'$$$'.join('线路%d'%(i+1)for i in range(len(lines)))or('选集'if eps else''),'vod_play_url':'$$$'.join('#'.join('%s$%s'%('播放'if j==0 else'播放%d'%(j+1),u)for j,u in enumerate(l))for l in lines)or'#'.join('%s$%s'%(t or'第%d集'%(i+1),u)for i,(t,u)in enumerate(eps))}]}
  except E:return{'list':[]}
 def searchContent(s,key,quick=False,pg=1):
  pg=s._pg(pg)
  if s._blocked(str(key or'')):return{'list':[],'page':pg,'pagecount':pg,'limit':0,'total':0}
  try:
   path=('/index/search?keyword=%s&page=%s'%(Q(str(key or'')),pg)if s.IDX else'/search/%s/%s/'%(Q(str(key or'')),pg))
   it=s._parse(s._fetch(path))
  except E:it=[]
  return{'list':it,'page':pg,'pagecount':pg+1 if len(it)>=12 else pg,'limit':24,'total':len(it)}
 def playerContent(s,flag,id,vipFlags=None):
  url=re.sub(r'[\s\x00-\x1f]+','',str(id or'')).replace('\\r','').replace('\\n','').replace('\\/','/')
  if url.startswith('enc:'):
   #点击播放时解析player.php enc(详情已秒回);结果缓存_PC,二次秒出。enc地址本机未实测(避确认卡),逻辑mock验证
   try:
    _,vid,box,enc=url.split(':',3);C=type(s)
    with C._L:hit=C._PC.get(vid)
    if hit and T()-hit[0]<1800 and hit[1] and hit[1][0] and not hit[1][0][0].startswith('enc:'):
     url=hit[1][0][0]
    else:
     path='/player.php?enc=%s&f=%s&g=%d'%(enc,box,int(T()*1000))
     good=C._G or s.hosts[0]
     un=s._unpack(s._fetch(path,referer=good+'/archives/%s%s'%(vid,s.DS)))
     cfgs=[]
     for tok in F(r'[A-Za-z0-9+/=]{200,}',un):
      try:cfgs.append(json.loads(base64.b64decode(tok).decode('utf-8','ignore')))
      except E:continue
     lines,ad=s._cfg(cfgs)
     if not lines:
      urls=[];seen=set()
      for u in F(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*',un.replace('\\/','/')):
       h=set(F(r'/videos5/([0-9a-f]{32})/',u))
       if u not in seen and not(h&ad):seen.add(u);urls.append(u)
      if urls:lines=[urls]
     if lines and lines[0]:
      with C._L:C._PC[vid]=(T(),lines)
      url=lines[0][0]
     else:url=''
   except E:url=''
  return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':s.UA,'Referer':s.RF})}
 @staticmethod
 def _ct(c):
  for sig,ct in((b'\xff\xd8\xff','image/jpeg'),(b'\x89PNG\r\n\x1a\n','image/png'),(b'GIF8','image/gif')):
   if c[:len(sig)]==sig:return ct
  return'image/webp'if c[:4]==b'RIFF'and c[8:12]==b'WEBP'else''
 def _dec(s,data):
  try:
   try:
    from Crypto.Cipher import AES;dec=AES.new(s.IK,AES.MODE_CBC,s.IV).decrypt(data)
   except ImportError:dec=_aes(data,s.IK,s.IV)
   if dec[:3]==b'\xff\xd8\xff':
    e=dec.rfind(b'\xff\xd9');return dec[:e+2]if e!=-1 else dec
   if s._ct(dec):
    p=dec[-1];return dec[:-p]if 0<p<=16 else dec
  except E:pass
 def proxy(s,param):
  try:
   if isinstance(param,str):param=json.loads(param)
   try:param=dict(param)
   except E:param={}
   url=str(param.get('url')or'')
   if param.get('type')!='img'or not url:return[404,'text/plain',b'',{'Content-Length':'0'}]
   cands=[url]
   if re.match(r'https?://pic\.[a-z0-9]+\.cn/',url):
    for h in('pic.biacea.cn','pic.ksfwni.cn','pic.utukdp.cn'):
     u=re.sub(r'^(https?://)[^/]+',r'\g<1>'+h,url)
     if u not in cands:cands.append(u)
   if url.startswith('https://'):cands.append('http://'+url[8:])
   C=type(s)
   with C._L:hit=C._IC.get(url)
   if hit:return[200,hit[0],hit[1],{'Content-Length':str(len(hit[1]))}]
   import requests;get=s.session.get if s.session else requests.get
   if not C._IS.acquire(timeout=10):return[404,'text/plain',b'',{'Content-Length':'0'}]
   try:
    dl=T()+5
    for cand in cands:
     rem=dl-T()
     if rem<.8:break
     try:
      r=get(cand,headers={'User-Agent':s.UA,'Referer':s.RF},timeout=(2,max(.8,min(3.,rem-.3))),verify=False);c=r.content or b''
      if c and not s._ct(c):c=s._dec(c)or b''
      if c and s._ct(c):
       with C._L:
        if len(C._IC)>80:C._IC.clear()
        C._IC[url]=(s._ct(c),c)
       return[200,s._ct(c),c,{'Content-Length':str(len(c))}]
     except E:continue
   finally:C._IS.release()
   return[404,'text/plain',b'',{'Content-Length':'0'}]
  except E:return[404,'text/plain',b'',{'Content-Length':'0'}]
 localProxy=proxy
 def destroy(s):pass
