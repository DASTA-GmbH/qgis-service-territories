"""Build a reproducible installation ZIP from an explicit file list."""
from configparser import ConfigParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parent
src = root / 'dasta_service_territories'
files = ('LICENSE', 'README.md', 'README.de.md', '__init__.py', 'layers.py', 'icon.svg',
         'metadata.txt', 'planner.py', 'plugin.py', 'sample.geojson')
metadata = ConfigParser(interpolation=None)
metadata.read(src / "metadata.txt", encoding="utf-8")
version = metadata["general"]["version"]
archive = root / f"{src.name}-{version}.zip"
with ZipFile(archive, "w") as package:
    for name in sorted(files):
        info = ZipInfo(f"{src.name}/{name}", date_time=(2026, 12, 22, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        package.writestr(info, (src / name).read_bytes())
with ZipFile(archive) as package:
    assert package.testzip() is None
    for name in files:
        assert package.read(f"{src.name}/{name}") == (src / name).read_bytes()
    print(archive.name, len(package.namelist()), "files, contents verified")
