import logging
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, Event, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from .const import DOMAIN, MODEL_WIZMOTE, MODEL_DIAL_SWITCH

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.EVENT, Platform.SENSOR, Platform.SELECT]
STORAGE_KEY = f"{DOMAIN}.devices"
STORAGE_VERSION = 2
SIGNAL_NEW_DEVICE = f"{DOMAIN}_new_device"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    stored_data = await store.async_load() or {"devices": {}}

    if isinstance(stored_data.get("devices"), list):
        stored_data["devices"] = {
            mac: {"model": MODEL_WIZMOTE, "battery": None} for mac in stored_data["devices"]
        }

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN] = {
        "devices": stored_data["devices"],
        "event_entities": {},
        "battery_entities": {},
        "select_entities": {},
        "store": store,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def handle_wizmote_event(event: Event) -> None:
        mac = str(event.data.get("mac", "")).strip().lower()
        if not mac:
            return

        raw_btn = int(event.data.get("button", 0))
        if event.event_type == "esphome.wizmote_choose" and 1 <= raw_btn <= 4:
            raw_btn += 15

        battery_raw = event.data.get("battery")
        battery = int(battery_raw) if battery_raw is not None else None

        if mac not in hass.data[DOMAIN]["devices"]:
            default_model = (
                MODEL_DIAL_SWITCH if mac.startswith("9877d5") else MODEL_WIZMOTE
            )
            hass.data[DOMAIN]["devices"][mac] = {
                "model": default_model,
                "battery": battery,
            }
            hass.async_create_task(store.async_save({"devices": hass.data[DOMAIN]["devices"]}))
            async_dispatcher_send(
                hass,
                SIGNAL_NEW_DEVICE,
                {"mac": mac, "model": default_model, "battery": battery},
            )
            _LOGGER.info("Neues %s erkannt und angelegt: %s", default_model, mac)

        if battery is not None and hass.data[DOMAIN]["devices"][mac].get("battery") != battery:
            hass.data[DOMAIN]["devices"][mac]["battery"] = battery
            hass.async_create_task(store.async_save({"devices": hass.data[DOMAIN]["devices"]}))

        bat_entity = hass.data[DOMAIN]["battery_entities"].get(mac)
        if bat_entity is not None and battery is not None:
            bat_entity.update_battery(battery)

        ev_entity = hass.data[DOMAIN]["event_entities"].get(mac)
        if ev_entity is not None:
            ev_entity.handle_press(raw_btn, event.data.get("sequence"))

    entry.async_on_unload(hass.bus.async_listen("esphome.wizmote_action", handle_wizmote_event))
    entry.async_on_unload(hass.bus.async_listen("esphome.wizmote_choose", handle_wizmote_event))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
