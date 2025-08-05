#!/usr/bin/python3

# https://radiant-voices.readthedocs.io/en/latest/sunvox-file-format.html
# https://github.com/metrasynth/radiant-voices

import sys
import math


def int_to_hex(i):
    return f"{hex(i)[2:].upper():0>2}"


def byte_to_int(b):
    return int.from_bytes(b, byteorder="little")


def byte_to_signed(b):
    return int.from_bytes(b, byteorder="little", signed=True)


def byte_to_str(b):
    return b.decode("utf-8")


def byte_to_mask(b):
    return "".join([str((b[0] >> i) & 1) for i in reversed(range(8))])


def byte_to_patt_apprnc_flags(b):
    i = byte_to_int(b)
    if i & 1:
        meaning = "no icon"
    else:
        meaning = "show icon"
    return f"{meaning} ({byte_to_mask(b)})"


def byte_to_pattern_flags(b):
    i = byte_to_int(b)
    attr = []
    if i & 1:
        attr.append("cloned")
    if i & 2:
        attr.append("selected")
    if i & 8:
        attr.append("mute")
    if i & 16:
        attr.append("solo")
    meaning = ", ".join(attr)
    if not meaning:
        meaning = "clean"
    return f"{meaning} ({byte_to_mask(b)})"


def byte_to_module_flags(b):
    i = byte_to_int(b)
    attr = []
    if i & 1:
        attr.append("exists")
    if i & 2:
        attr.append("output")
    if i & 8:
        attr.append("generator")
    if i & 16:
        attr.append("effect")
    if i & 64:
        attr.append("initialized")
    if i & 128:
        attr.append("mute")
    if i & 256:
        attr.append("solo")
    if i & 0x400:
        attr.append("get speed changes")
    if i & 0x800:
        attr.append("hidden")
    if i & 0x1000:
        attr.append("multi")
    if i & 0x2000:
        attr.append("don't fill input")
    if i & 0x4000:
        attr.append("bypass")
    if i & 0x8000:
        attr.append("use mutex")
    if i & 0x10000:
        attr.append("ignore mute")
    if i & 0x20000:
        attr.append("no scope buffer")
    if i & 0x40000:
        attr.append("output is empty")
    if i & 0x80000:
        attr.append("open")
    if i & 0x100000:
        attr.append("get play cmds")
    if i & 0x200000:
        attr.append("get render setup cmds")
    if i & 0x400000:
        attr.append("feedback")
    if i & 0x800000:
        attr.append("get stop cmds")
    meaning = ", ".join(attr)
    if not meaning:
        meaning = "clean"
    return f"{meaning}"


def byte_to_scale(b):
    base_percentage = int(f"{b[1]}{b[2]}{b[3]}")
    additional_percentage = math.ceil(b[0] / 2.56)
    return f"{base_percentage + additional_percentage}%"


def byte_to_volume(b):
    base_percentage = int(f"{b[1]}{b[2]}{b[3]}")
    additional_percentage = math.ceil(b[0] / 2.56)
    return f"{base_percentage + additional_percentage - 1}%"


def byte_to_version(b):
    major = b[3]
    minor = b[2]
    sub = b[1]
    rev = b[0]
    version = f"v{major}.{minor}"
    if sub > 0:
        version += f".{sub}"
    if rev > 0:
        version += f"{chr(97+rev)}"
    return version


