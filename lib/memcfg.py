#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Lecture et changement prudent de la réserve vidéo (UMA_SIZE) de la BC-250.

La structure lue par l'ABL du BIOS vit dans la CMOS étendue (ports 0x72/0x73), aux
octets 0x90 à 0xAB. Sa description vient de fanoush/bc250_memcfg (MIT) ; ce module
est une réécriture qui ajoute des garde-fous :
  * signature et somme de contrôle vérifiées avant toute écriture ;
  * refus si un autre champ (horloge, timings GDDR6) sort de sa plage documentée ;
  * seule la taille UMA change, dans une liste blanche ; 2048 Mio est refusé ;
  * relecture après écriture et sauvegarde des 28 octets d'origine.
L'horloge et les timings GDDR6 ne sont jamais modifiés : c'est le réglage le plus
susceptible de rendre la carte muette sans programmateur SPI.

Mode d'essai : BC250_TUNE_TEST=1 et BC250_TUNE_ROOT=<dossier> lisent et écrivent
<dossier>/fake-cmos.bin (256 octets) au lieu du matériel.
"""
import fcntl
import os
import struct
import sys

OFFSET = 0x90
SIZE = 28
LINUX_TOOL_SIGNATURE = 0x42435041
ABL_SIGNATURE = 0x4C424124
SIGNATURES = {LINUX_TOOL_SIGNATURE: "LINUX_TOOL", ABL_SIGNATURE: "ABL",
              0x42534D43: "CMOS_BAD", 0x46544457: "WATCH_DOG_TIMER_FIRED",
              0x454B4843: "CHECKSUM_ERROR", 0x45474953: "SIGNATURE_ERROR"}
UMA_ALLOWED = (512, 1024, 4096, 6144, 8192)
UMA_FORBIDDEN = {2048: "2048 Mio empêche Linux de démarrer sur cette carte"}

# nom, format struct, plage (min, max) inclusive ou None
FIELDS = [
    ("Signature", "I", None),
    ("Checksum", "H", None),
    ("ClockSpeed", "H", (0x01C2, 0x06D6)),
    ("tCL", "B", (0x08, 0x21)),
    ("tRAS", "B", (0x15, 0x3A)),
    ("tRCDRD", "B", (0x08, 0x1B)),
    ("tRCDWR", "B", (0x08, 0x1B)),
    ("tRCAb", "B", (0x28, 0x5A)),
    ("tRCPb", "B", (0x00, 0x0B)),
    ("tRPAb", "B", (0x08, 0x1B)),
    ("tRPPb", "B", (0x00, 0x0B)),
    ("tRRDS", "B", (0x04, 0x0C)),
    ("tRRDL", "B", (0x04, 0x0C)),
    ("tRTP", "B", (0x00, 0x0E)),
    ("tFAW", "B", (0x04, 0x22)),
    ("tREF", "H", (1, 13000)),
    ("RFCPb", "H", None),
    ("tRFC", "H", None),
    ("UMA_SIZE", "H", (256, 16383)),
]
FMT = "<" + "".join(f[1] for f in FIELDS)
assert struct.calcsize(FMT) == SIZE


def die(code, msg):
    print("memcfg: " + msg, file=sys.stderr)
    sys.exit(code)


def test_mode():
    return os.environ.get("BC250_TUNE_TEST") == "1"


class RealCmos:
    PORT_INDEX, PORT_DATA = 0x72, 0x73

    def __init__(self):
        if os.geteuid() != 0:
            die(4, "droits root nécessaires")
        self.lock = os.open("/run/bc250-tune-cmos.lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.fd = os.open("/dev/port", os.O_RDWR | os.O_CLOEXEC)

    def read(self, offset, length):
        out = bytearray()
        for i in range(length):
            os.pwrite(self.fd, bytes([offset + i]), self.PORT_INDEX)
            out += os.pread(self.fd, 1, self.PORT_DATA)
        return bytes(out)

    def write(self, offset, data):
        for i, b in enumerate(data):
            os.pwrite(self.fd, bytes([offset + i]), self.PORT_INDEX)
            os.pwrite(self.fd, bytes([b]), self.PORT_DATA)

    def close(self):
        os.close(self.fd)
        fcntl.flock(self.lock, fcntl.LOCK_UN)
        os.close(self.lock)


class FakeCmos:
    def __init__(self):
        self.path = os.path.join(os.environ.get("BC250_TUNE_ROOT", ""), "fake-cmos.bin")

    def read(self, offset, length):
        with open(self.path, "rb") as f:
            f.seek(offset)
            return f.read(length)

    def write(self, offset, data):
        with open(self.path, "r+b") as f:
            f.seek(offset)
            f.write(data)

    def close(self):
        pass


def open_cmos():
    return FakeCmos() if test_mode() else RealCmos()


def checksum(raw):
    return sum(raw[6:SIZE]) & 0xFFFF


def decode(raw):
    return dict(zip((f[0] for f in FIELDS), struct.unpack(FMT, raw)))


def problems(raw):
    """Liste des raisons qui interdisent d'écrire en partant de ce contenu."""
    out = []
    values = decode(raw)
    sig = values["Signature"]
    if sig not in (LINUX_TOOL_SIGNATURE, ABL_SIGNATURE):
        out.append(f"signature 0x{sig:08X} ({SIGNATURES.get(sig, 'inconnue')}) : contenu non fiable")
    if values["Checksum"] != checksum(raw):
        out.append(f"somme de contrôle 0x{values['Checksum']:04X} fausse (0x{checksum(raw):04X} calculée)")
    for name, _fmt, rng in FIELDS:
        if rng is None:
            continue
        if not rng[0] <= values[name] <= rng[1]:
            out.append(f"{name}={values[name]} hors de la plage [{rng[0]}, {rng[1]}]")
    if values["UMA_SIZE"] % 16:
        out.append(f"UMA_SIZE={values['UMA_SIZE']} n'est pas un multiple de 16")
    return out


