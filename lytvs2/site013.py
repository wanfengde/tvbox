# 北斗影院 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import gzip
import html as html_lib
import json
import re
import zlib

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 24


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DOMAINS = [
        'http://www.bdjmcc.com',
        'https://www.bdjmcc.com',
        'http://bdjmcc.com',
        'https://bdjmcc.com',
    ]
    UA = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    BLOCK_KEYWORDS = [
        '发布页',
        'enter-link',
        'enter-maomi',
        '点击进入',
        'Just a moment...',
        'Attention Required',
    ]
    NOISE_WORDS = [
        '上一页',
        '下一页',
        '尾页',
        '首页',
        '查看更多',
        '详情',
    ]
    CLASSES = [
        (
            'A051pCM47kBg2',
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            '连续剧',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A0hLbxS3mdi9Z',
                    '国产剧',
                ),
                (
                    'A3acP230qrYEa',
                    '港台剧',
                ),
                (
                    'A26Nql80kYj9l',
                    '欧美剧',
                ),
                (
                    'A0lzOAf2AnMYc',
                    '韩国剧',
                ),
                (
                    'A3CGBFG0fQSp3',
                    '日本剧',
                ),
                (
                    'A1Orj7n0sv4s5',
                    '泰国剧',
                ),
                (
                    'A3yycoq1C7ZVU',
                    '其他剧',
                ),
            ],
        ),
        (
            'A1sQHJp3ggh3P',
            '电影',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A2ZwOUA4eaYwf',
                    '喜剧',
                ),
                (
                    'A0mXwMh43XY4p',
                    '动作',
                ),
                (
                    'A3Meq3k0Tezgj',
                    '爱情',
                ),
                (
                    'A4SXB0s2ndOVj',
                    '恐怖',
                ),
                (
                    'A2f8itP1la8Rv',
                    '犯罪',
                ),
                (
                    'A1AuA9U0K1cOR',
                    '剧情',
                ),
                (
                    'A44AxE519ugB7',
                    '奇幻',
                ),
                (
                    'A2GmV6c1gqj6w',
                    '战争',
                ),
                (
                    'A0TO2z91gaOAS',
                    '悬疑',
                ),
                (
                    'A4l8WCO4HYvub',
                    '动画',
                ),
                (
                    'A1ZGNwH3MCXg7',
                    '科幻',
                ),
                (
                    'A2Uk44v27gayS',
                    '其他片',
                ),
            ],
        ),
        (
            'A2yIcGx03608i',
            '动漫',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A2BaAhN0y27Zr',
                    '国漫',
                ),
                (
                    'A0OBiZu0aFUwF',
                    '日漫',
                ),
                (
                    'A3HSVeV2PEdwr',
                    '其他动漫',
                ),
            ],
        ),
        (
            'A1U43X24bwf2t',
            '综艺',
            [
                (
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    '',
                    '全部',
                ),
                (
                    'A1jf2kl0SLzeU',
                    '国产综艺',
                ),
                (
                    'A4gUjzb24vEsg',
                    '港澳综艺',
                ),
                (
                    'A1nDwua2qYC8K',
                    '日韩综艺',
                ),
                (
                    'A2t6Hri39mDKQ',
                    '其他综艺',
                ),
            ],
        ),
    ]
    CARD_RE = re.compile(r'<a[^>]+href=["\'](/v/[a-zA-Z0-9_-]+\.html)["\'][^>]*>([\s\S]*?)</a>', re.I)
    EP_RE = re.compile(r'<a\s+[^>]*href=["\'](/p/[^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)

    def init(self, extend=""):
        self.custom = ""
        if isinstance(extend, dict):
            host = str(extend.get("host") or "").strip()
            if host.startswith("http"):
                self.custom = host.rstrip("/")
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.custom = extend.strip().rstrip("/")
        self.domain = self.custom or self.DOMAINS[0]
        self.meta = {}
        return None

    def _valid(self, text):
        if not text or len(text) < 300:
            return False
        return not any(k in text for k in self.BLOCK_KEYWORDS)

    def _get(self, url, referer=""):
        headers = {
            "User-Agent": self.UA,
            "Referer": referer or (url.rsplit("/", 1)[0] + "/"),
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate",
        }
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        if resp.get("code", 0) != 200:
            return ""
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                return ""
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    return ""
        return raw.decode("utf-8", "replace") if raw else ""

    def _fetch_safe(self, path):
        if path.startswith("http://") or path.startswith("https://"):
            return self._get(path), path
        candidates = [self.domain] + [d for d in self.DOMAINS if d != self.domain]
        if self.custom:
            candidates = [self.custom]
        for domain in candidates:
            url = domain + (path if path.startswith("/") else "/" + path)
            text = self._get(url, domain + "/")
            if text and self._valid(text):
                self.domain = domain
                return text, url
            if text and domain == candidates[-1]:
                return text, url
        return "", ""

    def _strip(self, s):
        if not s:
            return ""
        t = re.sub(r"<[^>]+>", "", str(s))
        t = html_lib.unescape(t)
        return re.sub(r"\s+", " ", t).strip()

    def _fix_url(self, u):
        if not u:
            return ""
        t = str(u).strip()
        if t.startswith("//"):
            return "https:" + t
        if t.startswith("http://") or t.startswith("https://"):
            return t
        if t.startswith("/"):
            return self.domain + t
        return self.domain + "/" + t

    def _parse_cards(self, html_text):
        items = []
        if not html_text:
            return items
        seen = set()
        for m in self.CARD_RE.finditer(html_text):
            href, block = m.group(1), m.group(0)
            if href in seen:
                continue
            tm = re.search(r'title=["\']([^"\']+)["\']', block, re.I)
            title = self._strip(tm.group(1)) if tm else self._strip(block)
            if not title or len(title) <= 1 or any(w in title for w in self.NOISE_WORDS):
                continue
            seen.add(href)
            pic = ""
            pm = re.search(r'data-original=["\']([^"\']+)["\']', block, re.I)
            if pm:
                pic = pm.group(1).strip()
            if not pic:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                sm = re.search(r'src=["\']([^"\']+)["\']', block, re.I)
                if sm and not sm.group(1).strip().startswith("data:image"):
                    pic = sm.group(1).strip()
            pic = self._fix_url(pic)
            remark = ""
            rm = (re.search(r'<span[^>]*class=["\'][^"\']*dfgdfgf[^"\']*["\'][^>]*>([\s\S]*?)</span>', block, re.I) or
                  re.search(r'<span[^>]*class=["\'][^"\']*(?:remarks|note|state|text-right)[^"\']*["\'][^>]*>([\s\S]*?)</span>', block, re.I))
            if rm:
                remark = self._strip(rm.group(1))
            self.meta[href] = {"title": title, "pic": pic}
            items.append({
                "vod_id": href,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks("蝴蝶影视", remark),
                "style": {"type": "rect", "ratio": 0.67},
            })
        return items

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name, _ in self.CLASSES]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, name, opts in self.CLASSES:
                filters[cid] = [{"key": "sub_tid", "name": "类型", "init": "", "value": [{"n": n, "v": v} for v, n in opts]}]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        text, _url = self._fetch_safe("/")
        return {"list": self._parse_cards(text)[:18]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        clean_tid = str(tid or "A051pCM47kBg2").strip("/")
        actual = str(ext.get("sub_tid") or "") or clean_tid
        text, _url = self._fetch_safe("/list/" + actual + "/" + str(page) + ".html")
        items = self._parse_cards(text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        token = base64.b64encode(keyword.encode("utf-8")).decode().replace("=", "")
        text, _url = self._fetch_safe("/search/" + token + "/" + str(page) + ".html")
        items = self._parse_cards(text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _detail(self, video_id):
        raw_id = str(video_id or "").strip()
        if not raw_id:
            raise ValueError("empty video id")
        detail_path = raw_id
        if raw_id.startswith("v_"):
            try:
                b64 = raw_id[2:]
                pad = len(b64) % 4
                if pad:
                    b64 += "=" * (4 - pad)
                detail_path = base64.b64decode(b64).decode("utf-8", "replace")
            except Exception:
                detail_path = raw_id
        text, _url = self._fetch_safe(detail_path)
        if not text:
            raise RuntimeError("详情请求失败")
        title = "未知片名"
        h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", text, re.I)
        if h1:
            title = self._strip(h1.group(1))
        desc = ""
        dm = re.search(r'<div[^>]*class=["\'][^"\']*(?:desc|content|detail-content|plot|intro)[^"\']*["\'][^>]*>([\s\S]*?)</div>', text, re.I)
        if dm:
            desc = self._strip(dm.group(1))
        episodes = []
        seen = set()
        for m in self.EP_RE.finditer(text):
            p_href, p_text = m.group(1), m.group(2)
            if p_href in seen:
                continue
            seen.add(p_href)
            ep_name = self._strip(p_text).replace("$", "").replace("#", "").strip() or "播放"
            val = json.dumps({"pHref": p_href}, ensure_ascii=False)
            episodes.append(ep_name + "$" + val)
        cached = self.meta.get(detail_path) or {}
        if title == "未知片名" and cached.get("title"):
            title = cached["title"]
        if not episodes:
            raise ValueError("该视频暂无可播放线路")
        related = []
        for marker in ("猜你喜欢", "相关推荐", "热门推荐", "相关视频"):
            mi = text.find(marker)
            if mi == -1:
                continue
            for card in self._parse_cards(text[mi:]):
                if card["vod_id"] != detail_path and card["vod_id"] not in [r["vod_id"] for r in related]:
                    related.append(card)
            if related:
                break
        related_names = [r["vod_name"] for r in related]
        pic = cached.get("pic") or ""
        if not pic:
            pm = re.search(r'data-original=["\']([^"\']+)["\']', text, re.I) or re.search(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.I)
            if pm and not pm.group(1).strip().startswith("data:image"):
                pic = self._fix_url(pm.group(1).strip())
        play_froms = ["🦋 北斗专线"]
        play_urls = ["#".join(episodes)]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                play_froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        vod = {
            "vod_id": raw_id,
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": format_remarks("蝴蝶影视", ("全" + str(len(episodes)) + "集") if episodes else ""),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": self._build_content(desc, title, "影视", "🦋 北斗专线", detail_path, related_names),
            "vod_class": "影视",
            "style": {"type": "rect", "ratio": 0.67},
            "vod_play_from": "$$$".join(play_froms),
            "vod_play_url": "$$$".join(play_urls),
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        target = ""
        related_id = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                target = str(data.get("pHref") or "").strip()
                related_id = str(data.get("related") or "").strip()
        except Exception:
            pass
        if related_id:
            rel_text, _u = self._fetch_safe(related_id)
            em = self.EP_RE.search(rel_text or "")
            if em:
                target = em.group(1)
            else:
                return {"parse": 1, "playUrl": "", "url": self._fix_url(related_id), "header": {"User-Agent": self.UA, "Accept": "*/*"}}
        if not target:
            target = str(id or "").strip()
        headers = {"User-Agent": self.UA, "Accept": "*/*"}
        final = ""
        if target.startswith("/p/"):
            sub, _url = self._fetch_safe(target)
            vm = re.search(r"player\.html\?v=([a-zA-Z0-9_-]+)", sub, re.I) or re.search(r"[?&]v=([a-zA-Z0-9_-]+)", sub, re.I)
            if vm:
                v = vm.group(1)
                proxy_url = "https://ttss.langfeng888.com/proxy/" + v
                pheaders = {
                    "User-Agent": self.UA,
                    "Referer": "https://ttss.langfeng888.com/d5xc/player.html?v=" + v,
                    "Accept": "application/json, text/plain, */*",
                }
                try:
                    resp = self.net.req(proxy_url, {"headers": pheaders, "timeout": TIMEOUT_MS, "buffer": 3})
                    if resp.get("error") or not 200 <= resp.get("code", 0) < 300:
                        raise RuntimeError("proxy http")
                    raw = resp.get("content") or b""
                    if isinstance(raw, str):
                        raw = raw.encode("utf-8", "ignore")
                    data = json.loads(raw.decode("utf-8", "replace"))
                    if isinstance(data, dict):
                        final = data.get("url") or (data.get("data") or {}).get("url") or data.get("play_url") or ""
                except Exception:
                    final = ""
        if not final:
            final = target if target.startswith("http") else (self.domain + target)
        play_url = str(final)
        result = {"parse": 0, "playUrl": "", "url": play_url, "header": headers}
        lower = play_url.lower()
        if ".m3u8" not in lower and ".mp4" not in lower:
            result["format"] = "hls"
        return result


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.domain,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "已为您解析汇聚" in t:
            return True
        if re.search(r"共\s*\d+\s*(集|部|首|个)", t):
            return True
        if re.search(r"已解析\s*\d+", t):
            return True
        if re.search(r"汇聚\s*\d+\s*个", t):
            return True
        return False

    def _build_content(self, desc, title, cat_name, source_name, vid, related_names):
        lines = self._brand_block()
        body = ""
        if desc:
            kept = []
            for raw_line in str(desc).splitlines():
                clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
                if clean and not self._summary_banned(clean):
                    kept.append(clean)
            body = self._summary_field(" ".join(kept))
            if self._summary_banned(body):
                body = ""
        if not body:
            parts = []
            title_f = self._summary_field(title)
            if title_f:
                parts.append("标题：" + title_f)
            cat_f = self._summary_field(cat_name)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if cat_f:
                parts.append("分类：" + cat_f)
            src_f = self._summary_field(source_name)
            if src_f:
                parts.append("片源：" + src_f)
            vid_f = self._summary_field(vid)
            if vid_f:
                parts.append("编号：" + vid_f)
            names = []
            for rn in (related_names or [])[:6]:
                nf = self._summary_field(rn)
                if nf:
                    names.append(nf)
            if names:
                parts.append("相关推荐：" + "、".join(names))
            while parts and self._summary_banned(" · ".join(parts)):
                parts.pop()
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_result(self, ids):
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

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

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
