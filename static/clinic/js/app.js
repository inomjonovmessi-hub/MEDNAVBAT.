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
