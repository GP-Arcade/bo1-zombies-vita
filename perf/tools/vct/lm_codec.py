"""Decode / encode a converted zone's secondary lightmaps (see eboot world shader, perf/VCT_LIGHTING.md):
secondary R5G6B5 (W x 2H): top half row y = colour of component 1, bottom half (H + y) = component 2; G encodes direction.
secondary B G16R16 (W x H): first u16 = brightness 1, second u16 = brightness 2, each x 31.875 / 65535.
light = b1 * (4R, 2(1-R-B), 4B)_top + weight * b2 * (...)_bottom, weight = 0.4 + 0.6 exp(-|dir|^2), dir = (top.g, bottom.g)*4-2."""
import numpy as np
def dec565(raw, w, h):
    a = np.frombuffer(raw, '<u2').reshape(h, w).astype(np.int32)
    return np.stack([(a >> 11) & 31, (a >> 5) & 63, a & 31], -1).astype(np.float32) / np.array([31, 63, 31], np.float32)
def enc565(c):
    q = np.rint(np.clip(c, 0, 1) * np.array([31, 63, 31], np.float32)).astype(np.uint16)
    return ((q[..., 0] << 11) | (q[..., 1] << 5) | q[..., 2]).astype('<u2').tobytes()
def decB(raw, w, h):
    a = np.frombuffer(raw, '<u2').reshape(h, w, 2).astype(np.float32)
    return a * (31.875 / 65535.0)
def encB(b):
    return np.rint(np.clip(b / 31.875, 0, 1) * 65535.0).astype('<u2').tobytes()
def colour(c):
    R, B = c[..., 0], c[..., 2]
    return np.stack([4 * R, np.maximum(2 * (1 - R - B), 0), 4 * B], -1)
def light(sec, secb, w, h):
    top, bot = sec[:h], sec[h:]
    b = secb; d = np.stack([top[..., 1], bot[..., 1]], -1) * 4 - 2
    wt = np.exp(-(d * d).sum(-1)) * 0.6 + 0.4
    return b[..., 0:1] * colour(top) + (wt * b[..., 1])[..., None] * colour(bot), top, bot
def encode_top(L_target, top):
    """new top-half colour (R, B re-encoded, G kept) and brightness 1 so that b1 * colour(top) == L_target (rgb, >= 0)."""
    r, g, b = L_target[..., 0], L_target[..., 1], L_target[..., 2]
    den = g + (r + b) / 2
    k = np.where(den > 1e-6, 2.0 / np.maximum(den, 1e-6), 1.0)          # colour vector = k * L, R = k r / 4, B = k b / 4
    R = np.clip(k * r / 4, 0, 1); Bc = np.clip(k * b / 4, 0, 1)
    b1 = np.where(den > 1e-6, 1.0 / k, 0.0)
    new = top.copy(); new[..., 0] = R; new[..., 2] = Bc
    return new, b1
