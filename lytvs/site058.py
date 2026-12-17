# 薏米短剧 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import hashlib
import json
import re
import time
import zlib
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 30

COUNT_PATTERN = re.compile(
    r"(共\s*\d+\s*(集|首|部|个|条|话|片段)|全\s*\d+\s*(集|部)|解析汇聚)"
)


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


_PEM_B64 = "".join([
    "MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDwCPsMptVn80Im",
    "4VVfJ2uAkjs7NpJzzsyGxleK1uN9ux/KTiY2o8kiXcRIcAYVChfdX4ywUs0jrjh8",
    "iTcC91r6qgeBaDS8wWsL5bZrn7O/8sqq2hbizV4AvvsqhxVJzRUJZjbNOcMZOPJo",
    "eL5K4U4YsiOyV8a9lt5C6zEC4Qy0xjscvOTGyVTqtWeJedEedXtiKLQxAiy6OKJx",
    "yHQqdwMHUfAgAbLzAHcVpg1RSXwud+5vtTJNXOXT98FHoFDcRIEcHiiqfU9dskzA",
    "hG2nPbFujO+YFq9tZBrWmrhPaXcHfXZqtEYePM4vuvMYjhmANdG4Ehl6pN9nuEaL",
    "Z+L35/3nAgMBAAECggEBAOe+M+s2E2ll8WMqQEs6+s5J4Ee9201Vxh8E1TYlW8Ni6",
    "0FdjAVKwgCc+Mla5nRfp0TCYElH1+hv5vdNXsBNYhgKGm701Z27O4dkA2gK6vcSC",
    "FtFbb0Qu4YK3OFlQ8dZ6cqGVbhz4Qmz8k2s7UPMHKM5Mb+YgTc/tlxzR4FZF/RaY",
    "8MDpv6iMcXPY27xJzZAV1jROCXjZTZNYbgjsKDAbthRDkjMyuKCIdq7rAHrEyFSx",
    "3n7/uxnZYh42bXzWyyWudbkAJoq1ZYx+NyYj5TsN/WNoYbCPcX0Ko+CNnpkC/6qt",
    "QbHrBiMprnld67qdLCVhWpmOBYukXVPwFMJjOFlYKkCgYEA+WDh3LpitYSO6hn7m",
    "hnbqEQba13cutbJW9RQa0BjGf1OGXdqXpimcWK7viZYAKhLlyGWQmoWduDq4bjSR",
    "x7ZxY8pMtpIUWoVkKItD7D2yvmYN1guHNRpHlUIAsSH3HGwQIeXy36hJcB5gC+3X",
    "gRVPz/juTMWJDC0usECNFz17bsCgYEA9miWi6JPnZ1ffQzAyE+P6vGC/Vrl7Uyr9",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    "gqxI/OkZa8bUqfZtGo5UDGSaGRUsoTsYiEJ8m5blPY0X4xr5x1kO6rfk0gHxn1OX",
    "lCP42yT2+CqQvjNO2DHOnWNryKjmAqaAITbmC2lgj0PiiPO32ZT3aXTOgwxTKbFP",
    "3LBDmwA18UCgYAQuEgsbmqz1OFoHLnbySQLEhXsiuyDsmbpu0BxEG4UjgEwf+sn0",
    "IBIVeBUjWmVEbOPvHbAmTBMZCQbYjLnBdCACGswt6Xln4E2o0j2Jl1Fmpp0C3t7/1n",
    "U6MqStO6O/yhcCztIL4NKbq82wvw+V3gHt5bjEePIJWPYqZwmOp1ahQKBgCqfHKs",
    "6gBr7RbETq6T6XiJ9c/Lu7iaFxJjicJGPazhLeaZqcjXKye8dI/36nMvkQh8XJ+lP",
    "PXgeviBo4aEwbE4F2HZZVz72HcAin0DvXwQBcHH1J0rGCrAJ9V/91d5OtySv1mwU",
    "OTS16yIx3260/HyyWj8ILN7dWfEHoG0mMV8hAoGBAI0KBzR9WfzxNKI4ZqRD9/sN",
    "+SH4oxymo2oJ+FnOW7hk1E0EyrsGzIDCrS/f7MPzLJI7F4DULsrU5RIQyouIybZ",
    "ra29Vqe4L8kdIae5O0R4Y2r7gt/yWo4cWnW53Q0f5o7mzV10Dc8ewuT1DyJrt25d",
    "MWsGsP8rQ/0pVUBLEf93b"])
