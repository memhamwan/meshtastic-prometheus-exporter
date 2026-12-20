import logging
import time
from meshtastic_prometheus_exporter.metrics import *
import json
from meshtastic_prometheus_exporter.util import save_node_metadata_in_cache

logger = logging.getLogger("meshtastic_prometheus_exporter")


def on_meshtastic_nodeinfo_app(cache, packet):
    node_info = packet["decoded"]["user"]

    logger.debug(
        f"Received MeshPacket {packet['id']} with NodeInfo `{json.dumps(node_info, default=repr)}`"
    )

    source = packet["decoded"].get("source", packet["from"])

    if source:
        save_node_metadata_in_cache(cache, source, node_info)

    node_info_attributes = {
        "source": source,
        "user": node_info["id"],
        "source_long_name": node_info["longName"],
        "source_short_name": node_info["shortName"],
        "is_licensed": str(node_info.get("isLicensed", 0)),
    }
    meshtastic_node_info_last_heard_timestamp_seconds.set(
        time.time(), attributes=node_info_attributes
    )


def on_my_node_info(iface):
    """Publish the connected device's own status.

    MyNodeInfo arrives from the device over the stream on every connect (it is
    not a mesh packet, so it has no pubsub topic): it carries the device's node
    number, reboot count and build info. The node number is derived from the
    public key on firmware 2.8, so it must be read from the stream, never
    assumed from configuration.
    """
    my_info = getattr(iface, "myInfo", None)
    if my_info is None:
        logger.warning(
            "MyNodeInfo is not available yet; skipping the node status metrics"
        )
        return

    attributes = {
        "source": f"!{my_info.my_node_num:08x}",
        "pio_env": str(my_info.pio_env or "unknown"),
        "firmware_edition": str(my_info.firmware_edition or "unknown"),
        "min_app_version": str(my_info.min_app_version or "unknown"),
    }
    meshtastic_node_info_reboot_count.set(my_info.reboot_count, attributes=attributes)
    meshtastic_node_info_firmware_info.set(1, attributes=attributes)
    logger.info(
        f"Published node status for {attributes['source']}: "
        f"reboot_count={my_info.reboot_count}, pio_env={attributes['pio_env']}"
    )
