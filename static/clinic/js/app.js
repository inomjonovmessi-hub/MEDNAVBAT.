(function () {
  "use strict";

  var root = document.documentElement;
  document.body.classList.toggle("has-hero-page", Boolean(document.querySelector(".hero-enterprise")));
  var settingsPanel = document.querySelector("[data-settings-panel]");
  var settingsToggle = document.querySelector("[data-settings-toggle]");
  var settingsClose = document.querySelector("[data-settings-close]");
  var settingsBackdrop = document.querySelector("[data-settings-backdrop]");

  /* --------------------------------------------------------
     0. Mobile Hamburger Drawer Menu (< 992px)
     -------------------------------------------------------- */
  var mobileMenuToggle = document.querySelector("[data-mobile-menu-toggle]");
  var mobileMenu = document.querySelector("[data-mobile-menu]");

  function setMobileMenuOpen(open) {
    if (!mobileMenuToggle || !mobileMenu) return;
    mobileMenu.classList.toggle("is-open", open);
    mobileMenuToggle.setAttribute("aria-expanded", open ? "true" : "false");
    mobileMenuToggle.setAttribute("aria-label", open ? "Menyuni yopish" : "Menyuni ochish");
  }

  if (mobileMenuToggle && mobileMenu) {
    mobileMenuToggle.addEventListener("click", function (event) {
      event.stopPropagation();
      var isOpen = mobileMenuToggle.getAttribute("aria-expanded") === "true";
      setMobileMenuOpen(!isOpen);
    });

    mobileMenu.querySelectorAll("a, button").forEach(function (item) {
      item.addEventListener("click", function () {
        if (window.innerWidth < 992) setMobileMenuOpen(false);
      });
    });

    document.addEventListener("pointerdown", function (event) {
      if (!mobileMenu.classList.contains("is-open")) return;
      if (!mobileMenu.contains(event.target) && !mobileMenuToggle.contains(event.target)) {
        setMobileMenuOpen(false);
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && mobileMenu.classList.contains("is-open")) {
        setMobileMenuOpen(false);
        mobileMenuToggle.focus();
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth >= 992 && mobileMenu.classList.contains("is-open")) {
        setMobileMenuOpen(false);
      }
    });
  }

  /* --------------------------------------------------------
     1. Color & Settings Engine (Theme, 10+ Colors, Size, 3D)
     -------------------------------------------------------- */
  function normalizeHex(hex) {
    if (!hex || typeof hex !== "string") return "#059669";
    var clean = hex.trim();
    if (/^#[0-9a-fA-F]{6}$/.test(clean)) return clean.toUpperCase();
    if (/^#[0-9a-fA-F]{3}$/.test(clean)) {
      return (
        "#" +
        clean[1] + clean[1] +
        clean[2] + clean[2] +
        clean[3] + clean[3]
      ).toUpperCase();
    }
    return "#059669";
  }

  function hexToRgb(hex) {
    var clean = normalizeHex(hex).slice(1);
    return {
      r: parseInt(clean.slice(0, 2), 16),
      g: parseInt(clean.slice(2, 4), 16),
      b: parseInt(clean.slice(4, 6), 16)
    };
  }

  function rgbToHex(r, g, b) {
    function clamp(n) {
      return Math.max(0, Math.min(255, Math.round(n)));
    }
    return (
      "#" +
      [clamp(r), clamp(g), clamp(b)]
        .map(function (v) {
          var s = v.toString(16);
          return s.length === 1 ? "0" + s : s;
        })
        .join("")
        .toUpperCase()
    );
  }

  function mixHex(hexA, hexB, weightB) {
    var a = hexToRgb(hexA);
    var b = hexToRgb(hexB);
    return rgbToHex(
      a.r * (1 - weightB) + b.r * weightB,
      a.g * (1 - weightB) + b.g * weightB,
      a.b * (1 - weightB) + b.b * weightB
    );
  }

  function updateAccentPalette(rawHex) {
    var hex = normalizeHex(rawHex);
    var rgb = hexToRgb(hex);
    var hoverHex = mixHex(hex, "#000000", 0.18);
    var softHex = mixHex(hex, "#FFFFFF", 0.90);
    var lightTint = hex === "#059669" ? "#34D399" : mixHex(hex, "#FFFFFF", 0.42);
    var svgLightTint = mixHex(hex, "#FFFFFF", 0.62);

    root.style.setProperty("--primary-color", hex);
    root.style.setProperty("--primary", hex);
    root.style.setProperty("--primary-hover", hoverHex);
    root.style.setProperty("--primary-light", lightTint);
    root.style.setProperty("--primary-rgb", rgb.r + ", " + rgb.g + ", " + rgb.b);
    root.style.setProperty("--accent-soft", softHex);

    // Sync SVG medical sprite gradient if present
    var emeraldGrad = document.getElementById("medical-emerald");
    if (emeraldGrad) {
      var stops = emeraldGrad.querySelectorAll("stop");
      if (stops.length >= 3) {
        stops[0].setAttribute("stop-color", svgLightTint);
        stops[1].setAttribute("stop-color", hex);
        stops[2].setAttribute("stop-color", hoverHex);
      }
    }

    if (settingsPanel) {
      var hexLabel = settingsPanel.querySelector("[data-accent-hex]");
      if (hexLabel) hexLabel.textContent = hex;

      var picker = settingsPanel.querySelector("[data-custom-color-picker]");
      if (picker && picker.value.toUpperCase() !== hex) {
        picker.value = hex;
      }

      settingsPanel.querySelectorAll("[data-accent-color]").forEach(function (btn) {
        var isMatch = normalizeHex(btn.dataset.accentColor) === hex;
        btn.classList.toggle("is-active", isMatch);
        btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
      });
    }

    try {
      window.localStorage.setItem("mednavbat-accent-color", hex);
    } catch (e) {}
  }

  function applySegmentedSetting(attrName, storageKey, buttonsAttr, value, allowed) {
    var finalValue = allowed.indexOf(value) !== -1 ? value : allowed[0];
    root.dataset[attrName] = finalValue;
    try {
      window.localStorage.setItem(storageKey, finalValue);
    } catch (e) {}

    if (settingsPanel) {
      settingsPanel.querySelectorAll("[" + buttonsAttr + "]").forEach(function (btn) {
        var active = btn.getAttribute(buttonsAttr) === finalValue;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
    }
  }

  function getSaved(key, fallback) {
    try {
      return window.localStorage.getItem(key) || fallback;
    } catch (e) {
      return fallback;
    }
  }

  // Initialize persisted settings (also migrate legacy emerald/blue/violet keys if present)
  var legacyMap = { emerald: "#059669", blue: "#2563EB", violet: "#7C3AED" };
  var savedAccent = getSaved("mednavbat-accent-color", "");
  if (!savedAccent) {
    var legacyAccent = getSaved("mednavbat-accent", "emerald");
    savedAccent = legacyMap[legacyAccent] || "#059669";
  }
  updateAccentPalette(savedAccent);

  applySegmentedSetting(
    "theme",
    "mednavbat-theme",
    "data-set-theme",
    getSaved("mednavbat-theme", "light"),
    ["light", "dark"]
  );
  applySegmentedSetting(
    "textSize",
    "mednavbat-text-size",
    "data-set-text-size",
    getSaved("mednavbat-text-size", "normal"),
    ["normal", "large"]
  );
  applySegmentedSetting(
    "motion",
    "mednavbat-motion",
    "data-set-motion",
    getSaved("mednavbat-motion", "normal"),
    ["normal", "intense"]
  );

  if (settingsPanel) {
    settingsPanel.querySelectorAll("[data-accent-color]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        updateAccentPalette(btn.dataset.accentColor);
      });
    });

    var customPicker = settingsPanel.querySelector("[data-custom-color-picker]");
    if (customPicker) {
      customPicker.addEventListener("input", function () {
        updateAccentPalette(customPicker.value);
      });
      customPicker.addEventListener("change", function () {
        updateAccentPalette(customPicker.value);
      });
    }

    settingsPanel.querySelectorAll("[data-set-theme]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        applySegmentedSetting("theme", "mednavbat-theme", "data-set-theme", btn.dataset.setTheme, ["light", "dark"]);
      });
    });

    settingsPanel.querySelectorAll("[data-set-text-size]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        applySegmentedSetting("textSize", "mednavbat-text-size", "data-set-text-size", btn.dataset.setTextSize, ["normal", "large"]);
      });
    });

    settingsPanel.querySelectorAll("[data-set-motion]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        applySegmentedSetting("motion", "mednavbat-motion", "data-set-motion", btn.dataset.setMotion, ["normal", "intense"]);
      });
    });
  }

  function setSettingsOpen(open) {
    if (!settingsPanel || !settingsToggle) return;
    settingsPanel.hidden = !open;
    if (settingsBackdrop) {
      settingsBackdrop.hidden = !(open && window.innerWidth < 768);
    }
    settingsToggle.setAttribute("aria-expanded", open ? "true" : "false");
  }

  if (settingsPanel && settingsToggle) {
    settingsToggle.addEventListener("click", function () {
      var isOpen = settingsToggle.getAttribute("aria-expanded") === "true";
      setSettingsOpen(!isOpen);
    });
    if (settingsClose) {
      settingsClose.addEventListener("click", function () {
        setSettingsOpen(false);
        settingsToggle.focus();
      });
    }
    if (settingsBackdrop) {
      settingsBackdrop.addEventListener("click", function () {
        setSettingsOpen(false);
      });
    }
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape" || settingsPanel.hidden) return;
      setSettingsOpen(false);
      settingsToggle.focus();
    });
  }

  /* --------------------------------------------------------
     2. Cursor Ambient Glow
     -------------------------------------------------------- */
  var glow = document.querySelector(".cursor-glow");
  if (glow && window.matchMedia("(pointer: fine)").matches) {
    glow.classList.add("is-visible");
    var targetX = -200;
    var targetY = -200;
    var currentX = targetX;
    var currentY = targetY;
    var framePending = false;

    document.addEventListener("pointermove", function (event) {
      targetX = event.clientX;
      targetY = event.clientY;
      if (!framePending) {
        framePending = true;
        window.requestAnimationFrame(moveGlow);
      }
    });

    function moveGlow() {
      currentX += (targetX - currentX) * 0.14;
      currentY += (targetY - currentY) * 0.14;
      glow.style.transform = "translate3d(" + currentX + "px, " + currentY + "px, 0)";
      if (Math.abs(targetX - currentX) > 0.5 || Math.abs(targetY - currentY) > 0.5) {
        window.requestAnimationFrame(moveGlow);
      } else {
        framePending = false;
      }
    }
  }

  /* --------------------------------------------------------
     3. Hero Video Switcher
     -------------------------------------------------------- */
  var videoStage = document.querySelector("[data-hero-video-stage]");
  if (videoStage) {
    var videoBuffers = Array.prototype.slice.call(videoStage.querySelectorAll("[data-hero-video]"));
    var videoButtons = Array.prototype.slice.call(document.querySelectorAll("[data-hero-video-index]"));
    var videoPlaylist = [
      {
        src: "https://videos.pexels.com/video-files/7088463/7088463-hd_1920_1080_25fps.mp4",
        poster: "https://images.pexels.com/videos/7088463/pexels-photo-7088463.jpeg?auto=compress&cs=tinysrgb&w=1920"
      },
      {
        src: "https://videos.pexels.com/video-files/7088476/7088476-hd_1920_1080_25fps.mp4",
        poster: "https://images.pexels.com/videos/7088476/pexels-photo-7088476.jpeg?auto=compress&cs=tinysrgb&w=1920"
      },
      {
        src: "https://videos.pexels.com/video-files/8381327/8381327-hd_1920_1080_25fps.mp4",
        poster: "https://images.pexels.com/videos/8381327/pexels-photo-8381327.jpeg?auto=compress&cs=tinysrgb&w=1920"
      },
      {
        src: "https://videos.pexels.com/video-files/8381316/8381316-hd_1920_1080_25fps.mp4",
        poster: "https://images.pexels.com/videos/8381316/pexels-photo-8381316.jpeg?auto=compress&cs=tinysrgb&w=1920"
      }
    ];
    var activeBufferIndex = 0;
    var activeClipIndex = 0;
    var videoTimer = null;
    var transitionToken = 0;
    var failedClips = {};
    var reduceVideoMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function setActiveVideoButton(index) {
      videoButtons.forEach(function (button) {
        var active = Number(button.dataset.heroVideoIndex) === index;
        button.classList.add("is-restarting");
        button.setAttribute("aria-pressed", active ? "true" : "false");
        void button.offsetWidth;
        button.classList.remove("is-restarting");
      });
    }

    function loadVideoBuffer(video, index) {
      video.pause();
      video.classList.remove("hero-video-unavailable");
      video.dataset.clipIndex = String(index);
      video.poster = videoPlaylist[index].poster;
      video.src = videoPlaylist[index].src;
      video.load();
    }

    function findNextVideoIndex(fromIndex) {
      for (var offset = 1; offset <= videoPlaylist.length; offset += 1) {
        var candidate = (fromIndex + offset) % videoPlaylist.length;
        if (!failedClips[candidate]) return candidate;
      }
      return null;
    }

    function showVideoFallback() {
      window.clearTimeout(videoTimer);
      videoBuffers.forEach(function (video) {
        video.pause();
        video.classList.add("hero-video-unavailable");
      });
      videoButtons.forEach(function (button) {
        button.disabled = true;
      });
    }

    function scheduleVideoTransition() {
      window.clearTimeout(videoTimer);
      videoTimer = window.setTimeout(function () {
        var nextIndex = findNextVideoIndex(activeClipIndex);
        if (nextIndex === null || nextIndex === activeClipIndex) {
          scheduleVideoTransition();
          return;
        }
        switchVideoTo(nextIndex);
      }, 9000);
    }

    function switchVideoTo(index) {
      if (index === activeClipIndex || failedClips[index]) return;
      var token = ++transitionToken;
      var nextBufferIndex = 1 - activeBufferIndex;
      var nextVideo = videoBuffers[nextBufferIndex];
      var currentVideo = videoBuffers[activeBufferIndex];

      if (Number(nextVideo.dataset.clipIndex) !== index) {
        loadVideoBuffer(nextVideo, index);
      }

      function startWhenReady(attempt) {
        if (token !== transitionToken) return;
        if (failedClips[index]) {
          var fallbackIndex = findNextVideoIndex(index);
          if (fallbackIndex === null) showVideoFallback();
          else if (fallbackIndex === activeClipIndex) scheduleVideoTransition();
          else switchVideoTo(fallbackIndex);
          return;
        }
        if (nextVideo.readyState >= 2) {
          nextVideo.play().then(function () {
            if (token !== transitionToken) {
              nextVideo.pause();
              return;
            }
            nextVideo.classList.add("is-active");
            currentVideo.classList.remove("is-active");
            activeBufferIndex = nextBufferIndex;
            activeClipIndex = index;
            setActiveVideoButton(index);
            scheduleVideoTransition();
            window.setTimeout(function () {
              if (token !== transitionToken) return;
              currentVideo.pause();
              var followingIndex = findNextVideoIndex(activeClipIndex);
              if (followingIndex !== null && followingIndex !== activeClipIndex) {
                loadVideoBuffer(currentVideo, followingIndex);
              }
            }, 1250);
          }).catch(function () {
            if (token === transitionToken) {
              currentVideo.classList.add("is-active");
              scheduleVideoTransition();
            }
          });
          return;
        }
        if (attempt >= 600) {
          failedClips[index] = true;
          var followingIndex = findNextVideoIndex(activeClipIndex);
          if (followingIndex === null) showVideoFallback();
          else if (followingIndex === activeClipIndex) scheduleVideoTransition();
          else switchVideoTo(followingIndex);
          return;
        }
        window.setTimeout(function () {
          startWhenReady(attempt + 1);
        }, 100);
      }

      window.clearTimeout(videoTimer);
      startWhenReady(0);
    }

    videoBuffers.forEach(function (video) {
      video.muted = true;
      video.playsInline = true;
      video.setAttribute("muted", "");
      video.setAttribute("playsinline", "");
      video.setAttribute("webkit-playsinline", "");
      video.addEventListener("error", function () {
        var failedIndex = Number(video.dataset.clipIndex);
        failedClips[failedIndex] = true;
        if (video === videoBuffers[activeBufferIndex]) {
          var nextIndex = findNextVideoIndex(activeClipIndex);
          if (nextIndex === null) showVideoFallback();
          else switchVideoTo(nextIndex);
        } else {
          var replacementIndex = findNextVideoIndex(activeClipIndex);
          if (replacementIndex !== null && replacementIndex !== failedIndex) {
            loadVideoBuffer(video, replacementIndex);
          }
        }
      });
    });

    videoButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        switchVideoTo(Number(button.dataset.heroVideoIndex));
      });
    });

    if (reduceVideoMotion || videoBuffers.length < 2) {
      showVideoFallback();
    } else {
      loadVideoBuffer(videoBuffers[1], 1);
      videoBuffers[0].play().then(function () {
        scheduleVideoTransition();
      }).catch(function () {
        videoBuffers[0].classList.add("hero-video-unavailable");
      });
    }
  }

  /* --------------------------------------------------------
     4. Quick Search Chips & AI Scan / Smart Hint
     -------------------------------------------------------- */
  var complaintInput = document.getElementById("complaint");
  var searchForm = complaintInput && complaintInput.form;
  var quickChips = Array.prototype.slice.call(document.querySelectorAll("[data-search-query]"));
  var aiInputWrap = document.querySelector("[data-ai-input-wrap]");
  var aiHintBox = document.querySelector("[data-ai-hint]");
  var aiHintSpecialty = document.querySelector("[data-ai-hint-specialty]");
  var aiScanTimer = null;

  var symptomSpecialtyRules = [
    { keys: ["yurak", "yurag", "юрак", "bosim", "босим", "ko‘krak", "kokrak", "puls"], specialty: "Kardiolog" },
    { keys: ["bosh", "бош", "migren", "мигрен", "uyqu", "asab", "асаб"], specialty: "Nevrolog" },
    { keys: ["tish", "тиш", "milk", "милк", "jag‘", "jag"], specialty: "Stomatolog" },
    { keys: ["bel", "бел", "bo‘g‘im", "bogim", "бўғим", "suyak", "суяк", "tizza", "тизза"], specialty: "Ortoped" },
    { keys: ["isitma", "иситма", "shamollash", "шамоллаш", "tomoq", "томоқ", "yo‘tal", "yotal", "йўтал", "oshqozon", "ошқозон"], specialty: "Terapevt" },
    { keys: ["bola", "бола", "farzand", "chaqaloq", "чақалоқ"], specialty: "Pediatr" },
    { keys: ["ko‘z", "koz", "кўз", "ko‘rish"], specialty: "Oftalmolog" },
    { keys: ["teri", "тери", "toshma", "тошма", "allergiya", "аллергия"], specialty: "Dermatolog" }
  ];

  function inferSpecialty(value) {
    var lower = (value || "").trim().toLowerCase();
    if (lower.length < 2) return null;
    for (var i = 0; i < symptomSpecialtyRules.length; i += 1) {
      var rule = symptomSpecialtyRules[i];
      for (var j = 0; j < rule.keys.length; j += 1) {
        if (lower.indexOf(rule.keys[j]) !== -1) return rule.specialty;
      }
    }
    return null;
  }

  function triggerAiScanWave() {
    if (!aiInputWrap) return;
    aiInputWrap.classList.remove("is-analyzing");
    void aiInputWrap.offsetWidth;
    aiInputWrap.classList.add("is-analyzing");
    window.clearTimeout(aiScanTimer);
    aiScanTimer = window.setTimeout(function () {
      aiInputWrap.classList.remove("is-analyzing");
    }, 760);
  }

  function updateAiHint(specialtyName) {
    if (!aiHintBox || !aiHintSpecialty) return;
    if (!specialtyName) {
      aiHintBox.hidden = true;
      aiHintSpecialty.textContent = "";
      return;
    }
    aiHintSpecialty.textContent = specialtyName;
    aiHintBox.hidden = false;
  }

  function syncActiveChip(currentValue) {
    var normalized = (currentValue || "").trim().toLowerCase();
    quickChips.forEach(function (chip) {
      var match = normalized && chip.dataset.searchQuery.trim().toLowerCase() === normalized;
      chip.classList.toggle("is-active", Boolean(match));
      chip.setAttribute("aria-pressed", match ? "true" : "false");
    });
  }

  if (complaintInput) {
    syncActiveChip(complaintInput.value);
    updateAiHint(inferSpecialty(complaintInput.value));
    complaintInput.addEventListener("input", function () {
      syncActiveChip(complaintInput.value);
      triggerAiScanWave();
      updateAiHint(inferSpecialty(complaintInput.value));
    });
  }

  quickChips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      if (!complaintInput) return;
      chip.classList.add("is-pressing");
      window.setTimeout(function () {
        chip.classList.remove("is-pressing");
      }, 170);

      complaintInput.value = chip.dataset.searchQuery;
      syncActiveChip(complaintInput.value);
      triggerAiScanWave();
      updateAiHint(inferSpecialty(complaintInput.value));
      complaintInput.focus();
    });
  });

  /* --------------------------------------------------------
     5. Realistic 3D Tilt + Glossy Glare + Press Spring + Ripple
     -------------------------------------------------------- */
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;
  var isTouchDevice = window.matchMedia("(hover: none), (pointer: coarse)").matches;

  function ensureFxLayer(card) {
    var layer = card.querySelector(".card-fx-layer");
    if (!layer) {
      layer = document.createElement("span");
      layer.className = "card-fx-layer";
      layer.setAttribute("aria-hidden", "true");
      var glare = document.createElement("span");
      glare.className = "card-glare";
      layer.appendChild(glare);
      card.insertBefore(layer, card.firstChild);
    }
    return layer;
  }

  function attach3DCard(card, baseTiltDeg, baseScale, options) {
    var opts = options || {};
    if (!opts.skipCardClass) card.classList.add("card-3d");
    var fxLayer = ensureFxLayer(card);

    if (!isTouchDevice && finePointer && !reduceMotion) {
      var rafId = null;
      var lastEvent = null;

      function applyTilt() {
        rafId = null;
        if (!lastEvent) return;
        var rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        var x = Math.max(0, Math.min(1, (lastEvent.clientX - rect.left) / rect.width));
        var y = Math.max(0, Math.min(1, (lastEvent.clientY - rect.top) / rect.height));
        var multiplier = root.dataset.motion === "intense" ? 1.45 : 1;
        var maxDeg = baseTiltDeg * multiplier;
        var tiltX = ((0.5 - y) * 2 * maxDeg).toFixed(2);
        var tiltY = ((x - 0.5) * 2 * maxDeg).toFixed(2);

        card.classList.add("is-tilting");
        card.style.setProperty("--tilt-x", tiltX + "deg");
        card.style.setProperty("--tilt-y", tiltY + "deg");
        if (baseScale !== 1) card.style.setProperty("--card-scale", String(baseScale));
        card.style.setProperty("--glare-x", (x * 100).toFixed(1) + "%");
        card.style.setProperty("--glare-y", (y * 100).toFixed(1) + "%");
        card.style.setProperty("--glare-opacity", "1");
      }

      card.addEventListener("pointermove", function (event) {
        lastEvent = event;
        if (!rafId) rafId = window.requestAnimationFrame(applyTilt);
      });

      function resetTilt() {
        lastEvent = null;
        if (rafId) {
          window.cancelAnimationFrame(rafId);
          rafId = null;
        }
        card.classList.remove("is-tilting", "is-pressed");
        card.style.removeProperty("--tilt-x");
        card.style.removeProperty("--tilt-y");
        card.style.removeProperty("--card-scale");
        card.style.setProperty("--glare-opacity", "0");
      }

      card.addEventListener("pointerleave", resetTilt);
      card.addEventListener("pointercancel", resetTilt);
    }

    if (!opts.skipPress) {
      card.addEventListener("pointerdown", function (event) {
        card.classList.add("is-pressed");
        if (reduceMotion) return;

        var rect = card.getBoundingClientRect();
        var ripple = document.createElement("span");
        var diameter = Math.max(rect.width, rect.height) * 1.15;
        ripple.className = "card-ripple";
        ripple.style.width = diameter + "px";
        ripple.style.height = diameter + "px";
        ripple.style.left = event.clientX - rect.left - diameter / 2 + "px";
        ripple.style.top = event.clientY - rect.top - diameter / 2 + "px";

        var prev = fxLayer.querySelector(".card-ripple");
        if (prev) prev.remove();
        fxLayer.appendChild(ripple);
        ripple.addEventListener("animationend", function () {
          ripple.remove();
        });
      });

      card.addEventListener("pointerup", function () {
        card.classList.remove("is-pressed");
      });
    }
  }

  document.querySelectorAll(".search-panel.search-glass").forEach(function (card) {
    attach3DCard(card, 3.2, 1, { skipCardClass: true, skipPress: true });
  });

  document.querySelectorAll(
    ".popular-specialty-card, .digital-bento-card, .remedy-preview-card, .how-bento-card, " +
    ".legend-card, .first-aid-card, .recommended-doctor-card, .diagnostic-note"
  ).forEach(function (card) {
    attach3DCard(card, 11, 1.03);
  });

  document.querySelectorAll(".doctor-card-premium").forEach(function (card) {
    attach3DCard(card, 4.5, 1.01);
  });

  /* Physical Button Light Impulse on Primary Actions */
  if (!reduceMotion) {
    document.addEventListener("pointerdown", function (event) {
      var btn = event.target.closest(".button-primary, .schedule-book");
      if (!btn || btn.disabled) return;
      var rect = btn.getBoundingClientRect();
      var impulse = document.createElement("span");
      var diameter = Math.max(rect.width, rect.height);
      impulse.className = "btn-impulse";
      impulse.style.width = diameter + "px";
      impulse.style.height = diameter + "px";
      impulse.style.left = event.clientX - rect.left - diameter / 2 + "px";
      impulse.style.top = event.clientY - rect.top - diameter / 2 + "px";
      var old = btn.querySelector(".btn-impulse");
      if (old) old.remove();
      btn.appendChild(impulse);
      impulse.addEventListener("animationend", function () {
        impulse.remove();
      });
    });
  }

  /* --------------------------------------------------------
     6. Staggered Scroll Reveal
     -------------------------------------------------------- */
  if (!reduceMotion && "IntersectionObserver" in window) {
    var revealContainers = document.querySelectorAll(
      ".popular-specialty-grid, .digital-bento-grid, .remedy-preview-grid, " +
      ".how-bento-grid, .doctor-grid, .symptom-results"
    );
    var revealTargets = [];

    revealContainers.forEach(function (container) {
      Array.prototype.forEach.call(container.children, function (child, idx) {
        child.classList.add("motion-reveal");
        child.style.setProperty("--reveal-delay", Math.min(idx, 7) * 65 + "ms");
        revealTargets.push(child);
      });
    });

    document.querySelectorAll(".diagnostic-note, .doctor-marquee").forEach(function (el) {
      el.classList.add("motion-reveal");
      el.style.setProperty("--reveal-delay", "60ms");
      revealTargets.push(el);
    });

    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-revealed");
        revealObserver.unobserve(entry.target);
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -20px 0px" });

    revealTargets.forEach(function (target) {
      revealObserver.observe(target);
    });
  }

  /* --------------------------------------------------------
     7. Sticky Header & Top Scroll Progress Bar
     -------------------------------------------------------- */
  var siteHeader = document.querySelector("[data-site-header]");
  var scrollProgressBar = document.querySelector("[data-scroll-progress]");
  var scrollTicking = false;

  function updateScrollEffects() {
    scrollTicking = false;
    if (siteHeader) {
      siteHeader.classList.toggle("is-scrolled", window.scrollY > 24);
    }
    if (scrollProgressBar) {
      var scrollable = document.documentElement.scrollHeight - window.innerHeight;
      var ratio = scrollable > 0 ? Math.max(0, Math.min(1, window.scrollY / scrollable)) : 0;
      scrollProgressBar.style.setProperty("--scroll-progress", ratio.toFixed(4));
    }
  }

  updateScrollEffects();
  window.addEventListener("scroll", function () {
    if (!scrollTicking) {
      scrollTicking = true;
      window.requestAnimationFrame(updateScrollEffects);
    }
  }, { passive: true });

  /* --------------------------------------------------------
     8. 7-Day Doctor Schedule Widget
     -------------------------------------------------------- */
  document.querySelectorAll("[data-doctor-schedule]").forEach(function (widget) {
    var dateButtons = Array.prototype.slice.call(widget.querySelectorAll("[data-schedule-date]"));
    var slotContainer = widget.querySelector("[data-schedule-slots]");
    var status = widget.querySelector("[data-schedule-status]");
    var bookButton = widget.querySelector("[data-schedule-book]");
    var expandButton = widget.querySelector("[data-toggle-schedule]");
    var selectedDate = null;
    var selectedTime = null;
    var pendingSchedule = null;

    function setStatus(message, isError) {
      status.textContent = message;
      status.classList.toggle("is-error", Boolean(isError));
    }

    function setBookingEnabled(enabled) {
      bookButton.disabled = !enabled;
    }

    function renderSlots(data, dateButton) {
      slotContainer.replaceChildren();
      selectedTime = null;
      setBookingEnabled(false);

      dateButton.dataset.isWorking = data.is_working_day ? "true" : "false";
      dateButton.dataset.dayFull = data.day_full ? "true" : "false";
      dateButton.disabled = !data.is_working_day || data.day_full;
      var fullLabel = dateButton.querySelector("em");
      if (data.day_full && !fullLabel) {
        fullLabel = document.createElement("em");
        fullLabel.textContent = "To‘liq band";
        dateButton.appendChild(fullLabel);
      } else if (!data.day_full && fullLabel) {
        fullLabel.remove();
      }

      if (!data.is_working_day) {
        setStatus("Bu kunda shifokor qabuli mavjud emas (Dam olish kuni).");
        return;
      }
      if (data.day_full || !data.all_slots.length) {
        setStatus("Bu kunda bo‘sh vaqt qolmagan. Boshqa sanani tanlang.");
        return;
      }

      if (!data.all_slots.some(function (slot) { return slot.available; })) {
        setStatus("Bu kunda bo‘sh vaqt yo‘q.");
      } else {
        setStatus("Bo‘sh vaqtni tanlang. Qabul bron qilishda vaqt qayta tekshiriladi.");
      }

      data.all_slots.forEach(function (slot) {
        var button = document.createElement("button");
        button.type = "button";
        button.className = "schedule-time";
        button.dataset.scheduleTime = slot.time;
        button.textContent = slot.time;
        button.disabled = !slot.available;
        button.setAttribute("aria-pressed", "false");
        if (!slot.available) {
          button.classList.add("is-unavailable");
          button.title = slot.reason === "booked"
            ? "Bu vaqt band qilingan"
            : slot.reason === "past"
              ? "Bu vaqt o‘tib ketgan"
              : "Bu vaqtda qabul mavjud emas";
        }
        button.addEventListener("click", function () {
          slotContainer.querySelectorAll(".schedule-time").forEach(function (timeButton) {
            timeButton.classList.remove("is-selected");
            timeButton.setAttribute("aria-pressed", "false");
          });
          button.classList.add("is-selected");
          button.setAttribute("aria-pressed", "true");
          selectedTime = slot.time;
          setBookingEnabled(true);
        });
        slotContainer.appendChild(button);
      });
    }

    function loadSchedule(dateButton) {
      if (pendingSchedule) pendingSchedule.abort();
      selectedDate = dateButton.dataset.scheduleDate;
      selectedTime = null;
      setBookingEnabled(false);
      dateButtons.forEach(function (button) {
        var selected = button === dateButton;
        button.classList.toggle("is-selected", selected);
        button.setAttribute("aria-pressed", selected ? "true" : "false");
      });

      if (dateButton.dataset.isWorking !== "true") {
        renderSlots({ is_working_day: false, day_full: false, slots: [], all_slots: [] }, dateButton);
        return;
      }
      if (dateButton.dataset.dayFull === "true") {
        renderSlots({ is_working_day: true, day_full: true, slots: [], all_slots: [] }, dateButton);
        return;
      }

      setStatus("Bo‘sh vaqtlar yangilanmoqda...");
      slotContainer.replaceChildren();
      pendingSchedule = new AbortController();
      fetch(widget.dataset.scheduleUrl + "?date=" + encodeURIComponent(selectedDate), {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        cache: "no-store",
        signal: pendingSchedule.signal
      })
        .then(function (response) {
          if (!response.ok) throw new Error("Qabul vaqtlarini yuklab bo‘lmadi.");
          return response.json();
        })
        .then(function (data) {
          renderSlots(data, dateButton);
        })
        .catch(function (error) {
          if (error.name === "AbortError") return;
          setStatus("Vaqtlarni yuklab bo‘lmadi. Qayta urinib ko‘ring.", true);
        });
    }

    dateButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        if (!button.disabled) loadSchedule(button);
      });
    });

    if (expandButton) {
      expandButton.addEventListener("click", function () {
        var expanded = slotContainer.classList.toggle("is-expanded");
        expandButton.setAttribute("aria-expanded", expanded ? "true" : "false");
        expandButton.innerHTML = expanded
          ? 'Kamroq vaqt <span aria-hidden="true">∧</span>'
          : 'Barcha vaqtlar <span aria-hidden="true">∨</span>';
      });
    }

    bookButton.addEventListener("click", function () {
      if (!selectedDate || !selectedTime || bookButton.disabled) return;
      window.location.href = widget.dataset.bookingUrl
        + "?appointment_date=" + encodeURIComponent(selectedDate)
        + "&appointment_time=" + encodeURIComponent(selectedTime);
    });

    var initialDate = dateButtons.filter(function (button) {
      return button.getAttribute("aria-pressed") === "true";
    })[0];
    if (initialDate) loadSchedule(initialDate);
  });

  /* --------------------------------------------------------
     9. Live Symptom Suggestions
     -------------------------------------------------------- */
  var liveSearch = document.querySelector(".live-search");
  if (liveSearch && complaintInput && searchForm) {
    var suggestionsBox = document.getElementById("live-suggestions");
    var suggestionsStatus = liveSearch.querySelector(".live-search-status");
    var pendingSuggestions = null;
    var suggestionTimer = null;
    var activeSuggestionIndex = -1;

    function closeSuggestions() {
      suggestionsBox.hidden = true;
      suggestionsBox.replaceChildren();
      complaintInput.setAttribute("aria-expanded", "false");
      activeSuggestionIndex = -1;
    }

    function chooseSuggestion(query) {
      complaintInput.value = query;
      closeSuggestions();
      if (typeof searchForm.requestSubmit === "function") searchForm.requestSubmit();
      else searchForm.submit();
    }

    function setActiveSuggestion(index) {
      var options = suggestionsBox.querySelectorAll(".live-suggestion");
      if (!options.length) return;
      activeSuggestionIndex = (index + options.length) % options.length;
      options.forEach(function (option, optionIndex) {
        var active = optionIndex === activeSuggestionIndex;
        option.setAttribute("aria-selected", active ? "true" : "false");
        if (active) option.scrollIntoView({ block: "nearest" });
      });
    }

    function renderSuggestions(suggestions) {
      suggestionsBox.replaceChildren();
      suggestions.forEach(function (suggestion, index) {
        var option = document.createElement("button");
        option.type = "button";
        option.className = "live-suggestion";
        option.setAttribute("role", "option");
        option.setAttribute("aria-selected", "false");
        option.dataset.query = suggestion.query;
        var label = document.createElement("span");
        label.textContent = suggestion.label;
        var specialty = document.createElement("small");
        specialty.textContent = suggestion.specialty;
        option.append(label, specialty);
        option.addEventListener("click", function () {
          chooseSuggestion(option.dataset.query);
        });
        option.addEventListener("mouseenter", function () {
          setActiveSuggestion(index);
        });
        suggestionsBox.appendChild(option);
      });
      suggestionsBox.hidden = suggestions.length === 0;
      complaintInput.setAttribute("aria-expanded", suggestions.length ? "true" : "false");
      suggestionsStatus.textContent = suggestions.length
        ? suggestions.length + " ta jonli tavsiya topildi."
        : "Mos tezkor tavsiya topilmadi.";
      activeSuggestionIndex = -1;
    }

    complaintInput.addEventListener("input", function () {
      window.clearTimeout(suggestionTimer);
      if (pendingSuggestions) pendingSuggestions.abort();
      if (complaintInput.value.trim().length < 2) {
        closeSuggestions();
        suggestionsStatus.textContent = "";
        return;
      }
      suggestionTimer = window.setTimeout(function () {
        pendingSuggestions = new AbortController();
        fetch(liveSearch.dataset.suggestionsUrl + "?q=" + encodeURIComponent(complaintInput.value), {
          headers: { "X-Requested-With": "XMLHttpRequest" },
          signal: pendingSuggestions.signal
        })
          .then(function (response) {
            if (!response.ok) throw new Error("Tavsiyalarni yuklab bo‘lmadi.");
            return response.json();
          })
          .then(function (data) {
            renderSuggestions(data.suggestions);
            if (Array.isArray(data.suggestions) && data.suggestions.length && data.suggestions[0].specialty) {
              updateAiHint(data.suggestions[0].specialty);
            }
          })
          .catch(function (error) {
            if (error.name === "AbortError") return;
            closeSuggestions();
            suggestionsStatus.textContent = "Jonli tavsiyalar yuklanmadi. Qidiruvni davom ettirishingiz mumkin.";
          });
      }, 220);
    });

    complaintInput.addEventListener("keydown", function (event) {
      if (suggestionsBox.hidden) return;
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setActiveSuggestion(activeSuggestionIndex + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        setActiveSuggestion(activeSuggestionIndex <= 0
          ? suggestionsBox.querySelectorAll(".live-suggestion").length - 1
          : activeSuggestionIndex - 1);
      } else if (event.key === "Enter" && activeSuggestionIndex >= 0) {
        event.preventDefault();
        chooseSuggestion(suggestionsBox.querySelectorAll(".live-suggestion")[activeSuggestionIndex].dataset.query);
      } else if (event.key === "Escape") {
        closeSuggestions();
      }
    });

    document.addEventListener("pointerdown", function (event) {
      if (!liveSearch.contains(event.target)) closeSuggestions();
    });
  }

  /* --------------------------------------------------------
     10. Modals, Slot Selects & QR Ticket Scanner
     -------------------------------------------------------- */
  document.querySelectorAll("[data-open-dialog]").forEach(function (button) {
    button.addEventListener("click", function () {
      var dialog = document.getElementById(button.dataset.openDialog);
      if (dialog && typeof dialog.showModal === "function") dialog.showModal();
    });
  });
  document.querySelectorAll("[data-close-dialog]").forEach(function (button) {
    button.addEventListener("click", function () {
      var dialog = button.closest("dialog");
      if (dialog) dialog.close();
    });
  });

  document.querySelectorAll("[data-slots-url]").forEach(function (form) {
    var dateInput = form.querySelector('[name="appointment_date"]');
    var timeSelect = form.querySelector('[name="appointment_time"]');
    var hint = form.querySelector(".slot-hint");

    function loadSlots() {
      if (!dateInput || !timeSelect || !dateInput.value) return;
      timeSelect.innerHTML = '<option value="">Yuklanmoqda...</option>';
      if (hint) hint.textContent = "Bo‘sh vaqtlar tekshirilmoqda...";
      fetch(form.dataset.slotsUrl + "?date=" + encodeURIComponent(dateInput.value), {
        headers: { "X-Requested-With": "XMLHttpRequest" }
      })
        .then(function (response) {
          if (!response.ok) throw new Error("Vaqtlarni olib bo‘lmadi.");
          return response.json();
        })
        .then(function (data) {
          timeSelect.innerHTML = "";
          if (!data.slots.length) {
            timeSelect.innerHTML = '<option value="">Bo‘sh vaqt yo‘q</option>';
            if (hint) hint.textContent = "Bu sanada bo‘sh qabul vaqti yo‘q.";
            return;
          }
          timeSelect.innerHTML = '<option value="">Vaqtni tanlang</option>';
          data.slots.forEach(function (slot) {
            var option = document.createElement("option");
            option.value = slot;
            option.textContent = slot;
            timeSelect.appendChild(option);
          });
          if (hint) hint.textContent = "Vaqtlar 30 daqiqalik oraliqda ko‘rsatilgan.";
        })
        .catch(function () {
          timeSelect.innerHTML = '<option value="">Yuklashda xatolik</option>';
          if (hint) hint.textContent = "Vaqtlarni yuklab bo‘lmadi. Sahifani yangilang.";
        });
    }

    if (dateInput && timeSelect) {
      dateInput.addEventListener("change", loadSlots);
      if (dateInput.value && !timeSelect.value) loadSlots();
    }
  });

  var ticketScanner = document.querySelector("[data-ticket-scanner]");
  if (ticketScanner) {
    var scanButton = ticketScanner.querySelector("[data-scan-start]");
    var scanStatus = ticketScanner.querySelector("[data-scan-status]");
    var scanSuccess = ticketScanner.querySelector("[data-scan-success]");

    scanButton.addEventListener("click", function () {
      if (ticketScanner.classList.contains("is-scanning") ||
          ticketScanner.classList.contains("is-verified")) return;
      ticketScanner.classList.add("is-scanning");
      scanButton.disabled = true;
      scanStatus.textContent = "QR-talon imzosi tekshirildi. Skaner simulyatsiyasi bajarilmoqda...";
      window.setTimeout(function () {
        ticketScanner.classList.remove("is-scanning");
        ticketScanner.classList.add("is-verified");
        scanButton.textContent = "✓ Muvaffaqiyatli ro‘yxatga yozildi!";
        scanStatus.textContent = "Broningiz tanlangan qabul sanasida jonli navbatda ko‘rinadi.";
        scanSuccess.hidden = false;
      }, 1600);
    });
  }
}());
