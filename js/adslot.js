// Responsive ad slots.
//
// Loaded synchronously in <head>, then called inline while the page is still
// parsing: <script>tmdAd("banner")</script>. It picks the ad size that
// actually fits the visitor's screen and writes that one unit in place, so
// phones get a 320x50 banner instead of a 728x90 leaderboard that overflows,
// and the desktop-only skyscraper rail is never loaded on small screens
// (no hidden ads — only units that can be seen are requested).
//
// Same Adsterra keys and atOptions/invoke.js tags the rest of the site uses;
// js/ads.js still swaps a house ad into any unit the network doesn't fill.

(function () {
  "use strict";

  var UNITS = {
    leaderboard: { key: "b0d876a5bc546839f85bdbd7b4e4425c", w: 728, h: 90 },
    rectangle: { key: "6479608cfcb307756d4ff6a52291ac76", w: 300, h: 250 },
    mobile: { key: "387c24aa9ea0a07da237917e8e9c8aab", w: 320, h: 50 },
    skyscraper: { key: "ff26bbbc6e4e99233060faa94b9996af", w: 160, h: 600 },
  };
  var NATIVE_ID = "f92982c690d607eca2915a4041bc7d2e";
  var nativeUsed = false;

  function width() {
    return window.innerWidth || document.documentElement.clientWidth || 1024;
  }

  function unitHtml(name, extraClass) {
    var u = UNITS[name];
    return (
      '<div class="ad-block' + (extraClass ? " " + extraClass : "") + '">' +
      '<p class="ad-caption">Advertisement</p>' +
      '<div class="ad-row">' +
      '<div class="ad-unit" data-ad="' + name + '" style="width:' + u.w + "px;height:" + u.h + 'px">' +
      "<script>atOptions={'key':'" + u.key + "','format':'iframe','height':" + u.h + ",'width':" + u.w + ",'params':{}};<\/script>" +
      '<script src="https://www.highperformanceformat.com/' + u.key + '/invoke.js"><\/script>' +
      "</div></div></div>"
    );
  }

  function nativeHtml() {
    return (
      '<div class="ad-block ad-native">' +
      '<p class="ad-caption">Advertisement</p>' +
      '<div id="container-' + NATIVE_ID + '"></div>' +
      '<script async="async" data-cfasync="false" src="https://pl30788827.effectivecpmnetwork.com/' + NATIVE_ID + '/invoke.js"><\/script>' +
      "</div>"
    );
  }

  window.tmdAd = function (kind) {
    if (document.readyState !== "loading") return; // only valid mid-parse
    var w = width();
    var html = "";
    if (kind === "banner") {
      html = unitHtml(w >= 780 ? "leaderboard" : "mobile");
    } else if (kind === "rect") {
      html = unitHtml("rectangle");
    } else if (kind === "rail") {
      if (w >= 1280) html = '<aside class="ad-rail" aria-label="Advertisement">' + unitHtml("skyscraper") + "</aside>";
    } else if (kind === "native") {
      if (!nativeUsed) {
        nativeUsed = true;
        html = nativeHtml();
      } else {
        html = unitHtml("rectangle");
      }
    }
    if (html) document.write(html);
  };
})();
