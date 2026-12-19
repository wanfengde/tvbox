# -*- coding: utf-8 -*-
# 杏吧 v3 - OK影视+ Python源（2026-12-20 真机只有首分类能开修复）
# v3: 类级共享Session连接复用(壳每分类可能新建实例,避免逐类DNS+TLS握手),
# API串行锁+缓存去重(防连点/预取并发打爆Session),http镜像兜底(免TLS),
# 首页后后台顺序预取全部分类入缓存(间隔0.5s,连败3次停),单域名预算收紧。
# VM串行/并发/新实例31分类全过,真机差异为慢网络超时叠加+CDN旧版缓存。
# v2: json镜像优先(实测最快),单域名读超时收紧快速切换,坏域名熔断120秒,
# 分类缓存30分钟+失败回退旧缓存,总封顶8秒。真因:首选域名偶发慢>5秒,
# 旧版单域名等满5秒才切换,总耗时6秒+真机慢网络超壳等待致分类空白。
# MacCMS采集API三镜像同数据: xingba222.com/json.xingba222.com/xingba111.com
# 单请求顺序试、锁定胜出、总封顶7秒。分类静态内嵌(已剔除偷拍/强奸乱伦/
# 教师学生/人兽/家庭乱伦/学生空姐及父级分区),标题过滤未成年/非自愿词。
# 封面图床直连真图(无Referer 200 jpeg实测);详情只取vod_play_url原线路。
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
    _BAD = {}  # host -> 熔断截止时间
    _SESSION = None  # 类级共享连接池,跨实例复用keep-alive
    _LOCK = threading.Lock()  # API串行,防连点并发
    _PREFETCHED = False
    _USER_WAITING = 0

    def getName(self):
        return '杏吧'

    HOSTS = ('https://json.xingba222.com',
             'https://xingba111.com',
             'http://json.xingba222.com',
             'http://xingba111.com',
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

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self._good = type(self)._GOOD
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
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'application/json,*/*;q=0.8',
                        'Referer': self.host + '/'}
        self.REFERER = self.host + '/'
        try:
            import requests
            if type(self)._SESSION is None:
                type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None

    def _api(self, params, user=True):
        if user:
            type(self)._USER_WAITING += 1
        try:
            with type(self)._LOCK:
                return self._api_locked(params)
        finally:
            if user:
                type(self)._USER_WAITING -= 1

    def _api_locked(self, params):
        if self.session is None:
            return {}
        key = json.dumps(params, sort_keys=True)
        hit = type(self)._CACHE.get(key)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        if self._good in hosts:
            hosts.remove(self._good)
            hosts.insert(0, self._good)
        now = time.time()
        # 熔断中的域名排最后(全熔断时仍可试,不至于无路可走)
        hosts.sort(key=lambda h: 1 if type(self)._BAD.get(h, 0) > now else 0)
        deadline = time.time() + 7
        for host in hosts[:4]:
            remain = deadline - time.time()
            if remain < 1.2:
                break
            # 单域名预算: 首选最多3.5秒, 后续按剩余分配, 快速切换不吃满
            read_to = max(1.2, min(2.5, remain - 1.0)) if host == hosts[0] else max(1.2, min(2.2, remain))
            try:
                r = self.session.get(
                    host + '/api.php/provide/vod/', params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(1.2, read_to),
                    verify=False)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get('code') == 1:
                        self._good = host
                        type(self)._GOOD = host
                        self.host = host
                        self.REFERER = host + '/'
                        type(self)._BAD.pop(host, None)
                        type(self)._CACHE[key] = (time.time(), data)
                        return data
                type(self)._BAD[host] = time.time() + 60
                if self._good == host:
                    self._good = ''
                    type(self)._GOOD = ''
            except Exception:
                type(self)._BAD[host] = time.time() + 60
                if self._good == host:
                    self._good = ''
                    type(self)._GOOD = ''
                continue
        # 全部失败: 回退旧缓存(哪怕过期)好过空白
        if hit:
            return hit[1]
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
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._items(self._api({'ac': 'videolist', 'pg': 1}))
        self._start_prefetch()
        return {'list': items}

    def _start_prefetch(self):
        if type(self)._PREFETCHED or self.session is None:
            return
        type(self)._PREFETCHED = True
        def run():
            fails = 0
            for tid, _name in self.CLASSES:
                if fails >= 3:
                    break
                while type(self)._USER_WAITING > 0:
                    time.sleep(0.2)
                key = json.dumps({'ac': 'videolist', 't': tid, 'pg': 1},
                                 sort_keys=True)
                if key in type(self)._CACHE:
                    continue
                data = self._api({'ac': 'videolist', 't': tid, 'pg': 1},
                                 user=False)
                fails = fails + 1 if not data else 0
                time.sleep(0.5)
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
        # 只取原线路 vod_play_url, 剔除非http/广告词条目
        eps = []
        for part in str(v.get('vod_play_url') or '').split('#'):
            if '$' not in part:
                continue
            name, url = part.split('$', 1)
            url = url.strip()
            if url.startswith('http') and not self._blocked(name):
                eps.append('%s$%s' % (name.strip() or '播放', url))
        vod = {
            'vod_id': vid,
            'vod_name': title[:100],
            'vod_pic': self._pic(v.get('vod_pic')),
            'vod_play_from': str(v.get('vod_play_from') or '杏吧'),
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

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
                       timeout=(3, 6), verify=False)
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
