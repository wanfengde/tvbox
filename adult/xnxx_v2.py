# -*- coding: utf-8 -*-
# XNXX v2 - OK影视+ 干净重写(2026-12-20 真机分类打不开)
# v1问题: 每实例新建Session逐类DNS+TLS握手,单域名(2,5)x3最长21秒,
# 无熔断每类重试坏域名,缓存仅300秒,镜像顺序未按实测(ar部分404)。
# v2最优: 锁只护缓存不护网络,类级共享Session连接复用,预取等空闲2秒,
# 镜像按实测最坏延迟排序ru>india>ar>主站,单域名(1.0,2.5)快速切换,
# 总封顶6秒最多3域名,坏域名熔断60秒,长缓存30分钟+失败回退旧缓存。
# 与X视频同公司，镜像模式同构：xnxx-india/xnxx-ru/xnxx-ar 不跳回主站，
# 分类 /search/<tag>[/<pg>]、最佳 /best、详情 /video-<eid>/<slug> 路径一致（已实测）。
# 单请求顺序试域名、锁定胜出、总封顶7秒，禁止竞速放大。
# 封面图床 thumb-cdn77.xnxx-cdn.com 换 thumbs-gcore.xnxx-cdn.com 同路径同图直连
# （学X视频 thumbs-gcore 做法，gcore国内可达）；其余图走proxyUrl带siteKey。
# 详情只取 setVideoHLS/UrlHigh/UrlLow 原视频线路，不扫全页防广告。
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
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0

    def getName(self):
        return 'XNXX'

    HOSTS = ('https://www.xnxx-ru.com',
             'https://www.xnxx-india.com',
             'https://www.xnxx-ar.com',
             'https://www.xnxx.com')

    CLASSES = [
        ('best', '最佳'), ('asian', '亚洲'), ('japanese', '日本'),
        ('korean', '韩国'), ('amateur', '素人'), ('milf', '熟女'),
        ('big-tits', '巨乳'), ('lesbian', '女同'), ('anal', '肛交'),
        ('blowjob', '口交'), ('creampie', '中出'), ('cumshot', '颜射'),
        ('latina', '拉丁'), ('ebony', '黑人'), ('indian', '印度'),
        ('arab', '阿拉伯'), ('pov', '第一视角'), ('mature', '成熟'),
        ('stockings', '丝袜'), ('lingerie', '内衣'), ('hardcore', '硬核'),
    ]

    BLOCK = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl', '偷拍',
             '强奸', '迷奸', 'incest', '乱伦', 'step', '学生', '校园',
             'underage', 'hidden cam', '18-year', '18 year', '18yo',
             'школьниц', 'подрост', 'малолет', 'изнасилов', 'инцест')

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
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
        except Exception:
            self.session = None

    def _fetch(self, path, user=True):
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return ''
        with cls._LOCK:
            hit = cls._PAGE_CACHE.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.5 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + path,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200 and (
                        'thumb-block' in r.text
                        or 'setVideoUrl' in r.text):
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._PAGE_CACHE[path] = (time.time(), r.text)
                    self.host = host
                    self.REFERER = host + '/'
                    return r.text
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
            except Exception:
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
                continue
        return hit[1] if hit else ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if not pic.startswith('http') or 'do=py' in pic:
            return pic
        # 图床镜像直连（同路径同图，gcore国内可达，学X视频做法）
        if 'thumb-cdn77.xnxx-cdn.com' in pic:
            return pic.replace('thumb-cdn77.xnxx-cdn.com',
                               'thumbs-gcore.xnxx-cdn.com')
        if 'thumbs-gcore' in pic:
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            pass
        try:
            base = self.getProxyUrl() or ''
            key = getattr(self, 'siteKey', '') or ''
            if base:
                sep = '&' if '?' in base else '?'
                return (base + sep + 'siteKey=' + quote(key, safe='')
                        + '&type=img&url=' + quote(pic, safe=''))
        except Exception:
            pass
        return pic

    def _cards(self, page):
        items, seen = [], set()
        pat = re.compile(
            r'<div id="video_([a-z0-9]+)"[^>]*class="thumb-block[^"]*"[^>]*>'
            r'(.*?)(?=<div id="video_|</div>\s*</div>\s*<div class="pagination|$)',
            re.S)
        for eid, body in pat.findall(page or ''):
            if eid in seen:
                continue
            am = re.search(
                r'<a href="(/video-[^"]+)"[^>]*title="([^"]*)"', body)
            if not am:
                am2 = re.search(r'<p><a href="(/video-[^"]+)"[^>]*>(.*?)</a>',
                                body, re.S)
                if not am2:
                    continue
                href = am2.group(1)
                title = html.unescape(
                    re.sub(r'<[^>]+>', '', am2.group(2))).strip()
            else:
                href, title = am.group(1), html.unescape(am.group(2)).strip()
            if not title or self._blocked(title):
                continue
            pic = ''
            pm = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if pm:
                pic = pm.group(1)
            hd = ''
            hm = re.search(r'video-hd[^>]*>(?:<[^>]+>)*\s*(\d+p)', body)
            if hm:
                hd = hm.group(1)
            seen.add(eid)
            items.append({
                'vod_id': href,
                'vod_name': title[:80],
                'vod_pic': self._pic(pic),
                'vod_remarks': hd,
            })
            if len(items) >= 24:
                break
        if items:
            return items
        # /best 页结构: id="video-thumb-<eid>", 标题在 img alt
        pat2 = re.compile(
            r'id="video-thumb-([a-z0-9]+)"[^>]*class="thumb-block[^"]*"'
            r'(.*?)(?=id="video-thumb-|$)', re.S)
        for eid, body in pat2.findall(page or ''):
            if eid in seen or len(items) >= 24:
                continue
            am = re.search(r'href="(/video-[^"]+)"', body)
            tm = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            if not am or not tm:
                continue
            title = html.unescape(tm.group(1)).strip()
            if not title or self._blocked(title):
                continue
            pic = ''
            pm = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if pm:
                pic = pm.group(1)
            seen.add(eid)
            items.append({
                'vod_id': am.group(1),
                'vod_name': title[:80],
                'vod_pic': self._pic(pic),
                'vod_remarks': '',
            })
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
        self._start_prefetch()
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._cards(self._fetch('/best'))
        self._start_prefetch()
        return {'list': items}

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True

        def run():
            fails = 0
            for tid, _name in self.CLASSES:
                if fails >= 3:
                    break
                path = '/best' if tid == 'best' else '/search/' + tid
                with cls._LOCK:
                    hit = cls._PAGE_CACHE.get(path)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                page = self._fetch(path, user=False)
                fails = fails + 1 if not page else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        if isinstance(tid, int) and 0 <= tid < len(self.CLASSES):
            tid = self.CLASSES[tid][0]
        tid = str(tid or 'best')
        if tid.isdigit() and int(tid) < len(self.CLASSES) and \
                tid not in [c for c, _ in self.CLASSES]:
            tid = self.CLASSES[int(tid)][0]
        mp = {n: c for c, n in self.CLASSES}
        if tid in mp:
            tid = mp[tid]
        if tid == 'best':
            path = '/best'
        else:
            path = '/search/%s' % quote(tid)
            if pg > 1:
                path += '/%d' % (pg - 1)
        return self._list(path, pg)

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        path = '/search/%s' % quote(str(key).replace(' ', '-'))
        if pg > 1:
            path += '/%d' % (pg - 1)
        return self._list(path, pg)

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        href = str(href or '')
        path = urlparse(href).path if href.startswith('http') else href
        page = self._fetch(path)
        plays = []
        for name, label in (('setVideoHLS', 'HLS'),
                            ('setVideoUrlHigh', '高清'),
                            ('setVideoUrlLow', '标清')):
            m = re.search(name + r"\('([^']+)'\)", page)
            if m and m.group(1).startswith('http'):
                plays.append((label, m.group(1)))
        tm = re.search(r"setVideoTitle\('([^']*)'\)", page)
        if not tm:
            tm = re.search(r'<title>([^<]+)</title>', page)
        title = html.unescape(tm.group(1)).strip() if tm else href
        title = re.sub(r'\s*[-|].*XNXX.*$', '', title, flags=re.I).strip()
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'og:image" content="([^"]+)"', page)
        vod = {
            'vod_id': href,
            'vod_name': title[:100],
            'vod_pic': self._pic(pm.group(1) if pm else ''),
            'vod_play_from': '$$$'.join(l for l, _ in plays) or 'XNXX',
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
            cands = [url]
            if 'thumb-cdn77.xnxx-cdn.com' in url:
                cands.insert(0, url.replace('thumb-cdn77.xnxx-cdn.com',
                                             'thumbs-gcore.xnxx-cdn.com'))
            import requests
            getter = self.session.get if self.session else requests.get
            for cand in cands[:2]:
                try:
                    r = getter(cand, headers={
                        'User-Agent': self.UA,
                        'Accept': 'image/jpeg,image/png,image/*;q=0.8',
                        'Referer': self.REFERER,
                    }, timeout=(3, 6), verify=False)
                    c = r.content or b''
                    if c[:3] == b'\xff\xd8\xff':
                        return [200, 'image/jpeg', c, {}]
                    if c[:8] == b'\x89PNG\r\n\x1a\n':
                        return [200, 'image/png', c, {}]
                    if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                        return [200, 'image/webp', c, {}]
                except Exception:
                    continue
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
