# 萌圈动漫 FongMi 蜘蛛 v1.0.0（Butterfly，2026-12-03）
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
import base64
import base64 as _base64
import gzip
import hashlib
import hmac
import hmac as _hmac
import json
import math
import os
import re
import struct
import time
import zlib
from email.utils import parsedate_to_datetime

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000

BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
SYNOPSIS_GROUP = "🦋 蝴蝶影视官方交流群：@tvshare23"

MQ_APP_ID = '317956254304808960'
MQ_ADDRESS_ID = '2060371683097772032'
MQ_PREFIX = '/api/v1/app/client'
MQ_API_MAX = 512 * 1024
MQ_PROTOCOL = 'mengquan-1.0.11-v3-1'
MQ_FALLBACK = ['https://qbfbf.zshtys888.com', 'https://rgxbm.xiaoxiangkj.com']
MQ_SORT = {'comprehensive': '', 'newest': 'latest', 'hottest': 'hottest', 'top_rated': 'score', 'most_discussed': 'discuss'}
MQ_PARTS = ['3a881c742789416a', '997ade9f1b84679a', '60b97b4906521e31', '859a046e3fe1b4ab']
MQ_CERT = '745393ccd8d25240f2cb4b8af42737c5cf00864cc3301b56d772d86cc36dc341'
UA = 'ktor-client'
PAGE_SIZE = 30


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


STATIC_CLASSES = [
    {'type_id': 'featured', 'type_name': '推荐'},
    {'type_id': 'all', 'type_name': '全部影视'},
    {'type_id': '317959200691806208', 'type_name': '新番'},
    {'type_id': '317959202352750592', 'type_name': '日漫'},
    {'type_id': '317959203107725312', 'type_name': '国漫'},
    {'type_id': '317959201908154368', 'type_name': '美漫'},
    {'type_id': '317959200003940352', 'type_name': '电影'},
    {'type_id': '317959201497112576', 'type_name': '剧集'},
]


M32 = 0xffffffff


def _sha256(data):
    return hashlib.sha256(data).digest()


def _hmac256(key, msg):
    return _hmac.new(key, msg, hashlib.sha256).digest()


def _pad64(key, byte):
    k = (key + b'\x00' * 64)[:64]
    return bytes(x ^ byte for x in k)


def _quirk(key, msg):
    d = _sha256(_pad64(key, 0x36) + msg)
    return _sha256(_pad64(d, 0x5c) + d)


def _gf_mul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xff
        if hi:
            a ^= 0x1b
        b >>= 1
    return p


def _gf_pow(a, e):
    r = 1
    while e:
        if e & 1:
            r = _gf_mul(r, a)
        a = _gf_mul(a, a)
        e >>= 1
    return r


def _make_sboxes():
    sbox = []
    for i in range(256):
        inv = 0 if i == 0 else _gf_pow(i, 254)
        s = inv
        for r in (1, 2, 3, 4):
            s ^= ((inv << r) | (inv >> (8 - r))) & 0xff
        sbox.append((s ^ 0x63) & 0xff)
    inv_sbox = [0] * 256
    for i, v in enumerate(sbox):
        inv_sbox[v] = i
    return sbox, inv_sbox


_SBOX, _INV_SBOX = _make_sboxes()
_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def aes128_expand_key(key):
    w = list(key)
    for i in range(4, 44):
        t = w[4 * (i - 1):4 * i]
        if i % 4 == 0:
            t = [_SBOX[t[1]] ^ _RCON[i // 4 - 1], _SBOX[t[2]], _SBOX[t[3]], _SBOX[t[0]]]
        for j in range(4):
            w.append(w[4 * (i - 4) + j] ^ t[j])
    return w


def _aes_sub(state, box):
    return [box[b] for b in state]


def _aes_shift(state):
    return [state[4 * ((c + r) % 4) + r] for c in range(4) for r in range(4)]


def _aes_unshift(state):
    return [state[4 * ((c - r) % 4) + r] for c in range(4) for r in range(4)]


def _aes_mix(state):
    out = [0] * 16
    for c in range(4):
        a = state[4 * c:4 * c + 4]
        out[4 * c + 0] = _gf_mul(a[0], 2) ^ _gf_mul(a[1], 3) ^ a[2] ^ a[3]
        out[4 * c + 1] = a[0] ^ _gf_mul(a[1], 2) ^ _gf_mul(a[2], 3) ^ a[3]
        out[4 * c + 2] = a[0] ^ a[1] ^ _gf_mul(a[2], 2) ^ _gf_mul(a[3], 3)
        out[4 * c + 3] = _gf_mul(a[0], 3) ^ a[1] ^ a[2] ^ _gf_mul(a[3], 2)
    return out
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def _aes_unmix(state):
    out = [0] * 16
    for c in range(4):
        a = state[4 * c:4 * c + 4]
        out[4 * c + 0] = _gf_mul(a[0], 14) ^ _gf_mul(a[1], 11) ^ _gf_mul(a[2], 13) ^ _gf_mul(a[3], 9)
        out[4 * c + 1] = _gf_mul(a[0], 9) ^ _gf_mul(a[1], 14) ^ _gf_mul(a[2], 11) ^ _gf_mul(a[3], 13)
        out[4 * c + 2] = _gf_mul(a[0], 13) ^ _gf_mul(a[1], 9) ^ _gf_mul(a[2], 14) ^ _gf_mul(a[3], 11)
        out[4 * c + 3] = _gf_mul(a[0], 11) ^ _gf_mul(a[1], 13) ^ _gf_mul(a[2], 9) ^ _gf_mul(a[3], 14)
    return out


def aes128_encrypt_block(key, block):
    w = aes128_expand_key(key)
    state = [b ^ w[i] for i, b in enumerate(block)]
    for rnd in range(1, 10):
        state = _aes_sub(state, _SBOX)
        state = _aes_shift(state)
        state = _aes_mix(state)
        state = [b ^ w[16 * rnd + i] for i, b in enumerate(state)]
    state = _aes_sub(state, _SBOX)
    state = _aes_shift(state)
    state = [b ^ w[160 + i] for i, b in enumerate(state)]
    return bytes(state)


def aes128_decrypt_block(key, block):
    w = aes128_expand_key(key)
    state = [b ^ w[160 + i] for i, b in enumerate(block)]
    for rnd in range(9, 0, -1):
        state = _aes_unshift(state)
        state = _aes_sub(state, _INV_SBOX)
        state = [b ^ w[16 * rnd + i] for i, b in enumerate(state)]
        state = _aes_unmix(state)
    state = _aes_unshift(state)
    state = _aes_sub(state, _INV_SBOX)
    state = [b ^ w[i] for i, b in enumerate(state)]
    return bytes(state)


_T = (0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15)


def _transpose(block):
    return bytes(block[_T[i]] for i in range(16))


def maes_block_encrypt(key, block):
    return _transpose(aes128_encrypt_block(key, _transpose(block)))


def maes_block_decrypt(key, block):
    return _transpose(aes128_decrypt_block(key, _transpose(block)))


def _pkcs7_pad(data, size):
    pad = size - (len(data) % size)
    return data + bytes([pad]) * pad


def _pkcs7_unpad(data, size):
    if not data or len(data) % size:
        raise ValueError('bad padded length')
    pad = data[-1]
    if pad < 1 or pad > size or data[-pad:] != bytes([pad]) * pad:
        raise ValueError('bad pkcs7 padding')
    return data[:-pad]


def _rc4_magic(key, data):
    s = list(_SBOX)
    keyrep = [key[i & 15] for i in range(256)]
    j = 0
    for i in range(256):
        j = (j + s[i] + keyrep[i]) & 0xff
        old = s[i]
        s[i] = s[j]
        s[j] = old ^ 0x66
    out = bytearray()
    a = b = 0
    for idx, byte in enumerate(data):
        a = (a + 1) & 0xff
        b = (b + s[a]) & 0xff
        s[a], s[b] = s[b], s[a]
        out.append(byte ^ ((idx + 0x34) & 0xff) ^ s[(s[a] + s[b]) & 0xff])
    return bytes(out)


def maes_process(key, iv, data, mode=1):
    if mode == 1:
        padded = _pkcs7_pad(data, 16)
        out = bytearray()
        prev = bytes(iv)
        for i in range(0, len(padded), 16):
            block = bytes(a ^ b for a, b in zip(padded[i:i + 16], prev))
            prev = maes_block_encrypt(key, block)
            out += prev
        return _rc4_magic(key, bytes(out))
    stage = _rc4_magic(key, data)
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(stage), 16):
        block = bytes(stage[i:i + 16])
        out += bytes(a ^ b for a, b in zip(maes_block_decrypt(key, block), prev))
        prev = block
    return _pkcs7_unpad(bytes(out), 16)


MAGIC_B64_TABLE = 'ghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/abcdef'
SCALAR_B64_TABLE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'


def scalar_b64(data, table, encode, padded):
    if encode:
        out = []
        for i in range(0, len(data) - 2, 3):
            n = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2]
            out += [table[(n >> 18) & 63], table[(n >> 12) & 63], table[(n >> 6) & 63], table[n & 63]]
        r = len(data) % 3
        if r == 1:
            n = data[-1] << 16
            out += [table[(n >> 18) & 63], table[(n >> 12) & 63]]
            if padded:
                out += ['=', '=']
        elif r == 2:
            n = (data[-2] << 16) | (data[-1] << 8)
            out += [table[(n >> 18) & 63], table[(n >> 12) & 63], table[(n >> 6) & 63]]
            if padded:
                out += ['=']
        return ''.join(out).encode()
    rev = {c: i for i, c in enumerate(table)}
    s = data.decode('ascii') if isinstance(data, (bytes, bytearray)) else data
    if padded:
        s = s.rstrip('=')
    out = bytearray()
    for i in range(0, len(s) - 3, 4):
        n = (rev[s[i]] << 18) | (rev[s[i + 1]] << 12) | (rev[s[i + 2]] << 6) | rev[s[i + 3]]
        out += bytes(((n >> 16) & 0xff, (n >> 8) & 0xff, n & 0xff))
    r = len(s) % 4
    if r == 2:
        n = (rev[s[-2]] << 18) | (rev[s[-1]] << 12)
        out.append((n >> 16) & 0xff)
    elif r == 3:
        n = (rev[s[-3]] << 18) | (rev[s[-2]] << 12) | (rev[s[-1]] << 6)
        out += bytes(((n >> 16) & 0xff, (n >> 8) & 0xff))
    elif r == 1:
        raise ValueError('bad base64 length')
    return bytes(out)


