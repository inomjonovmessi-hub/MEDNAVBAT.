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

  var heroVideo = document.querySelector(".hero-video");
  if (heroVideo) {
    var videoSource = heroVideo.querySelector("source");
    var showVideoFallback = function () {
      heroVideo.classList.add("hero-video-unavailable");
    };
    heroVideo.addEventListener("error", showVideoFallback);
    if (videoSource) videoSource.addEventListener("error", showVideoFallback);
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      heroVideo.pause();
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
    var nextId = document.getElementById("queue-next");
    var nextDoctor = document.getElementById("queue-next-doctor");
    var updatedAt = document.getElementById("queue-updated");
    var queueWait = document.getElementById("queue-wait");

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
          nextId.textContent = data.next ? data.next.queue_id : "—";
          nextDoctor.textContent = data.next
            ? data.next.doctor + " · " + data.next.time
            : "Bugun navbat kutilmayapti";
          queueWait.textContent = data.next && data.next.wait_minutes !== null
            ? "Keyingi reja qabuligacha taxminan " + data.next.wait_minutes + " daqiqa"
            : "Taxminiy vaqt mavjud emas";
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
}());
