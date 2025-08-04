#!/usr/bin/python3

# https://radiant-voices.readthedocs.io/en/latest/sunvox-file-format.html
# https://github.com/metrasynth/radiant-voices

import sys
import math

NOTES = {
    0: "C",
    1: "C#",
    2: "D",
    3: "D#",
    4: "E",
    5: "F",
    6: "F#",
    7: "G",
    8: "G#",
    9: "A",
    10: "A#",
    11: "B",
}


def int_to_hex(i):
    return hex(i)[2:].upper()


def byte_to_int(b):
    return int.from_bytes(b, byteorder="little")


def byte_to_signed(b):
    return int.from_bytes(b, byteorder="little", signed=True)


def byte_to_str(b):
    return b.decode("utf-8")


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


def byte_to_flag(b):
    return f"{b[3]} {b[2]} {b[1]} {b[0]}"


def byte_to_scale(b):
    base_percentage = int(f"{b[1]}{b[2]}{b[3]}")
    additional_percentage = math.ceil(b[0] / 2.56)
    return f"{base_percentage + additional_percentage}%"


def byte_to_volume(b):
    base_percentage = int(f"{b[1]}{b[2]}{b[3]}")
    additional_percentage = math.ceil(b[0] / 2.56)
    return f"{base_percentage + additional_percentage - 1}%"


def byte_to_mask(b):
    return "".join([str((b[0] >> i) & 1) for i in reversed(range(8))])


def bytes_to_notes(b):
    notes = []
    for i in range(0, len(b), 8):
        midi_note = max(b[0 + i] - 1, 0)
        note_name = NOTES[midi_note % 12]
        volume = max(b[1 + i] - 1, 0)
        target_module = max(b[2 + i] - 1, 0)
        controller = b[3 + i]
        effect = b[4 + i]
        x_param = b[5 + i]
        y_param = b[6 + i]
        dunno = b[7 + i]
        if midi_note == 0 and volume == 0 and target_module == 0:
            note_repr = "----"
            notes.append(note_repr)
            continue
        note_repr = f"{midi_note:_<2}_{note_name:_<2}_{volume:_>3}_>{target_module}"
        if controller or effect:
            note_repr += f"{controller} {effect} : {x_param} {y_param}"
        note_repr += f"  ({dunno}..)"
        notes.append(note_repr)
    return notes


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


def byte_to_rgb(b):
    rgb_string = f"RGB [{b[0]}, {b[1]}, {b[2]}]"
    val = int.from_bytes(b, byteorder="big")
    hex_string = f"#{int_to_hex(val):0>6}"
    return f"{rgb_string} {hex_string}"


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
    "FLGS": {"descr": "Flags", "method": byte_to_flag},
    "SFGS": {"descr": "SFlags", "method": byte_to_flag},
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
    "PFLG": {"descr": "Pattern appearance flags", "method": byte_to_flag},
    "PICO": {"descr": "Pattern icon data", "method": render_bitmap},
    "PFGC": {"descr": "Pattern icon foreground color ", "method": byte_to_rgb},
    "PBGC": {"descr": "Pattern icon background color", "method": byte_to_rgb},
    "PFFF": {"descr": "Pattern flags", "method": byte_to_flag},
    "PXXX": {"descr": "Pattern xpos in timeline", "method": byte_to_signed},
    "PYYY": {"descr": "Pattern ypos in timeline", "method": byte_to_signed},
    "PEND": {"descr": "End of pattern data", "method": None},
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
