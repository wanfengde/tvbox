# 咪咕音乐 FongMi 爬虫 v1.1.2（Roman，2026-12-04）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import json
import random
import re
import time
from urllib.parse import quote, unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

DEFAULT_HOST = "https://app.c.nf.migu.cn"
MG_CMU = "https://c.musicapp.migu.cn"
MG_IMG = "https://d.musicapp.migu.cn"
MG_WEB = "https://music.migu.cn/"
MG_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
MG_UA_M = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
DECODE_KEY = "Jk8qzuePiJ1qE3mDYhLQ3T73DtDoAhLP"
TIERS = [
    ("ZQ", "臻品 24bit"),
    ("SQ", "无损"),
    ("HQ", "高品质"),
    ("PQ", "标准"),
]
TIER_ORDER = [
    "ZQ",
    "SQ",
    "HQ",
    "PQ",
]
TIER_BY_NAME = {
    "臻品 24bit": "ZQ",
    "无损": "SQ",
    "高品质": "HQ",
    "标准": "PQ",
}
TONE_PATH = {
    "PQ": ("标清高清/MP3_128_16_Stero", ".mp3"),
    "HQ": ("标清高清/MP3_320_16_Stero", ".mp3"),
    "SQ": ("歌曲下载/flac", ".flac"),
    "ZQ": ("歌曲下载/flac_24bit", ".flac"),
}
CHARTS_SNAPSHOT = [
    ("83048887", "全网热歌榜"),
    ("83049014", "抖音热歌榜"),
    ("83048867", "免费热歌榜"),
    ("83049056", "收藏人气榜"),
    ("76557745", "会员臻爱榜"),
    ("83176390", "国风热歌榜"),
    ("27553319", "新歌榜"),
    ("27186466", "热歌榜"),
    ("27553408", "原创榜"),
]
TAGS_SNAPSHOT = [
    ("1003449963", "精选"),
    ("1003449976", "官方"),
    ("1000001675", "国风"),
    ("1003449727", "厂牌"),
    ("1003449975", "达人"),
    ("1000001672", "流行"),
    ("1000001635", "经典老歌"),
    ("1000001795", "伤感"),
    ("1001076080", "电影"),
]
RANK_PAGE_SIZE = 50
SEARCH_PAGE_SIZE = 20
PLAZA_RAW_PAGE_SIZE = 31
NO_SOURCE_TEXT = "未找到可播放歌曲"
REGION_TEXT = "咪咕说这首歌受版权地区限制，当前网络所在地播不了（国内网络下可正常播）"
MEDIA_SUFFIXES = [
    ".m3u8",
    ".mp4",
    ".flv",
    ".ts",
    ".mkv",
    ".webm",
    ".mov",
    ".mpd",
    ".mp3",
    ".m4a",
    ".aac",
    ".ogg",
    ".flac",
    ".wav",
]


def _env(obj):
    return json.dumps(obj, ensure_ascii=False)


def _parse_env(raw):
    if isinstance(raw, str) and raw.startswith("{"):
        try:
            obj = json.loads(raw)
        except Exception:
            return None
        if isinstance(obj, dict):
            return obj
    return None


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _pick_img(*vals):
    for v in vals:
        if isinstance(v, str) and v:
            if v.startswith("http:"):
                return "https:" + v[5:]
            if v.startswith("//"):
                return "https:" + v
            if v.startswith("/"):
                return MG_IMG + v
            return v
    return ""


def _artists(lst, single):
    names = []
    if isinstance(lst, list):
        for a in lst:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            if a is None:
                continue
            n = a if isinstance(a, str) else (a.get("name") or a.get("singerName") or "") if isinstance(a, dict) else ""
            if n:
                names.append(str(n))
    if not names and single:
        names.append(str(single))
    return "、".join(names)


def _tags_have_vip(tags):
    if not isinstance(tags, list):
        return False
    for t in tags:
        if str(t).lower() == "vip":
            return True
    return False


def _formats(raw_list):
    seen = {}
    vip_seen = {}
    free_seen = {}
    pq_vip = False
    if isinstance(raw_list, list):
        for f in raw_list:
            if not isinstance(f, dict):
                continue
            ft = str(f.get("formatType") or "").upper()
            if ft.startswith("ZQ"):
                ft = "ZQ"
            if ft not in TIER_ORDER:
                continue
            seen[ft] = True
            vip = (
                _tags_have_vip(f.get("showTags"))
                or _tags_have_vip(f.get("showTag"))
                or _tags_have_vip(f.get("showTagsNew"))
                or _tags_have_vip(f.get("showTagNew"))
            )
            if vip:
                vip_seen[ft] = True
            else:
                free_seen[ft] = True
            if ft == "PQ" and vip:
                pq_vip = True
    return {
        "fmts": [t for t in TIER_ORDER if seen.get(t)],
        "pqVip": pq_vip,
        "vipFmts": [t for t in TIER_ORDER if seen.get(t) and vip_seen.get(t) and not free_seen.get(t)],
    }


def _is_vip_only(song):
    if not song or not song.get("fmts"):
        return False
    vf = song.get("vipFmts")
    if not isinstance(vf, list):
        vf = song["fmts"] if song.get("pqVip") else []
    for t in song["fmts"]:
        if t not in vf:
            return False
    return True


def _visible_entries(songs, page):
    out = []
    lst = songs if isinstance(songs, list) else []
    for i, s in enumerate(lst):
        if not _is_vip_only(s):
            out.append({
                "song": s,
                "page": page,
                "idx": i,
            })
    return out


