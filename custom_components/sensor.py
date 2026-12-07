from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from . import SIGNAL_NEW_DEVICE
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    @callback
    def add_device(dev: dict) -> None:
        mac = dev["mac"]
        if mac not in hass.data[DOMAIN]["battery_entities"]:
            entity = WizMoteBatterySensor(
                mac, dev.get("model", "WizMote"), dev.get("battery")
            )
            hass.data[DOMAIN]["battery_entities"][mac] = entity
            async_add_entities([entity])

    for mac, info in hass.data[DOMAIN]["devices"].items():
        add_device({"mac": mac, **info})

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, add_device))


class WizMoteBatterySensor(SensorEntity):
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_name = "Battery"

    def __init__(self, mac: str, model: str, initial_battery: int | None) -> None:
        self._mac = mac
        self._attr_unique_id = f"wizmote_{mac}_battery"
        self._attr_native_value = initial_battery
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            name=f"{model} ({mac[-4:].upper()})",
            manufacturer="WiZ",
            model=model,
        )

    def update_battery(self, value: int) -> None:
        self._attr_native_value = value
        self.async_write_ha_state()
