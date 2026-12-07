# WizMote Receiver for Home Assistant

A Home Assistant custom integration that automatically discovers and manages **WiZ WizMote** remotes and **WiZ Smart Dial Switches** via ESPHome ESP-NOW events.

> **Credits & Origin:**  
> The ESPHome receiver component used with this integration was originally forked from [jesserockz/wizmote-esphome](https://github.com/jesserockz/wizmote-esphome/) and updated to use ESPHome's native `espnow` component (`UnleashedMors/wizmote-esphome`).

---

## Features

* **Automatic Device Discovery:** Automatically creates a Home Assistant device for every WizMote or WiZ Dial Switch detected by your ESPHome receiver.
* **Native Event Entities:** Exposes a `button` `event` entity (`Action`) per device for clean usage in automations and blueprints.
* **Device Type Switch:** Includes a configuration `select` entity (`Device Type`) on each device to toggle between **WizMote** and **WiZ Dial Switch** layouts at any time.
* **Battery Monitoring:** Exposes a diagnostic `Battery` sensor (`%`) parsed directly from the ESP-NOW payload.
* **Persistent Storage:** Remembers discovered remotes and their selected device type across Home Assistant restarts.

---

## Prerequisites (ESPHome Bridge)

This integration listens to `esphome.wizmote_action` and `esphome.wizmote_choose` events fired by an ESP32 running ESPHome on the **same Wi-Fi channel** as your remotes (default: Channel 1 for unpaired remotes).

### Example ESPHome Configuration

```yaml
external_components:
  - source: github://UnleashedMors/wizmote-esphome
    components:
      - wizmote

espnow:
  auto_add_peer: false
  on_unknown_peer:
    - lambda: |-
        id(wizmote_id).handle_packet(info, data, size);

wizmote:
  id: wizmote_id
  on_button:
    if:
      condition:
        lambda: return data.button >= 16 && data.button <= 19;
      then:
        - homeassistant.event:
            event: esphome.wizmote_choose
            data:
              mac: !lambda |-
                char buf[13];
                format_hex_to(buf, data.bssid, 6);
                return std::string(buf);
              button: !lambda 'return data.button - 15;'
              sequence: !lambda 'return data.sequence;'
              battery: !lambda 'return data.batteryLevel;'
      else:
        - homeassistant.event:
            event: esphome.wizmote_action
            data:
              mac: !lambda |-
                char buf[13];
                format_hex_to(buf, data.bssid, 6);
                return std::string(buf);
              button: !lambda 'return data.button;'
              sequence: !lambda 'return data.sequence;'
              battery: !lambda 'return data.batteryLevel;'