def _norm_full(r):
    if not isinstance(r, dict):
        return None
    cid = str(r.get("contentId") or "")
    if not cid:
        return None
    raw_fmts = r.get("audioFormats")
    if raw_fmts is None:
        raw_fmts = r.get("newRateFormats")
    fmt = _formats(raw_fmts)
    pic = _pick_img(r.get("img3"), r.get("img2"), r.get("img1"))
    if not pic and isinstance(r.get("albumImgs"), list) and r["albumImgs"]:
        srt = sorted(
            r["albumImgs"],
            key=lambda a: str((a or {}).get("imgSizeType") or "") if isinstance(a, dict) else "",
            reverse=True,
        )
        if srt and isinstance(srt[0], dict):
            pic = _pick_img(srt[0].get("img"))
    if not pic and isinstance(r.get("imgItems"), list) and r["imgItems"]:
        last = r["imgItems"][-1]
        if isinstance(last, dict):
            pic = _pick_img(last.get("img"))
    dur = r.get("duration")
    singer_list = r.get("singerList")
    if singer_list is None:
        singer_list = r.get("artists")
    if singer_list is None:
        singer_list = r.get("singers")
    return {
        "cid": cid,
        "cp": str(r.get("copyrightId") or r.get("ringCopyrightId") or ""),
        "sid": str(r.get("songId") or r.get("id") or ""),
        "name": str(r.get("songName") or r.get("name") or cid),
        "artist": _artists(singer_list, r.get("singer")),
        "album": str(r.get("album") or r.get("albumName") or ""),
        "pic": pic,
        "dur": dur if _is_num(dur) else 0,
        "fmts": fmt["fmts"],
        "pqVip": fmt["pqVip"],
        "vipFmts": fmt["vipFmts"],
        "lrc": str(r.get("lrcUrl") or r.get("lyricUrl") or ""),
        "mrc": str(r.get("mrcUrl") or ""),
    }


def _norm_rank(it):
    if not isinstance(it, dict):
        return None
    cid = str(it.get("resId") or "")
    if not cid:
        return None
    inner = None
    sd = it.get("songData")
    if isinstance(sd, str) and sd:
        try:
            inner = json.loads(sd)
        except Exception:
            inner = None
    if isinstance(inner, dict):
        inner = dict(inner)
        if not inner.get("contentId"):
            inner["contentId"] = cid
        if not inner.get("copyrightId"):
            inner["copyrightId"] = it.get("copyrightId") or ""
        if not inner.get("songId"):
            inner["songId"] = it.get("songId") or ""
        song = _norm_full(inner)
        if song:
            if not song["pic"]:
                song["pic"] = _pick_img(it.get("img"))
            if not song["name"] or song["name"] == cid:
                song["name"] = str(it.get("txt") or song["name"])
            if not song["artist"]:
                song["artist"] = str(it.get("txt2") or "")
            if not song["album"]:
                song["album"] = str(it.get("txt3") or "")
            return song
    seen = {}
    if isinstance(it.get("qualities"), list):
        for q in it["qualities"]:
            s = str(q).lower()
            if s == "pq":
                seen["PQ"] = True
            elif s == "hq":
                seen["HQ"] = True
            elif s in ("asq", "isq"):
                seen["SQ"] = True
            elif s in ("azq24", "izq24"):
                seen["ZQ"] = True
    rank_fmts = [t for t in TIER_ORDER if seen.get(t)]
    rank_pq_vip = str(it.get("vip") or "") == "1"
    return {
        "cid": cid,
        "cp": str(it.get("copyrightId") or ""),
        "sid": str(it.get("songId") or ""),
        "name": str(it.get("txt") or cid),
        "artist": str(it.get("txt2") or ""),
        "album": str(it.get("txt3") or ""),
        "pic": _pick_img(it.get("img")),
        "dur": 0,
        "fmts": rank_fmts,
        "pqVip": rank_pq_vip,
        "vipFmts": list(rank_fmts) if rank_pq_vip else [],
        "lrc": "",
        "mrc": "",
    }


def _norm_search_all(it):
    if not isinstance(it, dict):
        return None
    cid = str(it.get("contentId") or "")
    if not cid:
        return None
    pic = ""
    if isinstance(it.get("imgItems"), list) and it["imgItems"]:
        last = it["imgItems"][-1]
        if isinstance(last, dict):
            pic = _pick_img(last.get("img"))
    fmt = _formats(it.get("tones"))
    album = ""
    if isinstance(it.get("albums"), list) and it["albums"]:
        first = it["albums"][0]
        if isinstance(first, dict):
            album = str(first.get("albumName") or first.get("name") or "")
    if not album:
        album = str(it.get("album") or "")
    singer_list = it.get("singers")
    if singer_list is None:
        singer_list = it.get("singerList")
    return {
        "cid": cid,
        "cp": str(it.get("copyrightId") or ""),
        "sid": str(it.get("id") or ""),
        "name": str(it.get("songName") or it.get("name") or cid),
        "artist": _artists(singer_list, None),
        "album": album,
        "pic": pic,
        "dur": 0,
        "fmts": fmt["fmts"] if fmt["fmts"] else list(TIER_ORDER),
        "pqVip": fmt["pqVip"],
        "vipFmts": fmt["vipFmts"],
        "lrc": str(it.get("lyricUrl") or it.get("lrcUrl") or ""),
        "mrc": "",
    }


def _marks(song):
    marks = []
    if song.get("pqVip"):
        marks.append("付费")
    fmts = song.get("fmts") or []
    top = fmts[0] if fmts else ""
    if top == "ZQ":
        marks.append("24bit")
    elif top == "SQ":
        marks.append("无损")
    elif top == "HQ":
        marks.append("320k")
    return marks


