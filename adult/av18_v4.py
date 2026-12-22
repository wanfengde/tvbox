# fixC: no-prefetch, two-hit-blacklist, good-host-first-retry, cover proxyUrl img + separate img pool(sem4)+cache, player no-probe
# av18_v4 cover-direct: fc/fbhost*.eemmhh01.com direct+@Referer (was proxy-only); proxy kept fallback. v3 slim+prefetch-first6
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote,urlparse
sys.path.append('..')
from base.spider import Spider
_IMG_SBOX=[]
_IMG_INV_SBOX=[]
_IMG_TD=None
_IMG_RCON=[1,2,4,8,16,32,64,128,27,54]
def _img_init_sbox():
 if _IMG_SBOX:
  return
 p=q=1
 sbox=[0]*256
 while True:
  p=p^((p<<1)&0xFF)^(0x1B if p&0x80 else 0)
  q^=(q<<1)&0xFF
  q^=(q<<2)&0xFF
  q^=(q<<4)&0xFF
  q&=0xFF
  if q&0x80:
   q^=0x09
  x=q
  s=q
  for _ in range(4):
   s=((s<<1)|(s>>7))&0xFF
   x^=s
  sbox[p]=(x^0x63)&0xFF
  if p==1:
   break
 sbox[0]=0x63
 _IMG_SBOX.extend(sbox)
 inv=[0]*256
 for i,v in enumerate(sbox):
  inv[v]=i
 _IMG_INV_SBOX.extend(inv)
