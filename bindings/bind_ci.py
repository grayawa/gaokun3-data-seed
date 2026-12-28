"""Install a verified offline build of the original six-volume policy in an empty workspace."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import uuid

def stage(out, cfg, layout, inputs):
    def require(ok, message):
        if not ok:
            raise RuntimeError(message)
    def fields(data):
        return "{" + ",".join(map(str, data)) + "}"
    raw = (inputs / "System.vroot").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == "8be166b8127aaca8d2b668909c1fa5328f3a26ed53ff3b94fdf2045d555c3b78", "volume policy mismatch")
    require(struct.unpack_from("<8sQQQ",raw) == (b"VROOTB01",1,3,len(raw)), "invalid VROOT header")
    store = uuid.UUID(layout["container"])
    guid = uuid.UUID("bc7f75c9-4409-4704-829e-a929708bf65c")
    header = ["#pragma once", "namespace GkImages {", "struct Image {unsigned index,position,records; const char *uuid; uint8_t digest[48];};",
              "constexpr uint8_t storeId[]=" + fields(store.bytes) + ";",
              "constexpr uint8_t storeGuid[]=" + fields(guid.bytes_le) + ";", "constexpr Image volumes[]={"]
    require(layout["bytes"] == 135967801344 and layout["data"] == "E7B1C4A2-8280-4A01-9D3E-6A0C00160001", "incorrect layout")
    roots, cursor = [], 80
    for i, name in enumerate(("os","systemos","app")):
        pos, size = struct.unpack_from("<QQ", raw, 32+16*i)
        require(pos == cursor and size % 40 == 0, "invalid policy extent")
        cursor += size
        table = raw[pos:cursor]
        blocks = 0
        for start, count, digest in struct.iter_unpack("<II32s",table):
            require(0 < count <= 32 and 0 < start and (start+count)*4096 <= layout["bytes"], "invalid block run")
            blocks += count
        sha = cfg[name + "_image_sha256"]
        uid = layout[name]
        require(cfg[name + "_volume_uuid"] == uid, "unexpected volume")
        stamp = hashlib.sha384(b"Gaokun3/26C62/APFS" + uuid.UUID(uid).bytes + bytes.fromhex(sha) + table).digest()
        header.append(f'{{{6+i},{pos-80},{size//40},"{uid}",{fields(stamp)}}},')
        roots.append(dict(role=name, slot=6+i, volume=uid, records=size//40, sha256=sha, apfs_blocks=blocks))
    require(cursor == len(raw), "trailing bytes")
    header.extend(["};", f"constexpr unsigned hashBytes={len(raw)-80}, prefix=80;", "constexpr uint8_t policyDigest[]=" + fields(hashlib.sha256(raw).digest()) + ";","}"])
    data = ("\n".join(header) + "\n").encode()
    require(hashlib.sha256(data).hexdigest() == "71ffde0b56526e8c9ac4f5caab9c95707678ecab8ef53b91256e3ead3bdc2014", "original header mismatch")
    # Keep the original header check above. Match shared_apfs.build's two
    # additional layout constants for rework using the verified geometry.
    header[3:3] = [
        f'constexpr const char *dataUuid = "{layout["data"]}";',
        f"constexpr uint64_t storeSectors = {layout['bytes'] // 512}ULL;",
    ]
    data = ("\n".join(header) + "\n").encode()
    out.mkdir(parents=True, exist_ok=True)
    (out / "GaokunImages.h").write_bytes(data)
    (out / "System.vroot").write_bytes(raw)
    (out / "roots.json").write_text(json.dumps(roots, indent=2))
    print("Bound three immutable volumes to the offline six-volume layout")

