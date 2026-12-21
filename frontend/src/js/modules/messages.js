export function initMessages(root = document) {
  root.querySelectorAll("[data-message-item]").forEach((item, index) => {
    window.setTimeout(() => {
      item.classList.remove("opacity-0", "translate-x-full");
      startTimer(item);
    }, index * 100);
  });

  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-message-dismiss]");
    if (!button) {
      return;
    }

    const item = button.closest("[data-message-item]");
    if (item) {
      hideMessage(item);
    }
  });
}

export function showMessage(message, type = "error") {
  const container = document.querySelector("[data-messages-container]") || createMessagesContainer();
  const item = buildMessageElement(message, type);

  container.appendChild(item);
  window.setTimeout(() => {
    item.classList.remove("opacity-0", "translate-x-full");
    startTimer(item);
  }, 100);
}

function createMessagesContainer() {
  const container = document.createElement("div");
  container.dataset.messagesContainer = "";
  container.className = "fixed top-4 right-4 z-50 space-y-3";
  document.body.appendChild(container);
  return container;
}

function buildMessageElement(message, type) {
  const isError = type === "error";
  const item = document.createElement("div");
  item.dataset.messageItem = "";
  item.className = `max-w-sm translate-x-full rounded-xl border p-4 opacity-0 transition-all duration-300 ease-in-out ${isError ? "border-danger/30 bg-danger-soft text-danger" : "border-ok/30 bg-ok-soft text-ok"}`;
  item.innerHTML = `
    <div class="flex items-start gap-3">
      <svg class="mt-0.5 size-5 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
        <circle class="opacity-20" stroke-width="2" stroke="currentColor" fill="transparent" r="10" cx="12" cy="12"></circle>
        <circle stroke-width="2" stroke="currentColor" fill="transparent" r="10" cx="12" cy="12" data-timer-circle></circle>
      </svg>
      <p class="grow text-sm/6 font-medium"></p>
      <button data-message-dismiss type="button" class="app-focus inline-flex size-6 shrink-0 items-center justify-center rounded-md hover:opacity-70">
        <span class="sr-only">Dismiss</span>
        <svg class="size-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
        </svg>
      </button>
    </div>
  `;
  item.querySelector("p").textContent = message;
  return item;
}

function startTimer(item) {
  const timerCircle = item.querySelector("[data-timer-circle]");
  if (!timerCircle) {
    return;
  }

  const radius = 10;
  const circumference = 2 * Math.PI * radius;
  timerCircle.style.strokeDasharray = `${circumference} ${circumference}`;
  timerCircle.style.strokeDashoffset = circumference;

  let progress = 0;
  const interval = window.setInterval(() => {
    if (progress >= 100) {
      window.clearInterval(interval);
      hideMessage(item);
      return;
    }

    progress += 1;
    timerCircle.style.strokeDashoffset = circumference - (progress / 100) * circumference;
  }, 50);
}

function hideMessage(item) {
  item.classList.add("opacity-0", "translate-x-full");
  window.setTimeout(() => item.remove(), 300);
}