def _img_expand_key(key):
 _img_init_sbox()
 w=list(key)
 for i in range(4,44):
  temp=w[(i-1)*4:i*4]
  if i%4==0:
   temp=temp[1:]+temp[:1]
   temp=[_IMG_SBOX[b]for b in temp]
   temp[0]^=_IMG_RCON[i//4-1]
  for j in range(4):
   w.append(w[(i-4)*4+j]^temp[j])
 return w
def _img_gf(a,b):
 r=0
 while b:
  if b&1:
   r^=a
  a=((a<<1)^(0x1B if a&0x80 else 0))&0xFF
  b>>=1
 return r
def _img_td_tables():
 global _IMG_TD
 if _IMG_TD is not None:
  return _IMG_TD
 _img_init_sbox()
 mul={c:[_img_gf(i,c)for i in range(256)]for c in(9,11,13,14)}
 td0,td1,td2,td3=[],[],[],[]
 for x in range(256):
  v=_IMG_INV_SBOX[x]
  a,b,c,d=mul[14][v],mul[9][v],mul[13][v],mul[11][v]
  td0 .append((a<<24)|(b<<16)|(c<<8)|d)
  td1 .append((d<<24)|(a<<16)|(b<<8)|c)
  td2 .append((c<<24)|(d<<16)|(a<<8)|b)
  td3 .append((b<<24)|(c<<16)|(d<<8)|a)
 _IMG_TD=(td0,td1,td2,td3,mul)
 return _IMG_TD
def _img_aes_cbc_decrypt(data,key,iv):
 td0,td1,td2,td3,mul=_img_td_tables()
 w=_img_expand_key(key)
 words=[int.from_bytes(bytes(w[i*4:i*4+4]),'big')for i in range(44)]
 def inv_mix_word(x):
  a,b,c,d=(x>>24)&255,(x>>16)&255,(x>>8)&255,x&255
  return(((mul[14][a]^mul[11][b]^mul[13][c]^mul[9][d])<<24)|((mul[9][a]^mul[14][b]^mul[11][c]^mul[13][d])<<16)|((mul[13][a]^mul[9][b]^mul[14][c]^mul[11][d])<<8)|(mul[11][a]^mul[13][b]^mul[9][c]^mul[14][d]))
 rk=[words[40:44]]
 for r in range(9,0,-1):
  rk.append([inv_mix_word(x)for x in words[r*4:r*4+4]])
 rk.append(words[0:4])
 inv=_IMG_INV_SBOX
 out=bytearray()
 prev=int.from_bytes(iv,'big')
 for i in range(0,len(data)-15,16):
  blk=data[i:i+16]
  s=[int.from_bytes(blk[j*4:j*4+4],'big')^rk[0][j]for j in range(4)]
  for r in range(1,10):
   k=rk[r]
   s=[td0[(s[0]>>24)&255]^td1[(s[3]>>16)&255]^td2[(s[2]>>8)&255]^td3[s[1]&255]^k[0],td0[(s[1]>>24)&255]^td1[(s[0]>>16)&255]^td2[(s[3]>>8)&255]^td3[s[2]&255]^k[1],td0[(s[2]>>24)&255]^td1[(s[1]>>16)&255]^td2[(s[0]>>8)&255]^td3[s[3]&255]^k[2],td0[(s[3]>>24)&255]^td1[(s[2]>>16)&255]^td2[(s[1]>>8)&255]^td3[s[0]&255]^k[3]]
  k=rk[10]
  plain=bytearray()
  for j in range(4):
   word=bytes([inv[(s[j]>>24)&255],inv[(s[(j-1)%4]>>16)&255],inv[(s[(j-2)%4]>>8)&255],inv[s[(j-3)%4]&255]])
   plain+=(int.from_bytes(word,'big')^k[j]).to_bytes(4,'big')
  cur=int.from_bytes(blk,'big')
  out+=(int.from_bytes(plain,'big')^prev).to_bytes(16,'big')
  prev=cur
 return bytes(out)
class Spider(Spider):
 _PAGE_CACHE={}
 _GOOD=''
 _BAD={}
 _SESSION=None
 _LOCK=threading.Lock()
 _FAIL={}
 _IMG_SESSION=None
 _IMG_SEM=threading.BoundedSemaphore(4)
 _IMG_CACHE={}
 def getName(self):
  return '18AV'
 HOSTS=('https://18av.mm-cg.com','http://18av.mm-cg.com')
 CLASSES=[('chinese','中文字幕'),('censored','有码AV'),('uncensored','无码AV'),('amateurjav','素人AV'),('reducing-mosaic','无码破解'),('dt','国产自拍'),('animation','H动画'),('CensoredAnimation','H有码动画'),('UncensoredAnimation','H无码动画'),('tdAnimation','H3D动画'),]
 BLOCK=('萝莉','幼女','未成年','正太','高中生','高中女生','女高中生','小学生','中学生','学生妹','校园','乱伦','近亲','母子','父女','兄妹','姐弟','偷拍','强奸','强暴','迷奸','轮奸','非自愿','teen','schoolgirl','underage','incest','rape','hidden cam','lolita','shota','18岁','十八岁','18歲','女兒','女儿','母親','母亲','妹妹','弟弟','哥哥','姐姐','義父','义父','義母','义母','姑姑','阿姨亂','小女孩','幼齒','幼齿')
 def init(self,extend=''):
  self.hosts=list(self.HOSTS)
  self.host=self.hosts[0]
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
  self.UA=('Mozilla/5.0 (Windows NT 10.0; Win64; x64) ''AppleWebKit/537.36 (KHTML, like Gecko) ''Chrome/120.0.0.0 Safari/537.36')
  self.headers={'User-Agent':self.UA,'Accept':'text/html,application/xhtml+xml,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9','Accept-Encoding':'gzip','Referer':self.host+'/zh/',}
  self.REFERER=self.host+'/zh/'
  try:
   import requests
   with type(self)._LOCK:
    if type(self)._SESSION is None:
     type(self)._SESSION=requests.Session()
   self.session=type(self)._SESSION
  except Exception:
   self.session=None
 def _fetch(self,path,user=True):
  cls=type(self)
  if self.session is None:
   return ''
  with cls._LOCK:
   hit=cls._PAGE_CACHE.get(path)
  if hit and time.time()-hit[0]<1800:
   return hit[1]
  now=time.time()
  good=cls._GOOD
  rest=[h for h in self.hosts if h!=good]
  rest.sort(key=lambda h:1 if cls._BAD.get(h,0)>now else 0)
  hosts=([good] if good in self.hosts else [])+rest
  deadline=time.time()+(6 if user else 3.5)
  read_cap=2.5 if user else 1.5
  for host in hosts[:3]:
   remain=deadline-time.time()
   if remain<1.0:
    break
   try:
    r=self.session.get(host+path,headers=dict(self.headers,Referer=host+'/zh/'),timeout=(1.0,max(0.8,min(read_cap,remain-0.5))),verify=False)
    r.encoding='utf-8'
    if r.status_code==200 and("class='post" in r.text or 'mvarr' in r.text or 'videoSources' in r.text or '.m3u8' in r.text):
     with cls._LOCK:
      cls._GOOD=host
      cls._BAD.pop(host,None);cls._FAIL.pop(host,None)
      cls._PAGE_CACHE[path]=(time.time(),r.text)
     self.host=host
     self.REFERER=host+'/zh/'
     return r.text
    with cls._LOCK:
     cls._FAIL[host]=cls._FAIL.get(host,0)+1
     if cls._FAIL[host]>=2:
      cls._BAD[host]=time.time()+45
   except Exception:
    with cls._LOCK:
     cls._FAIL[host]=cls._FAIL.get(host,0)+1
     if cls._FAIL[host]>=2:
      cls._BAD[host]=time.time()+45
    continue
  return hit[1]if hit else ''
 def _blocked(self,title):
  low=(title or '').lower()
  return any(w in low for w in self.BLOCK)
 def _pic(self,pic):
  pic=html.unescape((pic or '').strip())
  if pic.startswith('//'):
   pic='https:'+pic
  if not pic.startswith('http')or 'do=py'in pic or '@Referer='in pic:
   return pic
  try:
   return self.proxyUrl({'type':'img','url':pic.replace(' ','%20')})
  except Exception:
   return pic.replace(' ','%20')+'@Referer='+self.REFERER
 def _cards(self,page):
  items,seen=[],set()
  for body in re.findall(r"<div class='post[^']*'>(.*?)(?=<div class='post|</div>\s*</div>\s*<div class=|$)",page or '',re.S):
   am=re.search(r'href="(?:https?://[^"/]+)?(/zh/[A-Za-z-]+_content/\d+/[^"]+\.html)"',body)
   if not am:
    continue
   href=am.group(1)
   if href in seen:
    continue
   tm=re.search(r"<h3[^>]*><a[^>]*>(.*?)</a>",body,re.S)
   title=html.unescape(re.sub(r'<[^>]+>','',tm.group(1))).strip()if tm else ''
   if not title or self._blocked(title):
    continue
   pm=re.search(r"<img src='([^']+)' class='thumb'>",body)
   dm=re.search(r"<div class='meta'>([^<]*)</div>",body)
   seen.add(href)
   items.append({'vod_id':href,'vod_name':title[:90],'vod_pic':self._pic(pm.group(1)if pm else ''),'vod_remarks':dm.group(1).strip()if dm else '',})
   if len(items)>=24:
    break
  return items
 def _list(self,path,pg):
  items=self._cards(self._fetch(path))
  return{'page':pg,'pagecount':pg+1 if items else pg,'limit':len(items),'total':len(items),'list':items}
 @staticmethod
 def _pg(pg):
  try:
   return max(1,int(pg))
  except Exception:
   return 1
 def homeContent(self,filter=False):
  return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
 def homeVideoContent(self):
  items=self._cards(self._fetch('/zh/chinese_list/all/1.html'))
  return{'list':items}
 def _start_prefetch(self):
  return
 def categoryContent(self,tid,pg=1,filter=False,extend=None):
  pg=self._pg(pg)
  if isinstance(tid,int)and 0<=tid<len(self.CLASSES):
   tid=self.CLASSES[tid][0]
  tid=str(tid or 'chinese')
  if tid.isdigit()and int(tid)<len(self.CLASSES):
   tid=self.CLASSES[int(tid)][0]
  mp={n:c for c,n in self.CLASSES}
  if tid in mp:
   tid=mp[tid]
  if tid not in[c for c,_ in self.CLASSES]:
   tid='chinese'
  return self._list('/zh/%s_list/all/%d.html'%(tid,pg),pg)
 def searchContent(self,key,quick=False,pg=1):
  pg=self._pg(pg)
  if self._blocked(key)or not str(key or '').strip():
   return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
  path='/zh/fc_search/all/%s/%d.html'%(quote(str(key).strip()),pg)
  return self._list(path,pg)
 def _decrypt_token(self,enc,base,xorv,key,iv):
  sep=chr(base+97)
  plain=''.join(chr(int(x,base)^xorv)for x in enc.split(sep)if x)
  data=base64 .b64decode(plain)
  dec=None
  try:
   from Crypto.Cipher import AES
   dec=AES.new(key,AES.MODE_CBC,iv).decrypt(data)
  except Exception:
   dec=_img_aes_cbc_decrypt(data,key,iv)
  pad=dec[-1]
  if 0<pad<=16:
   dec=dec[:-pad]
  return dec.decode('utf-8','ignore').strip()
 def _resolve_play(self,play_url):
  path=urlparse(play_url).path
  if urlparse(play_url).query:
   path+='?'+urlparse(play_url).query
  page=self._fetch(path)
  urls=[]
  for m in re.finditer(r"src\s*:\s*['\"](https?://[^'\"]+\.m3u8[^'\"]*)['\"]",page):
   if m.group(1)not in urls:
    urls.append(m.group(1))
  if not urls:
   for m in re.finditer(r"https?://[^\s'\"<>]+\.m3u8[^\s'\"<>]*",page):
    if m.group(0)not in urls:
     urls.append(m.group(0))
  return urls
 def detailContent(self,ids):
  href=ids[0]if isinstance(ids,(list,tuple))else ids
  href=str(href or '')
  path=urlparse(href).path if href.startswith('http')else href
  if not path.startswith('/'):
   path='/'+path
  page=self._fetch(path)
  tm=re.search(r'<h1><b>(.*?)</b></h1>',page,re.S)
  if not tm:
   tm=re.search(r'<title>([^<]+)</title>',page)
  title=html.unescape(re.sub(r'<[^>]+>','',tm.group(1))).strip()if tm else href
  title=re.sub(r'\s*18AV.*$','',title).strip()
  if self._blocked(title):
   return{'list':[]}
  pm=re.search(r'id="player-wrap"[^>]*>\s*<img src="([^"]+)"',page)
  if not pm:
   pm=re.search(r"<img src='(https://[^']+\.jpg)' class='thumb'>",page)
  plays=[]
  try:
   base_m=re.search(r'hcdeedg252=(\d+)',page)
   xor_m=re.search(r'hadeedg252=(\d+)',page)
   key_m=re.search(r"argdeqweqweqwe = '([^']+)'",page)
   iv_m=re.search(r"hdddedg252 = '([^']+)'",page)
   if base_m and xor_m and key_m and iv_m:
    base,xorv=int(base_m.group(1)),int(xor_m.group(1))
    key=key_m.group(1).encode()
    iv=iv_m.group(1).encode()
    seen=set()
    for gm in re.finditer(r"mvarr\['([^']+)'\]=\[(.*?)\];function",page,re.S):
     label='1080P' if gm.group(1).startswith('10')else '720P'
     for row in re.findall(r"\['[^']*','([^']*)','.*?'," r"'([^']*)','([^']*)','.*?']",gm.group(2),re.S):
      enc,prefix,suffix=row
      try:
       token=self._decrypt_token(enc,base,xorv,key,iv)
      except Exception:
       continue
      if not token:
       continue
      if prefix.startswith('//'):
       prefix='https:'+prefix
      play_url=prefix+token+suffix
      if play_url in seen:
       continue
      seen.add(play_url)
      # no resolve in detail (was serial fetch per line); player resolves chosen line only
      plays.append((label,play_url))
  except Exception:
   pass
  vod={'vod_id':href,'vod_name':title[:100],'vod_pic':self._pic(pm.group(1)if pm else ''),'vod_play_from':'$$$'.join(l for l,_ in plays)or '18AV','vod_play_url':'$$$'.join('播放$'+u for _,u in plays),}
  return{'list':[vod]}
 def playerContent(self,flag,id,vipFlags=None):
  url=re.sub(r'[\s\x00-\x1f]+','',str(id or ''))
  url=url.replace('\\/','/')
  if not re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(url).path,re.I):
   m3u8s=self._resolve_play(url)
   if m3u8s:
    url=m3u8s[0]
  return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/',})}
 def _pic_candidates(self,url):
  out=[url]
  if 'fchost' in url:
   out.append(url.replace('fchost','fbhost'))
  elif 'fbhost' in url:
   out.append(url.replace('fbhost','fchost'))
  p=urlparse(url)
  src=('ssl:' if p.scheme=='https' else '')+p.netloc+p.path
  for domain in('images.weserv.nl','wsrv.nl'):
   out.append('https://%s/?url=%s&w=400&output=jpg'%(domain,quote(src,safe='')))
  return out
 def _img_session(self):
  cls=type(self)
  if cls._IMG_SESSION is None:
   with cls._LOCK:
    if cls._IMG_SESSION is None:
     import requests
     s=requests.Session()
     try:
      from requests.adapters import HTTPAdapter
      ad=HTTPAdapter(pool_connections=4,pool_maxsize=4,max_retries=0)
      s.mount('http://',ad);s.mount('https://',ad)
     except Exception:
      pass
     cls._IMG_SESSION=s
  return cls._IMG_SESSION
 def proxy(self,param):
  try:
   if isinstance(param,str):
    param=json.loads(param)
   param=param or{}
   url=param.get('url','')
   if param.get('type')!='img' or not url:
    return[404,'text/plain','',{}]
   cls=type(self)
   with cls._LOCK:
    hit=cls._IMG_CACHE.get(url)
   if hit and time.time()-hit[0]<1800:
    return[200,hit[1],hit[2],{}]
   if not cls._IMG_SEM.acquire(timeout=6):
    return[404,'text/plain','',{}]
   try:
    return self._proxy_img(url)
   finally:
    cls._IMG_SEM.release()
  except Exception:
   return[404,'text/plain','',{}]
 def _proxy_img(self,url):
   cls=type(self)
   getter=self._img_session().get
   for cand in self._pic_candidates(url)[:3]:
    try:
     r=getter(cand,headers={'User-Agent':self.UA,'Accept':'image/jpeg,image/png,image/*;q=0.8','Referer':self.REFERER},timeout=(1.0,2.5),verify=False)
    except Exception:
     continue
    c=r.content or b''
    if c[:3]==b'\xff\xd8\xff':
     cls._IMG_CACHE[url]=(time.time(),'image/jpeg',c);return[200,'image/jpeg',c,{}]
    if c[:8]==b'\x89PNG\r\n\x1a\n':
     cls._IMG_CACHE[url]=(time.time(),'image/png',c);return[200,'image/png',c,{}]
    if c[:4]==b'GIF8':
     cls._IMG_CACHE[url]=(time.time(),'image/gif',c);return[200,'image/gif',c,{}]
    if c[:4]==b'RIFF' and c[8:12]==b'WEBP':
     cls._IMG_CACHE[url]=(time.time(),'image/webp',c);return[200,'image/webp',c,{}]
   return[404,'text/plain','',{}]
 localProxy=proxy
 def isVideoFormat(self,url):
  return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
 def manualVideoCheck(self):
  return False
 def destroy(self):
  pass
