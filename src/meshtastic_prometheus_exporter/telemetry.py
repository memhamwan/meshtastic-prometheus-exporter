import logging
import json
from meshtastic_prometheus_exporter.metrics import *
from meshtastic_prometheus_exporter.util import get_decoded_node_metadata_from_cache

logger = logging.getLogger("meshtastic_prometheus_exporter")


def request_local_stats(iface):
    """Ask the connected device for an immediate LocalStats reading.

    The device streams local stats to a connected client every 15 minutes; a
    request makes it reply right away, so the first sample lands on connect
    instead of after the interval.
    """
    try:
        from meshtastic.protobuf import portnums_pb2, telemetry_pb2

        my_info = getattr(iface, "myInfo", None)
        if my_info is None:
            logger.warning("MyNodeInfo not available yet; skipping local stats request")
            return
        request = telemetry_pb2.Telemetry()
        request.local_stats.SetInParent()
        iface.sendData(
            packet=request,
            destinationId=my_info.my_node_num,
            portNum=portnums_pb2.PortNum.TELEMETRY_APP,
            wantResponse=True,
        )
        logger.info("Requested local stats from the connected device")
    except Exception as e:  # noqa: BLE001 - never fail the connect over this
        logger.warning(f"Could not request local stats from the device: {e}")


# Last absolute counter values observed per (source, family, direction/kind),
# used to add deltas to the cumulative counters below. See _add_absolute_counter.
_local_stats_last_counters = {}


def _add_absolute_counter(counter, key, value, attributes):
    """Add an absolute device counter to a cumulative counter.

    The node reports totals accumulated since boot in its local stats. Track the
    previous observation and add the delta, so the cumulative counter advances
    by what actually happened. The first observation seeds the tracker without
    adding (the exporter's counter starts at zero and only counts from now on),
    and a value that went backwards means the node rebooted: seed the tracker
    again without adding, so the next observation continues from the fresh
    baseline. No artificial spike at reboots; the counts the exporter did not
    observe before a reboot are simply not included.
    """
    last = _local_stats_last_counters.get(key)
    _local_stats_last_counters[key] = value
    if last is None or value <= last:
        logger.debug(
            f"Counter {key} observed at {value} ({'first' if last is None else 'reset or unchanged'}); seeding without adding"
        )
        return
    counter.add(value - last, attributes=attributes)


def on_device_metrics_telemetry(packet, attributes):
    logger.info(f"MeshPacket {packet['id']} is device metrics telemetry")
    if "batteryLevel" in packet["decoded"]["telemetry"]["deviceMetrics"]:
        meshtastic_telemetry_device_battery_level_percent.set(
            packet["decoded"]["telemetry"]["deviceMetrics"]["batteryLevel"],
            attributes=attributes,
        )
    if "voltage" in packet["decoded"]["telemetry"]["deviceMetrics"]:
        meshtastic_telemetry_device_voltage_volts.set(
            packet["decoded"]["telemetry"]["deviceMetrics"]["voltage"],
            attributes=attributes,
        )
    if "channelUtilization" in packet["decoded"]["telemetry"]["deviceMetrics"]:
        meshtastic_telemetry_device_channel_utilization_percent.set(
            packet["decoded"]["telemetry"]["deviceMetrics"]["channelUtilization"],
            attributes=attributes,
        )
    if "airUtilTx" in packet["decoded"]["telemetry"]["deviceMetrics"]:
        meshtastic_telemetry_device_air_util_tx_percent.set(
            packet["decoded"]["telemetry"]["deviceMetrics"]["airUtilTx"],
            attributes=attributes,
        )


def on_local_stats_telemetry(packet, attributes):
    logger.info(f"MeshPacket {packet['id']} is local stats telemetry")
    local_stats = packet["decoded"]["telemetry"]["localStats"]
    source = attributes["source"]

    if "noiseFloor" in local_stats:
        meshtastic_telemetry_local_stats_noise_floor_dbm.set(
            local_stats["noiseFloor"],
            attributes=attributes,
        )
    if "uptimeSeconds" in local_stats:
        meshtastic_telemetry_local_stats_uptime_seconds.set(
            local_stats["uptimeSeconds"],
            attributes=attributes,
        )
    if "numOnlineNodes" in local_stats:
        meshtastic_telemetry_local_stats_num_online_nodes.set(
            local_stats["numOnlineNodes"],
            attributes=attributes,
        )
    if "numTotalNodes" in local_stats:
        meshtastic_telemetry_local_stats_num_total_nodes.set(
            local_stats["numTotalNodes"],
            attributes=attributes,
        )

    packet_counters = {
        "tx": "numPacketsTx",
        "rx": "numPacketsRx",
        "rx_bad": "numPacketsRxBad",
    }
    for direction, field in packet_counters.items():
        if field in local_stats:
            _add_absolute_counter(
                meshtastic_telemetry_local_stats_packets_total,
                (source, "packets", direction),
                local_stats[field],
                attributes | {"direction": direction},
            )

    relay_counters = {
        "tx_relay": "numTxRelay",
        "tx_dropped": "numTxDropped",
        "tx_relay_canceled": "numTxRelayCanceled",
        "rx_dupe": "numRxDupe",
    }
    for kind, field in relay_counters.items():
        if field in local_stats:
            _add_absolute_counter(
                meshtastic_telemetry_local_stats_relay_total,
                (source, "relay", kind),
                local_stats[field],
                attributes | {"kind": kind},
            )


