from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
version=(root/'src/zedykeys/version.txt').read_text().strip()
parts=tuple(map(int,version.split('.')))+(0,)
out=Path(sys.argv[1])
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts}, prodvers={parts}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904b0', [
    StringStruct('CompanyName', 'ZedyKeys'),
    StringStruct('FileDescription', 'ZedyKeys piano studio'),
    StringStruct('FileVersion', {version!r}),
    StringStruct('InternalName', 'ZedyKeys'),
    StringStruct('OriginalFilename', 'ZedyKeys.exe'),
    StringStruct('ProductName', 'ZedyKeys'),
    StringStruct('ProductVersion', {version!r})])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
""",encoding='utf-8')
