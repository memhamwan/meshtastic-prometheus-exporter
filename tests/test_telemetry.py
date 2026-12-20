import meshtastic_prometheus_exporter.__main__ as exporter
import json
from pytest_mock import MockerFixture


def mocked_get_decoded_node_metadata_from_cache(cache, node: float, metadata: str):
    return "mocked"


def test_device_metrics_telemetry(mocker: MockerFixture):
    packet = '{"from": 123456789, "to": 987654321, "decoded": {"portnum": "TELEMETRY_APP", "telemetry": {"time": 1732550036, "deviceMetrics": {"batteryLevel": 101, "voltage": 4.122, "channelUtilization": 0.0, "airUtilTx": 0.15486111, "uptimeSeconds": 2027}}}, "id": 3259852062, "rxTime": 1732550036, "hopLimit": 3, "priority": "BACKGROUND",  "fromId": null, "toId": "^all"}'

    packet_decoded = json.loads(packet)

    mocker.patch(
        "meshtastic_prometheus_exporter.__main__.get_decoded_node_metadata_from_cache",
        new=mocked_get_decoded_node_metadata_from_cache,
    )

    mock_set_battery_level = mocker.patch.object(
        exporter.meshtastic_telemetry_device_battery_level_percent, "set"
    )
    mock_set_voltage = mocker.patch.object(
        exporter.meshtastic_telemetry_device_voltage_volts, "set"
    )
    mock_set_channel_utilization = mocker.patch.object(
        exporter.meshtastic_telemetry_device_channel_utilization_percent, "set"
    )
    mock_set_air_util = mocker.patch.object(
        exporter.meshtastic_telemetry_device_air_util_tx_percent, "set"
    )
    mock_add_packets_total = mocker.patch.object(
        exporter.meshtastic_mesh_packets_total, "add"
    )

    exporter.on_meshtastic_mesh_packet(packet_decoded)

    mock_set_battery_level.assert_called_once_with(
        101,
        attributes={
            "source": packet_decoded["from"],
            "source_long_name": "mocked",
            "source_short_name": "mocked",
        },
    )
    mock_set_voltage.assert_called_once_with(
        4.122,
        attributes={
            "source": packet_decoded["from"],
            "source_long_name": "mocked",
            "source_short_name": "mocked",
        },
    )
    mock_set_channel_utilization.assert_called_once_with(
        0.0,
        attributes={
            "source": packet_decoded["from"],
            "source_long_name": "mocked",
            "source_short_name": "mocked",
        },
    )
    mock_set_air_util.assert_called_once_with(
        0.15486111,
        attributes={
            "source": packet_decoded["from"],
            "source_long_name": "mocked",
            "source_short_name": "mocked",
        },
    )
    mock_add_packets_total.assert_called_once()


def _local_stats_packet(packet_id: int, local_stats: dict) -> dict:
    return json.loads(
        json.dumps(
            {
                "from": 123456789,
                "to": 987654321,
                "decoded": {
                    "portnum": "TELEMETRY_APP",
                    "telemetry": {"time": 1732550036, "localStats": local_stats},
                },
                "id": packet_id,
                "rxTime": 1732550036,
                "hopLimit": 3,
                "priority": "BACKGROUND",
                "fromId": None,
                "toId": "^all",
            }
        )
    )


def test_local_stats_telemetry(mocker: MockerFixture):
    from meshtastic_prometheus_exporter import telemetry as telemetry_module

    telemetry_module._local_stats_last_counters.clear()

    mocker.patch(
        "meshtastic_prometheus_exporter.__main__.get_decoded_node_metadata_from_cache",
        new=mocked_get_decoded_node_metadata_from_cache,
    )

    first = _local_stats_packet(
        111,
        {
            "uptimeSeconds": 100,
            "channelUtilization": 1.5,
            "airUtilTx": 0.1,
            "noiseFloor": -103,
            "numPacketsTx": 10,
            "numPacketsRx": 20,
            "numPacketsRxBad": 1,
            "numTxRelay": 5,
            "numTxDropped": 0,
            "numRxDupe": 2,
            "numTxRelayCanceled": 0,
            "numOnlineNodes": 8,
            "numTotalNodes": 12,
        },
    )

    mock_set_noise_floor = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_noise_floor_dbm, "set"
    )
    mock_set_uptime = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_uptime_seconds, "set"
    )
    mock_set_online = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_num_online_nodes, "set"
    )
    mock_set_total = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_num_total_nodes, "set"
    )
    mock_add_packets = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_packets_total, "add"
    )
    mock_add_relay = mocker.patch.object(
        exporter.meshtastic_telemetry_local_stats_relay_total, "add"
    )

    exporter.on_meshtastic_mesh_packet(first)

    attributes = {
        "source": first["from"],
        "source_long_name": "mocked",
        "source_short_name": "mocked",
    }
    mock_set_noise_floor.assert_called_once_with(-103, attributes=attributes)
    mock_set_uptime.assert_called_once_with(100, attributes=attributes)
    mock_set_online.assert_called_once_with(8, attributes=attributes)
    mock_set_total.assert_called_once_with(12, attributes=attributes)

    # First observation seeds the counters at the device's absolute values.
    mock_add_packets.assert_not_called()
    mock_add_relay.assert_not_called()

    # Next observation: only the delta since the previous one is added.
    second = _local_stats_packet(
        112,
        {
            "uptimeSeconds": 1900,
            "channelUtilization": 2.0,
            "airUtilTx": 0.2,
            "noiseFloor": -102,
            "numPacketsTx": 14,
            "numPacketsRx": 26,
            "numPacketsRxBad": 1,
            "numTxRelay": 7,
            "numTxDropped": 0,
            "numRxDupe": 3,
            "numTxRelayCanceled": 0,
            "numOnlineNodes": 9,
            "numTotalNodes": 12,
        },
    )
    exporter.on_meshtastic_mesh_packet(second)

    mock_add_packets.assert_any_call(4, attributes=attributes | {"direction": "tx"})
    mock_add_packets.assert_any_call(6, attributes=attributes | {"direction": "rx"})
    # rx_bad did not move: it must not be added at all.
    assert mock_add_packets.call_count == 2
    mock_add_relay.assert_any_call(2, attributes=attributes | {"kind": "tx_relay"})
    mock_add_relay.assert_any_call(1, attributes=attributes | {"kind": "rx_dupe"})
    assert mock_add_relay.call_count == 2

    # A counter that went backwards means the node rebooted: reseed without
    # adding, so no artificial spike lands in the cumulative counter.
    telemetry_module._local_stats_last_counters.clear()
    rebooted = _local_stats_packet(
        113,
        {
            "uptimeSeconds": 90,
            "noiseFloor": -105,
            "numPacketsTx": 3,
            "numPacketsRx": 4,
            "numPacketsRxBad": 0,
        },
    )
    exporter.on_meshtastic_mesh_packet(rebooted)
    # Still just the two calls from the second observation — the reboot only reseeded.
    assert mock_add_packets.call_count == 2
    assert mock_add_relay.call_count == 2
