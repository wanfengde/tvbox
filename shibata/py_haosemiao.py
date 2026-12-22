# -*- coding: utf-8 -*-
# 好色猫 py 源（极简请求层）：MacCMS v10，单主 host、timeout=15、
# 无拉黑/冷却/负缓存/熔断/预取/竞速/线程。每次请求都从主 host 开始，
# 仅连接类异常才顺序试后备镜像；下次请求仍从主 host 开始。
# 封面直出（实测无 Referer 亦 200），不走 localProxy 转发积压。
import html
import json
import re
import sys
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)
_BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', 'AI去衣', '去衣')


class Spider(Spider):
    # 永久入口 pov.haosemao.buzz 发布的主站镜像（2026-12-22 实测）；
    # 主 host 唯一，后备仅连接失败时顺序试，不参与日常轮换
    _default_hosts = ['https://haosemao.sbs', 'https://haosemao2.sbs',
                      'https://haosemao3.sbs', 'https://haosemao4.sbs']
    classes = [('21', '网友自拍'), ('22', '酒店探花'), ('23', '野战车震'),
               ('24', '反差母狗'), ('25', '偷情少妇'), ('26', '嫩妹空姐'),
               ('27', '福利姬'), ('28', '人气主播'), ('29', '有码字幕'),
               ('30', 'JAV无码中字'), ('31', 'JAV自拍'), ('32', 'JAV无码'),
               ('33', '兄妹姐弟'), ('34', '父女乱伦'), ('35', '母子乱伦'),
               ('36', '岳父岳母'), ('37', '叔嫂乱伦'), ('38', '公媳乱伦'),
               ('39', '姐夫小姨'), ('40', '家庭乱伦'), ('41', '乱伦原创'),
               ('44', '留学生'), ('47', '欧美三级'), ('49', 'SM重口'),
               ('50', '吃瓜黑料'), ('51', 'AI短剧'), ('52', 'AI换脸'),
               ('53', 'AV解说')]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._default_hosts)
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        self.session = None
        self._diag = []
        self._img_cache = {}  # 仅 localProxy 兼容用，有界（见 localProxy）

    def getName(self):
        return '好色猫'

    # 虚拟页映射：壳 pg 两页对应站内一页（奇数页=前半，偶数页=后半），
    # 列表条数减半、封面并发减半；pagecount 翻倍、limit=半页条数、
    # total 按站内全量（站内总页×站内整页条数）估算，三者同步。
    @staticmethod
    def _vpage(pg):
        return (pg - 1) // 2 + 1, (pg - 1) % 2

    @staticmethod
    def _half(items, half_idx):
        if not items:
            return []
        h = (len(items) + 1) // 2
        return items[h:] if half_idx else items[:h]

    @staticmethod
    def _vmeta(pg, site_pg, half_idx, site_pc, full_len, slice_len):
        site_pc = max(int(site_pc or site_pg), site_pg)
        vpc = site_pc * 2
        if half_idx == 0 and full_len > 1:
            vpc = max(vpc, pg + 1)
        if site_pg >= site_pc and full_len <= 1:
            # 末页仅 1 条时没有后半页，不虚报一页空列表
            vpc = pg if half_idx == 0 else max(pg - 1, 1)
        return {'page': pg, 'pagecount': max(vpc, 1),
                'limit': slice_len, 'total': site_pc * full_len}

    @staticmethod
    def _make_headers(host):
        return {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
                'Referer': host + '/', 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}

    @staticmethod
    def _parse_ext_host(extend):
        try:
            ext = extend
            if isinstance(ext, dict):
                ext = ext.get('host') or ext.get('url') or ext.get('ext') or ''
            ext = str(ext or '').strip()
            if ext.startswith('{'):
                data = json.loads(ext)
                ext = str(data.get('host') or data.get('url') or data.get('ext') or '').strip() \
                    if isinstance(data, dict) else ''
            if not ext:
                return ''
            if not ext.startswith('http'):
                if not re.match(r'^[\w-]+(\.[\w-]+)+(:\d+)?(/.*)?$', ext):
                    return ''
                ext = 'https://' + ext
            p = urlparse(ext)
            if p.scheme not in ('http', 'https') or '.' not in p.netloc:
                return ''
            return p.scheme + '://' + p.netloc
        except (ValueError, TypeError, AttributeError):
            return ''

    def init(self, extend=''):
        ext = self._parse_ext_host(extend)  # ext 优先作唯一主 host
        self.hosts = ([ext] if ext else []) + \
            [h for h in self._default_hosts if h != ext]
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        self._diag = []
        self._img_cache = {}
        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None
        try:
            import requests
            from requests.adapters import HTTPAdapter
            session = requests.Session()
            # pool_block=False：池满不排队等待（溢出连接用完即关），
            # 封面/localProxy 并发永远堵不住分类请求
            adapter = HTTPAdapter(pool_connections=4, pool_maxsize=16,
                                  max_retries=0, pool_block=False)
            session.mount('https://', adapter)
            session.mount('http://', adapter)
            self.session = session
        except Exception:
            self.session = None

    def isVideoFormat(self, url):
        return '.m3u8' in str(url) or '.mp4' in str(url)

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def action(self, *args):
        return None

    def destroy(self):
        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None

    def _fetch(self, path):
        """一次请求：主 host 优先，仅连接类异常顺序 fallback。
        无总时限、无拉黑/冷却/负缓存、无跨请求状态；响应必关闭。"""
        self._diag = []
        if self.session is None:
            self._diag = ['requests 不可用']
            return ''
        for host in self.hosts:
            try:
                with self.session.get(host + path,
                                      headers=dict(self.headers, Referer=host + '/'),
                                      timeout=15, verify=False) as rsp:
                    if rsp.status_code != 200:
                        self._diag.append('%s HTTP %d'
                                          % (urlparse(host).netloc, rsp.status_code))
                        if rsp.status_code in (403, 429) or rsp.status_code >= 500:
                            continue  # 502 等不短路，继续试后续 host
                        return ''
                    rsp.encoding = 'utf-8'
                    return rsp.text or ''
            except Exception as exc:
                self._diag.append('%s %s' % (urlparse(host).netloc,
                                             type(exc).__name__))
                continue
        return ''

    def _pic(self, pic):
        # 封面直出：实测 CDN 无 Referer 亦返回 200 明文 JPEG
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            return 'https:' + pic
        if pic.startswith('/'):
            return self.host + pic
        return pic

    def _parse_list(self, page):
        items, seen = [], set()
        pat = re.compile(r'href="/index\.php/vod/play/id/(\d+)/sid/\d+/nid/\d+\.html"[^>]*>\s*<div class="img">\s*<img src="([^"]+)" alt="([^"]*)"[\s\S]{0,600}?<div class="duration">([^<]*)</div>', re.S)
        for m in pat.finditer(page or ''):
            vid, pic, title, dur = m.group(1), m.group(2), html.unescape(m.group(3)).strip(), m.group(4).strip()
            if vid in seen or not title or _AD_RE.search(title) or any(w in title for w in _BLOCK):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title[:80],
                          'vod_pic': self._pic(pic), 'vod_remarks': dur})
        return items

    def _diag_card(self):
        return [{'vod_id': 'diag',
                 'vod_name': '诊断：加载失败 ' + ';'.join(self._diag[:4]),
                 'vod_pic': '', 'vod_remarks': '诊断卡'}]

    def homeContent(self, filter=False):
        # 分类秒回静态表，不抓站
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/'))
        return {'list': self._half(items, 0) or self._diag_card()}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        site_pg, half_idx = self._vpage(pg)
        page = self._fetch('/index.php/vod/show/id/%s/page/%d.html'
                           % (tid, site_pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/page/(\d+)\.html', page or '')]
        site_pc = max(pages) if pages else site_pg
        if not items:
            return {'list': self._diag_card(), 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        sliced = self._half(items, half_idx)
        return dict({'list': sliced},
                    **self._vmeta(pg, site_pg, half_idx, site_pc,
                                  len(items), len(sliced)))

    def _detail(self, vid):
        page = self._fetch('/index.php/vod/play/id/%s/sid/1/nid/1.html' % vid)
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page or '', re.S)
        url = ''
        if m:
            try:
                url = json.loads(m.group(1)).get('url') or ''
            except Exception:
                url = ''
        tm = re.search(r'<h1[^>]*>([^<]+)</h1>', page or '')
        title = html.unescape(tm.group(1)).strip() if tm else ''
        if not title:
            am = re.search(r'<img src="[^"]+" alt="([^"]+)"', page or '')
            title = html.unescape(am.group(1)).strip() if am else '好色猫'
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page or '') or \
            re.search(r'<img[^>]+(?:data-src|src)="(https?://[^"]+\.(?:jpg|png|webp)[^"]*)"', page or '')
        pic = html.unescape(pm.group(1)) if pm else ''
        return title, pic, url

    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or '')
        title, pic, url = self._detail(vid)
        # 直链直接进播放 ID，playerContent 秒出、不再回抓详情页/探测
        play = '播放$' + (url if url and '$' not in url and '#' not in url else vid) \
            if url else '诊断$diag'
        return {'list': [{'vod_id': vid, 'vod_name': title,
                           'vod_pic': self._pic(pic),
                           'vod_play_from': '好色猫', 'vod_play_url': play,
                           'vod_remarks': '' if url else
                           '诊断：无直链 ' + ';'.join(self._diag[:3])}]}

    def searchContent(self, key, quick=False, pg='1'):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        site_pg, half_idx = self._vpage(pg)
        path = '/index.php/vod/search/wd/%s.html' % quote(str(key))
        if site_pg > 1:
            path = '/index.php/vod/search/page/%d/wd/%s.html' \
                % (site_pg, quote(str(key)))
        page = self._fetch(path)
        items = self._parse_list(page)
        if not items:
            return {'list': self._diag_card(), 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r'/page/(\d+)', page or '')]
        site_pc = max(pages) if pages else site_pg + 1
        sliced = self._half(items, half_idx)
        return dict({'list': sliced},
                    **self._vmeta(pg, site_pg, half_idx, site_pc,
                                  len(items), len(sliced)))

    def playerContent(self, flag, id, vipFlags=None):
        # parse:0 直链秒出，无探测、不回抓详情页
        play_id = str(id or '')
        header = json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                             'Referer': self.host + '/'})
        if play_id.startswith('http') and ('.m3u8' in play_id or '.mp4' in play_id):
            return {'parse': 0, 'playUrl': '', 'url': play_id, 'header': header}
        return {'parse': 1, 'playUrl': '',
                'url': self.host + '/index.php/vod/play/id/%s/sid/1/nid/1.html' % play_id,
                'header': header}

    def localProxy(self, param=None):
        # 封面已直出，此处仅兼容旧缓存的 proxy 地址：同步转发、无闸无队列，
        # 简单有界缓存（40 张），响应必关闭，不占页面请求（pool_block=False）
        url = (param or {}).get('url', '') if isinstance(param, dict) else ''
        if not url or self.session is None:
            return [404, 'text/plain', b'', {}]
        hit = self._img_cache.get(url)
        if hit:
            return [200, hit[0], hit[1], {}]
        try:
            with self.session.get(url, headers=self.headers,
                                  timeout=15, verify=False) as rsp:
                if rsp.status_code != 200:
                    return [rsp.status_code, 'text/plain', b'', {}]
                content = rsp.content
                ctype = rsp.headers.get('Content-Type') or 'image/jpeg'
            if not content:
                return [404, 'text/plain', b'', {}]
            self._img_cache[url] = (ctype, content)
            while len(self._img_cache) > 40:
                self._img_cache.pop(next(iter(self._img_cache)), None)
            return [200, ctype, content, {}]
        except Exception:
            return [404, 'text/plain', b'', {}]
