"""Constants for the Duco Ventilation integration."""

DOMAIN = "duco_ventilation"
SCAN_INTERVAL = 15  # seconds

# Device types
DEVTYPE_BOX = "BOX"
DEVTYPE_VLVCO2 = "VLVCO2"
DEVTYPE_VLVRH = "VLVRH"
DEVTYPE_VLVBSC = "VLVBSC"
DEVTYPE_SENSOR = "SENSOR"
DEVTYPE_UCCO2 = "UCCO2"
DEVTYPE_UCRH = "UCRH"
DEVTYPE_UCBSC = "UCBSC"

# Operation states (nodesetoperstate)
OPER_STATES = [
    "AUTO", "AUT1", "AUT2", "AUT3",
    "MAN1", "MAN2", "MAN3",
    "EMPT", "CNT1", "CNT2", "CNT3",
    "MAN1x2", "MAN2x2", "MAN3x2",
    "MAN1x3", "MAN2x3", "MAN3x3",
]

# Conf keys
CONF_SCAN_INTERVAL = "scan_interval"
