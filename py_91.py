# -*- coding: utf-8 -*-
# 91 - OK影视/TVBox Python 爬虫源（91porn 原站）
# 结构：分类 /v.php?category={code}&viewtype=basic&page={pg}
#       搜索 /search_result.php?search_id={wd}&page={pg}
#       详情 /view_video.php?viewkey=...&c=...（必须带列表页的 c 令牌，
#       播放地址在 strencode2("...") 里 URL 解码后取 <source src='...mp4'>）
# 注意：最新视频仅限登录用户，游客只能看 10 天前的视频。
# 换域名时不用改代码：在配置的 ext 里填新域名即可，如 "ext": "https://新域名"
import html
import json
import re
import sys
from urllib.parse import quote, unquote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return '91'

    def init(self, extend=''):
        self.host = 'https://91porn.com'
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
        except Exception:
            pass
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/120.0 Safari/537.36',
            'Referer': self.host + '/index.php',
            'Accept-Language': 'zh-CN',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        # 不收录涉及未成年暗示 / 偷拍 / 换脸 / 去衣 / 强奸 / 泄露类标题
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('rf', '最新'), ('hot', '当前最热'), ('top', '本月最热'),
            ('ori', '91原创'), ('hd', '高清'), ('long', '长视频'),
            ('longer', '20分钟+'),
            ('mf', '本月收藏'), ('md', '收藏最多'), ('rp', '最近加精'),
            ('tf', '每月最热'),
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
        # 真直链门禁：m3u8 必须返回 #EXTM3U，mp4 必须为视频响应/ ftyp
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

    def _play_result(self, url):
        verified = self._probe_media(url)
        if verified:
            return {'parse': 0, 'playUrl': '', 'url': verified,
                    'header': json.dumps(self.headers)}
        # 未通过真直链门禁：不冒充直链，交壳嗅探
        return {'parse': 1, 'playUrl': '', 'url': str(url or ''),
                'header': json.dumps(self.headers)}

    def _fetch(self, url, referer=None):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        headers = dict(self.headers)
        if referer:
            headers['Referer'] = referer
        # 按模板只用 session 取页；壳 fetch 无超时会挂起，不用
        try:
            session = self._get_session()
            if session is not None:
                rsp = session.get(url, headers=headers, timeout=(5, 10),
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
        text = re.sub(r'<[^>]+>', '', text or '')
        text = html.unescape(html.unescape(text))
        return re.sub(r'\s+', ' ', text).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="((?:https?://[^"/]+)?/?view_video(?:_hd)?\.php\?[^"]*?viewkey=([a-zA-Z0-9]+)[^"]*)"'
            r'[\s\S]*?<img[^>]+src="([^"]+)"'
            r'[\s\S]*?<span class="duration">([^<]*)</span>'
            r'[\s\S]*?(?:<bdi>([\s\S]*?)</bdi>|<span class="video-title[^"]*">([\s\S]*?)</span>)')
        for m in pattern.finditer(page_html or ''):
            href, vid = html.unescape(m.group(1)), m.group(2)
            pic, duration = html.unescape(m.group(3)), m.group(4).strip()
            title = self._clean(m.group(5) or m.group(6))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            if href.startswith('/'):
                href = self.host + '/' + href.lstrip('/')
            items.append({
                # 详情页无 og/poster 时（如 hd 仅 VIP）靠列表封面兜底
                'vod_id': href + '@@' + pic if pic else href,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': duration,
            })
        return items

    def homeContent(self, filter):
        return {
            'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
            'filters': {},
        }

    def homeVideoContent(self):
        items = self._parse_list(self._fetch(
            '/v.php?category=top&viewtype=basic&page=1'))
        return {'list': items[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/v.php?category=%s&viewtype=basic&page=%s' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'category=%s(?:&amp;|&)viewtype=basic(?:&amp;|&)page=(\d+)' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        if pagecount <= pg and len(items) >= 20:
            pagecount = pg + 1
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 20,
            'total': pagecount * (len(items) or 20),
        }

    def _detail_urls(self, page):
        urls, seen = [], set()
        # strencode2 在 <script><!-- ... --></script> 里，不能先剥注释
        for m in re.finditer(r'strencode2\("([^"]+)"\)', page or ''):
            try:
                dec = unquote(m.group(1))
            except Exception:
                continue
            sm = re.search(r"src='([^']+)'", dec)
            if sm and sm.group(1) not in seen:
                seen.add(sm.group(1))
                urls.append(sm.group(1))
        if not urls:
            # 注释里有广告 <source>，兜底前先剥掉避免误取
            page = re.sub(r'<!--[\s\S]*?-->', '', page or '')
            for m in re.finditer(r'<source[^>]+src="([^"]+)"', page):
                u = html.unescape(m.group(1))
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
        return urls

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]) if ids else ''
        else:
            vid = str(ids or '')
        list_pic = ''
        if '@@' in vid:
            vid, list_pic = vid.split('@@', 1)
        if vid.startswith('http'):
            url = vid
        else:
            m = re.search(r'([a-f0-9]{16,})', vid)
            url = '%s/view_video.php?viewkey=%s' % (self.host, m.group(1) if m else vid)
        page = self._fetch(url, referer=self.host + '/v.php?category=rf&viewtype=basic&page=1')
        if not page:
            page = self._fetch(url, referer=self.host + '/index.php')
        if not page:
            return {'list': []}
        # 详情页无 og 标签、<title> 只有站名；真标题在 videodetails 的 h4
        # （hd 页 h4 内含 <img src=images/hd.png>，_clean 会剥掉）
        title = ''
        tm = re.search(r'id="videodetails"[\s\S]*?<h4[^>]*>([\s\S]*?)</h4>', page)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'property="og:title"\s+content="([^"]+)"', page)
            if tm:
                title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            title = self._clean(tm.group(1)) if tm else ''
            if title.lower() in ('91porn', '91'):
                title = ''
        # 真封面在播放器 poster；无播放器时（hd 仅 VIP/需登录）用列表封面
        pic = ''
        pm = re.search(r'<video[^>]+poster="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm:
                pic = html.unescape(pm.group(1))
        if not pic:
            pic = list_pic
        urls = self._detail_urls(page)
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        remarks = ''
        if not eps:
            if 'only VIP member' in page or '只有VIP会员可以观看高清' in page:
                remarks = '高清视频仅限VIP会员'
            elif 'logged-in members only' in page or '仅限登录' in page:
                remarks = '最新视频需登录，游客可看10天前视频'
            else:
                remarks = '暂无播放源'
        vod = {
            'vod_id': url + '@@' + pic if pic else url,
            'vod_name': title or '91',
            'vod_pic': pic,
            'type_name': '91',
            'vod_year': '',
            'vod_remarks': remarks,
            'vod_content': '',
            'vod_play_from': '91' if eps else '',
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch(
            '/search_result.php?search_id=%s&page=%s' % (quote(key), pg)))
        return {
            'list': items,
            'page': pg,
            'pagecount': pg + 1 if len(items) >= 20 else pg,
            'limit': len(items) or 20,
            'total': len(items),
        }

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        return None
