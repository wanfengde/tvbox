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
from urllib.parse import quote, unquote, urljoin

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
        # 不收录涉及未成年暗示 / 偷拍 / 换脸 / 去衣 / 强奸 / 泄露类标题
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('rf', '最新'), ('hot', '当前最热'), ('top', '本月最热'),
            ('ori', '91原创'), ('hd', '高清'), ('long', '长视频'),
            ('mf', '本月收藏'), ('md', '收藏最多'), ('rp', '最近加精'),
            ('tf', '每月最热'),
        ]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _fetch(self, url, referer=None):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        headers = dict(self.headers)
        if referer:
            headers['Referer'] = referer
        try:
            rsp = self.fetch(url, headers=headers)
            text = rsp.text if hasattr(rsp, 'text') else str(rsp)
            if text:
                return text
        except Exception:
            pass
        try:
            import requests
            rsp = requests.get(url, headers=headers, timeout=20)
            rsp.encoding = 'utf-8'
            return rsp.text
        except Exception:
            pass
        try:
            from urllib.request import Request, urlopen
            req = Request(url, headers=headers)
            return urlopen(req, timeout=20).read().decode('utf-8', 'ignore')
        except Exception:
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
            r'href="((?:https?://[^"/]+)?/?view_video\.php\?[^"]*?viewkey=([a-zA-Z0-9]+)[^"]*)"'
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
                'vod_id': href,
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
            '/v.php?category=hot&viewtype=basic&page=1'))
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
            for m in re.finditer(r'<source[^>]+src="([^"]+)"', page or ''):
                u = html.unescape(m.group(1))
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
        return urls

    def detailContent(self, array):
        vid = str(array[0])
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
        title = ''
        # 详情页标题在视频信息区，取 og:title 兜底
        tm = re.search(r'property="og:title"\s+content="([^"]+)"', page)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            title = self._clean(tm.group(1)) if tm else '91'
            if title in ('91porn', ''):
                title = '91'
        pic = ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        urls = self._detail_urls(page)
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        remarks = ''
        if not eps and '仅限登录' in page:
            remarks = '最新视频需登录，游客可看10天前视频'
        vod = {
            'vod_id': url,
            'vod_name': title,
            'vod_pic': pic,
            'type_name': '91',
            'vod_year': '',
            'vod_remarks': remarks,
            'vod_content': '',
            'vod_play_from': '91',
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
        if '.m3u8' in play_id or '.mp4' in play_id:
            return {'parse': 0, 'playUrl': '', 'url': play_id,
                    'header': self.headers}
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': self.headers}

    def localProxy(self, param):
        return None
