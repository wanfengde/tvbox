# -*- coding: utf-8 -*-
# 一起草 - OK影视/TVBox Python 爬虫源
# 分类 /video/Categories/{id}-{pg}.html  搜索 /search/keyword/page/{pg}/wd/{wd}.html
# 详情/播放 /video/play/{id}-1-1.html（页面内直出 m3u8）
# 换域名不用改代码：配置 ext 填新域名，如 "ext": "https://新域名"
import html
import json
import re
import sys
from urllib.parse import quote, urljoin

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
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
            'Referer': self.host + '/',
        }
        self.block_words = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生',
                            '偷拍', '监控', '门事件', '换脸', '强奸', '迷奸',
                            'AI去衣', '去衣', '私拍流出', '私密视频流出', '视频泄密')
        self.classes = [
            ('1', '国产'), ('2', '日韩'), ('3', '欧美'), ('4', '伦理'),
            ('5', '动漫'), ('6', '同性恋'), ('9', '成人AI'), ('36', 'AI短剧'),
            ('11', '国产自拍'), ('12', '吃瓜黑料'), ('13', '探花现场'),
            ('14', '乱伦系列'), ('15', '国产av'), ('16', '福利姬'),
            ('18', '成人主播'), ('19', '无码中字'), ('20', 'JAV自拍'),
            ('21', '中文字幕'), ('22', 'jav无码'), ('23', 'AV解说'),
            ('24', '欧美大片'), ('25', '黑人专区'), ('26', '留学生'),
            ('27', '港台三级'), ('28', '日韩三级'), ('29', '欧美三级'),
            ('51', '东南亚三级'), ('30', '3D动漫'), ('31', '次元动漫'),
            ('32', '男同GAY'), ('33', '女同百合'), ('34', '伪娘'),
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
        return html.unescape(re.sub(r'<[^>]+>', '', text or '')).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/video/play/(\d+)-\d+-\d+\.html"[\s\S]*?'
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
        return {'list': self._parse_list(self._fetch('/video/Categories/1-1.html'))[:40]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        page = self._fetch('/video/Categories/%s-%s.html' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(
            r'/video/Categories/%s-(\d+)\.html' % re.escape(str(tid)), page)]
        pagecount = max(pages) if pages else pg
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items) or 20, 'total': pagecount * (len(items) or 20)}

    def detailContent(self, array):
        vid = re.search(r'(\d+)', str(array[0])).group(1)
        page = self._fetch('/video/play/%s-1-1.html' % vid)
        if not page:
            return {'list': []}
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        title = self._clean(tm.group(1)).split('_')[0].strip() if tm else ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        urls, seen = [], set()
        for m in re.finditer(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', page):
            u = html.unescape(m.group(1))
            if u not in seen:
                seen.add(u)
                urls.append(u)
        eps = ['%s$%s' % ('播放' if i == 1 else '播放%d' % i, u)
               for i, u in enumerate(urls, 1)]
        return {'list': [{
            'vod_id': vid, 'vod_name': title,
            'vod_pic': html.unescape(pm.group(1)) if pm else '',
            'type_name': '一起草', 'vod_year': '', 'vod_remarks': '',
            'vod_content': '', 'vod_play_from': '一起草',
            'vod_play_url': '#'.join(eps)}]}

    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch(
            '/search/keyword/page/%s/wd/%s.html' % (pg, quote(key))))
        return {'list': items, 'page': pg,
                'pagecount': pg + 1 if len(items) >= 12 else pg,
                'limit': len(items) or 12, 'total': len(items)}

    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        return {'parse': 0 if ('.m3u8' in play_id or '.mp4' in play_id) else 1,
                'playUrl': '', 'url': play_id, 'header': self.headers}

    def localProxy(self, param):
        return None
