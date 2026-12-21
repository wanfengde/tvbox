# -*- coding: utf-8 -*-
# 黄色仓库3 v10补丁 - 封面多路+域名再轮换(2026-12-21): 现行222.019hsck.cc排前,KEY升版弃旧胜出域名,入口解析预算放宽,封面proxyUrl链[weserv->wsrv.nl->原图]
# 黄色仓库3 v10 - 域名轮换适配(2026-12-21 巡检发现全分类空+首类20秒)
# v9失效: 实际域名018->019系列(111.019hsck.cc),旧018 http回423字节壳页,
# 入口解析正则写死018且预算被旧域名吃光。v10: 019排前(http免握手),
# 入口正则泛化\d{3}hsck,018保留兜底。其余最优配置沿用v9。
# v7问题(实测全挂): 实际域名已轮换到222.018hsck.cc,旧域名444/333全排
# 前面且301跳首页,v4层把首页HTML当成功缓存30分钟并锁内发请求,解析出
# 新域名后同路径仍命中旧HTML缓存,12分类全空/首类25.9秒。v8: 现域名
# http优先+https,全败才入口55ck.net/hsck.pw现解析轮换域名,内容校验
# 认JSON不认HTML,父分类串行合并子分类(预取子分类),IP图床weserv。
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

    HOSTS = ('http://222.019hsck.cc', 'https://222.019hsck.cc', 'http://111.019hsck.cc', 'https://111.019hsck.cc')  # 2026-12-21实测222.019现行(入口301+API JSON),111.019只回壳页
    CLASSES = [
        ('1', '日韩AV'), ('2', '国产系列'), ('3', '欧美'),
        ('4', '成人动漫'), ('8', '无码中文字幕'), ('9', '有码中文字幕'),
        ('10', '日本无码'), ('7', '日本有码'), ('26', '骑兵破解'),
        ('15', '国产视频'), ('21', '欧美高清'), ('22', '动漫剧情'),
    ]
    BLOCK = ('萝莉', '幼女', '未成年', '学生', '少女', '校园', '偷拍', '强奸', '乱伦', '迷奸', '初中', '高中', '校服', '海角')
    DIRECT_PIC = ('aliyun.cctv05.com',)
    WESERV_PIC = ('23.225.11.173',)
    WESERV_ALL = False
    ANCHORS = ()
    ENTRIES = ('https://55ck.net', 'https://hsck.pw', 'https://63ck.net', 'https://68ck.net', 'https://hsck.tv')
    KEY = 'hsck559'  # 升版: 弃壳缓存旧胜出域名(111.019/333.018已失效)

    def getName(self):
        return '黄色仓库3'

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
                if saved in self.hosts:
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
                    timeout=(2.0, max(0.8, min(3.0, remain - 0.8))),  # 入口TLS实测2-3s,连接预算1.0必败
                    verify=False, allow_redirects=False)
                loc = r.headers.get('Location', '') or ''
                if not loc:
                    m = re.search(r'https?://[a-z0-9.\-]+\.\d{3}hsck\.cc', r.text or '')
                    loc = m.group(0) if m else ''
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
        # 非aliyun图床走proxyUrl候选链(weserv->wsrv.nl->原图),
        # 不再单押weserv网关直连(2026-12-21封面审计)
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

    # ---- MacCMS API 站 ----
    AC = 'detail'

    def _items(self, data):
        items = []
        for v in (data.get('list') or []):
            title = html.unescape(str(v.get('vod_name') or '')).strip()
            if not title or self._blocked(title):
                continue
            items.append({
                'vod_id': str(v.get('vod_id') or ''),
                'vod_name': title[:100],
                'vod_pic': self._pic(v.get('vod_pic')),
                'vod_remarks': str(v.get('vod_remarks') or ''),
            })
            if len(items) >= 24:
                break
        return items

    def _prefetch_jobs(self):
        return [('api', '/api.php/provide/vod/',
                 {'ac': self.AC, 't': tid, 'pg': 1})
                for tid in ['8', '9', '10', '7', '26', '15', '21', '22']]

    def homeVideoContent(self):
        items = self._items(self._api({'ac': self.AC, 'pg': 1}))
        self._start_prefetch()
        return {'list': items}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or '')
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        subs = self.PARENT_SUBS.get(tid)
        if subs:
            # 父分类合并子分类: 串行抓(预取已缓存子分类时秒回),不并行放大
            merged, seen, total, pagecount = [], set(), 0, pg
            for sub in subs:
                data = self._api({'ac': self.AC, 't': sub, 'pg': pg})
                total += int(data.get('total') or 0)
                pagecount = max(pagecount, int(data.get('pagecount') or pg))
                for it in self._items(data):
                    if it['vod_id'] not in seen:
                        seen.add(it['vod_id'])
                        merged.append(it)
            return {'page': pg, 'pagecount': pagecount, 'limit': 24,
                    'total': total, 'list': merged[:24]}

        data = self._api({'ac': self.AC, 't': tid, 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': int(data.get('pagecount') or pg),
                'limit': 24,
                'total': int(data.get('total') or len(items)),
                'list': items}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key)):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        data = self._api({'ac': self.AC, 'wd': str(key), 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': int(data.get('pagecount') or pg),
                'limit': 24,
                'total': int(data.get('total') or len(items)),
                'list': items}

    def _play_eps(self, play_url):
        # 只取vod_play_url原线路;裸URL补集名;广告集名剔除;同线路去重
        lines = []
        for line in str(play_url or '').split('$$$'):
            eps, seen = [], set()
            for part in line.split('#'):
                part = part.strip()
                if not part:
                    continue
                if '$' in part:
                    name, url = part.split('$', 1)
                elif part.startswith('http'):
                    name, url = '播放', part
                else:
                    continue
                name, url = name.strip() or '播放', url.strip()
                if not url.startswith('http') or url in seen:
                    continue
                if self._blocked(name) or '广告' in name or '推广' in name:
                    continue
                seen.add(url)
                eps.append('%s$%s' % (name, url))
            if eps:
                lines.append('#'.join(eps))
        return '$$$'.join(lines)

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else ids
        vid = str(vid or '').strip()
        data = self._api({'ac': 'detail', 'ids': vid})
        lst = data.get('list') or []
        if not lst:
            return {'list': []}
        v = lst[0]
        title = html.unescape(str(v.get('vod_name') or '')).strip()
        if self._blocked(title):
            return {'list': []}
        return {'list': [{
            'vod_id': str(v.get('vod_id') or vid),
            'vod_name': title[:100],
            'vod_pic': self._pic(v.get('vod_pic')),
            'type_name': str(v.get('type_name') or ''),
            'vod_content': re.sub(r'<[^>]+>', '',
                                  str(v.get('vod_content') or ''))[:500],
            'vod_play_from': str(v.get('vod_play_from') or '黄色仓库3'),
            'vod_play_url': self._play_eps(v.get('vod_play_url')),
        }]}

    PARENT_SUBS = {'1': ['7', '8', '9', '10'], '2': ['15', '26'],
                   '3': ['21'], '4': ['22']}