def magic_b64_encode(data):
    return scalar_b64(data, MAGIC_B64_TABLE, True, False)


def magic_b64_decode(data):
    return scalar_b64(data, MAGIC_B64_TABLE, False, False)


def mbase64_process(table, data, encode=True):
    return scalar_b64(data, table, encode, True)


def _rotl8(v, n):
    return ((v << n) | (v >> (8 - n))) & 0xff


def _rotr8(v, n):
    return ((v >> n) | (v << (8 - n))) & 0xff


def sel1_encrypt(key, data):
    out = bytearray()
    s = 0x5a
    for i, b in enumerate(data):
        t = b ^ ((s + i) & 0xff) ^ key[i & 7]
        c = _rotl8(t, 3)
        out.append(c)
        s = c
    return bytes(out)


def sel1_decrypt(key, data):
    out = bytearray()
    s = 0x5a
    for i, c in enumerate(data):
        out.append(_rotr8(c, 3) ^ ((s + i) & 0xff) ^ key[i & 7])
        s = c
    return bytes(out)


_RC4_S0 = bytes(((i + 13) & 0xff) for i in range(256))


def sel2_crypt(key, data):
    if len(key) != 16:
        raise ValueError('sel2 key must be 16 bytes')
    s = list(_RC4_S0)
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i & 15] + (i ^ 0xaa)) & 0xff
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    a, b = 0x11, 0x22
    for n, byte in enumerate(data):
        a = (a + b + 1) & 0xff
        b = (b + s[a]) & 0xff
        s[a], s[b] = s[b], s[a]
        idx = ((s[a] + s[b]) ^ key[n & 15]) & 0xff
        out.append(byte ^ s[idx])
    return bytes(out)


_RC5_P = 0xb7e15163


def _rc5_encrypt_block(key, block):
    k = struct.unpack('>4I', key)
    a, b = struct.unpack('>2I', block)
    s = _RC5_P
    for _ in range(32):
        a = (a + ((k[0] + ((b << 5) & M32)) & M32 ^ (b + s) & M32 ^ (k[1] + (b >> 3)) & M32)) & M32
        t = ((s + a) & M32 ^ (k[2] + ((a << 5) & M32)) & M32 ^ (k[3] + (a >> 3)) & M32)
        s = (s + _RC5_P) & M32
        b = (b + t) & M32
    return struct.pack('>2I', a, b)


def _rc5_decrypt_block(key, block):
    k = struct.unpack('>4I', key)
    a, b = struct.unpack('>2I', block)
    s = (32 * _RC5_P) & M32
    for _ in range(32):
        b = (b - ((k[2] + ((a << 5) & M32)) & M32 ^ (s + a) & M32 ^ (k[3] + (a >> 3)) & M32)) & M32
        t = ((b + s) & M32 ^ (k[0] + ((b << 5) & M32)) & M32 ^ (k[1] + (b >> 3)) & M32)
        s = (s - _RC5_P) & M32
        a = (a - t) & M32
    return struct.pack('>2I', a, b)


def sel4_encrypt(key, data):
    data = _pkcs7_pad(data, 8)
    return b''.join(_rc5_encrypt_block(key, data[i:i + 8]) for i in range(0, len(data), 8))


def sel4_decrypt(key, data):
    if len(data) % 8:
        raise ValueError('bad sel4 length')
    out = b''.join(_rc5_decrypt_block(key, data[i:i + 8]) for i in range(0, len(data), 8))
    return _pkcs7_unpad(out, 8)


_CHACHA_SIGMA = (0x6967416d, 0x48432063, 0x61684341, 0x754f5220)


def _rotl32(v, n):
    return ((v << n) | (v >> (32 - n))) & M32


def chacha_block(key, nonce, counter):
    st = list(_CHACHA_SIGMA) + list(struct.unpack('<8I', key)) + \
        [counter & M32] + list(struct.unpack('<3I', nonce))
    x = st[:]

    def qr(a, b, c, d):
        x[a] = (x[a] + x[b]) & M32
        x[d] = _rotl32(x[d] ^ x[a], 15)
        x[c] = (x[c] + x[d]) & M32
        x[b] = _rotl32(x[b] ^ x[c], 11)
        x[a] = (x[a] + x[b]) & M32
        x[d] = _rotl32(x[d] ^ x[a], 9)
        x[c] = (x[c] + x[d]) & M32
        x[b] = _rotl32(x[b] ^ x[c], 6)

    for _ in range(10):
        qr(0, 4, 8, 12)
        qr(1, 5, 9, 13)
        qr(2, 6, 10, 14)
        qr(3, 7, 11, 15)
        qr(0, 5, 10, 15)
        qr(1, 6, 11, 12)
        qr(2, 7, 8, 13)
        qr(3, 4, 9, 14)
    return struct.pack('<16I', *[((x[i] + st[i]) & M32) for i in range(16)])


def sel5_crypt(keyarg, data):
    key, nonce = keyarg[:32], keyarg[32:44]
    out = bytearray()
    counter = 1
    for i in range(0, len(data), 64):
        ks = chacha_block(key, nonce, counter)
        counter += 1
        chunk = data[i:i + 64]
        out += bytes(a ^ b for a, b in zip(chunk, ks))
    return bytes(out)


_BLOWFISH_TABLES_B64 = (
    (
    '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'
)
)


def _blowfish_tables():
    raw = zlib.decompress(_base64.b64decode(_BLOWFISH_TABLES_B64))
    p = list(struct.unpack('<18I', raw[:72]))
    s = list(struct.unpack('<1024I', raw[72:72 + 4096]))
    return p, s


_BF_P0, _BF_S0 = _blowfish_tables()


def _blowfish_expand(key):
    p = _BF_P0[:]
    s = _BF_S0[:]
    j = 0
    for i in range(18):
        w = 0
        for _ in range(4):
            w = ((w << 8) | key[j]) & M32
            j = (j + 1) % len(key)
        p[i] ^= w

    def f(x):
        return ((((s[x >> 24] + s[256 + ((x >> 16) & 0xff)]) & M32)
                 ^ s[512 + ((x >> 8) & 0xff)]) + s[768 + (x & 0xff)]) & M32

    def enc(l, r):
        for i in range(16):
            l ^= p[i]
            r ^= f(l)
            l, r = r, l
        l, r = r, l
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        r ^= p[16]
        l ^= p[17]
        return l, r

    l = r = 0
    for i in range(0, 18, 2):
        l, r = enc(l, r)
        p[i], p[i + 1] = l, r
    for b in range(4):
        for i in range(0, 256, 2):
            l, r = enc(l, r)
            s[b * 256 + i], s[b * 256 + i + 1] = l, r
    return p, s


def _blowfish_crypt_block(p, s, l, r, decrypt):
    def f(x):
        return ((((s[x >> 24] + s[256 + ((x >> 16) & 0xff)]) & M32)
                 ^ s[512 + ((x >> 8) & 0xff)]) + s[768 + (x & 0xff)]) & M32

    if not decrypt:
        for i in range(16):
            l ^= p[i]
            r ^= f(l)
            l, r = r, l
        l, r = r, l
        r ^= p[16]
        l ^= p[17]
    else:
        for i in range(17, 1, -1):
            l ^= p[i]
            r ^= f(l)
            l, r = r, l
        l, r = r, l
        r ^= p[1]
        l ^= p[0]
    return l, r


