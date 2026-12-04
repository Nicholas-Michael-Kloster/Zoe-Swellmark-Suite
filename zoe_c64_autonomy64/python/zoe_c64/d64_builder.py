"""Commodore 1541 .D64 disk image builder, directory reader, file extractor, and BAM/bijection verifier.

Framed strictly for non-clinical computational research, archival, and educational instrumentation.
"""

from __future__ import annotations

import struct
from typing import Any

D64_NUM_TRACKS = 35
D64_SECTOR_SIZE = 256
D64_TOTAL_SECTORS = 683
D64_SIZE_BYTES = D64_TOTAL_SECTORS * D64_SECTOR_SIZE  # 174,848 bytes

DIR_TRACK = 18
BAM_SECTOR = 0
DIR_FIRST_SECTOR = 1
DIR_INTERLEAVE = 3
DATA_INTERLEAVE = 10

FILE_TYPE_CODES: dict[str, int] = {
    "SEQ": 0x81,
    "PRG": 0x82,
    "USR": 0x83,
}

FILE_TYPE_NAMES: dict[int, str] = {
    0x81: "SEQ",
    0x82: "PRG",
    0x83: "USR",
}


def sectors_on_track(track: int) -> int:
    """Return number of sectors on 1541 track 1..35."""
    if 1 <= track <= 17:
        return 21
    if 18 <= track <= 24:
        return 19
    if 25 <= track <= 30:
        return 18
    if 31 <= track <= 35:
        return 17
    raise ValueError(f"invalid 1541 track number {track}; expected 1..35")


def _build_track_offsets() -> dict[int, int]:
    offsets: dict[int, int] = {}
    acc = 0
    for t in range(1, D64_NUM_TRACKS + 1):
        offsets[t] = acc
        acc += sectors_on_track(t) * D64_SECTOR_SIZE
    return offsets


_TRACK_BYTE_OFFSETS = _build_track_offsets()


def sector_byte_offset(track: int, sector: int) -> int:
    """Return absolute byte offset in a 174,848-byte .D64 image for (track, sector)."""
    n_sec = sectors_on_track(track)
    if sector < 0 or sector >= n_sec:
        raise ValueError(f"invalid sector {sector} for track {track} (0..{n_sec - 1})")
    return _TRACK_BYTE_OFFSETS[track] + sector * D64_SECTOR_SIZE


def _outward_tracks() -> list[int]:
    """Return tracks outward from Track 18, skipping Track 18."""
    tracks: list[int] = []
    for delta in range(1, D64_NUM_TRACKS):
        lo = DIR_TRACK - delta
        hi = DIR_TRACK + delta
        if 1 <= lo <= D64_NUM_TRACKS:
            tracks.append(lo)
        if 1 <= hi <= D64_NUM_TRACKS:
            tracks.append(hi)
    return tracks


def _pad_petscii_16(text: str) -> bytes:
    raw = text.encode("ascii")
    if len(raw) > 16:
        raise ValueError(f"1541 field exceeds 16 bytes: {text!r}")
    return raw + b"\xa0" * (16 - len(raw))


