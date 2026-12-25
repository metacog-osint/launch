"""Back-test of the claims forum thread titles made before launches flew (launch/claims.py).

Reads stored copies only, makes no request: the site's data/launches.json (what flew) and the two forums' title
histories in history/. Prints the tables of docs/validation/claims.md as Markdown.

    python tools/backtest_claims.py --launches DIR/launches.json [--nsf FILE] [--nk FILE] [--rows OUT.json]

Right or wrong: a vehicle claim, when the launch's vehicle is one of those named; a payload claim, when the series it
names is among the launch's programmes, or, for a payload that is no series, when its name stands in the launch's own
names. What neither rule settles was settled by hand (HAND), each with its reason.

Base rate, on the same launches and from the launches flown before each alone: for the payload, the series the vehicle
had flown most from that site; for the vehicle, the one the site had flown most; recent launches count more,
exp(-age / 3 years). It is given the true vehicle and the true site.

One launch is one case. A thread's titles are one origin, the last that stood at the day asked about; where both
forums have a thread, the launch counts once. Ranges draw whole site-years, since launches come in campaigns.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import claims, payloads, repeats  # noqa: E402

LEADS = (0, 1 / 24, 0.25, 1, 3, 7, 14, 30)
# Payload claims no rule settles, by forum and thread and a piece of the title: (right, why).
HAND: dict[tuple[str, str, str], tuple[bool | None, str]] = {
    ("nk", "11425", "Гео-ИК2"): (True, "Geo-IK-2 No. 12 flew"),
    ("nk", "11425", "Муссон"): (True, "Musson-2 is Geo-IK-2, which flew"),
    ("nk", "19410", "TL-1-05"): (True, "Tianlian 1-05 flew"),
    ("nk", "19633", "RSW"): (True, "the fusion test satellites flew"),
    ("nk", "21732", "ГМ"): (None, "a mass model; the title names no payload"),
    ("nk", "11879", "Белинтерсат"): (True, "Belintersat-1 flew"),
    ("nk", "10807", "Ломоносов"): (True, "Lomonosov flew"),
    ("nk", "15993", "VENUS"): (True, "Venus and OPTSAT-3000 flew"),
    ("nk", "16306", "Optical-6"): (True, "IGS Optical-6 flew"),
    ("nk", "16923", "KL-"): (True, "KL-Alpha A and B flew"),
    ("nk", "17914", "XJY-6"): (True, "XJY-6 was aboard"),
    ("nk", "18057", "Гонец"): (True, "Gonets-M 27 to 29 flew"),
    ("nk", "18337", "Гонец"): (True, "Gonets-M 30 to 32 flew"),
    ("nk", "18454", "NuSat"): (True, "NuSat 9 to 18 flew"),
    ("nk", "18440", "JDRS"): (True, "the data relay satellite flew"),
    ("nk", "18562", "миссия 2"): (None, "a test flight with no payload"),
    ("nk", "18477", "ELaNa"): (True, "ELaNa 20 flew"),
    ("nk", "18912", "Amaz"): (True, "Amazonia-1 flew"),
    ("nk", "18824", "XJY-6-02"): (None, "Shiyan 9 flew; whether it is the second XJY-6 is not public"),
    ("nk", "19067", "Цилу"): (True, "Qilu-1 flew"),
    ("nk", "19417", "Ningxia-1"): (True, "the second Ningxia-1 group flew, under the name Zhongzi 02"),
    ("nk", "19763", "солнечная"): (True, "the solar observatory CHASE (Xihe) flew"),
    ("nk", "19938", "Golden Bauhinia"): (True, "a Golden Bauhinia satellite was aboard"),
    ("nk", "20011", "HOTS"): (None, "a platform's name, not a satellite's"),
    ("nk", "20119", "Venture Class"): (True, "the VCLS Demo 2 mission flew"),
    ("nk", "20458", "L-SAR"): (True, "L-SAR 01B (Ludi Tance 1-01B) flew"),
    ("nk", "20264", "Yinhe"): (True, "Yinhe 2-01 to 06 flew"),
    ("nk", "20807", "Барс"): (True, "Bars-M No. 3 flew"),
    ("nk", "20857", "Yinge"): (False, "Geely's first group flew"),
    ("nk", "18811", "ASO-S"): (True, "ASO-S flew"),
    ("nk", "21637", "Xiguang"): (None, "not settled: GCAT names several small satellites"),
    ("nk", "20831", "Prometheus"): (True, "Prometheus 2 was aboard"),
    ("nk", "21696", "Qilu"): (True, "Qilu-2 and 3 flew"),
    ("nk", "21768", "Radar-7"): (True, "IGS Radar-7 flew"),
    ("nk", "18979", "Луч"): (True, "Luch-5Kh flew"),
    ("nk", "22243", "ЭМКА"): (False, "Bars-M No. 4 flew"),
    ("nk", "22315", "Hongtu"): (True, "Hongtu-1, also PIESAT 1 to 4, flew"),
    ("nk", "21732", "ALOS-4"): (False, "the test payload VEP-4 flew"),
    ("nk", "17433", "Аист-2"): (True, "both Aist-2T flew"),
    ("nsf", "61428", "Jili"): (True, "Geely group 03 flew"),
    ("nsf", "60441", "SpX-30"): (False, "CRS-31 flew; the title had the number wrong"),
    ("nsf", "60441", "SpX-31"): (True, "CRS-31 flew"),
    ("nsf", "60712", "Radar-8"): (True, "IGS Radar-8 flew"),
    ("nsf", "61118", "preparations"): (None, "a Starship test; the title names no payload"),
    ("nsf", "61632", "E-Space"): (True, "an E-Space satellite flew"),
    ("nsf", "61905", "CRAC-2"): (False, "SuperView 2-03 and 04 flew"),
    ("nsf", "61816", "Kin"): (True, "a Kineis group flew"),
    ("nsf", "61824", "Maiden"): (None, "a first flight; the title names no payload"),
    ("nsf", "61890", "NROL-1xx"): (True, "an NRO launch, number not yet given"),
    ("nsf", "61430", "Shantou"): (True, "the same satellite as Tianqi-33, which flew"),
    ("nsf", "62001", "StriX"): (True, "StriX-2 flew"),
    ("nsf", "61859", "Qiafan"): (True, "a Qianfan group flew"),
    ("nsf", "61758", "Kaiwu"): (None, "not settled: several small satellites flew"),
    ("nsf", "62447", "Kin"): (True, "a Kineis group flew"),
    ("nsf", "62273", "OroraTech"): (True, "OroraTech's OTC-P1 flew"),
    ("nsf", "61342", "Fram2"): (True, "Fram2 flew"),
    ("nsf", "62721", "NROL-48"): (True, "an NRO launch, NROL-145"),
    ("nsf", "61903", "SpX-32"): (True, "CRS-32 flew"),
    ("nsf", "63085", "Lyra"): (True, "an EchoStar Lyra flew, number 4"),
    ("nsf", "61122", "MTG-S1"): (True, "MTG-S1 flew"),
    ("nsf", "62946", "Jiangsu Dizhi"): (None, "a customer's name, not a satellite's"),
    ("nsf", "62636", "SpX-33"): (True, "CRS-33 flew"),
    ("nk", "22427", "КНДР"): (True, "a reconnaissance satellite, North Korea's first: Malligyong-1"),
    ("nk", "22640", "MN100-2"): (None, "maker's model names; not tied to the satellites that flew"),
    ("nk", "22731", "DS-SAR"): (True, "DS-SAR flew"),
    ("nk", "22830", "Маллигён"): (True, "Malligyong-1, third try"),
    ("nk", "22917", "Сянган"): (False, "an internet test satellite and CX-20 flew"),
    ("nk", "23065", "Starpool-02A"): (True, "Starpool is Xingchi; Xingchi-1A flew, with Tianyan-16"),
    ("nk", "23068", "MisrSat"): (False, "Haiyang 3-01 flew; MisrSat-2 flew 18 days later"),
    ("nk", "23076", "IGS"): (True, "IGS Optical-8 flew"),
    ("nk", "23255", "Xianggang"): (False, "Shiyan 24C flew"),
    ("nk", "23641", "quick response"): (True, "the quick-response small satellite flew"),
    ("nk", "23880", "Маллигён"): (True, "a Malligyong flew, numbered 1-1 and not 2"),
    ("nk", "24108", "Nyx Bikini"): (True, "both capsules flew"),
    ("nk", "24250", "Radar-8"): (True, "IGS Radar-8 flew"),
    ("nk", "25610", "EOS-N1"): (True, "EOS-N1 flew"),
    ("nsf", "63264", "Hashiao"): (False, "Pakistan's PRSC-S1 flew"),
    ("nsf", "63278", "Jili"): (True, "Geely group 05 flew"),
    ("nsf", "63416", "HTV-X1"): (True, "HTV-X1 flew"),
    ("nsf", "63538", "NROL-77"): (True, "NROL-77 flew"),
    ("nsf", "63646", "StriX"): (True, "StriX-5 flew"),
    ("nsf", "64187", "Aerjiliya"): (True, "Algeria's Alsat-3A flew"),
    ("nsf", "64194", "NROL-TBD"): (True, "an NRO launch, number not yet given"),
    ("nsf", "64205", "ESA LEO-PNT"): (False, "Open Cosmos flew"),
    ("nsf", "65014", "NROL-TBD"): (True, "an NRO launch, number not yet given"),
    ("nsf", "33017", "Belintersat"): (True, "Belintersat-1, built on ChinaSat-15's platform, flew"),
    ("nsf", "48989", "Glonass"): (True, "Kosmos-2544 is Glonass-M (Uragan-M No. 759)"),
    ("nsf", "50386", "Glonass"): (True, "Kosmos-2564 is Glonass-M (Uragan-M No. 761)"),
    ("nsf", "49641", "Yinhe"): (True, "GalaxySpace's Yinhe 1 flew"),
    ("nsf", "55541", "Yinhe"): (True, "six GalaxySpace satellites flew; GCAT numbers the group Yinhe 2"),
}
# Threads tied to a launch they are not about.
NOT_THIS = {("nk", "25380"): "Hanbit-Nano's thread, tied by its hour to a Falcon 9; Hanbit-Nano flew five days later",
            ("nsf", "62092"): "Starlink 12-6, tied to the Astranis launch of the same day",
            ("nsf", "62642"): "Starlink 11-13, tied to Fram2", ("nsf", "62909"): "Starlink 11-18, tied to a GPS launch"}
# A title about another launch inside a thread that is tied rightly (posts moved in): (forum, thread, piece of it).
STRAY = (("nk", "21434", "Яогань-36"), ("nk", "22204", "КНДР"))


# What each payload claim on a Chinese launch rested on when it was made, read by hand from the replies up to that time
# with the outcome hidden; crew, cargo and lunar flights, always announced, are left out. "announced": the operator, the
# maker, an agency or state media had named it. "reported": other watchers or unsigned posts named it. "worked out": a
# member took it from the drop zones, the orbit or an earlier launch, or called it a guess. "not stated": no reply says.
RESTED = {
    "announced": {"nk": ("8787 11879 15044 15421 15841 16923 17931 18382 18389 18454 18578 18811 19337 19763 19938 20190 20264 20291 "
               "20473 20975 21377 21696 21726 21947 22092 22097 22371 22434 22503 22640 22828 22917 24160 24472 25250"),
        "nsf": ("25474 26375 27538 27625 27702 28045 28509 28524 28770 29968 30011 30224 30334 30407 30409 30919 31260 31710 "
               "33017 33351 33912 34122 34230 35742 35743 36437 36970 37078 37457 37717 38110 38183 38664 38698 38721 39203 "
               "40298 40433 40613 40865 42798 42965 43370 44048 44209 45066 45323 45333 46247 47023 47093 47094 47198 47505 "
               "48087 49640 49698 49871 50274 50320 50642 52336 53665 54638 54817 54886 55420 55541 55642 55650 56208 56261 "
               "56321 56756 56920 57276 57482 57734 57807 57986 58082 58160 58339 58343 58620 58800 59024 59028 59054 59146 "
               "59423 59884 60112 60236 60438 60680 60890 60916 61428 61430 61758 61982 62232 62654 62946 63849 64668")},
    "reported": {"nk": ("14988 16544 16559 16594 16739 16752 16763 16765 16780 16865 17914 18023 18121 18122 18293 18311 18351 18444 "
               "18453 18504 18538 18552 18607 18824 19067 19236 19339 19633 19668 19684 20547 20592 21059 21267 21297 21626 "
               "21637 21743 22315 22836 23065 23244 23634 23776 24910 25079 25762"),
        "nsf": ("27519 28199 28480 28864 28904 29283 29982 30016 30336 30487 32148 32847 33321 34397 35386 35582 35895 37977 "
               "38214 38548 38671 38722 38786 39352 39943 40297 40432 40528 40754 41046 41604 41796 42068 42261 43127 43129 "
               "43297 43775 44036 44234 44235 44549 44576 44683 44685 44967 45170 45861 46093 46125 46159 46161 46409 46414 "
               "46452 46472 46640 46833 46903 47005 47073 48053 49161 49269 49503 49515 49523 49641 49798 50062 50321 50392 "
               "50517 50643 51448 51493 51561 51654 51847 51853 52004 52047 52312 52846 52876 53491 53792 54052 54087 54155 "
               "54156 54217 54523 54598 54846 54931 55071 55327 55328 56150 56362 56494 56743 56757 56790 56858 56903 57185 "
               "57308 57327 57577 57939 57947 58027 58029 58562 59139 60543 60759 61838 63300 63914")},
    "worked out": {"nk": ("18829 19417 19946 20011 20741 20857 20884 21113 21256 21299 21500 21695 22069 23068 23218 23255 23306 23865 "
               "24233 24444 25690 25761"),
        "nsf": ("33346 33371 35452 36102 36115 38609 43126 44301 44388 44601 50555 51915 53127 53243 53259 53688 54062 55133 "
               "55374 55454 56023 56045 56394 56424 56990 57183 57480 57681 57724 57855 58398 58503 59191 59484 59528 60614 "
               "62601 63264 63596 64067 64536")},
    "not stated": {"nk": ("13954 18141 18378 18900 19185 19288 19410 19439 19630 20458 21081 21251 21475 22932 23216 23242 23922 24243 "
               "24482 24523 24846 25228 25328 25622 25664"),
        "nsf": ("28563 32914 35583 36380 37888 38375 38619 38785 39415 40396 40679 44114 44165 44236 46051 46157 46158 46160 "
               "46303 47091 47092 48034 49070 49133 50267 51023 51126 51367 51619 52873 53462 53464 54221 54314 54565 54602 "
               "55356 55675 56949 57128 57244 57265 57649 57823 58313 58428 58873 59059 59422 59434 59638 60811 61446 61615 "
               "61824 61859 61905 61943 62728 63278 63358 63361 63654 63822 63957 63985 64130 64151 64209 64223 64705 64927 "
               "64980")},
}
RESTS = {(f, t): how for how, by in RESTED.items() for f, ids in by.items() for t in ids.split()}


def pct(k: int, n: int) -> str:
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def hand(row: dict) -> list:
    return [ok for (f, t, piece), (ok, _) in HAND.items()
            if row["forum"] == f and row["thread"] == t and piece.lower() in row["title"].lower()]


def judge(row: dict, rec: dict) -> dict:
    """The row with `veh_ok` and `pay_ok`: True, False, or None (nothing claimed, or nothing to score it against)."""
    v, p = row["vehicle"], row["payload"]
    row["veh_ok"] = claims.vehicle_right(v["names"], rec.get("vehicle")) if v["names"] else None
    row["pay_ok"], row["open"] = None, False
    if p["firm"] != claims.NONE:
        h = hand(row)
        row["pay_ok"] = h[0] if h else claims.payload_right(p, rec)
        row["open"] = not h and row["pay_ok"] is None and payloads.known(rec)
    return row


def base(rec: dict, past: list[dict]) -> dict:
    """{series: {name: share}, vehicle: {name: share}} of the launches flown before `rec` from its site."""
    t = payloads._dt(rec["time"])
    prior = [p for p in past if p["time"] < rec["time"] and payloads._same_site(p, rec)]
    s, v = Counter(), Counter()
    for p in prior:
        w = payloads.weight(p, t, payloads.TAU_YEARS)
        v[p.get("vehicle")] += w
        if p.get("vehicle") == rec.get("vehicle") and repeats.flew(p):
            s[repeats.flew(p)] += w
    return {k: {n: x / sum(c.values()) for n, x in c.items()} for k, c in (("series", s), ("vehicle", v))}


def top(shares: dict):
    return max(sorted(shares, key=str), key=shares.get) if shares else None


def named_series(name: str | None, rec: dict) -> bool:
    return bool(name) and (name == repeats.flew(rec) or name in (rec.get("programmes") or []) and name not in repeats.HEADINGS)


def rests(case: dict) -> str | None:
    """What the launch's payload claim rested on (RESTED), the firmest of its threads'."""
    got = {RESTS.get((rows[0]["forum"], rows[0]["thread"])) for rows in case["threads"]}
    return next((h for h in RESTED if h in got), None)


def named_late(case: dict) -> bool:
    """A title said the payload was not known, and a later one named it, all before lift-off."""
    for rows in case["threads"]:
        rows = sorted(rows, key=lambda r: -r["lead"])
        k = next((i for i, r in enumerate(rows) if r["payload"]["firm"] != claims.NONE), None)
        if k:
            return True
    return False


def cases(threads: list[dict], past: list[dict], as_tied: bool = False) -> list[dict]:
    """One case per launch with a thread: {launch, base, threads: [[row, ...]]}. `as_tied` keeps the threads and titles
    found to be about another launch (NOT_THIS, STRAY)."""
    by: dict[str, dict] = {}
    for t in threads:
        rec = t["launch"]
        if rec.get("kind") != "Orbital" or not as_tied and (t["forum"], t["thread"]) in NOT_THIS:
            continue
        rows = [judge(r, rec) for r in claims.read(t)
                if as_tied or not any((f, n) == (t["forum"], t["thread"]) and piece in r["title"] for f, n, piece in STRAY)]
        c = by.setdefault(rec["id"], {"launch": rec, "threads": []})
        if rows:
            c["threads"].append(rows)
    for c in by.values():
        c["base"] = base(c["launch"], past)
        c["base_pay_ok"] = named_series(top(c["base"]["series"]), c["launch"])
        c["base_veh_ok"] = top(c["base"]["vehicle"]) == c["launch"].get("vehicle")
    return sorted(by.values(), key=lambda c: c["launch"]["time"])


def distinct(case: dict, key: str) -> list[tuple[dict, bool]]:
    """Every different claim the launch's titles made before lift-off, each once: [(row that made it first, right)]."""
    ok = "veh_ok" if key == "vehicle" else "pay_ok"
    seen: dict = {}
    for rows in case["threads"]:
        for r in sorted(rows, key=lambda r: -r["lead"]):
            if r[key]["firm"] == claims.NONE or r[ok] is None:
                continue
            what = tuple(sorted(r["vehicle"]["names"])) if key == "vehicle" else (tuple(r["payload"]["series"]) or r["payload"]["name"])
            if what not in seen or seen[what][0]["lead"] < r["lead"]:
                seen[what] = (r, r[ok])
    return list(seen.values())