def _song_tail(song):
    artist = song.get("artist") or ""
    album = song.get("album") or ""
    if album:
        return (artist + " · " + album) if artist else album
    return artist


def _song_card(song, ctx=None):
    ref = {
        "cid": song["cid"],
        "cp": song["cp"],
        "sid": song["sid"],
        "name": song["name"],
        "artist": song["artist"],
        "album": song["album"],
        "pic": song["pic"],
        "dur": song.get("dur") or 0,
        "fmts": song.get("fmts") or [],
        "pqVip": bool(song.get("pqVip")),
        "lrc": song.get("lrc") or "",
        "mrc": song.get("mrc") or "",
    }
    if ctx:
        if ctx.get("src"):
            ref["src"] = ctx["src"]
        if ctx.get("srcId") is not None:
            ref["srcId"] = str(ctx["srcId"])
        if ctx.get("kw"):
            ref["kw"] = ctx["kw"]
        if ctx.get("page"):
            ref["page"] = ctx["page"]
        if isinstance(ctx.get("idx"), int) and not isinstance(ctx.get("idx"), bool):
            ref["idx"] = ctx["idx"]
    parts = _marks(song)
    tail = _song_tail(song)
    if tail:
        parts.append(tail)
    return {
        "vod_id": _env(ref),
        "vod_name": song["name"],
        "vod_pic": song["pic"],
        "vod_remarks": " · ".join(parts),
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    }


def _playlist_card(pid, pname, title, pic, remarks):
    ref = {
        "pid": str(pid),
        "pname": pname or "",
        "ppic": pic or "",
    }
    return {
        "vod_id": _env(ref),
        "vod_name": title or "歌单",
        "vod_pic": pic or "",
        "vod_remarks": remarks or "",
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    }


def _hint_card(title, msg):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
    return {
        "vod_id": _env({
            "hint": msg,
        }),
        "vod_name": title,
        "vod_pic": "",
        "vod_remarks": msg,
        "style": {
            "type": "rect",
            "ratio": 1.0,
        },
    }


def _page_form(page, cards, raw_n, raw_limit):
    if raw_n <= 0:
        return {
            "page": page,
            "pagecount": 1,
            "limit": raw_limit,
            "total": 0,
            "list": [],
        }
    total = (page - 1) * raw_limit + raw_n
    if raw_n >= raw_limit:
        pagecount = page + 1
    else:
        pagecount = page
    return {
        "page": page,
        "pagecount": pagecount,
        "limit": raw_limit,
        "total": total,
        "list": cards,
    }


def _source_text():
    names = []
    for tier_id, tier_name in TIERS:
        names.append(tier_name)
    return "片源：" + "/".join(names)


def _to_page(pg):
    try:
        p = int(pg)
    except Exception:
        p = 1
    return p if p >= 1 else 1


def _sanitize_ep_name(name):
    return str(name).replace("$", "_").replace("#", "_")


def _fold_name(name):
    return re.sub(r"\s+", " ", str(name or "")).strip()


def _sanitize_element(text):
    folded = re.sub(r"\s+", " ", str(text or "")).strip()
    return folded.replace("导演", "导·演")


def _is_banned_body(text):
    if "\r" in text or "\n" in text:
        return True
    if "导演" in text:
        return True
    if "已为您解析汇聚" in text or "专线直连" in text:
        return True
    if "━" in text:
        return True
    if re.search(r"共\s*\d+\s*(集|首|期|部|曲)", text):
        return True
    return False


def _media_format(url):
    path = str(url or "")
    for sep in ("?", "#"):
        i = path.find(sep)
        if i >= 0:
            path = path[:i]
    low = path.lower()
    for suf in MEDIA_SUFFIXES:
        if low.endswith(suf):
            return ""
    return "hls"


def _uuid():
    chars = "0123456789ABCDEF"
    out = ""
    for i in range(36):
        if i in (8, 13, 18, 23):
            out += "-"
            continue
        if i == 14:
            out += "4"
            continue
        v = random.randrange(16)
        out += chars[(v & 3) | 8 if i == 19 else v]
    return out


def _decrypt_bytes(raw):
    if not raw or len(raw) < 5 or raw[0] != 171 or raw[1] != 205 or raw[2] != 1:
        raise Exception("取链回包格式异常")
    r = raw[3]
    out = bytes((raw[i + 4] + r - ord(DECODE_KEY[i % len(DECODE_KEY)])) & 255 for i in range(len(raw) - 4))
    return json.loads(out.decode("utf-8", "ignore"))


def _listen_outcome(d):
    if not isinstance(d, dict):
        raise Exception("取链返回无效")
    code = d.get("code")
    if code != "000000":
        return {
            "err": "接口错误 code=" + ("undefined" if code is None else str(code)),
        }
    data = d.get("data")
    if not isinstance(data, dict):
        data = {}
    if data.get("url"):
        return {
            "url": str(data["url"]),
        }
    cc = str(data.get("cannotCode") or "")
    if cc == "440001":
        return {
            "err": "咪咕按地区限制这首歌的播放（版权方要求）",
            "region": True,
        }
    dlg = ""
    di = data.get("dialogInfo")
    if isinstance(di, dict) and di.get("text"):
        dlg = str(di["text"])
    if dlg:
        return {
            "err": dlg,
            "paid": True,
        }
    if cc:
        return {
            "err": "这首歌暂时不能播放（" + cc + "）",
            "paid": True,
        }
    return {
        "err": "没拿到播放地址",
    }


