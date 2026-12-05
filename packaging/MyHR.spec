# Build with PyInstaller from the repository root.
from PyInstaller.utils.hooks import collect_data_files, copy_metadata
from pathlib import Path
import sys

root = Path(SPECPATH).parent

datas = [
    (str(root / 'src/ui/assets'), 'src/ui/assets'),
] + collect_data_files('qtawesome')
python_license = next((Path(sys.base_prefix) / name for name in ('LICENSE_PYTHON.txt', 'LICENSE.txt')
                       if (Path(sys.base_prefix) / name).is_file()), None)
if python_license is None:
    raise SystemExit('Python license file was not found in the base installation')
datas.append((str(python_license), 'licenses/python'))
for line in (root / 'packaging/requirements-windows-lock.txt').read_text().splitlines():
    if line and not line.startswith('#'):
        datas += copy_metadata(line.split('==', 1)[0])

a = Analysis(
    [str(root / 'packaging/windows_launcher.py')],
    pathex=[str(root)],
    datas=datas,
    hiddenimports=[],
    excludes=['pytest', 'IPython', 'notebook', 'matplotlib', 'pandas', 'numpy',
              'scipy', 'sklearn', 'joblib', 'cloudpickle', 'PySide6.QtDataVisualization'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='MyHR', console=False,
          icon=str(root / 'src/ui/assets/myhr.ico'))
coll = COLLECT(exe, a.binaries, a.datas, name='MyHR')
