"""Constants used by the Ebeco integration."""

from enum import StrEnum

DOMAIN = "ebeco"
MAIN_SENSOR = "main_sensor"
CONF_POWER_CONTROL = "power_control"
REFRESH_INTERVAL_MINUTES = 1
PRESET_MANUAL = "Manual"  # Enable Manual mode on the thermostat
PRESET_WEEK = "Home"  # Enable the week program on the thermostat, defined in the phone app or thermostat menu
PRESET_TIMER = "Timer"  # Enable the timer on the thermostat, defined in the phone app or thermostat menu

# Ebeco's API documentation lists "Manual", "Week" and "Timer" for
# selectedProgram and accepts "Home" and "Program" as aliases of "Week" when
# writing. The integration writes "Home", but reads now return "Week", so any
# of the three is shown as the "Home" preset. The preset keeps that name so
# existing automations and scenes keep working.
API_WEEK_PROGRAMS = ("Week", "Home", "Program")


class EbecoClimateActions(StrEnum):
    """List of available actions for the climate platform."""

    SET_ROOM_TARGET_TEMPERATURE = "set_room_target_temperature"
    SET_POWERSTATE = "set_powerstate"
    SET_PRESET_MODE = "set_preset_mode"
