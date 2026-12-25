"""The voice comes first (owner, 26 Dec 2026: "music ki awaz slow rakha karo and bolny waly ki awaz zada hu"). In every video of every channel.
under(voice, x, sr, talk, gap): turns music or effects x down so that it is never louder than `talk` dB compared with the voice while
somebody speaks, and `gap` dB in the pauses. Quiet parts of x stay as they are. Mono or stereo x, any length."""
import numpy as np

MUSIC, FX = (-21, -14), (-12, -5)   # dB against the voice: (while speaking, in pauses)


def _mean(x, k):   # moving average, same length
    k = max(1, int(k)); c = np.cumsum(np.r_[0.0, np.pad(x.astype(np.float64), (k // 2, k - k // 2 - 1), mode='edge')]); return (c[k:] - c[:-k]) / k


def under(voice, x, sr, talk=-21, gap=-14, win=.4):
    x = np.asarray(x); n = len(x); v = np.zeros(n); m = min(n, len(voice)); v[:m] = np.asarray(voice)[:m]
    on = np.abs(v) > .01
    if not on.any() or n < 2: return x
    ref = np.sqrt((v[on] ** 2).mean()); act = np.clip(_mean(on.astype(float), .5 * sr) * 5, 0, 1); act = _mean(act, .25 * sr)   # speech, with soft edges
    mono = x if x.ndim == 1 else np.sqrt((x ** 2).mean(1)); lev = np.sqrt(np.maximum(_mean(mono ** 2, win * sr), 1e-12))
    g = np.minimum(1, ref * 10 ** ((gap + (talk - gap) * act) / 20) / lev); g = _mean(g, .12 * sr)
    return x * (g if x.ndim == 1 else g[:, None])
