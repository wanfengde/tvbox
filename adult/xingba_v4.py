# -*- coding: utf-8 -*-
# 杏吧 v4 - OK影视+ 干净重写(2026-12-20 真机只有首分类能开)
# v3问题: 预取与用户请求共用串行锁且锁内发请求,慢网络下用户分类排队等预取;
# 预取间隔0.5s全分类需30s+,用户连点时多数未缓存,逐类超时。
# v4最优一次做全: 锁只护缓存不护网络(用户请求永不排队等预取),
# 类级共享Session连接复用,预取等用户空闲2秒才发且短预算/独立失败计数,
# 镜像按实测最坏延迟排序(http端点免TLS在前),单域名(1.0,2.2)快速切换,
# 总封顶6秒最多3域名,坏域名熔断60秒,分类长缓存30分钟+失败回退旧缓存,
# 壳缓存持久化兜底(跨模块重载),homeContent零秒只出分类。
# MacCMS采集API多镜像同数据;分类静态内嵌(已剔除偷拍/强奸乱伦/教师学生/
# 人兽/家庭乱伦/学生空姐及父级分区),标题过滤未成年/非自愿词。
# 封面图床直连;详情只取vod_play_url原线路,播放parse:0不探活。
import html
import json
import re
import sys
import threading
import time
from urllib.parse import urlparse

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

    HOSTS = ('http://xingba111.com',
             'https://json.xingba222.com',
             'http://json.xingba222.com',
             'https://xingba111.com',
             'https://xingba222.com',
             'http://xingba222.com')

    CLASSES = [
        ('54', '日韩无码'), ('55', '国产主播'), ('57', '日韩精品'),
        ('58', '欧美劲爆'), ('59', '成人动漫'), ('61', '伦理影片'),
        ('62', '中文字幕'), ('63', '人妻系列'), ('64', '制服诱惑'),
        ('66', 'AV明星'), ('68', 'SM重味'), ('70', '巨乳尤物'),
        ('71', '颜射系列'), ('72', '口交视频'), ('73', '自慰系列'),
        ('75', '群P换妻'), ('76', 'AI换脸'), ('78', 'AV解说'),
        ('80', '吃瓜黑料'), ('81', '酒店探花'), ('82', '直播裸聊'),
        ('83', '反差母狗'), ('84', '颜值正义'), ('85', '熟女少妇'),
        ('89', '国产传媒'), ('91', '野战车震'), ('92', 'SM调教'),
        ('94', '百合女同'), ('96', '撸管必看'), ('97', '偷情少妇'),
        ('114', '成人黄剧'),
    ]

    BLOCK = ('萝莉', '幼女', '未成年', '学生', '校园', '偷拍', '强奸',
             '乱伦', '迷奸', '人兽', 'teen', 'schoolgirl', 'incest')

    def getName(self):
        return '杏吧'

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'application/json,*/*;q=0.8'}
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
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
        except Exception:
            self.session = None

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

    def _api(self, params, user=True):
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return {}
        key = json.dumps(params, sort_keys=True)
        with cls._LOCK:
            hit = cls._CACHE.get(key)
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
        read_cap = 2.2 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                r = self.session.get(
                    host + '/api.php/provide/vod/', params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.0, max(0.8, min(read_cap, remain - 0.5))),
                    verify=False)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get('code') == 1 \
                            and isinstance(data.get('list'), list):
                        with cls._LOCK:
                            cls._GOOD = host
                            cls._BAD.pop(host, None)
                            cls._CACHE[key] = (time.time(), data)
                        self.host = host
                        self.REFERER = host + '/'
                        if user:
                            self._shell_set('xingba:' + key, data)
                        return data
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
        if hit:
            return hit[1]
        shell = self._shell_get('xingba:' + key)
        if isinstance(shell, dict) and shell.get('list'):
            return shell
        return {}

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        return pic

    def _items(self, data):
        items = []
        for v in (data.get('list') or []):
            title = html.unescape(str(v.get('vod_name') or '')).strip()
            if not title or self._blocked(title):
                continue
            items.append({
                'vod_id': str(v.get('vod_id') or ''),
                'vod_name': title[:80],
                'vod_pic': self._pic(v.get('vod_pic')),
                'vod_remarks': str(v.get('vod_remarks') or ''),
            })
            if len(items) >= 24:
                break
        return items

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
        items = self._items(self._api({'ac': 'videolist', 'pg': 1}))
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
                key = json.dumps({'ac': 'videolist', 't': tid, 'pg': 1},
                                 sort_keys=True)
                with cls._LOCK:
                    hit = cls._CACHE.get(key)
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                data = self._api({'ac': 'videolist', 't': tid, 'pg': 1},
                                 user=False)
                fails = fails + 1 if not data else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or '')
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        if not tid.isdigit():
            tid = self.CLASSES[0][0]
        data = self._api({'ac': 'videolist', 't': tid, 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': int(data.get('pagecount') or pg),
                'limit': 20,
                'total': int(data.get('total') or len(items)),
                'list': items}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        if self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        data = self._api({'ac': 'videolist', 'wd': str(key), 'pg': pg})
        items = self._items(data)
        return {'page': pg,
                'pagecount': int(data.get('pagecount') or pg),
                'limit': 20,
                'total': int(data.get('total') or len(items)),
                'list': items}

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
        eps = []
        for part in str(v.get('vod_play_url') or '').split('#'):
            if '$' not in part:
                continue
            name, url = part.split('$', 1)
            url = url.strip()
            if url.startswith('http') and not self._blocked(name):
                eps.append('%s$%s' % (name.strip() or '播放', url))
        return {'list': [{
            'vod_id': vid,
            'vod_name': title[:100],
            'vod_pic': self._pic(v.get('vod_pic')),
            'vod_play_from': str(v.get('vod_play_from') or '杏吧'),
            'vod_play_url': '#'.join(eps),
        }]}

    def playerContent(self, flag, id, vipFlags=None):
        url = re.sub(r'[\s\x00-\x1f]+', '', str(id or ''))
        url = url.replace('\\r', '').replace('\\n', '').replace('\\/', '/')
        return {'parse': 0, 'playUrl': '', 'url': url,
                'header': json.dumps({'User-Agent': self.UA,
                                      'Referer': self.host + '/'})}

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
            r = getter(url, headers={'User-Agent': self.UA,
                                     'Referer': self.REFERER},
                       timeout=(2, 5), verify=False)
            c = r.content or b''
            if c[:3] == b'\xff\xd8\xff':
                return [200, 'image/jpeg', c, {}]
            if c[:8] == b'\x89PNG\r\n\x1a\n':
                return [200, 'image/png', c, {}]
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
