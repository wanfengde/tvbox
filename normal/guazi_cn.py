import json
import math
import time
import requests
from base.spider import Spider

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
        q ^= (q << 1) & 0xFF
        q ^= (q << 2) & 0xFF
        q ^= (q << 4) & 0xFF
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q
        s = q
        for _ in range(4):
            s = ((s << 1) | (s >> 7)) & 0xFF
            x ^= s
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    _SBOX.extend(sbox)
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    _INV_SBOX.extend(inv)


def _expand_key(key):
    _init_sbox()
    w = list(key)
    for i in range(4, 44):
        temp = w[(i - 1) * 4:i * 4]
        if i % 4 == 0:
            temp = temp[1:] + temp[:1]
            temp = [_SBOX[b] for b in temp]
            temp[0] ^= _RCON[i // 4 - 1]
        for j in range(4):
            w.append(w[(i - 4) * 4 + j] ^ temp[j])
    return w


def _xtime(a):
    return ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF


def _gf(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


def _mix_single(a, b, c, d):
    return (_xtime(a) ^ _xtime(b) ^ b ^ c ^ d,
            a ^ _xtime(b) ^ _xtime(c) ^ c ^ d,
            a ^ b ^ _xtime(c) ^ _xtime(d) ^ d,
            _xtime(a) ^ a ^ b ^ c ^ _xtime(d))


def _aes_block(block, w, decrypt=False):
    s = list(block)
    if decrypt:
        for i in range(16):
            s[i] ^= w[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [_INV_SBOX[b] for b in s]
            for i in range(16):
                s[i] ^= w[rnd * 16 + i]
            out = [0] * 16
            for c in range(4):
                a, b, cc, d = s[c * 4:c * 4 + 4]
                out[c * 4] = _gf(a, 14) ^ _gf(b, 11) ^ _gf(cc, 13) ^ _gf(d, 9)
                out[c * 4 + 1] = _gf(a, 9) ^ _gf(b, 14) ^ _gf(cc, 11) ^ _gf(d, 13)
                out[c * 4 + 2] = _gf(a, 13) ^ _gf(b, 9) ^ _gf(cc, 14) ^ _gf(d, 11)
                out[c * 4 + 3] = _gf(a, 11) ^ _gf(b, 13) ^ _gf(cc, 9) ^ _gf(d, 14)
            s = out
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [_INV_SBOX[b] for b in s]
        for i in range(16):
            s[i] ^= w[i]
        return bytes(s)
    for rnd in range(11):
        for i in range(16):
            s[i] ^= w[rnd * 16 + i]
        if rnd == 10:
            break
        s = [_SBOX[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        if rnd < 9:
            out = [0] * 16
            for c in range(4):
                out[c * 4:c * 4 + 4] = _mix_single(*s[c * 4:c * 4 + 4])
            s = out
    return bytes(s)


def _aes_cbc(data, key, iv, decrypt=False):
    try:
        from Crypto.Cipher import AES
        cipher = AES.new(key, AES.MODE_CBC, iv)
        return cipher.decrypt(data) if decrypt else cipher.encrypt(data)
    except Exception:
        pass
    w = _expand_key(key)
    out = b""
    prev = iv
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        if decrypt:
            dec = _aes_block(block, w, True)
            out += bytes(a ^ b for a, b in zip(dec, prev))
            prev = block
        else:
            x = bytes(a ^ b for a, b in zip(block, prev))
            prev = _aes_block(x, w, False)
            out += prev
    return out


class Spider(Spider):
    _CACHE = {}

    def getName(self):
        return "瓜子影视"

    def init(self, extend=""):
        self.name = "瓜子影视"
        self.host = "https://gz360.tv"
        # 国内API(api.txxhuc.com,官网JS生产环境域名)在前,海外API垫底;锁定胜出
        self.apis = ['https://api.txxhuc.com/Pc', 'https://haiwaiapi.1fc8ab0.com/Pc', 'https://hyperf.718fd9f.com/Pc']
        self.api = self.apis[0]
        self._good_api = ''
        self.key = b"181cc88340ae5b2b"
        self.iv = b"4423d1e2773476ce"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Referer": "https://gz360.tv/",
            "Origin": "https://gz360.tv",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.classes = [
            {"type_id": "1_3", "type_name": "电影"},
            {"type_id": "2_4", "type_name": "国产剧"},
            {"type_id": "2_23656", "type_name": "海外剧"},
            {"type_id": "3_6", "type_name": "综艺"},
            {"type_id": "4_5", "type_name": "动漫"},
            {"type_id": "64_16", "type_name": "短剧"},
        ]

    def _enc(self, obj):
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        pad = 16 - len(data) % 16
        return _aes_cbc(data + bytes([pad]) * pad, self.key, self.iv).hex()

    def _dec(self, hexstr):
        raw = _aes_cbc(bytes.fromhex(hexstr), self.key, self.iv, True)
        return json.loads(raw[:-raw[-1]].decode())

    def _call(self, path, obj=None):
        cache_key = path + json.dumps(obj or {}, sort_keys=True, ensure_ascii=False)
        cached = type(self)._CACHE.get(cache_key)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        apis = list(getattr(self, 'apis', None) or [self.api])
        good_api = getattr(type(self), '_GOOD_API', '') or getattr(self, '_good_api', '')
        if good_api in apis:
            apis.remove(good_api); apis.insert(0, good_api)
        deadline = time.time() + 12
        for api in apis:
            if time.time() > deadline:
                break
            try:
                r = self.session.post(api + path, json={"params": self._enc(obj or {})},
                                      headers=self.headers, timeout=(2, 4),
                                      proxies=self.session.proxies or None)
                j = r.json()
                if isinstance(j.get("data"), str) and j["data"]:
                    j["data"] = self._dec(j["data"])
                if j.get("code") == 200:
                    result = j.get("data") or {}
                    self._good_api = api; type(self)._GOOD_API = api; self.api = api
                    type(self)._CACHE[cache_key] = (time.time(), result)
                    return result
            except Exception:
                continue
        return {}

    def _item(self, v):
        return {
            "vod_id": str(v.get("vod_id") or ""),
            "vod_name": v.get("vod_name") or v.get("c_name") or "",
            "vod_pic": v.get("vod_pic") or v.get("c_pic") or "",
            "vod_remarks": v.get("new_continue") or v.get("vod_continu") or v.get("vod_title") or "",
            "vod_year": str(v.get("vod_year") or "")[:4],
            "vod_area": v.get("vod_area") or "",
            "vod_actor": v.get("vod_actor") or "",
        }

    def _filters(self):
        area = [{"n": n, "v": v} for n, v in [("地区", "0"), ("大陆", "大陆"), ("香港", "香港"), ("台湾", "台湾"), ("欧美", "俄罗斯,加拿大,德国,意大利,法国,欧美,美国,英国,西班牙"), ("日本", "日本"), ("韩国", "韩国"), ("泰国", "泰国"), ("其他", "其他,印度,新加坡,马来西亚")]]
        year = [{"n": n, "v": v} for n, v in [("年份", "0")] + [(str(y), str(y)) for y in range(2026, 2015, -1)] + [("10-15年", "2015,2014,2013,2012,2011,2010"), ("00年代", "2000,2001,2002,2003,2004,2005,2006,2007,2008,2009"), ("90年代", "1990,1991,1992,1993,1994,1995,1996,1997,1998,1999"), ("80年代", "1980,1981,1982,1983,1984,1985,1986,1987,1988,1989")]]
        sort = [{"n": "综合", "v": "d_id"}, {"n": "最新", "v": "d_addtime"}, {"n": "高分", "v": "d_score"}]
        groups = [{"key": "area", "name": "地区", "value": area},
                  {"key": "year", "name": "年份", "value": year},
                  {"key": "sort", "name": "排序", "value": sort}]
        return {cls["type_id"]: groups for cls in self.classes}

    def homeContent(self, filter):
        return {"class": self.classes, "list": [], "filters": self._filters() if filter else {}}

    def homeVideoContent(self):
        data = self._call("/Search/GetConditionList",
                          {"tid": 0, "area": 0, "year": 0, "sort": "d_addtime",
                           "keywords": "", "page": 1, "pageSize": 24})
        return {"list": [self._item(v) for v in data.get("list") or []]}

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg) if str(pg).isdigit() else 1
        if isinstance(extend, str):
            try:
                extend = json.loads(extend) if extend else {}
            except Exception:
                extend = {}
        extend = extend or {}
        parts = str(tid).split("_")
        area = extend.get("area", 0)
        if area in (None, "", "0", 0):
            if str(tid) == "2_4":
                area = "大陆,香港,台湾"
            elif str(tid) == "2_23656":
                area = "欧美,日本,韩国,泰国,其他,印度,新加坡,马来西亚,俄罗斯,加拿大,德国,意大利,法国,美国,英国,西班牙"
        payload = {"area": area, "year": extend.get("year", 0),
                   "sort": extend.get("sort", "d_id"), "page": pg, "pageSize": 24, "keywords": ""}
        if parts and parts[0] not in ("", "0"):
            payload["tid"] = int(parts[0]) if parts[0].isdigit() else parts[0]
        if len(parts) > 1 and parts[1].isdigit():
            payload["pid"] = int(parts[1])
        if extend.get("class") not in (None, "", "0", 0):
            payload["class"] = extend["class"]
        data = self._call("/Search/GetConditionList", payload)
        total = int(data.get("total") or 0)
        items = [self._item(v) for v in data.get("list") or []]
        return {"page": pg, "pagecount": max(1, math.ceil(total / 24)) if total else 1,
                "limit": 24, "total": total, "list": items}

    def detailContent(self, ids):
        vod_id = str(ids[0] if isinstance(ids, list) else ids)
        data = self._call("/Resource/GetVodInfo", {"vod_id": vod_id})
        info = data.get("vodInfo") or {}
        play = self._call("/Resource/GetOnePlayList", {"vod_id": vod_id, "pageSize": 0, "page": 1})
        eps = []
        for u in play.get("urls") or []:
            url = u.get("url") or ""
            if url.startswith("http"):
                name = str(u.get("name") or len(eps) + 1).replace("#", " ").replace("$", " ")
                eps.append(name + "$" + url)
        if not eps and info.get("play_url"):
            eps.append(str(info.get("default_play_name") or "播放") + "$" + info["play_url"])
        vod = {
            "vod_id": vod_id,
            "vod_name": info.get("vod_name") or "",
            "vod_pic": info.get("pic") or "",
            "vod_remarks": info.get("vod_continu") or "",
            "vod_year": str(info.get("vod_year") or "")[:4],
            "vod_area": info.get("vod_area") or "",
            "vod_actor": info.get("vod_actor") or "",
            "vod_director": info.get("vod_director") or "",
            "vod_content": (info.get("vod_use_content") or "").strip(),
            "vod_play_from": "瓜子影视",
            "vod_play_url": "#".join(eps),
        }
        return {"list": [vod] if vod["vod_name"] or eps else []}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg) if str(pg).isdigit() else 1
        data = self._call("/Search/GetConditionList",
                          {"tid": 0, "area": 0, "year": 0, "sort": "d_id",
                           "keywords": key, "page": pg, "pageSize": 20})
        total = int(data.get("total") or 0)
        return {"page": pg, "pagecount": max(1, math.ceil(total / 20)) if total else 1,
                "limit": 20, "total": total,
                "list": [self._item(v) for v in data.get("list") or []]}

    def _probe_media(self, url):
        if not str(url).startswith("http"):
            return False
        try:
            r = self.session.get(url, headers={**self.headers, "Range": "bytes=0-4095"},
                                 timeout=(2, 5), stream=True, proxies=self.session.proxies or None)
            data = next(r.iter_content(4096), b"")
            if not r.ok:
                return False
            if ".m3u8" in url.split("?")[0]:
                return b"#EXTM3U" in data
            ctype = r.headers.get("Content-Type", "").lower()
            return "video/" in ctype or data[4:12].find(b"ftyp") >= 0
        except Exception:
            return False

    def playerContent(self, flag, id, vipFlags):
        ok = self._probe_media(id)
        return {"parse": 0 if ok else 1, "url": id, "header": json.dumps(self.headers)}

# -*- coding: utf-8 -*-
# 羊壳运行时兼容垫片：规范六接口签名/返回/入参容忍，内容逻辑不动
try:
    _YK_ORIG = {}
    for _n in ('init','homeContent','homeVideoContent','categoryContent','detailContent','searchContent','playerContent'):
        if hasattr(Spider, _n):
            _YK_ORIG[_n] = getattr(Spider, _n)
    def _yk_pg(pg):
        try: return max(1, int(pg))
        except Exception: return 1
    def _yk_items(v):
        out=[]
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict):
                    it=dict(it)
                    for k in ('vod_id','vod_name','vod_pic','vod_remarks'):
                        if k in it and it[k] is not None: it[k]=str(it[k])
                    out.append(it)
        return out
    def _yk_call(fn, *argsets):
        last=None
        for a in argsets:
            try: return fn(*a)
            except TypeError as e: last=e; continue
        if last: raise last
    def _yk_init(self, extend=''):
        if isinstance(extend, dict):
            try: extend=json.dumps(extend, ensure_ascii=False)
            except Exception: extend=''
        if extend is None: extend=''
        fn=_YK_ORIG.get('init')
        if fn:
            try: return _yk_call(lambda *a: fn(self,*a), (extend,), ())
            except Exception: pass
    def _yk_home_video(self):
        fn=_YK_ORIG.get('homeVideoContent')
        if fn:
            try:
                r=_yk_call(lambda *a: fn(self,*a), (), (False,))
                if isinstance(r, dict) and r.get('list'): return {'list':_yk_items(r['list'])}
            except Exception: pass
        # 兜底：首分类
        try:
            h=_yk_home(self, False); cls=h.get('class') or []
            if h.get('list'): return {'list':h['list']}
            if cls:
                c=_yk_category(self, cls[0]['type_id'], 1, False, {})
                return {'list':c.get('list') or []}
        except Exception: pass
        return {'list': []}
    def _yk_home(self, filter=False):
        fn=_YK_ORIG.get('homeContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (filter,), (False,), ())
            except Exception: r=None
        if not isinstance(r, dict): r={}
        cls=[]
        for c in (r.get('class') or []):
            if isinstance(c, dict) and c.get('type_name') is not None:
                cls.append({'type_id':str(c.get('type_id', c.get('type_name'))), 'type_name':str(c['type_name'])})
            elif isinstance(c, (str,int)):
                cls.append({'type_id':str(c), 'type_name':str(c)})
        filters=r.get('filters') if isinstance(r.get('filters'), dict) else {}
        items=_yk_items(r.get('list'))
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_search(self, key, quick=False, pg=1):
        pg=_yk_pg(pg); fn=_YK_ORIG.get('searchContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(key,quick,pg),(key,quick,str(pg)),(key,quick))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=_yk_items(r.get('list'))
        return {'page':pg,'pagecount':int(r.get('pagecount') or pg),'limit':int(r.get('limit') or len(items) or 20),'total':int(r.get('total') or len(items)),'list':items}
    def _yk_detail(self, ids):
        if not isinstance(ids, (list,tuple)): ids=[ids]
        ids=[str(i) for i in ids]
        fn=_YK_ORIG.get('detailContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(ids,),(ids[0] if ids else '',))
            except Exception: r=None
        if not isinstance(r, dict): r={}
        items=[]
        for it in (r.get('list') or []):
            if isinstance(it, dict):
                it=dict(it)
                it.setdefault('vod_play_from','播放'); it.setdefault('vod_play_url','')
                items.append(it)
        return {'list':items}
    def _yk_player(self, flag, id, vipFlags=None):
        fn=_YK_ORIG.get('playerContent'); r=None
        if fn:
            try: r=_yk_call(lambda *a: fn(self,*a),(flag,id,vipFlags or []),(flag,id))
            except Exception: r=None
        if not isinstance(r, dict): r={'parse':1,'playUrl':'','url':str(id)}
        r.setdefault('parse',1); r.setdefault('playUrl',''); r.setdefault('url',str(id))
        return r
    Spider.init=_yk_init; Spider.homeContent=_yk_home; Spider.homeVideoContent=_yk_home_video
    Spider.categoryContent=_yk_category; Spider.searchContent=_yk_search
    Spider.detailContent=_yk_detail; Spider.playerContent=_yk_player
except Exception:
    pass
