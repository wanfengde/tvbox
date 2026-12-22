# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# 排查组D修复(2026-12-22): 删预取/后台线程;两击才拉黑45s;好域名钉首位并第一重试;封面proxyUrl({'type':'img','url':pic})+独立封面池(3并发限流);播放parse0无探测;页面超时收紧/最多5镜像。
# 91 v12 瘦身(2026-12-21): 逻辑/镜像/封面链/过滤不变,预取只预首屏6类+20s预算 封面改直连原图+@Referer后缀,proxy仅兜底(候选直连优先)
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote,unquote,urljoin,urlparse
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
  _CACHE={}
  _LIST_META={}  #viewkey->(title,raw_pic) 详情登录墙无poster时兜底封面/标题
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
  _BUSY=0
  HOSTS=('https://www.sp2026.com','https://sp2026.com','https://91porn.com','https://www.91porn.com','https://91porn.space','https://91porn.video')  #space/video实测读超时6s置末,防串行烧时限;不撤
  CLASSES=[('rf','最新'),('hot','当前最热'),('top','本月最热'),('ori','91原创'),('hd','高清'),('long','长视频'),('mf','本月收藏'),('md','收藏最多'),('rp','最近加精'),('tf','每月最热')]
  BLOCK=('萝莉','幼女','未成年','童颜','少女','学生','偷拍','监控','换脸','强奸','迷奸','乱伦','AI去衣','去衣','私拍流出','视频泄密')
  ANCHORS=('view_video','strencode2')
  NAME='91'
  UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
  def getName(self): return self.NAME
  def init(self,extend=''):
    self.hosts=list(self.HOSTS)
    self.host=self.hosts[0]
    self.headers={'User-Agent':self.UA,'Accept':'text/html,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9,en;q=0.8'}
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
      with type(self)._LOCK:
        if type(self)._SESSION is None:
          type(self)._SESSION=requests.Session()
          try:
            ad=requests.adapters.HTTPAdapter(pool_connections=2,pool_maxsize=4,max_retries=0)
            type(self)._SESSION.mount('http://',ad);type(self)._SESSION.mount('https://',ad)
          except Exception: pass
      self.session=type(self)._SESSION
    except Exception: self.session=None
  def _mark_bad(self,host):
    cls=type(self)
    if len(self.hosts)<=1: return
    with cls._LOCK:
      if time.time()-cls._FAIL_AT.get(host,0)<3: return
      cls._FAIL_AT[host]=time.time()
      cls._FAIL[host]=cls._FAIL.get(host,0)+1
      if cls._FAIL[host]>=2:
        cls._BAD[host]=time.time()+45
  def _fetch(self,path,user=True,referer_path=None):
    cls=type(self)
    if user:
      with cls._LOCK:
        cls._BUSY+=1
        cls._LAST_USER=time.time()
      try: return self._fetch_inner(path,user,referer_path)
      finally:
        with cls._LOCK:
          cls._BUSY=max(0,cls._BUSY-1)
          cls._LAST_USER=time.time()
    return self._fetch_inner(path,user,referer_path)
  def _fetch_inner(self,path,user=True,referer_path=None):
    cls=type(self)
    if self.session is None: return ''
    if path.startswith('http'):
      p=urlparse(path)
      path=(p.path or '/')+(('?'+p.query)if p.query else '')
    path='/'+path.lstrip('/')
    with cls._LOCK: hit=cls._CACHE.get(path)
    if hit and time.time()-hit[0]<1800: return hit[1]
    hosts=list(self.hosts)
    if cls._GOOD in hosts:
      hosts.remove(cls._GOOD)
      hosts.insert(0,cls._GOOD)
    now=time.time()
    _first,_rest=hosts[:1],hosts[1:]
    _rest.sort(key=lambda h:1 if cls._BAD.get(h,0)>now else 0)
    hosts=_first+_rest
    deadline=time.time()+(7 if user else 3.5)
    read_cap=1.8 if user else 1.1
    _try=hosts[:5]
    if cls._GOOD and _try and _try[0]==cls._GOOD: _try=[_try[0]]+_try
    for _i,host in enumerate(_try):
      remain=deadline-time.time()
      if remain<1.0: break
      try:
        r=self.session.get(host+path,headers=dict(self.headers,Referer=host+(referer_path or '/'),Origin=host),timeout=((2.0 if _i==0 else 1.2),max(0.8,min(read_cap,remain-0.5))),verify=False)
        r.encoding='utf-8'
        text=r.text or ''
        low=text[:4000].lower()
        if r.status_code==200 and len(text)>500 and any(a in text for a in self.ANCHORS)and 'just a moment'not in low and 'cf-challenge'not in low and 'checkpoint'not in low:
          with cls._LOCK:
            cls._GOOD=host
            cls._BAD.pop(host,None);cls._FAIL.pop(host,None)
            cls._CACHE[path]=(time.time(),text)
          self.host=host
          self.REFERER=host+'/'
          return text
        self._mark_bad(host)
      except Exception:
        self._mark_bad(host)
    return hit[1]if hit else ''
  def _blocked(self,title):
    low=(title or '').lower()
    return any(w.lower()in low for w in self.BLOCK)
  @staticmethod
  def _clean(text):
    t=re.sub(r'<[^>]+>','',text or '')
    return re.sub(r'\s+',' ',html.unescape(html.unescape(t))).strip()
  @staticmethod
  def _pg(pg):
    try: return max(1,int(pg))
    except Exception: return 1
  def _weserv(self,pic,domain='images.weserv.nl'):
    pic=html.unescape((pic or '').strip())
    if pic.startswith('//'): pic='https:'+pic
    if not pic.startswith('http')or 'images.weserv.nl'in pic: return pic
    host_path=pic.split('://',1)[1].split('?',1)[0]
    return 'https://%s/?url=ssl:'%domain+host_path+'&w=480'
  def homeContent(self,filter=False):
    return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
  def _start_prefetch(self): return
  def categoryContent(self,tid,pg=1,filter=False,extend=None):
    pg=self._pg(pg)
    tid=str(tid or self.CLASSES[0][0])
    mp={n:c for c,n in self.CLASSES}
    tid=mp.get(tid,tid)
    page=self._fetch(self._cat_path(tid,pg))
    items=self._parse_list(page)
    pagecount=self._pagecount(page,tid,pg,items)
    return{'page':pg,'pagecount':pagecount,'limit':24,'total':pagecount*(len(items)or 20),'list':items}
  def searchContent(self,key,quick=False,pg=1):
    pg=self._pg(pg)
    if self._blocked(str(key)): return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
    items=self._parse_list(self._fetch(self._search_path(str(key),pg)))
    return{'page':pg,'pagecount':pg+1 if items else pg,'limit':24,'total':len(items),'list':items}
  def playerContent(self,flag,id,vipFlags=None):
    url=re.sub(r'[\s\x00-\x1f]+','',str(id or '')).replace('\\r','').replace('\\n','').replace('\\/','/')
    return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/'})}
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
        try:
          r=self._pic_get(cand)
          c=r.content or b''
          if c[:3]==b'\xff\xd8\xff': return[200,'image/jpeg',c,{'Content-Length':str(len(c))}]
          if c[:8]==b'\x89PNG\r\n\x1a\n': return[200,'image/png',c,{'Content-Length':str(len(c))}]
          if c[:4]==b'GIF8': return[200,'image/gif',c,{'Content-Length':str(len(c))}]
          if c[:4]==b'RIFF'and c[8:12]==b'WEBP': return[200,'image/webp',c,{'Content-Length':str(len(c))}]
        except Exception: continue
      return[404,'text/plain',b'',{'Content-Length':'0'}]
    except Exception: return[404,'text/plain',b'',{'Content-Length':'0'}]
  localProxy=proxy
  def _pic_candidates(self,url):
    out=[url]
    if url.startswith('https://'): out.append('http://'+url[8:])
    out+=[self._weserv(url),self._weserv(url,'wsrv.nl')]
    return out[:1]+out[-2:-1] if len(out)>2 else out
  def isVideoFormat(self,url): return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
  def manualVideoCheck(self): return False
  def destroy(self): pass
  def _cat_path(self,tid,pg): return '/v.php?category=%s&viewtype=basic&page=%s'%(tid,pg)
  def _search_path(self,key,pg): return '/search_result.php?search_id=%s&page=%s'%(quote(key),pg)
  def _pagecount(self,page,tid,pg,items):
    pages=[int(x)for x in re.findall(r'category=%s(?:&amp;|&)viewtype=basic(?:&amp;|&)page=(\d+)'%re.escape(tid),page)]
    pc=max(pages)if pages else pg
    if pc<=pg and len(items)>=20: pc=pg+1
    return pc
  def _pic(self,pic):
    pic=html.unescape((pic or '').strip()).split('@Referer=')[0]
    if pic.startswith('//'): pic='https:'+pic
    if not pic.startswith('http') or 'do=py' in pic: return pic
    try: return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(quote(str(getattr(self,'siteKey','')or'91'),safe=''),quote(pic,safe=''))
    except Exception: return pic+'#v=5@Referer='+(getattr(self,'REFERER','')or self.host+'/')+'@User-Agent='+self.UA
  def _parse_list(self,page_html):
    items,seen=[],set()
    for block in re.split(r'<article class="vitem',page_html or '')[1:]:
      if 'col-lg-8' in block[:0]: pass
      m=re.search(r'href="((?:https?://[^"/]+)?/?view_video(?:_hd)?\.php\?[^"]*?viewkey=([a-zA-Z0-9]+)[^"]*)"[\s\S]*?id="playvthumb_(\d+)"[\s\S]*?<img[^>]+src="([^"]+/thumb/(\d+)\.jpg)"[\s\S]*?<span class="duration">([^<]*)</span>[\s\S]*?(?:<bdi>([\s\S]*?)</bdi>|<span class="video-title[^"]*">([\s\S]*?)</span>)',block)
      if not m: continue
      href,vid=m.group(1),m.group(2)
      if m.group(3)!=m.group(5): continue
      title=self._clean(m.group(7)or m.group(8))
      if vid in seen or not title or self._blocked(title): continue
      seen.add(vid)
      if href.startswith('/'): href=self.host+'/'+href.lstrip('/')
      type(self)._LIST_META[vid]=(title,m.group(4))
      items.append({'vod_id':html.unescape(href),'vod_name':title[:80],'vod_pic':self._pic(m.group(4)),'vod_remarks':m.group(6).strip()})
      if len(items)>=24: break
    return items
  def homeVideoContent(self):
    items=self._parse_list(self._fetch(self._cat_path('top',1)))
    return{'list':items}
  def detailContent(self,ids):
    vid=str(ids[0]if isinstance(ids,(list,tuple))else ids)
    #实测:列表href带&page=1&c=<令牌>进详情触发登录墙(无strencode/无poster);只留viewkey(+hd标记)游客可播旧视频
    _vk=re.search(r'viewkey=([a-zA-Z0-9]+)',vid) or re.search(r'([a-f0-9]{16,})',vid)
    _hd='view_video_hd' in vid
    url='%s/view_video%s.php?viewkey=%s'%(self.host,'_hd'if _hd else'',_vk.group(1)if _vk else vid)
    _meta=type(self)._LIST_META.get(_vk.group(1))if _vk else None
    page=self._fetch(url,referer_path='/v.php?category=rf&viewtype=basic&page=1')
    if not page: return{'list':[]}
    title=''
    tm=re.search(r'<h4[^>]*class="login_register_header"[^>]*>'r'(.*?)</h4>',page,re.S)
    if tm: title=self._clean(tm.group(1))
    if not title or title.startswith('视频信息'):
      tm=re.search(r'property="og:title"\s+content="([^"]+)"',page)
      title=self._clean(tm.group(1))if tm else ''
    if not title:
      tm=re.search(r'<title>(.*?)</title>',page,re.S)
      title=self._clean(tm.group(1))if tm else '91'
      if title in('91porn',''): title='91'
    if self._blocked(title): return{'list':[]}
    pm=re.search(r'poster="([^"]+)"',page)or re.search(r'property="og:image"\s+content="([^"]+)"',page)
    _raw_pic=pm.group(1)if pm else(_meta[1]if _meta else '')
    if (not title or title=='91')and _meta: title=_meta[0]
    urls,seen=[],set()
    for m in re.finditer(r'strencode2\("([^"]+)"\)',page):
      try: dec=unquote(m.group(1))
      except Exception: continue
      sm=re.search(r"src='([^']+)'",dec)
      if sm and sm.group(1)not in seen:
        seen.add(sm.group(1))
        urls.append(sm.group(1))
    if not urls:
      for m in re.finditer(r'<source[^>]+src="([^"]+)"',page):
        u=html.unescape(m.group(1))
        if u not in seen:
          seen.add(u)
          urls.append(u)
    eps=['%s$%s'%('播放'if i==1 else '播放%d'%i,u)for i,u in enumerate(urls,1)]
    remarks=''
    if not eps:
      if '仅限登录'in page: remarks='最新视频需登录，游客可看10天前视频'
      elif 'view_video_hd'in url: remarks='高清视频游客无播放，需登录'
      else: remarks='游客暂无播放'
    return{'list':[{'vod_id':url,'vod_name':title[:100],'vod_pic':self._pic(_raw_pic)if _raw_pic else '','type_name':'91','vod_remarks':remarks,'vod_play_from':'91','vod_play_url':'#'.join(eps)}]}
