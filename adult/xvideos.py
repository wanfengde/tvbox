# -*- coding: utf-8 -*-
# XVideos - OK影视/TVBox Python 爬虫源
# 站点 https://www.xvideos.com 分类 /c/<slug>/<pg> 最新 /new/<pg> 最佳 /best
# 详情 /video.<eid>/<slug>（setVideoUrlHigh/Low/HLS）搜索 /?k=<wd>&p=<pg-1>
import html
import json
import re
import sys
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return 'XVideos'

    def init(self, extend=''):
        self.host = 'https://www.xvideos.com'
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
        self.block_words = ('萝莉', '幼女', '未成年', 'teen', 'schoolgirl',
                            '偷拍', '强奸', '迷奸', 'incest')
        self.classes = [
            ('new', '最新'), ('best', '最佳'),
            ('c/Asian_Woman-32', '亚洲'), ('c/Amateur-65', '素人'),
            ('c/Milf-19', '熟女'), ('c/Big_Tits-23', '巨乳'),
            ('c/Lesbian-26', '女同'), ('c/Anal-12', '肛交'),
            ('c/Blowjob-15', '口交'), ('c/Creampie-40', '中出'),
            ('c/Cumshot-18', '颜射'), ('c/Latina-16', '拉丁'),
            ('c/Black_Woman-30', '黑人'), ('c/Indian-89', '印度'),
            ('c/Arab-159', '阿拉伯'), ('c/ASMR-229', 'ASMR'),
            ('c/AI-239', 'AI'), ('c/Mature-38', '成熟'),
            ('c/Stockings-28', '丝袜'), ('c/Lingerie-83', '内衣'),
        ]

    def _fetch(self, url):
        if self.session is None:
            return ''
        for attempt in range(3):
            try:
                r = self.session.get(url, headers=self.headers, timeout=(5, 10),
                                     verify=False,
                                     proxies=self.session.proxies or None)
                r.encoding = 'utf-8'
                if r.status_code == 200 and ('thumb-block' in r.text
                                             or 'setVideoUrl' in r.text):
                    return r.text
            except Exception:
                pass
            time.sleep(1 + attempt)
        return ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.block_words)

    def _cards(self, page_html):
        items = []
        seen = set()
        pat = re.compile(
            r'<div id="video_([a-z0-9]+)"[^>]*class="frame-block thumb-block[^"]*"[^>]*>'
            r'(.*?)<p class="title"><a href="(/video\.[^"]+)"[^>]*>(.*?)</a>', re.S)
        for eid, body, href, title in pat.findall(page_html):
            if eid in seen:
                continue
            title = html.unescape(re.sub(r'<[^>]+>', '', title)).strip()
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1).replace('THUMBNUM', '5')
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', body)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({
                'vod_id': href,
                'vod_name': title[:80],
                'vod_pic': pic,
                'vod_remarks': hd,
            })
        if items:
            return items
        pat2 = re.compile(
            r'<a class="thumb-link" href="(/video\.([a-z0-9]+)/[^"]+)"[^>]*>(.*?)</a>'
            r'<div class="thumb-overlay">(.*?)</div>', re.S)
        for href, eid, body, overlay in pat2.findall(page_html):
            if eid in seen:
                continue
            am = re.search(r'<img[^>]*alt="([^"]*)"', body, re.S)
            title = html.unescape(am.group(1)).strip() if am else eid
            if not title or self._blocked(title):
                continue
            pic = ''
            m = re.search(r'data-src="(https://[^"]+\.jpg)"', body)
            if m:
                pic = m.group(1)
            hd = ''
            m = re.search(r'video-hd-mark">([^<]+)<', overlay)
            if m:
                hd = m.group(1).strip()
            seen.add(eid)
            items.append({'vod_id': href, 'vod_name': title[:80],
                          'vod_pic': pic, 'vod_remarks': hd})
        return items

    def _pagecount(self, pg, items):
        return pg + 1 if items else pg

    def homeContent(self, filter):
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.classes],
                'filters': {}}

    def homeVideoContent(self):
        return {'list': self._cards(self._fetch(self.host + '/'))}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        if tid == 'new':
            url = '%s/new/%d' % (self.host, pg - 1) if pg > 1 else self.host + '/'
        elif tid == 'best':
            url = self.host + '/best'
        else:
            url = '%s/%s/%d' % (self.host, tid, pg - 1) if pg > 1 \
                else '%s/%s' % (self.host, tid)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def searchContent(self, key, quick, pg=1):
        if self._blocked(key):
            pg = int(pg or 1)
            return {'page': pg, 'pagecount': pg, 'limit': 0, 'total': 0, 'list': []}
        pg = int(pg or 1)
        url = '%s/?k=%s&p=%d' % (self.host, quote(key), pg - 1)
        items = self._cards(self._fetch(url))
        return {'page': pg, 'pagecount': self._pagecount(pg, items),
                'limit': len(items), 'total': len(items), 'list': items}

    def _play_url(self, page_html):
        for name in ('setVideoUrlHigh', 'setVideoHLS', 'setVideoUrlLow'):
            m = re.search(name + r"\('([^']+)'\)", page_html)
            if m and m.group(1).startswith('http'):
                return m.group(1)
        return ''

    def detailContent(self, ids):
        href = ids[0] if isinstance(ids, (list, tuple)) else ids
        url = href if str(href).startswith('http') else self.host + str(href)
        page_html = self._fetch(url)
        play = self._play_url(page_html)
        title_m = re.search(r'<title>([^<]+)</title>', page_html)
        title = html.unescape(title_m.group(1)).replace(' - XVIDEOS.COM', '').strip() \
            if title_m else str(href)
        if self._blocked(title):
            return {'list': []}
        pic = ''
        m = re.search(r'<meta property="og:image" content="([^"]+)"', page_html)
        if m:
            pic = m.group(1)
        vod = {
            'vod_id': href,
            'vod_name': title[:100],
            'vod_pic': pic,
            'vod_play_from': 'XVideos',
            'vod_play_url': '播放$' + play if play else '',
        }
        return {'list': [vod]}

    def _is_media(self, url):
        return urlparse(url).scheme in ('http', 'https') and bool(
            re.search(r'\.(?:m3u8|mp4)(?:$|[?#])', urlparse(url).path, re.I))

    def _probe_media(self, url):
        if not self._is_media(url) or self.session is None:
            return False
        try:
            r = self.session.get(url, headers=dict(self.headers, Range='bytes=0-4095'),
                                 timeout=(5, 10), verify=False, stream=True,
                                 proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b'')
            return bool(r.ok and (b'#EXTM3U' in data or b'ftyp' in data[4:12]
                                  or 'video/' in r.headers.get('Content-Type', '')))
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        ok = self._probe_media(id)
        return {'parse': 0 if ok else 1, 'url': id,
                'header': json.dumps(self.headers)}

    def isVideoFormat(self, url):
        return self._is_media(url)

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None

    def destroy(self):
        pass
