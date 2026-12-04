#!/usr/bin/env python3
"""Zoe Swellmark AM-1 Arm Robot UDP Simulator (Non-Clinical Research Prototype).

Emits receive-only UDP telemetry packets matching Section 7.2:
- RobotStreamPacket (48 bytes, struct "<BBHI10f", packet_type=0)
- RobotEventPacket  (32 bytes, struct "<BBHIIBBH4f", packet_type=1)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import socket
import struct
import time
from typing import Dict, List, Optional, Tuple

STREAM_STRUCT = struct.Struct("<BBHI10f")
EVENT_STRUCT = struct.Struct("<BBHIIBBH4f")

assert STREAM_STRUCT.size == 48
assert EVENT_STRUCT.size == 32

PROTOCOL_VERSION = 1
PACKET_TYPE_STREAM = 0
PACKET_TYPE_EVENT = 1

EVENT_EPISODE_START = 1
EVENT_EPISODE_END = 2

ARM_REACH_WEIGHTS: Tuple[float, float, float, float, float] = (
    0.30,
    0.25,
    0.20,
    0.15,
    0.10,
)

CONSTITUTIONAL_INVARIANTS: Dict[str, bool] = {
    "advisory_only": True,
    "clinical_action_authorized": False,
    "cure_claim": False,
    "wet_lab_validation_required": True,
    "sentience_claimed": False,
    "zoe_clone_claimed": False,
    "l5_agi_qualified": False,
}


def clamp01(x: float) -> float:
    if not math.isfinite(x):
        return 0.0
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x


@dataclass(frozen=True)
class RobotStreamPacket:
    version: int
    packet_type: int
    seq: int
    timestamp_ms: int
    ee_x_m: float
    ee_y_m: float
    ee_z_m: float
    vx_mps: float
    vy_mps: float
    vz_mps: float
    assist_fraction: float
    force_n: float
    target_dist_m: float
    jerk_metric: float

    def pack(self) -> bytes:
        return STREAM_STRUCT.pack(
            self.version,
            self.packet_type,
            self.seq & 0xFFFF,
            self.timestamp_ms & 0xFFFFFFFF,
            self.ee_x_m,
            self.ee_y_m,
            self.ee_z_m,
            self.vx_mps,
            self.vy_mps,
            self.vz_mps,
            self.assist_fraction,
            self.force_n,
            self.target_dist_m,
            self.jerk_metric,
        )

    @classmethod
    def unpack(cls, payload: bytes) -> "RobotStreamPacket":
        if len(payload) != STREAM_STRUCT.size:
            raise ValueError(
                f"Expected {STREAM_STRUCT.size} bytes for RobotStreamPacket, got {len(payload)}"
            )
        vals = STREAM_STRUCT.unpack(payload)
        if vals[1] != PACKET_TYPE_STREAM:
            raise ValueError(f"Expected packet_type=0, got {vals[1]}")
        return cls(*vals)


@dataclass(frozen=True)
class RobotEventPacket:
    version: int
    packet_type: int
    seq: int
    timestamp_ms: int
    episode_id: int
    event_code: int
    target_reached: int
    flags: int
    duration_s: float
    path_length_ratio: float
    assist_fraction: float
    accuracy_err_cm: float

    def pack(self) -> bytes:
        return EVENT_STRUCT.pack(
            self.version,
            self.packet_type,
            self.seq & 0xFFFF,
            self.timestamp_ms & 0xFFFFFFFF,
            self.episode_id & 0xFFFFFFFF,
            self.event_code & 0xFF,
            self.target_reached & 0xFF,
            self.flags & 0xFFFF,
            self.duration_s,
            self.path_length_ratio,
            self.assist_fraction,
            self.accuracy_err_cm,
        )

    @classmethod
    def unpack(cls, payload: bytes) -> "RobotEventPacket":
        if len(payload) != EVENT_STRUCT.size:
            raise ValueError(
                f"Expected {EVENT_STRUCT.size} bytes for RobotEventPacket, got {len(payload)}"
            )
        vals = EVENT_STRUCT.unpack(payload)
        if vals[1] != PACKET_TYPE_EVENT:
            raise ValueError(f"Expected packet_type=1, got {vals[1]}")
        return cls(*vals)


@dataclass(frozen=True)
class ArmReachEpisode:
    episode_id: int
    duration_s: float
    target_reached: bool
    path_length_ratio: float
    assist_fraction: float
    accuracy_err_cm: float
    jerk_norm: float


@dataclass(frozen=True)
class ArmReachScore:
    value: float
    components: Tuple[float, float, float, float, float]


def score_arm_reach(ep: ArmReachEpisode) -> ArmReachScore:
    """Exact alignment with C++ zoe::am1::score_arm_reach (src/scoring/arm_reach.cpp)."""
    c0 = 1.0 - clamp01(ep.assist_fraction)
    c1 = 1.0 if ep.target_reached else 0.25
    if not math.isfinite(ep.path_length_ratio):
        c2 = 0.0
    elif ep.path_length_ratio <= 1.0:
        c2 = 1.0
    else:
        c2 = clamp01(1.0 / ep.path_length_ratio)
    c3 = clamp01(1.0 - ep.accuracy_err_cm / 15.0)
    c4 = clamp01(1.0 - ep.jerk_norm)
    comps = (c0, c1, c2, c3, c4)
    val = clamp01(sum(w * c for w, c in zip(ARM_REACH_WEIGHTS, comps)))
    return ArmReachScore(value=val, components=comps)


def decode_udp_datagram(payload: bytes) -> object:
    if len(payload) < 2:
        raise ValueError("Datagram too short")
    pkt_type = payload[1]
    if pkt_type == PACKET_TYPE_STREAM:
        return RobotStreamPacket.unpack(payload)
    if pkt_type == PACKET_TYPE_EVENT:
        return RobotEventPacket.unpack(payload)
    raise ValueError(f"Unknown packet_type: {pkt_type}")


def build_episode_packets(
    episode_id: int,
    seq_start: int = 0,
    t_start_ms: int = 0,
    steps_per_episode: int = 10,
) -> Tuple[List[bytes], int, int]:
    """Build deterministic stream + end-event packets for one arm reach episode."""
    packets: List[bytes] = []
    seq = seq_start

    # Deterministic variation across episodes (aligned with realistic reach trials)
    if episode_id % 3 == 1:
        target_reached = True
        assist_frac = 0.10
        path_ratio = 1.05
        err_cm = 1.2
        jerk = 0.08
        duration_s = 1.80
    elif episode_id % 3 == 2:
        target_reached = True
        assist_frac = 0.25
        path_ratio = 1.25
        err_cm = 3.0
        jerk = 0.16
        duration_s = 2.10
    else:
        target_reached = False
        assist_frac = 0.50
        path_ratio = 2.00
        err_cm = 7.5
        jerk = 0.20
        duration_s = 2.50

    dt_ms = max(20, int(round((duration_s * 1000.0) / steps_per_episode)))
    t_ms = t_start_ms

    for s in range(steps_per_episode):
        u = float(s + 1) / float(steps_per_episode)
        # Smooth minimum-jerk-like reach trajectory from 0 -> 0.40 m along +X
        s_curve = 10.0 * (u ** 3) - 15.0 * (u ** 4) + 6.0 * (u ** 5)
        ds_du = 30.0 * (u ** 2) - 60.0 * (u ** 3) + 30.0 * (u ** 4)
        ee_x = 0.25 + 0.40 * s_curve
        ee_y = 0.10 * math.sin(math.pi * u) * (path_ratio - 1.0)
        ee_z = 0.30 + 0.05 * math.sin(math.pi * u)
        vx = (0.40 * ds_du) / duration_s
        vy = 0.05 * math.cos(math.pi * u)
        vz = 0.02 * math.cos(math.pi * u)
        dist = max(0.0, 0.65 - ee_x)
        force = 4.0 + 12.0 * assist_frac

        pkt = RobotStreamPacket(
            version=PROTOCOL_VERSION,
            packet_type=PACKET_TYPE_STREAM,
            seq=seq,
            timestamp_ms=t_ms,
            ee_x_m=ee_x,
            ee_y_m=ee_y,
            ee_z_m=ee_z,
            vx_mps=vx,
            vy_mps=vy,
            vz_mps=vz,
            assist_fraction=assist_frac,
            force_n=force,
            target_dist_m=dist,
            jerk_metric=jerk,
        )
        packets.append(pkt.pack())
        seq += 1
        t_ms += dt_ms

    ev = RobotEventPacket(
        version=PROTOCOL_VERSION,
        packet_type=PACKET_TYPE_EVENT,
        seq=seq,
        timestamp_ms=t_ms,
        episode_id=episode_id,
        event_code=EVENT_EPISODE_END,
        target_reached=1 if target_reached else 0,
        flags=0,
        duration_s=duration_s,
        path_length_ratio=path_ratio,
        assist_fraction=assist_frac,
        accuracy_err_cm=err_cm,
    )
    packets.append(ev.pack())
    seq += 1
    return packets, seq, t_ms + 100


def run_udp_stream(
    host: str,
    port: int,
    episodes: int,
    interval_s: float = 0.01,
) -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sent_count = 0
    try:
        seq = 0
        t_ms = 0
        for ep_id in range(1, episodes + 1):
            pkts, seq, t_ms = build_episode_packets(
                episode_id=ep_id,
                seq_start=seq,
                t_start_ms=t_ms,
            )
            for raw in pkts:
                sock.sendto(raw, (host, port))
                sent_count += 1
                if interval_s > 0.0:
                    time.sleep(interval_s)
    finally:
        sock.close()
    return sent_count


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zoe Swellmark AM-1 Arm Robot UDP Simulator (advisory_only=True)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Target UDP host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=45000, help="Target UDP port (default 45000)")
    parser.add_argument("--episodes", type=int, default=3, help="Number of episodes to emit")
    parser.add_argument(
        "--interval-s",
        type=float,
        default=0.01,
        help="Inter-packet sleep in seconds (default 0.01)",
    )
    args = parser.parse_args(argv)

    if args.episodes <= 0:
        raise SystemExit("--episodes must be positive")

    sent = run_udp_stream(args.host, args.port, args.episodes, args.interval_s)
    print(
        f"arm_robot_sim: sent {sent} UDP packets for {args.episodes} episodes "
        f"to {args.host}:{args.port} (advisory_only=True)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