def claim_at(case: dict, key: str, days: float, forum: str | None = None, exact: bool = False) -> dict | None:
    """The launch's one claim on `key` (vehicle, payload) as it stood `days` before lift-off: the standing title of each
    forum, the one that names something; where both do, the later. `agree` False when the two differ in being right."""
    st = [r for rows in case["threads"] for r in [claims.standing(rows, days)] if r and (forum is None or r["forum"] == forum) and (r["exact"] or not exact)]
    ok = "veh_ok" if key == "vehicle" else "pay_ok"
    said = [r for r in st if r[key]["firm"] != claims.NONE]
    if not said:
        return {"none": True} if st else None
    said.sort(key=lambda r: -r["lead"])
    r = said[-1]
    return {"none": False, "row": r, "ok": r[ok], "firm": r[key]["firm"], "both": len(said) > 1,
            "agree": len({x[ok] for x in said}) == 1}


def boot(pairs: list[tuple[str, int]], draws: int = 2000):
    """95% range of the mean of the values, drawing whole clusters."""
    by = defaultdict(list)
    for k, v in pairs:
        by[k].append(v)
    ks, rnd, out = sorted(by), random.Random(1), []
    for _ in range(draws):
        pick = [v for k in rnd.choices(ks, k=len(ks)) for v in by[k]]
        out.append(sum(pick) / len(pick))
    out.sort()
    return out[int(0.025 * draws)], out[int(0.975 * draws)]


