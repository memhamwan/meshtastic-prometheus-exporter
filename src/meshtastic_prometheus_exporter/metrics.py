from typing import Optional

from opentelemetry import metrics
from opentelemetry.metrics import Observation

meter = metrics.get_meter("meshtastic_prometheus_exporter")


class _LastValueGauge:
    """A gauge that keeps exporting its last known value on every scrape.

    The SDK's synchronous gauge aggregation RESETS on every collect()
    (_LastValueAggregation.collect sets _value = None), so a plain gauge
    vanishes from the Prometheus output on any scrape where nothing called
    set() since the previous scrape. With a 60 s scrape interval and node
    telemetry arriving irregularly, that made every gauge family flicker out
    of existence.

    ObservableGauge callbacks are invoked during each collect, so serving the
    stored last values from a callback guarantees a data point on every
    scrape. The .set(value, attributes=...) signature matches the SDK gauge,
    so call sites don't change.
    """

    def __init__(self, name: str, meter: metrics.Meter):
        self._name = name
        # attributes-key -> (attributes, value)
        self._store: dict[tuple, tuple[Optional[dict], float]] = {}
        meter.create_observable_gauge(name, callbacks=[self._observe])

    @staticmethod
    def _key(attributes: Optional[dict]) -> tuple:
        return tuple(sorted((attributes or {}).items()))

    def _observe(self, options):
        for attributes, value in list(self._store.values()):
            yield Observation(value, attributes)

    def set(self, value: float, attributes: Optional[dict] = None) -> None:
        self._store[self._key(attributes)] = (attributes, value)


def gauge(name: str) -> _LastValueGauge:
    return _LastValueGauge(name, meter)


def _counter(name: str):
    return meter.create_counter(name)


meshtastic_mesh_packets_total = _counter(
    name="meshtastic_mesh_packets_total",
)

meshtastic_node_info_last_heard_timestamp_seconds = gauge(
    name="meshtastic_node_info_last_heard_timestamp_seconds",
)

meshtastic_neighbor_info_snr_decibels = gauge(
    name="meshtastic_neighbor_info_snr_decibels",
)

meshtastic_neighbor_info_last_rx_time = gauge(
    name="meshtastic_neighbor_info_last_rx_time",
)

meshtastic_telemetry_device_battery_level_percent = gauge(
    name="meshtastic_telemetry_device_battery_level_percent",
)

meshtastic_telemetry_device_voltage_volts = gauge(
    name="meshtastic_telemetry_device_voltage_volts",
)

meshtastic_telemetry_device_channel_utilization_percent = gauge(
    name="meshtastic_telemetry_device_channel_utilization_percent",
)

meshtastic_telemetry_device_air_util_tx_percent = gauge(
    name="meshtastic_telemetry_device_air_util_tx_percent",
)

meshtastic_telemetry_local_stats_noise_floor_dbm = gauge(
    name="meshtastic_telemetry_local_stats_noise_floor_dbm",
)

meshtastic_telemetry_local_stats_uptime_seconds = gauge(
    name="meshtastic_telemetry_local_stats_uptime_seconds",
)

meshtastic_telemetry_local_stats_packets_total = _counter(
    name="meshtastic_telemetry_local_stats_packets_total",
)

meshtastic_telemetry_local_stats_relay_total = _counter(
    name="meshtastic_telemetry_local_stats_relay_total",
)

meshtastic_telemetry_local_stats_num_online_nodes = gauge(
    name="meshtastic_telemetry_local_stats_num_online_nodes",
)

meshtastic_telemetry_local_stats_num_total_nodes = gauge(
    name="meshtastic_telemetry_local_stats_num_total_nodes",
)

meshtastic_node_info_reboot_count = gauge(
    name="meshtastic_node_info_reboot_count",
)

meshtastic_node_info_firmware_info = gauge(
    name="meshtastic_node_info_firmware_info",
)

meshtastic_telemetry_env_temperature_celsius = gauge(
    name="meshtastic_telemetry_env_temperature_celsius",
)

meshtastic_telemetry_env_relative_humidity_percent = gauge(
    name="meshtastic_telemetry_env_relative_humidity_percent",
)

meshtastic_telemetry_env_barometric_pressure_pascal = gauge(
    name="meshtastic_telemetry_env_barometric_pressure_pascal",
)

meshtastic_telemetry_env_gas_resistance_ohms = gauge(
    name="meshtastic_telemetry_env_gas_resistance_ohms",
)

meshtastic_telemetry_env_voltage_volts = gauge(
    name="meshtastic_telemetry_env_voltage_volts",
)

meshtastic_telemetry_env_current_amperes = gauge(
    name="meshtastic_telemetry_env_current_amperes",
)

meshtastic_telemetry_power_ch1_voltage_volts = gauge(
    name="meshtastic_telemetry_power_ch1_voltage_volts",
)

meshtastic_telemetry_power_ch1_current_amperes = gauge(
    name="meshtastic_telemetry_power_ch1_current_amperes",
)

meshtastic_telemetry_power_ch2_voltage_volts = gauge(
    name="meshtastic_telemetry_power_ch2_voltage_volts",
)

meshtastic_telemetry_power_ch2_current_amperes = gauge(
    name="meshtastic_telemetry_power_ch2_current_amperes",
)

meshtastic_telemetry_power_ch3_voltage_volts = gauge(
    name="meshtastic_telemetry_power_ch3_voltage_volts",
)

meshtastic_telemetry_power_ch3_current_amperes = gauge(
    name="meshtastic_telemetry_power_ch3_current_amperes",
)

meshtastic_telemetry_air_quality_pm10_standard = gauge(
    name="meshtastic_telemetry_air_quality_pm10_standard",
)

meshtastic_telemetry_air_quality_pm25_standard = gauge(
    name="meshtastic_telemetry_air_quality_pm25_standard",
)

meshtastic_telemetry_air_quality_pm100_standard = gauge(
    name="meshtastic_telemetry_air_quality_pm100_standard",
)

meshtastic_telemetry_air_quality_pm10_environmental = gauge(
    name="meshtastic_telemetry_air_quality_pm10_environmental",
)

meshtastic_telemetry_air_quality_pm25_environmental = gauge(
    name="meshtastic_telemetry_air_quality_pm25_environmental",
)

meshtastic_telemetry_air_quality_pm100_environmental = gauge(
    name="meshtastic_telemetry_air_quality_pm100_environmental",
)

meshtastic_telemetry_air_quality_particles_03um = gauge(
    name="meshtastic_telemetry_air_quality_particles_03um",
)

meshtastic_telemetry_air_quality_particles_05um = gauge(
    name="meshtastic_telemetry_air_quality_particles_05um",
)

meshtastic_telemetry_air_quality_particles_10um = gauge(
    name="meshtastic_telemetry_air_quality_particles_10um",
)

meshtastic_telemetry_air_quality_particles_25um = gauge(
    name="meshtastic_telemetry_air_quality_particles_25um",
)

meshtastic_telemetry_air_quality_particles_50um = gauge(
    name="meshtastic_telemetry_air_quality_particles_50um",
)

meshtastic_telemetry_air_quality_particles_100um = gauge(
    name="meshtastic_telemetry_air_quality_particles_100um",
)
