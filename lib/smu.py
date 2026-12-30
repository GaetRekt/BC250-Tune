#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Accès minimal et borné au SMU de la carte AMD BC-250 (file de messages 3).

Ce module n'envoie que les messages d'une liste blanche. Les adresses des boîtes aux
lettres et le codage des arguments viennent de bc250-collective/bc250_smu_oc (MIT) ;
la séquence du masque de cœurs vient de rw-r-r-0644/bc250-core-unlock (MIT). Voir
CREDITS.md.

Règles tenues ici, quel que soit l'appelant :
  * un verrou exclusif (flock) couvre chaque transaction entière ;
  * le délai d'attente se compte en secondes, pas en nombre de lectures ;
  * aucun message hors liste blanche ; l'adresse du masque de cœurs est codée en dur ;
  * jamais de fréquence CPU au-dessus de 3500 MHz sans décalage négatif de la courbe ;
  * refus si le gouverneur GPU (autre client du SMU) tourne.

Mode d'essai : BC250_TUNE_TEST=1 et BC250_TUNE_ROOT=<dossier> remplacent le matériel
par un faux SMU décrit dans <dossier>/fake-smu.json, et journalisent dans
<dossier>/fake-smu.log.
"""
import fcntl
import json
import os
import struct
import sys
import time

PCI_CONFIG = "/sys/bus/pci/devices/0000:00:00.0/config"
SMN_INDEX, SMN_DATA = 0xB8, 0xBC
Q3_CMD, Q3_RSP, Q3_ARG = 0x03B10A20, 0x03B10A80, 0x03B10A88
STATUS_OK = 0x01
DONE = {0x01, 0xFF, 0xFE, 0xFD, 0xFC}
STATUS_NAMES = {0x01: "OK", 0xFF: "échec", 0xFE: "message inconnu",
                0xFD: "prérequis manquant", 0xFC: "occupé"}

MSG_TEST = 0x01
MSG_CPU_VID = 0x36
MSG_CORE_FREQ = 0x43
MSG_SCALE = 0x50
MSG_CPU_TMAX = 0x8B
MSG_CPU_FMAX = 0x8F
MSG_SMN_WRITE_FF = 0x98
ALLOWED = {MSG_TEST, MSG_CPU_VID, MSG_CORE_FREQ, MSG_SCALE, MSG_CPU_TMAX,
           MSG_CPU_FMAX, MSG_SMN_WRITE_FF}

# Masque de présence des cœurs. 0x0115A870 est l'adresse employée par la plupart des
# outils publics ; 0x0005A870 en est l'alias relu pour contrôle seulement.
CORE_MASK_SMN = 0x0115A870
CORE_MASK_ALIAS = 0x0005A870
FACTORY_MASK = 0x77
UNLOCKED_MASK = 0xFF

# Bornes absolues. Le script bash applique en plus les limites du fichier de
# configuration, qui ne peuvent qu'être plus strictes.
CPU_FREQ_MIN, CPU_FREQ_MAX = 3500, 3800
CPU_SCALE_MIN, CPU_SCALE_MAX = -50, 0
CPU_VID_PREDICTED_MAX = 1250
CPU_TMAX_MIN, CPU_TMAX_MAX = 70, 90

TIMEOUT_S = 2.0
GLOBAL_LOCK = "/run/bc250-tune-smu.lock"


def root_prefix():
    return os.environ.get("BC250_TUNE_ROOT", "")


def test_mode():
    return os.environ.get("BC250_TUNE_TEST") == "1"


def die(code, msg):
    print("smu: " + msg, file=sys.stderr)
    sys.exit(code)


def vid_predict(freq_mhz, scale):
    """Tension CPU prévue (mV) pour une fréquence et un décalage de courbe.

    Modèle publié par bc250-collective/bc250_smu_oc (bc250_detect.py, MIT).
    """
    if freq_mhz < 3000:
        raise ValueError("modèle valable au-dessus de 3000 MHz seulement")
    p = -1.519 + scale * 0.004325
    q = 2800.0 - (scale * 10.0)
    return 0.0003 * freq_mhz * freq_mhz + p * freq_mhz + q


def check_cpu_request(freq, scale, tmax, vid_max=CPU_VID_PREDICTED_MAX):
    """Renvoie la liste des raisons de refus (vide si la demande est acceptable)."""
    errors = []
    if not CPU_FREQ_MIN <= freq <= CPU_FREQ_MAX:
        errors.append(f"fréquence {freq} MHz hors de [{CPU_FREQ_MIN}, {CPU_FREQ_MAX}]")
    if not CPU_SCALE_MIN <= scale <= CPU_SCALE_MAX:
        errors.append(f"décalage {scale} hors de [{CPU_SCALE_MIN}, {CPU_SCALE_MAX}]")
    if freq > CPU_FREQ_MIN and scale >= 0:
        errors.append("une fréquence au-dessus de 3500 MHz exige un décalage négatif "
                      "(sinon la tension suit la courbe sans plafond)")
    if not CPU_TMAX_MIN <= tmax <= CPU_TMAX_MAX:
        errors.append(f"température maximale {tmax} °C hors de [{CPU_TMAX_MIN}, {CPU_TMAX_MAX}]")
    vid_max = min(vid_max, CPU_VID_PREDICTED_MAX)
    if not errors:
        vid = vid_predict(freq, scale)
        if vid > vid_max:
            errors.append(f"tension prévue {vid:.0f} mV au-dessus de {vid_max} mV")
    return errors


def governor_running():
    """Vrai si un processus du gouverneur GPU tourne (lecture de /proc/*/comm seulement)."""
    proc = root_prefix() + "/proc"
    try:
        entries = os.listdir(proc)
    except OSError:
        return False
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(os.path.join(proc, entry, "comm"), encoding="utf-8") as f:
                if f.read().strip().startswith("cyan-skillfish"):
                    return True
        except OSError:
            continue
    return False


class RealSmu:
    """Fenêtre SMN du pont racine 00:00.0, verrouillée par flock pendant chaque transaction."""

    def __init__(self):
        self.fd = os.open(PCI_CONFIG, os.O_RDWR | os.O_CLOEXEC)
        os.makedirs(os.path.dirname(GLOBAL_LOCK), exist_ok=True)
        self.lock_fd = os.open(GLOBAL_LOCK, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)

    def close(self):
        os.close(self.fd)
        os.close(self.lock_fd)

    def _lock(self):
        fcntl.flock(self.lock_fd, fcntl.LOCK_EX)
        fcntl.flock(self.fd, fcntl.LOCK_EX)

    def _unlock(self):
        fcntl.flock(self.fd, fcntl.LOCK_UN)
        fcntl.flock(self.lock_fd, fcntl.LOCK_UN)

    def _rd(self, reg):
        os.pwrite(self.fd, struct.pack("<I", reg), SMN_INDEX)
        return struct.unpack("<I", os.pread(self.fd, 4, SMN_DATA))[0]

    def _wr(self, reg, val):
        os.pwrite(self.fd, struct.pack("<I", reg), SMN_INDEX)
        os.pwrite(self.fd, struct.pack("<I", val & 0xFFFFFFFF), SMN_DATA)

    def smn_read(self, reg):
        self._lock()
        try:
            return self._rd(reg)
        finally:
            self._unlock()

    def send(self, msg, arg=0):
        """Envoie un message de la file 3 et renvoie (statut, argument relu)."""
        if msg not in ALLOWED:
            die(2, f"message 0x{msg:02X} hors de la liste blanche")
        self._lock()
        try:
            end = time.monotonic() + TIMEOUT_S
            while self._rd(Q3_RSP) not in DONE:
                if time.monotonic() > end:
                    die(5, "boîte aux lettres occupée : abandon, ne pas réessayer en boucle")
                time.sleep(0.002)
            self._wr(Q3_RSP, 0)
            self._wr(Q3_ARG, arg)
            self._wr(Q3_ARG + 4, 0)
            self._wr(Q3_CMD, msg)
            end = time.monotonic() + TIMEOUT_S
            while True:
                status = self._rd(Q3_RSP)
                if status in DONE:
                    return status, self._rd(Q3_ARG)
                if time.monotonic() > end:
                    die(5, f"pas de réponse au message 0x{msg:02X} : abandon")
                time.sleep(0.002)
        finally:
            self._unlock()


class FakeSmu:
    """Faux SMU pour les essais sans matériel."""

    def __init__(self):
        base = root_prefix()
        self.state_path = os.path.join(base, "fake-smu.json")
        self.log_path = os.path.join(base, "fake-smu.log")
        with open(self.state_path, encoding="utf-8") as f:
            self.state = json.load(f)

    def close(self):
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f)

    def _log(self, text):
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def smn_read(self, reg):
        self._log(f"read 0x{reg:08X}")
        if reg in (CORE_MASK_SMN, CORE_MASK_ALIAS):
            return int(self.state.get("mask", FACTORY_MASK))
        return 0

    def send(self, msg, arg=0):
        if msg not in ALLOWED:
            die(2, f"message 0x{msg:02X} hors de la liste blanche")
        self._log(f"msg 0x{msg:02X} arg 0x{arg & 0xFFFFFFFF:08X}")
        status = int(self.state.get("status", STATUS_OK))
        reply = 0
        if msg == MSG_TEST:
            reply = arg + 1
        elif msg == MSG_CPU_VID:
            reply = int(self.state.get("vid_mv", 1000))
        elif msg == MSG_SMN_WRITE_FF and status == STATUS_OK and arg == CORE_MASK_SMN:
            self.state["mask"] = (int(self.state.get("mask", FACTORY_MASK)) & ~0xFF) | 0xFF
        return status, reply


def open_smu():
    if test_mode():
        return FakeSmu()
    if os.geteuid() != 0:
        die(4, "droits root nécessaires")
    return RealSmu()


def expect_ok(smu, msg, arg=0, what=""):
    status, reply = smu.send(msg, arg)
    if status != STATUS_OK:
        die(6, f"{what or hex(msg)} : le SMU répond « {STATUS_NAMES.get(status, hex(status))} »")
    return reply


def probe(smu):
    reply = expect_ok(smu, MSG_TEST, 123, "message de test")
    if reply != 124:
        die(6, f"message de test : réponse {reply}, 124 attendu")


def pack_s16(value):
    return struct.unpack("<I", struct.pack("<h", int(value)) + b"\x00\x00")[0]


def cmd_cpu_apply(args):
    freq, scale, tmax = int(args[0]), int(args[1]), int(args[2])
    vid_max = int(args[3]) if len(args) > 3 else CPU_VID_PREDICTED_MAX
    errors = check_cpu_request(freq, scale, tmax, vid_max)
    if errors:
        die(2, "refus : " + " ; ".join(errors))
    smu = open_smu()
    try:
        probe(smu)
        expect_ok(smu, MSG_CPU_TMAX, tmax, "température maximale CPU")
        # Décalage d'abord, fréquence ensuite : jamais l'inverse.
        expect_ok(smu, MSG_SCALE, pack_s16(scale), "décalage de courbe")
        expect_ok(smu, MSG_CPU_FMAX, freq, "fréquence maximale CPU")
        vid = expect_ok(smu, MSG_CPU_VID, 0, "lecture de tension")
        print(f"vid_mv={vid}")
        # Le modèle de tension n'est qu'une prévision : la tension relue fait foi.
        limit = min(vid_max, CPU_VID_PREDICTED_MAX)
        if vid > limit:
            expect_ok(smu, MSG_CPU_FMAX, CPU_FREQ_MIN, "fréquence maximale CPU")
            expect_ok(smu, MSG_SCALE, pack_s16(0), "décalage de courbe")
            die(10, f"tension relue {vid} mV au-dessus de {limit} mV : CPU remis à "
                    f"{CPU_FREQ_MIN} MHz sans décalage")
    finally:
        smu.close()


def cmd_cpu_defaults(_args):
    smu = open_smu()
    try:
        probe(smu)
        # Fréquence d'abord vers le bas, puis décalage nul.
        expect_ok(smu, MSG_CPU_FMAX, CPU_FREQ_MIN, "fréquence maximale CPU")
        expect_ok(smu, MSG_SCALE, pack_s16(0), "décalage de courbe")
        print("cpu=défaut")
    finally:
        smu.close()


def cmd_cpu_vid(_args):
    smu = open_smu()
    try:
        probe(smu)
        print(f"vid_mv={expect_ok(smu, MSG_CPU_VID, 0, 'lecture de tension')}")
    finally:
        smu.close()


def cmd_read_mask(_args):
    smu = open_smu()
    try:
        main = smu.smn_read(CORE_MASK_SMN)
        alias = smu.smn_read(CORE_MASK_ALIAS)
        print(f"mask=0x{main & 0xFF:02X} raw=0x{main:08X} alias_raw=0x{alias:08X}")
    finally:
        smu.close()


def cmd_unlock_cores(_args):
    smu = open_smu()
    try:
        before = smu.smn_read(CORE_MASK_SMN)
        alias = smu.smn_read(CORE_MASK_ALIAS)
        print(f"avant : 0x{before:08X} (alias 0x{alias:08X})")
        if before & 0xFF == UNLOCKED_MASK:
            print("déjà débloqué : un redémarrage à chaud fera apparaître les 8 cœurs")
            return
        if before & 0xFF != FACTORY_MASK:
            die(7, f"masque inattendu 0x{before & 0xFF:02X} (0x77 attendu) : refus")
        probe(smu)
        expect_ok(smu, MSG_SMN_WRITE_FF, CORE_MASK_SMN, "écriture du masque")
        time.sleep(0.2)
        after = smu.smn_read(CORE_MASK_SMN)
        alias = smu.smn_read(CORE_MASK_ALIAS)
        print(f"après : 0x{after:08X} (alias 0x{alias:08X})")
        if after & 0xFF != UNLOCKED_MASK:
            die(8, "le masque n'a pas pris")
    finally:
        smu.close()


def cmd_predict(args):
    freq, scale = int(args[0]), int(args[1])
    print(f"{vid_predict(freq, scale):.0f}")


def cmd_check_cpu(args):
    freq, scale, tmax = int(args[0]), int(args[1]), int(args[2])
    vid_max = int(args[3]) if len(args) > 3 else CPU_VID_PREDICTED_MAX
    errors = check_cpu_request(freq, scale, tmax, vid_max)
    for e in errors:
        print(e)
    sys.exit(1 if errors else 0)


COMMANDS = {
    "cpu-apply": (cmd_cpu_apply, 3, True),
    "cpu-defaults": (cmd_cpu_defaults, 0, True),
    "cpu-vid": (cmd_cpu_vid, 0, True),
    "read-mask": (cmd_read_mask, 0, True),
    "unlock-cores": (cmd_unlock_cores, 0, True),
    "predict": (cmd_predict, 2, False),
    "check-cpu": (cmd_check_cpu, 3, False),
}


def main(argv):
    if len(argv) < 2 or argv[1] not in COMMANDS:
        die(2, "usage : smu.py " + "|".join(sorted(COMMANDS)))
    func, nargs, touches_smu = COMMANDS[argv[1]]
    args = argv[2:]
    if len(args) < nargs:
        die(2, f"{argv[1]} attend {nargs} argument(s)")
    try:
        [int(a) for a in args]
    except ValueError:
        die(2, "arguments entiers attendus")
    if touches_smu and governor_running():
        die(9, "le gouverneur GPU tourne : arrêtez-le avant tout échange avec le SMU")
    func(args)


if __name__ == "__main__":
    main(sys.argv)
