// Toronto slang flashcards: built from data/terms.json, progress kept in localStorage.
(function () {
  "use strict";
  var KEY = "tmd-flashcards-known";
  var all = [];
  var deck = [];
  var i = 0;
  var known = {};
  try { known = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { known = {}; }

  var $ = function (id) { return document.getElementById(id); };
  function save() { try { localStorage.setItem(KEY, JSON.stringify(known)); } catch (e) {} }
  function shuffle(a) {
    for (var j = a.length - 1; j > 0; j--) {
      var k = Math.floor(Math.random() * (j + 1));
      var t = a[j]; a[j] = a[k]; a[k] = t;
    }
    return a;
  }
  function strip(s) { return String(s || "").replace(/^"|"$/g, ""); }

  function buildDeck() {
    var cat = $("fc-cat").value;
    var mode = $("fc-mode").value;
    deck = all.filter(function (t) {
      if (cat !== "all" && t.categories.indexOf(cat) === -1) return false;
      if (mode === "learning" && known[t.slug]) return false;
      return true;
    });
    shuffle(deck);
    i = 0;
    render();
  }

  function updateProgress() {
    var pool = all.filter(function (t) { return $("fc-cat").value === "all" || t.categories.indexOf($("fc-cat").value) !== -1; });
    var k = pool.filter(function (t) { return known[t.slug]; }).length;
    $("fc-progress").textContent = k + " of " + pool.length + " known" + (deck.length ? " · card " + Math.min(i + 1, deck.length) + "/" + deck.length : "");
    $("fc-bar-fill").style.width = (pool.length ? (k / pool.length) * 100 : 0) + "%";
  }

  function render() {
    var card = $("fc-card");
    card.classList.remove("flipped");
    updateProgress();
    if (!deck.length || i >= deck.length) {
      $("fc-stage").hidden = true;
      $("fc-actions").hidden = true;
      $("fc-done").hidden = false;
      $("fc-done-text").textContent = deck.length
        ? "You went through all " + deck.length + " cards in this set."
        : "Nothing left in this set — you know every word here. Switch to \"All cards\" or pick another category.";
      return;
    }
    $("fc-stage").hidden = false;
    $("fc-actions").hidden = false;
    $("fc-done").hidden = true;
    var t = deck[i];
    $("fc-front-term").textContent = t.term;
    $("fc-back-cat").textContent = (t.categories || []).join(" · ");
    $("fc-back-term").textContent = t.term;
    $("fc-back-def").textContent = t.definition;
    $("fc-back-ex").textContent = strip(t.example) ? "“" + strip(t.example) + "”" : "";
    $("fc-back-origin").textContent = t.origin ? "Origin: " + t.origin : "";
    $("fc-back-link").href = "words/" + t.slug + ".html";
  }

  function flip() { $("fc-card").classList.toggle("flipped"); }
  function next(mark) {
    if (!deck.length) return;
    var t = deck[i];
    if (mark === "know") known[t.slug] = 1;
    if (mark === "learn") delete known[t.slug];
    save();
    i++;
    render();
  }
  function prev() { if (i > 0) { i--; render(); } }

  function init() {
    $("fc-card").addEventListener("click", flip);
    $("fc-flip").addEventListener("click", flip);
    $("fc-know").addEventListener("click", function () { next("know"); });
    $("fc-learn").addEventListener("click", function () { next("learn"); });
    $("fc-prev").addEventListener("click", prev);
    $("fc-shuffle").addEventListener("click", buildDeck);
    $("fc-restart").addEventListener("click", buildDeck);
    $("fc-reset").addEventListener("click", function () {
      if (window.confirm("Reset your flashcard progress on this device?")) { known = {}; save(); buildDeck(); }
    });
    $("fc-cat").addEventListener("change", buildDeck);
    $("fc-mode").addEventListener("change", buildDeck);
    document.addEventListener("keydown", function (e) {
      if (/input|select|textarea/i.test((e.target || {}).tagName || "")) return;
      if (e.key === " " || e.key === "Enter") { e.preventDefault(); flip(); }
      else if (e.key === "ArrowRight") next("know");
      else if (e.key === "ArrowLeft") prev();
      else if (e.key === "ArrowDown") next("learn");
    });

    fetch("data/terms.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        all = data;
        var cats = {};
        data.forEach(function (t) { (t.categories || []).forEach(function (c) { cats[c] = (cats[c] || 0) + 1; }); });
        Object.keys(cats).sort().forEach(function (c) {
          var o = document.createElement("option");
          o.value = c;
          o.textContent = c + " (" + cats[c] + ")";
          $("fc-cat").appendChild(o);
        });
        $("fc-cat").querySelector('option[value="all"]').textContent = "All categories (" + data.length + ")";
        buildDeck();
      })
      .catch(function () { $("fc-front-term").textContent = "Couldn't load the cards. Refresh to try again."; });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
