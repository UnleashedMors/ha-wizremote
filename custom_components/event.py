from homeassistant.components.event import EventEntity, EventDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from . import SIGNAL_NEW_DEVICE
from .const import (
    DOMAIN,
    MODEL_WIZMOTE,
    MODEL_DIAL_SWITCH,
    WIZMOTE_BUTTON_MAP,
    DIAL_SWITCH_BUTTON_MAP,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    @callback
    def add_device(dev: dict) -> None:
        mac = dev["mac"]
        if mac not in hass.data[DOMAIN]["event_entities"]:
            entity = WizMoteButtonEvent(mac, dev.get("model", MODEL_WIZMOTE))
            hass.data[DOMAIN]["event_entities"][mac] = entity
            async_add_entities([entity])

    for mac, info in hass.data[DOMAIN]["devices"].items():
        add_device({"mac": mac, **info})

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, add_device))


class WizMoteButtonEvent(EventEntity):
    _attr_device_class = EventDeviceClass.BUTTON
    _attr_has_entity_name = True
    _attr_name = "Action"

    def __init__(self, mac: str, model: str) -> None:
        self._mac = mac
        self._attr_unique_id = f"wizmote_{mac}_action"
        self._apply_model(model)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            name=f"{model} ({mac[-4:].upper()})",
            manufacturer="WiZ",
            model=model,
        )

    def _apply_model(self, model: str) -> None:
        self._model = model
        self._button_map = (
            DIAL_SWITCH_BUTTON_MAP if model == MODEL_DIAL_SWITCH else WIZMOTE_BUTTON_MAP
        )
        self._attr_event_types = list(self._button_map.values())

    def set_model(self, model: str) -> None:
        self._apply_model(model)
        self.async_write_ha_state()

    def handle_press(self, raw_button: int, sequence: int | None) -> None:
        action_name = self._button_map.get(raw_button, f"button_{raw_button}")
        self._trigger_event(action_name, {"button_code": raw_button, "sequence": sequence})
        self.async_write_ha_state()
