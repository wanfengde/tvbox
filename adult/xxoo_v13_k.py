# xxoo_v12:封面直连原图+@Referer(实测无Referer亦真图),proxy/localProxy只兜底(壳Runner只分发localProxy)。
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote,unquote,urlparse
sys.path.append('..')
from base.spider import Spider
BLOCK_WORDS=("萝莉","学生","少女","未成年","幼女","萝","初中","高中","校服","强奸","乱伦","迷奸","偷拍")
class Spider(Spider):
 _CACHE={}
 _PIC_CACHE={}
 _GOOD=''
 _BAD={}
 _SESSION=None
 _LOCK=threading.Lock()
 _PREFETCHED=False
 _LAST_USER=0.0
 HOSTS=('https://hexi-bqal-xleq.xxxooav-108.com','https://www.xxxooav.com','https://xxxooav.com','https://www.xxxooav-108.com','http://hexi-bqal-xleq.xxxooav-108.com')
 CLASSES=[('17','国产精品'),('18','国产剧情'),('47','国产视频'),('48','国产自拍'),('38','麻豆合集'),('247','AI短剧'),('1','日本有码'),('5','日本无码'),('13','中文字幕'),('70','人妻熟女'),('74','国产OL'),('7','日本巨乳'),('36','丝袜美腿'),('16','日本素人'),]
 CLASSES+=[tuple(x.split(':',1))for x in '163:国产视频(163)|236:主播大秀|231:抖阴视频|239:鲸鱼传媒|96:相澤南|227:综合传媒|111:天美传媒|112:果冻传媒|114:精东影业|128:糖心VLOG|130:星空传媒|168:MIDE|67:空姐模特|75:国产名人|58:日本口爆|9:制服诱惑|10:人妻熟女(10)|11:日本调教|12:日本出轨|32:巨乳无码|35:制服无码|89:波多野结衣|87:三上悠亚|88:高桥圣子|90:葵司|93:桃乃木香奈|103:松本一香|205:篠田優|215:川上奈奈美|225:综合番号|142:200GANA|146:259LUXU|143:300MIUM|149:300MAAN|190:MIAA|191:SSIS|186:STARS|68:国产颜射|72:国产自慰|73:国产野合车震|2:国产传媒'.split('|')]
 def getName(self):
  return 'XXOO'
 def init(self,extend=''):
  self.hosts=list(self.HOSTS)
  self.host=self.hosts[0]
  self.UA=('Mozilla/5.0 (Linux; Android 13; Pixel 7) ''AppleWebKit/537.36 (KHTML, like Gecko) ''Chrome/120.0.0.0 Mobile Safari/537.36')
  self.headers={'User-Agent':self.UA,'Accept':'text/html,application/xhtml+xml,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9','Accept-Encoding':'gzip'}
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
 def _shell_get(self,key):
  try:
   v=self.getCache(key)
   if isinstance(v,str)and v:
    return v
  except Exception:
   pass
  return ''
 def _shell_set(self,key,text):
  try:
   self.setCache(key,text)
  except Exception:
   pass
 def _get(self,path,user=True):
  cls=type(self)
  if user:
   cls._LAST_USER=time.time()
  if self.session is None:
   return ''
  with cls._LOCK:
   hit=cls._CACHE.get(path)
  if hit and time.time()-hit[0]<1800:
   return hit[1]
  hosts=list(self.hosts)
  good=cls._GOOD
  if good in hosts:
   hosts.remove(good)
   hosts.insert(0,good)
  now=time.time()
  hosts.sort(key=lambda h:1 if cls._BAD.get(h,0)>now else 0)
  deadline=time.time()+(8 if user else 3.5)
  read_cap=2.5 if user else 1.5
  for host in hosts[:8]:
   remain=deadline-time.time()
   if remain<1.0:
    break
   try:
    r=self.session.get(host+path,headers=dict(self.headers,Referer=host+'/'),timeout=(1.0,max(0.8,min(read_cap,remain-0.5))),verify=False)
    text=r.text or ''
    if r.status_code==200 and len(text)>3000 and('/voddetail/' in text or 'og:image' in text or 'player_aaaa' in text):
     with cls._LOCK:
      cls._GOOD=host
      cls._BAD.pop(host,None)
      cls._CACHE[path]=(time.time(),text)
     self.host=host
     self.REFERER=host+'/'
     if user and len(text)<200000:
      self._shell_set('xxoo:'+path,text)
     return text
    with cls._LOCK:
     cls._BAD[host]=time.time()+60
     if cls._GOOD==host:
      cls._GOOD=''
   except Exception:
    with cls._LOCK:
     cls._BAD[host]=time.time()+60
     if cls._GOOD==host:
      cls._GOOD=''
    continue
  if hit:
   return hit[1]
  return self._shell_get('xxoo:'+path)
 def _blocked(self,title):
  return any(w in(title or '')for w in BLOCK_WORDS)
 @staticmethod
 def _clean_url(url):
  url=html.unescape(str(url or '')).strip().strip('"').strip("'")
  url=url.replace('\\/','/')
  url=re.sub(r'(\\[rn])+$','',url).strip()
  url=url.replace('\\r','').replace('\\n','').strip()
  if url.startswith('//'):
   url='https:'+url
  return url
 def _extract_play_url(self,play_html):
  m=re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>',play_html or '',re.S)
  if m:
   try:
    data=json.loads(m.group(1))
    url=str(data.get('url')or '')
    enc=str(data.get('encrypt')or '0')
    if enc=='1':
     url=unquote(url)
    elif enc=='2':
     try:
      url=unquote(base64 .b64decode(url).decode('utf-8','ignore'))
     except Exception:
      pass
    url=self._clean_url(url)
    if url.startswith('http'):
     return url
   except Exception:
    pass
  m=re.search(r'https?://[^\s"\'<>]+?\.(?:m3u8|mp4)' r'(?:\?[^\s"\'<>]*)?',play_html or '')
  return self._clean_url(m.group(0))if m else ''
 def _weserv(self,pic,gw='images.weserv.nl'):
  host_path=pic.split('://',1)[1].split('?',1)[0]
  return 'https://'+gw+'/?url=ssl:'+host_path+'&w=480'
 def _pic_url(self,pic):
  pic=html.unescape((pic or '').strip())
  if pic.startswith('//'):
   pic='https:'+pic
  if not pic.startswith('http'):
   return pic
  if '@Referer=' in pic:
   return pic
  return pic+'@Referer='+(getattr(self,'REFERER','') or self.HOSTS[0]+'/')
 def _parse_list(self,page_html):
  items=[]
  seen=set()
  pattern=re.compile(r'<a[^>]+href="/voddetail/(\d+)/"[^>]*title="([^"]*)"[^>]*>(.*?)</a>',re.S)
  for vid,title,inner in pattern.findall(page_html or ''):
   title=html.unescape(title).strip()
   if vid in seen or not title or self._blocked(title):
    continue
   pic=''
   m=re.search(r'<img[^>]+src="(https?://[^"]+)"',inner)
   if m:
    pic=html.unescape(m.group(1))
   remarks=''
   m=re.search(r'<small>([^<]+)</small>',inner)
   if m:
    remarks=html.unescape(m.group(1)).strip()
   seen.add(vid)
   if pic:
    type(self)._PIC_CACHE[vid]=pic
   items.append({'vod_id':vid,'vod_name':title[:80],'vod_pic':self._pic_url(pic),'vod_remarks':remarks})
   if len(items)>=24:
    break
  return items
 @staticmethod
 def _pg(pg):
  try:
   return max(1,int(pg))
  except Exception:
   return 1
 def homeContent(self,filter=False):
  self._start_prefetch()
  return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
 def homeVideoContent(self):
  items=self._parse_list(self._get('/t/17/'))
  self._start_prefetch()
  return{'list':items}
 def _start_prefetch(self):
  cls=type(self)
  with cls._LOCK:
   if cls._PREFETCHED or self.session is None:
    return
   cls._PREFETCHED=True
  def run():
   fails=0;end=time.time()+25
   for tid,_name in self.CLASSES[:6]:
    if fails>=3 or time.time()>end:
     break
    path='/t/%s/'%tid
    with cls._LOCK:
     hit=cls._CACHE.get(path)
    if hit and time.time()-hit[0]<1800:
     continue
    while time.time()-cls._LAST_USER<2.0 and time.time()<end:
     time.sleep(0.2)
    text=self._get(path,user=False)
    fails=fails+1 if not text else 0
    time.sleep(0.15)
  try:
   threading.Thread(target=run,daemon=True).start()
  except Exception:
   pass
 def categoryContent(self,tid,pg=1,filter=False,extend=None):
  pg=self._pg(pg)
  tid=str(tid or '')
  mp={n:c for c,n in self.CLASSES}
  tid=mp.get(tid,tid)
  if not tid.isdigit():
   tid=self.CLASSES[0][0]
  path='/t/%s/'%tid if pg==1 else '/t/%s-%d/'%(tid,pg)
  items=self._parse_list(self._get(path))
  return{'page':pg,'pagecount':pg+1 if items else pg,'limit':24,'total':len(items),'list':items}
 def searchContent(self,key,quick=False,pg=1):
  pg=self._pg(pg)
  if self._blocked(str(key)):
   return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
  path='/s/wd/%s/'%quote(str(key))if pg==1 else '/s/wd/%s-%d/'%(quote(str(key)),pg)
  items=self._parse_list(self._get(path))
  return{'page':pg,'pagecount':pg+1 if items else pg,'limit':24,'total':len(items),'list':items}
 def detailContent(self,ids):
  vid=ids[0]if isinstance(ids,(list,tuple))else ids
  vid=str(vid or '').strip().strip('/')
  page=self._get('/voddetail/%s/'%vid)
  title=''
  m=re.search(r'<title>在线播放(.+?)\s*\|',page or '')
  if m:
   title=html.unescape(m.group(1)).strip()
  if not title or self._blocked(title):
   return{'list':[]}
  pic=''
  m=re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',page)
  if m:
   pic=html.unescape(m.group(1))
  if not pic:
   pic=type(self)._PIC_CACHE.get(vid,'')
  lines=[]
  seen=set()
  for line in re.findall(r'href="(/v/%s-\d+-\d+/)"'%vid,page):
   if line not in seen:
    seen.add(line)
    lines.append(line)
  play_urls=[]
  for idx,line in enumerate(lines[:4],1):
   url=self._extract_play_url(self._get(line))
   if url.startswith('http'):
    play_urls.append('线路%d$%s'%(idx,url))
  if not play_urls:
   return{'list':[]}
  return{'list':[{'vod_id':vid,'vod_name':title[:100],'vod_pic':self._pic_url(pic),'vod_play_from':'XXOO','vod_play_url':'#'.join(play_urls)}]}
 def playerContent(self,flag,id,vipFlags=None):
  url=self._clean_url(id)
  if not url.startswith('http'):
   if url.startswith('/'):
    url=self._extract_play_url(self._get(url))
  elif not re.search(r'\.(m3u8|mp4)(\?|$)',url,re.I):
   try:
    path=urlparse(url).path
    found=self._extract_play_url(self._get(path))
    if found:
     url=found
   except Exception:
    pass
  return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/'})}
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
    return[404,'text/plain','']
   if 'img12345.com' in url:
    cands=[url]
   else:
    cands=[self._weserv(url),self._weserv(url,'wsrv.nl'),url]
   if url.startswith('https://'):
    cands.append('http://'+url[8:])
   import requests
   getter=self.session.get if self.session else requests.get
   for cand in cands:
    try:
     r=getter(cand,headers={'User-Agent':self.UA,'Referer':self.REFERER},timeout=(2,5),verify=False)
     c=r.content or b''
     if c[:3]==b'\xff\xd8\xff':
      return[200,'image/jpeg',c]
     if c[:8]==b'\x89PNG\r\n\x1a\n':
      return[200,'image/png',c]
     if c[:4]==b'GIF8':
      return[200,'image/gif',c]
     if c[:4]==b'RIFF' and c[8:12]==b'WEBP':
      return[200,'image/webp',c]
    except Exception:
     continue
   return[404,'text/plain','']
  except Exception:
   return[404,'text/plain','']
 localProxy=proxy
 def isVideoFormat(self,url):
  return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
 def manualVideoCheck(self):
  return False
 def destroy(self):
  pass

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