def _change_quality(url, target):
    t = TONE_PATH.get(target)
    if not t:
        return url
    base = str(url)
    qi = base.find("?")
    if qi >= 0:
        base = base[:qi]
    dec = base
    try:
        dec = unquote(base)
    except Exception:
        dec = base
    src = None
    for k in TIER_ORDER:
        if TONE_PATH[k][0] in dec:
            src = k
            break
    if not src or src == target:
        return base
    dec = dec.replace(TONE_PATH[src][0], t[0], 1)
    ext = TONE_PATH[src][1]
    if dec.endswith(ext):
        dec = dec[:len(dec) - len(ext)] + t[1]
    return quote(dec, safe=";/?:@&=+$,!*'()#")


def _is_trial_url(url):
    dec = str(url or "")
    try:
        dec = unquote(dec)
    except Exception:
        pass
    return "全曲试听" in dec


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.host = DEFAULT_HOST

    def init(self, extend=""):
        cfg = {}
        if isinstance(extend, dict):
            cfg = extend
        elif isinstance(extend, str) and extend:
            try:
                cfg = json.loads(extend)
            except Exception:
                cfg = {}
        custom = ""
        if isinstance(cfg, dict):
            custom = str(cfg.get("host", "") or "").strip()
        if custom and custom.startswith("http"):
            self.host = custom.rstrip("/")
        return None

    def destroy(self):
        return None

    def _mg_parse(self, resp):
        if not isinstance(resp, dict) or resp.get("error"):
            raise Exception("网络无响应")
        code = resp.get("code")
        if not isinstance(code, int) or isinstance(code, bool) or code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        try:
            d = json.loads(resp.get("content") or "")
        except Exception:
            raise Exception("接口返回无效")
        if not isinstance(d, dict):
            raise Exception("接口返回无效")
        biz = d.get("code")
        if biz is not None and str(biz) != "000000":
            raise Exception("接口错误 code=" + str(biz))
        return d

    def _mg_get(self, url, ua=None):
        try:
            resp = self.net.req(url, {
                "headers": {
                    "User-Agent": ua or MG_UA,
                },
                "timeout": 8000,
            })
        except Exception:
            raise Exception("网络无响应")
        return self._mg_parse(resp)

    def _mg_post_form(self, url, form):
        try:
            resp = self.net.req(url, {
                "method": "POST",
                "postType": "form",
                "data": form,
                "headers": {
                    "User-Agent": MG_UA_M,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                "timeout": 8000,
            })
        except Exception:
            raise Exception("网络无响应")
        return self._mg_parse(resp)

    def _resource_info(self, ids):
        ids = [i for i in ids if i]
        if not ids:
            return {}
        url = MG_CMU + "/MIGUM2.0/v1.0/content/resourceinfo.do?resourceType=2"
        d = self._mg_post_form(url, {
            "resourceId": "|".join(ids),
        })
        out = {}
        lst = d.get("resource")
        if isinstance(lst, list):
            for r in lst:
                s = _norm_full(r)
                if s:
                    out[s["cid"]] = s
        return out

    def _rank_page_with_raw(self, rank_id, page):
        url = self.host + "/bmw/rank/rank-info/v1.0?pageNo=" + str(page) + "&rankId=" + quote(str(rank_id), safe="")
        d = self._mg_get(url)
        data = d.get("data")
        lst = data.get("contents") if isinstance(data, dict) else None
        raw_n = len(lst) if isinstance(lst, list) else 0
        songs = []
        if isinstance(lst, list):
            for it in lst:
                s = _norm_rank(it)
                if s:
                    songs.append(s)
        return songs, raw_n

    def _rank_page(self, rank_id, page):
        songs, raw_n = self._rank_page_with_raw(rank_id, page)
        return songs

    def _playlists_by_tag_with_raw(self, tag_id, page):
        url = (
            self.host
            + "/MIGUM3.0/v1.0/template/musiclistplaza-listbytag?templateVersion=1&tagId="
            + quote(str(tag_id), safe="")
            + "&pageNumber="
            + str(page)
        )
        d = self._mg_get(url)
        data = d.get("data")
        cil = data.get("contentItemList") if isinstance(data, dict) else None
        item_list = cil.get("itemList") if isinstance(cil, dict) else None
        raw_n = len(item_list) if isinstance(item_list, list) else 0
        cards = []
        if isinstance(item_list, list):
            for it in item_list:
                if not isinstance(it, dict) or not it.get("actionUrl"):
                    continue
                m = re.search(r"song-list-info\?id=(\d+)", str(it.get("actionUrl")))
                if not m:
                    continue
                pid = m.group(1)
                title = str(it.get("title") or "歌单")
                pic = _pick_img(it.get("imageUrl"))
                parts = []
                if it.get("playNum"):
                    parts.append("播放 " + str(it.get("playNum")))
                if it.get("subTitle"):
                    parts.append(str(it.get("subTitle")))
                cards.append(_playlist_card(pid, str(it.get("title") or ""), title, pic, " · ".join(parts)))
        return cards, raw_n

    def _playlists_by_tag(self, tag_id, page):
        cards, raw_n = self._playlists_by_tag_with_raw(tag_id, page)
        return cards

    def _playlist_songs_url(self, pid, page):
        return (
            self.host
            + "/MIGUM3.0/resource/playlist/song/v2.0?pageNo="
            + str(page)
            + "&pageSize=100&playlistId="
            + quote(str(pid), safe="")
        )

    def _mg_batch(self, urls):
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        reqs = []
        for url in urls:
            reqs.append({
                "url": url,
                "options": {
                    "headers": {
                        "User-Agent": MG_UA,
                    },
                    "timeout": 8000,
                },
            })
        try:
            resps = self.net.batch(reqs, 4)
        except Exception:
            raise Exception("网络无响应")
        return resps

    def _fetch_playlist(self, pid, want_info):
        songs_url = self._playlist_songs_url(pid, 1)
        d = self._mg_get(songs_url)
        data = d.get("data")
        lst = data.get("songList") if isinstance(data, dict) else None
        if not isinstance(lst, list):
            d = self._mg_get(songs_url)
            data = d.get("data")
            lst = data.get("songList") if isinstance(data, dict) else None
            if not isinstance(lst, list):
                raise ValueError("歌单数据异常")
        songs = []
        for r in lst:
            s = _norm_full(r)
            if s:
                songs.append(s)
        total = data.get("totalCount") if isinstance(data, dict) else None
        total = total if _is_num(total) else 0
        pages = []
        have = len(songs)
        page = 2
        while page <= 3 and lst:
            if total and have >= total:
                break
            pages.append(page)
            have += 50
            page += 1
        batch_urls = [self._playlist_songs_url(pid, pg) for pg in pages]
        if want_info:
            batch_urls.append(self.host + "/resource/playlist/v2.0?playlistId=" + quote(str(pid), safe=""))
        info = {
            "name": "",
            "pic": "",
            "summary": "",
            "count": 0,
        }
        if batch_urls:
            resps = self._mg_batch(batch_urls)
            song_resps = resps
            if want_info:
                song_resps = resps[:-1]
                try:
                    d = self._mg_parse(resps[-1])
                    data = d.get("data")
                    if not isinstance(data, dict):
                        data = {}
                    img_item = data.get("imgItem")
                    pic = _pick_img(
                        img_item.get("img") if isinstance(img_item, dict) else None,
                        data.get("originalImgUrl"),
                    )
                    mc = data.get("musicNum")
                    info = {
                        "name": str(data.get("title") or ""),
                        "pic": pic,
                        "summary": str(data.get("summary") or ""),
                        "count": mc if _is_num(mc) else 0,
                    }
                except Exception:
                    pass
            for resp in song_resps:
                d = self._mg_parse(resp)
                data = d.get("data")
                lst = data.get("songList") if isinstance(data, dict) else None
                if not isinstance(lst, list) or not lst:
                    break
                for r in lst:
                    s = _norm_full(r)
                    if s:
                        songs.append(s)
                total = data.get("totalCount") if isinstance(data, dict) else None
                total = total if _is_num(total) else 0
                if total and len(songs) >= total:
                    break
        return songs, info

    def _playlist_songs(self, pid):
        songs, info = self._fetch_playlist(pid, False)
        return songs

    def _search_page_with_raw(self, kw, page):
        try:
            url = self.host + "/bmw/search/song/v1.0?pageNo=" + str(page) + "&text=" + quote(str(kw), safe="")
            d = self._mg_get(url)
            data = d.get("data")
            items = data.get("items") if isinstance(data, dict) else None
            raw_n = len(items) if isinstance(items, list) else 0
            songs = []
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict) and it.get("song"):
                        s = _norm_full(it.get("song"))
                        if s:
                            songs.append(s)
            if songs or page > 1:
                return songs, raw_n
            raise Exception("主路无结果")
        except Exception:
            sw_obj = {
                "song": 1,
                "album": 0,
                "singer": 0,
                "tagSong": 0,
                "mvSong": 0,
                "songlist": 0,
                "bestShow": 1,
            }
            sw = quote(json.dumps(sw_obj, separators=(",", ":")), safe="")
            url = (
                self.host
                + "/MIGUM2.0/v1.0/content/search_all.do?isCorrect=1&searchSwitch="
                + sw
                + "&sort=0&userId=0&pageSize=20&text="
                + quote(str(kw), safe="")
                + "&pageNo="
                + str(page)
            )
            d = self._mg_get(url, MG_UA_M)
            srd = d.get("songResultData")
            groups = srd.get("resultList") if isinstance(srd, dict) else None
            raw_n = 0
            songs = []
            if isinstance(groups, list):
                for g in groups:
                    arr = g if isinstance(g, list) else [g]
                    for it in arr:
                        if isinstance(it, dict):
                            raw_n += 1
                            s = _norm_search_all(it)
                            if s:
                                songs.append(s)
            return songs, raw_n

    def _search_page(self, kw, page):
        songs, raw_n = self._search_page_with_raw(kw, page)
        return songs

    def _queue_for(self, ref):
        try:
            src = ref.get("src")
            if src == "rank" and ref.get("srcId"):
                page = ref.get("page") or 1
                if not isinstance(page, int) or isinstance(page, bool):
                    page = 1
                songs = self._rank_page(ref["srcId"], page)
                idx = ref.get("idx")
                if songs and (not (isinstance(idx, int) and not isinstance(idx, bool)) or len(songs) - idx < 30):
                    try:
                        songs = songs + self._rank_page(ref["srcId"], page + 1)
                    except Exception:
                        pass
                return songs
            if src == "search" and ref.get("kw"):
                songs = []
                start = ref.get("page") or 1
                if not isinstance(start, int) or isinstance(start, bool):
                    start = 1
                for p in range(start, start + 3):
                    part = self._search_page(ref["kw"], p)
                    if not part:
                        break
                    songs = songs + part
                    if len(songs) >= 60:
                        break
                return songs
            if src == "pl" and ref.get("srcId"):
                return self._playlist_songs(ref["srcId"])
        except Exception:
            return None
        return None

    def _summary(self, real_body, elements):
        sep = ""
        for _ in range(28):
            sep += "━"
        body = ""
        if real_body:
            cleaned = _sanitize_element(real_body)[:80]
            if cleaned and not _is_banned_body(cleaned):
                body = cleaned
        if not body:
            parts = []
            for kind, text in (elements or []):
                value = _sanitize_element(text)
                if value and not _is_banned_body(value):
                    parts.append((kind, value))
            body = " · ".join(text for kind, text in parts)
            while body and _is_banned_body(body) and len(parts) > 1:
                parts.pop()
                body = " · ".join(text for kind, text in parts)
            if _is_banned_body(body):
                body = ""
        lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.host,
            sep,
        ]
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _sources(self, items, with_artist, first_title_only=False):
        froms = []
        urls = []
        for tier_id, tier_name in TIERS:
            eps = []
            for pos, s in enumerate(items):
                name = s["name"]
                if with_artist and s.get("artist") and not (first_title_only and pos == 0):
                    name = name + "\n" + s["artist"]
                name = _sanitize_ep_name(name)
                env = {
                    "cid": s["cid"],
                    "cp": s.get("cp") or "",
                    "level": tier_id,
                    "fmts": s.get("fmts") or [],
                    "pqVip": bool(s.get("pqVip")),
                }
                eps.append(name + "$" + _env(env))
            froms.append(tier_name)
            urls.append("#".join(eps))
        return "$$$".join(froms), "$$$".join(urls)

    def homeContent(self, filter):
        classes = [
            {
                "type_id": "mg:rank",
                "type_name": "排行榜",
            },
            {
                "type_id": "mg:plaza",
                "type_name": "歌单广场",
            },
        ]
        result = {
            "class": classes,
        }
        if filter:
            result["filters"] = {
                "mg:rank": [
                    {
                        "key": "rank",
                        "name": "榜单",
                        "init": CHARTS_SNAPSHOT[0][0],
                        "value": [
                            {
                                "n": name,
                                "v": cid,
                            }
                            for cid, name in CHARTS_SNAPSHOT
                        ],
                    },
                ],
                "mg:plaza": [
                    {
                        "key": "tag",
                        "name": "标签",
                        "init": TAGS_SNAPSHOT[0][0],
                        "value": [
                            {
                                "n": name,
                                "v": tid,
                            }
                            for tid, name in TAGS_SNAPSHOT
                        ],
                    },
                ],
            }
        return result

    def homeVideoContent(self):
        try:
            first = CHARTS_SNAPSHOT[0][0]
            entries = _visible_entries(self._rank_page(first, 1), 1)
            if not entries:
                try:
                    entries = _visible_entries(self._rank_page(first, 2), 2)
                except Exception:
                    entries = []
            cards = []
            for e in entries[:30]:
                cards.append(_song_card(e["song"], {
                    "src": "rank",
                    "srcId": first,
                    "page": e["page"],
                    "idx": e["idx"],
                }))
            return {
                "list": cards,
            }
        except Exception:
            return {
                "list": [],
            }

    def categoryContent(self, tid, pg, filter, extend):
        page = _to_page(pg)
        cid = str(tid or "")
        ext = extend if isinstance(extend, dict) else {}
        if cid == "mg:rank":
            f = ext.get("rank")
            if not (isinstance(f, str) and f):
                f = CHARTS_SNAPSHOT[0][0]
            try:
                entries = []
                raw_n = 0
                p = page
                for hop in range(4):
                    songs, raw_n = self._rank_page_with_raw(f, p)
                    entries.extend(_visible_entries(songs, p))
                    if entries or not songs:
                        break
                    p += 1
                cards = []
                for e in entries:
                    cards.append(_song_card(e["song"], {
                        "src": "rank",
                        "srcId": f,
                        "page": e["page"],
                        "idx": e["idx"],
                    }))
                return _page_form(page, cards, raw_n, RANK_PAGE_SIZE)
            except Exception as e:
                if page == 1:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                    msg = "这个榜单暂时拉不到，请稍后再试。（" + str(e)[:60] + "）"
                    return _page_form(page, [_hint_card("榜单加载失败", msg)], 1, RANK_PAGE_SIZE)
                return _page_form(page, [], 0, RANK_PAGE_SIZE)
        if cid == "mg:plaza":
            f = ext.get("tag")
            if not (isinstance(f, str) and f):
                f = TAGS_SNAPSHOT[0][0]
            try:
                cards, raw_n = self._playlists_by_tag_with_raw(f, page)
                return _page_form(page, cards, raw_n, PLAZA_RAW_PAGE_SIZE)
            except Exception as e:
                if page == 1:
                    msg = "歌单广场暂时拉不到，请稍后再试。（" + str(e)[:60] + "）"
                    return _page_form(page, [_hint_card("歌单加载失败", msg)], 1, PLAZA_RAW_PAGE_SIZE)
                return _page_form(page, [], 0, PLAZA_RAW_PAGE_SIZE)
        return _page_form(page, [], 0, RANK_PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        page = _to_page(pg)
        kw = str(key or "").strip()
        if not kw:
            return _page_form(page, [], 0, SEARCH_PAGE_SIZE)
        try:
            entries = []
            raw_n = 0
            p = page
            for hop in range(4):
                songs, raw_n = self._search_page_with_raw(kw, p)
                entries.extend(_visible_entries(songs, p))
                if entries or not songs:
                    break
                p += 1
            cards = []
            for e in entries:
                cards.append(_song_card(e["song"], {
                    "src": "search",
                    "kw": kw,
                    "page": e["page"],
                    "idx": e["idx"],
                }))
            return _page_form(page, cards, raw_n, SEARCH_PAGE_SIZE)
        except Exception:
            return _page_form(page, [], 0, SEARCH_PAGE_SIZE)

    def detailContent(self, ids):
        if isinstance(ids, str):
            id_list = [ids] if ids else []
        elif isinstance(ids, (list, tuple)):
            id_list = list(ids)
        else:
            id_list = []
        if not id_list:
            return {
                "list": [],
            }
        vods = []
        try:
            if len(id_list) > 1:
                vods = self.net.map(id_list, lambda raw, index: self._detail(str(raw)), 4)
            else:
                vods = [self._detail(str(id_list[0]))]
        except ValueError as e:
            return {
                "list": [],
                "msg": str(e),
            }
        return {
            "list": vods,
        }

    def _detail(self, raw):
        if not raw:
            raise ValueError("歌曲条目无效")
        ref = _parse_env(raw)
        if ref is None:
            try:
                info = self._resource_info([raw])
            except ValueError:
                raise
            except Exception as e:
                raise ValueError(str(e)[:80] or "歌曲不存在")
            song = info.get(raw)
            if not song:
                raise ValueError("歌曲不存在")
            ref = {
                "cid": song["cid"],
                "cp": song["cp"],
                "sid": song["sid"],
                "name": song["name"],
                "artist": song["artist"],
                "album": song["album"],
                "pic": song["pic"],
                "dur": song["dur"],
                "fmts": song["fmts"],
                "pqVip": song["pqVip"],
                "lrc": song["lrc"],
                "mrc": song["mrc"],
            }
        if ref.get("hint"):
            return self._vod_hint(raw, ref)
        if ref.get("pid") is not None:
            return self._vod_playlist(raw, ref)
        return self._vod_song(raw, ref)

    def _vod_hint(self, raw, ref):
        msg = str(ref.get("hint") or "")
        content = self._summary(msg, [
            ("name", "提示"),
        ])
        return {
            "vod_id": raw,
            "vod_name": "提示",
            "vod_pic": "",
            "vod_bg": "",
            "vod_background": "",
            "vod_banner": "",
            "vod_director": "",
            "vod_content": content,
            "vod_play_from": "提示",
            "vod_play_url": "提示$" + _env({
                "notice": msg,
            }),
        }

    def _vod_playlist(self, raw, ref):
        pid = str(ref.get("pid"))
        try:
            songs, info = self._fetch_playlist(pid, True)
        except ValueError:
            raise
        except Exception as e:
            raise ValueError("歌单加载失败：" + str(e)[:80])
        visible = _visible_entries(songs, 1)
        items = [e["song"] for e in visible]
        pic = info.get("pic") or str(ref.get("ppic") or "")
        name = _fold_name(info.get("name") or str(ref.get("pname") or "") or "歌单")
        elements = [
            ("name", name),
            ("source", _source_text()),
            ("number", "编号：" + pid),
        ]
        if items:
            play_from, play_url = self._sources(items, True)
            remarks = ""
            content = self._summary(info.get("summary") or "", elements)
        else:
            elements.append(("notice", NO_SOURCE_TEXT))
            content = self._summary(info.get("summary") or "", elements)
            play_from = "提示"
            play_url = NO_SOURCE_TEXT + "$" + _env({
                "notice": NO_SOURCE_TEXT,
            })
            remarks = NO_SOURCE_TEXT
        return {
            "vod_id": raw,
            "vod_name": name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_director": "",
            "vod_remarks": remarks,
            "vod_content": content,
            "vod_play_from": play_from,
            "vod_play_url": play_url,
        }

    def _vod_song(self, raw, ref):
        cid = str(ref.get("cid") or "")
        if not cid:
            raise ValueError("歌曲条目无效")
        slice_songs = None
        q = self._queue_for(ref)
        if q:
            pos = -1
            idx = ref.get("idx")
            if isinstance(idx, int) and not isinstance(idx, bool) and 0 <= idx < len(q) and str(q[idx]["cid"]) == cid:
                pos = idx
            if pos < 0:
                for i, s in enumerate(q):
                    if str(s["cid"]) == cid:
                        pos = i
                        break
            if pos >= 0:
                slice_songs = q[pos:pos + 200]
        queue_form = bool(slice_songs) and len(slice_songs) > 1
        title = _fold_name(str(ref.get("name") or "") or cid)
        if slice_songs:
            items = slice_songs
        else:
            items = [
                {
                    "cid": cid,
                    "cp": str(ref.get("cp") or ""),
                    "sid": str(ref.get("sid") or ""),
                    "name": title,
                    "artist": str(ref.get("artist") or ""),
                    "album": str(ref.get("album") or ""),
                    "pic": str(ref.get("pic") or ""),
                    "dur": ref.get("dur") or 0,
                    "fmts": ref.get("fmts") or [],
                    "pqVip": bool(ref.get("pqVip")),
                    "lrc": ref.get("lrc") or "",
                    "mrc": ref.get("mrc") or "",
                },
            ]
        play_from, play_url = self._sources(items, queue_form, queue_form)
        self_song = {
            "pqVip": bool(ref.get("pqVip")),
            "fmts": ref.get("fmts") or [],
        }
        marks = _marks(self_song)
        parts = list(marks)
        tail = _song_tail({
            "artist": str(ref.get("artist") or ""),
            "album": str(ref.get("album") or ""),
        })
        if tail:
            parts.append(tail)
        remarks = " · ".join(parts)
        elements = [
            ("name", title),
            ("artist", str(ref.get("artist") or "")),
            ("album", str(ref.get("album") or "")),
            ("source", _source_text()),
            ("marks", " ".join(marks)),
            ("number", "编号：" + cid),
        ]
        if queue_form:
            rel_names = []
            for s in items[1:7]:
                rel_names.append(_fold_name(s.get("name") or ""))
            rel_names = [n for n in rel_names if n]
            if rel_names:
                elements.append(("rel", "、".join(rel_names)))
        pic = str(ref.get("pic") or "")
        vod = {
            "vod_id": raw,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_director": "",
            "vod_remarks": remarks,
            "vod_content": self._summary("", elements),
            "vod_play_from": play_from,
            "vod_play_url": play_url,
        }
        if not queue_form and ref.get("artist"):
            vod["vod_actor"] = str(ref.get("artist"))
        return vod

    def _listen_headers(self):
        return {
            "channel": "014X031",
            "subchannel": "014X031",
            "pacmtoken": "",
            "deviceId": _uuid(),
            "ua": "Android_migu",
            "version": "6.8.8",
            "activityId": "MUSIC-WWW",
            "birth": "h5page",
            "signature": "1",
            "timestamp": str(int(time.time() * 1000)),
            "referer": "https://music.migu.cn/",
            "User-Agent": MG_UA,
        }

    def _listen_bytes(self, url, headers):
        resp = self.net.req(url, {
            "headers": headers,
            "timeout": 8000,
            "buffer": 3,
        })
        if not isinstance(resp, dict) or resp.get("error"):
            raise Exception("网络无响应")
        code = resp.get("code")
        if not isinstance(code, int) or isinstance(code, bool) or code < 200 or code >= 300:
            raise Exception("HTTP " + str(code))
        return resp.get("content") or b""

    def _listen_pc(self, cid, cp, tone):
        url = (
            self.host
            + "/strategy/pc/listen/v2.0?contentId="
            + quote(cid, safe="")
            + "&copyrightId="
            + quote(cp, safe="")
            + "&scene=&netType=01&resourceType=2&toneFlag="
            + tone
        )
        d = _decrypt_bytes(self._listen_bytes(url, self._listen_headers()))
        return _listen_outcome(d)

    def _listen_h5(self, cid, cp, tone):
        url = (
            MG_CMU
            + "/strategy/listen-url/h5/v2.4?contentId="
            + quote(cid, safe="")
            + "&copyrightId="
            + quote(cp, safe="")
            + "&resourceType=2&netType=01&toneFlag=PQ&scene=&lowerQualityContentId="
            + quote(cid, safe="")
        )
        headers = {
            "birth": "h5page",
            "channel": "014X031",
            "Referer": "https://y.migu.cn/",
            "location-data": "30.6698676660,104.1229614820",
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
            "location-info": "",
            "User-Agent": MG_UA_M,
        }
        d = _decrypt_bytes(self._listen_bytes(url, headers))
        out = _listen_outcome(d)
        if out.get("url") and tone != "PQ":
            out = dict(out)
            out["url"] = _change_quality(out["url"], tone)
        return out

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        env = _parse_env(raw)
        if env is not None and env.get("notice") is not None:
            return {
                "parse": 0,
                "msg": str(env.get("notice") or ""),
            }
        if env is None:
            env = {}
        cid = str(env.get("cid") or "")
        if not cid:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放单元无效",
            }
        cp = str(env.get("cp") or "")
        fmts = env.get("fmts")
        if not (isinstance(fmts, list) and fmts):
            fmts = list(TIER_ORDER)
        if not cp:
            try:
                info = self._resource_info([cid])
                if cid in info:
                    cp = info[cid]["cp"]
                    if info[cid]["fmts"]:
                        fmts = info[cid]["fmts"]
            except Exception:
                pass
        if not cp:
            return {
                "parse": 0,
                "url": "",
                "msg": "这首歌缺版权标识，暂时播不了",
            }
        level = env.get("level")
        if level not in TIER_ORDER:
            level = TIER_BY_NAME.get(str(flag or ""), "ZQ")
        steps = []
        li = TIER_ORDER.index(level)
        for i in range(li, len(TIER_ORDER)):
            if TIER_ORDER[i] in fmts:
                steps.append(TIER_ORDER[i])
        if not steps:
            steps = ["PQ"]
        last_err = ""
        trial_seen = False
        for step in steps:
            out = None
            try:
                out = self._listen_pc(cid, cp, step)
            except Exception:
                try:
                    out = self._listen_h5(cid, cp, step)
                except Exception as e2:
                    last_err = str(e2)
                    continue
            if out and out.get("url"):
                if _is_trial_url(out["url"]):
                    trial_seen = True
                    continue
                result = {
                    "parse": 0,
                    "url": out["url"],
                    "header": {
                        "User-Agent": MG_UA,
                        "Referer": "https://music.migu.cn/",
                    },
                }
                fmt = _media_format(out["url"])
                if fmt:
                    result["format"] = fmt
                return result
            if out and out.get("region"):
                return {
                    "parse": 0,
                    "url": "",
                    "msg": REGION_TEXT,
                }
            if out and out.get("err"):
                last_err = out["err"]
        if trial_seen:
            return {
                "parse": 0,
                "url": "",
                "msg": "这首歌只有试听片段，完整版要会员或付费",
            }
        if env.get("pqVip"):
            msg = "这首歌是付费歌曲，免登录播不了完整版"
            if last_err:
                msg += "（" + last_err[:40] + "）"
            return {
                "parse": 0,
                "url": "",
                "msg": msg,
            }
        msg = "没拿到播放地址"
        if last_err:
            msg += "：" + last_err[:60]
        return {
            "parse": 0,
            "url": "",
            "msg": msg,
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain", "", {}]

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
