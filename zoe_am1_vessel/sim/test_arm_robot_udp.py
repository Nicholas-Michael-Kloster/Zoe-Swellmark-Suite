#!/usr/bin/env python3
"""Loopback UDP roundtrip test for Zoe Swellmark AM-1 arm_robot_sim.py."""

from __future__ import annotations

import math
import socket
import sys
from pathlib import Path
from typing import Dict, List

SIM_DIR = Path(__file__).resolve().parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

import arm_robot_sim as sim  # noqa: E402


def assert_near(actual: float, expected: float, tol: float, label: str) -> None:
    if not math.isfinite(actual) or abs(actual - expected) > tol:
        raise AssertionError(
            f"{label}: actual={actual} expected={expected} diff={abs(actual - expected)} tol={tol}"
        )


def main() -> int:
    assert sim.STREAM_STRUCT.size == 48
    assert sim.EVENT_STRUCT.size == 32
    assert sim.CONSTITUTIONAL_INVARIANTS["advisory_only"] is True
    assert sim.CONSTITUTIONAL_INVARIANTS["clinical_action_authorized"] is False

    # Verify exact C++ arm_reach parity on reference cases from test_scoring.cpp
    ideal_score = sim.score_arm_reach(
        sim.ArmReachEpisode(
            episode_id=1,
            duration_s=1.8,
            target_reached=True,
            path_length_ratio=1.0,
            assist_fraction=0.0,
            accuracy_err_cm=0.0,
            jerk_norm=0.0,
        )
    )
    assert_near(ideal_score.value, 1.0, 1e-12, "ideal arm_reach score")

    miss_score = sim.score_arm_reach(
        sim.ArmReachEpisode(
            episode_id=2,
            duration_s=2.5,
            target_reached=False,
            path_length_ratio=2.0,
            assist_fraction=0.5,
            accuracy_err_cm=7.5,
            jerk_norm=0.2,
        )
    )
    for idx, exp in enumerate((0.5, 0.25, 0.5, 0.5, 0.8)):
        assert_near(miss_score.components[idx], exp, 1e-12, f"miss c{idx}")

    # Bind ephemeral loopback UDP receiver
    rx_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx_sock.bind(("127.0.0.1", 0))
    rx_sock.settimeout(2.0)
    _, port = rx_sock.getsockname()

    num_episodes = 3
    sent_count = sim.run_udp_stream("127.0.0.1", port, episodes=num_episodes, interval_s=0.0)
    expected_packets = num_episodes * 11  # 10 stream + 1 event per episode
    assert sent_count == expected_packets, f"expected {expected_packets}, sent {sent_count}"

    stream_packets: List[sim.RobotStreamPacket] = []
    event_packets: List[sim.RobotEventPacket] = []
    latest_jerk: float = 0.0
    episode_scores: Dict[int, sim.ArmReachScore] = {}

    for _ in range(sent_count):
        data, addr = rx_sock.recvfrom(256)
        assert addr[0] == "127.0.0.1"
        pkt = sim.decode_udp_datagram(data)
        if isinstance(pkt, sim.RobotStreamPacket):
            assert len(data) == 48
            stream_packets.append(pkt)
            latest_jerk = pkt.jerk_metric
        elif isinstance(pkt, sim.RobotEventPacket):
            assert len(data) == 32
            event_packets.append(pkt)
            ep = sim.ArmReachEpisode(
                episode_id=pkt.episode_id,
                duration_s=pkt.duration_s,
                target_reached=(pkt.target_reached != 0),
                path_length_ratio=pkt.path_length_ratio,
                assist_fraction=pkt.assist_fraction,
                accuracy_err_cm=pkt.accuracy_err_cm,
                jerk_norm=latest_jerk,
            )
            episode_scores[pkt.episode_id] = sim.score_arm_reach(ep)
        else:
            raise AssertionError(f"Unexpected packet type: {type(pkt)}")

    rx_sock.close()

    assert len(stream_packets) == num_episodes * 10
    assert len(event_packets) == num_episodes
    assert sorted(episode_scores.keys()) == [1, 2, 3]
    # Episode 1 has minimal assist/error/jerk; Episode 3 has target_reached=False
    assert episode_scores[1].value > episode_scores[2].value > episode_scores[3].value
    assert_near(episode_scores[3].components[1], 0.25, 1e-6, "ep3 missed target")

    print(
        f"test_arm_robot_udp: PASSED ({len(stream_packets)}x48B stream, "
        f"{len(event_packets)}x32B event, scores={[round(episode_scores[i].value, 6) for i in (1, 2, 3)]})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