_SHA256_PREFIX = bytes([0x30, 0x31, 0x30, 0x0d, 0x06, 0x09, 0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01, 0x05, 0x00, 0x04, 0x20])
_RSA_CACHE = {}


def _der_tlv(buf, pos):
    tag = buf[pos]
    pos += 1
    ln = buf[pos]
    pos += 1
    if ln & 0x80:
        n = ln & 0x7f
        ln = int.from_bytes(buf[pos:pos + n], "big")
        pos += n
    return tag, pos, pos + ln


def _rsa_key():
    if _RSA_CACHE:
        return _RSA_CACHE["n"], _RSA_CACHE["d"], _RSA_CACHE["k"]
    der = base64.b64decode(_PEM_B64)
    pos = _der_tlv(der, 0)[1]
    pos = _der_tlv(der, pos)[2]
    pos = _der_tlv(der, pos)[2]
    _t, os_, oe = _der_tlv(der, pos)
    pk = der[os_:oe]
    p = _der_tlv(pk, 0)[1]
    p = _der_tlv(pk, p)[2]
    _t, ns, ne = _der_tlv(pk, p)
    n_bytes = pk[ns:ne]
    p = _der_tlv(pk, p)[2]
    p = _der_tlv(pk, p)[2]
    _t, ds, de = _der_tlv(pk, p)
    d_bytes = pk[ds:de]
    n = int.from_bytes(n_bytes, "big")
    d = int.from_bytes(d_bytes, "big")
    k = len(n_bytes) - (1 if n_bytes[0] == 0 else 0)
    _RSA_CACHE.update({"n": n, "d": d, "k": k})
    return n, d, k


def _rsa_sign(text):
    n, d, k = _rsa_key()
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    t = _SHA256_PREFIX + digest
    em = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    sig = pow(int.from_bytes(em, "big"), d, n)
    return base64.b64encode(sig.to_bytes(k, "big")).decode("utf-8")


