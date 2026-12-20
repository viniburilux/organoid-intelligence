"""Extract the public Itatani fs363-org0.mat member to the Signal Bench JSON.

Usage: python extract_itatani.py Indiv_organoids.zip > recording.json
Dependency: h5py. The archive is CC BY 4.0, Naoya Itatani (2026),
https://doi.org/10.5281/zenodo.18298694. Obtain it from the Zenodo record.
"""
import hashlib
import io
import json
import math
import pathlib
import sys
import zipfile

import h5py

MEMBER = 'fs363-org0.mat'
SHA256 = '5b1462de9c7cbcf3803cf460cf00c0c5ea4ef56c32a84e67a121a9daaefa943c'
COUNTS = [297, 134, 14, 1166, 1183, 390, 473, 560]


def extract(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            choices = [m for m in archive.infolist() if m.filename == MEMBER]
            if len(choices) != 1 or choices[0].file_size != 90568:
                raise ValueError('Expected exactly one 90,568-byte source member')
            blob = archive.read(choices[0])
    else:
        blob = pathlib.Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest() != SHA256:
        raise ValueError('Source member does not match the pinned version')
    with h5py.File(io.BytesIO(blob), 'r') as f:
        def refs(key):
            return [f[r][()].ravel() for r in f[key][()].ravel()]
        ids = [int(x) for x in f['metadata/channel_ids'][()].ravel()]
        duration = float(f['metadata/recording_duration'][0, 0])
        times, amps = refs('spike_times'), refs('amplitudes')
        if ids != list(range(8)) or duration != 400 or [len(x) for x in times] != COUNTS or [len(x) for x in amps] != COUNTS:
            raise ValueError('Unexpected channel layout, recording duration or event counts')
        result = [[round(float(v), 6) for v in ch] for ch in times]
        for ch in result:
            if any(not math.isfinite(v) or not 0 <= v < duration for v in ch) or any(x > y for x, y in zip(ch, ch[1:])):
                raise ValueError('Data outside file timebase or out of order')
        return {'ids': ids, 'seconds': duration, 'spikes': result}


if __name__ == '__main__':
    print(json.dumps(extract(sys.argv[1]), separators=(',', ':')))
