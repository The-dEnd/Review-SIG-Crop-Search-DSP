# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

yaml_hiddenimports = collect_submodules('yaml')
yaml_datas = collect_data_files('yaml')
datas = []


a = Analysis(
    ['main.py'],
    pathex=['.'],
    excludes=['torch','torchvision','matplotlib'],
    binaries=[],
    hiddenimports=[]+yaml_hiddenimports,
    datas=datas + [
        ('resources/', 'resources/'),
    ]+yaml_datas,
    hooksconfig={},
    runtime_hooks=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Revue_poincons',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="resources/media/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Revue_poincons'
)