class Spider(BaseSpider):
    UA = "Dalvik/2.1.0 (Linux; U; Android 15; 22081212C Build/AQ3A.241006.001)"
    SEC_LIST = "AAF4IWZnITkqeX4hJCB5eio4IWc4IH4="
    SEC_EP = "AAFzKmZkKjIqenUqJCNycSo7Kmw4I3U="
    EP_PAGE = 30
    EP_MAX_PAGES = 12
    DEV_A = "p1=1750574688516674369&p16=22081212C&p2=341201"
    DEV_B = "p22=15&p24=0&p25=21200&p28=cca83346da195d11&p29=zy9351ae&p3=102120009&p31=29d1af74b128f29f&p33=com.zhangyue.app.shortplay&p34=force_fsg_nav_bar&p35=BUZGFVakskazFWG2XwZ/LNs4fOnQczc4iivy1qLFvZqmerp2Abe2hv5Tu1jOHQJO5PGANizg3JbzgaTOon0qkmQ==&p4=501609&p5=16&p7=cca83346da195d11&p9=3"
    DEV_TAIL = "usr=tj1290623468&zyeid=4fc4c6737a87b603e1b8ce9210032bae"
    CATEGORIES = [("channel_c6f50cd9", "精选"), ("channel_a8e10abc", "逆袭"), ("channel_d26dd434", "复仇"),
                  ("channel_75afe84a", "恋爱"), ("channel_2272aac5", "重生"), ("channel_73190d4f", "古风"),
                  ("channel_2d7eae6b", "神医"), ("channel_614820bd", "言情"), ("channel_13dfce8b", "都市"),
                  ("channel_861b9642", "悬疑"), ("channel_18157927", "历史")]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "薏米短剧"
        self.siteUrl = "https://yimi-api.zhangyue.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶薏米专线"
        self.ua = self.UA
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        return False

    def destroy(self):
        self.options = {}
        return None

    def _decode(self, raw, headers):
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        raw = raw or b""
        enc = ""
        if isinstance(headers, dict):
            enc = headers.get("Content-Encoding") or headers.get("content-encoding") or ""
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
        return raw.decode("utf-8", errors="ignore")

    def _signed_headers(self, path, params, sec):
        ts = str(int(time.time() * 1000))
        sign = _rsa_sign("&" + params + "&" + path + "&" + ts + "&" + sec)
        return {
            "x-appid": "zy9351ae",
            "x-sig-timestamp": ts,
            "x-sig-alg": "RSA-SHA256",
            "x-sig-sign": sign,
            "x-sig-ver": "v1.1",
            "x-sig-sec": sec,
            "User-Agent": self.UA,
            "Accept-Encoding": "gzip, deflate"
        }

    def _api_get(self, path, params, sec):
        url = self.siteUrl + path + "?" + params
        last = None
        for attempt in range(2):
            options = {
                "headers": self._signed_headers(path, params, sec),
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            }
            try:
                resp = self.net.req(url, options)
            except Exception as e:
                last = e
                continue
            if not isinstance(resp, dict) or resp.get("error"):
                last = ValueError("yimi network error")
                continue
            if int(resp.get("code") or 0) != 200:
                last = ValueError("yimi http %s" % resp.get("code"))
                continue
            try:
                parsed = json.loads(self._decode(resp.get("content"), resp.get("headers")))
            except Exception as e:
                last = e
                continue
            if isinstance(parsed, dict):
                return parsed
            return {}
        raise last if last else ValueError("yimi request failed")

    def _list_params(self, channel_id, page):
        return ("key=" + str(channel_id) + "&" + self.DEV_A + "&p21=10&" + self.DEV_B +
                "&page=" + str(page) + "&pc=10&" + self.DEV_TAIL)

    def _ep_params(self, play_id, start_id, end_id):
        return ("end_id=" + str(end_id) + "&" + self.DEV_A + "&p21=10&" + self.DEV_B +
                "&pc=10&play_id=" + str(play_id) + "&start_id=" + str(start_id) + "&" + self.DEV_TAIL)

    def _to_items(self, plays):
        out = []
        seen = set()
        for it in (plays if isinstance(plays, list) else []):
            if not isinstance(it, dict) or it.get("id") is None:
                continue
            pid = str(it["id"])
            if pid in seen:
                continue
            seen.add(pid)
            meta = ""
            if it.get("target_count"):
                try:
                    target = int(it["target_count"])
                except Exception:
                    target = 0
                try:
                    current = int(it.get("current_count") or 0)
                except Exception:
                    current = 0
                meta = "全%s集" % target if current >= target else "更新至%s集" % current
            if not meta:
                meta = ("热度 %s" % it["favor_count_format"]) if it.get("favor_count_format") else "推荐"
            out.append({
                "vod_id": pid,
                "vod_name": str(it.get("short_play_name") or it.get("name") or pid),
                "vod_pic": str(it.get("cover_url") or it.get("pic") or ""),
                "vod_remarks": format_remarks(self.brandName, meta),
                "style": {"type": "rect", "ratio": 0.67}
            })
        return out

    def _fetch_list(self, channel_id, page):
        data = self._api_get("/bookstore/local/visual/channel/list", self._list_params(channel_id, page), self.SEC_LIST)
        groups = ((data.get("body") or {}).get("list")) if isinstance(data, dict) else None
        plays = []
        for g in (groups if isinstance(groups, list) else []):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if isinstance(g, dict):
                for sp in (g.get("short_plays") if isinstance(g.get("short_plays"), list) else []):
                    plays.append(sp)
        return self._to_items(plays)

    def _fetch_episodes(self, play_id, start_id, end_id):
        data = self._api_get("/video/client/short_play/episode_list", self._ep_params(play_id, start_id, end_id), self.SEC_EP)
        return data if isinstance(data, dict) else {}

    def homeContent(self, filter):
        classes = []
        for cid, name in self.CATEGORIES:
            classes.append({"type_id": cid, "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        try:
            return {"list": self._fetch_list(self.CATEGORIES[0][0], 1)}
        except Exception:
            return {"list": []}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        try:
            items = self._fetch_list(str(tid or self.CATEGORIES[0][0]), page)
        except Exception:
            return self._empty(page)
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        seen = set()
        out = []
        for p in range(1, 4):
            try:
                items = self._fetch_list(self.CATEGORIES[0][0], p)
            except Exception:
                break
            if not items:
                break
            for it in items:
                if it["vod_id"] in seen:
                    continue
                seen.add(it["vod_id"])
                if keyword in it["vod_name"]:
                    out.append(it)
        if not out:
            return self._empty(page)
        return {"list": out, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _clean_intro(self, raw):
        kept = []
        for line in str(raw or "").split("\n"):
            text = re.sub(r"\s+", " ", line).strip()
            if not text:
                continue
            if "导演" in text:
                continue
            if COUNT_PATTERN.search(text):
                continue
            kept.append(text)
        body = " ".join(kept).strip()
        if not body:
            return ""
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body

    def _structured_body(self, title, category, source_name, number, related_names):
        segments = []
        segments.append("标题：" + self._summary_field(title))
        if category:
            segments.append("分类：" + self._summary_field(category))
        segments.append("片源：" + self._summary_field(source_name))
        segments.append("编号：" + self._summary_field(number))
        if related_names:
            names = [self._summary_field(name) for name in related_names[:6]]
            names = [name for name in names if name]
            if names:
                segments.append("相关推荐：" + "、".join(names))
        kept = []
        for seg in segments:
            if COUNT_PATTERN.search(seg):
                continue
            kept.append(seg)
        body = " · ".join(kept)
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍

    def _detail(self, video_id):
        play_id = str(video_id or "").strip()
        if not play_id:
            raise ValueError("empty video id")
        eps = []
        info = {}
        start_id = 1
        total = None
        pages = 0
        while (total is None or start_id <= total) and pages < self.EP_MAX_PAGES:
            data = self._fetch_episodes(play_id, start_id, start_id + self.EP_PAGE - 1)
            code = data.get("code")
            if pages == 0 and code == 1001000:
                raise ValueError("未找到该视频")
            body = data.get("body") if isinstance(data.get("body"), dict) else {}
            if pages == 0:
                info = body
                if body.get("target_count"):
                    try:
                        total = int(body["target_count"])
                    except Exception:
                        total = None
            lst = body.get("episode_list") if isinstance(body.get("episode_list"), list) else []
            if not lst:
                break
            for ep in lst:
                if not isinstance(ep, dict):
                    continue
                try:
                    order = int(ep.get("order") or 0)
                except Exception:
                    order = 0
                if not order:
                    order = start_id + len(eps)
                eps.append((order, "第%s集$%s" % (order, json.dumps({"playId": play_id, "order": order}, separators=(",", ":")))))
            start_id += self.EP_PAGE
            pages += 1
        if not eps:
            raise RuntimeError("详情无选集，接口异常")
        eps.sort(key=lambda x: x[0])
        parts = [text for _order, text in eps]
        if info.get("target_count"):
            meta = "共%s集" % info["target_count"]
        else:
            meta = "共%s集" % len(parts)
        intro = str(info.get("introduce") or "")
        cat_name = str(info.get("first_tag_name") or "").strip()
        if not cat_name:
            tags = info.get("category_tag") if isinstance(info.get("category_tag"), list) else []
            if tags and isinstance(tags[0], dict):
                cat_name = str(tags[0].get("tag_value") or "").strip()
        cover = str(info.get("cover") or "")
        content_lines = self._brand_block()
        body = self._clean_intro(intro)
        if not body:
            body = self._structured_body(str(info.get("name") or play_id), cat_name or "短剧", self.lineName, play_id, [])
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": play_id,
            "vod_name": str(info.get("name") or play_id),
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, meta),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts),
            "type_name": "短剧"
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def _rewrite_play_url(self, u):
        url = str(u or "")
        if "zhangyuecdn" in url:
            i = url.find(".com/")
            if i > 0:
                return "https://mother-t.d.ireader.com" + url[i + 4:]
        return url

    def _play_result(self, url, headers):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        text = str(id or "")
        play_id = ""
        order = 0
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                play_id = str(parsed.get("playId") or "").strip()
                order = int(parsed.get("order") or 0)
        except Exception:
            pass
        if not play_id or not order:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        start_id = ((order - 1) // self.EP_PAGE) * self.EP_PAGE + 1
        try:
            data = self._fetch_episodes(play_id, start_id, start_id + self.EP_PAGE - 1)
        except Exception as e:
            return {"parse": 0, "url": "", "msg": str(e)}
        body = data.get("body") if isinstance(data.get("body"), dict) else {}
        lst = body.get("episode_list") if isinstance(body.get("episode_list"), list) else []
        play_url = ""
        for ep in lst:
            if isinstance(ep, dict):
                try:
                    if int(ep.get("order") or 0) == order:
                        play_url = str(ep.get("play_url") or "")
                        break
                except Exception:
                    continue
        if not play_url and len(lst) == 1 and isinstance(lst[0], dict):
            play_url = str(lst[0].get("play_url") or "")
        if not play_url:
            return {"parse": 0, "url": "", "msg": "未取到播放地址"}
        return self._play_result(self._rewrite_play_url(play_url), {"User-Agent": self.UA})

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