def cluster(rec: dict) -> str:
    return f"{rec.get('site')}|{rec['time'][:4]}"


def line(label: str, cs: list[dict], key: str, days: float = 0, forum: str | None = None, want=None, exact=False) -> tuple:
    """launches with a title | named nothing | claims scored | right | base rate right | gain and its range"""
    got = [(c, claim_at(c, key, days, forum, exact)) for c in cs]
    got = [(c, x) for c, x in got if x]
    quiet = sum(x["none"] for _, x in got)
    s = [(c, x) for c, x in got if not x["none"] and x["ok"] is not None and (want is None or want(c, x))]
    b = "base_veh_ok" if key == "vehicle" else "base_pay_ok"
    k, kb = sum(x["ok"] for _, x in s), sum(c[b] for c, _ in s)
    if len(s) >= 10:
        lo, hi = boot([(cluster(c["launch"]), x["ok"] - c[b]) for c, x in s])
        gain = f"{100 * (k - kb) / len(s):+.0f} ({100 * lo:+.0f} to {100 * hi:+.0f})"
    else:
        gain = "too few" if s else ""
    return (label, len(got), pct(quiet, len(got)), len(s), pct(k, len(s)), pct(kb, len(s)), gain)


def when(d: float) -> str:
    return "at lift-off" if not d else f"{round(24 * d)} h" if d < 1 else f"{d} d"


