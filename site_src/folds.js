/* Launch's folded sections (Live tab and others): a menu, key or list that would make the page long sits in a
   <details data-fold id="..."> that starts closed, so the map and the next launch stay near the top.

   - Each fold starts as its markup says (closed, unless it has `open`; data-fold-open="wide" opens it from 641 px up),
     then as the reader last left it in this browser (localStorage "launch.folds", by id). Only the reader's own
     click on a summary is kept; a fold the page opens (a link, a filter that is set) is not.
   - data-fold-count="selector" counts what the fold holds (rows not hidden) into its summary's [data-fold-n], as
     "(125)", or "(none)"; the count follows each redraw, so a folded section still says what is in it.
     data-fold-unit="open" words it "(2 open)", "(none open)". data-fold-wait="selector" leaves the count blank while that element is hidden (not read yet).
   - A link to anything inside a closed fold (#area-table, a heading, a row) opens that fold and every fold around it
     and brings the target into view, on load, on a hash change and on a click on the same link again.
     LaunchFolds.reveal(el) does the same for a click elsewhere that points into a fold.
   - Printing opens every fold, and closes again afterwards the ones that were closed.
   Without script every fold stays closed and opens with a click; nothing is removed from the page. */
(function () {
  "use strict";
  var KEY = "launch.folds";
  var WIDE = "(min-width: 641px)";
  var kept = {};
  try { kept = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { kept = {}; }
  function keep(d) {
    kept[d.id] = d.open ? 1 : 0;
    try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (e) { /* not kept; the fold still works */ }
  }

  var all = [];
  function folds() { return Array.prototype.slice.call(document.querySelectorAll("details[data-fold]")); }

  function count(d) {
    var sel = d.getAttribute("data-fold-count"), out = d.querySelector("summary [data-fold-n]");
    if (!sel || !out) return;
    // data-fold-wait="selector": no count until that element is shown (a box the page fills only once it is opened).
    var wait = d.getAttribute("data-fold-wait"), w = wait && d.querySelector(wait);
    if (wait && (!w || w.hidden)) { out.textContent = ""; return; }
    var n = 0, els = d.querySelectorAll(sel);
    // A row the page hides inside the fold (a filter) is not counted; a hidden tab around the fold changes nothing.
    for (var i = 0; i < els.length; i++) { var h = els[i].closest("[hidden]"); if (!h || !d.contains(h)) n++; }
    var unit = d.getAttribute("data-fold-unit");
    var t = "(" + (n ? n.toLocaleString("en-US") : "none") + (unit ? " " + unit : "") + ")";
    if (out.textContent !== t) out.textContent = t;
  }

  // Open every fold around an element (and the element itself when it is one). True when one was closed.
  function reveal(t) {
    var was = false;
    for (var d = t && t.closest ? t.closest("details") : null; d; d = d.parentElement && d.parentElement.closest("details")) {
      if (!d.open) { d.open = true; was = true; }
    }
    return was;
  }

  // The element a link names, when it is inside a fold (or is one). Tab and view addresses ("#live?...") are not.
  function target(hash) {
    if (!hash || hash.length < 2 || hash.indexOf("?") >= 0) return null;
    var t;
    try { t = document.getElementById(decodeURIComponent(hash.slice(1))); } catch (e) { return null; }
    return t && t.closest && t.closest("details[data-fold]") ? t : null;
  }

  // The page draws its tables after its data loads, which moves what is above the target: land on it again as
  // that happens, for a few seconds, until the reader scrolls or presses a key.
  var pending = null;
  function land(t) {
    reveal(t);
    var go = function () { if (pending === t && t.getClientRects().length) t.scrollIntoView({ block: "start" }); };
    pending = t;
    go();
    setTimeout(go, 60);
    setTimeout(function () { if (pending === t) pending = null; }, 6000);
  }
  ["wheel", "touchstart", "keydown"].forEach(function (ev) {
    window.addEventListener(ev, function () { pending = null; }, { passive: true });
  });
  function settle() { if (pending) { var t = pending; if (t.getClientRects().length) t.scrollIntoView({ block: "start" }); } }

  function setup(d) {
    if (d._fold) return;
    d._fold = true;
    all.push(d);
    var stored = d.id && Object.prototype.hasOwnProperty.call(kept, d.id) ? !!kept[d.id] : null;
    if (stored !== null) d.open = stored;
    else if (d.getAttribute("data-fold-open") === "wide" && window.matchMedia && matchMedia(WIDE).matches) d.open = true;
    count(d);
    var queued = false;
    new MutationObserver(function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () { queued = false; count(d); settle(); });
    }).observe(d, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });
  }

  function start() {
    folds().forEach(setup);
    // The reader's own click on a summary (a key press on it is a click too) is the only change kept.
    document.addEventListener("click", function (e) {
      var s = e.target && e.target.closest && e.target.closest("summary");
      var d = s && s.parentElement;
      if (d && d.matches("details[data-fold]") && d.id && s === d.querySelector("summary")) {
        setTimeout(function () { keep(d); }, 0);
        return;
      }
      // A link to something in a fold, clicked again: the address does not change, so no hashchange comes.
      var a = e.target && e.target.closest && e.target.closest('a[href^="#"]');
      if (a && a.getAttribute("href") === location.hash) { var t = target(location.hash); if (t) land(t); }
    });
    window.addEventListener("hashchange", function () { var t = target(location.hash); if (t) land(t); });
    var t = target(location.hash);
    if (t) land(t);
    var printed = [];
    window.addEventListener("beforeprint", function () {
      printed = all.filter(function (d) { return !d.open; });
      printed.forEach(function (d) { d.open = true; });
    });
    window.addEventListener("afterprint", function () { printed.forEach(function (d) { d.open = false; }); printed = []; });
  }

  window.LaunchFolds = { reveal: reveal, count: function () { all.forEach(count); } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