class D64Builder:
    """Builder for standards-compliant 35-track (174,848-byte) Commodore 1541 .D64 images."""

    def __init__(
        self,
        disk_name: str = "SWELLMARK AM-1",
        disk_id: str = "64",
        dos_type: str = "2A",
    ) -> None:
        self.disk_name = disk_name
        self.disk_id = disk_id
        self.dos_type = dos_type
        if len(disk_id.encode("ascii")) != 2:
            raise ValueError(f"disk_id must be 2 ASCII chars, got {disk_id!r}")
        if len(dos_type.encode("ascii")) != 2:
            raise ValueError(f"dos_type must be 2 ASCII chars, got {dos_type!r}")

        self._image = bytearray(D64_SIZE_BYTES)
        # Track free bitmap: True = free, False = allocated
        self._free: dict[int, list[bool]] = {
            t: [True] * sectors_on_track(t) for t in range(1, D64_NUM_TRACKS + 1)
        }

        # Allocate BAM (18, 0) and initial directory sector (18, 1)
        self._alloc_specific(DIR_TRACK, BAM_SECTOR)
        self._alloc_specific(DIR_TRACK, DIR_FIRST_SECTOR)
        self._dir_sectors: list[int] = [DIR_FIRST_SECTOR]
        self._dir_entries_in_last: int = 0
        # Initialize entry 0 link on (18, 1) as end-of-directory ($00, $FF)
        first_dir_off = sector_byte_offset(DIR_TRACK, DIR_FIRST_SECTOR)
        self._image[first_dir_off] = 0x00
        self._image[first_dir_off + 1] = 0xFF

        self._outward = _outward_tracks()
        self._outward_idx = 0
        self._last_data_track = self._outward[0]
        self._last_data_sector = -DATA_INTERLEAVE

    def _alloc_specific(self, track: int, sector: int) -> None:
        if not self._free[track][sector]:
            raise RuntimeError(f"sector ({track}, {sector}) already allocated")
        self._free[track][sector] = False

    def _alloc_next_dir_sector(self) -> int:
        prev_sec = self._dir_sectors[-1]
        n_sec = sectors_on_track(DIR_TRACK)
        cand = (prev_sec + DIR_INTERLEAVE) % n_sec
        for offset in range(n_sec):
            s = (cand + offset) % n_sec
            if self._free[DIR_TRACK][s]:
                self._alloc_specific(DIR_TRACK, s)
                prev_off = sector_byte_offset(DIR_TRACK, prev_sec)
                self._image[prev_off] = DIR_TRACK
                self._image[prev_off + 1] = s
                new_off = sector_byte_offset(DIR_TRACK, s)
                self._image[new_off] = 0x00
                self._image[new_off + 1] = 0xFF
                self._dir_sectors.append(s)
                self._dir_entries_in_last = 0
                return s
        raise RuntimeError("Track 18 directory is full")

    def _alloc_data_sector(self) -> tuple[int, int]:
        while self._outward_idx < len(self._outward):
            t = self._outward[self._outward_idx]
            n_sec = sectors_on_track(t)
            if t != self._last_data_track:
                self._last_data_track = t
                start_s = 0
            else:
                start_s = (self._last_data_sector + DATA_INTERLEAVE) % n_sec

            for step in range(n_sec):
                s = (start_s + step) % n_sec
                if self._free[t][s]:
                    self._alloc_specific(t, s)
                    self._last_data_sector = s
                    return (t, s)

            self._outward_idx += 1
        raise RuntimeError("1541 disk image is full (no free data sectors)")

    def add_file(
        self,
        filename: str,
        data: bytes | bytearray | memoryview,
        file_type: str | int = "PRG",
    ) -> dict[str, Any]:
        """Write a file into the .D64 image using interleave 10 and register it in Track 18 directory."""
        if isinstance(file_type, str):
            ft_up = file_type.strip().upper()
            if ft_up not in FILE_TYPE_CODES:
                raise ValueError(f"unsupported 1541 file_type {file_type!r}")
            ft_code = FILE_TYPE_CODES[ft_up]
        elif isinstance(file_type, int) and file_type in FILE_TYPE_NAMES:
            ft_code = file_type
        else:
            raise ValueError(f"invalid 1541 file_type {file_type!r}")

        padded_name = _pad_petscii_16(filename)
        payload = bytes(data)

        if len(payload) == 0:
            chunks = [b""]
        else:
            chunks = [payload[i : i + 254] for i in range(0, len(payload), 254)]

        chain = [self._alloc_data_sector() for _ in chunks]
        for idx, (t, s) in enumerate(chain):
            off = sector_byte_offset(t, s)
            chunk = chunks[idx]
            if idx + 1 < len(chain):
                nt, ns = chain[idx + 1]
                self._image[off] = nt
                self._image[off + 1] = ns
                self._image[off + 2 : off + 2 + len(chunk)] = chunk
            else:
                self._image[off] = 0x00
                self._image[off + 1] = len(chunk) + 1
                if chunk:
                    self._image[off + 2 : off + 2 + len(chunk)] = chunk

        if self._dir_entries_in_last >= 8:
            self._alloc_next_dir_sector()

        dir_sec = self._dir_sectors[-1]
        entry_idx = self._dir_entries_in_last
        entry_off = sector_byte_offset(DIR_TRACK, dir_sec) + entry_idx * 32

        # Preserve entry 0's (next_dir_t, next_dir_s); entries 1..7 keep (0x00, 0x00)
        if entry_idx != 0:
            self._image[entry_off] = 0x00
            self._image[entry_off + 1] = 0x00

        start_t, start_s = chain[0]
        sec_count = len(chain)
        self._image[entry_off + 2] = ft_code
        self._image[entry_off + 3] = start_t
        self._image[entry_off + 4] = start_s
        self._image[entry_off + 5 : entry_off + 21] = padded_name
        self._image[entry_off + 21 : entry_off + 30] = b"\x00" * 9
        struct.pack_into("<H", self._image, entry_off + 30, sec_count)

        self._dir_entries_in_last += 1
        return {
            "name": filename,
            "file_type": FILE_TYPE_NAMES[ft_code],
            "size_bytes": len(payload),
            "sectors": sec_count,
            "start_track": start_t,
            "start_sector": start_s,
        }

    def _write_bam(self) -> None:
        bam_off = sector_byte_offset(DIR_TRACK, BAM_SECTOR)
        self._image[bam_off : bam_off + D64_SECTOR_SIZE] = b"\x00" * D64_SECTOR_SIZE
        self._image[bam_off + 0x00] = DIR_TRACK
        self._image[bam_off + 0x01] = DIR_FIRST_SECTOR
        self._image[bam_off + 0x02] = 0x41  # 'A' (1541 DOS format)
        self._image[bam_off + 0x03] = 0x00

        for t in range(1, D64_NUM_TRACKS + 1):
            entry_off = bam_off + 0x04 + (t - 1) * 4
            free_list = self._free[t]
            free_count = sum(1 for f in free_list if f)
            bm = 0
            for s, is_free in enumerate(free_list):
                if is_free:
                    bm |= 1 << s
            self._image[entry_off] = free_count
            self._image[entry_off + 1] = bm & 0xFF
            self._image[entry_off + 2] = (bm >> 8) & 0xFF
            self._image[entry_off + 3] = (bm >> 16) & 0xFF

        self._image[bam_off + 0x90 : bam_off + 0xA0] = _pad_petscii_16(self.disk_name)
        self._image[bam_off + 0xA0] = 0xA0
        self._image[bam_off + 0xA1] = 0xA0
        self._image[bam_off + 0xA2 : bam_off + 0xA4] = self.disk_id.encode("ascii")
        self._image[bam_off + 0xA4] = 0xA0
        self._image[bam_off + 0xA5 : bam_off + 0xA7] = self.dos_type.encode("ascii")
        self._image[bam_off + 0xA7 : bam_off + 0xAB] = b"\xa0" * 4

    def build(self) -> bytes:
        """Finalize BAM and return the exact 174,848-byte .D64 disk image."""
        self._write_bam()
        return bytes(self._image)


