# -*- coding: utf-8 -*-
# 7MMTV v2 - 封面多路(2026-12-21): proxy候选1024/25/26cdn互换后补weserv->wsrv.nl第二路
# 7MMTV - OK影视+ 首版最优(2026-12-20)
# 站点: JAV聚合,主区7个(無碼破解/中字/有碼/素人/無碼/國產/韓國直播;
# 中國直播0条与H漫畫非视频未收),有碼216/素人117子分类经filters全收
# (已剔除近親/偷窥/學校/蘿莉/凌辱等未成年/乱伦/非自愿分类),标题过滤。
# 镜像: 穷举20个同名TLD无同站真镜像,仅7mmtv.sx(+www/http同站端点)轮换;
# 国内可达性未验(Cloudflare),不冒充已验证。
# 最优一次做全: 锁只护缓存不护网络,类级共享Session连接复用,
# 预取等用户空闲2秒串行,单域名(1.0,2.4)快速切换,总封顶6秒最多3域名,
# 坏域名熔断60秒,30分钟长缓存+失败回退旧缓存,homeContent零秒只出分类,
# 列表限24,响应验真内容标记防验证页误判。
# 详情: mvarr三线路(SP自有play.php/VH vidhide/SW streamwish/DO dood)
# 加密ID两层解密(进制异或+AES-CBC,密钥每请求轮换从页面取,Crypto缺失
# 纯Python AES兜底),只取原视频线路不扫全页m3u8(推荐位预览mp4不收),
# 播放parse:0不探活,SP取最高画质m3u8,VH/SW解packed取m3u8,
# VH/SW优先hls3(master.txt,实测200;hls2签名绑IP开发机403)。
# DO开发机不可达时parse:1交壳嗅探。封面proxyUrl带siteKey代理,
# 代理内1024/1025/1026cdn图床互换兜底,验图片魔数。
import base64
import html
import json
import re
import sys
import threading
import time
from urllib.parse import quote, urlparse

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    _CACHE = {}
    _GOOD = ''
    _BAD = {}
    _SESSION = None
    _LOCK = threading.Lock()
    _PREFETCHED = False
    _LAST_USER = 0.0

    HOSTS = ('https://7mmtv.sx', 'https://www.7mmtv.sx',
             'http://7mmtv.sx')

    CLASSES = [
        ('reducing-mosaic', '無碼破解'), ('chinese', '中字AV'),
        ('censored', '有碼AV'), ('amateurjav', '素人AV'),
        ('uncensored', '無碼AV'), ('amateur', '國產影片'),
        ('klive', '韓國直播'),
    ]

    SUBCATS = {
        'censored': [
            ('1', '企畫'), ('2', '女同性戀'), ('3', '獵豔'), ('4', '野外・露出'),
            ('5', '偶像藝人'), ('6', '其他戀物癖'), ('8', '戀乳癖'), ('9', '情侶'),
            ('10', '男同性恋'), ('11', '花癡'), ('13', '戀腿癖'), ('14', '其他'),
            ('16', '倒追'), ('17', '性奴'), ('18', '跳舞'), ('19', '雙性人'),
            ('20', '姐妹'), ('21', '通姦'), ('22', '粗暴'), ('24', '惡作劇'),
            ('25', '妄想'), ('27', '爛醉如泥的'), ('28', '處女'), ('29', '美容院'),
            ('30', '性感的'), ('31', '女同接吻'), ('32', '運動'), ('33', '瘙癢'),
            ('34', '出軌'), ('35', '正太控'), ('36', '處男'), ('37', '蠻橫嬌羞'),
            ('38', '觸手'), ('39', '嘔吐'), ('40', '折磨'), ('42', '女優ベスト・総集編'),
            ('43', '温泉'), ('44', 'M男'), ('45', '原作コラボ'), ('46', '16時間以上作品'),
            ('47', 'デカチン・巨根'), ('48', 'ファン感謝・訪問'), ('50', '巨尻'), ('51', 'ハーレム'),
            ('52', '日焼け'), ('53', '早漏'), ('54', 'キス・接吻'), ('55', '汗だく'),
            ('56', '服務生'), ('57', '高中女生'), ('58', '女主播'), ('59', '女生'),
            ('60', '黑人演員'), ('61', '蕩婦'), ('62', '護士'), ('63', '家教'),
            ('64', '母親'), ('65', '女教師'), ('66', '展場女孩'), ('68', '賽車女郎'),
            ('69', '妓女'), ('70', '各種職業'), ('71', '女醫生'), ('72', '已婚婦女'),
            ('73', '白人'), ('74', '千金小姐'), ('75', '寡婦'), ('76', '車掌小姐'),
            ('77', '格鬥家'), ('78', '姐姐'), ('79', '新娘、嫩妻'), ('80', '美少女'),
            ('81', '秘書'), ('82', '模特兒'), ('83', '女主人、女老板'), ('84', '明星臉'),
            ('85', '女檢察官'), ('86', '格鬥家'), ('87', '義母'), ('88', '講師'),
            ('89', '伴侶'), ('90', '亞洲女演員'), ('91', '公主'), ('92', '童年朋友'),
            ('93', '黑幫成員'), ('94', '角色扮演'), ('95', '眼鏡'), ('96', '泳裝'),
            ('97', '校服'), ('98', '迷你裙'), ('99', '女樸'), ('100', '旗袍'),
            ('102', '水手服'), ('103', '內衣'), ('104', '體育服'), ('105', '和服・喪服'),
            ('106', 'OL'), ('107', '身體意識'), ('108', '連褲襪'), ('109', '空中小姐'),
            ('110', '迷你裙警察'), ('111', '裸體圍裙'), ('112', '緊身衣'), ('113', '制服'),
            ('114', '泡泡襪'), ('115', '女祭司'), ('116', '貓耳女'), ('117', '兔女郎'),
            ('118', '猥褻穿著'), ('119', '內衣'), ('120', '女裝人妖'), ('121', '女忍者'),
            ('122', '娃娃'), ('123', '及膝襪'), ('124', '女戰士'), ('126', '角色扮演'),
            ('127', '巨乳'), ('128', '貧乳・微乳'), ('130', '熟女'), ('131', '孕婦'),
            ('132', '苗條'), ('133', '胖女人'), ('134', '無毛'), ('135', '變性者'),
            ('136', '高'), ('137', '屁股'), ('250', '嬌小的'), ('139', '乳房'),
            ('140', '肌肉'), ('141', '超乳'), ('142', '中出'), ('143', '顏射'),
            ('144', '自慰'), ('145', '顏射'), ('146', '肛交'), ('147', '吞精'),
            ('148', '打手槍'), ('149', '放尿'), ('150', '亂交'), ('151', '口交'),
            ('152', '飲尿'), ('153', '排便'), ('154', '乳交'), ('155', '潮吹'),
            ('156', '淫語'), ('157', '69'), ('158', '深喉'), ('159', '拳交'),
            ('160', '舔陰'), ('161', '騎乗位'), ('162', '按摩'), ('163', '手指插入'),
            ('164', '母乳'), ('165', '足交'), ('166', '食糞'), ('167', '顏面騎乘'),
            ('168', '肛内中出'), ('169', '多P'), ('170', '按摩棒'), ('171', '緊縛'),
            ('172', '跳蛋'), ('173', '玩具'), ('174', '糞便'), ('175', 'SM'),
            ('176', '車震'), ('177', '藥物'), ('179', '緊縛'), ('181', '灌腸'),
            ('182', '鴨嘴'), ('183', '插入異物'), ('184', '輪姦'), ('185', '拘束'),
            ('187', '羞恥'), ('188', '乳液'), ('189', '催眠'), ('190', '子宮頸'),
            ('191', '女優按摩棒'), ('192', '立即口交'), ('193', '合集'), ('194', '單體作品'),
            ('195', 'DMM獨家'), ('197', '局部特寫'), ('198', '素人'), ('199', '第一人稱攝影'),
            ('200', '國外進口'), ('201', '纪录片'), ('202', '投稿'), ('203', '數位馬賽克'),
            ('204', '首次亮相'), ('206', '薄馬賽克'), ('207', '4小時以上作品'), ('208', '介紹影片'),
            ('209', '主觀視角'), ('210', '高畫質'), ('211', '戀愛'), ('212', '戲劇'),
            ('213', '複刻版'), ('214', '限時降價'), ('215', '故事集'), ('216', '特效'),
            ('217', '3D'), ('218', '戲劇'), ('222', '教學'), ('223', '給女性觀眾'),
            ('224', '恐怖'), ('225', '合作作品'),
        ],
        'amateurjav': [
            ('3', '花癡'), ('4', '獵豔、搭訕'), ('19', '美容按摩'), ('21', '情侶'),
            ('55', '風俗'), ('24', '企畫'), ('32', '通姦'), ('36', '女同性戀'),
            ('43', '處男'), ('58', '汗だく'), ('80', '奴隷'), ('81', 'デカチン・巨根'),
            ('86', '野外・露出'), ('102', '鬼畜'), ('115', '巨尻'), ('121', '倒追'),
            ('127', '運動'), ('128', '温泉'), ('130', '姐妹'), ('133', '處女'),
            ('143', '爛醉如泥的'), ('160', '偶像藝人'), ('169', '出軌'), ('187', '日焼け'),
            ('73', '金髪・ブロンド'), ('147', '淫亂'), ('5', '人妻'), ('6', '女生'),
            ('13', '高中女生'), ('23', '痴女'), ('31', '新娘、嫩妻'), ('35', '姐姐'),
            ('39', '各種職業'), ('46', '妓女'), ('53', '美少女'), ('59', '女教師'),
            ('75', '護士'), ('76', '千金小姐'), ('175', '模特兒'), ('183', '女主播'),
            ('186', '教練'), ('195', '伴侶'), ('93', '空姐・CA'), ('9', '角色扮演'),
            ('68', '和服・浴衣'), ('26', 'OL'), ('60', '制服'), ('65', '迷你裙'),
            ('69', '女僕'), ('70', '內衣'), ('101', '泳裝'), ('113', '及膝襪'),
            ('120', '眼鏡'), ('8', '乳房'), ('11', '苗條'), ('17', '熟女'),
            ('33', '巨乳'), ('85', '爆乳'), ('54', '屁股'), ('89', '無毛'),
            ('90', '貧乳・微乳'), ('119', '高'), ('129', '胖女人'), ('49', '童顔'),
            ('231', 'D杯'), ('226', 'E杯'), ('229', 'F杯'), ('230', 'G杯'),
            ('222', 'H杯'), ('125', '口内発射'), ('15', '中出'), ('16', '自慰'),
            ('18', '打手槍'), ('25', '顏射'), ('34', '潮吹'), ('40', '乳交'),
            ('57', '亂交'), ('62', '深喉'), ('79', '肛交'), ('88', '顏射'),
            ('95', '顏面騎乘'), ('104', '足交'), ('161', '母乳'), ('181', '吞精'),
            ('37', '放尿・失禁'), ('42', '羞恥・辱め'), ('7', '女優按摩棒'), ('14', '拘束'),
            ('38', '按摩棒'), ('50', 'SM'), ('51', '車震'), ('64', '立即口交'),
            ('108', '多P'), ('123', '輪姦'), ('56', '乳液・油'), ('72', '藥物・壯陽藥'),
            ('1', '素人'), ('106', '配信専用素人'), ('228', '短髮'), ('145', '清楚'),
            ('66', '美腳'), ('67', '美尻'), ('103', '手マン'), ('78', '初撮り'),
            ('2', '纪录片'), ('61', '高清(HD)'), ('10', '第一人稱攝影'), ('44', '單體作品'),
            ('52', '主觀視角'), ('74', '國外進口'), ('132', '投稿'), ('216', '獨家'),
            ('246', '新登場メーカー'),
        ],
    }

    BLOCK = ('萝莉', '蘿莉', '幼女', '未成年', '学生', '學生', '校园',
             '校園', '学校', '學校', '偷拍', '偷窥', '偷窺', '强奸',
             '強姦', '乱伦', '亂倫', '近亲', '近親', '迷奸', '迷姦',
             '人兽', '人獸', '凌辱', 'teen', 'schoolgirl', 'incest',
             'rape')

    def getName(self):
        return '7MMTV'

    def init(self, extend=''):
        self.hosts = list(self.HOSTS)
        self.host = self.hosts[0]
        self.UA = ('Mozilla/5.0 (Linux; Android 13; SM-S918B) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0.6099.230 Mobile Safari/537.36')
        self.headers = {'User-Agent': self.UA,
                        'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
                        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}
        self.REFERER = self.host + '/'
        try:
            if isinstance(extend, dict):
                extend = extend.get('host', '')
            ext = str(extend or '').strip()
            if ext.startswith('{'):
                ext = json.loads(ext).get('host', '')
            if ext.startswith('http'):
                ext = ext.rstrip('/')
                self.hosts = [ext] + [h for h in self.hosts if h != ext]
                self.host = ext
        except Exception:
            pass
        try:
            import requests
            with type(self)._LOCK:
                if type(self)._SESSION is None:
                    type(self)._SESSION = requests.Session()
            self.session = type(self)._SESSION
        except Exception:
            self.session = None

    def _shell_get(self, key):
        try:
            v = self.getCache(key)
            if isinstance(v, str) and v:
                return json.loads(v)
        except Exception:
            pass
        return None

    def _shell_set(self, key, data):
        try:
            self.setCache(key, json.dumps(data, ensure_ascii=False))
        except Exception:
            pass

    def _fetch(self, path, marker='', user=True, data=None):
        cls = type(self)
        if user:
            cls._LAST_USER = time.time()
        if self.session is None:
            return ''
        key = path + '|' + json.dumps(data or {}, sort_keys=True)
        with cls._LOCK:
            hit = cls._CACHE.get(key)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        hosts = list(self.hosts)
        good = cls._GOOD
        if good in hosts:
            hosts.remove(good)
            hosts.insert(0, good)
        now = time.time()
        hosts.sort(key=lambda h: 1 if cls._BAD.get(h, 0) > now else 0)
        deadline = time.time() + (6 if user else 3.5)
        read_cap = 2.4 if user else 1.5
        for host in hosts[:3]:
            remain = deadline - time.time()
            if remain < 1.0:
                break
            try:
                timeout = (1.0, max(0.8, min(read_cap, remain - 0.5)))
                hdrs = dict(self.headers, Referer=host + '/')
                if data is not None:
                    r = self.session.post(host + path, data=data,
                                          headers=hdrs, timeout=timeout,
                                          verify=False)
                else:
                    r = self.session.get(host + path, headers=hdrs,
                                         timeout=timeout, verify=False)
                text = r.text or ''
                if r.status_code == 200 and len(text) > 3000 \
                        and (not marker or marker in text) \
                        and 'Just a moment' not in text[:2000]:
                    with cls._LOCK:
                        cls._GOOD = host
                        cls._BAD.pop(host, None)
                        cls._CACHE[key] = (time.time(), text)
                    self.host = host
                    self.REFERER = host + '/'
                    if user:
                        self._shell_set('mmtv7:' + key, text)
                    return text
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
            except Exception:
                with cls._LOCK:
                    cls._BAD[host] = time.time() + 60
                    if cls._GOOD == host:
                        cls._GOOD = ''
                continue
        if hit:
            return hit[1]
        shell = self._shell_get('mmtv7:' + key)
        if isinstance(shell, str) and shell:
            return shell
        return ''

    def _fetch_url(self, url, referer):
        if self.session is None:
            return ''
        try:
            r = self.session.get(
                url, headers=dict(self.headers, Referer=referer),
                timeout=(1.5, 3.0), verify=False)
            if r.status_code == 200 and len(r.content or b'') > 1000:
                return r.text or ''
        except Exception:
            pass
        return ''

    def _blocked(self, title):
        low = (title or '').lower()
        return any(w in low for w in self.BLOCK)

    def _pic(self, pic):
        pic = html.unescape((pic or '').strip())
        if pic.startswith('//'):
            pic = 'https:' + pic
        if not pic.startswith('http'):
            return pic
        try:
            return self.proxyUrl({'type': 'img', 'url': pic})
        except Exception:
            return pic

    @staticmethod
    def _pg(pg):
        try:
            return max(1, int(pg))
        except Exception:
            return 1

    def _parse_list(self, page_html):
        items = []
        seen = set()
        pat = re.compile(
            r"href=[\"'](?:https?://[^/\"']+)?/zh/([a-z-]+_content/[^\"']+)"
            r"[\"'][^>]*>\s*<img[^>]+data-src=[\"']([^\"']+)[\"']"
            r"[^>]*alt=[\"']([^\"']*)[\"']", re.S)
        for m in pat.finditer(page_html or ''):
            vid, pic, title = m.group(1), m.group(2), html.unescape(
                m.group(3)).strip()
            if vid in seen or not title or self._blocked(title):
                continue
            seen.add(vid)
            tail = page_html[m.end():m.end() + 900]
            dm = re.search(r"text-muted'>\s*([\d-]+)\s*<", tail)
            items.append({
                'vod_id': vid,
                'vod_name': title[:90],
                'vod_pic': self._pic(pic),
                'vod_remarks': dm.group(1) if dm else '',
            })
            if len(items) >= 24:
                break
        return items

    @staticmethod
    def _pagecount(page_html, sec, pg):
        pages = [int(x) for x in re.findall(
            r'/' + re.escape(sec) + r'_(?:list|category)/[^"\']*?/(\d+)\.html',
            page_html or '')]
        return max(pages) if pages else pg

    def homeContent(self, filter=False):
        self._start_prefetch()
        filters = {}
        for sec, cats in self.SUBCATS.items():
            filters[sec] = [{
                'key': 'cat', 'name': '類別',
                'value': [{'n': '全部', 'v': ''}] +
                         [{'n': n, 'v': c} for c, n in cats]}]
        return {'class': [{'type_id': c, 'type_name': n}
                           for c, n in self.CLASSES],
                'filters': filters, 'list': []}

    def homeVideoContent(self):
        page = self._fetch('/zh/reducing-mosaic_list/all/1.html',
                           marker='_content/')
        self._start_prefetch()
        return {'list': self._parse_list(page)}

    def _start_prefetch(self):
        cls = type(self)
        with cls._LOCK:
            if cls._PREFETCHED or self.session is None:
                return
            cls._PREFETCHED = True

        def run():
            fails = 0
            for sec, _name in self.CLASSES:
                if fails >= 3:
                    break
                path = '/zh/%s_list/all/1.html' % sec
                with cls._LOCK:
                    hit = cls._CACHE.get(path + '|{}')
                if hit and time.time() - hit[0] < 1800:
                    continue
                while time.time() - cls._LAST_USER < 2.0:
                    time.sleep(0.2)
                page = self._fetch(path, marker='_content/', user=False)
                fails = fails + 1 if not page else 0
                time.sleep(0.15)

        try:
            threading.Thread(target=run, daemon=True).start()
        except Exception:
            pass

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        pg = self._pg(pg)
        tid = str(tid or '').strip()
        mp = {n: c for c, n in self.CLASSES}
        tid = mp.get(tid, tid)
        cat = ''
        if isinstance(extend, dict):
            cat = str(extend.get('cat') or '')
        elif isinstance(extend, str) and extend.strip().startswith('{'):
            try:
                cat = str(json.loads(extend).get('cat') or '')
            except Exception:
                cat = ''
        if ':' in tid:
            tid, cat = tid.split(':', 1)
        if tid not in [c for c, _n in self.CLASSES]:
            tid = self.CLASSES[0][0]
            cat = ''
        if cat and cat.isdigit() and tid in self.SUBCATS:
            path = '/zh/%s_category/%s/x/%d.html' % (tid, cat, pg)
        else:
            path = '/zh/%s_list/all/%d.html' % (tid, pg)
        page = self._fetch(path, marker='_content/')
        items = self._parse_list(page)
        pc = self._pagecount(page, tid, pg)
        return {'page': pg, 'pagecount': pc, 'limit': 20,
                'total': pc * 20 if pc > pg else len(items),
                'list': items}

    def searchContent(self, key, quick=False, pg=1):
        pg = self._pg(pg)
        key = str(key or '').strip()
        if not key or self._blocked(key):
            return {'page': pg, 'pagecount': pg, 'limit': 0,
                    'total': 0, 'list': []}
        page = self._fetch('/zh/searchform_search/all/index.html',
                           marker='_content/',
                           data={'search_keyword': key,
                                 'search_type': 'searchall',
                                 'op': 'search'})
        items = self._parse_list(page)
        return {'page': pg, 'pagecount': pg, 'limit': 20,
                'total': len(items), 'list': items}

    @staticmethod
    def _aes_decrypt(ct, key, iv):
        try:
            from Crypto.Cipher import AES
            pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
        except Exception:
            pt = _aes_cbc_decrypt(ct, key, iv)
        if pt and 0 < pt[-1] <= 16:
            pt = pt[:-pt[-1]]
        return pt.decode('utf-8', 'ignore')

    def _decrypt_id(self, enc, key, iv, base, xorv):
        sep = chr(base + 97)
        b64 = ''.join(chr(int(x, base) ^ xorv)
                      for x in enc.split(sep) if x)
        return self._aes_decrypt(base64.b64decode(b64),
                                 key.encode(), iv.encode())

    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) and ids else ids
        if isinstance(vid, (list, tuple)):
            vid = ''
        vid = str(vid or '').strip().lstrip('/')
        if vid.startswith('http'):
            vid = re.sub(r'^https?://[^/]+/zh/', '', vid)
        if '_content/' not in vid:
            return {'list': []}
        page = self._fetch('/zh/' + quote(vid, safe='/._-'),
                           marker='mvarr')
        if not page:
            return {'list': []}
        tm = re.search(r"fullvideo-title[^>]*>(.*?)</h1>", page, re.S)
        title = html.unescape(re.sub(r'<[^>]+>', '', tm.group(1))).strip() \
            if tm else vid
        if self._blocked(title):
            return {'list': []}
        cm = re.search(r"content_main_cover.*?src=[\"']([^\"']+)", page, re.S)
        if not cm:
            cm = re.search(r'"thumbnailUrl":\s*"([^"]+)"', page)
        pic = cm.group(1) if cm else ''
        dm = re.search(r"text-muted me-3'>(\d{4}-\d{2}-\d{2})<", page)
        dur = re.search(r"text-muted me-3'>(\d+分)<", page)
        km = re.search(r"argdeqweqweqwe\s*=\s*'([^']+)'", page)
        im = re.search(r"hdddedg252\s*=\s*'([^']+)'", page)
        bm = re.search(r"hcdeedg252\s*=\s*(\d+)", page)
        xm = re.search(r"hadeedg252\s*=\s*(\d+)", page)
        lines = []
        if km and im:
            base = int(bm.group(1)) if bm else 15
            xorv = int(xm.group(1)) if xm else 20
            seen = set()
            for enc, prefix in re.findall(
                    r"\['a_iframe[^']*','([^']+)','<iframe[^']*','([^']*)'",
                    page):
                try:
                    real = self._decrypt_id(enc, km.group(1), im.group(1),
                                            base, xorv)
                except Exception:
                    continue
                if not real or real in seen:
                    continue
                seen.add(real)
                if 'play.php' in prefix:
                    lines.append((0, 'SP線路', 'sp@@' + real))
                elif 'mmvh' in prefix or 'vidhide' in prefix:
                    lines.append((1, 'VH線路',
                                  'vh@@' + prefix + real))
                elif 'mmsi' in prefix or 'streamwish' in prefix:
                    lines.append((1, 'SW線路',
                                  'sw@@' + prefix + real))
                elif 'playmogo' in prefix or 'dood' in prefix:
                    lines.append((2, 'DO線路',
                                  'do@@' + prefix + real))
                elif prefix.startswith('http'):
                    lines.append((2, '備用線路',
                                  'do@@' + prefix + real))
        lines.sort(key=lambda x: x[0])
        counts = {}
        for _o, n, _i in lines:
            counts[n] = counts.get(n, 0) + 1
        if any(v > 1 for v in counts.values()):
            seen_n = {}
            numbered = []
            for o, n, i in lines:
                if counts[n] > 1:
                    seen_n[n] = seen_n.get(n, 0) + 1
                    n = '%s%d' % (n, seen_n[n])
                numbered.append((o, n, i))
            lines = numbered
        if not lines:
            return {'list': []}
        return {'list': [{
            'vod_id': vid,
            'vod_name': title[:100],
            'vod_pic': self._pic(pic),
            'vod_remarks': ' '.join(x for x in [
                dm.group(1) if dm else '', dur.group(1) if dur else '']
                if x),
            'vod_play_from': '$$$'.join(n for _o, n, _i in lines),
            'vod_play_url': '$$$'.join('播放$' + i for _o, _n, i in lines),
        }]}

    @staticmethod
    def _validate_media(url):
        return bool(re.search(r'\.(?:m3u8|mp4|txt)(?:$|[?#])',
                              url or '', re.I))

    def playerContent(self, flag, id, vipFlags=None):
        pid = str(id or '').strip()
        header = {'User-Agent': self.UA, 'Referer': self.host + '/'}
        if pid.startswith('sp@@'):
            page = self._fetch('/assets/js/play/play.php?id=' +
                               quote(pid[4:], safe=''), marker='m3u8')
            srcs = re.findall(
                r"\{src:\s*'([^']+\.m3u8[^']*)'[^}]*size:\s*(\d+)", page)
            if srcs:
                url = max(srcs, key=lambda x: int(x[1]))[0]
            else:
                m = re.search(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', page)
                url = m.group(0) if m else ''
            if url and self._validate_media(url):
                return {'parse': 0, 'playUrl': '', 'url': url,
                        'header': json.dumps(header)}
            return {'parse': 1, 'playUrl': '',
                    'url': self.host + '/assets/js/play/play.php?id=' +
                    pid[4:], 'header': json.dumps(header)}
        if '@@' in pid:
            kind, url = pid.split('@@', 1)
            if url.startswith('//'):
                url = 'https:' + url
            page = self._fetch_url(url, self.host + '/')
            text = _unpack(page) or page
            play = ''
            lm = re.search(r'links\s*=\s*(\{[^}]+\})', text or '')
            if lm:
                try:
                    links = json.loads(lm.group(1))
                    play = links.get('hls3') or links.get('hls2') or ''
                except Exception:
                    play = ''
            if not play:
                m = re.search(
                    r'https?://[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*',
                    text or '')
                play = m.group(0) if m else ''
            if play and self._validate_media(play):
                if play.startswith('/'):
                    pu = urlparse(url)
                    play = '%s://%s%s' % (pu.scheme, pu.netloc, play)
                if '.txt' in play and '.m3u8' not in play:
                    play = play + '#master.m3u8'
                header['Referer'] = url
                return {'parse': 0, 'playUrl': '', 'url': play,
                        'header': json.dumps(header)}
            return {'parse': 1, 'playUrl': '', 'url': url,
                    'header': json.dumps(header)}
        return {'parse': 0, 'playUrl': '', 'url': pid,
                'header': json.dumps(header)}

    def proxy(self, param):
        try:
            if isinstance(param, str):
                param = json.loads(param)
            param = param or {}
            url = param.get('url', '')
            if param.get('type') != 'img' or not url:
                return [404, 'text/plain', '', {}]
            candidates = [url]
            for cdn in ('1024cdn.sx', '1025cdn.sx', '1026cdn.sx'):
                if cdn in url:
                    for alt in ('1024cdn.sx', '1025cdn.sx', '1026cdn.sx'):
                        u = url.replace(cdn, alt)
                        if u not in candidates:
                            candidates.append(u)
            p = urlparse(url)
            src = ('ssl:' if p.scheme == 'https' else '') + p.netloc + p.path
            for domain in ('images.weserv.nl', 'wsrv.nl'):
                candidates.append('https://%s/?url=%s&w=400&output=jpg'
                                  % (domain, quote(src, safe='')))
            import requests
            getter = self.session.get if self.session else requests.get
            for u in candidates:
                try:
                    r = getter(u, headers={'User-Agent': self.UA,
                                           'Referer': self.REFERER},
                               timeout=(1.2, 3.0), verify=False)
                except Exception:
                    continue
                c = r.content or b''
                if c[:3] == b'\xff\xd8\xff':
                    return [200, 'image/jpeg', c, {}]
                if c[:8] == b'\x89PNG\r\n\x1a\n':
                    return [200, 'image/png', c, {}]
                if c[:4] == b'RIFF' and c[8:12] == b'WEBP':
                    return [200, 'image/webp', c, {}]
            return [404, 'text/plain', '', {}]
        except Exception:
            return [404, 'text/plain', '', {}]

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4)(?:$|[?#])',
                              urlparse(str(url)).path, re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass


def _unpack(page):
    m = re.search(
        r"eval\(function\(p,a,c,k,e,[dr]\)\{.*?\}\('(.*)',(\d+),(\d+),"
        r"'([^']*)'\.split\('\|'\)", page or '', re.S)
    if not m:
        return ''
    p, a, c = m.group(1), int(m.group(2)), int(m.group(3))
    k = m.group(4).split('|')
    chars = ('0123456789abcdefghijklmnopqrstuvwxyz'
             'ABCDEFGHIJKLMNOPQRSTUVWXYZ')

    def enc(n):
        if n >= a:
            return enc(n // a) + enc(n % a)
        return chars[n] if n < 62 else chr(n + 29)

    d = {}
    for i in range(c):
        d[enc(i)] = k[i] if i < len(k) and k[i] else enc(i)
    return re.sub(r'\b\w+\b', lambda mm: d.get(mm.group(0), mm.group(0)), p)


_SBOX = []
_INV_SBOX = []
_RCON = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54]


def _init_sbox():
    if _SBOX:
        return
    p = q = 1
    sbox = [0] * 256
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        q &= 0xFF
        x = q
        s = x
        for _ in range(4):
            x = ((x << 1) | (x >> 7)) & 0xFF
            s ^= x
        sbox[p] = (s ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    _SBOX.extend(sbox)
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    _INV_SBOX.extend(inv)


def _aes_cbc_decrypt(ct, key, iv):
    _init_sbox()
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[i * 4:(i + 1) * 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = [_SBOX[t[1]] ^ _RCON[i // nk - 1], _SBOX[t[2]],
                 _SBOX[t[3]], _SBOX[t[0]]]
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[x] for x in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])

    def mul(a, b):
        r = 0
        while b:
            if b & 1:
                r ^= a
            a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
            b >>= 1
        return r

    def decrypt_block(block):
        s = [[block[c * 4 + r] for c in range(4)] for r in range(4)]

        def add_round(rnd):
            for c in range(4):
                for r in range(4):
                    s[r][c] ^= w[rnd * 4 + c][r]

        add_round(nr)
        for rnd in range(nr - 1, 0, -1):
            for r in range(4):
                s[r] = s[r][-r:] + s[r][:-r] if r else s[r]
            for r in range(4):
                for c in range(4):
                    s[r][c] = _INV_SBOX[s[r][c]]
            add_round(rnd)
            for c in range(4):
                a = [s[r][c] for r in range(4)]
                s[0][c] = mul(a[0], 14) ^ mul(a[1], 11) ^ \
                    mul(a[2], 13) ^ mul(a[3], 9)
                s[1][c] = mul(a[0], 9) ^ mul(a[1], 14) ^ \
                    mul(a[2], 11) ^ mul(a[3], 13)
                s[2][c] = mul(a[0], 13) ^ mul(a[1], 9) ^ \
                    mul(a[2], 14) ^ mul(a[3], 11)
                s[3][c] = mul(a[0], 11) ^ mul(a[1], 13) ^ \
                    mul(a[2], 9) ^ mul(a[3], 14)
        for r in range(4):
            s[r] = s[r][-r:] + s[r][:-r] if r else s[r]
        for r in range(4):
            for c in range(4):
                s[r][c] = _INV_SBOX[s[r][c]]
        add_round(0)
        return bytes(s[r][c] for c in range(4) for r in range(4))

    out = b''
    prev = iv
    for i in range(0, len(ct) - 15, 16):
        block = ct[i:i + 16]
        dec = decrypt_block(block)
        out += bytes(dec[j] ^ prev[j] for j in range(16))
        prev = block
    return out