def on_meshtastic_telemetry_app(packet, source_long_name, source_short_name):
    telemetry = packet["decoded"]["telemetry"]
    logger.debug(
        f"Received MeshPacket {packet['id']} with Telemetry `{json.dumps(telemetry, default=repr)}`"
    )
    source = packet["decoded"].get("source", packet["from"])
    telemetry_attributes = {
        "source": source or "unknown",
        "source_long_name": source_long_name or "unknown",
        "source_short_name": source_short_name or "unknown",
    }
    if "deviceMetrics" in telemetry:
        on_device_metrics_telemetry(packet, telemetry_attributes)
        return

    if "localStats" in telemetry:
        on_local_stats_telemetry(packet, telemetry_attributes)
        return

    if "environmentMetrics" in telemetry:
        logger.info(f"MeshPacket {packet['id']} is environment metrics telemetry")
        if "temperature" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_temperature_celsius.set(
                telemetry["environmentMetrics"]["temperature"],
                attributes=telemetry_attributes,
            )
        if "relativeHumidity" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_relative_humidity_percent.set(
                telemetry["environmentMetrics"]["relativeHumidity"],
                attributes=telemetry_attributes,
            )
        if "barometricPressure" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_barometric_pressure_pascal.set(
                telemetry["environmentMetrics"]["barometricPressure"] * 10**2,
                attributes=telemetry_attributes,
            )
        if "gasResistance" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_gas_resistance_ohms.set(
                telemetry["environmentMetrics"]["gasResistance"] / 10**6,
                attributes=telemetry_attributes,
            )
        if "voltage" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_voltage_volts.set(
                telemetry["environmentMetrics"]["voltage"],
                attributes=telemetry_attributes,
            )
        if "current" in telemetry["environmentMetrics"]:
            meshtastic_telemetry_env_current_amperes.set(
                telemetry["environmentMetrics"]["current"] * 10**-3,
                attributes=telemetry_attributes,
            )
    if "airQualityMetrics" in telemetry:
        logger.info(f"MeshPacket {packet['id']} is air quality metrics telemetry")
        meshtastic_telemetry_air_quality_pm10_standard.set(
            telemetry["airQualityMetrics"]["pm10_standard"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_pm25_standard.set(
            telemetry["airQualityMetrics"]["pm25_standard"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_pm100_standard.set(
            telemetry["airQualityMetrics"]["pm100_standard"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_pm10_environmental.set(
            telemetry["airQualityMetrics"]["pm10_environmental"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_pm25_environmental.set(
            telemetry["airQualityMetrics"]["pm25_environmental"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_pm100_environmental.set(
            telemetry["airQualityMetrics"]["pm100_environmental"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_03um.set(
            telemetry["airQualityMetrics"]["particles_03um"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_05um.set(
            telemetry["airQualityMetrics"]["particles_05um"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_10um.set(
            telemetry["airQualityMetrics"]["particles_10um"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_25um.set(
            telemetry["airQualityMetrics"]["particles_25um"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_50um.set(
            telemetry["airQualityMetrics"]["particles_50um"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_air_quality_particles_100um.set(
            telemetry["airQualityMetrics"]["particles_100um"],
            attributes=telemetry_attributes,
        )
    if "powerMetrics" in telemetry:
        logger.info(f"MeshPacket {packet['id']} is power metrics telemetry")
        meshtastic_telemetry_power_ch1_voltage_volts.set(
            telemetry["powerMetrics"]["ch1_voltage"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_power_ch1_current_amperes.set(
            telemetry["powerMetrics"]["ch1_current"] * 10**-3,
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_power_ch2_voltage_volts.set(
            telemetry["powerMetrics"]["ch2_voltage"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_power_ch2_current_amperes.set(
            telemetry["powerMetrics"]["ch2_current"] * 10**-3,
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_power_ch3_voltage_volts.set(
            telemetry["powerMetrics"]["ch3_voltage"],
            attributes=telemetry_attributes,
        )
        meshtastic_telemetry_power_ch3_current_amperes.set(
            telemetry["powerMetrics"]["ch3_current"] * 10**-3,
            attributes=telemetry_attributes,
        )
