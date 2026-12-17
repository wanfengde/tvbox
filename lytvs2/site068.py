# 网络直播 FongMi 爬虫 v1.1.0（Rocky，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import gzip
import hashlib
import json
import math
import re
import time
import urllib.parse
import uuid
import zlib
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

SITE_NAME = "网络直播"
BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
LINE_NAME = "蝴蝶专线"
DEFAULT_HOST = "https://www.huya.com"
UA_B = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0"
UA_NAV = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
UA_D = "Dart/3.4 (dart:io)"
PIC_RATIO = 1.78
PAGE_SIZE = 20
TIMEOUT_MS = 8000
VIDEO_EXTS = (
    ".m3u8",
    ".mp4",
    ".flv",
    ".mkv",
    ".avi",
    ".ts",
    ".mpd",
    ".mov",
    ".webm"
)
PAGE_SIZES = {
    "huya": 120,
    "wangyi": 20,
    "douyu": 40,
    "bili": 20
}

PLAY_HEADERS_WANGYI = {
    "User-Agent": "ExoPlayer",
    "Connection": "Keep-Alive",
    "Icy-MetaData": "1"
}
PLAY_HEADERS_HUYA = {
    "User-Agent": "ExoPlayer",
    "Connection": "Keep-Alive",
    "Icy-MetaData": "1"
}
PLAY_HEADERS_BILI = {
    "Accept": "*/*",
    "Icy-MetaData": "1",
    "Referer": "https://live.bilibili.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}
PLAY_HEADERS_DOUYU = {
    "User-Agent": "libmpv",
    "Icy-MetaData": "1"
}

MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52
]

HUYA_SUB_FALLBACK = [
    ("1", "英雄联盟"),
    ("862", "CS2"),
    ("5937", "无畏契约"),
    ("2336", "王者荣耀"),
    ("9449", "三角洲行动"),
    ("3203", "和平精英"),
    ("2793", "天天吃鸡"),
    ("100032", "主机游戏"),
    ("2165", "户外"),
    ("1663", "星秀")
]
DOUYU_SUB_FALLBACK = [
    ("181", "王者荣耀"),
    ("1", "英雄联盟"),
    ("1920", "LOL手游"),
    ("1092", "DNF手游")
]
BILI_CATE_FALLBACK = [
    ("2", "网游"),
    ("3", "手游"),
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    ("6", "单机"),
    ("1", "娱乐"),
    ("5", "电台"),
    ("9", "虚拟主播"),
    ("10", "生活"),
    ("11", "知识"),
    ("13", "赛事")
]
BILI_SUB_FALLBACK = [
    ("2:86", "英雄联盟"),
    ("2:329", "无畏契约"),
    ("3:35", "王者荣耀"),
    ("6:236", "主机游戏"),
    ("1:530", "萌宅领域"),
    ("9:744", "虚拟Singer"),
    ("13:561", "游戏赛事")
]
HUYA_DEFAULT_RATES = [
    (4000, "蓝光4M"),
    (3000, "蓝光"),
    (2000, "超清"),
    (1200, "高清"),
    (500, "流畅")
]

CLASSES = [
    ("huya", "虎牙"),
    ("douyu", "斗鱼"),
    ("wangyi", "网易"),
    ("bili", "B站")
]

SCRIPT_RE = re.compile(r"<script[^>]*>([\s\S]*?)</script>", re.I)
WBI_STRIP_RE = re.compile(r"[!\'\(\)\*]")
DID_RE = re.compile(r"dy_did=([a-f0-9]{32})")
LIVE_DID_RE = re.compile(r"did=([a-f0-9]{32})")


def _js_str(v, dft=""):
    if v is None:
        return dft
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)


def _num(v):
    if v is None:
        return 0
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        r = v
    else:
        try:
            s = str(v).strip()
            if not s:
                return 0
            r = float(s)
        except Exception:
            return 0
    if isinstance(r, float) and math.isnan(r):
        return 0
    return r


def _parse_int(v):
    m = re.match(r"^\s*([+-]?\d+)", _js_str(v))
    if not m:
        return None
    return int(m.group(1))


def _js_num(v):
    f = float(v)
    if f == int(f):
        return str(int(f))
    return repr(f)


def fmt_wan(n):
    v = _num(n)
    if v >= 10000:
        w = math.floor(v / 1000 + 0.5) / 10
        return _js_num(w) + "万"
    return _js_num(v)