def read_d64_directory(d64_bytes: bytes | bytearray | memoryview) -> list[dict[str, Any]]:
    """Independently parse the Track 18 directory chain from a 174,848-byte .D64 image."""
    buf = bytes(d64_bytes)
    if len(buf) != D64_SIZE_BYTES:
        raise ValueError(f"invalid .D64 size {len(buf)} bytes (expected {D64_SIZE_BYTES})")

    bam_off = sector_byte_offset(DIR_TRACK, BAM_SECTOR)
    cur_t = buf[bam_off]
    cur_s = buf[bam_off + 1]
    visited: set[tuple[int, int]] = set()
    entries: list[dict[str, Any]] = []

    while cur_t != 0:
        if (cur_t, cur_s) in visited:
            raise ValueError(f"cycle detected in .D64 directory at ({cur_t}, {cur_s})")
        visited.add((cur_t, cur_s))

        sec_off = sector_byte_offset(cur_t, cur_s)
        next_t = buf[sec_off]
        next_s = buf[sec_off + 1]

        for idx in range(8):
            e_off = sec_off + idx * 32
            ft = buf[e_off + 2]
            if ft == 0:
                continue
            start_t = buf[e_off + 3]
            start_s = buf[e_off + 4]
            raw_name = buf[e_off + 5 : e_off + 21]
            name = raw_name.rstrip(b"\xa0").decode("ascii", errors="replace")
            (sec_count,) = struct.unpack_from("<H", buf, e_off + 30)
            entries.append(
                {
                    "name": name,
                    "file_type": ft,
                    "type_name": FILE_TYPE_NAMES.get(ft, f"0x{ft:02X}"),
                    "start_track": start_t,
                    "start_sector": start_s,
                    "sector_count": sec_count,
                }
            )

        cur_t = next_t
        cur_s = next_s

    return entries