def bytes_to_notes(b):
    # logic here is not solid
    # C0 is valid note (byte 0x01) and is different from empty byte (0x00)
    notes = []
    for i in range(0, len(b), 8):
        midi_note = max(b[0 + i] - 1, 0)
        note_name = f"{NOTES[midi_note % 12]['sunvox']}{int(midi_note/12)}"
        if midi_note == 127:
            note_name = "══"
        volume = max(b[1 + i] - 1, 0)
        target_module = max(b[2 + i] - 1, 0)
        controller = b[3 + i]
        effect = b[4 + i]
        x_param = b[5 + i]
        y_param = b[6 + i]
        dunno = b[7 + i]
        volume_hex = int_to_hex(volume)
        controller_hex = int_to_hex(controller)
        target_module_hex = int_to_hex(target_module)
        controller_hex = int_to_hex(controller)
        effect_hex = int_to_hex(effect)
        x_param_hex = int_to_hex(x_param)
        y_param_hex = int_to_hex(y_param)
        if note_name == "C0":
            note_name = "--"
        if volume_hex == "00":
            volume_hex = "--"
        if target_module_hex == "00":
            target_module_hex = "--"
        controller_and_effect = f"{controller_hex}{effect_hex}"
        if controller_and_effect == "0000":
            controller_and_effect = "----"
        x_and_y_params = f"{x_param_hex}{y_param_hex}"
        if x_and_y_params == "0000":
            x_and_y_params = "----"
        note_repr = f"{note_name} {volume_hex} {target_module_hex} {controller_and_effect} {x_and_y_params}"
        if dunno:
            print("Huh? Found unexpected byte in PDTA")
        notes.append(note_repr)
    return notes


def byte_to_rgb(b):
    rgb_string = f"RGB [{b[0]}, {b[1]}, {b[2]}]"
    val = int.from_bytes(b, byteorder="big")
    hex_string = f"#{int_to_hex(val):0>6}"
    return f"{hex_string} / {rgb_string}"


def bytes_to_linked_modules(b):
    modules = []
    for i in range(0, len(b), 4):
        module_int = byte_to_signed(b[i : i + 4])
        if module_int == -1:
            continue
        module = f"{int_to_hex(module_int)}"
        modules.append(module)
    if len(modules) > 0:
        return f"[{', '.join(modules)}]"
    return "none"


def render_bitmap(b):
    image = []
    bitstring = ""
    for i in range(0, len(b), 2):
        first_byte = b[i]
        second_byte = b[i + 1]
        bitstring += "".join(f"{second_byte:08b}")
        bitstring += "".join(f"{first_byte:08b}")
    bitmap = [[int(bitstring[y * 16 + x]) for x in range(16)] for y in range(16)]
    for row in bitmap:
        line = "".join("█" if pixel else " " for pixel in row)
        image.append(line)
    return image


def read_sunvox_file(path):
    with open(path, "rb") as f:
        data = []
        while True:
            chunk_label = byte_to_str(f.read(4))
            if not chunk_label:
                break
            chunk_length = byte_to_int(f.read(4))
            chunk_data = f.read(chunk_length)
            data.append({"label": chunk_label, "data": chunk_data})
    return data


