"""Stream the selected CI91 link inputs to the encryption process."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile

root = Path("port/.build").resolve()
listing, = (root / "gaokun3/gaokun3").glob(
    "*/*/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/link.filelist")
obj = listing.parent
tree = obj.parents[3]
assert tree.name == "tree"
files = {listing}
for line in listing.read_text().splitlines():
    if not line.strip():
        continue
    item = (obj / line.strip()).resolve()
    if not item.is_relative_to(tree / "build") or not item.name.endswith((".o", ".co", ".cpo")):
        raise ValueError(item.name)
    files.add(item)
if len(files) < 900:
    raise ValueError("incomplete XNU link list")
for name in ("lastkernelconstructor.o", "lastkerneldataconst.o", "nonlto.o",
             "version.o", "all-alias.exp", "symbolsets.plist", ".LDFLAGS"):
    if (obj / name).is_file():
        files.add(obj / name)
for pattern in ("build/*/*.a", ".cache/fakeroot/usr/local/lib/kernel/*.a",
                "build/gaokun3/*.o", "build/gaokun3/*.h", "build/gaokun3/*.inc",
                "build/armcpu/*.h", "build/xnu/ios-obj/**/*.h",
                "build/xnu/ios-obj/**/*.inc", "build/xnu/ios-obj/**/*.defs",
                "build/xnu/ios-obj/**/IOPlatformExpert.cpo.json"):
    files.update(p for p in tree.glob(pattern) if p.is_file())
for pattern in ("native/*/*IR3.inc", "native/rotate/GaokunRotate.ll",
                "src/GopFramebuffer/NativeHalfCodes.h"):
    files.update(root.glob(pattern))
for required in (obj / ".LDFLAGS", tree / "build/gaokun3/libGaokunEntry.a"):
    if required not in files:
        raise ValueError(required.name)
digests = {}
with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz", dereference=True) as tar:
    for path in sorted(files):
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError(path.name)
        name = str(path.relative_to(tree.parent if path.is_relative_to(tree) else root))
        data = path.read_bytes()
        digests[name] = hashlib.sha256(data).hexdigest()
        info = tarfile.TarInfo(name)
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    meta = json.dumps(dict(origin=str(tree), commit=os.environ["GITHUB_SHA"],
                           files=digests), sort_keys=True).encode()
    info = tarfile.TarInfo("cache91.json")
    info.size = len(meta)
    tar.addfile(info, io.BytesIO(meta))
print("Archived", len(digests), "build inputs", file=sys.stderr)
