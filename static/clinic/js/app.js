(function () {
  "use strict";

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

  var videoStage = document.querySelector("[data-hero-video-stage]");
  if (videoStage) {
    var videoBuffers = Array.prototype.slice.call(videoStage.querySelectorAll("[data-hero-video]"));
    var videoButtons = Array.prototype.slice.call(
      document.querySelectorAll("[data-hero-video-index]")
    );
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
        button.setAttribute("aria-pressed", active ? "true" : "false");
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
          if (fallbackIndex === null) {
            showVideoFallback();
          } else if (fallbackIndex === activeClipIndex) {
            scheduleVideoTransition();
          } else {
            switchVideoTo(fallbackIndex);
          }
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
          if (followingIndex === null) {
            showVideoFallback();
          } else if (followingIndex === activeClipIndex) {
            scheduleVideoTransition();
          } else {
            switchVideoTo(followingIndex);
          }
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
      video.addEventListener("error", function () {
        var failedIndex = Number(video.dataset.clipIndex);
        failedClips[failedIndex] = true;
        if (video === videoBuffers[activeBufferIndex]) {
          var nextIndex = findNextVideoIndex(activeClipIndex);
          if (nextIndex === null) {
            showVideoFallback();
          } else {
            switchVideoTo(nextIndex);
          }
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

  var complaintInput = document.getElementById("complaint");
  var searchForm = complaintInput && complaintInput.form;
  document.querySelectorAll("[data-search-query]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      if (!complaintInput || !searchForm) return;
      complaintInput.value = chip.dataset.searchQuery;
      if (typeof searchForm.requestSubmit === "function") {
        searchForm.requestSubmit();
      } else {
        searchForm.submit();
      }
    });
  });

  document.querySelectorAll("[data-specialty-tilt]").forEach(function (card) {
    if (!window.matchMedia("(pointer: fine)").matches) return;
    card.addEventListener("pointermove", function (event) {
      var bounds = card.getBoundingClientRect();
      var horizontal = (event.clientX - bounds.left) / bounds.width;
      var vertical = (event.clientY - bounds.top) / bounds.height;
      card.style.setProperty("--tilt-x", ((0.5 - vertical) * 7).toFixed(2) + "deg");
      card.style.setProperty("--tilt-y", ((horizontal - 0.5) * 8).toFixed(2) + "deg");
    });
    card.addEventListener("pointerleave", function () {
      card.style.removeProperty("--tilt-x");
      card.style.removeProperty("--tilt-y");
    });
  });

  if (window.matchMedia("(pointer: fine)").matches) {
    document.querySelectorAll(
      ".popular-specialty-card, .queue-glass-card, .search-glass, .doctor-card-premium, " +
      ".process-step, .remedy-preview-card, .digital-bento-card, .diagnostic-note, " +
      ".first-aid-card, .recommended-doctor-card"
    ).forEach(function (card) {
      card.classList.add("spotlight-card");
      card.addEventListener("pointermove", function (event) {
        var bounds = card.getBoundingClientRect();
        card.style.setProperty("--spot-x", ((event.clientX - bounds.left) / bounds.width * 100).toFixed(1) + "%");
        card.style.setProperty("--spot-y", ((event.clientY - bounds.top) / bounds.height * 100).toFixed(1) + "%");
      });
      card.addEventListener("pointerleave", function () {
        card.style.removeProperty("--spot-x");
        card.style.removeProperty("--spot-y");
      });
    });
  }

  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var revealTargets = document.querySelectorAll(
      ".popular-specialties, .popular-specialty-card, .symptom-results, .first-aid-card, " +
      ".recommended-doctor-card, .remedy-preview-card, .process-step, .queue-glass-card, " +
      ".digital-services-section, .digital-bento-card, .diagnostic-note, .remedy-directory, " +
      ".section-block, .doctor-card-premium, .doctor-marquee"
    );
    if ("IntersectionObserver" in window) {
      var revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("is-revealed");
          revealObserver.unobserve(entry.target);
        });
      }, {threshold: 0.12, rootMargin: "0px 0px -24px 0px"});
      Array.prototype.forEach.call(revealTargets, function (target, index) {
        target.classList.add("motion-reveal");
        target.style.setProperty("--reveal-delay", Math.min(index % 8, 5) * 70 + "ms");
        revealObserver.observe(target);
      });
    }

    if (window.matchMedia("(pointer: fine)").matches) {
      document.querySelectorAll(".remedy-preview-card, .process-step").forEach(function (card) {
        card.addEventListener("pointermove", function (event) {
          var bounds = card.getBoundingClientRect();
          var horizontal = (event.clientX - bounds.left) / bounds.width;
          var vertical = (event.clientY - bounds.top) / bounds.height;
          card.style.setProperty("--tilt-x", ((0.5 - vertical) * 5).toFixed(2) + "deg");
          card.style.setProperty("--tilt-y", ((horizontal - 0.5) * 6).toFixed(2) + "deg");
        });
        card.addEventListener("pointerleave", function () {
          card.style.removeProperty("--tilt-x");
          card.style.removeProperty("--tilt-y");
        });
      });
    }
  }

  var siteHeader = document.querySelector("[data-site-header]");
  if (siteHeader) {
    var updateHeader = function () {
      siteHeader.classList.toggle("is-scrolled", window.scrollY > 24);
    };
    updateHeader();
    window.addEventListener("scroll", updateHeader, {passive: true});
  }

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
        renderSlots({is_working_day: false, day_full: false, slots: [], all_slots: []}, dateButton);
        return;
      }
      if (dateButton.dataset.dayFull === "true") {
        renderSlots({is_working_day: true, day_full: true, slots: [], all_slots: []}, dateButton);
        return;
      }

      setStatus("Bo‘sh vaqtlar yangilanmoqda...");
      slotContainer.replaceChildren();
      pendingSchedule = new AbortController();
      fetch(widget.dataset.scheduleUrl + "?date=" + encodeURIComponent(selectedDate), {
        headers: {"X-Requested-With": "XMLHttpRequest"},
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
      if (typeof searchForm.requestSubmit === "function") {
        searchForm.requestSubmit();
      } else {
        searchForm.submit();
      }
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

    function setActiveSuggestion(index) {
      var options = suggestionsBox.querySelectorAll(".live-suggestion");
      if (!options.length) return;
      activeSuggestionIndex = (index + options.length) % options.length;
      options.forEach(function (option, optionIndex) {
        var active = optionIndex === activeSuggestionIndex;
        option.setAttribute("aria-selected", active ? "true" : "false");
        if (active) option.scrollIntoView({block: "nearest"});
      });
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
          headers: {"X-Requested-With": "XMLHttpRequest"},
          signal: pendingSuggestions.signal
        })
          .then(function (response) {
            if (!response.ok) throw new Error("Tavsiyalarni yuklab bo‘lmadi.");
            return response.json();
          })
          .then(function (data) {
            renderSuggestions(data.suggestions);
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
        headers: {"X-Requested-With": "XMLHttpRequest"}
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

  var queueCard = document.querySelector("[data-live-queue-url]");
  if (queueCard) {
    var currentId = document.getElementById("queue-current");
    var currentDoctor = document.getElementById("queue-current-doctor");
    var currentDetails = document.getElementById("queue-current-details");
    var nextId = document.getElementById("queue-next");
    var nextDoctor = document.getElementById("queue-next-doctor");
    var updatedAt = document.getElementById("queue-updated");

    function refreshLiveQueue() {
      fetch(queueCard.dataset.liveQueueUrl, {
        headers: {"X-Requested-With": "XMLHttpRequest"},
        cache: "no-store"
      })
        .then(function (response) {
          if (!response.ok) throw new Error("Navbat ma'lumotini olib bo'lmadi.");
          return response.json();
        })
        .then(function (data) {
          currentId.textContent = data.current ? data.current.queue_id : "—";
          currentDoctor.textContent = data.current ? data.current.doctor : "Hozir qabulda bemor yo‘q";
          currentDetails.textContent = data.current
            ? data.current.specialty + " · " + data.current.clinic
            : "Klinika va mutaxassis navbati jonli yangilanadi";
          nextId.textContent = data.next ? data.next.queue_id : "—";
          nextDoctor.textContent = data.next
            ? data.next.doctor + " · " + data.next.time
            : "Bugun navbat kutilmayapti";
          if (Array.isArray(data.regions)) {
            data.regions.forEach(function (region) {
              Array.prototype.forEach.call(
                queueCard.querySelectorAll("[data-region-stat]"),
                function (regionCard) {
                  if (regionCard.dataset.regionStat !== region.region) return;
                  regionCard.querySelector("[data-region-doctors]").textContent = region.active_doctors;
                  regionCard.querySelector("[data-region-appointments]").textContent = region.today_appointments;
                }
              );
            });
          }
          updatedAt.textContent = data.updated_at;
          queueCard.classList.remove("queue-stale");
        })
        .catch(function () {
          queueCard.classList.add("queue-stale");
          updatedAt.textContent = "aloqa tiklanmoqda";
        });
    }

    window.setInterval(refreshLiveQueue, 30000);
  }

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
