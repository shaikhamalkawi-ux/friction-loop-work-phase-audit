"""Read either exact retained E1 wrapper or its nested UCSD archive.
No new source acquisition. Never accepts an unregistered replacement archive.
"""
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
import io, zipfile
OUTER_SHA='e92805b3b4e993957e15dafb78b8690abe72ffc6c29c0d4f14e0e00464f24610'
INNER_SHA='84b3a71266d6f80ea95240cbc946820d350b475ce99fc6433c485df6c3e9d944'
NESTED='UCSD/56H2B_UCSD_External_Recorded_Work_Validation_PRIVATE.zip'
PROVIDER_SHA='087fb4647344d07833f542475c71cb0c4d64b1f62b59cb44435cc1ad5cc99d46'
def sha(b): return sha256(b).hexdigest()
@contextmanager
def open_ucsd(source_zip):
    b=Path(source_zip).read_bytes(); h=sha(b)
    if h==OUTER_SHA:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if z.testzip() is not None: raise ValueError('E1 ZIP integrity failure')
            b=z.read(NESTED)
    elif h!=INNER_SHA:
        raise ValueError('Source package not the locked E1 outer or UCSD inner archive')
    if sha(b)!=INNER_SHA: raise ValueError('UCSD inner archive identity mismatch')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if z.testzip() is not None: raise ValueError('UCSD inner ZIP integrity failure')
        if sha(z.read('provider-source/archive.zip'))!=PROVIDER_SHA:
            raise ValueError('Provider ZIP identity mismatch')
        yield z
