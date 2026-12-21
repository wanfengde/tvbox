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
from urllib.parse import quote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|下载app|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)


class Spider(Spider):
    def getName(self):
        return '51吃瓜'

    def init(self, extend=''):
        self.hosts = ['https://51cgf39.com', 'https://cgicg25.com', 'https://chigua.com', 'https://51cg1.com']
        self._page_cache = {}
        self.host = self.hosts[0]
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
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
            'sec-ch-ua-mobile': '?1',
            'sec-ch-ua-platform': '"Android"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Upgrade-Insecure-Requests': '1',
        }
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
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
            ('lldd', '伦理道德'), ('snsn', '骚男骚女'), ('ldcg', '领导干部'),
            ('jpll', '软萌甜妹'), ('sjb', '竞技吃瓜'), ('qubk', '吃瓜看戏'),
            ('dcbq', '擦边撩骚'), ('zzs', '性爱技巧'), ('51hd', '往期活动'),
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

    def _fetch(self, url):
        path = url if url.startswith('http') else url
        if path.startswith('http'):
            from urllib.parse import urlparse as _up
            _p = _up(path); path = _p.path + (('?' + _p.query) if _p.query else '')
        import time as _t
        _hit = self._page_cache.get(path)
        if _hit and _t.time() - _hit[0] < 300:
            return _hit[1]
        session = self._get_session()
        if session is None:
            return ''
        for host in [self.host] + [h for h in self.hosts if h != self.host]:
            try:
                rsp = session.get(host + path, headers=dict(self.headers, Referer=host + '/'),
                                  timeout=(3, 6), verify=False,
                                  proxies=session.proxies or None)
                rsp.encoding = 'utf-8'
                text = rsp.text or ''
                # 国内域名 JS 跳转页：跟随到真实域名
                if len(text) < 2000 and '加载' in text:
                    m = re.search(r'href="(https?://[^"]+)"', text)
                    if m:
                        target = html.unescape(m.group(1))
                        from urllib.parse import urlparse as _up2
                        real = _up2(target).scheme + '://' + _up2(target).netloc
                        rsp = session.get(target, headers=dict(self.headers, Referer=real + '/'),
                                          timeout=(3, 6), verify=False,
                                          proxies=session.proxies or None)
                        rsp.encoding = 'utf-8'; text = rsp.text or ''
                        if len(text) > 5000 and ('post-card' in text or 'archives/' in text):
                            self.host = real
                            if real not in self.hosts: self.hosts.insert(0, real)
                            self._page_cache[path] = (__import__('time').time(), text)
                            return text
                        continue
                if len(text) > 5000:
                    if host != self.host:
                        self.host = host; self.headers['Referer'] = host + '/'
                    self._page_cache[path] = (__import__('time').time(), text)
                    return text
            except Exception:
                continue
        return ''

    @staticmethod
    def _clean(text):
        text = re.sub(r'<[^>]+>', '', text or '')
        return html.unescape(text).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    # 封面图床为 AES-CBC 加密内容（binary/octet-stream），直出不显示，走 localProxy 解密
    # 已实测与每日大赛同 key/iv，解密后为 JPEG（ff d8 ff）
    IMG_KEY = b'f5d965df75336270'
    IMG_IV = b'97b60394abc2fbe1'

    def _proxy_pic(self, pic):
        if not (pic or '').startswith('http'):
            return pic or ''
        try:
            proxy = self.getProxyUrl()
        except Exception:
            proxy = ''
        if proxy:
            return proxy + '&type=img&url=' + quote(pic, safe='')
        return pic

    def _decrypt_img(self, data):
        try:
            try:
                from Crypto.Cipher import AES
                dec = AES.new(self.IMG_KEY, AES.MODE_CBC, self.IMG_IV).decrypt(data)
            except ImportError:
                try:
                    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                    d = Cipher(algorithms.AES(self.IMG_KEY), modes.CBC(self.IMG_IV)).decryptor()
                    dec = d.update(data) + d.finalize()
                except ImportError:
                    return None
            if dec[:3] == b'\xff\xd8\xff':
                end = dec.rfind(b'\xff\xd9')
                return dec[:end + 2] if end != -1 else dec
            if dec[:8] == b'\x89PNG\r\n\x1a\n' or dec[:4] == b'GIF8' or dec[:4] == b'RIFF':
                pad = dec[-1]
                return dec[:-pad] if 0 < pad <= 16 else dec
            return None
        except Exception:
            return None

    def _parse_list(self, page_html):
        items, seen = [], set()
        pattern = re.compile(
            r'href="/archives/(\d+)/"\s*>\s*<div class="post-card" id="post-card-\1"[\s\S]*?[xz]-bg-loader-url="([^"]+)"'
            r'[\s\S]*?post-card-title"[^>]*>([^<]+)<')
        for m in pattern.finditer(page_html or ''):
            vid, pic, title = m.group(1), html.unescape(m.group(2)), self._clean(m.group(3))
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': self._proxy_pic(pic),
                'vod_remarks': '',
            })
        return items

    def _homeContent_impl(self, filter):
        return {
            'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
            'filters': {},
        }

    def _homeVideoContent_impl(self):
        items = self._parse_list(self._fetch('/category/wpcz/1/'))
        return {'list': items[:40]}

    def _categoryContent_impl(self, tid, pg, filter, extend):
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

    def _detailContent_impl(self, ids):
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]) if ids else ''
        else:
            vid = str(ids or '')
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        if not vid:
            return {'list': []}
        page = self._fetch('/archives/%s/' % vid)
        if not page:
            return {'list': []}
        title = ''
        tm = re.search(r'itemprop="headline"\s+content="([^"]+)"', page)
        if tm:
            title = self._clean(tm.group(1))
        if not title:
            tm = re.search(r'<title>(.*?)</title>', page, re.S)
            if tm:
                title = self._clean(tm.group(1)).split('|')[0].strip()
        # og:image 是站点默认图，真封面在 itemprop="image"
        pic = ''
        pm = re.search(r'itemprop="image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        if not pic:
            pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
            if pm and 'social-default' not in pm.group(1):
                pic = html.unescape(pm.group(1))
        desc = ''
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        if dm:
            desc = self._clean(dm.group(1))
        urls = self._detail_m3u8(page)
        eps = []
        for i, u in enumerate(urls, 1):
            eps.append('%s$%s' % ('播放' if i == 1 else '播放%d' % i, u))
        # 无集容错（公告/图文帖）：仍返回详情，播放线路留空不冒充
        vod = {
            'vod_id': vid,
            'vod_name': title or '51吃瓜',
            'vod_pic': self._proxy_pic(pic),
            'type_name': '51吃瓜',
            'vod_year': '',
            'vod_remarks': '' if eps else '暂无播放源',
            'vod_content': desc,
            'vod_play_from': '51吃瓜' if eps else '',
            'vod_play_url': '#'.join(eps),
        }
        return {'list': [vod]}

    def _searchContent_impl(self, key, quick, pg='1'):
        pg = int(pg or 1)
        items = self._parse_list(self._fetch('/search/%s/%s/' % (quote(key), pg)))
        return {
            'list': items,
            'page': pg,
            'pagecount': pg + 1 if len(items) >= 12 else pg,
            'limit': len(items) or 12,
            'total': len(items),
        }

    def _playerContent_impl(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        return {'parse': 1, 'playUrl': '', 'url': play_id,
                'header': json.dumps(self.headers)}


    def homeContent(self, filter):
        return json.dumps(self._homeContent_impl(filter), ensure_ascii=False)

    def homeVideoContent(self):
        return json.dumps(self._homeVideoContent_impl(), ensure_ascii=False)

    def categoryContent(self, tid, pg, filter, extend):
        return json.dumps(self._categoryContent_impl(tid, pg, filter, extend), ensure_ascii=False)

    def detailContent(self, ids):
        return json.dumps(self._detailContent_impl(ids), ensure_ascii=False)

    def searchContent(self, key, quick, pg='1'):
        return json.dumps(self._searchContent_impl(key, quick, pg), ensure_ascii=False)

    def playerContent(self, flag, id, vipFlags):
        return json.dumps(self._playerContent_impl(flag, id, vipFlags), ensure_ascii=False)

    def localProxy(self, param):
        try:
            if (param or {}).get('type') != 'img':
                return [404, 'text/plain', '', {}]
            url = (param or {}).get('url', '')
            if not url:
                return [404, 'text/plain', '', {}]
            session = self._get_session()
            rsp = session.get(url, headers=self.headers, timeout=(5, 10),
                              verify=False, proxies=session.proxies or None)
            content = rsp.content or b''
            if not content:
                return [404, 'text/plain', '', {}]
            if content[:3] != b'\xff\xd8\xff' and content[:8] != b'\x89PNG\r\n\x1a\n':
                content = self._decrypt_img(content) or b''
            if not content:
                return [404, 'text/plain', '', {}]
            ctype = 'image/jpeg'
            if content[:8] == b'\x89PNG\r\n\x1a\n':
                ctype = 'image/png'
            elif content[:4] == b'GIF8':
                ctype = 'image/gif'
            elif content[:4] == b'RIFF' and content[8:12] == b'WEBP':
                ctype = 'image/webp'
            return [200, ctype, content, {}]
        except Exception:
            return [404, 'text/plain', '', {}]
