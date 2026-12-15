# -*- coding: utf-8 -*-
# 51吃瓜 - OK影视/TVBox Python 爬虫源
# 站点为 Typecho 结构，走 HTML 解析：
#   分类 /category/{slug}/{pg}/  搜索 /search/{wd}/{pg}/
#   详情 /archives/{id}/（DPlayer data-config 里取 m3u8）
# 换域名时不用改代码：在配置的 ext 里填新域名即可，如 "ext": "https://新域名"
import html
import json
import re
import sys
from urllib.parse import quote, urljoin

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return '51吃瓜'

    def init(self, extend=''):
        self.host = 'https://51cg1.com'
        try:
            ext = (extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                self.host = ext.rstrip('/')
        except Exception:
            pass
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }
        # 不收录涉及未成年暗示 / 偷拍 / 换脸 / 去衣 / 泄露类标题
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('wpcz', '今日吃瓜'), ('rdsj', '热门大瓜'), ('bkdg', '必看大瓜'),
            ('whhl', '网红黑料'), ('whmx', '明星爆料'), ('hwcg', '海外吃瓜'),
            ('rrcg', '人人吃瓜'), ('cgxw', '吃瓜新闻'), ('ysyl', '成人视频'),
            ('thjx', '探花精选'), ('whhj', '网黄合集'), ('cbdj', 'AI成人短剧'),
            ('51djc', '51原创短剧'), ('jpdm', '精品动漫'), ('yczq', '原创博主'),
            ('mrdg', '吃瓜榜单'), ('qghj', '瓜友点播'), ('mrds', '每日大赛'),
        ]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4)(\?|$)', url or ''))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _fetch(self, url):
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        try:
            rsp = self.fetch(url, headers=self.headers)
            text = rsp.text if hasattr(rsp, 'text') else str(rsp)
            if text:
                return text
        except Exception:
            pass
        try:
            import requests
            rsp = requests.get(url, headers=self.headers, timeout=20)
            rsp.encoding = 'utf-8'
            return rsp.text
        except Exception:
            pass
        try:
            from urllib.request import Request, urlopen
            req = Request(url, headers=self.headers)
            return urlopen(req, timeout=20).read().decode('utf-8', 'ignore')
        except Exception:
            return ''

    @staticmethod
    def _clean(text):
        text = re.sub(r'<[^>]+>', '', text or '')
        return html.unescape(text).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/archives/(\d+)/"[\s\S]*?[xz]-bg-loader-url="([^"]+)"'
            r'[\s\S]*?post-card-title"[^>]*>([^<]+)<')
        for m in pattern.finditer(page_html or ''):
            vid, pic, title = m.group(1), html.unescape(m.group(2)), self._clean(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': '',
            })
        return items

    def homeContent(self, filter):
        return {
            'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
            'filters': {},
        }

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/category/wpcz/1/'))
        return {'list': items[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/category/%s/%s/' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/category/%s/(\d+)/' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 20,
            'total': pagecount * (len(items) or 20),
        }

    def _detail_m3u8(self, page):
        urls, seen = [], set()
        for m in re.finditer(r'"video"\s*:\s*\{\s*"url"\s*:\s*"([^"]+\.m3u8[^"]*)"', page or ''):
            u = html.unescape(m.group(1)).replace('\\/', '/')
            if u not in seen:
                seen.add(u)
                urls.append(u)
        if not urls:
            for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page or ''):
                u = html.unescape(m.group(1)).replace('\\/', '/')
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
        return urls

    def detailContent(self, array):
        vid = str(array[0])
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': []}
        title = ''
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        if tm:
            title = self._clean(tm.group(1)).split('|')[0].strip()
        pic = ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        desc = ''
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        if dm:
            desc = self._clean(dm.group(1))
        urls = self._detail_m3u8(page)
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        vod = {
            'vod_id': vid,
            'vod_name': title,
            'vod_pic': pic,
            'type_name': '51吃瓜',
            'vod_year': '',
            'vod_remarks': '',
            'vod_content': desc,
            'vod_play_from': '51吃瓜',
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch('/search/%s/%s/' % (quote(key), pg)))
        return {
            'list': items,
            'page': pg,
            'pagecount': pg + 1 if len(items) >= 12 else pg,
            'limit': len(items) or 12,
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
