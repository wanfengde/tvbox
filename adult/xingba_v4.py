# -*- coding: utf-8 -*-
# 杏吧 v4 - OK影视+ Python源（2026-12-20 修复）
# MacCMS采集API多镜像同数据。v4改动(对v3):
# - 去掉后台预取线程与API串行锁(真机线程/锁竞争嫌疑,分类请求不再排队等预取)
# - 连接超时放宽到3秒(移动网络DNS+TLS常超1.2秒,v3会把好域名误判熔断)
# - http镜像优先(免TLS握手,实测最快),https兜底;单请求顺序试、总封顶8秒
# - 分类剔除AI换脸、补回家庭乱伦,与底线词表一致;共31类静态内嵌,home硬编码
# - 补localProxy别名;封面图床直连真图;标题过滤底线词
import html
import json
import re
import sys
import time
from urllib.parse import urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _CACHE = {}
    _GOOD = ''

    def getName(self):
        return '杏吧'

    HOSTS = ('http://json.xingba222.com',
             'https://json.xingba222.com',
             'http://xingba111.com',
             'https://xingba222.com')

    CLASSES = [
        ('54', '日韩无码'), ('55', '国产主播'), ('57', '日韩精品'),
        ('58', '欧美劲爆'), ('59', '成人动漫'), ('61', '伦理影片'),
        ('62', '中文字幕'), ('63', '人妻系列'), ('64', '制服诱惑'),
        ('66', 'AV明星'), ('68', 'SM重味'), ('70', '巨乳尤物'),
        ('71', '颜射系列'), ('72', '口交视频'), ('73', '自慰系列'),
        ('75', '群P换妻'), ('78', 'AV解说'), ('80', '吃瓜黑料'),
        ('81', '酒店探花'), ('82', '直播裸聊'), ('83', '反差母狗'),
        ('84', '颜值正义'), ('85', '熟女少妇'), ('89', '国产传媒'),
        ('91', '野战车震'), ('92', 'SM调教'), ('93', '家庭乱伦'),
        ('94', '百合女同'), ('96', '撸管必看'), ('97', '偷情少妇'),
        ('114', '成人黄剧'),
    ]

    BLOCK = ('萝莉', '幼女', '未成年', '学生', '校园', '偷拍', '强奸',
             '换脸', '迷奸', '人兽', 'teen', 'schoolgirl')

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
            self.session = requests.Session()
        except Exception:
            self.session = None

    def _api(self, params):
        if self.session is None:
            return {}
        key = json.dumps(params, sort_keys=True)
        hit = type(self)._CACHE.get(key)
        if hit and time.time() - hit[0] < 600:
            return hit[1]
        hosts = list(self.hosts)
        if self._good in hosts:
            hosts.remove(self._good)
            hosts.insert(0, self._good)
        deadline = time.time() + 8
        for host in hosts:
            remain = deadline - time.time()
            if remain < 1.5:
                break
            try:
                r = self.session.get(
                    host + '/api.php/provide/vod/', params=params,
                    headers=dict(self.headers, Referer=host + '/'),
                    timeout=(3, max(2, min(6, remain))),
                    verify=False)
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get('code') == 1:
                        self._good = host
                        type(self)._GOOD = host
                        self.host = host
                        self.REFERER = host + '/'
                        type(self)._CACHE[key] = (time.time(), data)
                        return data
            except Exception:
                continue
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
        return {'list': self._items(
            self._api({'ac': 'videolist', 't': '54', 'pg': 1}))}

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
                       timeout=(3, 8), verify=False)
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

    localProxy = proxy

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
