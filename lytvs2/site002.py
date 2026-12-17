import gzip
import hashlib
import json
import re
import zlib
from urllib.parse import quote, urlsplit

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000
PAGE_SIZE = 45
COUNT_COPY_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")


def format_remarks(brand, meta):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    CARD_LI_RE = re.compile(r"<li[^>]*>([\s\S]*?)</li>", re.I)
    EP_A_RE = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "毒舌影视"
        self.siteUrl = "https://m.xnhrsb.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "毒舌影视"
        self.posterRatio = 0.75
        self.pageSize = PAGE_SIZE
        self.ua = "Mozilla/5.0 (Linux; Android 10; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Mobile Safari/537.36"
        self.options = {}
        self.sorts = [
            ("", "全部"),
            ("time", "按时间"),
            ("hits", "按人气"),
            ("score", "按评分")
        ]
        self.classes = [
            {"type_id": "1", "type_name": "电影"},
            {"type_id": "2", "type_name": "电视剧"},
            {"type_id": "3", "type_name": "综艺"},
            {"type_id": "4", "type_name": "动漫"},
            {"type_id": "5", "type_name": "短剧"},
            {"type_id": "duoban", "type_name": "豆瓣Top250"}
        ]
        self.filter_defs = {
            "1": [
                ("class", "影片类型", [
                    "", "喜剧", "爱情", "恐怖", "动作", "科幻", "剧情",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    "战争", "警匪", "犯罪", "动画", "奇幻", "武侠", "冒险",
                    "枪战", "悬疑", "惊悚", "经典", "青春", "文艺", "微电影",
                    "古装", "历史", "运动", "农村", "儿童", "网络电影"
                ]),
                ("area", "地区", [
                    "", "大陆", "香港", "台湾", "美国", "法国", "英国",
                    "日本", "韩国", "德国", "泰国", "印度", "意大利",
                    "西班牙", "加拿大", "其他"
                ]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "法语", "德语", "其它"])
            ],
            "2": [
                ("class", "影片类型", ["", "古装", "战争", "青春偶像", "喜剧", "家庭", "犯罪", "动作", "奇幻", "剧情", "历史", "经典", "乡村", "情景", "商战", "网剧", "其他"]),
                ("area", "地区", ["", "内地", "韩国", "香港", "台湾", "日本", "美国", "泰国", "英国", "新加坡", "其他"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "3": [
                ("class", "影片类型", ["", "选秀", "情感", "访谈", "播报", "旅游", "音乐", "美食", "纪实", "曲艺", "生活", "游戏互动", "财经", "求职"]),
                ("area", "地区", ["", "内地", "港台", "日韩", "欧美"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "4": [
                ("class", "影片类型", [
                    "", "情感", "科幻", "热血", "推理", "搞笑", "冒险",
                    "萝莉", "校园", "动作", "机战", "运动", "战争", "少年",
                    "少女", "社会", "原创", "亲子", "益智", "励志", "其他"
                ]),
                ("area", "地区", ["", "国产", "日本", "欧美", "其他"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "5": [
                ("class", "影片类型", ["", "短剧"]),
                ("area", "地区", ["", "大陆"]),
                ("lang", "语言", ["", "国语"])
            ],
            "duoban": [
                ("class", "影片类型", ["", "动作片", "喜剧片", "爱情片", "科幻片", "恐怖片", "剧情片", "战争片", "纪录片", "悬疑片", "犯罪片"])
            ]
        }

    def init(self, extend=""):
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif isinstance(extend, str):
            text = extend.strip()
            if text.startswith("http"):
                options = {"host": text}
            elif text:
                try:
                    parsed = json.loads(text)
                except Exception:
                    parsed = {}
                options = parsed if isinstance(parsed, dict) else {}
        self.options = options
        host = str(options.get("host") or "").strip().rstrip("/")
        if host.startswith("http"):
            self.siteUrl = host
        return None

    def _decode(self, raw, headers):
        if isinstance(raw, str):
            return raw
        data = bytes(raw or b"")
        encoding = ""
        if isinstance(headers, dict):
            for key, value in headers.items():
                if str(key).lower() == "content-encoding":
                    encoding = str(value or "").lower()
                    break
        if data[:2] == b"\x1f\x8b" or "gzip" in encoding:
            try:
                data = gzip.decompress(data)
            except Exception:
                pass
        elif "deflate" in encoding:
            try:
                data = zlib.decompress(data)
            except Exception:
                try:
                    data = zlib.decompress(data, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return data.decode("utf-8", "ignore")

    def _request_raw(self, url, extra_headers=None, post_data=None):
        headers = {
            "User-Agent": self.ua,
            "Referer": self.siteUrl + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }
        if extra_headers:
            headers.update(extra_headers)
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True
        }
        if post_data is not None:
            options["method"] = "POST"
            options["body"] = post_data
        resp = self._req(url, options)
        if resp is not None:
            return resp
        if url.startswith("https://"):
            fallback = "http://" + url[8:]
            resp = self._req(fallback, options)
            if resp is not None:
                return resp
        return 0, ""

    def _req(self, url, options):
        try:
            resp = self.net.req(url, options)
        except Exception:
            return None
        if not isinstance(resp, dict) or resp.get("error"):
            return None
        code = int(resp.get("code") or 0)
        text = self._decode(resp.get("content"), resp.get("headers"))
        return code, text

    def _solve_pow(self, challenge, difficulty):
        try:
            diff = int(difficulty)
        except Exception:
            diff = 4
        target = "0" * diff
        for nonce in range(200000):
            digest = hashlib.sha256((str(challenge) + str(nonce)).encode("utf-8")).hexdigest()
            if digest.startswith(target):
                return nonce, digest
        return None, None

    def _fetch(self, target_url):
        full = target_url
        if not full.startswith("http"):
            full = self.siteUrl + "/" + full.lstrip("/")
        status, html = self._request_raw(full)
        if status == 408 or "Bot detection" in html or "安全绿色" in html:
            self._request_raw(self.siteUrl + "/")
            _s, init_text = self._request_raw(self.siteUrl + "/__xcdn/captcha/api/init")
            try:
                init_data = json.loads(init_text or "{}")
            except Exception:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                init_data = {}
            challenge = init_data.get("challenge") or ""
            difficulty = init_data.get("difficulty") or 4
            if challenge:
                nonce, digest = self._solve_pow(challenge, difficulty)
                if nonce is not None:
                    verify_headers = {
                        "Content-Type": "application/json;charset=UTF-8",
                        "X-CDN-VERIFY-NONCE": str(nonce),
                        "X-CDN-VERIFY-RESULT": digest
                    }
                    verify_body = json.dumps({
                        "challenge": challenge,
                        "nonce": nonce
                    })
                    self._request_raw(self.siteUrl + "/__xcdn/captcha/api/verify", verify_headers, verify_body)
                    _status2, html = self._request_raw(full)
        return html or ""

    def _clean(self, text):
        if not text:
            return ""
        value = str(text)
        value = re.sub(r"<[^>]+>", " ", value)
        value = value.replace("&nbsp;", " ")
        value = value.replace("&amp;", "&")
        value = value.replace("&quot;", '"')
        value = value.replace("&#39;", "'")
        value = value.replace("&lt;", "<")
        value = value.replace("&gt;", ">")
        return re.sub(r"\s+", " ", value).strip()

    def _count_copy(self, text):
        value = str(text or "")
        return "解析汇聚" in value or bool(COUNT_COPY_RE.search(value))

    def _banned(self, text):
        value = str(text or "")
        return "导演" in value or self._count_copy(value)

    def _clean_desc(self, raw):
        if not raw:
            return ""
        text = str(raw)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        kept = []
        for line in text.splitlines():
            clean_line = self._clean(line)
            if not clean_line:
                continue
            if self._banned(clean_line):
                continue
            kept.append(clean_line)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if not joined or self._banned(joined):
            return ""
        if joined in ("暂无剧情简介", "暂无简介", "无简介", "暂无"):
            return ""
        return joined

    def _summary_field(self, value):
        field = self._clean(value)
        field = field.replace("导演", "导·演")
        return field

    def _structured_body(self, parts):
        cleaned = []
        for part in parts:
            field = self._summary_field(part)
            if not field:
                continue
            if self._count_copy(field):
                continue
            cleaned.append(field)
        while cleaned:
            line = " · ".join(cleaned)
            if not self._banned(line):
                return line
            cleaned.pop()
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary(self, desc, parts):
        lines = self._brand_block()
        body = self._clean_desc(desc)
        if not body:
            body = self._structured_body(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _format_pic(self, raw_pic):
        if not raw_pic:
            return ""
        clean = str(raw_pic).strip().replace("&amp;", "&")
        if clean.startswith("//"):
            return "https:" + clean
        if clean.startswith("/"):
            return self.siteUrl + clean
        if not clean.startswith("http"):
            return self.siteUrl + "/" + clean
        return clean

    def _parse_cards(self, html_text):
        items = []
        main = str(html_text or "")
        if '<div class="mrb"' in main:
            main = main.split('<div class="mrb"', 1)[1]
            if '<div class="page"' in main:
                main = main.split('<div class="page"', 1)[0]
        seen = set()
        for block in self.CARD_LI_RE.findall(main):
            hm = re.search(r'<a[^>]+href=["\']([^"\']+)["\']', block, re.I)
            pm = re.search(r'<img[^>]+(?:data-original|src)=["\']([^"\']+)["\']', block, re.I)
            nm = re.search(r'<(?:span|h3|h2|p)[^>]*class=["\'](?:dytit|name|title)["\'][^>]*>([\s\S]*?)</', block, re.I)
            if not (hm and pm and nm):
                continue
            raw_href = hm.group(1).strip()
            if raw_href in ("/", "#", self.siteUrl, self.siteUrl + "/") or "dsshiyisw" in raw_href or "javascript" in raw_href:
                continue
            title = self._clean(nm.group(1))
            if not title or title == "未命名视频":
                continue
            if raw_href in seen:
                continue
            seen.add(raw_href)
            remark = ""
            rm = re.search(r'<span[^>]*class=["\']hdinfo["\'][^>]*>([\s\S]*?)</span>', block, re.I)
            if rm:
                remark = re.sub(r"[\r\n\t]+", " ", self._clean(rm.group(1))).strip()
            items.append({
                "vod_id": raw_href,
                "vod_name": title,
                "vod_pic": self._format_pic(pm.group(1).strip()),
                "vod_remarks": format_remarks(self.brandName, remark),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return items

    def _max_page(self, html_text, tid):
        pattern = r"/dsshiyisw/" + re.escape(str(tid)) + r"--------(\d+)---"
        pages = [int(value) for value in re.findall(pattern, str(html_text or ""))]
        return max(pages) if pages else 0

    def _filter_rows(self, tid):
        rows = []
        defs = self.filter_defs.get(tid) or []
        by_key = {}
        for key, label, values in defs:
            by_key[key] = (label, values)
        order = ["class", "year", "area", "lang", "letter", "by"]
        for key in order:
            if key == "year":
                if tid == "duoban":
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    continue
                if tid == "5":
                    years = ["", "2026", "2025", "2024", "2023", "2022"]
                else:
                    years = [""] + [str(y) for y in range(2026, 2003, -1)]
                value = []
                for year in years:
                    value.append({
                        "n": year if year else "全部",
                        "v": year
                    })
                rows.append({
                    "key": "year",
                    "name": "年份",
                    "init": years[0],
                    "value": value
                })
            elif key == "letter":
                if tid == "duoban":
                    continue
                letters = [""] + [chr(c) for c in range(65, 91)] + ["0-9"]
                value = []
                for letter in letters:
                    label = letter if letter else "全部"
                    if letter == "0-9":
                        label = "0~9"
                    value.append({
                        "n": label,
                        "v": letter
                    })
                rows.append({
                    "key": "letter",
                    "name": "字母",
                    "init": letters[0],
                    "value": value
                })
            elif key == "by":
                if tid == "duoban":
                    continue
                value = []
                for sort_value, sort_name in self.sorts:
                    value.append({
                        "n": sort_name,
                        "v": sort_value
                    })
                rows.append({
                    "key": "by",
                    "name": "排序",
                    "init": self.sorts[0][0],
                    "value": value
                })
            elif key in by_key:
                label, values = by_key[key]
                value = []
                for option in values:
                    value.append({
                        "n": option if option else "全部",
                        "v": option
                    })
                rows.append({
                    "key": key,
                    "name": label,
                    "init": values[0],
                    "value": value
                })
        return rows

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _page_result(self, items, page, pagecount):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.pageSize,
                "total": 0
            }
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": self.pageSize,
            "total": 0
        }

    def homeContent(self, filter):
        result = {"class": [dict(item) for item in self.classes]}
        if filter:
            filters = {}
            for item in self.classes:
                filters[item["type_id"]] = self._filter_rows(item["type_id"])
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/dsshiyisw/1-----------.html")
        return {"list": self._parse_cards(html_text)}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "1")
        ext = extend if isinstance(extend, dict) else {}

        def enc(value):
            text = str(value or "")
            return quote(text, safe="") if text else ""

        parts = [
            cid,
            enc(ext.get("area")),
            enc(ext.get("by")),
            enc(ext.get("class")),
            enc(ext.get("lang")),
            enc(ext.get("letter")),
            "",
            "",
            str(page) if page > 1 else "",
            "",
            "",
            enc(ext.get("year"))
        ]
        url = self.siteUrl + "/dsshiyisw/" + "-".join(parts) + ".html"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        max_page = self._max_page(html_text, cid)
        if max_page > 0:
            pagecount = max_page if max_page >= page else page
        else:
            pagecount = page + 1 if len(items) >= self.pageSize else page
        return self._page_result(items, page, pagecount)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page, 1)
        url = self.siteUrl + "/dsshiyisc/" + quote(keyword, safe="") + "----------" + str(page) + "---.html"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        nav_pages = [int(value) for value in re.findall(r"/dsshiyisc/[^\"']*----------(\d+)---", html_text)]
        if nav_pages:
            max_page = max(nav_pages)
            pagecount = max_page if max_page >= page else page
        else:
            pagecount = page + 1 if len(items) >= self.pageSize else page
        return self._page_result(items, page, pagecount)

    def _related_names(self, html_text, self_href):
        names = []
        anchor = html_text.find("猜您还喜欢以下电影")
        if anchor < 0:
            anchor = html_text.find("cai_list")
        if anchor < 0:
            return names
        segment = html_text[anchor:]
        for match in re.finditer(r'<a[^>]+href=["\'](/dsshiyidt/\d+\.html)["\'][^>]*>([\s\S]*?)</a>', segment, re.I):
            href = match.group(1)
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if href == self_href:
                continue
            title = self._clean(match.group(2))
            if not title:
                img = re.search(r'alt=["\']([^"\']+)["\']', match.group(2), re.I)
                title = self._clean(img.group(1)) if img else ""
            if title and title not in names:
                names.append(title)
            if len(names) >= 6:
                break
        if len(names) < 6:
            for match in re.finditer(r'<h3[^>]*class=["\']dytit["\'][^>]*>\s*<a[^>]+href=["\'](/dsshiyidt/\d+\.html)["\'][^>]*>([^<]+)</a>', segment, re.I):
                if match.group(1) == self_href:
                    continue
                title = self._clean(match.group(2))
                if title and title not in names:
                    names.append(title)
                if len(names) >= 6:
                    break
        return names

    def _detail(self, video_id):
        item_id = str(video_id or "").strip()
        if not item_id:
            raise ValueError("empty video id")
        target = item_id
        if not target.startswith("http"):
            target = self.siteUrl + "/" + target.lstrip("/")
        html_text = self._fetch(target)
        if not html_text:
            raise RuntimeError("detail fetch failed")
        h1 = re.search(r"<h1>([\s\S]*?)</h1>", html_text, re.I)
        title = self._clean(h1.group(1)) if h1 else ""
        pic = ""
        pm = re.search(r'<div[^>]*class=["\']dyimg[^\"\']*["\'][^>]*>[\s\S]*?<img[^>]+src=["\']([^"\']+)["\']', html_text, re.I)
        if pm:
            pic = self._format_pic(pm.group(1).strip())
        desc = ""
        dm = re.search(r'<div[^>]*class=["\']yp_context["\'][^>]*>([\s\S]*?)</div>', html_text, re.I)
        if dm:
            desc = dm.group(1)
        boxes = re.findall(r'<div[^>]*class=["\']mi_paly_box["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>', html_text, re.I)
        if not boxes:
            boxes = re.findall(r'<div[^>]*class=["\']mi_paly_box["\'][^>]*>([\s\S]*?)(?=<div[^>]*class=["\']mi_paly_box["\']|$)', html_text, re.I)
        if not title and not boxes:
            raise ValueError("未找到该视频")
        if not title:
            title = "高清正片"
        froms = []
        play_urls = []
        for b, box in enumerate(boxes):
            tm = re.search(r'<div[^>]*class=["\']ypxingq_t["\'][^>]*>([\s\S]*?)</div>', box, re.I)
            raw_line = self._clean(tm.group(1)) if tm else ""
            clean_line = raw_line.replace("-在线播放", "").strip() or ("线路 " + str(b + 1))
            eps = []
            ep_idx = 1
            for am in self.EP_A_RE.finditer(box):
                href = am.group(1).strip()
                ep_text = self._clean(am.group(2))
                if "app2.zstv47" in href or "APP" in ep_text or "下载" in ep_text:
                    continue
                if "/dsshiyipy/" not in href and "play" not in href:
                    continue
                full_href = href if href.startswith("http") else self.siteUrl + "/" + href.lstrip("/")
                ep_name = (ep_text or ("第 " + str(ep_idx) + " 集")).replace("$", "").replace("#", "").strip() or ("第 " + str(ep_idx) + " 集")
                value = json.dumps({"playUrl": full_href}, ensure_ascii=False)
                eps.append(ep_name + "$" + value)
                ep_idx += 1
            if eps:
                froms.append("🦋 " + clean_line)
                play_urls.append("#".join(eps))
        if not froms:
            froms = ["🦋 蝴蝶专线"]
            play_urls = ["正片$" + json.dumps({"playUrl": target}, ensure_ascii=False)]
        self_href = item_id if item_id.startswith("/") else "/" + item_id.lstrip("/")
        related_names = self._related_names(html_text, self_href)
        number = item_id
        number_match = re.search(r"(\d+)", item_id)
        if number_match:
            number = number_match.group(1)
        parts = ["标题：%s" % title]
        parts.append("片源：%s" % self.lineName)
        parts.append("编号：%s" % number)
        if related_names:
            parts.append("相关推荐：%s" % "、".join(related_names[:6]))
        vod = {
            "vod_id": item_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, ""),
            "vod_content": self._summary(desc, parts),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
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

    def _format_for(self, url):
        path = urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return ""
        return "hls"

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_url = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_url = str(data.get("playUrl") or "").strip()
        except Exception:
            pass
        if not play_url:
            play_url = str(id or "").strip()
        if not play_url.startswith("http"):
            play_url = self.siteUrl + "/" + play_url.lstrip("/")
        html_text = self._fetch(play_url)
        headers = {
            "User-Agent": self.ua,
            "Referer": play_url
        }
        target_media = ""
        scope = html_text
        anchor = html_text.find("player_aaaa")
        if anchor >= 0:
            scope = html_text[anchor:]
        um = re.search(r'"url"\s*:\s*"([^"]+)"', scope)
        if not um and scope is not html_text:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            um = re.search(r'"url"\s*:\s*"([^"]+)"', html_text)
        if um:
            raw_target = um.group(1).replace("\\/", "/")
            if ".m3u8" in raw_target or ".mp4" in raw_target:
                target_media = raw_target
        if target_media and target_media.startswith("http"):
            result = {
                "parse": 0,
                "playUrl": "",
                "url": target_media,
                "header": headers
            }
            media_format = self._format_for(target_media)
            if media_format:
                result["format"] = media_format
            return result
        im = re.search(r'<iframe[^>]+src=["\']([^"\']+)["\']', html_text, re.I)
        if im:
            cand = im.group(1).strip()
            if cand.startswith("//"):
                cand = "https:" + cand
            elif cand.startswith("/"):
                cand = self.siteUrl + cand
            return {
                "parse": 1,
                "playUrl": "",
                "url": cand,
                "header": headers
            }
        return {
            "parse": 1,
            "playUrl": "",
            "url": play_url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.siteUrl + "/"
            }
        }

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".mpd"))

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        self.options = {}
        return None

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