def extract_d64_file(d64_bytes: bytes | bytearray | memoryview, filename: str) -> bytes:
    """Independently extract a file's exact payload bytes from a .D64 image."""
    buf = bytes(d64_bytes)
    entries = read_d64_directory(buf)
    target = None
    for entry in entries:
        if entry["name"] == filename:
            target = entry
            break
    if target is None:
        raise FileNotFoundError(f"file {filename!r} not found in .D64 directory")

    cur_t = target["start_track"]
    cur_s = target["start_sector"]
    visited: set[tuple[int, int]] = set()
    out = bytearray()

    while True:
        if cur_t < 1 or cur_t > D64_NUM_TRACKS:
            raise ValueError(f"invalid track {cur_t} in file {filename!r} chain")
        if (cur_t, cur_s) in visited:
            raise ValueError(f"cycle in file {filename!r} chain at ({cur_t}, {cur_s})")
        visited.add((cur_t, cur_s))

        sec_off = sector_byte_offset(cur_t, cur_s)
        next_t = buf[sec_off]
        next_s = buf[sec_off + 1]
        if next_t == 0:
            if next_s < 1 or next_s > 255:
                raise ValueError(f"invalid last-sector byte count {next_s} in {filename!r}")
            payload_len = next_s - 1
            if payload_len > 0:
                out.extend(buf[sec_off + 2 : sec_off + 2 + payload_len])
            break
        out.extend(buf[sec_off + 2 : sec_off + 256])
        cur_t = next_t
        cur_s = next_s

    return bytes(out)


def verify_d64_bam(d64_bytes: bytes | bytearray | memoryview) -> bool:
    """Verify 174,848-byte size, BAM bitmasks, unused bits == 0, and exact sector bijection."""
    buf = bytes(d64_bytes)
    if len(buf) != D64_SIZE_BYTES:
        return False

    bam_off = sector_byte_offset(DIR_TRACK, BAM_SECTOR)
    if buf[bam_off] != DIR_TRACK or buf[bam_off + 1] != DIR_FIRST_SECTOR:
        return False
    if buf[bam_off + 2] != 0x41:
        return False

    bam_allocated: set[tuple[int, int]] = set()
    for t in range(1, D64_NUM_TRACKS + 1):
        n_sec = sectors_on_track(t)
        entry_off = bam_off + 0x04 + (t - 1) * 4
        free_count = buf[entry_off]
        bm = buf[entry_off + 1] | (buf[entry_off + 2] << 8) | (buf[entry_off + 3] << 16)
        if (bm >> n_sec) != 0:
            return False
        pop = bm.bit_count()
        if free_count != pop:
            return False
        for s in range(n_sec):
            if ((bm >> s) & 1) == 0:
                bam_allocated.add((t, s))

    if (DIR_TRACK, BAM_SECTOR) not in bam_allocated:
        return False

    # Walk directory chain and check entry 1..7 link bytes are 0x00, 0x00
    dir_sectors: set[tuple[int, int]] = set()
    cur_t = buf[bam_off]
    cur_s = buf[bam_off + 1]
    file_entries: list[dict[str, Any]] = []

    while cur_t != 0:
        if cur_t != DIR_TRACK or cur_s == BAM_SECTOR or cur_s >= sectors_on_track(DIR_TRACK):
            return False
        if (cur_t, cur_s) in dir_sectors:
            return False
        dir_sectors.add((cur_t, cur_s))

        sec_off = sector_byte_offset(cur_t, cur_s)
        next_t = buf[sec_off]
        next_s = buf[sec_off + 1]
        if next_t == 0 and next_s != 0xFF:
            return False

        for idx in range(8):
            e_off = sec_off + idx * 32
            if idx != 0 and (buf[e_off] != 0x00 or buf[e_off + 1] != 0x00):
                return False
            ft = buf[e_off + 2]
            if ft == 0:
                continue
            if ft not in FILE_TYPE_NAMES:
                return False
            (sec_count,) = struct.unpack_from("<H", buf, e_off + 30)
            file_entries.append(
                {
                    "start_track": buf[e_off + 3],
                    "start_sector": buf[e_off + 4],
                    "sector_count": sec_count,
                }
            )

        cur_t = next_t
        cur_s = next_s

    # Walk every file chain and verify zero cross-links / zero orphans
    file_sectors: set[tuple[int, int]] = set()
    for entry in file_entries:
        cur_t = entry["start_track"]
        cur_s = entry["start_sector"]
        chain_len = 0
        while True:
            if cur_t < 1 or cur_t > D64_NUM_TRACKS:
                return False
            if cur_s < 0 or cur_s >= sectors_on_track(cur_t):
                return False
            coord = (cur_t, cur_s)
            if coord == (DIR_TRACK, BAM_SECTOR) or coord in dir_sectors or coord in file_sectors:
                return False
            file_sectors.add(coord)
            chain_len += 1

            sec_off = sector_byte_offset(cur_t, cur_s)
            next_t = buf[sec_off]
            next_s = buf[sec_off + 1]
            if next_t == 0:
                if next_s < 1 or next_s > 255:
                    return False
                break
            cur_t = next_t
            cur_s = next_s

        if chain_len != entry["sector_count"]:
            return False

    expected_allocated = {(DIR_TRACK, BAM_SECTOR)} | dir_sectors | file_sectors
    return bam_allocated == expected_allocated