SUNVOX_CHUNKS = {
    # project chunks
    "SVOX": {"descr": "SunVox file format", "method": None},
    "VERS": {"descr": "SunVox version at save", "method": byte_to_version},
    "BVER": {"descr": "SunVox version at creation", "method": byte_to_version},
    "FLGS": {"descr": "Flags", "method": byte_to_mask},
    "SFGS": {"descr": "SFlags", "method": byte_to_mask},
    "BPM ": {"descr": "BPM", "method": byte_to_int},
    "SPED": {"descr": "Ticks per line", "method": byte_to_int},
    "TGRD": {"descr": "Subdivisions per beat", "method": byte_to_int},
    "TGD2": {"descr": "Beats per measure", "method": byte_to_int},
    "NAME": {"descr": "Name at creation", "method": byte_to_str},
    "GVOL": {"descr": "Global volume", "method": byte_to_volume},
    "MSCL": {"descr": "Module window scale", "method": byte_to_scale},
    "MZOO": {"descr": "Module window zoom", "method": byte_to_int},
    "MXOF": {"descr": "Module window X offset", "method": byte_to_signed},
    "MYOF": {"descr": "Module window Y offset", "method": byte_to_signed},
    "LMSK": {"descr": "Module window layer mask", "method": byte_to_mask},
    "CURL": {"descr": "Module window current layer", "method": byte_to_int},
    "TIME": {"descr": "Current timeline position", "method": byte_to_signed},
    "SELS": {"descr": "Last selected module", "method": byte_to_signed},
    "LGEN": {"descr": "Last selected sound source", "method": byte_to_signed},
    "PATN": {"descr": "Pattern window pattern index", "method": byte_to_signed},
    "PATT": {"descr": "Pattern window track index", "method": byte_to_signed},
    "PATL": {"descr": "Pattern window line index", "method": byte_to_signed},
    # pattern chunks
    "PDTA": {"descr": "Pattern data", "method": bytes_to_notes},
    "PCHN": {"descr": "Number of tracks in pattern", "method": byte_to_int},
    "PLIN": {"descr": "Number of lines in pattern", "method": byte_to_int},
    "PYSZ": {"descr": "Height of pattern in timeline", "method": byte_to_int},
    "PFLG": {"descr": "Pattern appearance flags", "method": byte_to_patt_apprnc_flags},
    "PICO": {"descr": "Pattern icon data", "method": render_bitmap},
    "PFGC": {"descr": "Pattern icon foreground color ", "method": byte_to_rgb},
    "PBGC": {"descr": "Pattern icon background color", "method": byte_to_rgb},
    "PFFF": {"descr": "Pattern flags", "method": byte_to_pattern_flags},
    "PXXX": {"descr": "Pattern xpos in timeline", "method": byte_to_signed},
    "PYYY": {"descr": "Pattern ypos in timeline", "method": byte_to_signed},
    "PEND": {"descr": "=== End of pattern data ===", "method": None},
    # module chunks
    "SFFF": {"descr": "Module flags", "method": byte_to_module_flags},
    "SNAM": {"descr": "Module name", "method": byte_to_str},
    "STYP": {"descr": "Module type name", "method": byte_to_str},
    "SFIN": {"descr": "Finetune", "method": byte_to_signed},
    "SREL": {"descr": "Relative note", "method": byte_to_signed},
    "SXXX": {"descr": "Module xpos", "method": byte_to_signed},
    "SYYY": {"descr": "Module ypos", "method": byte_to_signed},
    "SZZZ": {"descr": "Module layer", "method": byte_to_int},
    "SSCL": {"descr": "Module scale", "method": byte_to_scale},
    "SVPR": {"descr": "Module visualisation bitmap", "method": None},
    "SCOL": {"descr": "Module color", "method": byte_to_rgb},
    "SMII": {"descr": "MIDI in", "method": None},
    "SMIC": {"descr": "MIDI out name", "method": byte_to_str},
    "SMIB": {"descr": "MIDI out bank", "method": byte_to_signed},
    "SMIP": {"descr": "MIDI out program", "method": byte_to_signed},
    "SLNK": {"descr": "Receives audio from modules", "method": bytes_to_linked_modules},
    "SEND": {"descr": "=== End of module data ===", "method": None},
    "CVAL": {"descr": "Controller value", "method": byte_to_int},
    "CMID": {"descr": "Controller MIDI mappings", "method": None},
}


