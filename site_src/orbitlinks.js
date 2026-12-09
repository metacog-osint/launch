/* Links from Launch to Orbit (orbit.theintelligence.company), only to addresses Orbit serves. Pure functions, no DOM:
   tests/test_orbit_cross_links.py runs them in Node.
     imaging    Orbit's imaging page (imaging.html, section #imaging-last) lists the last satellite scene and the next
                Landsat pass over 15 launch sites. A pad within IMAGING_NM of one of them links there; Launch's
                Patterns tab answers `#patterns?site=<id>` with that site's pads, so Orbit can link back by its ids.
     reentries  Orbit's predicted reentries (reentries.html#decay): from a live area whose text or hazard names a
                reentry. A cross-reference, not a match: an area for a stage's return is not an object's decay.
   The History record already links a launch's objects ("In orbit": Orbit's object search by GCAT tag). */

export const ORBIT = "https://orbit.theintelligence.company/";
export const IMAGING_URL = ORBIT + "imaging.html#imaging-last";
export const DECAY_URL = ORBIT + "reentries.html#decay";

/* Orbit's imaging places (its data/imaging.json `places`, read 9 Dec 2026): id, name, lat, lon. */
export const IMAGING_PLACES = [
  ["kennedy", "Kennedy Space Center and Cape Canaveral", 28.6083, -80.6041],
  ["vandenberg", "Vandenberg", 34.75, -120.62],
  ["kourou", "Guiana Space Centre, Kourou", 5.2333, -52.7517],
  ["baikonur", "Baikonur Cosmodrome", 46.0, 63.0],
  ["plesetsk", "Plesetsk Cosmodrome", 62.9, 40.5],
  ["vostochny", "Vostochny Cosmodrome", 51.7, 128.0],
  ["jiuquan", "Jiuquan Satellite Launch Center", 41.31, 100.31],
  ["taiyuan", "Taiyuan Satellite Launch Center", 38.85, 111.6],
  ["xichang", "Xichang Satellite Launch Center", 28.2472, 102.0291],
  ["wenchang", "Wenchang Space Launch Site", 19.6142, 110.9511],
  ["sriharikota", "Satish Dhawan Space Centre, Sriharikota", 13.621, 80.303],
  ["mahia", "Rocket Lab Launch Complex 1, Mahia", -39.2609, 177.8655],
  ["semnan", "Semnan launch site", 35.2347, 53.921],
  ["shahroud", "Shahroud launch site", 36.23, 55.33],
  ["sohae", "Sohae Satellite Launching Station", 39.66, 124.706],
].map(([id, name, lat, lon]) => ({ id, name, lat, lon }));

/* Jiuquan's pads lie up to about 50 NM from the point Orbit gives for the centre. */
export const IMAGING_NM = 60;

const R_NM = 3440.065;
const rad = (d) => (d * Math.PI) / 180;
export function nm(lat1, lon1, lat2, lon2) {
  const a = Math.sin(rad(lat2 - lat1) / 2) ** 2 + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(rad(lon2 - lon1) / 2) ** 2;
  return 2 * R_NM * Math.asin(Math.min(1, Math.sqrt(a)));
}

/* The imaging place nearest a pad ([lon, lat], the GeoJSON order Launch stores), or null past IMAGING_NM. */
export function imagingPlace(pad) {
  if (!Array.isArray(pad) || pad.length < 2 || !Number.isFinite(pad[0]) || !Number.isFinite(pad[1])) return null;
  let best = null, bestNm = Infinity;
  IMAGING_PLACES.forEach((p) => {
    const d = nm(pad[1], pad[0], p.lat, p.lon);
    if (d < bestNm) { best = p; bestNm = d; }
  });
  return bestNm <= IMAGING_NM ? best : null;
}

export const placeById = (id) => IMAGING_PLACES.find((p) => p.id === String(id || "").toLowerCase()) || null;

/* Does a live area name a reentry? Its label, hazard or full text ("REENTRY", "RE-ENTRY"). */
const REENTRY = /\bRE-?\s?ENTRY\b/i;
export const isReentry = (a, full) => !!a && [a.label, a.hazard, full && full.text].some((s) => typeof s === "string" && REENTRY.test(s));
