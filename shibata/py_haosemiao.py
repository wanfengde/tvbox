# -*- coding: utf-8 -*-
# 好色猫 py 源：MacCMS v10，国内镜像优先、多镜像轮换+诊断卡、无预取线程。
import html
import json
import re
import sys
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider

_AD_RE = re.compile(r'(广告|推广|棋牌|博彩|赌场|彩票|开户|注册送|下载APP|官方网址|最新地址|防走失|点击进入|福利群|加微信|加QQ|telegram|电报群)', re.I)
_BLOCK = ('萝莉', '幼女', '未成年', '童颜', '少女', '学生', '偷拍', '监控', '换脸', '强奸', 'AI去衣', '去衣')


class Spider(Spider):
    _good_host = ''
    _bad_hosts = {}
    _cache = {}
    _session = None
    _last_diag = []
    # 永久入口 pov.haosemao.buzz 发布的主站镜像（2026-12-22 实测）
    _default_hosts = ['https://haosemao.sbs', 'https://haosemao2.sbs',
                      'https://haosemao3.sbs', 'https://haosemao4.sbs']
    classes = [('21', '网友自拍'), ('22', '酒店探花'), ('23', '野战车震'),
               ('24', '反差母狗'), ('25', '偷情少妇'), ('26', '嫩妹空姐'),
               ('27', '福利姬'), ('28', '人气主播'), ('29', '有码字幕'),
               ('30', 'JAV无码中字'), ('31', 'JAV自拍'), ('32', 'JAV无码'),
               ('33', '兄妹姐弟'), ('34', '父女乱伦'), ('35', '母子乱伦'),
               ('36', '岳父岳母'), ('37', '叔嫂乱伦'), ('38', '公媳乱伦'),
               ('39', '姐夫小姨'), ('40', '家庭乱伦'), ('41', '乱伦原创'),
               ('44', '留学生'), ('47', '欧美三级'), ('49', 'SM重口'),
               ('50', '吃瓜黑料'), ('51', 'AI短剧'), ('52', 'AI换脸'),
               ('53', 'AV解说')]

    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.hosts = list(self._default_hosts)
        self.host = self.hosts[0]
        self.headers = self._make_headers(self.host)

    def getName(self):
        return '好色猫'

    @staticmethod
    def _make_headers(host):
        return {'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36',
                'Referer': host + '/', 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'sec-ch-ua': '"Chromium";v="120", "Android WebView";v="120"',
                'sec-ch-ua-mobile': '?1', 'sec-ch-ua-platform': '"Android"',
                'Sec-Fetch-Dest': 'document', 'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'same-origin', 'Upgrade-Insecure-Requests': '1'}

    def init(self, extend=''):
        ext = extend
        try:
            if isinstance(ext, dict):
                ext = ext.get('host') or ext.get('url') or ''
            ext = str(ext or '').strip()
            if ext.startswith('{'):
                ext = str(json.loads(ext).get('host') or '')
            if ext and not ext.startswith('http'):
                ext = 'https://' + ext
            if ext:
                p = urlparse(ext)
                ext = p.scheme + '://' + p.netloc
                self.hosts = [ext] + [h for h in self._default_hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        self.headers = self._make_headers(self.host)

    def _get_session(self):
        if Spider._session is None:
            import requests
            Spider._session = requests.Session()
        return Spider._session

    def _ordered_hosts(self):
        now = time.time()
        hosts = list(self.hosts)
        if Spider._good_host in hosts:
            hosts.remove(Spider._good_host)
            hosts.insert(0, Spider._good_host)
        hosts.sort(key=lambda h: 1 if Spider._bad_hosts.get(h, 0) > now else 0)
        return hosts

    def _fetch(self, path):
        hit = Spider._cache.get(path)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        session = self._get_session()
        deadline = time.time() + 7
        diag = []
        for host in self._ordered_hosts():
            rem = deadline - time.time()
            if rem < 1:
                break
            try:
                r = session.get(host + path, headers=dict(self.headers, Referer=host + '/'),
                                timeout=(1, max(0.8, min(2.5, rem - 0.5))),
                                verify=False, stream=True)
                chunks, size = [], 0
                for c in r.iter_content(65536):
                    if c:
                        chunks.append(c)
                        size += len(c)
                    if time.time() > deadline or size > 1500000:
                        break
                r.close()
                text = b''.join(chunks).decode('utf-8', 'ignore')
                low = text[:4000].lower()
                if not (r.status_code == 200 and len(text) > 500 and
                        'just a moment' not in low and 'checkpoint' not in low and
                        ('/vod/play/id/' in text or 'player_aaaa' in text)):
                    raise ValueError('status=%s len=%s' % (r.status_code, len(text)))
                Spider._good_host = host
                Spider._bad_hosts.pop(host, None)
                Spider._cache[path] = (time.time(), text)
                self.host = host
                return text
            except Exception as e:
                Spider._bad_hosts[host] = time.time() + 60
                if Spider._good_host == host:
                    Spider._good_host = ''
                diag.append('%s:%s' % (host, type(e).__name__))
        Spider._last_diag = diag
        return hit[1] if hit else ''

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if not pic.startswith('http'):
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

    def _parse_list(self, page):
        items, seen = [], set()
        pat = re.compile(r'href="/index\.php/vod/play/id/(\d+)/sid/\d+/nid/\d+\.html"[^>]*>\s*<div class="img">\s*<img src="([^"]+)" alt="([^"]*)"[\s\S]{0,600}?<div class="duration">([^<]*)</div>', re.S)
        for m in pat.finditer(page or ''):
            vid, pic, title, dur = m.group(1), m.group(2), html.unescape(m.group(3)).strip(), m.group(4).strip()
            if vid in seen or not title or _AD_RE.search(title) or any(w in title for w in _BLOCK):
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title[:80],
                          'vod_pic': self._pic(pic), 'vod_remarks': dur})
        return items

    def _diag_card(self):
        return [{'vod_id': 'diag', 'vod_name': '诊断：镜像全挂 ' + ';'.join(Spider._last_diag[:4]),
                 'vod_pic': '', 'vod_remarks': '诊断卡'}]

    def homeContent(self, filter=False):
        return {'class': [{'type_id': t, 'type_name': n} for t, n in self.classes],
                'filters': {}, 'list': []}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/'))
        return {'list': items or self._diag_card()}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        page = self._fetch('/index.php/vod/show/id/%s/page/%d.html' % (tid, pg))
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/page/(\d+)\.html', page or '')]
        pagecount = max(pages) if pages else pg
        if not items:
            items = self._diag_card()
        return {'list': items, 'page': pg, 'pagecount': pagecount,
                'limit': len(items), 'total': pagecount * max(len(items), 1)}

    def _detail(self, vid):
        page = self._fetch('/index.php/vod/play/id/%s/sid/1/nid/1.html' % vid)
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page or '', re.S)
        url = ''
        if m:
            try:
                url = json.loads(m.group(1)).get('url') or ''
            except Exception:
                url = ''
        title = ''
        tm = re.search(r'<h1[^>]*>([^<]+)</h1>', page or '')
        if tm:
            title = html.unescape(tm.group(1)).strip()
        if not title:
            am = re.search(r'<img src="[^"]+" alt="([^"]+)"', page or '')
            title = html.unescape(am.group(1)).strip() if am else '好色猫'
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page or '') or re.search(r'<img[^>]+(?:data-src|src)="(https?://[^"]+\.(?:jpg|png|webp)[^"]*)"', page or '')
        pic = html.unescape(pm.group(1)) if pm else ''
        return title, pic, url

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        title, pic, url = self._detail(vid)
        play = '播放$' + vid if url else '诊断$diag'
        return {'list': [{'vod_id': vid, 'vod_name': title,
                           'vod_pic': self._pic(pic),
                           'vod_play_from': '好色猫', 'vod_play_url': play,
                           'vod_remarks': '' if url else '诊断：无直链 ' + ';'.join(Spider._last_diag[:3])}]}

    def searchContent(self, key, quick=False, pg=1):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        path = '/index.php/vod/search/wd/%s.html' % quote(str(key))
        if pg > 1:
            path = '/index.php/vod/search/page/%d/wd/%s.html' % (pg, quote(str(key)))
        items = self._parse_list(self._fetch(path))
        return {'list': items or self._diag_card(), 'page': pg,
                'pagecount': pg + (1 if items else 0), 'limit': len(items),
                'total': len(items)}

    _verified = set()

    def _probe_media(self, url):
        if url in Spider._verified:
            return True
        try:
            r = self._get_session().get(url, headers=dict(self.headers, Referer=self.host + '/'),
                                         timeout=(2, 4), verify=False, stream=True)
            data = next(r.iter_content(4096), b'')
            r.close()
            if r.status_code == 200 and b'#EXTM3U' in data:
                Spider._verified.add(url)
                return True
        except Exception:
            pass
        return False

    def playerContent(self, flag, id, vipFlags=None):
        title, pic, url = self._detail(str(id))
        if url:
            return {'parse': 0, 'playUrl': '', 'url': url,
                    'header': json.dumps(dict(self.headers, Referer=self.host + '/'))}
        return {'parse': 1, 'playUrl': '', 'url': self.host + '/index.php/vod/play/id/%s/sid/1/nid/1.html' % id,
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        try:
            url = param.get('url') if isinstance(param, dict) else ''
            if not url:
                return [404, 'text/plain', b'']
            r = self._get_session().get(url, headers=dict(self.headers, Referer=self.host + '/'),
                                         timeout=(3, 12), verify=False)
            ctype = r.headers.get('Content-Type') or 'image/jpeg'
            return [r.status_code, ctype, r.content]
        except Exception:
            return [404, 'text/plain', b'']

    def isVideoFormat(self, url):
        return '.m3u8' in str(url) or '.mp4' in str(url)

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass
