# TLV9062 SPICE model

Source: Texas Instruments TLV9062 PSpice download (SBOMAG1E):
https://www.ti.com/lit/zip/sbomag1
The enclosed tlv9062.lib identifies itself as Rev. D, 2021-06-17.
TI copyright and original model contents are preserved.

TLV9062.lib appends TLV9062_DUAL to instantiate both channels with
standard 8-pin package numbering: 1 OUTA, 2 INA-, 3 INA+, 4 V-,
5 INB+, 6 INB-, 7 OUTB, 8 V+.
All U8 units reference this model using a project-relative path.
Use ngspice PSpice compatibility mode (ps or pspice).
