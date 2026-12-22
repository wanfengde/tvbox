# 2026-12-22复检:封面手拼proxy://do=py&siteKey&type=img&url&v=5(直链兜底#v=5@Referer/@User-Agent);localProxy四元组+Content-Length;首域名connect2s/后续1.2s;两击拉黑不清好域名;无预取;播放无探测。
# fixC: no-prefetch, two-hit-blacklist, good-host-first-retry, cover proxyUrl img + separate img pool(sem4)+cache, player no-probe
# xhamster_v5 cover-direct: ic-vt-nss.xhcdn.com direct+@Referer (was proxy-only); proxy kept fallback. v4: v3+分类补全(题材类全收+亚洲国籍,剔除未成年/乱伦/偷拍/非自愿);封面/镜像/预取不变
import base64,html,zlib
import json
import re
import sys
import threading
import time
from urllib.parse import quote,urlparse
sys.path.append('..')
from base.spider import Spider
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
  return 'xHamster'
 HOSTS=('https://xhaccess.com','https://xhamster19.com','https://xhamster.desi','https://xhamster.com','https://xhamster1.desi')  #国内镜像xhaccess首位(与ext一致);xhamster1.desi现回年龄门无thumb置末
 CLASSES=[('best','最佳'),('newest','最新'),('asian','亚洲'),('jav','日本'),('amateur','素人'),('milf','熟女'),('mature','成熟'),('lesbian','女同'),('anal','肛交'),('blowjob','口交'),('creampie','中出'),('big-tits','巨乳'),('latina','拉丁'),('black','黑人'),('indian','印度'),('arab','阿拉伯'),('pov','第一视角'),('hardcore','硬核'),('homemade','自拍'),('uncensored','无码'),('blonde','金发'),('brunette','棕发'),]
 _C='c-mD~+p^>+4*Vf_+K7$V&k-Qoba7iQ<>UVPNr|eSnTIN5Y(Pk<O#LSq$5$-D&Wr8vTzD8yZN^$K_E}|2b+BE{_?lZxq%XPG89kX}mGYRgmfzJ}TqZ>m%j8ae#y6Xm-=@(R^Xhe-mua<^F{zu*vsW{&dYe&?>1$^*X6=u8V?CX0Zg!rs`S1S>6-qYKn5(;eI(D=v`d2Kc+OyhR*Sw5N^>&0=w_Y!LF?_zy*pu-q+i_FEds!rpv3wTELoN1To?m;$ImCv8I)|mWKkgb6maky~bF*?QnkK|PA3G_%OsMDi*fF2Pu$N108-hCf_B-^)UJFr#3yi69+P21c42M(aerD&)aBXnc6$g2?$MP?=Mx3%p>`2KRoCzoVD>Mh*bJvgJ*dNzAe^rOEb4!G5kvecu2{M0CYmem;bn@ffD~=%}_8yXrEYGzN5|k?yc~$#KBb&yj`rdj)W~aKNOM28Dd(3i*=HE&xKjz>cGd#Af>h18IDXVqSTgU$|1XiutW1CEa4HAP`OF-nsyt%9K)RPQdd{Q;kafNAIfO8HRcWcK%Y{9eRl&}TQH~^R$kP?dhUlWZ0LYO7UMZ5zBI2wN;&~ZKhRS7j~vSnk~v3$w`ALLKc_I?NLJ0MrG<~v(!(8SokC#Jn?A6INBs)<1Lh`M^cRx#&O>i0v*+8?`~GjfomQL!{G;OzN49jliJSg<?;wc9@g>-Cs~>QwZZ#J|NWeDE?_4BxG5OxSp**y6sZ)`V0CRAT!;r17+hr}n{0>m0xd88l$Ov1_YfJDD=zgpEJk(aG&b6zC6NI7yYn0TBASI@alef4=$WB}T5Abc~>_jh;qj&$Um9jO7%wAfd4aHWB##acffJzaPLPN#TTG3eh2qx#`SJKl_fiRH%?r>;eDNW)|mfq)UTwccfmIxCmq~z}%4&{#hsJ?u_X$XD1=cngVJBB$n^P(9sbxdEjjX6uIHmYhyeqm-b!lzxbBS<llt5U_o1xS?JF==kdFZyD>5?K-9(4>MM*sNjZp7!6RY-tq614G^Z1|MpEw2oMwgJ*K!U>m!%#DftrNy&EY^KAlAL~Nc<B)a=0HMVfv4_7%3<Kk$a{FjtmhSBt8d#7EZ8iu22E)+o8OMUx_;4FJbw*QdR(b=oX;$gS}uXJc2setwrws1G=-w;cXqq^XDR)R>zRAfQ>-P>hJ(a$`^AwgG#fi5U2>q9WZcS^TWzp1!@9u1|<oTDkxhmOkGStB&^Rpg<Ruol=AAMW&{O7q+)b}@tP7I3JRxVM+5C(*3VSlkhU<CqU;HGQF{((3J1U<_L@>_3tSUZs9$N>573t^LadYsWO)cWsy<G!b|AE74IF?{K0>F|q>dhkgh6l}<f(Q50XsxxKuGasSiBM;xu9X@Oh6Q3d#3uva3NCmVon3l1SUZ%6IV<SHe_D%E$oQttw=0d^1@}xgD4`i1?4t$d@ghtlADgA$H7DEIfy`f{6L;Agx-KnAY&P*&)uMQk#|awQ9lbH6LN4A0?u;S>k24b<#Uy9SEU}bU-3uD#^-VX@LL=_%|kK|qEGC)vi!9rS{k6cNcRK$`&wW48%hcuF-L+-pyEaEy+kq8lnif7aYlLunwyEDL0bb%=_y;D`<TF>0_F49_p<Y1V9|&TdVn%Z$fb3tQfeSQIC5z(!?-#C*m3Sv*8oEtyh-C7`8L05MATz2S(!QM$Zs*grc>1%T|$?d{nRAJuJT?8DvdA{hQ|&E6bAL7DzN|q3KcMCWHYy`B8^?E6KeNp$0yB#)~SC9r2@R!VfR+iw_zHr?d8-4AV+UyTUofDq*6M+8T;EmMFauj&Ba}KLda+^ng+ea;IOc*ARN8Z?8|SZXcBtCyFd_zG*V-MP=HXhpR2<Wf!?hc1<DvjgD<fIw6Jy?2nvdT0cohJVFgleaBr09*nx0pMBEXCMrg;QNsvE_R;GVvHVA)E1i+|tj?i5v#{rW<yuu#|MZ?lEpizjk$foC$ky?>8WDVUYLkLzm0fbka@U@tF91>Efcc@h&EJ}@Q$^B^+(k@%>L_g6?5%wtx2hSI3tluPAf5()x*AeoNK8xZ_YDwMMmlWRw%i%+w1yIGC0~mt%5daq|z7;Y7vC^ZKv;?3Tbamw~#vH}1'
 CLASSES=CLASSES+[(s,' '.join(w.upper()if w in{'bbw','bbc','bwc','ssbbw','pawg','milf','gilf','bdsm','cbt','cei','joi','cfnm','cmnf','asmr','pmv','pov','vr','3d','amwf','fbb'}else w.capitalize()for w in s.split('-')))for s in zlib.decompress(base64.b85decode(_C)).decode().split(',')]
 BLOCK=('萝莉','幼女','未成年','teen','schoolgirl','school girl','偷拍','强奸','迷奸','incest','乱伦','step','学生','校园','underage','hidden cam','18-year','18 year','18yo','18 years','young girl','little girl','rape','forced','non-consensual','sleeping','drunk girl','школьниц','подрост','малолет','изнасилов','инцест')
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
  self.UA=('Mozilla/5.0 (Linux; Android 13; SM-S918B) ''AppleWebKit/537.36 (KHTML, like Gecko) ''Chrome/120.0.6099.230 Mobile Safari/537.36')
  self.headers={'User-Agent':self.UA,'Accept':'text/html,application/xhtml+xml,*/*;q=0.8','Accept-Language':'en-US,en;q=0.9,zh-CN;q=0.8','Referer':self.host+'/',}
  self.REFERER=self.host+'/'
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
  read_cap=3.0 if user else 1.8
  for _i,host in enumerate(hosts[:8]):
   remain=deadline-time.time()
   if remain<1.2:
    break
   try:
    r=self.session.get(host+path,headers=dict(self.headers,Referer=host+'/'),timeout=((2.0 if _i==0 else 1.2),max(0.8,min(read_cap,remain-0.5))),verify=False)
    r.encoding='utf-8'
    if r.status_code==200 and('videoThumbProps' in r.text or 'xplayerSettings' in r.text):
     with cls._LOCK:
      cls._GOOD=host
      cls._BAD.pop(host,None);cls._FAIL.pop(host,None)
      cls._PAGE_CACHE[path]=(time.time(),r.text)
     self.host=host
     self.REFERER=host+'/'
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
   return 'proxy://do=py&siteKey=%s&type=img&url=%s&v=5'%(quote(str(getattr(self,'siteKey','')or'xhamster'),safe=''),quote(pic.replace(' ','%20'),safe=''))
  except Exception:
   return pic.replace(' ','%20')+'#v=5@Referer='+self.REFERER+'@User-Agent='+self.UA
 @staticmethod
 def _initials(page):
  i=(page or '').find('window.initials=')
  if i<0:
   return None
  try:
   return json.JSONDecoder().raw_decode(page[page.find('{',i):])[0]
  except Exception:
   return None
 def _thumbs(self,obj):
  if isinstance(obj,dict):
   v=obj.get('videoThumbProps')
   if isinstance(v,list)and v:
    return v
   for val in obj.values():
    got=self._thumbs(val)
    if got:
     return got
  elif isinstance(obj,list):
   for val in obj:
    got=self._thumbs(val)
    if got:
     return got
  return[]
 def _cards(self,page):
  items,seen=[],set()
  for it in self._thumbs(self._initials(page)):
   if not isinstance(it,dict):
    continue
   title=html.unescape(str(it.get('title')or '')).strip()
   url=str(it.get('pageURL')or '')
   path=urlparse(url).path if url.startswith('http')else url
   if not title or not path.startswith('/videos/'):
    continue
   if path in seen or self._blocked(title):
    continue
   seen.add(path)
   dur=it.get('duration')
   remark=''
   if isinstance(dur,(int,float))and dur>0:
    remark='%d:%02d'%(int(dur)//60,int(dur)%60)
   items.append({'vod_id':path,'vod_name':title[:80],'vod_pic':self._pic(it.get('thumbURL')or it.get('imageURL')or ''),'vod_remarks':remark,})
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
 def _cat_path(self,tid,pg):
  if tid in('best','newest'):
   path='/'+tid
  else:
   path='/categories/'+quote(tid)
  if pg>1:
   path+='/%d'%pg
  return path
 def homeContent(self,filter=False):
  return{'class':[{'type_id':c,'type_name':n}for c,n in self.CLASSES],'filters':{},'list':[]}
 def homeVideoContent(self):
  items=self._cards(self._fetch('/best'))
  return{'list':items}
 def _start_prefetch(self):
  return
 def categoryContent(self,tid,pg=1,filter=False,extend=None):
  pg=self._pg(pg)
  if isinstance(tid,int)and 0<=tid<len(self.CLASSES):
   tid=self.CLASSES[tid][0]
  tid=str(tid or 'best')
  if tid.isdigit()and int(tid)<len(self.CLASSES)and tid not in[c for c,_ in self.CLASSES]:
   tid=self.CLASSES[int(tid)][0]
  mp={n:c for c,n in self.CLASSES}
  if tid in mp:
   tid=mp[tid]
  return self._list(self._cat_path(tid,pg),pg)
 def searchContent(self,key,quick=False,pg=1):
  pg=self._pg(pg)
  if self._blocked(key):
   return{'page':pg,'pagecount':pg,'limit':0,'total':0,'list':[]}
  q=quote(str(key).strip().replace(' ','+'),safe='+')
  path='/search/'+q
  if pg>1:
   path+='/%d'%pg
  return self._list(path,pg)
 def detailContent(self,ids):
  href=ids[0]if isinstance(ids,(list,tuple))else ids
  href=str(href or '')
  path=urlparse(href).path if href.startswith('http')else href
  page=self._fetch(path)
  plays=[]
  m=re.search(r'rel="preload" href="(https://video-[^"]+\.m3u8)"',page)
  if m:
   plays.append(('HLS',html.unescape(m.group(1))))
  obj=self._initials(page)or{}
  title=''
  pic=''
  try:
   title=obj.get('videoHeading',{}).get('title','')
   pic=obj.get('xplayerSettings',{}).get('videoInfo',{}).get('thumbUrl','')
  except Exception:
   pass
  if not title:
   tm=re.search(r'<title>([^<]+)</title>',page)
   title=html.unescape(tm.group(1)).strip()if tm else href
   title=re.sub(r'\s*[-|].*xHamster.*$','',title,flags=re.I).strip()
  if self._blocked(title):
   return{'list':[]}
  vod={'vod_id':href,'vod_name':title[:100],'vod_pic':self._pic(pic),'vod_play_from':'$$$'.join(l for l,_ in plays)or 'xHamster','vod_play_url':'$$$'.join('播放$'+u for _,u in plays),}
  return{'list':[vod]}
 def playerContent(self,flag,id,vipFlags=None):
  url=re.sub(r'[\s\x00-\x1f]+','',str(id or ''))
  url=url.replace('\r','').replace('\n','').replace('\\/','/')
  return{'parse':0,'playUrl':'','url':url,'header':json.dumps({'User-Agent':self.UA,'Referer':self.host+'/',})}
 def _pic_candidates(self,url):
  out=[url]
  if url.startswith('https://'):
   out.append('http://'+url[8:])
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
    return[404,'text/plain',b'',{'Content-Length':'0'}]
   cls=type(self)
   with cls._LOCK:
    hit=cls._IMG_CACHE.get(url)
   if hit and time.time()-hit[0]<1800:
    return[200,hit[1],hit[2],{'Content-Length':str(len(hit[2]))}]
   if not cls._IMG_SEM.acquire(timeout=6):
    return[404,'text/plain',b'',{'Content-Length':'0'}]
   try:
    return self._proxy_img(url)
   finally:
    cls._IMG_SEM.release()
  except Exception:
   return[404,'text/plain',b'',{'Content-Length':'0'}]
 def _proxy_img(self,url):
   cls=type(self)
   getter=self._img_session().get
   for cand in self._pic_candidates(url)[:3]:
    try:
     r=getter(cand,headers={'User-Agent':self.UA,'Accept':'image/webp,image/jpeg,image/png,*/*;q=0.8','Referer':self.REFERER},timeout=(1.5,2.5),verify=False)
    except Exception:
     continue
    c=r.content or b''
    if c[:3]==b'\xff\xd8\xff':
     cls._IMG_CACHE[url]=(time.time(),'image/jpeg',c);return[200,'image/jpeg',c,{'Content-Length':str(len(c))}]
    if c[:8]==b'\x89PNG\r\n\x1a\n':
     cls._IMG_CACHE[url]=(time.time(),'image/png',c);return[200,'image/png',c,{'Content-Length':str(len(c))}]
    if c[:4]==b'GIF8':
     cls._IMG_CACHE[url]=(time.time(),'image/gif',c);return[200,'image/gif',c,{'Content-Length':str(len(c))}]
    if c[:4]==b'RIFF' and c[8:12]==b'WEBP':
     cls._IMG_CACHE[url]=(time.time(),'image/webp',c);return[200,'image/webp',c,{'Content-Length':str(len(c))}]
   return[404,'text/plain',b'',{'Content-Length':'0'}]
 localProxy=proxy
 def isVideoFormat(self,url):
  return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',urlparse(str(url)).path,re.I))
 def manualVideoCheck(self):
  return False
 def destroy(self):
  pass