def sel6_encrypt(key, data):
    p, s = _blowfish_expand(key)
    data = _pkcs7_pad(data, 8)
    out = bytearray()
    for i in range(0, len(data), 8):
        l, r = struct.unpack('>2I', data[i:i + 8])
        l, r = _blowfish_crypt_block(p, s, l, r, False)
        out += struct.pack('>2I', l, r)
    return bytes(out)


def sel6_decrypt(key, data):
    if len(data) % 8:
        raise ValueError('bad sel6 length')
    p, s = _blowfish_expand(key)
    out = bytearray()
    for i in range(0, len(data), 8):
        l, r = struct.unpack('>2I', data[i:i + 8])
        l, r = _blowfish_crypt_block(p, s, l, r, True)
        out += struct.pack('>2I', l, r)
    return _pkcs7_unpad(bytes(out), 8)


def cipher_encrypt(sel, key, data):
    if sel in (0, 3):
        return magic_b64_encode(data)
    if sel == 1:
        return sel1_encrypt(key, data)
    if sel == 2:
        return sel2_crypt(key, data)
    if sel == 4:
        return sel4_encrypt(key, data)
    if sel == 5:
        return sel5_crypt(key, data)
    if sel == 6:
        return sel6_encrypt(key, data)
    raise ValueError('bad selector %r' % (sel,))


def cipher_decrypt(sel, key, data):
    if sel in (0, 3):
        return magic_b64_decode(data)
    if sel == 1:
        return sel1_decrypt(key, data)
    if sel == 2:
        return sel2_crypt(key, data)
    if sel == 4:
        return sel4_decrypt(key, data)
    if sel == 5:
        return sel5_crypt(key, data)
    if sel == 6:
        return sel6_decrypt(key, data)
    raise ValueError('bad selector %r' % (sel,))


_BOOTSTRAP_MASK = bytes.fromhex(
    '21caab4890ce93bbb7a4231991fff4ddb434ed91730345e330f13b6a3c670fbf')


def derive_bootstrap_candidate_keys(parts, app_id, seconds):
    if not app_id:
        raise ValueError('empty app id')
    key = bytes(a ^ b for a, b in zip(b''.join(parts), _BOOTSTRAP_MASK))
    slot = (int(seconds) // 86400) // 30
    out = bytearray()
    for s in (slot, slot - 1, slot + 1):
        msg = ('bootstrap:%s:%d' % (app_id, s)).encode()
        out += _hmac.new(key, msg, hashlib.sha512).digest()
    return bytes(out)


ID_ARRAY = (25, 59, 117, 130, 154, 228)
ID_TO_OP = {25: (2, 16), 59: (5, 44), 117: (6, 16), 130: (0, 0), 154: (4, 16), 228: (1, 8)}
WIRE_LABEL = b'wire-code-mask'
INTEGRITY_LABEL = b'payload-integrity'


def slot_from_time(seconds):
    return int(seconds) // 3600


def _session_state(secret, slot):
    return _hmac256(secret, struct.pack('>Q', slot))


def derive_code(secret, seconds, count=0):
    slot = slot_from_time(seconds)
    state = _session_state(secret, slot)
    if count > 0:
        n = min(max(int(count), 2), 8)
    else:
        n = (state[1] % 3) + 2
    ids = []
    s = state
    for i in range(n):
        ids.append(ID_ARRAY[s[0] % 6])
        s = _quirk(s, bytes([i]))
    return bytes([n]) + bytes(ids)


def derive_wire_mask(secret, slot):
    return _hmac256(secret, struct.pack('>Q', slot) + WIRE_LABEL)


def encrypt_v3(secret, plain, seconds, randbytes=None):
    if randbytes is None:
        randbytes = os.urandom
    if isinstance(secret, str):
        secret = secret.encode()
    slot = slot_from_time(seconds)
    slot8 = struct.pack('>Q', slot)
    code = derive_code(secret, seconds)
    n = code[0]
    ids = code[1:]
    ops = [ID_TO_OP[i] for i in ids]
    mask = derive_wire_mask(secret, slot)
    sig = bytes(mask[i] ^ ids[i] for i in range(n))
    pool_len = sum(kl for _, kl in ops)
    stream = bytearray()
    pos = 0
    payload = bytes(plain)
    keyargs = []
    for sel, kl in ops:
        keyarg = randbytes(kl) if kl else b''
        keyargs.append(keyarg)
        stream += b'\x00' + bytes([kl]) + keyarg
    for (sel, _), keyarg in zip(ops, keyargs):
        payload = cipher_encrypt(sel, keyarg, payload)
    head = bytes([n + 1, n]) + sig + b'\x00' + bytes([len(stream)]) + bytes(stream[:2 * n])
    packet = b'\x03\x00' + slot8 + head + bytes(stream[2 * n:]) + payload
    packet += _hmac256(secret, INTEGRITY_LABEL + packet)
    return packet


def _parse_v3(secret, packet):
    if len(packet) < 10 + 4 + 32:
        raise ValueError('packet too short')
    if packet[0] != 3:
        raise ValueError('not a v3 packet')
    slot8 = packet[2:10]
    slot = struct.unpack('>Q', slot8)[0]
    mask = derive_wire_mask(secret, slot)
    code = packet[10:]
    n = code[1]
    if code[0] != n + 1 or n < 1 or n > 8:
        raise ValueError('bad code header')
    ids = []
    for i in range(n):
        idv = code[2 + i] ^ mask[i]
        if idv not in ID_TO_OP:
            raise ValueError('bad algorithm id')
        ids.append(idv)
    if code[2 + n] != 0:
        raise ValueError('bad code separator')
    stream_len = code[3 + n]
    code_len = 4 + 3 * n
    rest = stream_len - 2 * n
    if rest < 0 or len(packet) < 10 + code_len + rest + 32:
        raise ValueError('bad stream length')
    stream = bytes(code[4 + n:code_len]) + bytes(packet[10 + code_len:10 + code_len + rest])
    ops = []
    pos = 0
    for idv in ids:
        sel, kl = ID_TO_OP[idv]
        if pos + 2 + kl > len(stream) or stream[pos] != 0 or stream[pos + 1] != kl:
            raise ValueError('bad key stream')
        ops.append((sel, bytes(stream[pos + 2:pos + 2 + kl])))
        pos += 2 + kl
    if pos != stream_len:
        raise ValueError('stream length mismatch')
    mac = packet[-32:]
    if not _hmac.compare_digest(mac, _hmac256(secret, INTEGRITY_LABEL + packet[:-32])):
        raise ValueError('integrity check failed')
    payload = packet[10 + code_len + rest:-32]
    return ops, payload, packet[1]


def decrypt_v3(secret, packet):
    if isinstance(secret, str):
        secret = secret.encode()
    ops, payload, flags = _parse_v3(secret, bytes(packet))
    if flags & 1:
        if payload[:4] != b'ECSM' or len(payload) < 12:
            raise ValueError('bad ecsm header')
        count = struct.unpack('>H', payload[10:12])[0]
        off = 12
        out = bytearray()
        for _ in range(count):
            if off + 4 > len(payload):
                raise ValueError('bad ecsm segment')
            ln = struct.unpack('>I', payload[off:off + 4])[0]
            seg = bytes(payload[off + 4:off + 4 + ln])
            if len(seg) != ln:
                raise ValueError('bad ecsm segment length')
            for sel, keyarg in reversed(ops):
                seg = cipher_decrypt(sel, keyarg, seg)
            out += seg
            off += 4 + ln
        return bytes(out)
    for sel, keyarg in reversed(ops):
        payload = cipher_decrypt(sel, keyarg, payload)
    return payload


def decrypt_v2(secret, packet):
    if isinstance(secret, str):
        secret = secret.encode()
    packet = bytes(packet)
    if len(packet) < 3:
        raise ValueError('packet too short')
    if packet[0] != 2:
        raise ValueError('not a v2 packet')
    if packet[1] & 1:
        raise ValueError('bad v2 flags')
    a = packet[2]
    if a + 5 > len(packet):
        raise ValueError('bad v2 header')
    f = struct.unpack('>H', packet[a + 3:a + 5])[0]
    start = a + 5 + f
    if start > len(packet):
        raise ValueError('bad v2 framing')
    return packet[start:]


def decrypt_packet(secret, packet):
    if isinstance(secret, str):
        secret = secret.encode()
    packet = bytes(packet)
    if not packet:
        raise ValueError('empty packet')
    if packet[0] == 3:
        return decrypt_v3(secret, packet)
    if packet[0] == 2:
        return decrypt_v2(secret, packet)
    raise ValueError('unknown packet version')


def aes_expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    w = list(key)
    for i in range(nk, 4 * (nr + 1)):
        t = w[4 * (i - 1):4 * i]
        if i % nk == 0:
            t = [_SBOX[t[1]] ^ _RCON[i // nk - 1], _SBOX[t[2]], _SBOX[t[3]], _SBOX[t[0]]]
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[b] for b in t]
        for j in range(4):
            w.append(w[4 * (i - nk) + j] ^ t[j])
    return w, nr


def aes_encrypt_block(key, block):
    w, nr = aes_expand_key(key)
    state = [b ^ w[i] for i, b in enumerate(block)]
    for rnd in range(1, nr):
        state = _aes_sub(state, _SBOX)
        state = _aes_shift(state)
        state = _aes_mix(state)
        state = [b ^ w[16 * rnd + i] for i, b in enumerate(state)]
    state = _aes_sub(state, _SBOX)
    state = _aes_shift(state)
    state = [b ^ w[16 * nr + i] for i, b in enumerate(state)]
    return bytes(state)


def aes_decrypt_block(key, block):
    w, nr = aes_expand_key(key)
    state = [b ^ w[16 * nr + i] for i, b in enumerate(block)]
    for rnd in range(nr - 1, 0, -1):
        state = _aes_unshift(state)
        state = _aes_sub(state, _INV_SBOX)
        state = [b ^ w[16 * rnd + i] for i, b in enumerate(state)]
        state = _aes_unmix(state)
    state = _aes_unshift(state)
    state = _aes_sub(state, _INV_SBOX)
    state = [b ^ w[i] for i, b in enumerate(state)]
    return bytes(state)


def aes_cbc_decrypt(key, iv, data):
    if not data or len(data) % 16:
        raise ValueError('bad aes-cbc length')
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(data), 16):
        block = bytes(data[i:i + 16])
        out += bytes(a ^ b for a, b in zip(aes_decrypt_block(key, block), prev))
        prev = block
    return _pkcs7_unpad(bytes(out), 16)


class _NetError(Exception):
    pass


class _AuthError(Exception):
    pass


class _DecryptError(Exception):
    pass


def _hget(headers, name):
    if not isinstance(headers, dict):
        return None
    value = headers.get(name)
    if value is None:
        lowered = name.lower()
        for key, item in headers.items():
            if str(key).lower() == lowered:
                value = item
                break
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _http_once(net, method, url, data, headers, timeout, cap, follow):
    options = {
        "headers": headers or {},
        "timeout": timeout,
        "buffer": 3,
    }
    if not follow:
        options["redirect"] = 0
    if method == "POST":
        options["method"] = "POST"
        if data is not None:
            options["body"] = list(data)
    resp = net.req(url, options)
    if resp.get("error"):
        raise _NetError(str(resp.get("error")))
    status = resp.get("code", 0)
    raw_headers = resp.get("headers") or {}
    body = resp.get("content", b"")
    if isinstance(body, str):
        body = body.encode("utf-8")
    if cap is not None and len(body) > cap:
        body = body[:cap + 1]
    if isinstance(raw_headers, dict):
        want = _hget(raw_headers, "Content-Length")
        if want is not None:
            try:
                want_int = int(want)
                expect = want_int if cap is None else min(want_int, cap + 1)
                if len(body) < expect:
                    raise _NetError("truncated body")
            except (TypeError, ValueError):
                pass
    enc = _hget(raw_headers, "Content-Encoding") or ""
    if body.startswith(b"\x1f\x8b") or enc == "gzip":
        try:
            body = gzip.decompress(body)
        except Exception:
            pass
    elif enc == "deflate":
        try:
            body = zlib.decompress(body)
        except Exception:
            try:
                body = zlib.decompress(body, -zlib.MAX_WBITS)
            except Exception:
                pass
    return status, raw_headers, body, url


def _http(net, method, url, data=None, headers=None, timeout=TIMEOUT_MS, cap=None, follow=True):
    last = None
    for _attempt in range(3):
        try:
            return _http_once(net, method, url, data, headers, timeout, cap, follow)
        except Exception as e:
            last = e
    if isinstance(last, _NetError):
        raise last
    raise _NetError(str(last))


def _now_ms():
    return int(time.time() * 1000)


def _random_id():
    b = bytearray(os.urandom(16))
    b[6] = (b[6] & 15) | 64
    b[8] = (b[8] & 63) | 128
    return b.hex()
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍


def _http_url(value):
    return isinstance(value, str) and re.match(r'^https?://[^\s/@]+(:\d+)?([/?#]|$)', value, re.I) is not None and re.search(r'[\r\n"<>]', value) is None


def _date_seconds(headers):
    raw = None
    try:
        raw = _hget(headers, 'Date')
    except Exception:
        raw = None
    if raw:
        try:
            return int(parsedate_to_datetime(raw).timestamp())
        except Exception:
            pass
    return int(time.time())


def _check_config(raw):
    if not isinstance(raw, dict):
        raise Exception('安全配置格式无效，请更新源')
    fp = raw.get('fpAlgo') or {}
    mb = raw.get('mbase64Table') or {}
    if not isinstance(raw.get('masterSecret'), str) or not raw['masterSecret'] or len(raw['masterSecret']) > 256:
        raise Exception('安全配置格式无效，请更新源')
    if not isinstance(raw.get('signSecret'), str) or not raw['signSecret'] or len(raw['signSecret']) > 256:
        raise Exception('安全配置格式无效，请更新源')
    if not isinstance(fp.get('hmacSecret'), str) or re.match(r'^[a-f0-9]{64}$', fp['hmacSecret'], re.I) is None:
        raise Exception('安全配置格式无效，请更新源')
    if not isinstance(mb.get('tableStr'), str) or len(mb['tableStr'].encode('utf-8')) != 64:
        raise Exception('安全配置格式无效，请更新源')
    if not isinstance(raw.get('serverTime'), (int, float)) or isinstance(raw.get('serverTime'), bool):
        raise Exception('安全配置格式无效，请更新源')
    return {'masterSecret': raw['masterSecret'], 'signSecret': raw['signSecret'], 'serverTime': raw['serverTime'],
            'keyVersion': raw.get('keyVersion'), 'configVersion': raw.get('configVersion'),
            'fpAlgo': raw['fpAlgo'], 'mbase64Table': raw['mbase64Table']}


def _session_secret(config, device):
    return hmac.new(config['masterSecret'].encode('utf-8'), ('device:' + device).encode('utf-8'), hashlib.sha256).hexdigest()


def _mkfp(device, now):
    obj = {'fp': device, 'dn': 'Unknown', 'dm': 'Unknown', 'os': 'Android', 'osv': 'Unknown',
           'av': '1.0.11', 'avc': 112, 'pkg': 'com.miku.tool.p4', 'asig': MQ_CERT, 'hv': '',
           'pt': 'android', 'dt': 1, 'sw': 0, 'sh': 0, 'lang': 'en', 'tz': 'UTC', 'net': 'other',
           'ts': now, 'bi': '\u200b\u200b\u200b\u2060' + '1.0.11-112' + '\u200b\u200b\u200b\u200b'}
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False)


