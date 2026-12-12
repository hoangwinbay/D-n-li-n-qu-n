const API_BASE = "http://127.0.0.1:8000";

async function loadStatus() {
  const badge = document.getElementById("status-badge");
  const meta = document.getElementById("game-meta");
  if (!badge) return;

  try {
    const res = await fetch(`${API_BASE}/api/v1/status`);
    const data = await res.json();
    if (data.maintenance) {
      badge.textContent = `Bảo trì: ${data.maintenance_message || "Đang cập nhật"}`;
      badge.style.color = "#f87171";
    } else {
      badge.textContent = `Hệ thống hoạt động · v${data.server_version}`;
    }
    if (meta) {
      meta.textContent = `Target: ${data.target_package} · v${data.target_game_version}`;
    }
  } catch {
    badge.textContent = "Chưa kết nối APIServer (chạy cục bộ)";
  }
}

function setupGetKey() {
  const startBtn = document.getElementById("btn-start-key");
  if (!startBtn) return;

  const turnstileBox = document.getElementById("turnstile-sim");
  const step2Box = document.getElementById("step2-box");
  const resultBox = document.getElementById("result-box");
  const step2Btn = document.getElementById("btn-step2");
  const copyBtn = document.getElementById("btn-copy-key");
  const keyEl = document.getElementById("issued-key");
  const msgEl = document.getElementById("key-msg");

  let step2Params = null;

  startBtn.addEventListener("click", async () => {
    if (!turnstileBox.checked) {
      msgEl.textContent = "Vui lòng tích xác minh Turnstile trước.";
      return;
    }
    msgEl.textContent = "Đang khởi tạo phiên vượt bước 1...";
    try {
      const r1 = await fetch(`${API_BASE}/api/v1/key/init`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ turnstile_token: "web-turnstile-ok" }),
      });
      const d1 = await r1.json();
      if (!r1.ok) throw new Error(d1.detail || "Init failed");

      const u1 = new URL(d1.next_url);
      const rStep1 = await fetch(
        `${API_BASE}/api/v1/key/step?session_id=${encodeURIComponent(u1.searchParams.get("session_id"))}&token=${encodeURIComponent(u1.searchParams.get("token"))}`
      );
      const dStep1 = await rStep1.json();
      if (!rStep1.ok) throw new Error(dStep1.detail || "Step 1 failed");

      const u2 = new URL(dStep1.next_url);
      step2Params = {
        session_id: u2.searchParams.get("session_id"),
        token: u2.searchParams.get("token"),
      };
      step2Box.classList.remove("hidden");
      msgEl.textContent = "Bước 1 hoàn tất. Tiếp tục bước 2.";
    } catch (err) {
      msgEl.textContent = `Lỗi: ${err.message}`;
    }
  });

  step2Btn.addEventListener("click", async () => {
    if (!step2Params) return;
    msgEl.textContent = "Đang xác nhận bước 2...";
    try {
      const rStep2 = await fetch(
        `${API_BASE}/api/v1/key/step?session_id=${encodeURIComponent(step2Params.session_id)}&token=${encodeURIComponent(step2Params.token)}`
      );
      const dStep2 = await rStep2.json();
      if (!rStep2.ok) throw new Error(dStep2.detail || "Step 2 failed");

      keyEl.textContent = dStep2.key;
      resultBox.classList.remove("hidden");
      msgEl.textContent = "Cấp key thành công!";
    } catch (err) {
      msgEl.textContent = `Lỗi: ${err.message}`;
    }
  });

  copyBtn.addEventListener("click", async () => {
    await navigator.clipboard.writeText(keyEl.textContent);
    msgEl.textContent = "Đã sao chép key vào clipboard.";
  });
}

loadStatus();
setupGetKey();
