"""Support for Ebeco wifi-enabled thermostats."""

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, PRECISION_WHOLE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import (
    API_WEEK_PROGRAMS,
    DOMAIN as EBECO_DOMAIN,
    CONF_POWER_CONTROL,
    MAIN_SENSOR,
    PRESET_MANUAL,
    PRESET_TIMER,
    PRESET_WEEK,
    EbecoClimateActions,
)
from .entity import EbecoEntity


async def async_setup_entry(
    hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities
):
    """Set up Ebeco climate platform."""

    instance = hass.data[EBECO_DOMAIN][config_entry.entry_id]
    sensor = config_entry.data[MAIN_SENSOR]
    device_data = instance["coordinator"].data
    dev = []
    power_control = config_entry.options.get(CONF_POWER_CONTROL, False)
    dev.append(EbecoClimateDevice(instance, device_data, sensor, power_control))
    async_add_entities(dev)


class EbecoClimateDevice(EbecoEntity, ClimateEntity):
    """Ebeco climate device."""

    def __init__(self, instance, device_data, main_sensor, power_control=False) -> None:
        """Initialize the thermostat."""
        super().__init__(instance, device_data["id"], main_sensor)
        self.main_sensor = main_sensor
        self._power_control = power_control
        self._enable_turn_on_off_backwards_compatibility = False

    @property
    def supported_features(self):
        """Return the list of supported features."""
        return (
            ClimateEntityFeature.TARGET_TEMPERATURE
            | ClimateEntityFeature.PRESET_MODE
            | ClimateEntityFeature.TURN_ON
            | ClimateEntityFeature.TURN_OFF
        )

    @property
    def unique_id(self):
        """Return a unique ID."""
        return f"{self._device['id']}"

    @property
    def name(self):
        """Return the name of the device, if any."""
        return self._device["displayName"]

    @property
    def hvac_action(self):
        """Return hvac action ie. the thermostat relay state."""
        if self.hvac_mode == HVACMode.HEAT:
            if self._device["relayOn"]:
                return HVACAction.HEATING
            return HVACAction.IDLE
        else:
            return HVACAction.OFF

    @property
    def hvac_mode(self):
        """Return hvac operation ie. heat, cool mode."""
        if self._device["powerOn"]:
            return HVACMode.HEAT
        return HVACMode.OFF

    @property
    def icon(self):
        """Returns the icon we should display."""
        if self.hvac_mode == HVACMode.HEAT:
            return "mdi:radiator"
        else:
            return "mdi:radiator-off"

    @property
    def hvac_modes(self):
        """Return the list of available hvac operation modes."""
        return [HVACMode.HEAT, HVACMode.OFF]

    @property
    def native_temperature_unit(self):
        """Return the unit of measurement which this device uses."""
        return UnitOfTemperature.CELSIUS

    @property
    def min_temp(self):
        """Return the minimum setpoint."""
        return 0 if self._power_control else 5

    @property
    def max_temp(self):
        """Return the maximum setpoint."""
        return 100 if self._power_control else 35

    @property
    def extra_state_attributes(self):
        """Expose the percentage separately for dashboards in power mode."""
        if self._power_control:
            return {
                "power_control": True,
                "target_power_percent": self._device["temperatureSet"],
            }
        return {"power_control": False}

    @property
    def native_current_temperature(self):
        """Return the current temperature."""
        if self.main_sensor == "floor":
            if "temperatureFloorDecimals" in self._device:
                return self._device["temperatureFloorDecimals"]
            else:
                return self._device["temperatureFloor"]
        else:
            if "temperatureRoomDecimals" in self._device:
                return self._device["temperatureRoomDecimals"]
            else:
                return self._device["temperatureRoom"]

    @property
    def native_target_temperature(self):
        """Return the temperature we try to reach."""
        return self._device["temperatureSet"]

    # Home Assistant 2026.11 renamed the three properties above to native_*
    # (the old names are removed in 2027.11). Releases before 2026.11 still
    # read the old names, so keep them as aliases; 2026.11+ ignores them when
    # the native_* ones are present and does not log a deprecation warning.
    @property
    def temperature_unit(self):
        """Return the unit of measurement (Home Assistant < 2026.11)."""
        return self.native_temperature_unit

    @property
    def current_temperature(self):
        """Return the current temperature (Home Assistant < 2026.11)."""
        return self.native_current_temperature

    @property
    def target_temperature(self):
        """Return the target temperature (Home Assistant < 2026.11)."""
        return self.native_target_temperature

    @property
    def target_temperature_step(self):
        """Return the supported step of target temperature."""
        return 5 if self._power_control else PRECISION_WHOLE

    @property
    def todays_on_minutes(self):
        """Return the number of minutes it has been running today."""
        return self._device["todaysOnMinutes"]

    @property
    def installed_effect(self):
        """Return the installed effect in Watts."""
        return self._device["installedEffect"]

    @property
    def preset_mode(self):
        """Return preset mode.

        The API reports the week program as "Week" although the integration
        writes "Home" (an alias the API accepts); both mean the "Home" preset.
        """
        program = self._device["selectedProgram"]
        if program in API_WEEK_PROGRAMS:
            return PRESET_WEEK
        return program

    @property
    def preset_modes(self):
        """Return valid preset modes."""
        return [PRESET_MANUAL, PRESET_WEEK, PRESET_TIMER]

    async def async_set_hvac_mode(self, hvac_mode):
        """Set hvac mode."""
        if hvac_mode == HVACMode.HEAT:
            await self.async_change(
                {
                    "id": self._device["id"],
                    "action": EbecoClimateActions.SET_POWERSTATE,
                    "state": True,
                }
            )
        elif hvac_mode == HVACMode.OFF:
            await self.async_change(
                {
                    "id": self._device["id"],
                    "action": EbecoClimateActions.SET_POWERSTATE,
                    "state": False,
                }
            )
        else:
            return

    async def async_set_temperature(self, **kwargs):
        """Set new target temperature."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        if self._power_control:
            if not 0 <= temperature <= 100 or temperature % 5 != 0:
                raise HomeAssistantError(
                    "Power setpoint must be between 0 and 100 percent in steps of 5"
                )
        await self.async_change(
            {
                "id": self._device["id"],
                "action": EbecoClimateActions.SET_ROOM_TARGET_TEMPERATURE,
                "temperature": temperature,
                "heating_enabled": True,
            }
        )

    async def async_set_preset_mode(self, preset_mode):
        """Set new preset to use."""
        await self.async_change(
            {
                "id": self._device["id"],
                "action": EbecoClimateActions.SET_PRESET_MODE,
                "mode": preset_mode,
            }
        )