def _clean_name(value):
    return str(value).replace('$', ' ').replace('#', ' ')


def _kind(video):
    if video.get('categoryName') == '电影' or str(video.get('categoryId')) == '317959200003940352':
        return 'movie'
    if video.get('categoryName') in ('新番', '日漫', '国漫', '美漫', '剧集'):
        return 'series'
    try:
        if int(video.get('currentEpisodes') or 0) > 1 or int(video.get('totalEpisodes') or 0) > 1:
            return 'series'
    except Exception:
        pass
    return 'unknown'


def _card(video):
    if not isinstance(video, dict):
        return None
    vid = str(video.get('id') or '')
    if re.match(r'^[1-9]\d{5,24}$', vid) is None:
        return None
    title = video.get('title')
    if not isinstance(title, str) or not title.strip():
        return None
    card = {'vod_id': vid, 'vod_name': title[:240]}
    poster = video.get('posterUrl') or video.get('coverUrl')
    if _http_url(poster):
        card['vod_pic'] = poster
    parts = [str(video.get('year')) if video.get('year') else '',
             str(video.get('area')) if video.get('area') else '',
             str(video.get('customText') or video.get('updateSchedule') or '')]
    sub = ' · '.join([p for p in parts if p])
    card['vod_remarks'] = format_remarks(BRAND_NAME, sub[:200])
    card['style'] = {'type': 'rect', 'ratio': 0.68}
    return card


def _summary(desc, title, cat_name, vid):
    brand_lines = [
        SYNOPSIS_GROUP,
        "当前主站：" + MQ_FALLBACK[0],
        "━" * 28,
        "━" * 7,
    ]
    if desc:
        return "\n".join(brand_lines) + "\n" + desc
    lines = list(brand_lines)
    lines.append("标题：" + title)
    if cat_name:
        lines.append("分类：" + cat_name)
    lines.append("片源：" + MQ_FALLBACK[0])
    lines.append("编号：" + vid)
    return "\n".join(lines)


def _group_token(vid, code, num):
    raw = json.dumps([vid, code, str(num)], separators=(',', ':')).encode('utf-8')
    return 'mql:' + base64.b64encode(raw).decode('ascii')


