#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Lecture et modification bornée de la configuration de cyan-skillfish-governor.

Le gouverneur (filippor/cyan-skillfish-governor, MIT) accepte n'importe quelle tension
jusqu'à 10 V : c'est donc ici qu'on borne. Les points ajoutés au-dessus de 2000 MHz
sont ceux de la courbe livrée (commentée) avec le gouverneur, jamais plus bas.

Commandes :
  show <fichier>
  check <fichier> <mV max> <MHz max>
  set-gpu <fichier> <MHz cible> <mV max> <MHz max>
  set-curve <fichier> "<MHz>:<mV> ..." <MHz max de la plage|0> <mV max> <MHz max>
  set-methods <fichier> kernel
  set-fix-freq <fichier> true|false
"""
import os
import re
import sys
import tempfile
import tomllib

# Courbe de référence du gouverneur au-dessus de 2000 MHz (default-config.toml).
REFERENCE = {2050: 980, 2100: 1000, 2125: 1020, 2150: 1035, 2200: 1050}
TARGETS = (2050, 2100, 2150, 2200)
GPU_MV_FLOOR = 700
ABS_MV_MAX = 1075
ABS_MHZ_MAX = 2200
# Plancher d'une courbe mesurée (set-curve), tiré des points restés stables sur une carte essayée
# le 27/12/2026 : 2000 MHz tenait à 900 mV (figeait à 870 mV), 2100 MHz tenait à 950 mV (figeait à
# 930 mV). Le plancher vaut 900 mV de 1850 à 2000 MHz, suit la droite entre les deux points mesurés
# (925 mV à 2050 MHz), puis 950 mV. Au-dessus de 2100 MHz, rien n'a été mesuré : la courbe de
# référence s'applique. Chaque carte a sa marge : le plancher n'écarte que ce qui est sous une
# valeur restée stable, il ne garantit pas la stabilité.
UV_FLOOR = ((1850, 900), (2000, 900), (2100, 950))
MEASURED_MHZ_MAX = 2100
CURVE_MHZ_MIN = 1000
# Réglages conseillés avec le noyau BC-250 de MastaG (gpu_busy_percent juste, moins de trafic SMU).
KERNEL_METHODS = (("gpu", "set-method", '"kernel"'), ("gpu-usage", "method", '"kernel"'),
                  ("gpu-usage", "fix-metrics", "false"), ("gpu-usage", "temp-read", '"sysfs"'))
HEADER = re.compile(r"^\s*\[\[\s*safe-points\s*\]\]\s*(#.*)?$")
TABLE = re.compile(r"^\s*\[")
KEYLINE = re.compile(r"^\s*(frequency|voltage)\s*=")


def die(code, msg):
    print("govcfg: " + msg, file=sys.stderr)
    sys.exit(code)


def load(path):
    try:
        with open(path, "rb") as f:
            raw = f.read()
        return raw.decode("utf-8"), tomllib.loads(raw.decode("utf-8"))
    except FileNotFoundError:
        die(3, f"{path} introuvable")
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        die(3, f"{path} illisible : {exc}")


def points_of(data):
    pts = []
    for p in data.get("safe-points", []):
        pts.append((int(p["frequency"]), int(p["voltage"])))
    return pts


def uv_floor(freq):
    """Plancher en mV : 0 sous le premier point, droite entre deux points, dernier point au-delà."""
    if freq < UV_FLOOR[0][0]:
        return 0
    for (f0, v0), (f1, v1) in zip(UV_FLOOR, UV_FLOOR[1:]):
        if freq <= f1:
            # Arrondi vers le haut, en entiers : jamais un millivolt sous la droite.
            return v0 + -(-(freq - f0) * (v1 - v0) // (f1 - f0))
    return UV_FLOOR[-1][1]


def reference_at(freq):
    """Tension de référence du point de référence le plus proche en dessous (0 sous 2050 MHz)."""
    return max((v for f, v in REFERENCE.items() if f <= freq), default=0)


def curve_problems(points, mv_max, mhz_max, reference_floor=True):
    """Problèmes d'une courbe. reference_floor=False : sous-voltage mesuré permis jusqu'à
    MEASURED_MHZ_MAX (étage govcurve), jamais sous UV_FLOOR ; au-delà, la courbe de référence."""
    out = []
    mv_max = min(mv_max, ABS_MV_MAX)
    mhz_max = min(mhz_max, ABS_MHZ_MAX)
    last_f, last_v = -1, -1
    for f, v in points:
        if f <= last_f:
            out.append(f"fréquences non croissantes autour de {f} MHz")
        if v < last_v:
            out.append(f"tension décroissante à {f} MHz ({v} mV après {last_v} mV)")
        if v > mv_max:
            out.append(f"{f} MHz à {v} mV dépasse {mv_max} mV")
        if f > mhz_max:
            out.append(f"point à {f} MHz au-dessus de {mhz_max} MHz")
        if f >= 1000 and v < GPU_MV_FLOOR:
            out.append(f"{f} MHz à {v} mV sous le plancher de {GPU_MV_FLOOR} mV")
        if reference_floor:
            ref = REFERENCE.get(f, 0) if f > 2000 else 0
        else:
            ref = reference_at(f) if f > MEASURED_MHZ_MAX else 0
        if v < ref:
            out.append(f"{f} MHz à {v} mV sous la courbe de référence ({ref} mV)")
        if v < uv_floor(f):
            out.append(f"{f} MHz à {v} mV sous le plancher de {uv_floor(f)} mV")
        last_f, last_v = f, v
    return out


def cmd_show(path):
    _text, data = load(path)
    rng = data.get("frequency-range", {})
    usage = data.get("gpu-usage", {})
    temp = data.get("temperature", {})
    print(f"min={rng.get('min', '')}")
    print(f"max={rng.get('max', '')}")
    print(f"fix_freq={str(usage.get('fix-freq', '')).lower()}")
    print(f"fix_metrics={str(usage.get('fix-metrics', '')).lower()}")
    print(f"set_method={data.get('gpu', {}).get('set-method', '')}")
    print(f"method={usage.get('method', '')}")
    print(f"temp_read={usage.get('temp-read', '')}")
    print(f"throttling={temp.get('throttling', '')}")
    print(f"recovery={temp.get('throttling_recovery', '')}")
    print("points=" + " ".join(f"{f}/{v}" for f, v in points_of(data)))


def cmd_check(path, mv_max, mhz_max):
    _text, data = load(path)
    probs = curve_problems(points_of(data), mv_max, mhz_max, reference_floor=False)
    rng_max = int(data.get("frequency-range", {}).get("max", 0) or 0)
    if rng_max > min(mhz_max, ABS_MHZ_MAX):
        probs.append(f"plage maximale {rng_max} MHz au-dessus de {min(mhz_max, ABS_MHZ_MAX)} MHz")
    thr = int(data.get("temperature", {}).get("throttling", 0) or 0)
    if thr == 0 or thr > 85:
        probs.append(f"seuil de bridage {thr} °C (0 = désactivé ; 85 °C au plus conseillé)")
    for p in probs:
        print(p)
    sys.exit(1 if probs else 0)


def strip_safe_points(lines):
    out, skipping = [], False
    for line in lines:
        if HEADER.match(line):
            skipping = True
            continue
        if skipping:
            if KEYLINE.match(line):
                continue
            skipping = False
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


def set_key(lines, section, key, value):
    """Remplace « key = ... » dans [section] ; ajoute la section ou la clé au besoin."""
    sec_re = re.compile(r"^\s*\[\s*" + re.escape(section) + r"\s*\]\s*(#.*)?$")
    key_re = re.compile(r"^\s*" + re.escape(key) + r"\s*=")
    start = None
    for i, line in enumerate(lines):
        if sec_re.match(line):
            start = i
            break
    if start is None:
        return lines + ["", f"[{section}]", f"{key} = {value}"]
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if TABLE.match(lines[j]):
            end = j
            break
    for j in range(start + 1, end):
        if key_re.match(lines[j]):
            comment = ""
            if "#" in lines[j]:
                comment = "  #" + lines[j].split("#", 1)[1]
            lines = list(lines)
            lines[j] = f"{key} = {value}{comment}"
            return lines
    lines = list(lines)
    lines.insert(start + 1, f"{key} = {value}")
    return lines


def write_atomic(path, text):
    st = os.stat(path)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".bc250-tune.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, st.st_mode & 0o7777)
        try:
            os.chown(tmp, st.st_uid, st.st_gid)
        except PermissionError:
            pass
        os.replace(tmp, path)
        folder = os.open(os.path.dirname(path) or ".", os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def cmd_set_gpu(path, target, mv_max, mhz_max):
    mv_max = min(mv_max, ABS_MV_MAX)
    mhz_max = min(mhz_max, ABS_MHZ_MAX)
    if target not in TARGETS:
        die(2, f"cible {target} MHz refusée ; cibles permises : {', '.join(map(str, TARGETS))}")
    if target > mhz_max:
        die(2, f"cible {target} MHz au-dessus de la limite {mhz_max} MHz")
    text, data = load(path)
    base = [(f, v) for f, v in points_of(data) if f <= 2000]
    if not base or base[-1][0] != 2000:
        die(3, "la courbe actuelle n'a pas de point à 2000 MHz : réglage manuel requis")
    new_points = base + [(f, v) for f, v in sorted(REFERENCE.items()) if f <= target]
    probs = curve_problems(new_points, mv_max, mhz_max)
    if probs:
        die(3, "courbe refusée : " + " ; ".join(probs))
    lines = strip_safe_points(text.splitlines())
    lines = set_key(lines, "frequency-range", "max", str(target))
    lines.append("")
    lines.append("# Points de tension gérés par bc250-tune (courbe de référence du gouverneur).")
    for f, v in new_points:
        lines += ["", "[[safe-points]]", f"frequency = {f}", f"voltage = {v}"]
    new_text = "\n".join(lines) + "\n"
    check = tomllib.loads(new_text)
    if points_of(check) != new_points or int(check["frequency-range"]["max"]) != target:
        die(5, "relecture incohérente : fichier non modifié")
    write_atomic(path, new_text)
    print(f"max={target} points=" + " ".join(f"{f}/{v}" for f, v in new_points))


def parse_curve(spec):
    points = {}
    for item in spec.split():
        m = re.fullmatch(r"(\d{3,4}):(\d{3,4})", item)
        if not m:
            die(2, f"point « {item} » : « MHz:mV » attendu (exemple 2100:960)")
        f, v = int(m.group(1)), int(m.group(2))
        if f in points:
            die(2, f"fréquence {f} MHz donnée deux fois")
        points[f] = v
    if not points:
        die(2, "aucun point donné")
    return points


def cmd_set_curve(path, spec, rng_max, mv_max, mhz_max):
    """Remplace les points à partir de la plus basse fréquence donnée, garde ceux du dessous."""
    new = parse_curve(spec)
    if min(new) < CURVE_MHZ_MIN:
        die(2, f"points sous {CURVE_MHZ_MIN} MHz refusés : la courbe basse reste celle du gouverneur")
    text, data = load(path)
    kept = [(f, v) for f, v in points_of(data) if f < min(new)]
    points = sorted(kept + list(new.items()))
    top = points[-1][0]
    if rng_max == 0:
        rng_max = top
    if rng_max > top:
        die(2, f"plage maximale {rng_max} MHz au-dessus du plus haut point ({top} MHz)")
    if rng_max < CURVE_MHZ_MIN:
        die(2, f"plage maximale {rng_max} MHz sous {CURVE_MHZ_MIN} MHz")
    # Le gouverneur refuse une courbe dont la tension baisse quand la fréquence monte, et le GPU
    # reste alors à sa fréquence de repos : on refuse avant d'écrire.
    probs = curve_problems(points, mv_max, mhz_max, reference_floor=False)
    if probs:
        die(3, "courbe refusée : " + " ; ".join(probs))
    lines = strip_safe_points(text.splitlines())
    lines = set_key(lines, "frequency-range", "max", str(rng_max))
    lines.append("")
    lines.append("# Points de tension gérés par bc250-tune (courbe mesurée sur cette carte).")
    for f, v in points:
        lines += ["", "[[safe-points]]", f"frequency = {f}", f"voltage = {v}"]
    new_text = "\n".join(lines) + "\n"
    check = tomllib.loads(new_text)
    if points_of(check) != points or int(check["frequency-range"]["max"]) != rng_max:
        die(5, "relecture incohérente : fichier non modifié")
    write_atomic(path, new_text)
    print(f"max={rng_max} points=" + " ".join(f"{f}/{v}" for f, v in points))


def cmd_set_methods(path, mode):
    if mode != "kernel":
        die(2, "seul « kernel » est permis")
    text, _data = load(path)
    lines = text.splitlines()
    for section, key, value in KERNEL_METHODS:
        lines = set_key(lines, section, key, value)
    new_text = "\n".join(lines) + "\n"
    check = tomllib.loads(new_text)
    usage, gpu = check.get("gpu-usage", {}), check.get("gpu", {})
    if (gpu.get("set-method"), usage.get("method"), usage.get("fix-metrics"),
            usage.get("temp-read")) != ("kernel", "kernel", False, "sysfs"):
        die(5, "relecture incohérente : fichier non modifié")
    if new_text != text:
        write_atomic(path, new_text)
    print("set_method=kernel method=kernel fix_metrics=false temp_read=sysfs")


def cmd_set_fix_freq(path, value):
    if value not in ("true", "false"):
        die(2, "true ou false attendu")
    text, data = load(path)
    if data.get("gpu-usage", {}).get("fix-freq") is (value == "true"):
        print(f"fix_freq={value}")
        return
    lines = set_key(text.splitlines(), "gpu-usage", "fix-freq", value)
    new_text = "\n".join(lines) + "\n"
    check = tomllib.loads(new_text)
    if check.get("gpu-usage", {}).get("fix-freq") is not (value == "true"):
        die(5, "relecture incohérente : fichier non modifié")
    if new_text != text:
        write_atomic(path, new_text)
    print(f"fix_freq={value}")


def to_int(value):
    try:
        return int(value)
    except ValueError:
        die(2, f"entier attendu : {value}")


def main(argv):
    if len(argv) < 3:
        die(2, __doc__)
    cmd, path = argv[1], argv[2]
    if cmd == "show":
        cmd_show(path)
    elif cmd == "check" and len(argv) == 5:
        cmd_check(path, to_int(argv[3]), to_int(argv[4]))
    elif cmd == "set-gpu" and len(argv) == 6:
        cmd_set_gpu(path, to_int(argv[3]), to_int(argv[4]), to_int(argv[5]))
    elif cmd == "set-curve" and len(argv) == 7:
        cmd_set_curve(path, argv[3], to_int(argv[4]), to_int(argv[5]), to_int(argv[6]))
    elif cmd == "set-methods" and len(argv) == 4:
        cmd_set_methods(path, argv[3])
    elif cmd == "set-fix-freq" and len(argv) == 4:
        cmd_set_fix_freq(path, argv[3])
    else:
        die(2, __doc__)


if __name__ == "__main__":
    main(sys.argv)
