#!/usr/bin/env python3
"""Retrieve the CC BY 4.0 UCSD source, verify its pinned hash, and extract safely.

The original source is not bundled in the public extension. Attribution and the
provider URL are recorded in PROTOCOL.json and README.md. No third-party source
code, including the optional Abaqus model in the provider ZIP, is executed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--package",type=Path,default=Path(__file__).parent)
    args=parser.parse_args()
    protocol=json.loads((args.package/"PROTOCOL.json").read_text())
    source=protocol["source"]
    args.destination.mkdir(parents=True,exist_ok=True)
    archive=args.destination/"archive.zip"
    if not archive.exists():
        request=urllib.request.Request(source["download_url"],headers={"User-Agent":"56H2B-public-record-replay/1"})
        with urllib.request.urlopen(request,timeout=120) as response:
            data=response.read()
        if hashlib.sha256(data).hexdigest()!=source["archive_sha256"]:
            raise ValueError("Downloaded source SHA-256 differs from the frozen record")
        with archive.open("xb") as stream:
            stream.write(data)
    data=archive.read_bytes()
    if len(data)!=source["archive_bytes"] or hashlib.sha256(data).hexdigest()!=source["archive_sha256"]:
        raise ValueError("Source archive size or SHA-256 mismatch")
    if hashlib.md5(data).hexdigest()!=source["archive_md5"]:
        raise ValueError("Provider MD5 mismatch")
    target=(args.destination/"source").resolve()
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        for item in zipped.infolist():
            path=(target/item.filename).resolve()
            if not path.is_relative_to(target) or (item.external_attr>>16)&0o170000==0o120000:
                raise ValueError("Unsafe source ZIP member")
        zipped.extractall(target)
    print(json.dumps({"status":"PINNED_SOURCE_VERIFIED","source_directory":str(target),
        "sha256":source["archive_sha256"],"licence":source["licence"]},indent=2))


if __name__=="__main__":
    main()
