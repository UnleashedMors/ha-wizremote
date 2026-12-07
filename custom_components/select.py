from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from . import SIGNAL_NEW_DEVICE
from .const import DOMAIN, MODELS, MODEL_WIZMOTE


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    @callback
    def add_device(dev: dict) -> None:
        mac = dev["mac"]
        if mac not in hass.data[DOMAIN]["select_entities"]:
            entity = WizMoteModelSelect(hass, mac, dev.get("model", MODEL_WIZMOTE))
            hass.data[DOMAIN]["select_entities"][mac] = entity
            async_add_entities([entity])

    for mac, info in hass.data[DOMAIN]["devices"].items():
        add_device({"mac": mac, **info})

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_DEVICE, add_device))


class WizMoteModelSelect(SelectEntity):
    _attr_options = MODELS
    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_name = "Device Type"
    _attr_icon = "mdi:remote"

    def __init__(self, hass: HomeAssistant, mac: str, current_model: str) -> None:
        self.hass = hass
        self._mac = mac
        self._attr_current_option = (
            current_model if current_model in MODELS else MODEL_WIZMOTE
        )
        self._attr_unique_id = f"wizmote_{mac}_model"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            name=f"{self._attr_current_option} ({mac[-4:].upper()})",
            manufacturer="WiZ",
            model=self._attr_current_option,
        )

    async def async_select_option(self, option: str) -> None:
        if option not in MODELS:
            return

        self._attr_current_option = option

        # 1. Persistent speichern
        if self._mac in self.hass.data[DOMAIN]["devices"]:
            self.hass.data[DOMAIN]["devices"][self._mac]["model"] = option
            await self.hass.data[DOMAIN]["store"].async_save(
                {"devices": self.hass.data[DOMAIN]["devices"]}
            )

        # 2. Event-Entität auf neues Tasten-Layout umschalten
        ev_entity = self.hass.data[DOMAIN]["event_entities"].get(self._mac)
        if ev_entity is not None:
            ev_entity.set_model(option)

        # 3. Modell in der Home Assistant Device Registry aktualisieren
        dev_reg = dr.async_get(self.hass)
        device = dev_reg.async_get_device(identifiers={(DOMAIN, self._mac)})
        if device is not None:
            dev_reg.async_update_device(device.id, model=option)

        self.async_write_ha_state()
