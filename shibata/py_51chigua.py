# -*- coding: utf-8 -*-
# 51吃瓜 TVBox py 源（封面直出瘦身版）
# 封面：图床 pic.* 为 AES 加密图（站方 JS 注释明示、无明文变体），
# 绝不进 Python/localProxy 解密（旧版每分类 40 图逐张 fetch+纯
# Python AES 占壳线程）；明文图直链直出，加密图 vod_pic 置空占位。
# 列表减半至 20 条/页；分类/列表/详情只留必要字段。请求层：单主
# host 优先、失败顺序 fallback，timeout=(5,15)，无状态机/预取/竞速。
import html
import json
import re
import sys
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    # 候选 host：真实内容镜像在前，入口/海外垫底。仅作顺序 fallback
    # 列表，每次请求从第一个（或 ext）开始试，不做任何状态记忆。
    _mirror_hosts = [
            'https://yropxbil.ixsjqnkg.cc', 'https://wflpdlvgj.ptsmgqtok.cc',
            'https://ensf0.ptsmgqtok.cc', 'https://c9kjq.ptsmgqtok.cc',
            'https://o0bf9.ptsmgqtok.cc',
        ]
    _entry_hosts = [
            'https://51cgf39.com', 'https://51cge39.com',
            'https://51cgo38.com', 'https://51cgf38.com',
            'https://cgicg24.com', 'https://cgicg25.com',
        ]
    _alias_hosts = [
            'https://gffyscvv.adsvdxesk.cc', 'https://c9kjq.lbppurfvw.cc',
            'https://o0bf9.adsvdxesk.cc', 'https://awzqmld.lbppurfvw.cc',
        ]
    _overseas_hosts = ['https://51cg1.com', 'https://chigua.com']
    _hosts = _mirror_hosts + _entry_hosts + _alias_hosts + _overseas_hosts
    block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                       '偷拍', '监控', '门事件', '换脸', '强奸',
                       'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
    classes = [
            ('wpcz', '今日吃瓜'), ('rdsj', '热门大瓜'), ('bkdg', '必看大瓜'),
            ('whhl', '网红黑料'), ('whmx', '明星爆料'), ('hwcg', '海外吃瓜'),
            ('rrcg', '人人吃瓜'), ('cgxw', '吃瓜新闻'), ('ysyl', '成人视频'),
            ('thjx', '探花精选'), ('whhj', '网黄合集'), ('cbdj', 'AI成人短剧'),
            ('51djc', '51原创短剧'), ('jpdm', '精品动漫'), ('yczq', '原创博主'),
            ('mrdg', '吃瓜榜单'), ('qghj', '瓜友点播'), ('mrds', '每日大赛'),
            ('lldd', '伦理道德'), ('snsn', '骚男骚女'), ('ldcg', '领导干部'),
            ('jpll', '软萌甜妹'), ('sjb', '竞技吃瓜'), ('qubk', '吃瓜看戏'),
            ('dcbq', '擦边撩骚'), ('zzs', '性爱技巧'), ('51hd', '往期活动'),
        ]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._hosts)
        self.host = self.hosts[0]
        self.session = None
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '51吃瓜'

    @staticmethod
    def _make_headers(host):
        return {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0 Mobile Safari/537.36',
            'Referer': host + '/',
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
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
                ext = str(data.get('host') or data.get('url')
                          or data.get('ext') or '').strip() \
                    if isinstance(data, dict) else str(data or '').strip()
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
        except Exception:
            return ''

    def init(self, extend=''):
        ext = self._parse_ext_host(extend)
        self.hosts = list(self._hosts)
        # ext 是真实域名时作主 host；ext 是入口跳转域名时不抢首位
        # （只返回跳转页），仍留在候选列表原位作 fallback。
        if ext and ext not in self._entry_hosts:
            self.hosts = [ext] + [h for h in self.hosts if h != ext]
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)
        try:
            import requests
            from requests.adapters import HTTPAdapter
            self.session = requests.Session()
            adapter = HTTPAdapter(pool_connections=4, pool_maxsize=10,
                                  max_retries=0)
            self.session.mount('https://', adapter)
            self.session.mount('http://', adapter)
        except ImportError:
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
        return None

    def _fetch(self, path):
        """一次请求出页面：从主 host 开始，连接失败/非 200/无效页
        才顺序试下一个候选。无总时限、无状态记忆；下次请求仍从
        主 host 开始，抖动恢复后同 host 直接重试成功。"""
        if self.session is None:
            self.init()
        if self.session is None:
            return ''
        if path.startswith('http'):
            p = urlparse(path)
            path = p.path + (('?' + p.query) if p.query else '')
        if not path.startswith('/'):
            path = '/' + path
        queue = list(self.hosts)
        tried = set()
        while queue:
            host = queue.pop(0)
            if host in tried:
                continue
            tried.add(host)
            try:
                with self.session.get(
                        host + path,
                        headers=dict(self.headers, Referer=host + '/'),
                        timeout=(5, 15), verify=False) as rsp:
                    if rsp.status_code != 200:
                        continue
                    text = rsp.text or ''
                    final = rsp.url or ''
            except Exception:
                continue
            low = text[:4000].lower()
            if (len(text) > 500 and 'checkpoint' not in low
                    and 'just a moment' not in low
                    and any(k in text for k in (
                        '/archives/', 'post-card', 'data-config',
                        'm3u8', '/category/', '/search/'))):
                fp = urlparse(final)
                if fp.netloc:
                    self.host = fp.scheme + '://' + fp.netloc
                return text
            # 入口跳转页（小页面带外链）：本请求内跟跳一次，不记状态
            if len(text) < 2000:
                m = re.search(r'href="(https?://[^"]+)"', text)
                if m:
                    tp = urlparse(html.unescape(m.group(1)))
                    target = tp.scheme + '://' + tp.netloc
                    if tp.netloc and target not in tried:
                        queue.insert(0, target)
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
        return any(w in name for w in self.block_words) \
            or bool(_AD_RE.search(name))

    def _direct_pic(self, pic):
        """封面直出不进 Python：明文图给直链让壳加载；加密图床
        (pic.* /upload 路径，AES 密文、octet-stream)无明文变体，
        置空占位，绝不 localProxy 解密占壳线程。"""
        pic = self._fix_url(pic)
        if not pic.startswith('http'):
            return ''
        p = urlparse(pic)
        if p.netloc.startswith('pic.') or '/upload' in p.path \
                or 'social-default' in p.path or '/social' in p.path:
            return ''
        return pic

    @staticmethod
    def _fail_item(where=''):
        return {'vod_id': 'diag', 'vod_pic': '',
                 'vod_name': '⚠ 51吃瓜加载失败（%s，下拉重试）' % (where or '分类')}

    def _parse_list(self, page_html):
            page_html = page_html or ''
            items, seen = [], set()
            patterns = [
                re.compile(
                    r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?[xz]-bg-loader-url="([^"]+)"'
                    r'[\s\S]*?post-card-title"[^>]*>([^<]+)<'),
                re.compile(
                    r'href="/archives/(\d+)/"[\s\S]{0,600}?[xz]-bg-loader-url="([^"]+)"'
                    r'[\s\S]{0,600}?post-card-title"[^>]*>([^<]+)<'),
                re.compile(
                    r'href="/archives/(\d+)/"[^>]*title="([^"]+)"[\s\S]{0,600}?[xz]-bg-loader-url="([^"]+)"'),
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
                        items.append({
                            'vod_id': vid,
                            'vod_name': title,
                            'vod_pic': self._direct_pic(pic),
                        })
                    except Exception:
                        continue
                if len(items) >= 5:
                    break
            return items[:20]
    def homeContent(self, filter=False):
        # 秒回静态分类，不抓站
        return {'class': [{'type_id': t, 'type_name': n}
                           for t, n in self.classes]}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/wpcz/'))
        return {'list': items[:20] or [self._fail_item('首页')]}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/' % tid if pg == 1
                           else '/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        if not items:
            return {'list': [self._fail_item('分类' + str(tid))],
                     'page': pg, 'pagecount': pg}
        return {'list': items, 'page': pg, 'pagecount': pagecount}

    def _detail_m3u8(self, page):
            """详情页 data-config 单引号 JSON 里取 video.url 直链，
            本地解析秒出，不发任何播放前探测请求。"""
            urls, seen = [], set()

            def add(u):
                u = html.unescape(str(u or '')).replace('\\/', '/').strip()
                if '.m3u8' in u and u not in seen:
                    seen.add(u)
                    urls.append(u)

            for m in re.finditer(r"data-config='(\{.*?\})'\s*(?:>|/>)",
                                 page or '', re.S):
                try:
                    cfg = json.loads(html.unescape(m.group(1)))
                except Exception:
                    continue
                video = cfg.get('video') if isinstance(cfg, dict) else None
                if isinstance(video, dict):
                    add(video.get('url'))
                elif isinstance(video, list):
                    for v in video:
                        if isinstance(v, dict):
                            add(v.get('url'))
            if not urls:
                text = (page or '').replace('\\/', '/')
                for m in re.finditer(r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"', text):
                    add(m.group(1))
                if not urls:
                    for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)',
                                         text):
                        add(m.group(1))
            return urls
    def detailContent(self, ids=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids \
            else str(ids or '')
        m = re.search(r'(\d+)', vid)
        if not m:
            return {'list': [{'vod_id': 'diag', 'vod_name': '⚠ 51吃瓜诊断',
                               'vod_pic': '', 'vod_remarks': '下拉重试',
                               'vod_content': '镜像暂时不可用，换网络或稍后再试。',
                               'vod_play_from': '', 'vod_play_url': ''}]}
        vid = m.group(1)
        # 一次请求取详情页，内嵌 data-config 直链优先；不请求
        # player.php?enc= 类地址（会弹系统共享确认卡），不探活。
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': [self._fail_item('详情')]}
        title = ''
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            if tm:
                title = self._clean(tm.group(1)).split('|')[0].strip()
        pic = ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm and 'social-default' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        desc = self._clean(dm.group(1)) if dm else ''
        urls = self._detail_m3u8(page)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid,
            'vod_name': title or '51吃瓜',
            'vod_pic': self._direct_pic(pic),
            'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': desc,
            'vod_play_from': '51吃瓜' if eps else '',
            'vod_play_url': '#'.join(eps),
        }]}

    def searchContent(self, key, quick=False, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/search/%s/%s/' % (quote(str(key)), pg))
        items = self._parse_list(page)
        if not items:
            return {'list': [self._fail_item('搜索')], 'page': pg,
                     'pagecount': pg}
        pages = [int(x) for x in re.findall(r'/search/[^"\']*/(\d+)/', page)]
        pagecount = max(pages) if pages else (pg + 1 if len(items) >= 12 else pg)
        return {'list': items, 'page': pg, 'pagecount': pagecount}

    def playerContent(self, flag, id, vipFlags=None):
        # 直链直接 parse:0 交播放器，无任何探测请求
        play_id = str(id)
        header = json.dumps({'User-Agent': self.headers.get('User-Agent', ''),
                              'Referer': self.host + '/'})
        if re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                     urlparse(play_id).path, re.I):
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                     'header': header}
        return {'parse': 1, 'playUrl': '', 'url': play_id, 'header': header}

    def localProxy(self, param):
        # 封面已直出/占位，Python 不再代理解密任何图片
        return [404, 'text/plain', '', {}]
