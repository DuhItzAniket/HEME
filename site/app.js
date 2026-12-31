/* Project HEME static site client-side filtering (vanilla JS, zero dependencies) */
(function () {
  "use strict";

  // 1. Package catalog filtering (packages.html)
  var pkgGrid = document.getElementById("pkg-grid");
  if (pkgGrid) {
    var searchInput = document.getElementById("pkg-search");
    var countEl = document.getElementById("pkg-visible-count");
    var cards = Array.prototype.slice.call(pkgGrid.querySelectorAll(".pkg-card"));
    var domainBtns = Array.prototype.slice.call(document.querySelectorAll(".filter-btn"));
    var capBtns = Array.prototype.slice.call(document.querySelectorAll(".cap-btn"));
    var activeDomain = "ALL";
    var activeCap = "ALL";

    function updatePackages() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var visible = 0;
      cards.forEach(function (card) {
        var domOk = activeDomain === "ALL" || card.getAttribute("data-domain") === activeDomain;
        var capOk = activeCap === "ALL" || card.getAttribute("data-cap") === activeCap;
        var qOk = !q || (card.getAttribute("data-search") || "").indexOf(q) !== -1;
        var show = domOk && capOk && qOk;
        card.classList.toggle("hidden", !show);
        if (show) visible += 1;
      });
      if (countEl) countEl.textContent = String(visible);
    }

    domainBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeDomain = btn.getAttribute("data-domain") || "ALL";
        domainBtns.forEach(function (b) { b.classList.toggle("active", b === btn); });
        updatePackages();
      });
    });

    capBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeCap = btn.getAttribute("data-cap") || "ALL";
        capBtns.forEach(function (b) { b.classList.toggle("active", b === btn); });
        updatePackages();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", updatePackages);
    }
  }

  // 2. Benchmark table filtering (benchmarks.html)
  var benchTable = document.getElementById("bench-table");
  if (benchTable) {
    var bSearch = document.getElementById("bench-search");
    var bCount = document.getElementById("bench-visible-count");
    var rows = Array.prototype.slice.call(benchTable.querySelectorAll(".bench-row"));
    var suiteBtns = Array.prototype.slice.call(document.querySelectorAll(".suite-btn"));
    var activeSuite = "ALL";

    function updateBenchmarks() {
      var q = bSearch ? bSearch.value.trim().toLowerCase() : "";
      var visible = 0;
      rows.forEach(function (row) {
        var sOk = activeSuite === "ALL" || row.getAttribute("data-suite") === activeSuite;
        var qOk = !q || (row.getAttribute("data-search") || "").indexOf(q) !== -1;
        var show = sOk && qOk;
        row.classList.toggle("hidden", !show);
        if (show) visible += 1;
      });
      if (bCount) bCount.textContent = String(visible);
    }

    suiteBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeSuite = btn.getAttribute("data-suite") || "ALL";
        suiteBtns.forEach(function (b) { b.classList.toggle("active", b === btn); });
        updateBenchmarks();
      });
    });

    if (bSearch) {
      bSearch.addEventListener("input", updateBenchmarks);
    }
  }
})();
