"""Convert BIDSleep wearable measurements into 30-second feature tokens."""
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
from scipy.io import loadmat

WINDOW = 30
CONTEXT = 11
STAGES = ('W', 'N1', 'N2', 'N3', 'R')
CHANNELS = ('HR',)
STATS = ('mean', 'std', 'min', 'max')


def recording_labels(path):
    values = loadmat(path, squeeze_me=True, variable_names=['recStart', 'expert_label'])
    origin = datetime.fromisoformat(values['recStart']).replace(tzinfo=ZoneInfo('America/New_York'))
    labels = np.asarray(values['expert_label']).reshape(-1)
    return origin.timestamp(), labels


def samples(path, columns):
    data = np.loadtxt(path, delimiter=',', ndmin=2, encoding='utf-8-sig')
    if data.shape[1] != columns or not np.isfinite(data).all():
        raise ValueError(f'{path.name}: expected {columns} finite numeric columns')
    return data[np.argsort(data[:, 0], kind='stable')]


def features(hr, origin, count):
    result = np.full((count, len(STATS)), np.nan, dtype=np.float32)
    edges = origin + WINDOW * np.arange(count + 1)
    valid_hr = hr[(hr[:, 1] >= 25) & (hr[:, 1] <= 240)]
    hr_edges = np.searchsorted(valid_hr[:, 0], edges)
    for i in range(count):
        pulse = valid_hr[hr_edges[i]:hr_edges[i + 1], 1]
        if pulse.size >= 2:
            result[i] = pulse.mean(), pulse.std(), pulse.min(), pulse.max()
    return result


def context_tokens(tokens, centers, mean, scale):
    indices = centers[:, None] - np.arange(CONTEXT - 1, -1, -1)
    raw = tokens[np.maximum(indices, 0)]
    valid = (indices >= 0) & np.isfinite(raw).all(axis=2)
    normalized = np.where(valid[:, :, None], (raw - mean) / scale, 0)
    return normalized.astype(np.float32), ~valid
