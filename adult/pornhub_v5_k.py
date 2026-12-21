# v5 cover-direct: pix-*.phncdn.com direct+@Referer (was proxy-only); proxy kept fallback. v4(分类补全:categories页c类补齐,逻辑同v3) v3(2026-12-21封面审计): proxy单候选超时(2,3)无兜底,改候选[https原图,
# http原图(实测同哈希真图;去签名查询串470不可用,图床互换403/410不可用,
# weserv对phncdn政策拦截400)],单候选超时(2,5)。
# v2(2026-12-20主动排查): 类级共享Session+缓存30分钟+坏域名熔断60秒+总封顶6秒
# +失败回退旧缓存;仍无国内镜像,国内可用性不声称。
# -*- coding: utf-8 -*-
# P站 Pornhub - OK影视+ Python源
# 官方无独立镜像域名: pornhub.org/.net/.sexy等全部301跳回www.pornhub.com(假镜像),
# pornhub.casa/.is连不上。只能走官方区域子域(同站内容/分类/搜索路径一致):
# cn/jp/de/es/fr/it/pt.pornhub.com + www垫底。单请求顺序试、锁定胜出、总封顶7秒。
# 封面 pix-*.phncdn.com 直连+@Referer后缀(Glide拆头);proxy()保留兜底。
# 详情 mediaDefinitions 只取原视频hls线路(按清晰度),不扫全页m3u8防广告。
import html
import json
import re
import sys
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    _GOOD_HOST = ''
    _BAD = {}
    _SESSION = None
    _LOCK = __import__('threading').Lock()

    def getName(self):
        return 'Pornhub'

    HOSTS = ('https://cn.pornhub.com',
             'https://jp.pornhub.com',
             'https://de.pornhub.com',
             'https://es.pornhub.com',
             'https://fr.pornhub.com',
             'https://www.pornhub.com')

    # (tid, 名称) tid=分类id; mr最新 mv最多观看 tr最高评分
    CLASSES = [
        ('mr', '最新'), ('mv', '热门'), ('tr', '最佳'),
        ('1', '亚洲'), ('111', '日本'), ('103', '韩国'),
        ('3', '素人'), ('28', '熟女'), ('29', '辣妈'),
        ('8', '巨乳'), ('27', '女同'), ('35', '爆菊'),
        ('13', '口交'), ('15', '中出'), ('16', '射精'),
        ('26', '拉丁'), ('17', '黑人'), ('101', '印度'),
        ('98', '阿拉伯'), ('4', '肥臀'), ('41', '第一视角'),
        ('57', '合集'), ('69', '潮吹'), ('25', '跨种族'),
    ]

    CLASSES = CLASSES + [tuple(x.split(':', 1)) for x in '65:3P|6:大号美女|492:女性自慰|7:巨屌|22:手淫|572:跨性别|115:独家|59:贫乳|761:FFM|105:60帧|241:Cosplay|2:乱交群欢|542:佩戴式阳具|99:俄国人|24:公众野战|732:内嵌字幕|21:劲爆重口味|86:卡通|712:无码A|76:双性恋男|72:双龙入洞|43:古典派|12:名人|532:磨豆腐|502:女性高潮|242:娇妻偷吃|482:已认证情侣|139:已认证模特|138:已认证素人|102:巴西人|95:德国人|23:性玩具|18:恋物癖|93:恋足|97:意大利人|20:手交|91:抽烟|19:拳交|592:指交|78:按摩|10:捆绑|100:捷克人|32:搞笑|211:撒尿|891:播客|55:欧洲人|94:法国人|522:浪漫|11:深发女|201:滑稽模仿|89:火辣保姆|141:片场直击|92:男性自慰|31:真人实拍|67:粗暴性爱|42:红毛|562:纹身女|181:老少欢|53:聚会|512:肌肉男|33:脱衣舞|131:舔屄|722:无码B|96:英国人|612:360°|61:视频激情|81:角色扮演|90:试镜|881:赌博|80:轮交|9:金发女|14:集体颜射|121:音乐'.split('|')]

    BLOCK = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl', '偷拍',
             '强奸', '迷奸', 'incest', '乱伦', 'step', '学生', '校园',
             'underage', 'hidden cam', '18岁', '18 year')

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self._good = type(self)._GOOD_HOST
        try:
            if isinstance(extend, dict):
                extend = extend.get('host', '')
            ext = str(extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                ext = ext.rstrip('/')
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {
            'User-Agent': self.UA,
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': self.host + '/',
        }
        self.REFERER = self.host + '/'
        try:
            import requests
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None

    def _fetch(self, path):
        if self.session is None:
            return ''
        cached = type(self)._PAGE_CACHE.get(path)
        if cached and time.time() - cached[0] < 1800:
            return cached[1]
        hosts = list(self.hosts)
        if self._good in hosts:
            hosts.remove(self._good)
            hosts.insert(0, self._good)
        hosts = [h for h in hosts if time.time() - type(self)._BAD.get(h, 0) > 60] or hosts[:1]
        deadline = time.time() + 6
        for host in hosts[:3]:
            left = deadline - time.time()
            if left < 1:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(2, max(1, min(3.5, left - 1))), verify=False)
                r.encoding = 'utf-8'
                # 内容校验: 须含视频卡/播放数据, 防验证页误判成功
                if r.status_code == 200 and (
                        'data-video-vkey' in r.text
                        or 'mediaDefinitions' in r.text):
                    self._good = host
                    type(self)._GOOD_HOST = host
                    self.host = host
                    self.REFERER = host + '/'
                    type(self)._PAGE_CACHE[path] = (time.time(), r.text)
                    return r.text
                type(self)._BAD[host] = time.time()
            except Exception:
                type(self)._BAD[host] = time.time()
                continue
        return cached[1] if cached else ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'do=py' in pic or '@Referer=' in pic:
            return pic
        if '@' in pic.split('://', 1)[1]:
            try:
                return self.proxyUrl({'type': 'img', 'url': pic})
            except Exception:
                return pic
        return pic.replace(' ', '%20') + '@Referer=' + self.REFERER

    def _cards(self, page):
        items, seen = [], set()
        for m in re.finditer(
                r'data-video-vkey="([a-z0-9]+)"(.*?)(?=data-video-vkey=|</ul>)',
                page or '', re.S):
            vkey, body = m.group(1), m.group(2)
            if vkey in seen:
                continue
            im = re.search(r'<img class="videoThumb[^>]*src="([^"]+)"[^>]*'
                           r'alt="([^"]*)"', body, re.S)
            if not im:
                im2 = re.search(r'alt="([^"]*)"[^>]*>', body)
                title = html.unescape(im2.group(1)).strip() if im2 else ''
                pic = ''
            else:
                pic, title = im.group(1), html.unescape(im.group(2)).strip()
            if not title or self._blocked(title):
                continue
            dur = re.search(r'<span class="time">([^<]+)</span>', body)
            seen.add(vkey)
            items.append({
                'vod_id': vkey,
                'vod_name': title[:80],
                'vod_pic': self._pic(pic),
                'vod_remarks': dur.group(1).strip() if dur else '',
            })
            if len(items) >= 24:
                break
        return items

    def _list(self, path, pg):
        items = self._cards(self._fetch(path))
        return {'page': pg, 'pagecount': pg + 1 if items else pg,
                'limit': len(items), 'total': len(items), 'list': items}

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def homeContent(self, filter=False):
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        return {'list': self._cards(self._fetch('/video?o=mv'))}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or 'mv')
        if tid in ('mr', 'mv', 'tr'):
            path = '/video?o=%s&page=%d' % (tid, pg)
        elif tid.isdigit():
            path = '/video?c=%s&page=%d' % (tid, pg)
        else:  # 中文分类名映射
            mp = {n: c for c, n in self.CLASSES}
            tid = mp.get(tid, 'mv')
            return self.categoryContent(tid, pg, filter, extend)
        return self._list(path, pg)

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        path = '/video/search?search=%s&page=%d' % (quote(str(key)), pg)
        return self._list(path, pg)

    def detailContent(self, ids):
        vkey = ids[0] if isinstance(ids, (list, tuple)) else ids
        vkey = str(vkey or '')
        m = re.search(r'viewkey=([a-z0-9]+)', vkey)
        if m:
            vkey = m.group(1)
        page = self._fetch('/view_video.php?viewkey=' + quote(vkey))
        plays = []
        # 逐条取hls原视频线路(数组后段混get_media的mp4条目,整体json解析会断)
        seen = set()
        for q, url in re.findall(
                r'"format":"hls","videoUrl":"([^"]+)","quality":"(\d+)"',
                page):
            url, q = url, q
            plays.append((q, url))
        # 上面捕获顺序为(url,quality)时交换
        fixed = []
        for a, b in plays:
            q, url = (a, b) if a.isdigit() else (b, a)
            url = url.replace('\\/', '/')
            if url.startswith('http') and q not in seen:
                seen.add(q)
                fixed.append((q + 'P', url))
        plays = sorted(fixed, key=lambda x: -int(x[0][:-1]))
        tm = re.search(r'<title>([^<]+)</title>', page)
        title = html.unescape(tm.group(1)).strip() if tm else vkey
        title = re.sub(r'\s*[-|].*Pornhub.*$', '', title, flags=re.I).strip()
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'og:image" content="([^"]+)"', page)
        vod = {
            'vod_id': vkey,
            'vod_name': title[:100],
            'vod_pic': self._pic(pm.group(1) if pm else ''),
            'vod_play_from': '$$$'.join(l for l, _ in plays) or 'Pornhub',
            'vod_play_url': '$$$'.join('播放$' + u for _, u in plays),
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({
                    'User-Agent': self.UA,
                    'Referer': self.host + '/',
                })}

    def proxy(self, param):
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = param or {}
            url = param.get('url', '')
            if param.get('type') != 'img' or not url:
                return [404, 'text/plain', '', {}]
            import requests
            getter = self.session.get if self.session else requests.get
            cands = [url]
            if url.startswith('https://'):
                cands.append('http://' + url[8:])
            for cand in cands:
                try:
                    r = getter(cand, headers={
                        'User-Agent': self.UA,
                        'Accept': 'image/jpeg,image/png,image/*;q=0.8',
                        'Referer': self.REFERER,
                    }, timeout=(2, 5), verify=False)
                    c = r.content or b''
                    if c[:3] == b'\xff\xd8\xff':
                        ct = 'image/jpeg'
                    elif c[:8] == b'\x89PNG\r\n\x1a\n':
                        ct = 'image/png'
                    elif c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                        ct = 'image/webp'
                    else:
                        continue
                    return [200, ct, c, {}]
                except Exception:
                    continue
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    localProxy=proxy
    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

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