def cmd_show(_args):
    cmos = open_cmos()
    try:
        raw = cmos.read(OFFSET, SIZE)
    finally:
        cmos.close()
    values = decode(raw)
    print(f"signature={SIGNATURES.get(values['Signature'], 'INCONNUE')}")
    for name, _fmt, _rng in FIELDS[2:]:
        print(f"{name}={values[name]}")
    probs = problems(raw)
    print("etat=" + ("valide" if not probs else "invalide"))
    for p in probs:
        print("probleme=" + p)


def write_backup(path, raw):
    """La sauvegarde est sur le disque avant que la CMOS ne change."""
    with open(path, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    folder = os.open(os.path.dirname(path) or ".", os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(folder)
    finally:
        os.close(folder)


def cmd_set_uma(args):
    size, backup = int(args[0]), args[1]
    if size in UMA_FORBIDDEN:
        die(2, UMA_FORBIDDEN[size])
    if size not in UMA_ALLOWED:
        die(2, f"taille {size} Mio refusée ; tailles permises : {', '.join(map(str, UMA_ALLOWED))}")
    cmos = open_cmos()
    try:
        raw = cmos.read(OFFSET, SIZE)
        probs = problems(raw)
        if probs:
            die(3, "refus d'écrire : " + " ; ".join(probs))
        write_backup(backup, raw)
        values = list(struct.unpack(FMT, raw))
        values[0] = LINUX_TOOL_SIGNATURE
        values[-1] = size
        new = bytearray(struct.pack(FMT, *values))
        struct.pack_into("<H", new, 4, checksum(new))
        new = bytes(new)
        if problems(new):
            die(3, "contenu calculé invalide : abandon")
        cmos.write(OFFSET, new)
        if cmos.read(OFFSET, SIZE) != new:
            cmos.write(OFFSET, raw)
            die(5, "relecture différente : ancien contenu réécrit")
        print(f"UMA_SIZE {decode(raw)['UMA_SIZE']} -> {size} Mio (effet au prochain démarrage)")
    finally:
        cmos.close()


def with_uma(raw, size):
    """Le même contenu avec une autre taille UMA et sa somme de contrôle."""
    values = list(struct.unpack(FMT, raw))
    values[-1] = size
    new = bytearray(struct.pack(FMT, *values))
    struct.pack_into("<H", new, 4, checksum(new))
    return bytes(new)


def cmd_restore(args):
    with open(args[0], "rb") as f:
        raw = f.read()
    if len(raw) != SIZE or problems(raw):
        die(2, "sauvegarde inattendue : rien n'est écrit")
    old_uma = decode(raw)["UMA_SIZE"]
    cmos = open_cmos()
    try:
        now = cmos.read(OFFSET, SIZE)
        probs = problems(now)
        if probs:
            # CMOS effacée ou réécrite depuis : le BIOS remet ses propres valeurs.
            print("CMOS changée depuis (" + " ; ".join(probs) + ") : rien n'est réécrit ; "
                  f"la réserve d'avant était de {old_uma} Mio")
            return
        # Horloge ou timings changés depuis par un autre outil : ils restent, seule la taille revient.
        same = {k: v for k, v in decode(now).items() if k not in ("Signature", "Checksum", "UMA_SIZE")}
        new = raw if all(decode(raw)[k] == v for k, v in same.items()) else with_uma(now, old_uma)
        cmos.write(OFFSET, new)
        if cmos.read(OFFSET, SIZE) != new:
            cmos.write(OFFSET, now)
            die(5, "relecture différente après restauration")
        print(f"réserve vidéo de {old_uma} Mio remise (effet au prochain démarrage)")
    finally:
        cmos.close()


COMMANDS = {"show": (cmd_show, 0), "set-uma": (cmd_set_uma, 2), "restore": (cmd_restore, 1)}


def main(argv):
    if len(argv) < 2 or argv[1] not in COMMANDS:
        die(2, "usage : memcfg.py show | set-uma <Mio> <sauvegarde> | restore <sauvegarde>")
    func, nargs = COMMANDS[argv[1]]
    if len(argv) - 2 < nargs:
        die(2, f"{argv[1]} attend {nargs} argument(s)")
    if argv[1] == "set-uma":
        try:
            int(argv[2])
        except ValueError:
            die(2, "taille entière attendue")
    func(argv[2:])


if __name__ == "__main__":
    main(sys.argv)
