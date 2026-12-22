# -*- coding: utf-8 -*-
# 海角社区 py 源（极简请求层）：单主 host、timeout=15、无拉黑/冷却/缓存状态机。
# 每次请求都从主 host 开始，仅连接类异常才顺序试后备；下次请求仍从主 host 开始。
# 封面直出（大图交给壳的图片库流式加载/降采样/缓存），不走 localProxy 转发积压。
import html
import json
import re
import sys
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    # 唯一内容镜像；入口 SEO 域名不参与内容请求（已删除，不再串行烧时限）
    _default_hosts = ['https://haijiaohd.wiki']
    block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                   '偷拍', '监控', '门事件', '换脸', '强奸',
                   'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    classes = [
        ('newUpdate', '今日吃瓜'), ('rmdg', '热门大瓜'), ('hwcg', '海外吃瓜'),
        ('hjll', '海角乱伦'), ('whmx', '网红明星'), ('xsxy', '学生校园'),
        ('fcmg', '反差母狗'), ('snsn', '骚男骚女'), ('tqzj', '偷情抓奸'),
        ('shsj', '社会事件'), ('flkp', '福利看片'), ('qqbk', '奇趣百科'),
    ]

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
        return '海角社区'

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
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }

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
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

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

    def _fix_url(self, url):
        url = html.unescape(str(url or '')).strip()
        if url.startswith('//'):
            return 'https:' + url
        if url.startswith('/'):
            return self.host + url
        return url

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        name = name or ''
        return any(w in name for w in self.block_words) or bool(_AD_RE.search(name))

    def _diag_item(self):
        summary = '；'.join(self._diag) or '无可用镜像'
        return {'vod_id': 'diag',
                'vod_name': '⚠ 海角社区加载失败（点开看诊断）',
                'vod_pic': '',
                'vod_remarks': summary[:140]}

    def _diag_vod(self):
        lines = ['本次请求诊断（主 host %s）：' % urlparse(self.host).netloc]
        lines.extend('· ' + d for d in self._diag) if self._diag else \
            lines.append('暂无失败记录。')
        lines.append('建议：换网络/Wi-Fi 后重试，或稍后再开。')
        return {'vod_id': 'diag', 'vod_name': '⚠ 海角社区诊断', 'vod_pic': '',
                'type_name': '海角社区', 'vod_year': '',
                'vod_remarks': ('；'.join(self._diag) or '镜像正常')[:140],
                'vod_content': '\n'.join(lines),
                'vod_play_from': '', 'vod_play_url': ''}

    def _parse_list(self, page_html):
        page_html = page_html or ''
        items, seen = [], set()
        patterns = [
            re.compile(
                r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'
                r'[\s\S]*?post-card-title"[^>]*>([^<]+)<'),
            re.compile(
                r'href="/archives/(\d+)/"[\s\S]{0,600}?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'
                r'[\s\S]{0,600}?post-card-title"[^>]*>([^<]+)<'),
            re.compile(
                r'href="/archives/(\d+)/"[^>]*title="([^"]+)"[\s\S]{0,600}?(?:[xz]-bg-loader-url|data-banner)="([^"]+)"'),
        ]
        for level, pattern in enumerate(patterns):
            for m in pattern.finditer(page_html):
                try:
                    if level < 2:
                        vid, pic, title = m.group(1), m.group(2), self._clean(m.group(3))
                    else:
                        vid, title, pic = m.group(1), self._clean(m.group(2)), m.group(3)
                    if vid in seen or not title or self._blocked(title):
                        continue
                    seen.add(vid)
                    items.append({'vod_id': vid, 'vod_name': title,
                                  'vod_pic': self._fix_url(pic),  # 封面直出
                                  'vod_remarks': ''})
                except Exception:
                    continue
            if len(items) >= 5:
                break
        return items

    def homeContent(self, filter=False):
        # 分类秒回静态表，不抓站
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/newUpdate/'))
        return {'list': self._half(items, 0) or [self._diag_item()]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = max(1, int(pg or 1))
        site_pg, half_idx = self._vpage(pg)
        page = self._fetch('/category/%s/' % tid if site_pg == 1
                           else '/category/%s/%s/' % (tid, site_pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        site_pc = max(pages) if pages else site_pg
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        sliced = self._half(items, half_idx)
        return dict({'list': sliced},
                    **self._vmeta(pg, site_pg, half_idx, site_pc,
                                  len(items), len(sliced)))

    def _detail_m3u8(self, page):
        urls, seen = [], set()
        for pat in (r'"video"\s*:\s*\{\s*"url"\s*:\s*"([^"]+\.m3u8[^"]*)"',
                    r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)'):
            for m in re.finditer(pat, page or ''):
                u = html.unescape(m.group(1)).replace('\\/', '/').split('"')[0].rstrip('\\]')
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
            if urls:
                break
        return urls

    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids else str(ids or '')
        if vid == 'diag' or not re.search(r'\d', vid):
            return {'list': [self._diag_vod()]}
        vid = re.search(r'(\d+)', vid).group(1)
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._diag_vod()]}
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page) or \
            re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split('|')[0].strip() if tm else ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        pic = html.unescape(pm.group(1)) if pm else ''
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm and 'social-default' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        urls = self._detail_m3u8(page)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title or '海角社区',
            'vod_pic': self._fix_url(pic), 'type_name': '海角社区',
            'vod_year': '', 'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': self._clean(dm.group(1)) if dm else '',
            'vod_play_from': '海角社区' if eps else '',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = max(1, int(pg or 1))
        site_pg, half_idx = self._vpage(pg)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), site_pg))
        items = self._parse_list(page)
        if not items:
            return {'list': [self._diag_item()], 'page': pg,
                    'pagecount': pg, 'limit': 1, 'total': 1}
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        site_pc = max(pages) if pages else \
            (site_pg + 1 if len(items) >= 12 else site_pg)
        sliced = self._half(items, half_idx)
        return dict({'list': sliced},
                    **self._vmeta(pg, site_pg, half_idx, site_pc,
                                  len(items), len(sliced)))

    def _play_header(self):
        return json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                           'Referer': self.host + '/'})

    def playerContent(self, flag, id, vipFlags=None):
        # parse:0 直链秒出，无探测、不回抓详情页
        play_id = str(id or '')
        if self.isVideoFormat(play_id):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                    'header': self._play_header()}
        return {'parse': 1, 'playUrl': '',
                'url': self.host + '/archives/%s/' % play_id,
                'header': self._play_header()}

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
