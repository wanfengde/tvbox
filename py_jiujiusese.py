# -*- coding: utf-8 -*-
# 久久瑟瑟 - OK影视/TVBox Python 爬虫源
# 站点为 MacCMS 结构，采集 API 已关闭，走 HTML 解析：
#   分类 /vodtype/{tid}/  分页 /vodtype/{tid}-{pg}/
#   详情 /voddetail/{id}/  播放 /vodplay/{id}-{sid}-{nid}/（player_aaaa 里取 m3u8）
#   搜索 /vodsearch/{wd}----------{pg}---/
# 换域名时不用改代码：在配置的 ext 里填新域名即可，如 "ext": "https://新域名"
import base64
import html
import json
import re
import sys
from urllib.parse import quote, unquote, urljoin, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return '久久瑟瑟'

    def init(self, extend=''):
        self.host = 'https://iegeewiet-4mag.hscwang26y2m.xyz'
        # ext 可传新域名，或 {"host": "https://新域名"} 的 JSON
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
        try:
            import requests
            self.session = requests.Session()
            self.session.headers.update(self.headers)
        except Exception:
            self.session = None
        # 不收录的分类：涉及未成年暗示 / 偷拍 / 换脸 / 泄露类
        self.block_type_ids = {'57', '58', '72', '73', '517'}
        self.block_words = ('萝莉', '幼女', '未成年', '偷拍', '换脸', '童颜')
        # 硬编码现导航 54 类（底线 5 类 57/58/72/73/517 已过滤），home 秒开不联网
        self.classes = [
            ('45', '视频一区'), ('63', 'AI短剧'), ('49', '国产精品'),
            ('50', '日本无码'), ('53', '欧美极品'), ('52', '中文字幕'),
            ('54', '动漫精品'), ('55', '淫欲痴女'), ('51', '精品日韩'),
            ('46', '视频二区'), ('61', '性感人妻'), ('64', '网红主播'),
            ('62', '三级伦理'), ('56', 'SM变态'), ('59', '女优明星'),
            ('47', '视频三区'), ('66', '国产自拍'), ('68', '剧情解说'),
            ('71', '网曝黑料'), ('70', '同性世界'), ('69', '制服诱惑'),
            ('67', '网曝吃瓜'), ('202', '麻豆传媒'), ('205', '天美传媒'),
            ('206', '果冻传媒'), ('207', '91制片厂'), ('208', '蜜桃传媒'),
            ('209', '精东影业'), ('210', '皇家华人'), ('223', '星空传媒'),
            ('401', '夢乃愛華'), ('402', '波多野结衣'), ('404', '河北彩花'),
            ('409', '桃乃木香奈'), ('412', '相澤南'), ('414', 'Miru'),
            ('419', '木下日葵'), ('429', '明里紬'), ('301', '200GANA'),
            ('302', '300MIUM'), ('308', '300MAAN'), ('309', '300NTK'),
            ('313', '336KNB'), ('329', 'AARM'), ('345', 'DVAJ'),
            ('326', 'MUDR'), ('501', '91沈先生'), ('502', '文轩探花'),
            ('503', '千人斩'), ('509', '李寻欢探花'), ('513', '酒店'),
            ('514', '小宝寻花'), ('515', '午夜寻花'), ('516', '91系列'),
        ]

    # ---------- 基础 ----------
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
                timeout=(1, 2), verify=False, stream=True,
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
        if not url.startswith('http'):
            url = urljoin(self.host + '/', url.lstrip('/'))
        # 按模板只用 session 取页；失败重试 1 次（第二次重建 session），
        # 详情页同样走这里，detail 失败也随之重试
        for attempt in range(2):
            try:
                if attempt:
                    proxies = getattr(getattr(self, 'session', None),
                                      'proxies', None)
                    self.session = None
                    session = self._get_session()
                    if session is not None and proxies:
                        session.proxies.update(proxies)
                else:
                    session = self._get_session()
                if session is not None:
                    rsp = session.get(url, headers=self.headers,
                                      timeout=(5, 10), verify=False,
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
        return html.unescape(text).strip()

    def _blocked(self, name):
        return any(w in (name or '') for w in self.block_words)

    def _parse_list(self, page_html):
        """解析列表页的缩略图条目：vod_id / 标题 / 封面"""
        items, seen = [], set()
        pattern = re.compile(
            r'<a[^>]+class="thumbnail"[^>]+href="/voddetail/(\d+)/"[^>]*'
            r'(?:title="([^"]*)")?[^>]*>(.*?)</a>', re.S)
        for m in pattern.finditer(page_html):
            vid, title, inner = m.group(1), self._clean(m.group(2) or ''), m.group(3)
            if vid in seen:
                continue
            if not title:
                alt = re.search(r'alt="([^"]*)"', inner)
                title = self._clean(alt.group(1)) if alt else ''
            if not title or self._blocked(title):
                continue
            pic = ''
            pm = re.search(r'(?:data-original|src)="(https?://[^"]+)"', inner)
            if pm:
                pic = html.unescape(pm.group(1))
            seen.add(vid)
            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': '',
            })
        return items

    # ---------- 首页 ----------
    def homeContent(self, filter):
        return {'class': [{'type_id': tid, 'type_name': name}
                           for tid, name in self.classes
                           if tid not in self.block_type_ids],
                'filters': {}}

    def homeVideoContent(self):
        items = self._parse_list(self._fetch('/jlhs/'))
        if not items:
            items = self._parse_list(self._fetch('/vodtype/63/'))
        return {'list': items[:40]}

    # ---------- 分类 ----------
    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        url = '/vodtype/%s/' % tid if pg <= 1 else '/vodtype/%s-%s/' % (tid, pg)
        page = self._fetch(url)
        items = self._parse_list(page)
        pages = [int(x) for x in re.findall(r'/vodtype/%s-(\d+)/' % tid, page)]
        pagecount = max(pages) if pages else pg
        return {
            'list': items,
            'page': pg,
            'pagecount': pagecount,
            'limit': len(items) or 20,
            'total': pagecount * (len(items) or 20),
        }

    # ---------- 详情 ----------
    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.search(r'(\d+)', vid)
        vid = m.group(1) if m else vid
        page = self._fetch('/voddetail/%s/' % vid)
        if not page:
            return {'list': []}

        title = ''
        tm = re.search(r'<title>(.*?)</title>', page, re.S)
        if tm:
            title = self._clean(tm.group(1)).split('_')[0]
        pic = ''
        pm = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if pm:
            pic = html.unescape(pm.group(1))
        text = self._clean(re.sub(r'\s+', ' ', page))
        type_name = ''
        km = re.search(r'类型[:：]\s*([^\s]+)', text)
        if km:
            type_name = km.group(1)
        remarks = ''
        rm = re.search(r'(更新至\d+集|全\d+集|已完结)', text)
        if rm:
            remarks = rm.group(1)
        year = ''
        ym = re.search(r'更新时间[:：]\s*(\d{4})', text)
        if ym:
            year = ym.group(1)
        desc = ''
        dm = re.search(r'property="og:description"\s+content="([^"]*)"', page)
        if dm:
            desc = self._clean(dm.group(1))

        # 播放集数：按线路 sid 分组，去重
        groups = {}
        for em in re.finditer(
                r'href="(/vodplay/%s-(\d+)-(\d+)/)"[^>]*>(.*?)</a>' % vid,
                page, re.S):
            path, sid, nid = em.group(1), em.group(2), int(em.group(3))
            name = self._clean(em.group(4)) or ('第%d集' % nid)
            groups.setdefault(sid, {})[nid] = '%s$%s' % (name, path)
        play_from, play_url = [], []
        for sid in sorted(groups, key=lambda s: int(s)):
            eps = [groups[sid][n] for n in sorted(groups[sid])]
            if eps:
                play_from.append('线路%s' % sid)
                play_url.append('#'.join(eps))

        vod = {
            'vod_id': vid,
            'vod_name': title,
            'vod_pic': pic,
            'type_name': type_name,
            'vod_year': year,
            'vod_remarks': remarks,
            'vod_content': desc,
            'vod_play_from': '$$$'.join(play_from),
            'vod_play_url': '$$$'.join(play_url),
        }
        return {'list': [vod]}

    # ---------- 搜索 ----------
    def searchContent(self, key, quick, pg='1'):
        pg = int(pg or 1)
        url = '/vodsearch/%s----------%s---/' % (quote(key), pg)
        items = self._parse_list(self._fetch(url))
        return {
            'list': items,
            'page': pg,
            'pagecount': pg + 1 if len(items) >= 12 else pg,
            'limit': len(items) or 12,
            'total': len(items),
        }

    # ---------- 播放 ----------
    def playerContent(self, flag, id, vipFlags):
        play_id = str(id)
        if self._is_media(play_id):
            return self._play_result(play_id)
        page = self._fetch(play_id)
        url = ''
        m = re.search(r'player_aaaa\s*=\s*(\{.*?\})\s*</script>', page, re.S)
        if not m:
            m = re.search(r'player_aaaa\s*=\s*(\{[^<]+\})', page)
        if m:
            try:
                data = json.loads(m.group(1))
                url = data.get('url', '') or ''
                encrypt = str(data.get('encrypt', '0'))
                if encrypt == '1':
                    url = unquote(url)
                elif encrypt == '2':
                    url = unquote(base64.b64decode(url).decode('utf-8', 'ignore'))
            except Exception:
                url = ''
        if not url:  # 兜底：直接在页面里找 m3u8
            mm = re.search(r'https?:\\/\\/[^"\' ]+?\.m3u8[^"\' ]*', page)
            if mm:
                url = mm.group(0).replace('\\/', '/')
        if url:
            return self._play_result(url)
        # 解析不到直链时交给壳嗅探播放页
        return {'parse': 1, 'playUrl': '',
                'url': urljoin(self.host + '/', play_id.lstrip('/')),
                'header': json.dumps(self.headers)}

    def localProxy(self, param):
        return [200, 'text/plain', '']
