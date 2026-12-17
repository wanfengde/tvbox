# -*- coding: utf-8 -*-
# 黄色仓库 - OK影视/TVBox Python 爬虫源（新域名版）
# 站点 https://hsck123.25img.com/  分类 /?type=<code>&p=<pg>
# 详情 /view/?id=<id>（页面内直出 m3u8） 搜索 /?search2=ndafeoafa&search=<wd>&p=<pg>
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
import html
import json
import re
import sys
import time
from urllib.parse import quote, urljoin

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _PAGE_CACHE = {}
    def getName(self):
        return '黄色仓库'

    def init(self, extend=''):
        self.host = 'https://hsck123.25img.com'
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
        except Exception:
            pass
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.6099.230 Mobile Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,'
                      'image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': self.host + '/',
            'Origin': self.host,
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('ycgc', '国产新片'), ('gcjp', '國產舊篇'),
            ('wz', '无码中文字幕'), ('yz', '有码中文字幕'),
            ('rw', '日本无码'), ('ry', '日本有码'),
            ('qp', '骑兵破解'), ('gc', '国产视频'),
            ('om', '欧美高清'), ('dm', '动漫剧情'),
        ]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _get_session(self):
        session = getattr(self, 'session', None)
        if session is None:
            try:
                import requests
                session = requests.Session()
                session.headers.update(self.headers)
            except Exception:
                session = None
            self.session = session
        return session

    def _is_media(self, url):
        from urllib.parse import urlparse
        url = str(url or '')
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ftyp
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        try:
            from urllib.parse import urlparse
            rsp = session.get(
                url, headers=dict(self.headers, Range='bytes=0-4095'),
                timeout=(5, 10), verify=False, stream=True,
                proxies=session.proxies or None)
            data = next(rsp.iter_content(4096), b'')
            ctype = rsp.headers.get('Content-Type', '').lower()
            final = rsp.url
            rsp.close()
            if not rsp.ok:
                return ''
            if re.search(r'\.m3u8(?:$|[?#])', urlparse(final).path, re.I):
                return final if b'#EXTM3U' in data else ''
            return final if ('video/' in ctype or b'ftyp' in data[4:12]) else ''
        except Exception:
            return ''

    def _play_result(self, url):
        verified = self._probe_media(url)
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': json.dumps(self.headers)}
        return {'parse': 1, 'playUrl': '', 'url': str(url or ''),
                'header': json.dumps(self.headers)}

    def _fetch(self, url):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        cached = type(self)._PAGE_CACHE.get(url)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        for attempt in range(3):
            try:
                session = self._get_session()
                if session is not None:
                    rsp = session.get(url, headers=self.headers, timeout=(3, 8),
                                      verify=False,
                                      proxies=session.proxies or None)
                    rsp.encoding = 'utf-8'
                    if rsp.text and len(rsp.text) > 500:
                        type(self)._PAGE_CACHE[url] = (time.time(), rsp.text)
                        return rsp.text
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.5)
        return ''

    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'stui-vodlist__thumb[^>]*href="/view/\?id=([A-Za-z0-9]+)"'
            r'[^>]*title="([^"]*)"[^>]*data-original="([^"]*)"')
        for m in pattern.finditer(page_html or ''):
            vid = m.group(1)
            title = self._clean(m.group(2))
            pic = html.unescape(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': pic, 'vod_remarks': ''})
        return items

    @staticmethod
    def _pagecount(page_html, pg):
        m = re.search(r'totalPages:\s*(\d+)', page_html or '')
        return int(m.group(1)) if m else pg

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/?type=ycgc&p=1'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/?type=%s&p=%s' % (tid, pg))
        items = self._parse_list(page)
        pagecount = self._pagecount(page, pg)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 40,
                'total': pagecount * (len(items) or 40)}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'id=([A-Za-z0-9]+)', raw) or re.search(r'([A-Za-z0-9]+)', raw)
        vid = m.group(1) if m else raw
        page = self._fetch('/view/?id=%s' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split(' - ')[0].strip() if tm else ''
        pm = re.search(r'video_img"\s+alt="([^"]+)"', page)
        urls, seen = [], set()
        for mm in re.finditer(r'(https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*)', page):
            u = html.unescape(mm.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title,
            'vod_pic': html.unescape(pm.group(1)) if pm else '',
            'type_name': '黄色仓库', 'vod_year': '', 'vod_remarks': '',
            'vod_content': '', 'vod_play_from': '黄色仓库',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        page = self._fetch('/?p=%s&search2=ndafeoafa&search=%s' % (pg, quote(key)))
        items = self._parse_list(page)
        pagecount = self._pagecount(page, pg)
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 40,
                'total': pagecount * (len(items) or 40)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        return None
