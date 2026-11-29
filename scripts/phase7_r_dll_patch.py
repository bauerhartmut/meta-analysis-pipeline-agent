#!/usr/bin/env python3
"""Lokaler Workaround: DYNAMIC_BASE in ucminf.dll abschalten.

Beim Aufruf von `library(ordinal)` bricht R im lokalen conda-Environment mit

    Mingw-w64 runtime failure:
    32 bit pseudo relocation at ... out of range

ab. Ursache ist die von conda-forge gebaute `ucminf.dll` (gfortran): sie wird
per ASLR an eine Adresse geladen, die mehr als 2 GiB von ihren 32-Bit-
Pseudo-Relokationszielen entfernt liegt. Die mingw-w64-Runtime kann diese
Relokationen dann nicht aufloesen und beendet den Prozess.

Das Skript setzt in der PE-Kopfzeile das Flag `DYNAMIC_BASE`
(`IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE`, 0x0040) auf 0, damit Windows die
DLL an ihrer ImageBase laedt. Es arbeitet nur auf der Kopie im lokalen
Environment (`.r-env/`, nicht im Repository), legt vorher ein Backup an und
ist idempotent: ein bereits gepatchtes Flag wird nicht erneut geschrieben.

Aufruf:
    python scripts/phase7_r_dll_patch.py [pfad/zur/ucminf.dll]

Ohne Argument wird `.r-env/lib/R/library/ucminf/libs/x64/ucminf.dll` benutzt.
"""

from __future__ import annotations

import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / ".r-env" / "lib" / "R" / "library" / "ucminf" / "libs" / "x64" / "ucminf.dll"
DYNAMIC_BASE = 0x0040


def flag_position(daten: bytes) -> int:
    """Offset von DllCharacteristics im PE-OPTIONAL_HEADER."""
    if daten[:2] != b"MZ":
        raise ValueError("keine PE-Datei (MZ fehlt)")
    pe = struct.unpack_from("<I", daten, 0x3C)[0]
    if daten[pe:pe + 4] != b"PE\0\0":
        raise ValueError("PE-Signatur fehlt")
    optional = pe + 4 + 20           # COFF-Header ist 20 Byte lang
    magic = struct.unpack_from("<H", daten, optional)[0]
    if magic == 0x20B:               # PE32+
        return optional + 0x46
    if magic == 0x10B:               # PE32
        return optional + 0x46
    raise ValueError(f"unbekanntes Optional-Header-Magic {magic:#x}")


def main() -> int:
    pfad = Path(sys.argv[1]) if len(sys.argv) > 1 else STANDARD
    if not pfad.exists():
        print(f"fehlt: {pfad}")
        return 2
    daten = bytearray(pfad.read_bytes())
    pos = flag_position(daten)
    wert = struct.unpack_from("<H", daten, pos)[0]
    print(f"{pfad.name}: DllCharacteristics = {wert:#06x}")
    if not wert & DYNAMIC_BASE:
        print("DYNAMIC_BASE ist bereits aus, nichts zu tun.")
        return 0
    backup = pfad.with_suffix(".dll.orig")
    if not backup.exists():
        shutil.copy2(pfad, backup)
        print(f"Backup: {backup.name}")
    struct.pack_into("<H", daten, pos, wert & ~DYNAMIC_BASE)
    pfad.write_bytes(bytes(daten))
    neu = struct.unpack_from("<H", pfad.read_bytes(), pos)[0]
    print(f"DllCharacteristics jetzt {neu:#06x} (DYNAMIC_BASE aus)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