def _parse_token(value):
    v = str(value or '')
    if not v.startswith('mql:'):
        raise Exception('线路标识无效，请重新打开详情')
    try:
        data = json.loads(base64.b64decode(v[4:]).decode('utf-8'))
        vid, code, num = str(data[0]), str(data[1]), int(data[2])
    except Exception:
        raise Exception('线路标识无效，请重新打开详情')
    if re.match(r'^[1-9]\d{5,24}$', vid) is None or not code or num < 1 or num > 100000000:
        raise Exception('剧集标识无效，请重新打开详情')
    return vid, code, num


def _js_num(value):
    f = float(value)
    if f == int(f):
        return str(int(f))
    return repr(f)


def _build_hls(playlist):
    if not isinstance(playlist, dict) or playlist.get('type') != 'hls_ts':
        raise Exception('服务端 HLS 清单无效')
    segs = playlist.get('segments')
    total = playlist.get('totalDuration')
    if not isinstance(segs, list) or not segs:
        raise Exception('服务端 HLS 清单无效')
    if not isinstance(total, (int, float)) or isinstance(total, bool) or total <= 0:
        raise Exception('服务端 HLS 清单无效')
    maximum = 0.0
    for i, row in enumerate(segs):
        if not isinstance(row, dict) or row.get('seq') != i:
            raise Exception('HLS 分片信息无效')
        dur = row.get('duration')
        if not isinstance(dur, (int, float)) or isinstance(dur, bool) or dur <= 0:
            raise Exception('HLS 分片信息无效')
        if not _http_url(row.get('url')):
            raise Exception('接口返回的地址无效')
        maximum = max(maximum, float(dur))
    lines = ['#EXTM3U', '#EXT-X-VERSION:3', '#EXT-X-TARGETDURATION:' + str(int(math.ceil(maximum))),
             '#EXT-X-MEDIA-SEQUENCE:0', '#EXT-X-PLAYLIST-TYPE:VOD']
    key = playlist.get('key')
    if key:
        if not isinstance(key, dict) or key.get('method') != 'AES-128':
            raise Exception('HLS 密钥格式不支持')
        if key.get('iv') and re.match(r'^0[xX][0-9a-fA-F]{32}$', str(key['iv'])) is None:
            raise Exception('HLS 密钥格式不支持')
        if not _http_url(key.get('uri')):
            raise Exception('接口返回的地址无效')
        line = '#EXT-X-KEY:METHOD=AES-128,URI="' + key['uri'] + '"'
        if key.get('iv'):
            line += ',IV=' + str(key['iv'])
        lines.append(line)
    for row in segs:
        lines.append('#EXTINF:' + _js_num(row['duration']) + ',')
        lines.append(row['url'])
    lines.append('#EXT-X-ENDLIST')
    manifest = '\n'.join(lines) + '\n'
    if len(manifest.encode('utf-8')) > 2 * 1024 * 1024:
        raise Exception('HLS 清单过大')
    return manifest


def _lua_literal(literal):
    body = literal[1:-1]
    def repl(m):
        ch = m.group(1)
        if ch in ('\\', '"', "'"):
            return ch
        if ch == 'n':
            return '\n'
        if ch == 'r':
            return '\r'
        if ch == 't':
            return '\t'
        raise Exception('此客户端解析脚本尚未适配，请切换其他线路')
    return re.sub(r'\\(.)', repl, body)


def _parser_plan(script):
    def unsupported():
        raise Exception('此客户端解析脚本尚未适配，请切换其他线路')
    if not isinstance(script, str):
        unsupported()
    if re.search(r'function\s+parser\s*\(\s*source\s*\)', script) is None:
        unsupported()
    if re.search(r'json\s*\.\s*decode\s*\(', script) is None:
        unsupported()
    if re.search(r"obj\s*\.\s*code\s*==\s*(?:200|\"200\"|'200')", script) is None:
        unsupported()
    lit = r"(\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    m = re.search(r'local\s+url\s*=\s*' + lit + r'\s*\.\.\s*source', script)
    if m and re.search(r'json\s*\.\s*encode\s*\(\s*obj\s*\.data\s*\)', script):
        prefix = _lua_literal(m.group(1))
        if not _http_url(prefix + 'source'):
            raise Exception('接口返回的地址无效')
        return [prefix], 'json-multi'
    t = re.search(r'(?:local\s+)?parsers\s*=\s*\{([^}]+)\}', script)
    if not t or re.search(r'url\s*=\s*parsers\s*\[\s*i\s*\]\s*\.\.\s*source', script) is None \
            or re.search(r"method\s*=\s*[\"']GET[\"']", script) is None \
            or re.search(r"return\s*[\"']OK[\"']\s*,\s*obj\s*\.url", script) is None:
        unsupported()
    entries = []
    body = t.group(1)
    offset = 0
    entry = re.compile(r'^\s*' + lit + r'\s*(,|$)')
    while offset < len(body):
        rest = body[offset:]
        if not rest.strip():
            break
        mm = entry.match(rest)
        if not mm:
            unsupported()
        prefix = _lua_literal(mm.group(1))
        if not _http_url(prefix + 'source'):
            raise Exception('接口返回的地址无效')
        entries.append(prefix)
        offset += mm.end()
        if len(entries) > 4:
            unsupported()
    if not entries:
        unsupported()
    return entries, 'json-single'


def _pick_url(node):
    if not isinstance(node, dict):
        return ''
    for key in ('url', 'playUrl', 'play_url', 'link', 'src', 'm3u8', 'hls'):
        if isinstance(node.get(key), str) and node[key]:
            return node[key]
    return ''


