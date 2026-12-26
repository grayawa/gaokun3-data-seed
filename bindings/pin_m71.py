"""Re-stage the exact signed M71 GPU bundle for driver-only builds."""
from pathlib import Path
import hashlib
import struct
import sys
import zipfile
import zlib

archive=Path(sys.argv[1])
if hashlib.sha256(archive.read_bytes()).hexdigest() != "51f1c1bc55df378d68ce929d6454d6a8a3cf58bdb42dd55365ee04146f56c206":
    raise ValueError("not M71")
with zipfile.ZipFile(archive) as z:
    data=z.read("native/Desktop.gpuaddon")
    receipt=z.read("nm_a690_plugin/bundle-receipt.json")
assert hashlib.sha256(data).hexdigest()=="dd0933e920712cd37b539f02497aebf00e212a11f75488bab7229962740e9e92"
out=Path(".build/nm_a690_plugin")
out.mkdir(parents=True,exist_ok=True)
prefix="GPUBundles/NativeAdrenoMetal.bundle/Contents/"
expected={"Info.plist","Resources/gpu-build.json","MacOS/NativeAdrenoMetal","_CodeSignature/CodeResources"}
at=24
for i in range(6):
    n,mode,size,packed=struct.unpack_from("<IIQQ",data,at)
    at+=24
    key=data[at:at+n-1].decode()
    at+=(n+7)&~7
    payload=zlib.decompress(data[at:at+packed])
    at+=(packed+7)&~7
    assert len(payload)==size
    if key.startswith(prefix):
        expected.remove(key[len(prefix):])
        dest=out/key[len("GPUBundles/"):]
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(payload)
        dest.chmod(mode)
assert not expected and at==len(data)
(out/"bundle-receipt.json").write_bytes(receipt)

