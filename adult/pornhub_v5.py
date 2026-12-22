# pornhub_v5 fix(2026-12-22):两击才拉黑45s不清好域名;好域名永远第一+原地重试一次;connect>=2s;页面/封面分Session池+封面3并发限流+缓存;封面proxyUrl({'type':'img','url':pic})优先(@Referer兜底);详情封面og:image多写法+twitter:image+poster+列表缓存兜底;homeContent硬编码秒回;播放parse0无探测。(原v5封面直连说明作废)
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
import threading
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    _GOOD_HOST = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _FAIL = {}
    _PIC_CACHE = {}
    _IMG_SESSION = None
    _IMG_SEM = threading.BoundedSemaphore(3)
    _IMG_CACHE = {}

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
            'Accept-Encoding': 'gzip',
            'Referer': self.host + '/',
        }
        self.REFERER = self.host + '/'
        try:
            import requests
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
                if type(self)._IMG_SESSION is None:
                    type(self)._IMG_SESSION = requests.Session()
            self.session = type(self)._SESSION
            self.img_session = type(self)._IMG_SESSION
        except Exception:
            self.session = None
            self.img_session = None

    def _fetch(self, path):
        cls = type(self)
        if self.session is None:
            return ''
        with cls._LOCK:
            cached = cls._PAGE_CACHE.get(path)
        if cached and time.time() - cached[0] < 1800:
            return cached[1]
        # 好域名永远第一+原地重试一次,不因拉黑降级/清记忆;其余拉黑期内排最后。
        # 两击(连败2次)才拉黑45s。connect>=2s防国内TCP+TLS误杀。
        good = cls._GOOD_HOST if cls._GOOD_HOST in self.hosts else ''
        now = time.time()
        rest = [h for h in self.hosts if h != good]
        rest.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        attempts = (([good, good] if good else []) + rest)[:5]
        deadline = time.time() + 10
        for host in attempts:
            left = deadline - time.time()
            if left < 2.5:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(2.0, max(1.0, min(3.0, left - 2.0))),
                    verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200 and (
                        'data-video-vkey' in r.text
                        or 'mediaDefinitions' in r.text):
                    with cls._LOCK:
                        cls._GOOD_HOST = host
                        cls._BAD.pop(host, None)
                        cls._FAIL.pop(host, None)
                        cls._PAGE_CACHE[path] = (time.time(), r.text)
                    self._good = host
                    self.host = host
                    self.REFERER = host + '/'
                    return r.text
                self._note_fail(host)
            except Exception:
                self._note_fail(host)
                continue
        return cached[1] if cached else ''

    def _note_fail(self, host):
        cls = type(self)
        with cls._LOCK:
            cls._FAIL[host] = cls._FAIL.get(host, 0) + 1
            if cls._FAIL[host] >= 2:
                cls._BAD[host] = time.time() + 45
            # 不清 _GOOD_HOST

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http') or 'do=py' in pic:
            return pic
        pic = pic.split('@Referer=')[0].replace(' ', '%20')
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic + '@Referer=' + self.REFERER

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
            if not pic:
                dm = re.search(r'data-(?:src|thumb|thumb_url)="([^"]+)"', body)
                pic = dm.group(1) if dm else ''
            dur = re.search(r'<span class="time">([^<]+)</span>', body)
            seen.add(vkey)
            if pic:
                type(self)._PIC_CACHE[vkey] = html.unescape(pic)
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
                'limit': 24, 'total': len(items), 'list': items}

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

    def _detail_pic(self, page, vkey):
        page = page or ''
        pats = (
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']',
            r'poster=["\']([^"\']+)["\']',
            r'"poster"\s*:\s*"([^"]+)"',
            r'"thumb"\s*:\s*"([^"]+)"',
            r'<img[^>]+class="[^"]*videoThumb[^"]*"[^>]+src="([^"]+)"',
            r'(https?://pix-[^"\'\\ ]+\.phncdn\.com/[^"\'\\ ]+?\.jpg[^"\'\\ ]*)',
        )
        for pat in pats:
            m = re.search(pat, page, re.I)
            if m:
                url = html.unescape(m.group(1)).replace('\\/', '/')
                if url.startswith('//'):
                    url = 'https:' + url
                if url.startswith('http'):
                    return url
        return type(self)._PIC_CACHE.get(vkey, '')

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
        pic = self._detail_pic(page, vkey)
        vod = {
            'vod_id': vkey,
            'vod_name': title[:100],
            'vod_pic': self._pic(pic),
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
            cls = type(self)
            with cls._LOCK:
                cached = cls._IMG_CACHE.get(url)
            if cached:
                return [200, cached[0], cached[1], {}]
            sess = getattr(self, 'img_session', None) or self.session
            getter = sess.get if sess else requests.get
            cands = [url]
            if url.startswith('https://'):
                cands.append('http://' + url[8:])
            if not cls._IMG_SEM.acquire(timeout=6):
                return [404, 'text/plain', '', {}]
            try:
                return self._proxy_fetch(getter, cands, url)
            finally:
                cls._IMG_SEM.release()
        except Exception:
            return [404, 'text/plain', '', {}]

    def _img_store(self, url, ct, c):
        cls = type(self)
        with cls._LOCK:
            if len(cls._IMG_CACHE) > 200:
                cls._IMG_CACHE.clear()
            cls._IMG_CACHE[url] = (ct, c)

    def _proxy_fetch(self, getter, cands, url):
        try:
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
                    self._img_store(url, ct, c)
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