VERSION_DATES = {
    # curl -s https://www.warmplace.ru/soft/sunvox/changelog.txt | grep -P '^v\d' | tr -d \:\(\) | sed 's/file update //g' | while read VERSINO DAY MONTH YEAR; do echo "\"$VERSINO\": \"$(date -d $DAY$MONTH$YEAR +%F)\","; done
    "v2.1.2c": "2024-12-22",
    "v2.1.2b": "2024-12-14",
    "v2.1.2": "2024-10-15",
    "v2.1.1c": "2023-11-29",
    "v2.1.1b": "2023-11-01",
    "v2.1.1": "2023-10-22",
    "v2.1c": "2023-03-15",
    "v2.1b": "2023-02-07",
    "v2.1": "2023-02-01",
    "v2.0e": "2022-03-05",
    "v2.0d": "2022-02-14",
    "v2.0c": "2022-01-31",
    "v2.0b": "2022-01-26",
    "v2.0": "2022-01-23",
    "v1.9.6c": "2020-12-15",
    "v1.9.6b": "2020-11-25",
    "v1.9.6": "2020-11-24",
    "v1.9.5d": "2020-02-20",
    "v1.9.5c": "2020-02-06",
    "v1.9.5b": "2020-01-24",
    "v1.9.5": "2020-01-23",
    "v1.9.4c": "2018-08-16",
    "v1.9.4c": "2018-08-03",
    "v1.9.4b": "2018-07-31",
    "v1.9.4": "2018-07-29",
    "v1.9.3c": "2017-12-05",
    "v1.9.3b": "2017-11-25",
    "v1.9.3": "2017-11-21",
    "v1.9.2": "2016-11-04",
    "v1.9.1": "2016-01-09",
    "v1.9b": "2015-07-26",
    "v1.9": "2015-07-19",
    "v1.8.1": "2014-12-29",
    "v1.8": "2014-11-17",
    "v1.7.5": "2014-06-26",
    "v1.7.4b": "2014-02-04",
    "v1.7.4": "2014-01-23",
    "v1.7.3c": "2013-05-14",
    "v1.7.3b": "2013-04-27",
    "v1.7.3": "2013-04-12",
    "v1.7.2b": "2012-09-22",
    "v1.7.2": "2012-09-03",
    "v1.7": "2012-04-09",
    "v1.6.4": "2011-08-03",
    "v1.6.3": "2011-05-19",
    "v1.6.2": "2011-05-13",
    "v1.6.1": "2011-01-05",
    "v1.6": "2010-12-10",
    "v1.5.5d": "2010-05-07",
    "v1.5.5": "2010-05-04",
    "v1.5.1": "2010-04-03",
    "v1.4.5": "2009-10-11",
    "v1.4.1": "2009-08-02",
    "v1.4": "2009-07-24",
    "v1.3b": "2009-03-30",
    "v1.3": "2009-03-20",
    "v1.2": "2009-01-13",
    "v1.1b": "2008-11-16",
    "v1.1": "2008-10-26",
    "v1.0b": "2008-04-08",
    "v1.0": "2008-04-05",
}

NOTES = {
    0: {"normal": "C", "sunvox": "C"},
    1: {"normal": "C#", "sunvox": "c"},
    2: {"normal": "D", "sunvox": "D"},
    3: {"normal": "D#", "sunvox": "d"},
    4: {"normal": "E", "sunvox": "E"},
    5: {"normal": "F", "sunvox": "F"},
    6: {"normal": "F#", "sunvox": "f"},
    7: {"normal": "G", "sunvox": "G"},
    8: {"normal": "G#", "sunvox": "g"},
    9: {"normal": "A", "sunvox": "A"},
    10: {"normal": "A#", "sunvox": "a"},
    11: {"normal": "B", "sunvox": "B"},
}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Provide path to sunvox file")
        sys.exit(1)
    sunvox_file = sys.argv[1]
    data = read_sunvox_file(sunvox_file)
    print(f">>> {sunvox_file}")

    for field in data:
        try:
            label = field["label"]
            data = field["data"]
            description = SUNVOX_CHUNKS[label]["descr"]
            if SUNVOX_CHUNKS[label]["method"]:
                data = SUNVOX_CHUNKS[label]["method"](data)
            if label == "VERS" or label == "BVER":
                try:
                    version = data
                    if data == "v1.9f":
                        version = "v1.9"
                    data = f"{version:<7} ({VERSION_DATES[version]})"
                except KeyError:
                    pass
            if type(data) == list:
                print(f"{label} - {description:<32}")
                for elem in data:
                    print(f"  {elem}")
                continue
            if data == b"":
                print(f"{label} - {description:<32}")
                continue
            print(f"{label} - {description:<32} :  {data}")
        except KeyError:
            print(field)
