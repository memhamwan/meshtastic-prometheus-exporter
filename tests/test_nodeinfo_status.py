import meshtastic_prometheus_exporter.__main__ as exporter
from pytest_mock import MockerFixture


class FakeMyInfo:
    my_node_num = 0x8CB9CFD4
    reboot_count = 7
    pio_env = "meshtasticd"
    firmware_edition = 1  # UNSET (0) maps to "unknown" via the `or` guard
    min_app_version = 262145
    nodedb_count = 42


class FakeIface:
    myInfo = FakeMyInfo()


def test_my_node_info(mocker: MockerFixture):
    mock_set_reboot_count = mocker.patch.object(
        exporter.meshtastic_node_info_reboot_count, "set"
    )
    mock_set_firmware_info = mocker.patch.object(
        exporter.meshtastic_node_info_firmware_info, "set"
    )

    exporter.on_my_node_info(FakeIface())

    attributes = {
        "source": "!8cb9cfd4",
        "pio_env": "meshtasticd",
        "firmware_edition": "1",
        "min_app_version": "262145",
    }
    mock_set_reboot_count.assert_called_once_with(7, attributes=attributes)
    mock_set_firmware_info.assert_called_once_with(1, attributes=attributes)


def test_my_node_info_missing_is_tolerated(mocker: MockerFixture):
    mock_set_reboot_count = mocker.patch.object(
        exporter.meshtastic_node_info_reboot_count, "set"
    )

    class EmptyIface:
        myInfo = None

    exporter.on_my_node_info(EmptyIface())
    mock_set_reboot_count.assert_not_called()
