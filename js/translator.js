// Toronto Slang Translator.
// Decode: finds every dictionary word in pasted text (from data/terms.json)
// and explains it. Translate: a playful English -> Toronto phrase swapper.
(function () {
  "use strict";

  var terms = [];
  var matchers = [];

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function reEsc(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  // Extra spellings people actually type, mapped to dictionary slugs.
  var VARIANTS = {
    "ahli": "ahlie", "ah lie": "ahlie", "wah gwan": "wagwan", "wa gwan": "wagwan", "wagwaan": "wagwan",
    "mandem": "man-dem", "man dem": "man-dem", "gyaldem": "gyaldem", "wallah": "wallahi", "walahi": "wallahi",
    "holy": null, "hooly": "hooooly", "hoooly": "hooooly", "yeet": null, "yert": "yeerrrttttt", "yerrr": "yeerrrttttt",
    "the 6": "the-six", "the 6ix": "the-six", "6ix": "the-six", "tdot": "t-dot", "t.o.": null,
    "marved": "maaarved", "maarved": "maaarved", "nuff respect": "nuff-respect", "bless up": "bless-up",
    "big up": "big-up", "say less": "say-less", "good looks": "good-looks", "link up": "link-up", "pull up": "pull-up", "pulled up": "pull-up", "pulling up": "pull-up", "linked up": "link-up", "linking": "link-up",
    "no cap": "no-cap", "for tru": "for-tru", "fi tru": "for-tru", "llow": "llow-it", "allow it": "llow-it",
    "waste yute": "waste-yute", "waste yout": "waste-yute", "opp": "opps", "styl": "styll", "stylll": "styll",
    "skeen": null, "miskin": "miskeen", "youts": "youts", "yutes": "youts", "yute": "youts", "timmy's": "timmies",
    "tims": "timmies", "double double": "double-double", "two four": "two-four", "toonies": "toonie", "loonies": "loonie",
    "ends": "endz", "scarb": "scarbs", "scarborough": null, "patties": "patty", "rotis": "roti", "on job": "on-job",
    "ya done know": "ya-dun-know", "yuh dun know": "ya-dun-know", "you dun know": "ya-dun-know"
  };

  // Words that are also ordinary English: only flagged in obviously slangy spots
  // is too clever — instead we flag them but mark them "could be plain English".
  var COMMON = { "mad": 1, "long": 1, "safe": 1, "dry": 1, "extra": 1, "weak": 1, "peak": 1, "cold": 1, "facts": 1,
    "clean": 1, "fit": 1, "bag": 1, "seen": 1, "reach": 1, "pressed": 1, "cooked": 1, "jokes": 1, "hustle": 1,
    "blessed": 1, "flex": 1, "greasy": 1, "bare": 1, "fam": 1, "curved": 1, "violated": 1, "fumbled": 1, "gassed": 1,
    "racks": 1, "bands": 1, "drip": 1, "ting": 1, "patty": 1, "roti": 1, "presto": 1, "toque": 1, "up-north": 1 };

  function buildMatchers() {
    var bySlug = {};
    var phrases = {};
    terms.forEach(function (t) {
      bySlug[t.slug] = t;
      t.term.split("/").forEach(function (name) {
        var n = name.trim().toLowerCase();
        if (n) phrases[n] = t.slug;
      });
      phrases[t.slug.replace(/-/g, " ")] = t.slug;
    });
    Object.keys(VARIANTS).forEach(function (v) {
      if (VARIANTS[v] && bySlug[VARIANTS[v]]) phrases[v] = VARIANTS[v];
      else delete phrases[v];
    });
    matchers = Object.keys(phrases)
      .filter(function (p) { return p.length > 1; })
      .sort(function (a, b) { return b.length - a.length; })
      .map(function (p) { return { phrase: p, slug: phrases[p] }; });
    var alt = matchers.map(function (m) { return reEsc(m.phrase); }).join("|");
    buildMatchers.re = new RegExp("(^|[^a-z0-9'])(" + alt + ")(?=$|[^a-z0-9'])", "gi");
    buildMatchers.bySlug = bySlug;
    buildMatchers.lookup = phrases;
  }

  function decode(text) {
    var re = buildMatchers.re;
    var bySlug = buildMatchers.bySlug;
    var found = [];
    var out = "";
    var last = 0;
    re.lastIndex = 0;
    var m;
    while ((m = re.exec(text))) {
      var start = m.index + m[1].length;
      var word = m[2];
      var slug = buildMatchers.lookup[word.toLowerCase()];
      var t = bySlug[slug];
      if (!t) continue;
      out += esc(text.slice(last, start));
      out += '<a class="tr-hit' + (COMMON[slug] ? " tr-maybe" : "") + '" href="words/' + esc(slug) + '.html" title="' + esc(t.definition) + '">' + esc(word) + "</a>";
      last = start + word.length;
      if (found.indexOf(slug) === -1) found.push(slug);
    }
    out += esc(text.slice(last));
    return { html: out.replace(/\n/g, "<br>"), found: found };
  }

  // English -> Toronto. Ordered: longer phrases first.
  var EN = [
    [/\bwhat'?s up\b|\bwhat is up\b|\bhow are you(?: doing)?\b/gi, "wagwan"],
    [/\bhello\b|\bhi there\b|\bhey\b/gi, "yo"],
    [/\bmy friends\b|\bthe guys\b|\bthe boys\b/gi, "the man dem"],
    [/\bmy friend\b|\bmy buddy\b|\bbuddy\b|\bdude\b/gi, "fam"],
    [/\bbrother\b|\bbro\b/gi, "bredren"],
    [/\bi swear(?: to god)?\b/gi, "wallahi"],
    [/\bseriously\b|\bfor real\b|\bhonestly\b/gi, "styll"],
    [/\bno lie\b|\bnot lying\b/gi, "no cap"],
    [/\bright\?/gi, "ahlie?"],
    [/\bthat'?s true\b|\bi agree\b|\btrue\b/gi, "ahlie"],
    [/\ba lot of\b|\blots of\b|\bmany\b/gi, "bare"],
    [/\bvery\b|\breally\b|\bso\b(?= [a-z]+\b)/gi, "mad"],
    [/\bthat'?s unfortunate\b|\bthat sucks\b|\bbad luck\b/gi, "that's peak"],
    [/\btoo far\b|\bso far\b|\bannoying\b|\ba hassle\b/gi, "long"],
    [/\bboring\b/gi, "dry"],
    [/\bdramatic\b|\bover the top\b/gi, "extra"],
    [/\bannoyed\b|\birritated\b/gi, "cheesed"],
    [/\bbe quiet\b|\bshut up\b/gi, "nize it"],
    [/\bforget it\b|\blet it go\b|\bdrop it\b/gi, "llow it"],
    [/\bokay\b|\bok\b|\bsounds good\b|\bgot it\b/gi, "say less"],
    [/\bthank you\b|\bthanks\b/gi, "good looks"],
    [/\bgoodbye\b|\bbye\b|\bsee you later\b/gi, "bless up"],
    [/\bshout[- ]out to\b|\bcongratulations\b|\bcongrats\b/gi, "big up"],
    [/\bmeet up\b|\bhang out\b/gi, "link up"],
    [/\bcome over\b|\bcome here\b|\bshow up\b/gi, "pull up"],
    [/\bmoney\b|\bcash\b/gi, "gwap"],
    [/\bthousand dollars\b/gi, "racks"],
    [/\bgood[- ]looking\b|\battractive\b|\bpretty\b|\bhot\b/gi, "peng"],
    [/\bstylish\b|\bnice outfit\b/gi, "drip"],
    [/\bshow off\b|\bshowing off\b/gi, "flex"],
    [/\bsneaky\b|\bshady\b|\bunfair\b/gi, "greasy"],
    [/\buseless person\b|\bloser\b/gi, "wasteman"],
    [/\benemies\b|\brivals\b/gi, "opps"],
    [/\bneighbourhood\b|\bneighborhood\b|\bhood\b/gi, "endz"],
    [/\bwow\b|\boh my god\b|\bomg\b/gi, "hooooly"],
    [/\bawesome\b|\bamazing\b|\bincredible\b/gi, "cold"],
    [/\bfunny\b|\bhilarious\b/gi, "jokes"],
    [/\bexhausted\b|\bso tired\b/gi, "maaarved"],
    [/\bi'?m good\b|\bi'?m fine\b|\bdoing well\b/gi, "I'm blessed"],
    [/\bthing\b/gi, "ting"],
    [/\bi am\b|\bi'm\b/gi, "mans is"],
    [/\btoronto\b/gi, "the 6ix"]
  ];

  var EN_RE = new RegExp(EN.map(function (p) { return "(" + p[0].source + ")"; }).join("|"), "gi");

  function translate(text) {
    // One pass, so a swapped-in word is never swapped again.
    var out = "";
    var last = 0;
    var m;
    EN_RE.lastIndex = 0;
    while ((m = EN_RE.exec(text))) {
      if (!m[0]) { EN_RE.lastIndex++; continue; }
      var k = 1;
      while (k < m.length && m[k] === undefined) k++;
      var rep = EN[k - 1][1];
      var hit = m[0];
      var before = text.slice(0, m.index).replace(/\s+$/, "");
      if (!before || /[.!?]$/.test(before)) rep = rep[0].toUpperCase() + rep.slice(1);
      out += esc(text.slice(last, m.index)) + '<mark class="tr-swap">' + esc(rep) + "</mark>";
      last = m.index + hit.length;
    }
    out += esc(text.slice(last));
    return out.split(String.fromCharCode(10)).join("<br>");
  }

  function renderDecode() {
    var input = document.getElementById("tr-decode-in").value;
    var res = decode(input);
    var outEl = document.getElementById("tr-decode-out");
    var listEl = document.getElementById("tr-decode-list");
    if (!input.trim()) {
      outEl.innerHTML = '<span class="tr-empty">Your text will show here with every slang word highlighted.</span>';
      listEl.innerHTML = "";
      return;
    }
    outEl.innerHTML = res.html;
    if (!res.found.length) {
      listEl.innerHTML = '<p class="tr-empty">No dictionary words found. Try "wagwan fam, mans is mad tired styll".</p>';
      return;
    }
    listEl.innerHTML =
      "<h3>" + res.found.length + " slang word" + (res.found.length === 1 ? "" : "s") + " found</h3>" +
      res.found.map(function (slug) {
        var t = buildMatchers.bySlug[slug];
        return '<div class="tr-def"><a href="words/' + esc(slug) + '.html"><strong>' + esc(t.term) + "</strong></a>" +
          (COMMON[slug] ? ' <span class="tr-note">(also plain English — check the context)</span>' : "") +
          "<p>" + esc(t.definition) + "</p><p class=\"tr-ex\">" + esc(t.example || "") + "</p></div>";
      }).join("");
  }

  function renderTranslate() {
    var input = document.getElementById("tr-en-in").value;
    var outEl = document.getElementById("tr-en-out");
    outEl.innerHTML = input.trim() ? translate(input) : '<span class="tr-empty">Your Toronto version will show here.</span>';
  }

  function setMode(mode) {
    document.querySelectorAll("[data-tr-tab]").forEach(function (b) {
      var on = b.getAttribute("data-tr-tab") === mode;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.getElementById("tr-panel-decode").hidden = mode !== "decode";
    document.getElementById("tr-panel-en").hidden = mode !== "en";
  }

  function init() {
    document.querySelectorAll("[data-tr-tab]").forEach(function (b) {
      b.addEventListener("click", function () { setMode(b.getAttribute("data-tr-tab")); });
    });
    document.querySelectorAll("[data-tr-example]").forEach(function (b) {
      b.addEventListener("click", function () {
        var target = document.getElementById(b.getAttribute("data-tr-target"));
        target.value = b.getAttribute("data-tr-example");
        target.dispatchEvent(new Event("input"));
      });
    });
    document.getElementById("tr-en-in").addEventListener("input", renderTranslate);
    var decIn = document.getElementById("tr-decode-in");
    decIn.addEventListener("input", renderDecode);
    renderTranslate();

    fetch("data/terms.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        terms = data;
        buildMatchers();
        decIn.disabled = false;
        decIn.placeholder = "Paste a text, a lyric or a group chat message…";
        var q = new URLSearchParams(location.search).get("q");
        if (q) { decIn.value = q; setMode("decode"); }
        renderDecode();
      })
      .catch(function () {
        document.getElementById("tr-decode-out").textContent = "Couldn't load the dictionary. Refresh to try again.";
      });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
