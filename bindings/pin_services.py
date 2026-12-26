"""Reuse the signed D39 service build pinned to the installed Data volume."""
from pathlib import Path
import hashlib
import shutil

here = Path(__file__).resolve().parent
lib = Path("tools/_lib")
pins = {
    "gaokun-osk": "b41dbd6850d5b1f8b3a214304b5d971fc8a7156e541c98846f4c8e5505a165d6",
    "unixnu-absentd": "e94b15899b397a1ffa5228d5b0ca46b322d0a062d788e7861afe60ab9efd6021",
    "unixnu-wpa_supplicant": "021f5d9c529c519aa66d555e27efd32093fda0a0e914474ede3f09729e0f642f",
}
for name, expected in pins.items():
    if hashlib.sha256((here / "services" / name).read_bytes()).hexdigest() != expected:
        raise ValueError(name)

def stage(path, start, end, body):
    s = path.read_text()
    i = s.index(start, s.index("def stage(out):"))
    j = s.index(end, i)
    new = s[:i] + body + s[j:]
    compile(new, str(path), "exec")
    path.write_text(new)

stage(lib / "osk.py", '        ent = work / "agent.entitlements"', '        (work / PLIST).write_bytes', '''        import shutil
        shutil.copyfile(Path.cwd().parent / "bindings/services" / EXE, work / EXE)
        (work / EXE).chmod(0o755)
        require(digest(work / EXE) == "b41dbd6850d5b1f8b3a214304b5d971fc8a7156e541c98846f4c8e5505a165d6", "D39 OSK drift")
''')
stage(lib / "wifi/services.py", '        mod = t/"module"', '        check_installed_services(t)', '''        for filename in (ABSENT, SUPPLICANT):
            shutil.copyfile(Path.cwd().parent / "bindings/services" / filename, t / filename)
            (t / filename).chmod(0o755)
            require(hashlib.sha256((t / filename).read_bytes()).hexdigest() == SERVICE_SHA256[filename], "installed service drift")
''')

