(function(){
  document.addEventListener("DOMContentLoaded", function() {
    const completeBtn = document.getElementById("complete-project-btn");
    if (completeBtn) {
      completeBtn.addEventListener("click", function(e) {
        e.preventDefault();
        const url = completeBtn.dataset.url;
        if (!url) return;
        completeBtn.disabled = true;

        fetch(url, {
          method: "POST",
          headers: {
            "X-CSRFToken": window.getCookie ? window.getCookie("csrftoken") : "",
            "Content-Type": "application/json"
          },
          body: JSON.stringify({})
        })
        .then(async response => {
          if (response.redirected) {
            window.location.assign(response.url);
            throw new Error('Необходим вход в аккаунт.');
          }
          const data = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(data.error || 'Не удалось завершить проект. Обновите страницу.');
          return data;
        })
        .then(data => {
          if (data.status === "ok") {
            const statusEl = document.querySelector(".project-status-black");
            if (statusEl) statusEl.textContent = "Закрыт";
            completeBtn.remove();
            if (window.toast) window.toast("Проект завершён", { type: 'info' });
          } else {
            if (window.toast) window.toast("Ошибка при завершении проекта", { type: 'error' });
            else alert("Ошибка при завершении проекта");
          }
        })
        .catch(err => {
          console.error("Ошибка запроса:", err);
          if (window.toast) window.toast(err.message, { type: 'error' });
        })
        .finally(() => { completeBtn.disabled = false; });
      });
    }

    const participateBtn = document.getElementById("participate-btn");
    const participantsList = document.getElementById("participants-list");
    const participantsCount = document.getElementById("participants-count");
    if (participateBtn && participantsList && participantsCount) {
      const userId = participateBtn.dataset.userId || null;
      const url = participateBtn.dataset.url;
      const userName = participateBtn.dataset.userName || "";
      const userAvatar = participateBtn.dataset.userAvatar || "";

      participateBtn.addEventListener("click", function(e) {
        e.preventDefault();
        if (!url) return;
        participateBtn.disabled = true;

        fetch(url, {
          method: "POST",
          headers: {
            "X-CSRFToken": window.getCookie ? window.getCookie("csrftoken") : "",
            "Content-Type": "application/json"
          },
          body: JSON.stringify({})
        })
        .then(async response => {
          if (response.redirected) {
            window.location.assign(response.url);
            throw new Error('Необходим вход в аккаунт.');
          }
          const data = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(data.error || 'Не удалось изменить участие. Обновите страницу.');
          return data;
        })
        .then(data => {
          if (data.status !== "ok") {
            if (window.toast) window.toast("Ошибка при изменении участия", { type: 'error' });
            else alert("Ошибка при изменении участия");
            return;
          }

          if (data.participant) {
            participateBtn.textContent = "Отказаться от участия";

            const noParticipants = document.getElementById("no-participants");
            if (noParticipants) noParticipants.remove();

            const a = document.createElement("a");
            a.href = participateBtn.dataset.userUrl;
            a.id = `participant-${userId}`;
            const item = document.createElement('div');
            item.className = 'participant-item';
            const avatar = document.createElement('img');
            avatar.src = userAvatar;
            avatar.alt = 'Аватар';
            avatar.className = 'participant-avatar';
            const info = document.createElement('div');
            info.className = 'participant-info';
            const name = document.createElement('span');
            name.className = 'participant-name';
            name.textContent = userName;
            const role = document.createElement('span');
            role.className = 'participant-role';
            role.textContent = 'Участник';
            info.append(name, role);
            item.append(avatar, info);
            a.appendChild(item);
            if (!document.getElementById(a.id)) participantsList.appendChild(a);

            participantsCount.textContent = data.participants_count;

          } else {
            participateBtn.textContent = "Участвовать";

            const el = document.getElementById(`participant-${userId}`);
            if (el) el.remove();

            const newCount = data.participants_count;
            participantsCount.textContent = newCount;

            if (newCount === 0) {
              const p = document.createElement("p");
              p.id = "no-participants";
              p.textContent = "Пока нет участников";
              participantsList.appendChild(p);
            }
          }
        })
        .catch(err => {
          console.error("Ошибка запроса:", err);
          if (window.toast) window.toast(err.message, { type: 'error' });
        })
        .finally(() => { participateBtn.disabled = false; });
      });
    }
  });
})();
