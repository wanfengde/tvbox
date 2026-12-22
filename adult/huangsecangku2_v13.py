# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# 排查组D修复(2026-12-22): 删预取/后台线程;两击才拉黑45s;好域名钉首位并第一重试;封面proxyUrl({'type':'img','url':pic})+独立封面池(3并发限流);播放parse0无探测;页面超时收紧/最多5镜像。
# 黄色仓库2 v12 瘦身(2026-12-21): 逻辑/镜像/封面链/过滤不变,预取只预首屏6类+20s预算 封面改直连原图+@Referer后缀,proxy仅兜底(候选直连优先)
import html
import json
import re
import sys
import threading
import base64
import time
import zlib
from urllib.parse import quote,urlparse
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
  _CACHE={}
  _GOOD=''
  _BAD={}
  _FAIL={}
  _FAIL_AT={}
  _PIC_SESSION=None
  _PIC_SEM=threading.BoundedSemaphore(4)
  _SESSION=None
  _LOCK=threading.Lock()
  _PREFETCHED=False
  _LAST_USER=0.0
  HOSTS=('https://hscku2.com','http://hscku2.com','https://hsckf.cc','https://hscki.cc','https://hsckt.cc','https://hscku8.cc','https://hsck9.wiki')
  CLASSES=[tuple(x.split('\t'))for x in zlib.decompress(base64.b85decode('c-mc7+iqG(7JaVy3P1KdOt-niyhVw6G^0+Y)gDF4qm_;lE9tnEOSk+6#$1j8gD-$DIDm}}_=3S;%-tW;r>agp^)Jk-Q-y<DDkSzgRp;#5wf0)|a`DqEH(}+lwccWd8w@%M{_Q1D4>1P=k?*i($0`&s!$!SC1@tZ~f(G5JvD1S6''z^5Ouc!o!dEZ?<JzkIdXPteLG2EVv4dj=~M?PmePa!uOraHDTcHs`+i_2WPJ$sw&&X`?IZ7kDE7XN*5bhCSagPv}XTpM2rh6MS1?4#M&$tZ?z@`Jbb>*}G)97`@EXe)fKq(@v~=ZH_mrt4oEs>>V4|bkY#f0j;PlINSv3@j;au''RThrmg{*faigi9r(@5|Bg&x8-j!>@IG<<}QH^p#`X5!)?sxUthCnMUwrqv9F!UBY*n>3lHwE~8XIp>j#+=4jWv(g%K5WZ2Tq3+CDr;~``CQqJ=!Zp^4NDB$lW*X;%A@T!kbDE>mMcyub`n2-)^DioPt5^ltK&{2=19@8dSe;(-''-)BF(nEU?GvjqkC$g{=eUzV1ZROlyGImsJAS(NphD7NXOjLhyoh>cBCu>sdSu@Y&Xji|^$#O@s{v{d9ISj~=3>80A5%SGNSzkmG}zqy~6-@Q{HXj$CH6l_@m9`bVe-6A%wLQrvXK${g2ODe!eXk<q&Xtk~MwZi;FM&a^wqpkqq''iHzAx(bJp_xaW!Jm05O=57i8}gFIV$x%|WOZ?9DB1S=Ba@Q4)*R_e3kEezh)tKCGzHqGA9YKHL+R0pi!2T@R-8}(^*++HHi_SwxDO{eH>gVxs->>~?L)j|~`*=P|Qr_D`z8dDhZ9p2I2_&XZ91u0c)qPX3*IjE?}L9Eq-`^ZW7''-UK|9@5!jjc-(|uW~Z<8c!(7{W058sH)y7>FcfoqDhjdhL~Mh_cNOT9jAOYynhEo5#Y~SM3_j-ZD9y+|R9JxgZvkR4Eva{&@SR(;w@%kf_@gi%G5akf$tRT`m0+Nq<6TxrSywF<-c*=Fw>XX!^;4J&8yZ`C8&99A7;owg+14d5''?eKb+88#=kF3oWX|JmBzwCX-Td9?8Kr<peO1;~r#<@YN~?_Vo*LhDtUawP7=c1U4py{!xe-CpB|W!g$8*hyACfBvlgyT~8m!#~1haP1$geZ(glQzrYthx1*&Gql=g3h+qgi*ShVuc1R!2dgJO*)n{Tn@P~`C*MDI&ar%nmvlM-''0tKQ6V>)heLmgmXo|vOko>4jzK*F68%C90PQLAU?yU46ED$GOZZO!brRpcf1`3+~77x0ls&#mgQb)`Bw;3v<2QvU+-8}uYkqY>I%)8dRiilxAf8A3beA<yk2TG<Dy_)W$tA8TCplmUjAqg`<j(I8a$w#9dvbSsULY7i=LIDtBv''y&wcqgHW*Rwv^Fv9YU-@FX6!p7Vq(mD|!;wppUTQ25XPaar-L>SNd{J(^o85nEM7Fl+`Jg*xAM3wW-Jgm+0BntenGYl*6e<8iXhhhE^;30CY)}XZ^{?-xptN2pw3dTCMVfc^(2Cfs;M}y(Hj3W8m=U#;V3-^CX$ED^^c60;!0%''&?pa<;#`7NvzO!9<SY({0msZ<;Q@%F`BI?K;R6ut*)2+I$d|-k=D{Nukp`7DtZGyoZEDah)A-Bw;V-mO#|b_Fp(U{-&z|WJGO}J{!H{(C(YXeZf4dB&y`Kgb0rgEdawa)txC3TFBVj2LnJc_RgUCFW=cSI7Nb!1KgDx8!=TUpH''r_T|-LK{h$o?R#nLKC|Y){D5F$h@W*!DAjTfBf~`;);%?#dOVKPKQYNqKa3|UIkz%G`q$MHPI_-#36N5HrQ>Aw)7WaE3A`{_nhsJFghA^liBuhgXi%st?19eM&N67lAw)=MnLa&lNJ&>L{(EwI?yD6cgz@r1Fiw_{ThPL!4R5A''jD{LPN{6doC%A|=Ku2jE;i!irG=vVNcOg-F*%PIq2yJWFZ%a)wCW8CuSQw|q?fU`UKEbez$yB=>u!<)izFm0p%Br=je2V4t$$1^b@vm=@AG^zH1iscD@?p_xRCw_OGg&)pH8dx@IO$}LZS2AYptM$K9Tdc{Zgc`(q(3+{NBg*>''!LhNH#&wmw9%)y6r^rGHnvJq_hNfcHl`gT@E1ya;o!pprWnP)$xbQ+zSFiCobe+}J(&m*Fz{U+F7S`F>9Cr9(>EoNl_j*QvJYM|pVd<4PsL@ndUm(GnNKJ$_oqck*IcptC))rx{g>b_EJpcET2lr0MBd%k+9dSIJgzh`9^Ll5N''$G+*co$suDT|2#Qu-kJ;zXs*~=tADWZRgiF*?D=r<%1)B(1Fux(4p_aW^WtwHHf^8K5ML_Bz#Zv7N)4WSQ&%{z0xUh1>x0Q-b!iEXE&4)M_te_ELYb!6dU(CG@4D|9~VD-TKPZPqKJ|')).decode().splitlines()]
  BLOCK=('萝莉','幼女','未成年','童颜','少女','学生','偷拍','监控','换脸','强奸','迷奸','乱伦','AI去衣','去衣','私拍流出','私密视频流出','视频泄密')
  DIRECT_PIC=('aliyun.cctv05.com',)
  ANCHORS=('href="/video/',)
  KEY='huang28'
  def getName(self): return '黄色仓库2'
  def init(self,extend=''):
    self.hosts=list(self.HOSTS)
    cls=type(self)
    self.host=self.hosts[0]
    self.UA=('Mozilla/5.0 (Linux; Android 13; SM-S918B) ''AppleWebKit/537.36 (KHTML, like Gecko) ''Chrome/120.0.6099.230 Mobile Safari/537.36')
    self.headers={'User-Agent':self.UA,'Accept':'text/html,application/json,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9'}
    self.REFERER=self.host+'/'
    try:
      if isinstance(extend,dict): extend=extend.get('host','')
      ext=str(extend or '').strip()
      if ext.startswith('{'): ext=json.loads(ext).get('host','')
      if ext.startswith('http'):
        ext=ext.rstrip('/')
        self.hosts=[ext]+[h for h in self.hosts if h!=ext]
        self.host=ext
    except Exception: pass
    try:
      import requests
      with cls._LOCK:
        if cls._SESSION is None: cls._SESSION=requests.Session()
      self.session=cls._SESSION
    except Exception: self.session=None
    try:
      saved=self.getCache(self.KEY+':host')
      if isinstance(saved,str)and saved.startswith('http'):
        saved=saved.rstrip('/')
        if saved not in self.hosts: self.hosts.insert(0,saved)
        else:
          self.hosts.remove(saved)
          self.hosts.insert(0,saved)
        self.host=saved
        self.REFERER=saved+'/'
    except Exception: pass
  def _shell_get(self,key):
    try:
      v=self.getCache(key)
      if isinstance(v,str)and v: return json.loads(v)
    except Exception: pass
    return None
  def _shell_set(self,key,data):
    try: self.setCache(key,json.dumps(data,ensure_ascii=False))
    except Exception: pass
  @staticmethod
  def _cache_key(kind,path,params): return kind+'|'+path+'|'+json.dumps(params or{},sort_keys=True)
  def _order_hosts(self):
    cls=type(self)
    hosts=list(self.hosts)
    good=cls._GOOD
    if good in hosts:
      hosts.remove(good)
      hosts.insert(0,good)
    now=time.time()
    _first,_rest=hosts[:1],hosts[1:]
    _rest.sort(key=lambda h:1 if cls._BAD.get(h,0)>now else 0)
    hosts=_first+_rest
    return hosts
  def _mark_bad(self,host):
    cls=type(self)
    if len(self.hosts)<=1: return
    with cls._LOCK:
      if time.time()-cls._FAIL_AT.get(host,0)<3: return
      cls._FAIL_AT[host]=time.time()
      cls._FAIL[host]=cls._FAIL.get(host,0)+1
      if cls._FAIL[host]>=2:
        cls._BAD[host]=time.time()+45
  def _fetch(self,kind,path,params=None,user=True):
    cls=type(self)
    if user: cls._LAST_USER=time.time()
    if self.session is None: return{}if kind=='api'else ''
    key=self._cache_key(kind,path,params)
    with cls._LOCK: hit=cls._CACHE.get(key)
    if hit and time.time()-hit[0]<1800: return hit[1]
    deadline=time.time()+(7 if user else 3.5)
    read_cap=1.8 if user else 1.1
    hosts=self._order_hosts()
    tried=[]
    _try=hosts[:5]
    if cls._GOOD and _try and _try[0]==cls._GOOD: _try=[_try[0]]+_try
    for _i,host in enumerate(_try):
      remain=deadline-time.time()
      if remain<1.0: break
      tried.append(host)
      try:
        r=self.session.get(host+path,params=params,headers=dict(self.headers,Referer=host+'/'),timeout=((2.0 if _i==0 else 1.2),max(0.8,min(read_cap,remain-0.4))),verify=False)
        data=self._validate(kind,r)
        if data is not None:
          with cls._LOCK:
            cls._GOOD=host
            cls._BAD.pop(host,None);cls._FAIL.pop(host,None)
            cls._CACHE[key]=(time.time(),data)
          self.host=host
          self.REFERER=host+'/'
          if user:
            try: self.setCache(self.KEY+':host',host)
            except Exception: pass
            if kind=='api': self._shell_set(self.KEY+':'+key,data)
          return data
        self._mark_bad(host)
      except Exception:
        self._mark_bad(host)
        continue
    if hit: return hit[1]
    if kind=='api':
      shell=self._shell_get(self.KEY+':'+key)
      if isinstance(shell,dict)and shell.get('list'): return shell
      return{}
    return ''
  def _validate(self,kind,r):
    if r is None or r.status_code!=200: return None
    text=r.text or ''
    if kind=='api':
      if text.strip().startswith('err'): return{'code':1,'list':[],'total':0,'pagecount':1}
      try: data=json.loads(text)
      except Exception: return None
      if isinstance(data,dict)and isinstance(data.get('list'),list)and str(data.get('code'))in('1','None'): return data
      return None
    if len(text)<500: return None
    low=text[:4000].lower()
    for w in('checkpoint','just a moment','cf-challenge','verify you are human','系统安全验证','滑动验证'):
      if w in low: return None
    if self.ANCHORS and not any(a in text for a in self.ANCHORS): return None
    return text
  def _page(self,path,user=True): return self._fetch('html',path,None,user=user)
  def _blocked(self,title):
    low=(title or '').lower()
    return any(w in low for w in self.BLOCK)
  def _pic(self,pic):
    pic=html.unescape((pic or '').strip()).split('@Referer=')[0]
    if pic.startswith('//'): pic='https:'+pic
    if not pic.startswith('http') or 'do=py' in pic: return pic
    try: return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(quote(str(getattr(self,'siteKey','')or'huangsecangku2'),safe=''),quote(pic,safe=''))
    except Exception: return pic+'#v=5@Referer='+(getattr(self,'REFERER','')or self.host+'/')+'@User-Agent='+self.UA
  @staticmethod
  def _pg(pg):
    try: return max(1,int(pg))
    except Exception: return 1
  def homeContent(self,filter=False):
    return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
  def _start_prefetch(self): return
  def playerContent(self,flag,id,vipFlags=None):
    url=re.sub(r'[\s\x00-\x1f]+','',str(id or ''))
    url=url.replace('\\r','').replace('\\n','').replace('\\/','/')
    return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/'})}
  def _pic_candidates(self,url):
    out=[url]
    if url.startswith('https://'): out.append('http://'+url[8:])
    p=urlparse(url)
    src=('ssl:'if p.scheme=='https'else '')+p.netloc+p.path
    for domain in('images.weserv.nl','wsrv.nl'): out.append('https://%s/?url=%s&w=400&output=jpg'%(domain,quote(src,safe='')))
    return out[:1]+out[-2:-1] if len(out)>2 else out
  def _pic_get(self,cand):
    cls=type(self)
    if not cls._PIC_SEM.acquire(timeout=6): raise Exception('pic busy')
    try:
      import requests
      with cls._LOCK:
        if cls._PIC_SESSION is None:
          cls._PIC_SESSION=requests.Session()
          try:
            ad=requests.adapters.HTTPAdapter(pool_connections=4,pool_maxsize=4,max_retries=0)
            cls._PIC_SESSION.mount('http://',ad);cls._PIC_SESSION.mount('https://',ad)
          except Exception: pass
      return cls._PIC_SESSION.get(cand,headers={'User-Agent':getattr(self,'UA',''),'Referer':getattr(self,'REFERER',''),'Accept':'image/jpeg,image/png,image/*'},timeout=(1.5,2.5),verify=False)
    finally: cls._PIC_SEM.release()
  def proxy(self,param):
    try:
      if isinstance(param,str): param=json.loads(param)
      param=param or{}
      url=str(param.get('url','') or '').split('@Referer=')[0]
      if param.get('type')!='img'or not url: return[404,'text/plain',b'',{'Content-Length':'0'}]
      for cand in self._pic_candidates(url):
        try: r=self._pic_get(cand)
        except Exception: continue
        c=r.content or b''
        if c[:3]==b'\xff\xd8\xff': return[200,'image/jpeg',c,{'Content-Length':str(len(c))}]
        if c[:8]==b'\x89PNG\r\n\x1a\n': return[200,'image/png',c,{'Content-Length':str(len(c))}]
        if c[:4]==b'GIF8': return[200,'image/gif',c,{'Content-Length':str(len(c))}]
        if c[:4]==b'RIFF'and c[8:12]==b'WEBP': return[200,'image/webp',c,{'Content-Length':str(len(c))}]
      return[404,'text/plain',b'',{'Content-Length':'0'}]
    except Exception: return[404,'text/plain',b'',{'Content-Length':'0'}]
  localProxy=proxy
  def isVideoFormat(self,url): return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
  def manualVideoCheck(self): return False
  def destroy(self): pass
  def _parse_list(self,page):
    items,seen=[],set()
    pattern=re.compile(r'href="/video/(\d+)/" title="([^"]*)"[\s\S]*?data-original="([^"]+)"')
    for m in pattern.finditer(page or ''):
      vid=m.group(1)
      title=html.unescape(m.group(2)).strip()
      if vid in seen or not title or self._blocked(title): continue
      seen.add(vid)
      pic=html.unescape(m.group(3))
      mm=re.match(r'^(https?://[^/?#]+)([^?#]*)(.*)$',pic,re.S)
      if mm: pic=mm.group(1)+re.sub(r'/+','/',mm.group(2))+mm.group(3)
      items.append({'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic(pic),'vod_remarks':''})
      if len(items)>=24: break
    if len(items)<5:
      #备用镜像模板不同(hsckf/hscki等:data-src/data-fg5-src+aria-label/title),主模板解析0条时兜底
      pat2=re.compile(r'href="/video/(\d+)/"[^>]*?(?:title|aria-label)="([^"]*)"[\s\S]{0,700}?(?:data-src|data-fg5-src|data-original)="(https?://[^"]+)"')
      for m in pat2.finditer(page or ''):
        vid=m.group(1);title=re.sub(r'-\d{10,}$','',html.unescape(m.group(2)).strip())
        if vid in seen or not title or self._blocked(title): continue
        seen.add(vid)
        items.append({'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic(html.unescape(m.group(3))),'vod_remarks':''})
        if len(items)>=24: break
    return items
  def _prefetch_jobs(self): return[('html','/category/%s/1'%tid,None)for tid,_ in self.CLASSES[:6]]
  def homeVideoContent(self):
    items=self._parse_list(self._page('/category/cate170/1'))
    return{'list':items}
  def categoryContent(self,tid,pg=1,filter=False,extend=None):
    pg=self._pg(pg)
    tid=str(tid or '')
    mp={n:c for c,n in self.CLASSES}
    tid=mp.get(tid,tid)
    items=self._parse_list(self._page('/category/%s/%s'%(tid,pg)))
    return{'list':items,'page':pg,'pagecount':pg+1 if len(items)>=10 else pg,'limit':24,'total':(pg+1)*(len(items)or 24)}
  def detailContent(self,ids):
    raw=str(ids[0]if isinstance(ids,(list,tuple))else ids)
    m=re.search(r'(\d+)',raw)
    vid=m.group(1)if m else raw
    page=self._page('/video/%s/'%vid)
    if not page: return{'list':[]}
    tm=re.search(r'<title>([^<]+)</title>',page)
    title=html.unescape(tm.group(1)).strip()if tm else ''
    title=re.sub(r'\s*-\s*黄色仓库\s*$','',title)
    if self._blocked(title): return{'list':[]}
    pm=re.search(r'property="og:image" content="([^"]+)"',page)
    play=''
    mm=re.search(r'id="article-videos"[\s\S]*?data-url="([^"]+)"[^>]*'r'data-cdnlin[ek]="([^"]+)"',page)
    if mm:
      u=html.unescape(mm.group(1))
      play=u if u.startswith('http')else mm.group(2).rstrip('/')+u
    if not play:
      #备用镜像模板无article-videos,页内JSON含转义m3u8直链兜底
      m3=re.search(r"https?:\?/\?/[^\x22'<>\s]+\.m3u8[^\x22'<>\s]*",page)
      if m3: play=html.unescape(m3.group(0)).replace('\\/','/')
      if not play:
        rp=re.search(r'"rawPath":"([^"]+\.m3u8)"',page)
        if rp:
          _path=html.unescape(rp.group(1)).replace('\\/','/')
          _cdn=re.search(r'"posterImg":"https?:[^"]*?([a-z0-9][a-z0-9.\-]*\.[a-z]{2,})',page)
          if _cdn and _path.startswith('/'): play='https://'+_cdn.group(1)+_path
    return{'list':[{'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic(pm.group(1))if pm else '','type_name':'黄色仓库2','vod_content':'','vod_play_from':'黄色仓库2','vod_play_url':('正片$'+play)if play else ''}]}
  def searchContent(self,key,quick=False,pg=1):
    pg=self._pg(pg)
    if self._blocked(str(key)): return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
    items=self._parse_list(self._page('/search/%s/%s'%(quote(str(key)),pg)))
    return{'list':items,'page':pg,'pagecount':pg,'limit':24,'total':len(items)}
