(function () {
  "use strict";

  var MANIFEST_URL = "../manifest/google_sites_manifest.json";

  var state = {
    manifest: null,
    pages: [],
    selectedIndex: null,
    viewportMode: "desktop"
  };

  var els = {
    summaryCount: document.getElementById("summaryCount"),
    summaryNav: document.getElementById("summaryNav"),
    summaryBytes: document.getElementById("summaryBytes"),
    summaryCommit: document.getElementById("summaryCommit"),
    manifestError: document.getElementById("manifestError"),
    manifestErrorText: document.getElementById("manifestErrorText"),
    pageList: document.getElementById("pageList"),
    detailIndexBadge: document.getElementById("detailIndexBadge"),
    detailHierarchyBadge: document.getElementById("detailHierarchyBadge"),
    detailIpBadge: document.getElementById("detailIpBadge"),
    detailIframeBadge: document.getElementById("detailIframeBadge"),
    detailTitle: document.getElementById("detailTitle"),
    detailPublicUrl: document.getElementById("detailPublicUrl"),
    detailCustomPath: document.getElementById("detailCustomPath"),
    detailParent: document.getElementById("detailParent"),
    detailEmbedFile: document.getElementById("detailEmbedFile"),
    detailLiveFallback: document.getElementById("detailLiveFallback"),
    detailBytes: document.getElementById("detailBytes"),
    detailSha256: document.getElementById("detailSha256"),
    copyEmbedBtn: document.getElementById("copyEmbedBtn"),
    copyUrlBtn: document.getElementById("copyUrlBtn"),
    copyStatus: document.getElementById("copyStatus"),
    viewportLabel: document.getElementById("viewportLabel"),
    viewportDesktopBtn: document.getElementById("viewportDesktopBtn"),
    viewportMobileBtn: document.getElementById("viewportMobileBtn"),
    previewShell: document.getElementById("previewShell"),
    previewFrame: document.getElementById("previewFrame")
  };

  function padIndex(num) {
    var n = Number(num);
    if (!Number.isFinite(n)) return "00";
    return n < 10 ? "0" + String(n) : String(n);
  }

  function formatBytes(bytes) {
    var n = Number(bytes);
    if (!Number.isFinite(n) || n < 0) return "0 B";
    if (n < 1024) return n.toLocaleString("en-US") + " B";
    var kb = n / 1024;
    if (kb < 1024) {
      return kb.toFixed(1) + " KB (" + n.toLocaleString("en-US") + " B)";
    }
    var mb = kb / 1024;
    return mb.toFixed(2) + " MB (" + n.toLocaleString("en-US") + " B)";
  }

  function formatCompactBytes(bytes) {
    var n = Number(bytes);
    if (!Number.isFinite(n) || n < 0) return "0 B";
    if (n < 1024) return String(n) + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
    return (n / (1024 * 1024)).toFixed(2) + " MB";
  }

  function resolveEmbedSrc(embedFile) {
    var rel = String(embedFile || "").replace(/^\/+/, "");
    return "../" + rel;
  }

  function setStatus(message, kind) {
    if (!els.copyStatus) return;
    els.copyStatus.textContent = message;
    els.copyStatus.classList.remove("is-success", "is-error");
    if (kind === "success") {
      els.copyStatus.classList.add("is-success");
    } else if (kind === "error") {
      els.copyStatus.classList.add("is-error");
    }
  }

  function showManifestError(message) {
    if (els.manifestErrorText) {
      els.manifestErrorText.textContent = message;
    }
    if (els.manifestError) {
      els.manifestError.classList.remove("is-hidden");
    }
    if (els.copyEmbedBtn) els.copyEmbedBtn.disabled = true;
    if (els.copyUrlBtn) els.copyUrlBtn.disabled = true;
    setStatus("Manifest unavailable. Generate manifest/google_sites_manifest.json first.", "error");
  }

  function hideManifestError() {
    if (els.manifestError) {
      els.manifestError.classList.add("is-hidden");
    }
  }

  function copyWithTextareaFallback(text) {
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement("textarea");
        ta.className = "clipboard-sandbox";
        ta.setAttribute("readonly", "readonly");
        ta.value = text;
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        ta.setSelectionRange(0, ta.value.length);
        var ok = false;
        try {
          ok = document.execCommand("copy");
        } finally {
          document.body.removeChild(ta);
        }
        if (ok) {
          resolve("execCommand");
        } else {
          reject(new Error("Clipboard copy command returned false."));
        }
      } catch (err) {
        reject(err);
      }
    });
  }

  function copyTextToClipboard(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      return navigator.clipboard.writeText(text).then(
        function () {
          return "clipboard-api";
        },
        function () {
          return copyWithTextareaFallback(text);
        }
      );
    }
    return copyWithTextareaFallback(text);
  }

  function getSelectedPage() {
    for (var i = 0; i < state.pages.length; i += 1) {
      if (state.pages[i].index === state.selectedIndex) {
        return state.pages[i];
      }
    }
    return null;
  }

  function updateSummary() {
    var total = state.pages.length;
    var topCount = 0;
    var subCount = 0;
    var totalBytes = 0;

    for (var i = 0; i < total; i += 1) {
      var p = state.pages[i];
      if (p.parent_page) {
        subCount += 1;
      } else {
        topCount += 1;
      }
      if (Number.isFinite(Number(p.bytes))) {
        totalBytes += Number(p.bytes);
      }
    }

    if (els.summaryCount) {
      els.summaryCount.textContent = String(total) + " / 21";
    }
    if (els.summaryNav) {
      els.summaryNav.textContent = String(topCount) + " Top + " + String(subCount) + " Subpages";
    }
    if (els.summaryBytes) {
      els.summaryBytes.textContent = formatCompactBytes(totalBytes);
    }
    if (els.summaryCommit) {
      var commit = state.manifest && state.manifest.source_commit
        ? String(state.manifest.source_commit).slice(0, 12)
        : "unknown";
      els.summaryCommit.textContent = commit;
    }
  }

  function buildBadge(text, className) {
    var span = document.createElement("span");
    span.className = "badge " + className;
    span.textContent = text;
    return span;
  }

  function renderPageList() {
    if (!els.pageList) return;
    while (els.pageList.firstChild) {
      els.pageList.removeChild(els.pageList.firstChild);
    }

    for (var i = 0; i < state.pages.length; i += 1) {
      (function (page) {
        var listItem = document.createElement("div");
        listItem.className = "page-list-row";
        listItem.setAttribute("role", "listitem");

        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "page-item";
        btn.setAttribute("data-page-index", String(page.index));

        if (page.index === state.selectedIndex) {
          btn.classList.add("is-selected");
          btn.setAttribute("aria-current", "page");
        }

        var topRow = document.createElement("div");
        topRow.className = "page-item-top";

        var titleWrap = document.createElement("div");
        titleWrap.className = "page-item-title-wrap";

        var numBadge = document.createElement("span");
        numBadge.className = "page-item-num";
        numBadge.textContent = padIndex(page.index);

        var titleSpan = document.createElement("span");
        titleSpan.className = "page-item-title";
        titleSpan.textContent = page.page_title || page.nav_label || page.slug;

        titleWrap.appendChild(numBadge);
        titleWrap.appendChild(titleSpan);
        topRow.appendChild(titleWrap);

        var roleBadge = buildBadge(
          page.parent_page ? (page.parent_page + " Subpage") : "Top Nav",
          page.parent_page ? "badge-sub" : "badge-top"
        );
        topRow.appendChild(roleBadge);

        var metaRow = document.createElement("div");
        metaRow.className = "page-item-meta";

        var pathSpan = document.createElement("span");
        pathSpan.className = "mono";
        pathSpan.textContent = "/" + String(page.custom_url_path || "");

        var statusSpan = document.createElement("span");
        var ipOk = page.secret_sauce_clean === true;
        var iframeOk = page.iframe_verified === true;
        statusSpan.textContent = (ipOk ? "IP-OK" : "IP-CHECK") + " | " + (iframeOk ? "Iframe-OK" : "Iframe-Pending");

        metaRow.appendChild(pathSpan);
        metaRow.appendChild(statusSpan);

        var statsRow = document.createElement("div");
        statsRow.className = "page-item-stats";

        var bytesSpan = document.createElement("span");
        bytesSpan.textContent = formatCompactBytes(page.bytes);

        var shaSpan = document.createElement("span");
        var shaPrefix = page.sha256 ? String(page.sha256).slice(0, 12) : "no-sha";
        shaSpan.textContent = "sha256:" + shaPrefix;

        statsRow.appendChild(bytesSpan);
        statsRow.appendChild(shaSpan);

        btn.appendChild(topRow);
        btn.appendChild(metaRow);
        btn.appendChild(statsRow);

        btn.addEventListener("click", function () {
          selectPage(page.index, true);
        });

        listItem.appendChild(btn);
        els.pageList.appendChild(listItem);
      })(state.pages[i]);
    }
  }

  function updateInspector(page) {
    if (!page) return;

    if (els.detailIndexBadge) {
      els.detailIndexBadge.textContent = padIndex(page.index);
    }
    if (els.detailHierarchyBadge) {
      els.detailHierarchyBadge.textContent = page.parent_page ? (page.parent_page + " Subpage") : "Top Nav";
      els.detailHierarchyBadge.classList.remove("badge-top", "badge-sub");
      els.detailHierarchyBadge.classList.add(page.parent_page ? "badge-sub" : "badge-top");
    }
    if (els.detailIpBadge) {
      var ipOk = page.secret_sauce_clean === true;
      els.detailIpBadge.textContent = ipOk ? "IP-Locked Clean" : "IP-Lock Pending";
      els.detailIpBadge.classList.remove("badge-pass", "badge-warn");
      els.detailIpBadge.classList.add(ipOk ? "badge-pass" : "badge-warn");
    }
    if (els.detailIframeBadge) {
      var iframeOk = page.iframe_verified === true;
      els.detailIframeBadge.textContent = iframeOk ? "Iframe Verified" : "Iframe Unverified";
      els.detailIframeBadge.classList.remove("badge-pass", "badge-warn");
      els.detailIframeBadge.classList.add(iframeOk ? "badge-pass" : "badge-warn");
    }

    if (els.detailTitle) {
      els.detailTitle.textContent = page.page_title || page.slug || "Untitled";
    }
    if (els.detailPublicUrl) {
      els.detailPublicUrl.textContent = page.public_url || "-";
    }
    if (els.detailCustomPath) {
      els.detailCustomPath.textContent = "/" + String(page.custom_url_path || "");
    }
    if (els.detailParent) {
      els.detailParent.textContent = page.parent_page ? String(page.parent_page) : "Top-Level Navigation";
    }
    if (els.detailEmbedFile) {
      els.detailEmbedFile.textContent = page.embed_file || "-";
    }
    if (els.detailLiveFallback) {
      els.detailLiveFallback.textContent = page.live_url_embed_fallback || "-";
    }
    if (els.detailBytes) {
      els.detailBytes.textContent = formatBytes(page.bytes);
    }
    if (els.detailSha256) {
      els.detailSha256.textContent = page.sha256 ? String(page.sha256) : "-";
    }

    if (els.copyEmbedBtn) {
      els.copyEmbedBtn.disabled = !page.embed_file;
    }
    if (els.copyUrlBtn) {
      els.copyUrlBtn.disabled = !page.live_url_embed_fallback;
    }
    if (els.previewFrame && page.embed_file) {
      els.previewFrame.src = resolveEmbedSrc(page.embed_file);
    }
  }

  function selectPage(index, updateStatus) {
    var target = null;
    for (var i = 0; i < state.pages.length; i += 1) {
      if (state.pages[i].index === index) {
        target = state.pages[i];
        break;
      }
    }
    if (!target) return;

    state.selectedIndex = target.index;
    renderPageList();
    updateInspector(target);

    if (updateStatus) {
      setStatus(
        "Loaded " + padIndex(target.index) + " " + target.page_title + " (/" + target.custom_url_path + ").",
        "neutral"
      );
    }
  }

  function setViewportMode(mode) {
    var isMobile = mode === "mobile";
    state.viewportMode = isMobile ? "mobile" : "desktop";

    if (els.previewShell) {
      els.previewShell.classList.toggle("is-mobile", isMobile);
      els.previewShell.classList.toggle("is-desktop", !isMobile);
    }
    if (els.viewportDesktopBtn) {
      els.viewportDesktopBtn.classList.toggle("is-active", !isMobile);
      els.viewportDesktopBtn.setAttribute("aria-pressed", String(!isMobile));
    }
    if (els.viewportMobileBtn) {
      els.viewportMobileBtn.classList.toggle("is-active", isMobile);
      els.viewportMobileBtn.setAttribute("aria-pressed", String(isMobile));
    }
    if (els.viewportLabel) {
      els.viewportLabel.textContent = isMobile
        ? 'Mobile 390px | sandbox="allow-scripts allow-forms allow-popups"'
        : 'Desktop 1440px | sandbox="allow-scripts allow-forms allow-popups"';
    }
  }

  function handleCopyEmbed() {
    var page = getSelectedPage();
    if (!page || !page.embed_file) return;

    var embedSrc = resolveEmbedSrc(page.embed_file);
    els.copyEmbedBtn.disabled = true;
    setStatus("Loading " + page.embed_file + " for clipboard copy...", "neutral");

    fetch(embedSrc, { cache: "no-store" })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + String(resp.status) + " fetching " + embedSrc);
        }
        return resp.text();
      })
      .then(function (htmlText) {
        return copyTextToClipboard(htmlText).then(function () {
          setStatus(
            "Copied full embed HTML for " + padIndex(page.index) + " " + page.page_title +
            " (" + htmlText.length.toLocaleString("en-US") + " chars).",
            "success"
          );
        });
      })
      .catch(function (err) {
        setStatus("Copy Embed HTML failed: " + (err && err.message ? err.message : String(err)), "error");
      })
      .finally(function () {
        els.copyEmbedBtn.disabled = false;
      });
  }

  function handleCopyLiveUrl() {
    var page = getSelectedPage();
    if (!page || !page.live_url_embed_fallback) return;

    var url = String(page.live_url_embed_fallback);
    copyTextToClipboard(url)
      .then(function () {
        setStatus(
          "Copied live full-page embed URL for " + padIndex(page.index) + " " + page.page_title + ": " + url,
          "success"
        );
      })
      .catch(function (err) {
        setStatus("Copy URL failed: " + (err && err.message ? err.message : String(err)), "error");
      });
  }

  function bindEvents() {
    if (els.copyEmbedBtn) {
      els.copyEmbedBtn.addEventListener("click", handleCopyEmbed);
    }
    if (els.copyUrlBtn) {
      els.copyUrlBtn.addEventListener("click", handleCopyLiveUrl);
    }
    if (els.viewportDesktopBtn) {
      els.viewportDesktopBtn.addEventListener("click", function () {
        setViewportMode("desktop");
      });
    }
    if (els.viewportMobileBtn) {
      els.viewportMobileBtn.addEventListener("click", function () {
        setViewportMode("mobile");
      });
    }
  }

  function loadManifest() {
    fetch(MANIFEST_URL, { cache: "no-store" })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + String(resp.status) + " loading " + MANIFEST_URL);
        }
        return resp.json();
      })
      .then(function (data) {
        if (!data || !Array.isArray(data.pages) || data.pages.length === 0) {
          throw new Error("Manifest JSON is missing a non-empty pages array.");
        }
        hideManifestError();
        state.manifest = data;
        state.pages = data.pages.slice().sort(function (a, b) {
          return Number(a.index) - Number(b.index);
        });
        updateSummary();
        selectPage(state.pages[0].index, true);
      })
      .catch(function (err) {
        var detail = err && err.message ? err.message : String(err);
        showManifestError(
          "Unable to load ../manifest/google_sites_manifest.json (" + detail +
          "). Run scripts/build_google_sites_bundle.py to compile all 21 embeds and regenerate the manifest."
        );
      });
  }

  bindEvents();
  setViewportMode("desktop");
  loadManifest();
})();
