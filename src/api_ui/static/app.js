/* ==========================================================================
   AquaVerify AI — Group 56 | Client Console Controller
   ========================================================================== */

(() => {
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const sessionInput = document.getElementById("session-id-input");
  const sendBtn = document.getElementById("send-btn");
  const chatLog = document.getElementById("chat-log");
  const chatError = document.getElementById("chat-error");
  const contextPill = document.getElementById("active-context-pill");
  const samplesTbody = document.getElementById("samples-tbody");
  const reviewList = document.getElementById("review-list");

  function statusClassFor(status) {
    switch (status) {
      case "SUCCESS":
        return "status-success";
      case "SIMULATED":
        return "status-simulated";
      case "FAILED":
        return "status-failed";
      case "PENDING_APPROVAL":
        return "status-pending";
      default:
        return "status-info";
    }
  }

  function appendMessage(role, headerText, statusBadge, bodyText) {
    const article = document.createElement("article");
    article.className = `msg ${role === "user" ? "msg-user" : "msg-assistant"}`;

    const meta = document.createElement("div");
    meta.className = "msg-meta";

    const strong = document.createElement("strong");
    strong.textContent = headerText;
    meta.appendChild(strong);

    if (statusBadge) {
      const span = document.createElement("span");
      span.className = `status-tag ${statusClassFor(statusBadge)}`;
      span.textContent = statusBadge;
      meta.appendChild(span);
    }

    const pre = document.createElement("pre");
    pre.className = "msg-body";
    pre.textContent = bodyText;

    article.appendChild(meta);
    article.appendChild(pre);
    chatLog.appendChild(article);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function clearFieldError() {
    chatInput.setCustomValidity("");
    chatInput.removeAttribute("aria-invalid");
    chatError.textContent = "";
  }

  function validateMessageField() {
    if (!chatInput.value.trim()) {
      const msg = "Please enter a query or laboratory reading before sending.";
      chatInput.setCustomValidity(msg);
      chatInput.setAttribute("aria-invalid", "true");
      chatError.textContent = msg;
      return false;
    }
    clearFieldError();
    return true;
  }

  chatInput.addEventListener("input", () => {
    if (chatInput.value.trim()) {
      clearFieldError();
    }
  });

  chatInput.addEventListener("blur", () => {
    if (chatInput.dataset.touched === "true") {
      validateMessageField();
    }
  });

  chatInput.addEventListener("change", () => {
    chatInput.dataset.touched = "true";
  });

  // IME-safe Enter-to-submit with keyCode 229 Safari fallback
  chatInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (event.isComposing || event.keyCode === 229) {
        return;
      }
      chatForm.requestSubmit();
    }
  });

  async function refreshRegistry() {
    try {
      const [samplesResp, reviewsResp, healthResp] = await Promise.all([
        fetch("/api/v1/samples"),
        fetch("/api/v1/reviews"),
        fetch("/api/v1/health"),
      ]);
      const samplesData = await samplesResp.json();
      const reviewsData = await reviewsResp.json();
      const healthData = await healthResp.json();

      const breakdown = (healthData.summary && healthData.summary.status_breakdown) || {};
      const validatedCount = breakdown.VALIDATED || 0;
      const flaggedCount =
        (breakdown.FLAGGED_OUT_OF_RANGE || 0) +
        (breakdown.FLAGGED_MISMATCH || 0) +
        (breakdown.QUARANTINED_PENDING_REVIEW || 0);

      document.getElementById("kpi-total").textContent = String(samplesData.count || 0);
      document.getElementById("kpi-validated").textContent = String(validatedCount);
      document.getElementById("kpi-flagged").textContent = String(flaggedCount);
      document.getElementById("kpi-reviews").textContent = String(
        (healthData.summary && healthData.summary.pending_supervisor_reviews) || 0
      );

      samplesTbody.replaceChildren();
      for (const s of samplesData.samples || []) {
        const tr = document.createElement("tr");

        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = s.sample_id;
        tr.appendChild(th);

        const tdStation = document.createElement("td");
        tdStation.textContent = s.station_id;
        tr.appendChild(tdStation);

        const tdCol = document.createElement("td");
        tdCol.textContent = s.collection_time;
        tr.appendChild(tdCol);

        const tdPres = document.createElement("td");
        tdPres.textContent = s.preserved_properly ? "Yes (4C)" : "No (Depleted)";
        tr.appendChild(tdPres);

        const tdLab = document.createElement("td");
        tdLab.textContent = s.lab_result_count > 0 ? `Yes (${s.lab_result_count})` : "Pending";
        tr.appendChild(tdLab);

        const tdStatus = document.createElement("td");
        tdStatus.textContent = s.validation_status;
        tr.appendChild(tdStatus);

        samplesTbody.appendChild(tr);
      }

      reviewList.replaceChildren();
      const reviews = reviewsData.reviews || [];
      if (reviews.length === 0) {
        const li = document.createElement("li");
        li.textContent = "No active review escalations queued yet.";
        reviewList.appendChild(li);
      } else {
        for (const r of reviews) {
          const li = document.createElement("li");
          li.textContent = `Ticket #${r.review_id} · ${r.sample_id} [${r.approval_status}] — ${r.reason}`;
          reviewList.appendChild(li);
        }
      }
    } catch (err) {
      appendMessage("assistant", "System Notice", "FAILED", `Registry refresh error: ${err.message}`);
    }
  }

  chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    chatInput.dataset.touched = "true";

    if (!sessionInput.value.trim()) {
      sessionInput.focus();
      return;
    }
    if (!validateMessageField()) {
      chatInput.focus();
      return;
    }

    const messageText = chatInput.value.trim();
    const sessionId = sessionInput.value.trim();
    appendMessage("user", `Operator (${sessionId})`, null, messageText);

    sendBtn.disabled = true;
    chatInput.value = "";
    clearFieldError();

    try {
      const resp = await fetch("/api/v1/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: messageText }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        appendMessage(
          "assistant",
          "AquaVerify AI",
          "FAILED",
          `HTTP ${resp.status}: ${data.detail || "Unexpected server error"}`
        );
      } else {
        appendMessage(
          "assistant",
          `AquaVerify AI · Turn #${data.turn_index} · Intent: ${data.detected_intent} (${data.intent_confidence})`,
          data.execution_status,
          data.response_text
        );
        contextPill.textContent = `Active Sample: ${data.active_sample_id || "None"}`;
        await refreshRegistry();
      }
    } catch (err) {
      appendMessage("assistant", "AquaVerify AI", "FAILED", `Network error: ${err.message}`);
    } finally {
      sendBtn.disabled = false;
      chatInput.focus();
    }
  });

  document.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      chatInput.value = btn.dataset.prompt || "";
      clearFieldError();
      chatForm.requestSubmit();
    });
  });

  document.getElementById("new-session-btn").addEventListener("click", () => {
    const suffix = Math.random().toString(36).slice(2, 7);
    sessionInput.value = `group56-${suffix}`;
    contextPill.textContent = "Active Sample: None";
    appendMessage("assistant", "Session Manager", "INFO", `Switched to fresh multi-turn session '${sessionInput.value}'.`);
  });

  document.getElementById("refresh-btn").addEventListener("click", () => {
    refreshRegistry();
  });

  document.getElementById("reset-seed-btn").addEventListener("click", async () => {
    const resp = await fetch("/api/v1/admin/reset-seed", { method: "POST" });
    const data = await resp.json();
    appendMessage("assistant", "Database Seed Controller", data.execution_status || "SUCCESS", data.message);
    contextPill.textContent = "Active Sample: None";
    await refreshRegistry();
  });

  refreshRegistry();
})();