def _normalize(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except Exception:
            return [{'url': value, 'name': '默认', 'type': ''}] if value else []
    def item(node):
        if isinstance(node, str):
            return {'url': node, 'name': '默认', 'type': ''}
        url = _pick_url(node)
        if not url:
            return None
        name = ''
        for key in ('name', 'label', 'title', 'desc', 'definition', 'resolution', 'clarity', 'gear', 'quality', 'qn', 'note'):
            if isinstance(node.get(key), str) and node[key]:
                name = node[key]
                break
        return {'url': url, 'name': name or '默认', 'type': node.get('type') if isinstance(node.get('type'), str) else ''}
    if isinstance(value, list):
        return [x for x in (item(n) for n in value) if x]
    direct = item(value)
    if direct:
        return [direct]
    if isinstance(value, dict):
        nested = item(value.get('data'))
        if nested:
            return [nested]
        inner = value.get('data')
        if isinstance(inner, dict) and isinstance(inner.get('playAddr'), list):
            return [x for x in (item(n) for n in inner['playAddr']) if x]
    return []


def _sources(rows, headers):
    out = []
    seen = set()
    for row in rows:
        url = row['url']
        if not _http_url(url):
            raise Exception('接口返回的地址无效')
        if url in seen:
            continue
        seen.add(url)
        out.append({'url': url, 'name': str(row.get('name') or '默认')[:240],
                    'type': row.get('type') or '', 'headers': headers})
    return out


def _pick_source(sources, preferred):
    def score(s):
        if s['name'] == preferred:
            return 10000
        m = re.search(r'(\d{3,4})p', s['name'], re.I)
        return int(m.group(1)) if m else 0
    return sorted(sources, key=score, reverse=True)[0]



class Spider(BaseSpider):
    def __init__(self, *args, **kwargs):
        try:
            super(Spider, self).__init__(*args, **kwargs)
        except Exception:
            pass
        self.quality = 'auto'
        self.api_endpoint = ''
        self._security = None
        self._meta = None
        self._hls = {}

    def init(self, extend=''):
        try:
            cfg = {}
            if isinstance(extend, dict):
                cfg = extend
            elif isinstance(extend, str) and extend.strip().startswith('{'):
                cfg = json.loads(extend)
            elif isinstance(extend, str) and extend.strip().lower().startswith(('http://', 'https://')):
                cfg = {'apiEndpoint': extend.strip()}
            if isinstance(cfg, dict):
                if cfg.get('quality'):
                    self.quality = str(cfg['quality'])
                if cfg.get('apiEndpoint'):
                    self.api_endpoint = str(cfg['apiEndpoint']).rstrip('/')
        except Exception:
            pass
        for _try in range(2):
            try:
                self._ensure_session()
                break
            except Exception:
                pass
        for _try in range(2):
            try:
                self._metadata()
                break
            except Exception:
                pass
        return None

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _state_key(self):
        return json.dumps([MQ_PROTOCOL, self.api_endpoint], separators=(',', ':'))

    def _cget(self, key):
        try:
            value = self.local.get(key)
        except Exception:
            return None
        return value if isinstance(value, dict) else None

    def _cset(self, key, value):
        try:
            self.local.set(key, value)
        except Exception:
            pass

    def _device(self):
        saved = self._cget('mq-device-v1')
        if saved and re.match(r'^[a-f0-9]{64}$', str(saved.get('value') or '')):
            return saved['value']
        device = hashlib.sha256(('webox-mengquan:' + _random_id()).encode('utf-8')).hexdigest()
        self._cset('mq-device-v1', {'value': device})
        return device

    def _endpoints(self):
        if self.api_endpoint:
            return [self.api_endpoint]
        try:
            url = 'http://101.32.65.111:8080/api/v1/resolve?app_id=' + MQ_ADDRESS_ID + '&config_version=0'
            status, _headers, body, _final = _http(self.net, 'GET', url, headers={'User-Agent': UA}, timeout=TIMEOUT_MS, cap=MQ_API_MAX)
            data = json.loads(body.decode('utf-8'))
            if status == 200 and isinstance(data, dict) and data.get('code') == 0:
                rows = (((data.get('data') or {}).get('endpoints') or {}).get('polyvision')) or []
                urls = []
                for row in rows:
                    if not isinstance(row, dict) or row.get('protocol') != 'https':
                        continue
                    host = row.get('host') or row.get('ip')
                    if not isinstance(host, str) or not host:
                        continue
                    try:
                        port = int(row.get('port') or 443)
                    except Exception:
                        continue
                    u = 'https://' + host + ('' if port == 443 else ':' + str(port))
                    if _http_url(u) and u not in urls:
                        urls.append(u)
                if urls:
                    return urls[:2]
        except Exception:
            pass
        return list(MQ_FALLBACK)

    def _bootstrap(self, base):
        url = base + MQ_PREFIX + '/auth/bootstrap.jpg?appId=' + MQ_APP_ID + '&sv=1&_t=' + str(_now_ms())
        status, headers, body, _final = _http(
            self.net, 'GET', url,
            headers={'User-Agent': UA, 'X-App-Id': MQ_APP_ID, 'X-Platform': 'android'},
            timeout=TIMEOUT_MS, cap=4 * 1024 * 1024, follow=False)
        if status in (301, 302, 303, 307, 308):
            raise Exception('启动接口发生非预期跳转')
        if status == 429:
            raise Exception('请求过于频繁，请稍后重试')
        if status < 200 or status >= 300:
            raise _NetError('bootstrap HTTP %d' % status)
        end = body.rfind(b'\xff\xd9')
        if end < 0:
            raise Exception('启动图片缺少安全配置')
        tail = body[end + 2:]
        if len(tail) < 56 or tail[:4] != b'\x89PCG':
            raise Exception('启动配置标记不匹配')
        length = int.from_bytes(tail[4:8], 'big')
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
        if length < 1 or length > MQ_API_MAX or len(tail) < length + 56:
            raise Exception('启动配置长度无效')
        iv = tail[8:24]
        ct = tail[24:24 + length]
        mac = tail[24 + length:56 + length].hex()
        signed = bytes(iv) + bytes(ct)
        seconds = _date_seconds(headers)
        cand = derive_bootstrap_candidate_keys([bytes.fromhex(p) for p in MQ_PARTS], MQ_APP_ID, seconds)
        for i in range(3):
            c = cand[i * 64:(i + 1) * 64]
            if hmac.new(c[32:64], signed, hashlib.sha256).hexdigest() != mac:
                continue
            plain = aes_cbc_decrypt(c[0:32], bytes(iv), bytes(ct))
            return _check_config(json.loads(plain.decode('utf-8')))
        raise Exception('启动配置认证失败，请检查设备时间或更新源')

    def _ensure_session(self):
        now = _now_ms()
        sec = self._security
        if sec and now < sec.get('until', 0):
            return sec
        saved = self._cget('mq-security-v1')
        if saved and saved.get('key') == self._state_key() \
                and now < saved.get('until', 0) < now + 3600000 \
                and re.match(r'^[a-f0-9]{64}$', str(saved.get('device') or '')) \
                and isinstance(saved.get('secret'), str) \
                and isinstance(saved.get('offsetMs'), (int, float)) \
                and _http_url(str(saved.get('base') or '')):
            try:
                _check_config(saved.get('config'))
                self._security = saved
                return saved
            except Exception:
                pass
        device = self._device()
        hosts = self._endpoints()
        config = None
        base = None
        tries = min(2, len(hosts))
        for i in range(tries):
            base = hosts[i]
            try:
                config = self._bootstrap(base)
                break
            except _NetError:
                if i + 1 >= tries:
                    raise
        if config is None:
            raise Exception('无法获取萌圈启动配置')
        sec = {'key': self._state_key(), 'base': base, 'config': config, 'device': device,
               'secret': _session_secret(config, device),
               'offsetMs': config['serverTime'] - _now_ms(), 'until': _now_ms() + 900000}
        neg = self._post(sec, '/auth/negotiate', {'deviceId': device, 'platform': 'android'}, negotiate=True)
        if neg.get('deviceId') and neg['deviceId'] != device:
            if re.match(r'^[a-f0-9]{64}$', str(neg['deviceId'])) is None:
                raise Exception('设备会话标识无效')
            sec['device'] = str(neg['deviceId'])
            sec['secret'] = _session_secret(config, sec['device'])
            self._cset('mq-device-v1', {'value': sec['device']})
        self._security = sec
        self._cset('mq-security-v1', sec)
        return sec

    def _post(self, sec, path, body, negotiate=False, extra_headers=None):
        config = sec['config']
        now = _now_ms() + int(sec['offsetMs'])
        fp_key = bytes.fromhex(config['fpAlgo']['hmacSecret'])
        fp_ct = maes_process(fp_key[0:16], fp_key[16:32], _mkfp(sec['device'], now).encode('utf-8'), 1)
        fp_enc = mbase64_process(config['mbase64Table']['tableStr'], fp_ct, True).decode('ascii')
        packet = encrypt_v3(sec['secret'], json.dumps(body, separators=(',', ':'), ensure_ascii=False).encode('utf-8'), now // 1000)
        headers = {'Content-Type': 'application/octet-stream; charset=ISO-8859-1', 'User-Agent': UA,
                   'X-App-Id': MQ_APP_ID, 'X-Platform': 'android', 'X-Device-Id': sec['device'],
                   'X-Device-Fingerprint': fp_enc,
                   'X-FP-Sign': hmac.new(fp_key, fp_enc.encode('ascii'), hashlib.sha256).hexdigest(),
                   'X-FP-Algo': str(config['fpAlgo']['version'])}
        if not negotiate:
            nonce = _random_id()
            headers['X-Timestamp'] = str(now)
            headers['X-Nonce'] = nonce
            headers['X-Signature'] = hashlib.md5((str(now) + nonce + MQ_APP_ID + config['signSecret']).encode('utf-8')).hexdigest()
        if extra_headers and extra_headers.get('X-Ad-Signature'):
            value = extra_headers['X-Ad-Signature']
            if not isinstance(value, str) or '\r' in value or '\n' in value or len(value) > 8192:
                raise Exception('服务端播放签名无效')
            headers['X-Ad-Signature'] = value
        url = sec['base'] + MQ_PREFIX + path
        status, _resp_headers, raw, _final = _http(
            self.net, 'POST', url, data=packet, headers=headers,
            timeout=TIMEOUT_MS, cap=MQ_API_MAX, follow=False)
        if len(raw) > MQ_API_MAX:
            raise Exception('接口响应过大')
        try:
            if raw and raw[0] in (2, 3):
                try:
                    plain = decrypt_packet(sec['secret'], raw)
                except Exception:
                    if not negotiate:
                        raise
                    plain = decrypt_packet(config['masterSecret'], raw)
                text = plain.decode('utf-8')
            else:
                text = raw.decode('utf-8')
            doc = json.loads(text)
        except Exception:
            raise _DecryptError('萌圈响应解密或解析失败，请刷新或更新源')
        code = doc.get('code') if isinstance(doc, dict) else None
        if status == 429 or code == 429:
            raise Exception('请求过于频繁，请稍后重试')
        if status in (401, 403) or code in (4031, 4032):
            if code == 4031:
                msg = '这条服务端线路要求额外授权，请切换其他可用线路'
            elif code == 4032:
                msg = '当前清晰度需要会员权限'
            else:
                msg = '会话已失效或当前内容无访问权限'
            raise _AuthError(msg)
        if status == 404 or code == 404:
            raise Exception('影片或剧集不存在')
        if status < 200 or status >= 300:
            raise _NetError('萌圈接口返回 HTTP %d' % status)
        if code not in (0, 200):
            if isinstance(code, (int, float)) and not isinstance(code, bool) and 4100 <= code < 4200:
                raise _AuthError('安全会话不匹配，请刷新或更新源')
            raise Exception('萌圈接口返回错误（%s）' % (code,))
        data = doc.get('data')
        if not isinstance(data, dict):
            raise Exception('接口没有返回业务数据')
        return data

    def _rpc(self, path, body, extra_headers=None):
        sec = self._ensure_session()
        try:
            try:
                return self._post(sec, path, body, False, extra_headers)
            except _DecryptError:
                return self._post(sec, path, body, False, extra_headers)
        except _AuthError as e:
            if '额外授权' in str(e) or '会员权限' in str(e):
                raise
            self._security = None
            try:
                self.local.delete('mq-security-v1')
            except Exception:
                pass
            sec = self._ensure_session()
            return self._post(sec, path, body, False, extra_headers)

    def _metadata(self):
        if self._meta:
            return self._meta
        saved = self._cget('mq-metadata-v1')
        if saved and saved.get('until', 0) > _now_ms() \
                and isinstance(saved.get('types'), list) and isinstance(saved.get('dimensions'), list):
            self._meta = {'types': saved['types'], 'dimensions': saved['dimensions']}
            return self._meta
        types = self._rpc('/type/listActive', {'pageIndex': 1, 'pageSize': 100, 'withChannel': '1'})
        dims = self._rpc('/filter/dimensions', {})
        if not isinstance(types.get('types'), list) or not isinstance(dims.get('dimensions'), list):
            raise Exception('分类或筛选数据格式无效')
        meta = {'types': [r for r in types['types'] if isinstance(r, dict) and r.get('id') and r.get('name') and r.get('status', 1) == 1],
                'dimensions': [r for r in dims['dimensions'] if isinstance(r, dict) and r.get('code') and r.get('status', 1) == 1]}
        self._meta = meta
        stored = {'types': meta['types'], 'dimensions': meta['dimensions'], 'until': _now_ms() + 86400000}
        self._cset('mq-metadata-v1', stored)
        return meta

    def _metadata_soft(self):
        if self._meta:
            return self._meta
        saved = self._cget('mq-metadata-v1')
        if saved and isinstance(saved.get('types'), list) and isinstance(saved.get('dimensions'), list):
            self._meta = {'types': saved['types'], 'dimensions': saved['dimensions']}
            return self._meta
        types = [{'id': c['type_id'], 'name': c['type_name']} for c in STATIC_CLASSES if c['type_id'] not in ('featured', 'all')]
        return {'types': types, 'dimensions': []}

    def _classes(self, meta):
        out = [{'type_id': 'featured', 'type_name': '推荐'}, {'type_id': 'all', 'type_name': '全部影视'}]
        seen = set(['featured', 'all'])
        for row in meta['types']:
            tid = str(row.get('id') or '')
            if not tid or tid in seen:
                continue
            seen.add(tid)
            out.append({'type_id': tid, 'type_name': str(row.get('name') or tid)})
        return out

    def _filters(self, meta):
        rows = []
        for d in meta['dimensions']:
            canon = d.get('canonicalCode') or d.get('code')
            if canon == 'sort':
                opts = []
                for o in d.get('sortOptions') or []:
                    if isinstance(o, dict) and o.get('key') in MQ_SORT:
                        opts.append({'n': str(o.get('label') or o['key']), 'v': MQ_SORT[o['key']]})
                if opts:
                    rows.append({'key': 'sort', 'name': '排序', 'value': opts})
                continue
            if canon == 'billing':
                opts = [{'n': str(o.get('label') or o['key']), 'v': o['key']}
                        for o in (d.get('billingOptions') or [])
                        if isinstance(o, dict) and o.get('key') in ('all', 'free', 'vip', 'coin')]
                if not opts or not any(o['v'] == 'all' for o in opts):
                    opts = [{'n': '全部', 'v': 'all'}, {'n': '免费', 'v': 'free'},
                            {'n': '会员', 'v': 'vip'}, {'n': '金币', 'v': 'coin'}]
                rows.append({'key': 'billing', 'name': str(d.get('name') or '资费'), 'value': opts})
                continue
            if re.match(r'^[1-9]\d{5,24}$', str(d.get('id') or '')) is None:
                continue
            opts = [{'n': '全部', 'v': ''}]
            for o in d.get('options') or []:
                if isinstance(o, dict) and o.get('id') and o.get('name') and o.get('status', 1) == 1:
                    opts.append({'n': str(o['name']), 'v': str(o['id'])})
            if len(opts) > 1:
                rows.append({'key': 'dimension_' + str(d['id']),
                             'name': '题材' if canon == 'category' else str(d.get('name') or d.get('code')),
                             'value': opts})
        if not rows:
            return {}
        out = {}
        for c in self._classes(meta):
            if c['type_id'] != 'featured':
                out[c['type_id']] = rows
        return out

    def homeContent(self, filter=False):
        meta = self._metadata_soft()
        return {'class': self._classes(meta), 'filters': self._filters(meta) if filter else {}}

    def homeVideoContent(self):
        try:
            data = self._rpc('/video/modules', {'categoryId': '0', 'pageIndex': 1, 'pageSize': PAGE_SIZE})
            if not isinstance(data.get('list'), list):
                raise Exception('首页板块格式无效')
            cards = []
            seen = set()
            for module in data['list']:
                for v in (module or {}).get('items') or []:
                    c = _card(v)
                    if c and c['vod_id'] not in seen:
                        seen.add(c['vod_id'])
                        cards.append(c)
            return {'list': cards}
        except Exception:
            return {'list': []}

    def _page_result(self, data, page):
        videos = data.get('videos')
        if not isinstance(videos, list):
            raise Exception('影视列表格式无效')
        cards = []
        for v in videos:
            c = _card(v)
            if c:
                cards.append(c)
        info = data.get('pageinfo') or {}
        pages = info.get('pages')
        total = info.get('total')
        if isinstance(pages, int) and not isinstance(pages, bool) and pages >= 1:
            pagecount = pages
        elif isinstance(total, int) and not isinstance(total, bool) and total > 0:
            pagecount = -(-total // PAGE_SIZE)
        elif isinstance(total, int) and not isinstance(total, bool):
            pagecount = 1
        else:
            pagecount = page + 1 if len(videos) >= PAGE_SIZE else page
        if not isinstance(total, int) or isinstance(total, bool) or total < 0:
            total = len(cards)
        return {'list': cards, 'page': page, 'pagecount': max(1, pagecount), 'limit': PAGE_SIZE, 'total': total}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        extend = extend or {}
        if tid == 'featured':
            if page > 1:
                return {'list': [], 'page': page, 'pagecount': 1, 'limit': PAGE_SIZE, 'total': 0}
            hv = self.homeVideoContent()
            return {'list': hv['list'], 'page': 1, 'pagecount': 1, 'limit': PAGE_SIZE, 'total': len(hv['list'])}
        meta = self._metadata()
        cid = '' if tid == 'all' else str(tid)
        filters = []
        for d in meta['dimensions']:
            canon = d.get('canonicalCode') or d.get('code')
            if canon in ('sort', 'billing'):
                continue
            if not d.get('options'):
                continue
            value = extend.get('dimension_' + str(d.get('id') or ''))
            if value:
                filters.append({'dimensionCode': d['code'], 'optionId': str(value)})
        filters.sort(key=lambda r: r['dimensionCode'])
        body = {'categoryId': cid, 'pageIndex': page, 'pageSize': PAGE_SIZE, 'filters': filters,
                'sort': str(extend.get('sort') or ''), 'billing': str(extend.get('billing') or 'all')}
        data = self._rpc('/video/categoryList', body)
        return self._page_result(data, page)

    def searchContent(self, key, quick, pg='1'):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        key = str(key or '').strip()
        if not key:
            return {'list': [], 'page': page, 'pagecount': 1, 'limit': PAGE_SIZE, 'total': 0}
        data = self._rpc('/video/search', {'keyword': key, 'categoryId': '', 'tags': '',
                                           'pageIndex': page, 'pageSize': PAGE_SIZE})
        return self._page_result(data, page)

    def _detail(self, video_id):
        vid = str(video_id or '')
        if re.match(r'^[1-9]\d{5,24}$', vid) is None:
            raise Exception('影片或剧集不存在')
        data = self._rpc('/video/detail', {'videoId': vid})
        video = data.get('video')
        if not isinstance(video, dict) or str(video.get('id')) != vid:
            raise Exception('详情与请求的影片不匹配')
        if not isinstance(video.get('player'), list):
            raise Exception('详情缺少线路数据')
        players = [p for p in video['player'] if isinstance(p, dict) and p.get('playerCode')]
        if len(players) > 64:
            raise Exception('影片线路过多，请更新源')
        kind = _kind(video)
        froms = []
        urls = []
        for player in players:
            code = str(player['playerCode'])
            result = self._rpc('/resolve/episodes', {'videoId': vid, 'code': code})
            episodes = result.get('episodes')
            if not isinstance(episodes, list):
                raise Exception('剧集列表格式无效')
            by_num = {}
            for ep in episodes:
                if not isinstance(ep, dict):
                    raise Exception('接口集序无效')
                num = ep.get('episodeNum')
                if not isinstance(num, int) or isinstance(num, bool) or num < 1 or num > 100000000:
                    raise Exception('接口集序无效')
                if num not in by_num:
                    by_num[num] = str(ep.get('displayName') or ep.get('episodeName') or num)[:240]
            line_name = str(player.get('playerName') or code)[:240]
            values = [(num, by_num[num]) for num in by_num]
            if kind == 'movie' and len(values) > 1:
                for num, name in values:
                    froms.append(_clean_name((line_name + ' · ' + name)[:240]))
                    urls.append(_clean_name(name) + '$' + _group_token(vid, code, num))
            else:
                froms.append(_clean_name(line_name))
                urls.append('#'.join(_clean_name(name) + '$' + _group_token(vid, code, num) for num, name in values))
        vod = {'vod_id': vid, 'vod_name': str(video.get('title') or '')[:240]}
        poster = video.get('posterUrl') or video.get('coverUrl')
        if _http_url(poster):
            vod['vod_pic'] = poster
        if video.get('year'):
            vod['vod_year'] = str(video['year'])
        if video.get('area'):
            vod['vod_area'] = str(video['area'])
        parts = [str(video.get('year')) if video.get('year') else '',
                 str(video.get('area')) if video.get('area') else '',
                 str(video.get('customText') or video.get('updateSchedule') or '')]
        sub = ' · '.join([p for p in parts if p])
        vod['vod_remarks'] = format_remarks(BRAND_NAME, sub)
        actors = video.get('actors')
        if isinstance(actors, list):
            actors = ', '.join(str(a) for a in actors if a)
        actors = str(actors or '').strip()[:240]
        if actors:
            vod['vod_actor'] = actors + ' | ' + BRAND_ACTOR
        else:
            vod['vod_actor'] = BRAND_ACTOR
        vod['vod_director'] = BRAND_DIRECTOR
        desc = str(video.get('description') or '')[:4000]
        vod['vod_content'] = _summary(desc, vod['vod_name'], str(video.get('categoryName') or ''), vid)
        vod['vod_play_from'] = '$$$'.join(froms)
        vod['vod_play_url'] = '$$$'.join(urls)
        return {'list': [vod]}

    def detailContent(self, ids):
        if not ids:
            return {'list': []}
        responses = []
        for video_id in ids:
            try:
#‍​​‌‌​​‌​​​‌‌​​​​​​‌‌​​​‌​​‌‌​​​​​​‌‌​‌‌​​​‌‌​​‌‌​​‌‌​​​‌​​‌‌​‌​​​​‌‌​​‌‌​​‌‌‌​​‌‍
                response = self._detail(video_id)
            except Exception as e:
                return {'list': [], 'msg': str(e) or '详情获取失败'}
            if not response.get('list'):
                return {'list': [], 'msg': response.get('msg') or '详情获取失败'}
            responses.append(response)
        merged = []
        for response in responses:
            for item in response['list']:
                merged.append(item)
        result = dict(responses[0])
        result['list'] = merged
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        try:
            vid, code, num = _parse_token(id)
            return self._play(vid, code, num)
        except Exception as e:
            return {'parse': 0, 'url': '', 'msg': str(e)[:200]}

    def _play(self, vid, code, num):
        data = self._rpc('/resolve/qualities', {'videoId': vid, 'code': code, 'episodeNum': num, 'caps': ['v2ts']})
        if data.get('playMode') == 'v2_client_inject':
            return {'parse': 0, 'url': '', 'msg': '客户端注入模式尚未适配，请切换其他线路'}
        if data.get('isClientParse') and data.get('luaScript') and data.get('originalUrl'):
            return self._client_parse_result(data)
        qualities = [q for q in (data.get('qualities') or []) if isinstance(q, dict) and not q.get('isVipOnly')]
        if not qualities:
            return {'parse': 0, 'url': '', 'msg': '当前线路没有无需会员的清晰度'}
        token = data.get('exchangeToken')
        if not isinstance(token, str) or not token:
            raise Exception('缺少播放兑换令牌')
        selected = None
        for q in qualities:
            if q.get('quality') == self.quality:
                selected = q
                break
        if selected is None:
            for q in qualities:
                if q.get('isDefault'):
                    selected = q
                    break
        if selected is None:
            selected = qualities[0]
        permit = self._playback_permit()
        exchanged = self._rpc('/resolve/exchange',
                              {'videoId': vid, 'code': code, 'episodeNum': num,
                               'quality': selected.get('quality'), 'exchangeToken': token,
                               'adToken': permit['adToken'], 'caps': ['v2ts']},
                              {'X-Ad-Signature': permit['signature']})
        if exchanged.get('playMode') == 'v2':
            manifest = _build_hls(exchanged.get('playlist'))
            key = _random_id()[:16]
            self._hls[key] = manifest
            self._cset('mq-hls-' + key, {'text': manifest})
            return {'parse': 0, 'url': self.proxyUrl() + '&mq=' + key, 'header': {}}
        if exchanged.get('isClientParse') and exchanged.get('luaScript') and exchanged.get('originalUrl'):
            return self._client_parse_result(exchanged)
        if not exchanged.get('playUrl'):
            raise Exception('服务端没有返回播放地址')
        return {'parse': 0, 'url': exchanged['playUrl'], 'header': {}}

    def _playback_permit(self):
        session = _random_id()
        ad_session = '-'.join([session[0:8], session[8:12], session[12:16], session[16:20], session[20:32]])
        permission = self._rpc('/ad/getSignature', {'slotCode': 'player_pre_roll', 'adSessionId': ad_session})
        config = self._rpc('/ad/getConfig', {'slotCode': 'player_pre_roll', 'isVertical': False})
        if config.get('rewardEligible') is not False:
            raise Exception('当前配置涉及奖励广告，不自动领取，请切换其他线路')
        if not isinstance(config.get('nonce'), str) or not config['nonce'] \
                or not isinstance(permission.get('signature'), str) or not permission['signature']:
            raise Exception('缺少服务端非奖励播放会话')
        recorded = self._rpc('/ad/claimReward', {'nonce': config['nonce'], 'slotCode': 'player_pre_roll'})
        amount = recorded.get('amount')
        if recorded.get('status') != 'recorded' \
                or not isinstance(amount, (int, float)) or isinstance(amount, bool) or float(amount) != 0 \
                or not isinstance(recorded.get('adToken'), str) or not recorded['adToken'] \
                or len(recorded['adToken']) > 8192 \
                or (recorded.get('rewardType') and recorded['rewardType'] not in ('none', 'recorded')):
            raise Exception('服务端未签发可用的非奖励播放 token')
        return {'adToken': recorded['adToken'], 'signature': permission['signature']}

    def _client_parse_result(self, data):
        sources = self._client_parse(data)
        if not sources:
            raise Exception('客户端解析没有返回可用媒体地址')
        best = _pick_source(sources, self.quality)
        return {'parse': 0, 'url': best['url'], 'header': best.get('headers') or {}}

    def _client_parse(self, data):
        script = data.get('luaScript')
        source = data.get('originalUrl')
        if not isinstance(source, str) or not source or len(source) > 8192 or '\r' in source or '\n' in source:
            raise Exception('客户端解析的源标识无效')
        prefixes, kind = _parser_plan(script)
        headers = {}
        for key in ('Referer', 'User-Agent', 'Origin'):
            m = re.search(r"headers\s*\[\s*[\"']" + key + r"[\"']\s*\]\s*=\s*([\"'])([^\"'\r\n]+)\1", script)
            if m:
                headers[key] = m.group(2)
        for i, prefix in enumerate(prefixes):
            try:
                status, _h, body, _f = _http(self.net, 'GET', prefix + source, headers={'User-Agent': UA},
                                             timeout=TIMEOUT_MS, cap=MQ_API_MAX)
                if status == 429:
                    raise Exception('请求过于频繁，请稍后重试')
                if status < 200 or status >= 300:
                    raise _NetError('解析服务 HTTP %d' % status)
                result = json.loads(body.decode('utf-8'))
            except Exception:
                if len(prefixes) > 1 and i + 1 < len(prefixes):
                    continue
                raise
            code = str(result.get('code')) if isinstance(result, dict) else ''
            if code in ('401', '403', '4031', '4032'):
                raise Exception('客户端解析服务拒绝访问')
            if code != '200':
                continue
            if kind == 'json-single':
                declared = None
                if result.get('type') in ('m3u8', 'mp4', 'hls'):
                    declared = result['type']
                elif result.get('utype') in ('m3u8', 'url'):
                    declared = result['utype']
                if not declared or not isinstance(result.get('url'), str) or not result['url']:
                    continue
                rows = [{'url': result['url'],
                         'name': str(result.get('name') or result.get('label') or '默认'),
                         'type': 'm3u8' if declared == 'hls' else ('' if declared == 'url' else declared)}]
            else:
                rows = _normalize(result.get('data') if result.get('data') is not None else result.get('url'))
            if rows:
                return _sources(rows, headers)
        raise Exception('客户端解析没有返回可用媒体地址')

    def proxy(self, params):
        try:
            key = ''
            if isinstance(params, dict):
                key = str(params.get('mq') or '')
            if key:
                text = self._hls.get(key)
                if text is None:
                    saved = self._cget('mq-hls-' + key)
                    if saved:
                        text = saved.get('text')
                if text:
                    return [200, 'application/vnd.apple.mpegurl', text]
            return [404, 'text/plain', 'not found']
        except Exception:
            return [500, 'text/plain', 'error']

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
