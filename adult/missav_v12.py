# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# missav v12修复:删预取线程(home秒回);两击拉黑45s不清好域名、好域名第一重试(拉黑期内除外);connect>=2s;封面走proxyUrl({'type':'img','url':pic})+localProxy,原图优先/weserv兜底/总时限4.5s/字节缓存;页面封面分池限流;播放parse:0无CDN探活(CDN未实测)。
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
 _GOOD=''
 _BAD={}
 _SESSION=None
 _LOCK=threading.Lock()
 _STRIKES={}
 _IMG_CACHE={}
 _PAGE_SEM=threading.BoundedSemaphore(2)
 _IMG_SEM=threading.BoundedSemaphore(4)
 HOSTS=('https://missav.world','https://missav.media','https://missav.surf','https://missav.bar','https://missav.click','https://missav.mrst.one')
 CLASSES=[('new','最近更新'),('release','新作上市'),('chinese-subtitle','中文字幕'),('uncensored-leak','无码流出'),('today-hot','今日热门'),('weekly-hot','本週热门'),('monthly-hot','本月热门'),('fc2','FC2'),('siro','SIRO'),('luxu','LUXU'),('gana','GANA'),('scute','S-CUTE'),('ara','ARA'),('heyzo','HEYZO'),('tokyohot','东京热'),('1pondo','一本道'),('10musume','10musume'),('gachinco','Gachinco'),('xxxav','XXX-AV'),('marriedslash','人妻斩'),('naughty4610','顽皮4610'),('naughty0930','顽皮0930'),('madou','麻豆传媒'),('twav','TWAV'),('furuke','Furuke'),('klive','韩国直播'),('clive','中国直播')]
 CLASSES+=[('maan','PRESTIGE'),('caribbeancom','Caribbeancom'),('caribbeancompr','Caribbeancompr'),('pacopacomama','pacopacomama')]
 CLASSES+=[('genres/'+n,n)for n in 'VR|高清|独家|中出|单体作品|巨乳|人妻|熟女|素人|口交|多人运动|骑乘|痴女|薄格|4小时以上|潮吹|苗条|自拍|乳交|合集|美乳|NTR|恋物癖|企划|4K|淫乱|颜射|搭讪|剧情|自慰|手淫|姐姐|纪录片'.split('|')]
 BLOCK=('萝莉','幼女','未成年','童颜','少女','学生','偷拍','监控','换脸','强奸','迷奸','乱伦','AI去衣','去衣','私拍流出','视频泄密')
 ANCHORS=('MissAV',)
 NAME='MissAV'
 UA='Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36'
 def getName(self):
  return self.NAME
 def init(self,extend=''):
  self.hosts=list(self.HOSTS)
  self.host=self.hosts[0]
  self.headers={'User-Agent':self.UA,'Accept':'text/html,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9,en;q=0.8'}
  self.REFERER=self.host+'/'
  try:
   if isinstance(extend,dict):
    extend=extend.get('host','')
   ext=str(extend or '').strip()
   if ext.startswith('{'):
    ext=json.loads(ext).get('host','')
   if ext.startswith('http'):
    ext=ext.rstrip('/')
    self.hosts=[ext]+[h for h in self.hosts if h!=ext]
    self.host=ext
  except Exception:
   pass
  try:
   import requests
   with type(self)._LOCK:
    if type(self)._SESSION is None:
     type(self)._SESSION=requests.Session()
   self.session=type(self)._SESSION
  except Exception:
   self.session=None
 def _fetch(self,path,user=True,referer_path=None):
  return self._fetch_inner(path,user,referer_path)
 def _fetch_inner(self,path,user=True,referer_path=None):
  cls=type(self)
  if self.session is None:
   return ''
  if path.startswith('http'):
   p=urlparse(path)
   path=(p.path or '/')+(('?'+p.query)if p.query else '')
  path='/'+path.lstrip('/')
  with cls._LOCK:
   hit=cls._CACHE.get(path)
  if hit and time.time()-hit[0]<1800:
   return hit[1]
  now=time.time();hosts=list(self.hosts)
  good=[cls._GOOD]if cls._GOOD in hosts and cls._BAD.get(cls._GOOD,0)<=now else[]
  rest=[h for h in hosts if h not in good and cls._BAD.get(h,0)<=now]
  banned=[h for h in hosts if h not in good and h not in rest]
  hosts=good+rest+banned  #好域名第一重试;两击拉黑45s内暂避,期满恢复第一;永不清好域名
  deadline=time.time()+(9 if user else 3.5)
  if not cls._PAGE_SEM.acquire(timeout=4):
   return hit[1]if hit else ''
  try:
   for i,host in enumerate(hosts[:8]):
    remain=deadline-time.time()
    if remain<1.2:
     break
    read_cap=3.5 if i==0 else 2.2
    try:
     r=self.session.get(host+path,headers=dict(self.headers,Referer=host+(referer_path or '/'),Origin=host),timeout=(2.0,max(0.8,min(read_cap,remain-0.5))),verify=False)
     r.encoding='utf-8'
     text=r.text or ''
     low=text[:4000].lower()
     if r.status_code==200 and len(text)>500 and any(a in text for a in self.ANCHORS)and 'just a moment' not in low and 'cf-challenge' not in low and 'checkpoint' not in low:
      with cls._LOCK:
       cls._GOOD=host
       cls._BAD.pop(host,None)
       cls._STRIKES.pop(host,None)
       cls._CACHE[path]=(time.time(),text)
      self.host=host
      self.REFERER=host+'/'
      return text
     raise ValueError('bad page')
    except Exception:
     with cls._LOCK:
      cls._STRIKES[host]=cls._STRIKES.get(host,0)+1
      if cls._STRIKES[host]>=2:
       cls._BAD[host]=time.time()+45
       cls._STRIKES[host]=0
  finally:
   cls._PAGE_SEM.release()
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
  try:
   return max(1,int(pg))
  except Exception:
   return 1
 def _weserv(self,pic,gw='images.weserv.nl'):
  pic=html.unescape((pic or '').strip())
  if pic.startswith('//'):
   pic='https:'+pic
  if not pic.startswith('http')or 'weserv.nl' in pic or 'wsrv.nl' in pic:
   return pic
  host_path=pic.split('://',1)[1].split('?',1)[0]
  return 'https://'+gw+'/?url=ssl:'+host_path+'&w=480'
 def homeContent(self,filter=False):
  return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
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
  if self._blocked(str(key)):
   return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
  items=self._parse_list(self._fetch(self._search_path(str(key),pg)))
  return{'page':pg,'pagecount':pg+1 if items else pg,'limit':24,'total':len(items),'list':items}
 def proxy(self,param):
  try:
   if isinstance(param,str):
    param=json.loads(param)
   try:
    param=dict(param)
   except Exception:
    param={}
   url=str(param.get('url')or '')
   if param.get('type')!='img' or not url:
    return[404,'text/plain',b'',{'Content-Length':'0'}]
   cls=type(self)
   with cls._LOCK:
    hit=cls._IMG_CACHE.get(url)
   if hit:
    return[200,hit[0],hit[1],{'Content-Length':str(len(hit[1]))}]
   import requests
   getter=self.session.get if self.session else requests.get
   if not cls._IMG_SEM.acquire(timeout=10):
    return[404,'text/plain',b'',{'Content-Length':'0'}]
   try:
    deadline=time.time()+4.5
    for cand in self._pic_candidates(url):
     remain=deadline-time.time()
     if remain<0.8:
      break
     try:
      r=getter(cand,headers={'User-Agent':self.UA,'Referer':self.REFERER,'Accept':'image/*,*/*;q=0.8'},timeout=(2,max(0.8,min(2.5,remain-0.3))),verify=False)
      c=r.content or b''
      ct=''
      if c[:3]==b'\xff\xd8\xff':ct='image/jpeg'
      elif c[:8]==b'\x89PNG\r\n\x1a\n':ct='image/png'
      elif c[:4]==b'GIF8':ct='image/gif'
      elif c[:4]==b'RIFF' and c[8:12]==b'WEBP':ct='image/webp'
      if ct:
       with cls._LOCK:
        if len(cls._IMG_CACHE)>80:cls._IMG_CACHE.clear()
        cls._IMG_CACHE[url]=(ct,c)
       return[200,ct,c,{'Content-Length':str(len(c))}]
     except Exception:
      continue
   finally:
    cls._IMG_SEM.release()
   return[404,'text/plain',b'',{'Content-Length':'0'}]
  except Exception:
   return[404,'text/plain',b'',{'Content-Length':'0'}]
 def _pic_candidates(self,url):
  cands=[url,self._weserv(url),self._weserv(url,'wsrv.nl')]  #原图优先(旧weserv首选多一跳约3.13s),weserv仅兜底
  if url.startswith('https://'):
   cands.append('http://'+url[8:])
  return cands
 localProxy=proxy
 def isVideoFormat(self,url):
  return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
 def manualVideoCheck(self):
  return False
 def destroy(self):
  pass
 def _cat_path(self,tid,pg):
  return '/cn/%s?page=%d'%(tid,pg)
 def _search_path(self,key,pg):
  return '/cn/search/%s?page=%d'%(quote(key),pg)
 def _pagecount(self,page,tid,pg,items):
  pages=[int(x)for x in re.findall(r'[?&]page=(\d+)',page)]
  return max(pages)if pages else pg
 def _pic(self,pic):
  pic=html.unescape((pic or '').strip())
  if pic.startswith('//'):
   pic='https:'+pic
  if not pic.startswith('http'):
   return pic
  pic=pic.split('@Referer=')[0]
  try:
   return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(quote(str(getattr(self,'siteKey','')or'MissAV'),safe=''),quote(pic,safe=''))
  except Exception:
   pass
  return pic+'#v=5@Referer='+(getattr(self,'REFERER','') or self.HOSTS[0]+'/')+'@User-Agent='+self.UA
 def _parse_list(self,page_html):
  items,seen=[],set()
  pat=re.compile(r'data-src="(https://[^"]+/([a-z0-9][a-z0-9\-_]*)/cover[^"]*)"' r'[^>]*alt="([^"]*)"',re.S)
  for m in pat.finditer(page_html or ''):
   pic,code=m.group(1),m.group(2)
   title=html.unescape(m.group(3)).strip()or code
   if code in seen or code in('new','release','search'):
    continue
   seen.add(code)
   if self._blocked(title):
    continue
   body=page_html[m.start():m.start()+2000]
   dur=re.search(r'(\d+:\d{2}(?::\d{2})?)',body)
   items.append({'vod_id':code,'vod_name':(code.upper()+' '+title)[:80],'vod_pic':self._pic(pic),'vod_remarks':dur.group(1)if dur else ''})
   if len(items)>=24:
    break
  return items
 def homeVideoContent(self):
  items=self._parse_list(self._fetch(self._cat_path(self.CLASSES[0][0],1)))
  return{'list':items}
 def _play_url(self,page_html):
  pm=re.search(r"'((?:[^'|]+\|){5,}[^']*)'\.split\('\|'\)",page_html)
  if pm:
   parts=pm.group(1).split('|')
   if len(parts)>=6 and all(re.fullmatch(r'[0-9a-f]+',p)for p in parts[1:6]):
    uuid='-'.join(reversed(parts[1:6]))
    domain=parts[7]+'.'+parts[6]if len(parts)>7 else ''
    if domain and '.' in domain:
     return 'https://%s/%s/playlist.m3u8'%(domain,uuid)
    return 'https://surrit.mrstcdn.store/%s/playlist.m3u8'%uuid
  m2=re.search(r'https://[a-z0-9.\-]*surrit[a-z0-9.\-]*/' r'([0-9a-f\-]{36})/playlist\.m3u8',page_html)
  return m2 .group(0)if m2 else ''
 def detailContent(self,ids):
  code=str(ids[0]if isinstance(ids,(list,tuple))else ids).strip()
  page=self._fetch('/cn/%s'%code)
  if not page:
   return{'list':[]}
  play=self._play_url(page)
  tm=re.search(r'<h1[^>]*>(.*?)</h1>',page,re.S)
  title=self._clean(tm.group(1))if tm else code
  if self._blocked(title):
   return{'list':[]}
  pic=re.search(r'(https://[^"]+/%s/cover[^"]*)'%re.escape(code),page)
  return{'list':[{'vod_id':code,'vod_name':title[:100],'vod_pic':self._pic(pic.group(1))if pic else '','vod_play_from':'MissAV','vod_play_url':'播放$'+play if play else ''}]}
 def playerContent(self,flag,id,vipFlags=None):
  url=str(id or '')
  if not re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(url).path,re.I):
   url=self._play_url(self._fetch('/cn/%s'%url.strip('/')))
  url=re.sub(r'[\s\x00-\x1f]+','',url).replace('\\r','').replace('\\n','').replace('\\/','/')
  return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/'})}
