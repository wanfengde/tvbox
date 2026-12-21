# -*- coding: utf-8 -*-
# 麻豆 v10 - 封面多路(2026-12-21): IP图床weserv单网关改proxyUrl链[weserv->wsrv.nl->原图],aliyun直连不变
# 麻豆视频 v9 - 真机暂无数据修复(2026-12-20)
# v8真因: 三端点全是91md.me同一域名(http/https/www),该域名在用户国内
# 网络不可达时全军覆没,VM代理下却全通。v9加同库真镜像bt4.cc/madou.io
# (total/分类/详情/搜索与91md逐项一致实证),三域名http优先轮换,
# 旧壳缓存的胜出域名不再沿用(KEY换madou9且只认清单内域名),
# 连接预算1.2秒+读1.6秒(海外CF握手),空列表视为镜像失效继续换域名,
# 首页/搜索按type_id剔除海角(8)/萝莉社(29)及example.com广告条目,
# 非aliyun图床全走weserv镜像,Accept-Encoding只报gzip/deflate防br解码问题。
# v7问题: 无共享Session逐类握手,实例缓存新实例即丢,单域名(2,6)无熔断/
# 无预取/无回退,封面双层补丁(v6+v7),新条目vod_play_url裸URL无集名,
# IP:8443图床走手机代理抓图失败。v8: http端点优先+https+www三镜像,
# aliyun图床直连,IP图床weserv镜像,裸URL补集名;分类剔除海角社区,
# API另有萝莉社分类不纳入。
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

    HOSTS = ('http://bt4.cc', 'http://madou.io', 'http://91md.me',
             'https://bt4.cc', 'https://madou.io', 'https://91md.me',
             'http://www.bt4.cc', 'http://www.madou.io')
    CLASSES = [
        ('1', '麻豆视频'), ('2', '91制片厂'), ('3', '天美传媒'),
        ('4', '蜜桃传媒'), ('5', '皇家华人'), ('6', '星空传媒'),
        ('7', '精东影业'), ('9', '成人头条'), ('10', '乌鸦传媒'),
        ('20', '兔子先生'), ('21', '杏吧原创'), ('22', '玩偶姐姐'),
        ('23', 'mini传媒'), ('24', '大象传媒'), ('25', '91视频'),
        ('26', 'PsychoPorn'), ('27', '糖心Vlog'), ('30', '性视界'),
    ]
    BLOCK = ('萝莉', '幼女', '未成年', '学生', '少女', '校园', '偷拍', '强奸', '乱伦', '迷奸', '初中', '高中', '校服', '海角')
    DIRECT_PIC = ('aliyun.cctv05.com',)
    WESERV_PIC = ('23.225.11.173',)
    WESERV_ALL = True
    ANCHORS = ()
    ENTRIES = ()
    KEY = 'madou9'

    def getName(self):
        return '麻豆视频'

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
                        'Accept-Language': 'zh-CN,zh;q=0.9',
                        'Accept-Encoding': 'gzip, deflate'}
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
                    try:
                        ad = requests.adapters.HTTPAdapter(
                            pool_connections=4, pool_maxsize=8, max_retries=0)
                        cls._SESSION.mount('http://', ad)
                        cls._SESSION.mount('https://', ad)
                    except Exception:
                        pass
            self.session = cls._SESSION
        except Exception:
            self.session = None
        # 壳缓存里上次胜出域名排前(跨模块重载兜底)
        try:
            saved = self.getCache(self.KEY + ':host')
            if isinstance(saved, str) and saved.rstrip('/') in self.hosts:
                saved = saved.rstrip('/')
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
        read_cap = 1.6 if user else 1.1
        conn_cap = 1.2 if user else 0.9
        hosts = self._order_hosts()
        tried = []
        for host in hosts[:4 if user else 3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            tried.append(host)
            try:
                r = self.session.get(
                    host + path, params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(min(conn_cap, max(0.4, remain - 0.9)),
                                 max(0.6, min(read_cap,
                                              remain - conn_cap - 0.2))),
                    verify=False)
                data = self._validate(kind, r, params)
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

    def _validate(self, kind, r, params=None):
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
                # 分类/详情空列表多为镜像失效(closed/错库),换域名再试;
                # 搜索空结果是正常结果,不熔断
                p = params or {}
                if not data['list'] and (p.get('t') or p.get('ids')):
                    return None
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
        # 非aliyun图床走proxyUrl候选链(weserv->wsrv.nl->原图),
        # 不再单押weserv网关直连(2026-12-21封面审计)
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

    @staticmethod
    def _pg(pg):
        try:
            if isinstance(pg, dict):
                pg = pg.get('pg') or pg.get('page') or 1
            return max(1, int(float(str(pg).strip())))
        except Exception:
            return 1

    @staticmethod
    def _int(v, default=0):
        try:
            return int(float(str(v)))
        except Exception:
            return default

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
    AC = 'videolist'

    def _items(self, data):
        items = []
        for v in (data.get('list') or []):
            title = html.unescape(str(v.get('vod_name') or '')).strip()
            if not title or self._blocked(title):
                continue
            if str(v.get('type_id') or '') in ('8', '29'):
                continue
            if 'example.com' in str(v.get('vod_play_url') or ''):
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
                for tid in [c for c, _ in self.CLASSES]]

    def homeVideoContent(self):
        items = self._items(self._api({'ac': self.AC, 'pg': 1}))
        self._start_prefetch()
        return {'list': items}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        if isinstance(tid, dict):
            tid = tid.get('tid') or tid.get('type_id') or tid.get('id') or ''
        tid = str(tid or '').strip()
        if tid.startswith('{'):
            try:
                d = json.loads(tid)
                tid = str(d.get('tid') or d.get('type_id') or '')
            except Exception:
                pass
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        if tid not in [c for c, _ in self.CLASSES]:
            tid = '1'

        data = self._api({'ac': self.AC, 't': tid, 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': self._int(data.get('pagecount'), pg) or pg,
                'limit': 24,
                'total': self._int(data.get('total'), len(items)),
                'list': items}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(str(key)):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        data = self._api({'ac': self.AC, 'wd': str(key), 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': self._int(data.get('pagecount'), pg) or pg,
                'limit': 24,
                'total': self._int(data.get('total'), len(items)),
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
        vid = ids[0] if isinstance(ids, (list, tuple)) and ids else ids
        if isinstance(vid, dict):
            vid = vid.get('vod_id') or vid.get('id') or ''
        vid = str(vid or '').strip().strip('[]"\' ')
        vid = vid.split(',')[0].strip()
        data = self._api({'ac': 'detail', 'ids': vid})
        lst = data.get('list') or []
        if not lst:
            return {'list': []}
        v = lst[0]
        title = html.unescape(str(v.get('vod_name') or '')).strip()
        if self._blocked(title) or str(v.get('type_id') or '') in ('8', '29'):
            return {'list': []}
        return {'list': [{
            'vod_id': str(v.get('vod_id') or vid),
            'vod_name': title[:100],
            'vod_pic': self._pic(v.get('vod_pic')),
            'type_name': str(v.get('type_name') or ''),
            'vod_content': re.sub(r'<[^>]+>', '',
                                  str(v.get('vod_content') or ''))[:500],
            'vod_play_from': str(v.get('vod_play_from') or '麻豆视频'),
            'vod_play_url': self._play_eps(v.get('vod_play_url')),
        }]}
