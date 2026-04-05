# tengecha.spec
# PyInstaller spec file for Tengecha Biometric SMS System
# Run: pyinstaller tengecha.spec

block_cipher = None

a = Analysis(
    ['tengecha_biometric.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('students.csv', '.'),
    ],
    hiddenimports=[
        'africastalking',
        'africastalking.SMS',
        'zk',
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'tkinter.filedialog',
        'csv',
        'json',
        'threading',
        're',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TengechaAttendance',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,           # No black console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,        # Build for current arch; use --target-arch for cross-compile
    codesign_identity=None,
    entitlements_file=None,
    icon=None,               # Add icon.ico path here if you have one
    version_file=None,
)
