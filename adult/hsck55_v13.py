# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# 黄色仓库3域名更新:入口301现行444.019hsck.cc/111.2hck.cc置首(2026-12-22实测API通)。
# 排查组D修复(2026-12-22): 删预取/后台线程;两击才拉黑45s;好域名钉首位并第一重试;封面proxyUrl({'type':'img','url':pic})+独立封面池(3并发限流);播放parse0无探测;页面超时收紧/最多5镜像。
# 黄色仓库3 v12 瘦身(2026-12-21): 逻辑/镜像/封面链/过滤不变,预取只预首屏6类+20s预算 封面改直连原图+@Referer后缀,proxy仅兜底(候选直连优先)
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
  _FAIL={}
  _FAIL_AT={}
  _PIC_SESSION=None
  _PIC_SEM=threading.BoundedSemaphore(4)
  _SESSION=None
  _LOCK=threading.Lock()
  _PREFETCHED=False
  _LAST_USER=0.0
  _RESOLVED=''
  HOSTS=('https://222.020hsck.cc','https://333.2hck.cc','https://444.019hsck.cc','https://111.2hck.cc','https://333.019hsck.cc','https://222.019hsck.cc')  #2026-12-22实测旧域名301->222.020hsck.cc/333.2hck.cc,新域名置首直连API~0.7s,旧域名保留兜底
  CLASSES=[('1','日韩AV'),('2','国产系列'),('3','欧美'),('4','成人动漫'),('8','无码中文字幕'),('9','有码中文字幕'),('10','日本无码'),('7','日本有码'),('26','骑兵破解'),('15','国产视频'),('21','欧美高清'),('22','动漫剧情'),]
  BLOCK=('萝莉','幼女','未成年','学生','少女','校园','偷拍','强奸','乱伦','迷奸','初中','高中','校服','海角')
  DIRECT_PIC=('aliyun.cctv05.com',)
  ANCHORS=()
  ENTRIES=('https://55ck.net','https://hsck.pw','https://63ck.net','https://68ck.net','https://hsck.tv')
  KEY='hsck559'
  def getName(self): return '黄色仓库3'
  def init(self,extend=''):
    self.hosts=list(self.HOSTS)
    cls=type(self)
    if cls._RESOLVED and cls._RESOLVED not in self.hosts: self.hosts.insert(0,cls._RESOLVED)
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
        if saved in self.hosts:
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
    if cls._RESOLVED and cls._RESOLVED not in hosts: hosts.insert(0,cls._RESOLVED)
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
    if self.ENTRIES and deadline-time.time()>1.8:
      new_host=self._resolve_entry(deadline)
      if new_host and new_host not in tried:
        try:
          r=self.session.get(new_host+path,params=params,headers=dict(self.headers,Referer=new_host+'/'),timeout=(2.0,max(0.8,deadline-time.time()-0.4)),verify=False)
          data=self._validate(kind,r)
          if data is not None:
            with cls._LOCK:
              cls._GOOD=new_host;cls._BAD.pop(new_host,None);cls._FAIL.pop(new_host,None)
              cls._CACHE[key]=(time.time(),data)
            self.host=new_host
            self.REFERER=new_host+'/'
            try: self.setCache(self.KEY+':host',new_host)
            except Exception: pass
            return data
        except Exception: pass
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
  def _resolve_entry(self,deadline=None):
    cls=type(self)
    for entry in self.ENTRIES:
      remain=(deadline-time.time())if deadline else 3
      if remain<1.2: break
      try:
        r=self.session.get(entry+'/',headers=self.headers,timeout=(2.0,max(0.8,min(3.0,remain-0.8))),verify=False,allow_redirects=False)
        loc=r.headers.get('Location','')or ''
        if not loc:
          m=re.search(r'https?://[a-z0-9.\-]+\.(?:\d{3}hsck|2hck)\.cc',r.text or '')
          loc=m.group(0)if m else ''
        p=urlparse(loc)
        if p.scheme and p.netloc and all(urlparse(e).netloc not in p.netloc for e in self.ENTRIES):
          host='%s://%s'%(p.scheme,p.netloc)
          with cls._LOCK: cls._RESOLVED=host
          return host
      except Exception: continue
    return ''
  def _resolve_entry_async(self): return
  def _api(self,params,user=True): return self._fetch('api','/api.php/provide/vod/',params,user=user)
  def _blocked(self,title):
    low=(title or '').lower()
    return any(w in low for w in self.BLOCK)
  def _pic(self,pic):
    pic=html.unescape((pic or '').strip()).split('@Referer=')[0]
    if pic.startswith('//'): pic='https:'+pic
    if not pic.startswith('http') or 'do=py' in pic: return pic
    try: return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(quote(str(getattr(self,'siteKey','')or'黄色仓库3'),safe=''),quote(pic,safe=''))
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
  AC='detail'
  def _items(self,data):
    items=[]
    for v in(data.get('list')or[]):
      title=html.unescape(str(v.get('vod_name')or '')).strip()
      if not title or self._blocked(title): continue
      items.append({'vod_id':str(v.get('vod_id')or ''),'vod_name':title[:100],'vod_pic':self._pic(v.get('vod_pic')),'vod_remarks':str(v.get('vod_remarks')or ''),})
      if len(items)>=24: break
    return items
  def _prefetch_jobs(self): return[('api','/api.php/provide/vod/',{'ac':self.AC,'t':tid,'pg':1})for tid in['8','9','10','7','26','15']]
  def homeVideoContent(self):
    items=self._items(self._api({'ac':self.AC,'pg':1}))
    return{'list':items}
  def categoryContent(self,tid,pg=1,filter=False,extend=None):
    pg=self._pg(pg)
    tid=str(tid or '')
    mp={n:c for c,n in self.CLASSES}
    tid=mp.get(tid,tid)
    subs=self.PARENT_SUBS.get(tid)
    if subs:
      merged,seen,total,pagecount=[],set(),0,pg
      #父类合并子分类:用户触发的有限并发(<=4,同站API),非后台预取;串行4x~0.8s拖慢首分类
      from concurrent.futures import ThreadPoolExecutor
      with ThreadPoolExecutor(max_workers=min(4,len(subs))) as _ex:
        _datas=list(_ex.map(lambda sub:self._api({'ac':self.AC,'t':sub,'pg':pg}),subs))
      for sub,data in zip(subs,_datas):
        total+=int(data.get('total')or 0)
        pagecount=max(pagecount,int(data.get('pagecount')or pg))
        for it in self._items(data):
          if it['vod_id']not in seen:
            seen.add(it['vod_id'])
            merged.append(it)
      return{'page':pg,'pagecount':pagecount,'limit':24,'total':total,'list':merged[:24]}
    data=self._api({'ac':self.AC,'t':tid,'pg':pg})
    items=self._items(data)
    return{'page':pg,'pagecount':int(data.get('pagecount')or pg),'limit':24,'total':int(data.get('total')or len(items)),'list':items}
  def searchContent(self,key,quick=False,pg=1):
    pg=self._pg(pg)
    if self._blocked(str(key)): return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
    data=self._api({'ac':self.AC,'wd':str(key),'pg':pg})
    items=self._items(data)
    return{'page':pg,'pagecount':int(data.get('pagecount')or pg),'limit':24,'total':int(data.get('total')or len(items)),'list':items}
  def _play_eps(self,play_url):
    lines=[]
    for line in str(play_url or '').split('$$$'):
      eps,seen=[],set()
      for part in line.split('#'):
        part=part.strip()
        if not part: continue
        if '$'in part: name,url=part.split('$',1)
        elif part.startswith('http'): name,url='播放',part
        else: continue
        name,url=name.strip()or '播放',url.strip()
        if not url.startswith('http')or url in seen: continue
        if self._blocked(name)or '广告'in name or '推广'in name: continue
        seen.add(url)
        eps.append('%s$%s'%(name,url))
      if eps: lines.append('#'.join(eps))
    return '$$$'.join(lines)
  def detailContent(self,ids):
    vid=ids[0]if isinstance(ids,(list,tuple))else ids
    vid=str(vid or '').strip()
    data=self._api({'ac':'detail','ids':vid})
    lst=data.get('list')or[]
    if not lst: return{'list':[]}
    v=lst[0]
    title=html.unescape(str(v.get('vod_name')or '')).strip()
    if self._blocked(title): return{'list':[]}
    return{'list':[{'vod_id':str(v.get('vod_id')or vid),'vod_name':title[:100],'vod_pic':self._pic(v.get('vod_pic')),'type_name':str(v.get('type_name')or ''),'vod_content':re.sub(r'<[^>]+>','',str(v.get('vod_content')or ''))[:500],'vod_play_from':str(v.get('vod_play_from')or '黄色仓库3'),'vod_play_url':self._play_eps(v.get('vod_play_url')),}]}
  PARENT_SUBS={'1':['7','8','9','10'],'2':['15','26'],'3':['21'],'4':['22']}
