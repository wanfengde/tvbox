# 黄色仓库 v11 瘦身(2026-12-21): 逻辑/镜像/封面链/过滤不变,预取只预首屏6类+20s预算 封面改直连原图+@Referer后缀,proxy仅兜底(候选直连优先)
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote,urlparse
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
  _CACHE={}
  _GOOD=''
  _BAD={}
  _SESSION=None
  _LOCK=threading.Lock()
  _PREFETCHED=False
  _LAST_USER=0.0
  HOSTS=('https://hsck123.25img.com','https://hsck123.com','https://www.hsck123.com')
  CLASSES=[('ycgc','国产新片'),('gcjp','國產舊篇'),('wz','无码中文字幕'),('yz','有码中文字幕'),('rw','日本无码'),('ry','日本有码'),('qp','骑兵破解'),('gc','国产视频'),('om','欧美高清'),('dm','动漫剧情'),]
  BLOCK=('萝莉','幼女','未成年','童颜','少女','学生','偷拍','监控','换脸','强奸','迷奸','乱伦','AI去衣','去衣','私拍流出','私密视频流出','视频泄密')
  DIRECT_PIC=('aliyun.cctv05.com',)
  ANCHORS=('?type=','/view/?id=')
  KEY='huang8'
  def getName(self): return '黄色仓库'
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
    hosts.sort(key=lambda h:1 if cls._BAD.get(h,0)>now else 0)
    return hosts
  def _mark_bad(self,host):
    cls=type(self)
    if len(self.hosts)<=1: return
    with cls._LOCK:
      cls._BAD[host]=time.time()+60
      if cls._GOOD==host: cls._GOOD=''
  def _fetch(self,kind,path,params=None,user=True):
    cls=type(self)
    if user: cls._LAST_USER=time.time()
    if self.session is None: return{}if kind=='api'else ''
    key=self._cache_key(kind,path,params)
    with cls._LOCK: hit=cls._CACHE.get(key)
    if hit and time.time()-hit[0]<1800: return hit[1]
    deadline=time.time()+(6 if user else 3.5)
    read_cap=2.5 if user else 1.5
    hosts=self._order_hosts()
    tried=[]
    for host in hosts[:3]:
      remain=deadline-time.time()
      if remain<1.0: break
      tried.append(host)
      try:
        r=self.session.get(host+path,params=params,headers=dict(self.headers,Referer=host+'/'),timeout=(1.0,max(0.8,min(read_cap,remain-0.4))),verify=False)
        data=self._validate(kind,r)
        if data is not None:
          with cls._LOCK:
            cls._GOOD=host
            cls._BAD.pop(host,None)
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
    pic=html.unescape((pic or '').strip())
    if pic.startswith('//'): pic='https:'+pic
    if not pic.startswith('http')or '@Referer='in pic: return pic
    return pic+'@Referer='+(getattr(self,'REFERER','')or self.host+'/')
  @staticmethod
  def _pg(pg):
    try: return max(1,int(pg))
    except Exception: return 1
  def homeContent(self,filter=False):
    self._start_prefetch()
    return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
  def _start_prefetch(self):
    cls=type(self)
    with cls._LOCK:
      if cls._PREFETCHED or self.session is None: return
      cls._PREFETCHED=True
    jobs=self._prefetch_jobs()
    if not jobs: return
    def run():
      fails=0
      end=time.time()+20
      for kind,path,params in jobs:
        if fails>=3: break
        key=self._cache_key(kind,path,params)
        with cls._LOCK: hit=cls._CACHE.get(key)
        if hit and time.time()-hit[0]<1800: continue
        while time.time()-cls._LAST_USER<2.0:
          if time.time()>end: return
          time.sleep(0.2)
        data=self._fetch(kind,path,params,user=False)
        fails=fails+1 if not data else 0
        time.sleep(0.15)
    try: threading.Thread(target=run,daemon=True).start()
    except Exception: pass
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
    return out
  def proxy(self,param):
    try:
      if isinstance(param,str): param=json.loads(param)
      param=param or{}
      url=param.get('url','')
      if param.get('type')!='img'or not url: return[404,'text/plain','',{}]
      import requests
      getter=self.session.get if self.session else requests.get
      for cand in self._pic_candidates(url):
        try: r=getter(cand,headers={'User-Agent':self.UA,'Referer':self.REFERER,'Accept':'image/jpeg,image/png,image/*'},timeout=(1.2,3.0),verify=False)
        except Exception: continue
        c=r.content or b''
        if c[:3]==b'\xff\xd8\xff': return[200,'image/jpeg',c,{}]
        if c[:8]==b'\x89PNG\r\n\x1a\n': return[200,'image/png',c,{}]
        if c[:4]==b'GIF8': return[200,'image/gif',c,{}]
        if c[:4]==b'RIFF'and c[8:12]==b'WEBP': return[200,'image/webp',c,{}]
      return[404,'text/plain','',{}]
    except Exception: return[404,'text/plain','',{}]
  localProxy=proxy
  def isVideoFormat(self,url): return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
  def manualVideoCheck(self): return False
  def destroy(self): pass
  @staticmethod
  def _clean(text): return html.unescape(re.sub(r'<[^>]+>','',text or '')).strip()
  def _parse_list(self,page):
    items,seen=[],set()
    pattern=re.compile(r'stui-vodlist__thumb[^>]*href="/view/\?id=([A-Za-z0-9]+)"'r'[^>]*title="([^"]*)"[^>]*data-original="([^"]*)"')
    for m in pattern.finditer(page or ''):
      vid,title=m.group(1),self._clean(m.group(2))
      if vid in seen or not title or self._blocked(title): continue
      seen.add(vid)
      items.append({'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic(m.group(3)),'vod_remarks':''})
      if len(items)>=24: break
    return items
  def _prefetch_jobs(self): return[('html','/?type=%s&p=1'%tid,None)for tid,_ in self.CLASSES[:6]]
  def homeVideoContent(self):
    items=self._parse_list(self._page('/?type=ycgc&p=1'))
    self._start_prefetch()
    return{'list':items}
  def categoryContent(self,tid,pg=1,filter=False,extend=None):
    pg=self._pg(pg)
    tid=str(tid or '')
    mp={n:c for c,n in self.CLASSES}
    tid=mp.get(tid,tid)
    page=self._page('/?type=%s&p=%s'%(tid,pg))
    items=self._parse_list(page)
    m=re.search(r'totalPages:\s*(\d+)',page or '')
    pagecount=int(m.group(1))if m else pg
    return{'list':items,'page':pg,'pagecount':pagecount,'limit':24,'total':pagecount*(len(items)or 24)}
  def detailContent(self,ids):
    raw=str(ids[0]if isinstance(ids,(list,tuple))else ids)
    m=re.search(r'id=([A-Za-z0-9]+)',raw)or re.search(r'([A-Za-z0-9]+)',raw)
    vid=m.group(1)if m else raw
    page=self._page('/view/?id=%s'%vid)
    if not page: return{'list':[]}
    tm=re.search(r'<title>(.*?)</title>',page,re.S)
    title=self._clean(tm.group(1)).split(' - ')[0].strip()if tm else ''
    if self._blocked(title): return{'list':[]}
    pm=re.search(r'video_img"\s+alt="([^"]+)"',page)
    vm=re.search(r'<video[^>]*\ssrc="(https?://[^"]+\.m3u8[^"]*)"',page)
    play=html.unescape(vm.group(1))if vm else ''
    if not play:
      mm=re.search(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',page)
      play=html.unescape(mm.group(1))if mm else ''
    return{'list':[{'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic(pm.group(1))if pm else '','type_name':'黄色仓库','vod_content':'','vod_play_from':'黄色仓库','vod_play_url':('播放$'+play)if play else ''}]}
  def searchContent(self,key,quick=False,pg=1):
    pg=self._pg(pg)
    if self._blocked(str(key)): return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
    page=self._page('/?p=%s&search2=ndafeoafa&search=%s'%(pg,quote(str(key))))
    items=self._parse_list(page)
    return{'list':items,'page':pg,'pagecount':pg,'limit':24,'total':len(items)}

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
