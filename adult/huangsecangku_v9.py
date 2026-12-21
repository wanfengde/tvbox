# -*- coding: utf-8 -*-
# 黄色仓库 v9 - 封面多路(2026-12-21): 8/10分类IP图床proxy单候选改链[weserv->wsrv.nl->原图],aliyun直连不变
# 黄色仓库 v8 - OK影视+ 干净重写(2026-12-20)
# v7问题: 五层补丁(原站+羊壳垫片+v4+v6+v7),v4层RLock锁内发请求
# (deadline7秒,连点分类排队),每实例新建Session逐类握手,总封顶12秒
# 无熔断语义混乱,详情全页扫m3u8广告风险。v8干净重写,镜像实测排序,
# aliyun图床直连,详情只取video标签src。
# 最优一次做全: 锁只护缓存不护网络(用户请求永不排队),类级共享Session
# 连接复用,预取等用户空闲2秒才发/串行/连败3停,快镜像优先(实测排序),
# 单域名(1.0,2.5)紧预算总封顶6秒最多3域名,坏域名熔断60秒,
# 长缓存30分钟+失败回退旧缓存,homeContent零秒只出分类,
# 封面proxyUrl带siteKey或直连/weserv镜像,播放parse:0不探活。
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
    _CACHE = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0
    _RESOLVED = ''

    HOSTS = ('https://hsck123.25img.com', 'https://hsck123.com', 'https://www.hsck123.com')
    CLASSES = [
        ('ycgc', '国产新片'), ('gcjp', '國產舊篇'),
        ('wz', '无码中文字幕'), ('yz', '有码中文字幕'),
        ('rw', '日本无码'), ('ry', '日本有码'),
        ('qp', '骑兵破解'), ('gc', '国产视频'),
        ('om', '欧美高清'), ('dm', '动漫剧情'),
    ]
    BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', '迷奸', '乱伦', 'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    DIRECT_PIC = ('aliyun.cctv05.com',)
    WESERV_PIC = ()
    WESERV_ALL = False
    ANCHORS = ('?type=', '/view/?id=')
    ENTRIES = ()
    KEY = 'huang8'

    def getName(self):
        return '黄色仓库'

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        cls = type(self)
        if cls._RESOLVED and cls._RESOLVED not in self.hosts:
            self.hosts.insert(0, cls._RESOLVED)
        self.host = self.hosts[0]
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'text/html,application/json,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9'}
        self.REFERER = self.host + '/'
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
        try:
            import requests
            with cls._LOCK:
                if cls._SESSION is None:
                    cls._SESSION = requests.Session()
            self.session = cls._SESSION
        except Exception:
            self.session = None
        # 壳缓存里上次胜出域名排前(跨模块重载兜底)
        try:
            saved = self.getCache(self.KEY + ':host')
            if isinstance(saved, str) and saved.startswith('http'):
                saved = saved.rstrip('/')
                if saved not in self.hosts:
                    self.hosts.insert(0, saved)
                else:
                    self.hosts.remove(saved)
                    self.hosts.insert(0, saved)
                self.host = saved
                self.REFERER = saved + '/'
        except Exception:
            pass

    def _shell_get(self, key):
        try:
            v = self.getCache(key)
            if isinstance(v, str) and v:
                return json.loads(v)
        except Exception:
            pass
        return None

    def _shell_set(self, key, data):
        try:
            self.setCache(key, json.dumps(data, ensure_ascii=False))
        except Exception:
            pass

    @staticmethod
    def _cache_key(kind, path, params):
        return kind + '|' + path + '|' + json.dumps(params or {}, sort_keys=True)

    def _order_hosts(self):
        cls = type(self)
        hosts = list(self.hosts)
        if cls._RESOLVED and cls._RESOLVED not in hosts:
            hosts.insert(0, cls._RESOLVED)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        return hosts

    def _mark_bad(self, host):
        cls = type(self)
        # 单域名站不熔断唯一域名,靠紧预算快速失败+旧缓存
        if len(self.hosts) <= 1:
            return
        with cls._LOCK:
            cls._BAD[host] = time.time() + 60
            if cls._GOOD == host:
                cls._GOOD = ''

    def _fetch(self, kind, path, params=None, user=True):
        """kind='api' 返回dict; kind='html' 返回str; 失败返回None/{}。
        锁只护缓存读写,网络请求全在锁外。"""
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return {} if kind == 'api' else ''
        key = self._cache_key(kind, path, params)
        with cls._LOCK:
            hit = cls._CACHE.get(key)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.5 if user else 1.5
        hosts = self._order_hosts()
        tried = []
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            tried.append(host)
            try:
                r = self.session.get(
                    host + path, params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.4))),
                    verify=False)
                data = self._validate(kind, r)
                if data is not None:
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._CACHE[key] = (time.time(), data)
                    self.host = host
                    self.REFERER = host + '/'
                    if user:
                        try:
                            self.setCache(self.KEY + ':host', host)
                        except Exception:
                            pass
                        if kind == 'api':
                            self._shell_set(self.KEY + ':' + key, data)
                    return data
                self._mark_bad(host)
            except Exception:
                self._mark_bad(host)
                continue
        # 已知域名全败: 入口域名现解析轮换域名(黄色仓库3),预算内试一次
        if self.ENTRIES and deadline - time.time() > 1.8:
            new_host = self._resolve_entry(deadline)
            if new_host and new_host not in tried:
                try:
                    r = self.session.get(
                        new_host + path, params=params,
                        headers=dict(self.headers, Referer=new_host + '/'),
                        timeout=(1.0, max(0.8, deadline - time.time() - 0.4)),
                        verify=False)
                    data = self._validate(kind, r)
                    if data is not None:
                        with cls._LOCK:
                            cls._GOOD = new_host
                            cls._CACHE[key] = (time.time(), data)
                        self.host = new_host
                        self.REFERER = new_host + '/'
                        try:
                            self.setCache(self.KEY + ':host', new_host)
                        except Exception:
                            pass
                        return data
                except Exception:
                    pass
        elif self.ENTRIES:
            self._resolve_entry_async()
        if hit:
            return hit[1]
        if kind == 'api':
            shell = self._shell_get(self.KEY + ':' + key)
            if isinstance(shell, dict) and shell.get('list'):
                return shell
            return {}
        return ''

    def _validate(self, kind, r):
        if r is None or r.status_code != 200:
            return None
        text = r.text or ''
        if kind == 'api':
            if text.strip().startswith('err'):
                # 站方禁用该接口(如奥斯卡搜索): 有效空结果,不熔断域名
                return {'code': 1, 'list': [], 'total': 0, 'pagecount': 1}
            try:
                data = json.loads(text)
            except Exception:
                return None
            if isinstance(data, dict) and isinstance(data.get('list'), list) \
                    and str(data.get('code')) in ('1', 'None'):
                return data
            return None
        if len(text) < 500:
            return None
        low = text[:4000].lower()
        for w in ('checkpoint', 'just a moment', 'cf-challenge',
                  'verify you are human', '系统安全验证', '滑动验证'):
            if w in low:
                return None
        if self.ANCHORS and not any(a in text for a in self.ANCHORS):
            return None
        return text

    def _resolve_entry(self, deadline=None):
        cls = type(self)
        for entry in self.ENTRIES:
            remain = (deadline - time.time()) if deadline else 3
            if remain < 1.2:
                break
            try:
                r = self.session.get(
                    entry + '/', headers=self.headers,
                    timeout=(1.0, max(0.8, min(2.0, remain - 0.8))),
                    verify=False, allow_redirects=False)
                loc = r.headers.get('Location', '') or ''
                p = urlparse(loc)
                if p.scheme and p.netloc and all(
                        urlparse(e).netloc not in p.netloc for e in self.ENTRIES):
                    host = '%s://%s' % (p.scheme, p.netloc)
                    with cls._LOCK:
                        cls._RESOLVED = host
                    return host
            except Exception:
                continue
        return ''

    def _resolve_entry_async(self):
        cls = type(self)
        with cls._LOCK:
            if getattr(cls, '_RESOLVING', False):
                return
            cls._RESOLVING = True

        def run():
            try:
                self._resolve_entry(time.time() + 4)
            finally:
                with cls._LOCK:
                    cls._RESOLVING = False
        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            with cls._LOCK:
                cls._RESOLVING = False

    def _api(self, params, user=True):
        return self._fetch('api', '/api.php/provide/vod/', params, user=user)

    def _page(self, path, user=True):
        return self._fetch('html', path, None, user=user)

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http'):
            return pic
        host = urlparse(pic).netloc
        if any(h in host for h in self.DIRECT_PIC):
            return pic
        if self.WESERV_ALL or any(h in host for h in self.WESERV_PIC):
            # 海外轮换/IP图床手机直连不通: weserv镜像服务端抓图,w=400控体积
            p = urlparse(pic)
            src = ('ssl:' if p.scheme == 'https' else '') + p.netloc + p.path
            return ('https://images.weserv.nl/?url=' + quote(src, safe='')
                    + '&w=400&output=jpg')
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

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

    def _prefetch_jobs(self):
        return []

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True
        jobs = self._prefetch_jobs()
        if not jobs:
            return

        def run():
            fails = 0
            for kind, path, params in jobs:
                if fails >= 3:
                    break
                key = self._cache_key(kind, path, params)
                with cls._LOCK:
                    hit = cls._CACHE.get(key)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                data = self._fetch(kind, path, params, user=False)
                fails = fails + 1 if not data else 0
                time.sleep(0.15)
        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.host + '/'})}

    def _pic_candidates(self, url):
        # 封面多路: weserv网关->wsrv.nl别名网关->原图直连,单网关被墙不全灭
        out = []
        p = urlparse(url)
        src = ('ssl:' if p.scheme == 'https' else '') + p.netloc + p.path
        for domain in ('images.weserv.nl', 'wsrv.nl'):
            out.append('https://%s/?url=%s&w=400&output=jpg'
                       % (domain, quote(src, safe='')))
        out.append(url)
        return out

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
            for cand in self._pic_candidates(url):
                try:
                    r = getter(cand, headers={'User-Agent': self.UA,
                                        'Referer': self.REFERER,
                                        'Accept': 'image/jpeg,image/png,image/*'},
                               timeout=(1.2, 3.0), verify=False)
                except Exception:
                    continue
                c = r.content or b''
                if c[:3] == b'\xff\xd8\xff':
                    return [200, 'image/jpeg', c, {}]
                if c[:8] == b'\x89PNG\r\n\x1a\n':
                    return [200, 'image/png', c, {}]
                if c[:4] == b'GIF8':
                    return [200, 'image/gif', c, {}]
                if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                    return [200, 'image/webp', c, {}]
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

    # ---- 黄色仓库 HTML 站 ----
    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _parse_list(self, page):
        items, seen = [], set()
        pattern = re.compile(
            r'stui-vodlist__thumb[^>]*href="/view/\?id=([A-Za-z0-9]+)"'
            r'[^>]*title="([^"]*)"[^>]*data-original="([^"]*)"')
        for m in pattern.finditer(page or ''):
            vid, title = m.group(1), self._clean(m.group(2))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title[:100],
                          'vod_pic': self._pic(m.group(3)),
                          'vod_remarks': ''})
            if len(items) >= 24:
                break
        return items

    def _prefetch_jobs(self):
        return [('html', '/?type=%s&p=1' % tid, None)
                for tid, _ in self.CLASSES]

    def homeVideoContent(self):
        items = self._parse_list(self._page('/?type=ycgc&p=1'))
        self._start_prefetch()
        return {'list': items}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or '')
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        page = self._page('/?type=%s&p=%s' % (tid, pg))
        items = self._parse_list(page)
        m = re.search(r'totalPages:\s*(\d+)', page or '')
        pagecount = int(m.group(1)) if m else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': 24, 'total': pagecount * (len(items) or 24)}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'id=([A-Za-z0-9]+)', raw) or re.search(r'([A-Za-z0-9]+)', raw)
        vid = m.group(1) if m else raw
        page = self._page('/view/?id=%s' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split(' - ')[0].strip() if tm else ''
        if self._blocked(title):
            return {'list': []}
        pm = re.search(r'video_img"\s+alt="([^"]+)"', page)
        # 只取video标签src原视频,不全页扫m3u8(广告同格式混入)
        vm = re.search(r'<video[^>]*\ssrc="(https?://[^"]+\.m3u8[^"]*)"', page)
        play = html.unescape(vm.group(1)) if vm else ''
        if not play:
            mm = re.search(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page)
            play = html.unescape(mm.group(1)) if mm else ''
        return {'list': [{
            'vod_id': vid, 'vod_name': title[:100],
            'vod_pic': self._pic(pm.group(1)) if pm else '',
            'type_name': '黄色仓库', 'vod_content': '',
            'vod_play_from': '黄色仓库',
            'vod_play_url': ('播放$' + play) if play else ''}]}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key)):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        page = self._page('/?p=%s&search2=ndafeoafa&search=%s'
                          % (pg, quote(str(key))))
        items = self._parse_list(page)
        return {'list': items, 'page': pg, 'pagecount': pg,
                'limit': 24, 'total': len(items)}