HEAD = ["launches", "with a title on file", "title names none", "claims scored", "claim right", "base rate right", "gain, points (95% range)"]


def load(a, as_tied: bool = False) -> tuple[list[dict], list[dict], dict]:
    doc = json.loads(a.launches.read_text(encoding="utf-8"))
    recs = doc["records"]
    read = lambda p: json.loads(p.read_text(encoding="utf-8"))   # noqa: E731
    threads = claims.threads(read(a.nsf), read(a.nk), recs)
    past = [r for r in payloads._past(recs, None) if r.get("pad")]
    return cases(threads, past, as_tied), past, doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    ap.add_argument("--nsf", type=Path, default=ROOT / "history" / "nsf_wayback.json")
    ap.add_argument("--nk", type=Path, default=ROOT / "history" / "forums_nk.json")
    ap.add_argument("--rows", type=Path, help="write every scored title here, for the hand check")
    a = ap.parse_args(argv)
    cs, past, doc = load(a)
    if a.rows:
        a.rows.write_text(json.dumps([{**r, "time": c["launch"]["time"], "flew": c["launch"].get("vehicle"), "site": c["launch"].get("site"),
                                       "carried": claims.truth_words(c["launch"]), "programmes": c["launch"].get("programmes")}
                                      for c in cs for rows in c["threads"] for r in rows], ensure_ascii=False, indent=1), encoding="utf-8")
    first = min(c["launch"]["time"] for c in cs if c["threads"])
    span = [r for r in past if r["time"] >= "2023"]
    print(f"launches.json generated {doc.get('generated_at')}. {len(cs)} orbital launches have a thread tied to them, "
          f"{sum(bool(c['threads']) for c in cs)} a title shown to have stood before lift-off (the first {first[:10]}).\n")
    print("### How much is on file\n")
    cty = lambda c: c["launch"].get("actor") or "?"    # noqa: E731
    have = [c for c in cs if c["threads"]]
    body = []
    for y in ("2023", "2024", "2025", "2026", "all"):
        f = [r for r in span if y == "all" or r["time"][:4] == y]
        h = [c for c in have if c["launch"]["time"] >= "2023" and (y == "all" or c["launch"]["time"][:4] == y)]
        nv = sum(1 for c in h if not claim_at(c, "vehicle", 0)["none"])
        np_ = sum(1 for c in h if not claim_at(c, "payload", 0)["none"])
        body.append((y, len(f), pct(len(h), len(f)), pct(nv, len(f)), pct(np_, len(f)), pct(len(f) - len(h), len(f))))
    table(["year", "flown", "title on file", "vehicle named", "payload named", "no claim on file"], body)
    groups = [("all", lambda c: True), ("all but Starlink", lambda c: "Starlink" not in (c["launch"].get("programmes") or [])),
              ("China", lambda c: cty(c) == "CN"), ("Russia", lambda c: cty(c) == "RU"), ("United States", lambda c: cty(c) == "US"),
              ("United States but Starlink", lambda c: cty(c) == "US" and "Starlink" not in (c["launch"].get("programmes") or [])),
              ("other countries", lambda c: cty(c) not in ("CN", "RU", "US"))]
    for key, title in (("payload", "Payload"), ("vehicle", "Vehicle")):
        print(f"### {title}\n")
        body = [line(t, [c for c in have if g(c)], key) for t, g in groups]
        body += [line(f"{claims.FORUMS[f]}", have, key, forum=f) for f in (claims.NSF, claims.NK)]
        body += [line(f"China, {t}", [c for c in have if cty(c) == "CN"], key, want=w) for t, w in (
            ("stated", lambda c, x: x["firm"] == claims.STATED), ("guessed", lambda c, x: x["firm"] == claims.GUESSED))]
        if key == "payload":
            ser = lambda c, x: bool(x["row"]["payload"]["series"])    # noqa: E731
            body += [line("China, a series named", [c for c in have if cty(c) == "CN"], key, want=ser),
                     line("China, military or PLA owner", [c for c in have if cty(c) == "CN" and (c["launch"].get("mtype") == "Military / intelligence")], key)]
        table(HEAD, body)
        print(f"#### {title}, by days before lift-off\n")
        for t, g in (("China", lambda c: cty(c) == "CN"), ("all but Starlink", groups[1][1])):
            table([t + ": " + h if i == 0 else h for i, h in enumerate(["days before", *HEAD[1:]])],
                  [line(when(d), [c for c in have if g(c)], key, d) for d in LEADS])
        table(["China, titles with a sure time only: days before", *HEAD[1:]],
              [line(when(d), [c for c in have if cty(c) == "CN"], key, d, exact=True) for d in LEADS])
        body = []
        for t, g in groups:
            ds = [(c, r, ok) for c in have if g(c) for r, ok in distinct(c, key)]
            for f in (claims.STATED, claims.GUESSED):
                xs = [(r, ok) for _, r, ok in ds if r[key]["firm"] == f]
                early = [ok for r, ok in xs if r["lead"] >= 1]
                body.append((t, f, pct(sum(ok for _, ok in xs), len(xs)), pct(sum(early), len(early)), pct(sum(ok for r, ok in xs if r["lead"] < 1), len(xs) - len(early))))
        print(f"#### {title}: every different claim made before lift-off\n")
        table(["launches", "firmness", "right", "made a day or more ahead", "made in the last day"], body)
        miss = [(c, x) for c in have for x in [claim_at(c, key, 0)] if x and not x["none"] and x["ok"] is False]
        print(f"#### {title} claims that stood at lift-off and were wrong: {len(miss)}\n")
        table(["lift-off", "site", "said", "firmness", "flew"],
              [(c["launch"]["time"][:10], c["launch"].get("site"), " or ".join(x["row"]["vehicle"]["names"]) if key == "vehicle" else x["row"]["payload"]["name"],
                x["firm"], c["launch"].get("vehicle") if key == "vehicle" else (c["launch"].get("label") or "").split(" · ")[-1]) for c, x in miss])
    cn = [c for c in have if cty(c) == "CN"]
    print("### China: what the payload claim rested on\n")
    for d in (0, 1):
        body = []
        for t, g in [*((h, lambda c, h=h: rests(c) == h) for h in RESTED),
                     ("reported or worked out", lambda c: rests(c) in ("reported", "worked out")),
                     ("named after a title that said unknown", lambda c: rests(c) and named_late(c))]:
            xs = [c for c in cn if g(c)]
            row = line(t, xs, "payload", d)
            got = [x["ok"] for c in xs for x in [claim_at(c, "payload", d)] if x and not x["none"] and x["ok"] is not None]
            lo, hi = repeats.payloads.clopper_pearson(sum(got), len(got)) if got else (0, 1)
            body.append((t, *row[3:5], f"{100 * lo:.0f} to {100 * hi:.0f}%", *row[5:]))
        table([f"{when(d)}: the claim was", "claims scored", "claim right", "95% range", "base rate right", "gain, points (95% range)"], body)
    print("### The wrongly tied threads put back\n")
    back = [c for c in load(a, as_tied=True)[0] if c["threads"]]
    table(["launches", "left out: payload right", "vehicle right", "put back: payload right", "vehicle right"],
          [(t, *(line(t, [c for c in h if g(c)], k)[4] for h in (have, back) for k in ("payload", "vehicle"))) for t, g in groups])
    two = [(claim_at(c, "payload", 0, claims.NSF), claim_at(c, "payload", 0, claims.NK), c) for c in have]
    two = [(x, y, c) for x, y, c in two if x and y]
    print(f"Launches with a title in both forums: {len(two)}; both name a payload in {sum(not x['none'] and not y['none'] for x, y, _ in two)}, "
          f"one alone in {sum(x['none'] != y['none'] for x, y, _ in two)}, neither in {sum(x['none'] and y['none'] for x, y, _ in two)}.\n")
    opened = [(c["launch"]["time"][:10], r["forum"], r["thread"], r["title"], claims.truth_words(c["launch"])[:90])
              for c in have for rows in c["threads"] for r in rows if r["open"]]
    if opened:
        print("Payload claims neither rule settles, to judge by hand:\n")
        table(["lift-off", "forum", "thread", "title", "flew"], opened)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