def _md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def format_remarks(meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (BRAND_NAME, clean_meta)
    return BRAND_NAME


def clean_ep_name(name):
    return str(name or "").replace("$", "_").replace("#", "_")


def _opt_rows(pairs, with_all=False):
    rows = []
    if with_all:
        rows.append({"n": "全部", "v": ""})
    for v, n in pairs:
        rows.append({"n": n, "v": v})
    return rows


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = DEFAULT_HOST
        self._wbi_keys = None

    def init(self, extend=""):
        host = ""
        if isinstance(extend, dict):
            host = _js_str(extend.get("host")).strip()
        elif isinstance(extend, str):
            text = extend.strip()
            if text.startswith("{"):
                try:
                    parsed = json.loads(text)
                    if isinstance(parsed, dict):
                        host = _js_str(parsed.get("host")).strip()
                except Exception:
                    host = ""
            elif text:
                host = text
        if host and host.startswith("http"):
            self.host = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self._wbi_keys = None
        return None

    def _req(self, url, headers, options_extra=None):
        headers = dict(headers or {})
        if "Accept-Encoding" not in headers:
            headers["Accept-Encoding"] = "gzip, deflate"
        if "Connection" not in headers:
            headers["Connection"] = "keep-alive"
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        if options_extra:
            options.update(options_extra)
        last_err = ""
        attempts = 2
        if options.get("method") == "POST":
            attempts = 1
        for attempt in range(attempts):
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0 and attempts > 1:
                    continue
                return {"code": -1, "text": "", "err": last_err, "headers": {}}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0 and attempts > 1:
                    continue
                return {"code": -1, "text": "", "err": last_err, "headers": {}}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
                if not enc:
                    enc = headers_out.get("content-encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("utf-8", errors="ignore")
            if not 200 <= code < 300:
                if code in (451, 403, 429) and attempt == 0 and attempts > 1:
                    continue
                return {"code": code, "text": text, "err": "HTTP %s" % code, "headers": headers_out}
            return {"code": code, "text": text, "err": "", "headers": headers_out}
        return {"code": -1, "text": "", "err": last_err, "headers": {}}

    def _http_json(self, url, headers):
        res = self._req(url, headers)
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("请求失败：%s" % (res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("HTTP " + str(code) + " for " + url)
        try:
            data = json.loads(res.get("text", ""))
        except Exception:
            raise RuntimeError("Invalid JSON response for " + url)
        if not isinstance(data, (dict, list)):
            raise RuntimeError("Invalid JSON response for " + url)
        return data

    def _http_text(self, url, headers):
        res = self._req(url, headers)
        code = res.get("code", 0)
        if code == -1:
            raise RuntimeError("请求失败：%s" % (res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("HTTP " + str(code) + " for " + url)
        return res.get("text", "")

    def _post_form_json(self, url, form, headers):
        res = self._req(url, headers, {
            "method": "POST",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "postType": "form",
            "data": form
        })
        if res.get("code") != 200:
            return None
        try:
            return json.loads(res.get("text", ""))
        except Exception:
            return None

    def _card(self, platform, room_id, title, status, poster):
        return {
            "vod_id": platform + "_" + room_id,
            "vod_name": title,
            "vod_pic": poster or "",
            "vod_remarks": format_remarks(status),
            "style": {"type": "rect", "ratio": PIC_RATIO}
        }

    def _page_form(self, items, page, limit):
        if items:
            return {
                "list": items,
                "page": page,
                "pagecount": page + 1,
                "limit": limit,
                "total": 0
            }
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": limit,
            "total": 0
        }

    def _to_page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _wangyi_items(self, page):
        start = (page - 1) * 20
        url = "https://cc.163.com/api/category/live/?format=json&start=" + str(start) + "&size=20"
        data = self._http_json(url, {"User-Agent": UA_B})
        lives = data.get("lives") if isinstance(data, dict) else None
        if not isinstance(lives, list):
            lives = []
        items = []
        for it in lives:
            if not isinstance(it, dict) or not it.get("cuteid"):
                continue
            title = _js_str(it.get("title")).strip() or _js_str(it.get("nickname")).strip()
            if not title:
                continue
            items.append(self._card(
                "wangyi",
                _js_str(it.get("cuteid")),
                title,
                fmt_wan(it.get("visitor")),
                _js_str(it.get("cover"))
            ))
        return items

    def _huya_items(self, page, gid):
        url = self.host + "/cache.php?m=LiveList&do=getLiveListByPage&tagAll=0"
        if gid:
            url += "&gameId=" + quote(gid, safe="")
        url += "&page=" + str(page)
        data = self._http_json(url, {"User-Agent": UA_D})
        datas = []
        if isinstance(data, dict) and isinstance(data.get("data"), dict):
            raw = data["data"].get("datas")
            if isinstance(raw, list):
                datas = raw
        items = []
        for it in datas:
            if not isinstance(it, dict) or not it.get("profileRoom"):
                continue
            title = _js_str(it.get("introduction")).strip() or _js_str(it.get("roomName")).strip() or _js_str(it.get("nick")).strip()
            if not title:
                continue
            items.append(self._card(
                "huya",
                _js_str(it.get("profileRoom")),
                title,
                fmt_wan(it.get("totalCount")),
                _js_str(it.get("screenshot"))
            ))
        return items

    def _douyu_items(self, page, cate2):
        if cate2:
            url = "https://www.douyu.com/gapi/rkc/directory/mixList/2_" + quote(cate2, safe="") + "/" + str(page)
        else:
            url = "https://www.douyu.com/japi/weblist/apinc/allpage/6/" + str(page)
        data = self._http_json(url, {"User-Agent": UA_D})
        rl = []
        if isinstance(data, dict) and isinstance(data.get("data"), dict):
            raw = data["data"].get("rl")
            if isinstance(raw, list):
                rl = raw
        items = []
        for it in rl:
            if not isinstance(it, dict) or not it.get("rid"):
                continue
            title = _js_str(it.get("rn")).strip()
            if not title:
                continue
            items.append(self._card(
                "douyu",
                _js_str(it.get("rid")),
                title,
                fmt_wan(it.get("ol")),
                _js_str(it.get("rs16"))
            ))
        return items

    def _bili_wbi_keys(self):
        if self._wbi_keys:
            return self._wbi_keys
        try:
            data = self._http_json(
                "https://api.bilibili.com/x/web-interface/nav",
                {"User-Agent": UA_NAV, "Referer": "https://www.bilibili.com/"}
            )
            wbi = None
            if isinstance(data, dict) and isinstance(data.get("data"), dict):
                wbi = data["data"].get("wbi_img")
            if isinstance(wbi, dict) and wbi.get("img_url") and wbi.get("sub_url"):
                img_key = _js_str(wbi.get("img_url")).split("/")[-1].split(".")[0]
                sub_key = _js_str(wbi.get("sub_url")).split("/")[-1].split(".")[0]
                if img_key and sub_key:
                    self._wbi_keys = [img_key, sub_key]
                    return self._wbi_keys
        except Exception:
            pass
        return None

    def _bili_mixin(self, orig):
        out = ""
        for idx in MIXIN_KEY_ENC_TAB:
            if idx < len(orig):
                out += orig[idx]
        return out[:32]

    def _bili_query(self, params, keys):
        p = dict(params)
        if not keys:
            parts = []
            for k in sorted(p.keys()):
                parts.append(k + "=" + quote(_js_str(p[k]), safe=""))
            return "&".join(parts)
        p["wts"] = str(int(time.time()))
        mixin = self._bili_mixin(keys[0] + keys[1])
        parts = []
        for k in sorted(p.keys()):
            v = WBI_STRIP_RE.sub("", _js_str(p[k]))
            parts.append(k + "=" + quote(v, safe=""))
        query = "&".join(parts)
        return query + "&w_rid=" + _md5(query + mixin)

    def _bili_get_json(self, base_url, params, headers):
        keys = self._bili_wbi_keys()
        data = self._http_json(base_url + "?" + self._bili_query(params, keys), headers)
        if isinstance(data, dict) and data.get("code") == -352 and keys:
            data = self._http_json(base_url + "?" + self._bili_query(params, None), headers)
        return data

    def _bili_items(self, page, parent_id, area_id):
        data = self._bili_get_json(
            "https://api.live.bilibili.com/room/v1/Area/getRoomList",
            {
                "parent_area_id": parent_id,
                "area_id": area_id,
                "page": str(page),
                "sort_type": "online"
            },
            {"User-Agent": UA_B}
        )
        if not isinstance(data, dict) or data.get("code") != 0:
            raise RuntimeError("Bilibili room list failed")
        lst = data.get("data")
        if not isinstance(lst, list):
            lst = []
        items = []
        for it in lst:
            if not isinstance(it, dict) or not it.get("roomid"):
                continue
            title = _js_str(it.get("title")).strip()
            if not title:
                continue
            online = _num(it.get("online"))
            status = (fmt_wan(online) if online >= 10000 else _js_num(online)) + "人"
            cover = _js_str(it.get("system_cover")) or _js_str(it.get("cover"))
            if cover.startswith("//"):
                cover = "https:" + cover
            items.append(self._card(
                "bili",
                _js_str(it.get("roomid")),
                title,
                status,
                cover
            ))
        return items

    def homeContent(self, filter):
        result = {"class": [{"type_id": tid, "type_name": name} for tid, name in CLASSES]}
        if filter:
            result["filters"] = {
                "huya": [{
                    "key": "sub",
                    "name": "游戏",
                    "init": "",
                    "value": _opt_rows(HUYA_SUB_FALLBACK, with_all=True)
                }],
                "douyu": [{
                    "key": "sub",
                    "name": "分类",
                    "init": "",
                    "value": _opt_rows(DOUYU_SUB_FALLBACK, with_all=True)
                }],
                "bili": [
                    {
                        "key": "cate",
                        "name": "分区",
                        "init": "2",
                        "value": _opt_rows(BILI_CATE_FALLBACK)
                    },
                    {
                        "key": "sub",
                        "name": "子分区",
                        "init": "",
                        "value": _opt_rows(BILI_SUB_FALLBACK)
                    }
                ]
            }
        return result

    def homeVideoContent(self):
        items = []
        try:
            items = self._huya_items(1, "")
        except Exception:
            items = []
        if not items:
            try:
                items = self._wangyi_items(1)
            except Exception:
                items = []
        if not items:
            try:
                items = self._douyu_items(1, "")
            except Exception:
                items = []
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_page(pg)
        extend = extend if isinstance(extend, dict) else {}
        limit = PAGE_SIZES.get(tid, PAGE_SIZE)
        items = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        try:
            if tid == "wangyi":
                items = self._wangyi_items(page)
            elif tid == "huya":
                items = self._huya_items(page, _js_str(extend.get("sub")))
            elif tid == "douyu":
                items = self._douyu_items(page, _js_str(extend.get("sub")))
            elif tid == "bili":
                parent_id = "2"
                area_id = "0"
                sub = _js_str(extend.get("sub"))
                if sub and sub.find(":") > 0:
                    parts = sub.split(":")
                    parent_id = parts[0]
                    area_id = parts[1]
                elif extend.get("cate"):
                    parent_id = _js_str(extend.get("cate"))
                items = self._bili_items(page, parent_id, area_id)
        except Exception:
            items = []
        return self._page_form(items, page, limit)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_page(pg)
        return {
            "list": [],
            "page": page,
            "pagecount": 1,
            "limit": PAGE_SIZE,
            "total": 0
        }

    def liveContent(self, url=""):
        return ""

    def _brand_block(self):
        return [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7
        ]

    def _summary(self, title, cat_label, room_id, real_intro, source_name):
        lines = self._brand_block()
        intro = _js_str(real_intro).strip()
        if intro:
            lines.append(intro.replace("导演", ""))
        else:
            lines.append("标题：" + str(title or "").replace("导演", ""))
            lines.append("分类：" + str(cat_label or "").replace("导演", ""))
            lines.append("片源：" + source_name)
            lines.append("编号：" + room_id)
        return "\n".join(lines)

    def _assemble_detail(self, platform, room_id, title, status_text, poster, cat_label, real_intro, actor_name, sources):
        play_from = []
        play_url = []
        for line_name, episodes in sources:
            play_from.append(line_name)
            parts = []
            for ep_name, ref in episodes:
                parts.append(clean_ep_name(ep_name) + "$" + json.dumps(ref, ensure_ascii=False))
            play_url.append("#".join(parts))
        if actor_name:
            actor = actor_name + "、" + BRAND_ACTOR
        else:
            actor = BRAND_ACTOR
        vod = {
            "vod_id": platform + "_" + room_id,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks(status_text),
            "vod_actor": actor,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": self._summary(
                title,
                cat_label,
                room_id,
                real_intro,
                play_from[0] if play_from else LINE_NAME
            ),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url)
        }
        return {"list": [vod]}

    def _not_found(self):
        return {"list": [], "msg": "未找到该直播间"}

    def _detail(self, video_id):
        vid = _js_str(video_id)
        us = vid.find("_")
        if us <= 0:
            return self._not_found()
        platform = vid[:us]
        room_id = vid[us + 1:]
        if not room_id:
            return self._not_found()
        if platform == "wangyi":
            return self._wangyi_detail(room_id)
        if platform == "bili":
            return self._bili_detail(room_id)
        if platform == "huya":
            return self._huya_detail(room_id)
        if platform == "douyu":
            return self._douyu_detail(room_id)
        return self._not_found()

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        for response in responses:
            if not response.get("list"):
                return {"list": [], "msg": response.get("msg") or "未找到该直播间"}
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        return {"list": merged}

    def _wangyi_room_info(self, room_id):
        url = "https://cc.163.com/" + quote(room_id, safe="") + "?open=blizzardtv&from=8382&platform=ds"
        html = self._http_text(url, {"User-Agent": UA_B})
        blocks = SCRIPT_RE.findall(html)
        data = None
        for block in reversed(blocks):
            t = block.strip()
            if "roomInfoInitData" in t and t.startswith("{"):
                try:
                    data = json.loads(t)
                except Exception:
                    data = None
                if data:
                    break
        ri = None
        if isinstance(data, dict):
            props = data.get("props")
            if isinstance(props, dict):
                page_props = props.get("pageProps")
                if isinstance(page_props, dict):
                    ri = page_props.get("roomInfoInitData")
        return ri

    def _wangyi_detail(self, room_id):
        ri = self._wangyi_room_info(room_id)
        if not isinstance(ri, dict):
            return self._not_found()
        live = ri.get("live")
        if not isinstance(live, dict):
            live = {}
        title = _js_str(live.get("title")).strip() or _js_str(ri.get("keywords_suffix")).strip() or "网易CC直播"
        episodes = []
        if live.get("m3u8"):
            episodes.append(("直播", {"platform": "wangyi", "roomId": room_id, "kind": "m3u8"}))
        if live.get("sharefile"):
            episodes.append(("原画", {"platform": "wangyi", "roomId": room_id, "kind": "share"}))
        if not episodes:
            return {"list": [], "msg": "该直播间暂无直播信号"}
        poster = _js_str(live.get("cover")) or _js_str(live.get("poster"))
        cat_label = "网易 · " + _js_str(live.get("gamename"))
        return self._assemble_detail(
            "wangyi",
            room_id,
            title,
            "直播中",
            poster,
            cat_label,
            ri.get("description_suffix"),
            _js_str(live.get("nickname")),
            [(LINE_NAME, episodes)]
        )

    def _bili_detail(self, room_id):
        info_url = "https://api.live.bilibili.com/room/v1/Room/get_info?room_id=" + quote(room_id, safe="")
        info = self._http_json(info_url, {"User-Agent": UA_B})
        if not isinstance(info, dict) or info.get("code") != 0 or not isinstance(info.get("data"), dict):
            return self._not_found()
        d = info["data"]
        title = _js_str(d.get("title")).strip() or "B站直播"
        play_headers = {
            "User-Agent": UA_B,
            "Referer": "https://live.bilibili.com/",
            "Origin": "https://live.bilibili.com"
        }
        play_url = "https://api.live.bilibili.com/room/v1/Room/playUrl?cid=" + quote(room_id, safe="") + "&qn=10000&platform=web"
        play = self._http_json(play_url, play_headers)
        if not isinstance(play, dict) or play.get("code") != 0 or not isinstance(play.get("data"), dict):
            return {"list": [], "msg": "该直播间暂无直播信号"}
        pd = play["data"]
        desc_map = {}
        qd = pd.get("quality_description")
        if isinstance(qd, list):
            for entry in qd:
                if isinstance(entry, dict):
                    desc_map[_js_str(entry.get("qn"))] = _js_str(entry.get("desc"))
        accept = pd.get("accept_quality")
        if not (isinstance(accept, list) and accept):
            accept = ["10000", "400", "250", "150"]
        qns = []
        for entry in accept:
            qn = _parse_int(entry)
            if qn is not None:
                qns.append(qn)
        qns.sort(reverse=True)
        episodes = []
        for q in qns:
            name = desc_map.get(str(q)) or ("清晰度" + str(q))
            episodes.append((name, {"platform": "bili", "roomId": room_id, "qn": str(q)}))
        if not episodes:
            return {"list": [], "msg": "该直播间暂无直播信号"}
        cat_label = "B站"
        if d.get("parent_area_name"):
            cat_label += " · " + _js_str(d.get("parent_area_name"))
        if d.get("area_name"):
            cat_label += " · " + _js_str(d.get("area_name"))
        status_text = "直播中" if d.get("live_status") == 1 else "未开播"
        poster = _js_str(d.get("user_cover")) or _js_str(d.get("keyframe"))
        if poster.startswith("//"):
            poster = "https:" + poster
        return self._assemble_detail(
            "bili",
            room_id,
            title,
            status_text,
            poster,
            cat_label,
            "",
            _js_str(d.get("uname")),
            [(LINE_NAME, episodes)]
        )

    def _huya_profile(self, room_id):
        url = "https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=" + quote(room_id, safe="")
        data = self._http_json(url, {"User-Agent": UA_B})
        if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
            return None
        return data["data"]

    def _huya_rates(self, stream_info, room_data):
        raw = None
        if isinstance(stream_info.get("rateArray"), list) and stream_info.get("rateArray"):
            raw = stream_info["rateArray"]
        elif isinstance(room_data.get("vMultiStreamInfo"), list) and room_data.get("vMultiStreamInfo"):
            raw = room_data["vMultiStreamInfo"]
        if raw is None:
            return [{"bitRate": br, "name": nm} for br, nm in HUYA_DEFAULT_RATES]
        seen = {}
        out = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            bit_rate = int(_num(entry.get("iBitRate")))
            name = _js_str(entry.get("sDisplayName"))
            if bit_rate in seen:
                continue
            if bit_rate == 2000 and ("高清" in name or "720" in name):
                name = "超清"
            elif bit_rate == 1200 and ("标清" in name or "480" in name):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                name = "高清"
            elif bit_rate == 2000 and name == "原画":
                name = "超清"
            seen[bit_rate] = True
            out.append({"bitRate": bit_rate, "name": name or ("码率" + str(bit_rate))})
        out.sort(key=lambda x: x["bitRate"], reverse=True)
        return out

    def _huya_detail(self, room_id):
        rd = self._huya_profile(room_id)
        if rd is None:
            return self._not_found()
        profile_info = rd.get("profileInfo") if isinstance(rd.get("profileInfo"), dict) else {}
        stream_info = rd.get("stream") if isinstance(rd.get("stream"), dict) else {}
        live_data = rd.get("liveData") if isinstance(rd.get("liveData"), dict) else {}
        uid = profile_info.get("uid")
        if not uid:
            return self._not_found()
        base_list = stream_info.get("baseSteamInfoList")
        if not isinstance(base_list, list):
            base_list = []
        cdns = []
        for s in base_list:
            if not isinstance(s, dict) or not s.get("sFlvUrl"):
                continue
            cdns.append({
                "cdnType": _js_str(s.get("sCdnType")) or "AL",
                "flvUrl": _js_str(s.get("sFlvUrl")),
                "streamName": _js_str(s.get("sStreamName")),
                "priority": _num(s.get("iWebPriorityRate"))
            })
        if not cdns:
            return {"list": [], "msg": "该直播间暂无直播信号"}
        cdns.sort(key=lambda x: x["priority"], reverse=True)
        rates = self._huya_rates(stream_info, rd)
        sources = []
        for c in range(min(3, len(cdns))):
            eps = []
            for rate in rates:
                eps.append((rate["name"], {
                    "platform": "huya",
                    "roomId": room_id,
                    "cdnType": cdns[c]["cdnType"],
                    "bitRate": rate["bitRate"]
                }))
            line_name = LINE_NAME if c == 0 else ("线路" + str(c + 1) + "(" + cdns[c]["cdnType"] + ")")
            sources.append((line_name, eps))
        title = _js_str(live_data.get("introduction")).strip() or _js_str(live_data.get("roomName")).strip() or "虎牙直播"
        status_text = "直播中" if rd.get("liveStatus") == "ON" else "未开播"
        cat_label = "虎牙 · " + _js_str(live_data.get("gameFullName"))
        return self._assemble_detail(
            "huya",
            room_id,
            title,
            status_text,
            _js_str(live_data.get("screenshot")),
            cat_label,
            "",
            _js_str(live_data.get("nick")),
            sources
        )

    def _douyu_base_headers(self, room_id):
        return {"User-Agent": UA_B, "Referer": "https://www.douyu.com/" + room_id}

    def _douyu_did(self, room_id):
        try:
            res = self._req("https://www.douyu.com/" + room_id, self._douyu_base_headers(room_id))
            headers = res.get("headers") or {}
            sc = ""
            if isinstance(headers, dict):
                raw_sc = headers.get("Set-Cookie", "") or headers.get("set-cookie", "")
                if isinstance(raw_sc, list):
                    sc = "; ".join(_js_str(x) for x in raw_sc)
                else:
                    sc = _js_str(raw_sc)
            m = DID_RE.search(sc)
            if m:
                return m.group(1)
        except Exception:
            pass
        return uuid.uuid4().hex

    def _douyu_legacy(self, room_id, did, sign, tt, rate):
        rate_text = str(int(_num(rate))) if (rate is not None and _num(rate) > 0) else "-1"
        form = {
            "did": did,
            "tt": str(tt),
            "sign": sign,
            "cdn": "",
            "rate": rate_text,
            "ver": "Douyu_223061205",
            "iar": "1",
            "ive": "1",
            "hevc": "0",
            "fa": "0"
        }
        headers = self._douyu_base_headers(room_id)
        headers["Cookie"] = "dy_did=" + did
        try:
            data = self._post_form_json("https://www.douyu.com/lapi/live/getH5Play/" + room_id, form, headers)
            if isinstance(data, dict) and data.get("error") == 0:
                return data
        except Exception:
            pass
        return None

    def _douyu_play_data(self, room_id, rate, did, depth):
        sec_url = "https://www.douyu.com/wgapi/livenc/liveweb/websec/getEncryption?did=" + quote(did, safe="")
        sec = self._http_json(sec_url, self._douyu_base_headers(room_id))
        if not isinstance(sec, dict) or sec.get("error") != 0 or not isinstance(sec.get("data"), dict):
            raise RuntimeError("Douyu getEncryption failed: " + room_id)
        sd = sec["data"]
        key = _js_str(sd.get("key"))
        cur = _js_str(sd.get("rand_str"))
        enc_time = int(_num(sd.get("enc_time"))) or 1
        for _ in range(enc_time):
            cur = _md5(cur + key)
        tt = int(time.time())
        auth = _md5(cur + key + room_id + str(tt))
        rate_text = str(int(_num(rate))) if (rate is not None and _num(rate) > 0) else ""
        form = {
            "enc_data": _js_str(sd.get("enc_data")),
            "tt": str(tt),
            "did": did,
            "auth": auth,
            "cdn": "",
            "rate": rate_text,
            "hevc": "0",
            "fa": "0",
            "ive": "0"
        }
        headers = self._douyu_base_headers(room_id)
        headers["Origin"] = "https://www.douyu.com"
        headers["Cookie"] = "dy_did=" + did + "; mantine-color-scheme-value=light"
        parsed = self._post_form_json("https://www.douyu.com/lapi/live/getH5PlayV1/" + room_id, form, headers)
        if isinstance(parsed, dict) and parsed.get("error") == 0:
            play = parsed
        else:
            play = self._douyu_legacy(room_id, did, auth, tt, rate)
            if not play:
                raise RuntimeError("Douyu getH5Play failed: " + room_id)
        data = play.get("data")
        if not isinstance(data, dict):
            data = {}
        live = _js_str(data.get("rtmp_live"))
        dm = LIVE_DID_RE.search(live)
        if dm and dm.group(1) != did and depth < 2:
            return self._douyu_play_data(room_id, rate, dm.group(1), depth + 1)
        return data

    def _douyu_poster(self, room):
        poster = _js_str(room.get("room_pic")) or _js_str(room.get("coverSrc"))
        if not poster:
            src = _js_str(room.get("room_src"))
            if src.startswith("http"):
                poster = src
            elif src:
                poster = "https://rpic.douyucdn.cn/" + src.lstrip("/")
        return poster

    def _douyu_detail(self, room_id):
        betard = self._http_json(
            "https://www.douyu.com/betard/" + quote(room_id, safe=""),
            self._douyu_base_headers(room_id)
        )
        if not isinstance(betard, dict) or not isinstance(betard.get("room"), dict):
            return self._not_found()
        room = betard["room"]
        title = _js_str(room.get("room_name")).strip() or "斗鱼直播"
        did = self._douyu_did(room_id)
        try:
            data = self._douyu_play_data(room_id, None, did, 0)
        except RuntimeError as e:
            if "getH5Play" in str(e):
                return {"list": [], "msg": "该直播间暂无直播信号"}
            raise
        raw_rates = data.get("multirates")
        rates = list(raw_rates) if isinstance(raw_rates, list) else []
        rates.sort(key=lambda x: _num(x.get("bit")) if isinstance(x, dict) else 0, reverse=True)
        episodes = []
        if rates:
            for entry in rates:
                if not isinstance(entry, dict):
                    continue
                rv = entry.get("rate")
                rate_val = -1 if rv is None else int(_num(rv))
                name = _js_str(entry.get("name")) or ("码率" + str(rate_val))
                episodes.append((name, {"platform": "douyu", "roomId": room_id, "rate": rate_val}))
        if not episodes:
            episodes.append(("原画", {"platform": "douyu", "roomId": room_id, "rate": -1}))
        cat_label = "斗鱼 · " + _js_str(room.get("second_lvl_name"))
        status_text = "直播中" if int(_num(room.get("show_status"))) == 1 else "未开播"
        return self._assemble_detail(
            "douyu",
            room_id,
            title,
            status_text,
            self._douyu_poster(room),
            cat_label,
            "",
            _js_str(room.get("nickname")),
            [(LINE_NAME, episodes)]
        )

    def _room_page_url(self, platform, room_id):
        if platform == "wangyi":
            return "https://cc.163.com/" + room_id
        if platform == "bili":
            return "https://live.bilibili.com/" + room_id
        if platform == "douyu":
            return "https://www.douyu.com/" + room_id
        return self.host + "/" + room_id

    def _resolve(self, ref):
        platform = _js_str(ref.get("platform"))
        room_id = _js_str(ref.get("roomId"))
        if platform == "wangyi":
            ri = self._wangyi_room_info(room_id)
            if not isinstance(ri, dict):
                raise RuntimeError("Wangyi room data not found for " + room_id)
            live = ri.get("live")
            if not isinstance(live, dict):
                live = {}
            if _js_str(ref.get("kind")) == "share":
                url = _js_str(live.get("sharefile"))
            else:
                url = _js_str(live.get("m3u8"))
            if not url:
                raise RuntimeError("Wangyi stream unavailable for room " + room_id)
            return url, PLAY_HEADERS_WANGYI
        if platform == "bili":
            qn = _js_str(ref.get("qn")) or "10000"
            headers = {
                "User-Agent": UA_B,
                "Referer": "https://live.bilibili.com/",
                "Origin": "https://live.bilibili.com"
            }
            play_url = "https://api.live.bilibili.com/room/v1/Room/playUrl?cid=" + quote(room_id, safe="") + "&qn=" + quote(qn, safe="") + "&platform=web"
            play = self._http_json(play_url, headers)
            if not isinstance(play, dict) or play.get("code") != 0 or not isinstance(play.get("data"), dict):
                raise RuntimeError("Bilibili playUrl failed: " + room_id)
            durl = play["data"].get("durl")
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if not isinstance(durl, list) or not durl or not _js_str(durl[0].get("url")):
                raise RuntimeError("Bilibili room has no playable stream: " + room_id)
            return _js_str(durl[0].get("url")), PLAY_HEADERS_BILI
        if platform == "huya":
            rd = self._huya_profile(room_id)
            if rd is None:
                raise RuntimeError("Huya profileRoom failed: " + room_id)
            profile_info = rd.get("profileInfo") if isinstance(rd.get("profileInfo"), dict) else {}
            stream_info = rd.get("stream") if isinstance(rd.get("stream"), dict) else {}
            uid = profile_info.get("uid")
            if not uid:
                raise RuntimeError("Huya room missing uid: " + room_id)
            base_list = stream_info.get("baseSteamInfoList")
            if not isinstance(base_list, list) or not base_list:
                raise RuntimeError("Huya room has no stream: " + room_id)
            base_stream_name = _js_str(base_list[0].get("sStreamName"))
            target = None
            first = None
            for s in base_list:
                if not isinstance(s, dict) or not s.get("sFlvUrl"):
                    continue
                entry = {
                    "cdnType": _js_str(s.get("sCdnType")) or "AL",
                    "flvUrl": _js_str(s.get("sFlvUrl")),
                    "streamName": _js_str(s.get("sStreamName"))
                }
                if first is None:
                    first = entry
                if entry["cdnType"] == _js_str(ref.get("cdnType")):
                    target = entry
                    break
            if target is None:
                target = first
            if target is None:
                raise RuntimeError("Huya room has no CDN: " + room_id)
            bit_rate = int(_num(ref.get("bitRate")))
            ts = int(time.time())
            seqid = _js_str(uid) + str(ts)
            ss = _md5(seqid + "|huya_adr|102")
            ws_time = format(ts + 21600, "x")
            ws_secret = _md5("DWq8BcJ3h6DJt6TY_" + _js_str(uid) + "_" + base_stream_name + "_" + ss + "_" + ws_time)
            ratio = bit_rate if bit_rate > 0 else 2000
            url = (
                target["flvUrl"] + "/" + target["streamName"] + ".flv?ratio=" + str(ratio)
                + "&wsSecret=" + ws_secret + "&wsTime=" + ws_time
                + "&ctype=huya_adr&seqid=" + seqid + "&uid=" + _js_str(uid)
                + "&fs=bgct&ver=1&t=102"
            )
            return url, PLAY_HEADERS_HUYA
        if platform == "douyu":
            rv = ref.get("rate")
            rate = -1 if rv is None else int(_num(rv))
            did = self._douyu_did(room_id)
            data = self._douyu_play_data(room_id, rate, did, 0)
            url = ""
            if data.get("rtmp_url") and data.get("rtmp_live"):
                url = _js_str(data.get("rtmp_url")) + "/" + _js_str(data.get("rtmp_live"))
            elif data.get("hls_url"):
                url = _js_str(data.get("hls_url"))
            if not url:
                raise RuntimeError("Douyu stream unavailable for room " + room_id)
            return url, PLAY_HEADERS_DOUYU
        raise RuntimeError("resolve: unknown platform " + platform)

    def _play_result(self, url, headers):
        result = {"parse": 0, "url": url, "header": headers}
        path = urllib.parse.urlsplit(url).path.lower()
        if not path.endswith(VIDEO_EXTS):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        ref = {}
        try:
            parsed = json.loads(id)
            if isinstance(parsed, dict):
                ref = parsed
        except Exception:
            ref = {}
        platform = _js_str(ref.get("platform"))
        room_id = _js_str(ref.get("roomId"))
        if platform not in ("wangyi", "bili", "huya", "douyu") or not room_id:
            return {"parse": 0, "msg": "缺少播放标识"}
        try:
            url, headers = self._resolve(ref)
            return self._play_result(url, headers)
        except Exception:
            return {
                "parse": 1,
                "playUrl": "",
                "url": self._room_page_url(platform, room_id),
                "header": {}
            }

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

# ===== 兼容垫片（2026-12-18）：壳不提供 self.net/proxyUrl/lxml 时用 requests 兜底，内容逻辑不动 =====
try:
    import time as _compat_time
    import json as _compat_json
    import re as _compat_re
    from concurrent.futures import ThreadPoolExecutor as _CompatPool

    class _CompatSession(object):
        def __init__(self, net):
            self._net = net
            self._cookies = {}

        def req(self, url, options=None):
            opts = dict(options or {})
            opts["_session_cookies"] = self._cookies
            resp = self._net.req(url, opts)
            try:
                for k, v in (resp.get("_cookies") or {}).items():
                    self._cookies[k] = v
            except Exception:
                pass
            return resp

        def close(self):
            self._cookies = {}

    class _CompatNet(object):
        _cache = {}

        def __init__(self):
            self._session = None
            self._cookies = {}

        def _do(self, url, options):
            import requests as _rq
            opts = dict(options or {})
            headers = dict(opts.get("headers") or {})
            timeout_ms = opts.get("timeout") or 8000
            try:
                timeout = max(1.0, float(timeout_ms) / 1000.0)
            except Exception:
                timeout = 8.0
            method = str(opts.get("method") or "GET").upper()
            data = opts.get("data", opts.get("body"))
            if data is None and method != "GET":
                data = opts.get("json")
            params = opts.get("params")
            cookies = dict(self._cookies)
            cookies.update(opts.get("_session_cookies") or {})
            if isinstance(opts.get("cookie"), dict):
                cookies.update(opts["cookie"])
            kwargs = {"headers": headers, "timeout": (3, timeout),
                      "verify": False, "allow_redirects": opts.get("redirect", True) is not False}
            if params:
                kwargs["params"] = params
            if cookies:
                kwargs["cookies"] = cookies
            if data is not None:
                if opts.get("postType") == "json" or isinstance(data, (dict, list)):
                    kwargs["json"] = data
                else:
                    kwargs["data"] = data
            sess = _rq.Session()
            try:
                sess.proxies = {}
            except Exception:
                pass
            r = sess.request(method, url, **kwargs)
            try:
                for c in r.cookies:
                    self._cookies[c.name] = c.value
            except Exception:
                pass
            hdrs = dict(r.headers)
            raw = r.content or b""
            if opts.get("buffer"):
                content = raw
            else:
                enc = opts.get("charset") or opts.get("encoding") or r.encoding or "utf-8"
                try:
                    content = raw.decode(enc, "replace")
                except Exception:
                    content = raw.decode("utf-8", "replace")
            return {"code": r.status_code, "content": content, "error": "",
                    "headers": hdrs, "url": r.url,
                    "_cookies": dict(self._cookies)}

        def req(self, url, options=None):
            try:
                return self._do(url, options)
            except Exception as e:
                return {"code": 0, "content": b"" if (options or {}).get("buffer") else "",
                        "error": str(e), "headers": {}, "url": url, "_cookies": {}}

        def json(self, url, options=None):
            resp = self.req(url, options)
            content = resp.get("content")
            if isinstance(content, bytes):
                content = content.decode("utf-8", "replace")
            return _compat_json.loads(content)

        def cached(self, key, options, fn):
            ttl_ms = (options or {}).get("ttl") or 300000
            now = _compat_time.time()
            hit = _CompatNet._cache.get(key)
            if hit and now - hit[0] < float(ttl_ms) / 1000.0:
                return hit[1]
            val = fn()
            _CompatNet._cache[key] = (now, val)
            return val

        def peek(self, key):
            hit = _CompatNet._cache.get(key)
            return hit[1] if hit else None

        def clearCache(self, key=None):
            if key is None:
                _CompatNet._cache.clear()
            else:
                _CompatNet._cache.pop(key, None)

        def sleep(self, ms):
            try:
                _compat_time.sleep(max(0.0, float(ms) / 1000.0))
            except Exception:
                pass

        def batch(self, reqs, concurrency=4):
            reqs = list(reqs or [])
            def one(item):
                if isinstance(item, dict):
                    return self.req(item.get("url", ""), item.get("options"))
                return self.req(str(item), None)
            if not reqs:
                return []
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, reqs))

        def map(self, items, fn, concurrency=4):
            items = list(items or [])
            if not items:
                return []
            def one(pair):
                i, it = pair
                try:
                    return fn(it, i)
                except Exception:
                    return None
            with _CompatPool(max_workers=max(1, min(int(concurrency or 4), 8))) as pool:
                return list(pool.map(one, list(enumerate(items))))

        def getCookie(self, url):
            return "; ".join("%s=%s" % kv for kv in self._cookies.items())

        def session(self):
            return _CompatSession(self)

    # ---- lxml etree 兜底：html.parser 建树 + 常用 xpath 子集 ----
    from html.parser import HTMLParser as _CompatHTMLParser

    class _CompatNode(object):
        _VOID = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "track", "wbr"}

        def __init__(self, tag, attrs=None, parent=None):
            self.tag = tag
            self.attrib = dict(attrs or [])
            self.parent = parent
            self.children = []
            self._texts = []
            self.tail = ""

        @property
        def text(self):
            return "".join(self._texts) if self._texts else None

        def get(self, name, default=None):
            return self.attrib.get(name, default)

        def itertext(self):
            if self._texts:
                yield "".join(self._texts)
            for c in self.children:
                for t in c.itertext():
                    yield t
                if c.tail:
                    yield c.tail

        def _descendants(self):
            for c in self.children:
                yield c
                for d in c._descendants():
                    yield d

        def xpath(self, expr):
            return _compat_xpath(self, expr)

    class _CompatTreeBuilder(_CompatHTMLParser):
        def __init__(self):
            _CompatHTMLParser.__init__(self, convert_charrefs=True)
            self.root = _CompatNode("html")
            self.stack = [self.root]

        def handle_starttag(self, tag, attrs):
            node = _CompatNode(tag, attrs, self.stack[-1])
            self.stack[-1].children.append(node)
            if tag not in _CompatNode._VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.stack[-1].children.append(_CompatNode(tag, attrs, self.stack[-1]))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i].tag == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if not data:
                return
            cur = self.stack[-1]
            if cur.children:
                cur.children[-1].tail += data
            else:
                cur._texts.append(data)

    def _compat_pred(node, pred):
        pred = pred.strip()
        # or / and（顶层拆分）
        for op in (" or ", " and "):
            parts, depth, last = [], 0, 0
            i = 0
            while i < len(pred):
                if pred[i] in "([":
                    depth += 1
                elif pred[i] in ")]":
                    depth -= 1
                elif depth == 0 and pred.startswith(op, i):
                    parts.append(pred[last:i]); last = i + len(op); i = last; continue
                i += 1
            if parts:
                parts.append(pred[last:])
                vals = [_compat_pred(node, p) for p in parts]
                return any(vals) if op == " or " else all(vals)
        m = _compat_re.match(r"contains\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(2) in (node.attrib.get(m.group(1)) or "")
        m = _compat_re.match(r"starts-with\(@([\w-]+),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return (node.attrib.get(m.group(1)) or "").startswith(m.group(2))
        m = _compat_re.match(r"contains\(text\(\),\s*['\"](.*?)['\"]\)$", pred)
        if m:
            return m.group(1) in "".join(node.itertext())
        m = _compat_re.match(r"@([\w-]+)\s*=\s*['\"](.*?)['\"]$", pred)
        if m:
            return node.attrib.get(m.group(1)) == m.group(2)
        m = _compat_re.match(r"@([\w-]+)$", pred)
        if m:
            return m.group(1) in node.attrib
        if pred.startswith(".//"):
            return len(_compat_xpath(node, pred)) > 0
        if _compat_re.match(r"^[\w-]+$", pred):
            return any(c.tag == pred for c in node.children)
        return True

    def _compat_xpath(context, expr):
        expr = (expr or "").strip()
        # following::tag[n]
        m = _compat_re.match(r"following::([\w-]+)(?:\[(\d+)\])?$", expr)
        if m:
            root = context
            while root.parent is not None:
                root = root.parent
            all_nodes = list(root._descendants())
            try:
                idx = all_nodes.index(context)
            except ValueError:
                idx = -1
            found = [n for n in all_nodes[idx + 1:] if m.group(1) == "*" or n.tag == m.group(1)]
            if m.group(2):
                n = int(m.group(2)) - 1
                return found[n:n + 1]
            return found
        # 拆步骤：// 与 /
        steps = []
        i = 0
        axis = "child"
        if expr.startswith(".//"):
            axis = "desc"; i = 3
        elif expr.startswith("//"):
            axis = "desc"; i = 2
        elif expr.startswith("./"):
            i = 2
        elif expr.startswith("/"):
            i = 1
        buf, depth = "", 0
        while i < len(expr):
            ch = expr[i]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            if ch == "/" and depth == 0:
                steps.append((axis, buf)); buf = ""
                if expr.startswith("//", i):
                    axis = "desc"; i += 2
                else:
                    axis = "child"; i += 1
                continue
            buf += ch; i += 1
        if buf:
            steps.append((axis, buf))
        current = [context]
        for axis, step in steps:
            step = step.strip()
            if not step:
                continue
            m = _compat_re.match(r"^([\w*-]+)((?:\[.*\])?)$", step, _compat_re.S)
            if not m:
                return []
            tag, preds_raw = m.group(1), m.group(2)
            preds = _compat_re.findall(r"\[([^\]]*)\]", preds_raw)
            nxt = []
            for node in current:
                cands = list(node._descendants()) if axis == "desc" else list(node.children)
                for c in cands:
                    if tag != "*" and c.tag != tag:
                        continue
                    if all(_compat_pred(c, p) for p in preds if not p.strip().isdigit()):
                        nxt.append(c)
            # 位置谓词 [n]
            for p in preds:
                if p.strip().isdigit():
                    n = int(p.strip()) - 1
                    nxt = nxt[n:n + 1]
            current = nxt
        return current

    class _CompatEtree(object):
        @staticmethod
        def HTML(text):
            if isinstance(text, bytes):
                text = text.decode("utf-8", "replace")
            parser = _CompatTreeBuilder()
            try:
                parser.feed(text or "")
                parser.close()
            except Exception:
                pass
            return parser.root

    def _compat_install(spider):
        try:
            if getattr(spider, "net", None) is None:
                spider.net = _CompatNet()
        except Exception:
            pass
        try:
            if not callable(getattr(spider, "proxyUrl", None)):
                def _proxy_url(param, _s=spider):
                    try:
                        url = param.get("url", "") if isinstance(param, dict) else str(param)
                        typ = param.get("type", "img") if isinstance(param, dict) else "img"
                        getter = getattr(_s, "getProxyUrl", None)
                        if callable(getter):
                            base = getter()
                            if base:
                                from urllib.parse import quote as _q
                                sep = "&" if "?" in base else "?"
                                return base + sep + "type=" + str(typ) + "&url=" + _q(str(url), safe="")
                        return url
                    except Exception:
                        return param.get("url", "") if isinstance(param, dict) else str(param)
                spider.proxyUrl = _proxy_url
        except Exception:
            pass

    if globals().get("etree", True) is None:
        etree = _CompatEtree

    _compat_orig_init = Spider.__init__ if "__init__" in Spider.__dict__ else None
    _compat_orig_spider_init = Spider.init if "init" in Spider.__dict__ else None

    def _compat_wrapped_init(self, *args, **kwargs):
        _compat_install(self)
        if _compat_orig_init is not None:
            _compat_orig_init(self, *args, **kwargs)
        _compat_install(self)

    def _compat_wrapped_spider_init(self, *args, **kwargs):
        _compat_install(self)
        result = None
        if _compat_orig_spider_init is not None:
            result = _compat_orig_spider_init(self, *args, **kwargs)
        _compat_install(self)
        return result

    Spider.__init__ = _compat_wrapped_init
    Spider.init = _compat_wrapped_spider_init
except Exception:
    pass
# ===== 兼容垫片结束 =====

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
        if not items:
            fn2=_YK_ORIG.get('homeVideoContent')
            if fn2:
                try:
                    r2=_yk_call(lambda *a: fn2(self,*a), (), (False,))
                    if isinstance(r2, dict): items=_yk_items(r2.get('list'))
                except Exception: pass
        return {'class':cls, 'filters':filters, 'list':items}
    def _yk_category(self, tid, pg=1, filter=False, extend=None):
        pg=_yk_pg(pg); tid=str(tid)
        if extend is None: extend={}
        fn=_YK_ORIG.get('categoryContent'); r=None
        if fn:
            r=_yk_call(lambda *a: fn(self,*a), (tid,pg,filter,extend),(tid,str(pg),filter,extend),(tid,pg,False,{}),(tid,pg))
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
