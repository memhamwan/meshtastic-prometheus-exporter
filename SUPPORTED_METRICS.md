# Supported metrics

| Name                                                    | Type    |
|---------------------------------------------------------|---------|
| meshtastic_mesh_packets_total                           | counter |
| meshtastic_node_info_last_heard_timestamp_seconds       | gauge   |
| meshtastic_neighbor_info_snr_decibels                   | gauge   |
| meshtastic_neighbor_info_last_rx_time                   | gauge   |
| meshtastic_telemetry_device_battery_level_percent       | gauge   |
| meshtastic_telemetry_device_voltage_volts               | gauge   |
| meshtastic_telemetry_device_channel_utilization_percent | gauge   |
| meshtastic_telemetry_device_air_util_tx_percent         | gauge   |
| meshtastic_telemetry_env_temperature_celsius            | gauge   |
| meshtastic_telemetry_env_relative_humidity_percent      | gauge   |
| meshtastic_telemetry_env_barometric_pressure_pascal     | gauge   |
| meshtastic_telemetry_env_gas_resistance_ohms            | gauge   |
| meshtastic_telemetry_env_voltage_volts                  | gauge   |
| meshtastic_telemetry_env_current_amperes                | gauge   |
| meshtastic_telemetry_power_ch1_voltage_volts            | gauge   |
| meshtastic_telemetry_power_ch1_current_amperes          | gauge   |
| meshtastic_telemetry_power_ch2_voltage_volts            | gauge   |
| meshtastic_telemetry_power_ch2_current_amperes          | gauge   |
| meshtastic_telemetry_power_ch3_voltage_volts            | gauge   |
| meshtastic_telemetry_power_ch3_current_amperes          | gauge   |
| meshtastic_telemetry_local_stats_noise_floor_dbm        | gauge   |
| meshtastic_telemetry_local_stats_uptime_seconds         | gauge   |
| meshtastic_telemetry_local_stats_packets_total          | counter |
| meshtastic_telemetry_local_stats_relay_total            | counter |
| meshtastic_telemetry_local_stats_num_online_nodes       | gauge   |
| meshtastic_telemetry_local_stats_num_total_nodes        | gauge   |
| meshtastic_node_info_reboot_count                       | gauge   |
| meshtastic_node_info_firmware_info                      | gauge   |

## Local stats metrics

LocalStats only ever travels on the stream to a connected client (the device
never broadcasts it to the mesh), so these metrics are only populated when the
exporter runs with `MESHTASTIC_INTERFACE=TCP` (or SERIAL/BLE) against the node
itself. Counter attributes: `meshtastic_telemetry_local_stats_packets_total`
carries `direction="tx|rx|rx_bad"`, `meshtastic_telemetry_local_stats_relay_total`
carries `kind="tx_relay|tx_dropped|tx_relay_canceled|rx_dupe"`. The node reports
absolute totals since boot; the exporter adds deltas, so PromQL `rate()` and
`increase()` work as usual. A reboot reseeds the baseline without adding, so no
artificial spike appears at the reset — the unobserved tail before the reboot is
simply not counted.

Absence semantics: proto3 drops zero-valued fields, so `noise_floor` is absent
from the wire whenever the firmware has no valid sample (e.g. portduino builds
where `hasNoiseFloorSamples()` stays false after boot), and `channel_utilization`
reads 0.0 on a quiet channel. The affected gauges simply hold their last value —
dashboards should treat a missing series and a stale value the same way.

`meshtastic_node_info_reboot_count` and `meshtastic_node_info_firmware_info`
come from `MyNodeInfo`, which arrives on every connect. The gauge carries
`pio_env`, `firmware_edition` and `min_app_version` attributes; the node number
itself (`source` label) is read from the stream, since firmware 2.8 derives node
numbers from the public key.

## Air quality metrics

:interrobang: Who knows which units these are, please submit a PR/issue

| Name                                                 | Type  |
|------------------------------------------------------|-------|
| meshtastic_telemetry_air_quality_pm10_standard       | gauge |
| meshtastic_telemetry_air_quality_pm25_standard       | gauge |
| meshtastic_telemetry_air_quality_pm100_standard      | gauge |
| meshtastic_telemetry_air_quality_pm10_environmental  | gauge |
| meshtastic_telemetry_air_quality_pm25_environmental  | gauge |
| meshtastic_telemetry_air_quality_pm100_environmental | gauge |
| meshtastic_telemetry_air_quality_particles_03um      | gauge |
| meshtastic_telemetry_air_quality_particles_05um      | gauge |
| meshtastic_telemetry_air_quality_particles_10um      | gauge |
| meshtastic_telemetry_air_quality_particles_25um      | gauge |
| meshtastic_telemetry_air_quality_particles_50um      | gauge |
| meshtastic_telemetry_air_quality_particles_100um     | gauge |
