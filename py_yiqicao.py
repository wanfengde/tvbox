# -*- coding: utf-8 -*-
# 一起草 - OK影视/TVBox Python 爬虫源
# 2026-12-18 改版新路由：分类 /cat/{id}.html、/cat/{id}-{pg}.html
# 搜索 /so/wd/{词}.html（单页） 详情/播放 /av/{id}-1-1.html（页面内直出 m3u8）
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
import html
import json
import re
import sys
from urllib.parse import quote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return '一起草'

    def init(self, extend=''):
        self.host = 'https://17c.tw'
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
        self.block_words = ('萝莉', '童颜', '少女', '学生', '幼女', '未成年',
                            '强奸', '迷奸', '偷拍', '换脸', '监控', '门事件',
                            '去衣', '泄露', '流出')
        self.classes = [
            ('1', '成人电影'), ('2', '国产自拍'), ('3', '探花系列'),
            ('4', '乱伦系列'), ('5', '成人主播'), ('6', 'JAV字幕'),
            ('7', '欧美大片'), ('9', '三级片'), ('10', '日韩三级'),
            ('11', '欧美西方三级'), ('13', 'JAV素人'), ('14', '港台三级'),
            ('15', '短剧'), ('16', 'AI明星'), ('17', '成人短剧'),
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
        # 真直链门禁（≤2s 探活）：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ ftyp
        if not self._is_media(url):
            return ''
        session = self._get_session()
        if session is None:
            return ''
        try:
            from urllib.parse import urlparse
            rsp = session.get(
                url, headers=dict(self.headers, Range='bytes=0-4095'),
                timeout=(2, 2), verify=False, stream=True,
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

    def _play_headers(self, referer=''):
        h = dict(self.headers)
        if referer:
            h['Referer'] = referer
        h['Accept'] = '*/*'
        h['Sec-Fetch-Dest'] = 'empty'
        h['Sec-Fetch-Mode'] = 'cors'
        h['Sec-Fetch-Site'] = 'cross-site'
        return h

    def _play_result(self, url, referer=''):
        headers = self._play_headers(referer)
        verified = self._probe_media(url)
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': json.dumps(headers)}
        # 详情页直出的真 m3u8，但本机探活失败（CDN 对程序请求不友好）：
        # 优先走 localProxy 由壳内 session 带头取清单/分片，无代理时直给
        # parse:0 + 完整请求头，不再 parse:1 交嗅探（嗅探拿不到播放地址）。
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            return {'parse': 0, 'playUrl': '',
                    'url': proxy + '&type=hls&url=' + quote(str(url), safe=''),
                    'header': json.dumps(headers)}
        return {'parse': 0, 'playUrl': '', 'url': str(url or ''),
                'header': json.dumps(headers)}

    def _fetch(self, url):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        # 按模板只用 session 取页；壳 fetch 无超时会挂起，不用
        try:
            session = self._get_session()
            if session is not None:
                rsp = session.get(url, headers=self.headers, timeout=(5, 10),
                                  verify=False,
                                  proxies=session.proxies or None)
                rsp.encoding = 'utf-8'
                if rsp.text and len(rsp.text) > 500:
                    return rsp.text
        except Exception:
            pass
        return ''


    @staticmethod
    def _clean(text):
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/av/(\d+)-\d+-\d+\.html"[\s\S]*?'
            r'data-src="([^"]+)"\s+alt="([^"]*)"[\s\S]*?bg-black[^>]*>([\d:]+)<')
        for m in pattern.finditer(page_html or ''):
            vid = m.group(1)
            pic = html.unescape(m.group(2))
            title = self._clean(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title,
                          'vod_pic': pic, 'vod_remarks': m.group(4)})
        return items

    def homeContent(self, filter):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._parse_list(self._fetch('/cat/1.html'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        path = '/cat/%s.html' % tid if pg <= 1 else '/cat/%s-%s.html' % (tid, pg)
        page = self._fetch(path)
        items = self._parse_list(page)
        # 站点只给下一页链接、无总页数：有下一页则 pagecount=pg+1
        has_next = ('/cat/%s-%s.html' % (tid, pg + 1)) in page
        pagecount = pg + 1 if has_next else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20, 'total': pagecount * (len(items) or 20)}

    def detailContent(self, ids):
        vid = re.search(r'(\d+)', str(ids[0] if isinstance(ids, (list, tuple)) else ids)).group(1)
        page = self._fetch('/av/%s-1-1.html' % vid)
        if not page:
            return {'list': []}
        tm = (re.search(r'property="og:title"\s+content="([^"]+)"', page)
              or re.search(r'<title>(.*?)</title>', page, re.S))
        title = self._clean(tm.group(1)) if tm else ''
        title = re.sub(r'\s*-\s*一起草$', '', title).strip()
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page):
            u = html.unescape(m.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        detail_url = self.host + '/av/%s-1-1.html' % vid
        eps = ['%s$%s@@%s' % ('播放' if i == 1 else '播放%d' % i, u, detail_url)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title,
            'vod_pic': html.unescape(pm.group(1)) if pm else '',
            'type_name': '一起草', 'vod_year': '', 'vod_remarks': '',
            'vod_content': '', 'vod_play_from': '一起草',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        # 新站搜索单页返回（无分页链接），pg>1 无更多结果
        items = []
        if pg <= 1:
            items = self._parse_list(self._fetch(
                '/so/wd/%s.html' % quote(key)))
        return {'list': items, 'page': pg, 'pagecount': pg,
                'limit': len(items) or 12, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        referer = ''
        if '@@' in play_id:
            play_id, referer = play_id.split('@@', 1)
        if self._is_media(play_id):
            return self._play_result(play_id, referer)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self._play_headers(referer))}

    def localProxy(self, param):
        # type=hls: 带头取 m3u8 并把分片/key 重写为本地代理；type=ts: 带头取分片
        try:
            ptype = (param or {}).get('type', '')
            url = (param or {}).get('url', '')
            if not url:
                return None
            session = self._get_session()
            headers = self._play_headers(self.host + '/')
            rsp = session.get(url, headers=headers, timeout=(5, 10),
                              proxies=session.proxies or None)
            if ptype == 'hls':
                text = rsp.text
                proxy = ''
                try:
                    proxy = self.getProxyUrl()
                except Exception:
                    pass
                out = []
                for line in text.splitlines():
                    ls = line.strip()
                    if ls.startswith('#EXT-X-KEY') and 'URI="' in ls and proxy:
                        line = re.sub(r'URI="([^"]+)"',
                                      lambda m: 'URI="%s&type=ts&url=%s"' % (
                                          proxy, quote(urljoin(url, m.group(1)), safe='')),
                                      line)
                    elif ls and not ls.startswith('#') and proxy:
                        line = proxy + '&type=ts&url=' + quote(urljoin(url, ls), safe='')
                    out.append(line)
                return [200, 'application/vnd.apple.mpegurl', '\n'.join(out)]
            return [200, rsp.headers.get('Content-Type', 'video/mp2t'), rsp.content]
        except Exception:
            return None
