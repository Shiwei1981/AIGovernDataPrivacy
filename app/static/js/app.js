// Website bootstrap logic.

(function () {
  const globalBanner = document.getElementById("global-banner");
  const currentUser = document.getElementById("current-user");
  const sessionStatus = document.getElementById("session-status");
  const sessionNote = document.getElementById("session-note");
  const loginButton = document.getElementById("login-button");
  const logoutButton = document.getElementById("logout-button");
  const policyRowsBody = document.getElementById("policy-rows");
  const policySortButtons = document.querySelectorAll("[data-policy-sort-key]");
  let currentPolicyRows = [];
  let currentPolicySort = { key: null, direction: null };

  function setBanner(message, level) {
    const normalizedLevel = level === "success" ? "success" : level === "info" ? "info" : "warning";
    if (!message) {
      globalBanner.textContent = "";
      globalBanner.className = "banner hidden";
      return;
    }
    globalBanner.textContent = message;
    globalBanner.className = "banner " + normalizedLevel;
  }

  function setMetricValue(elementId, value) {
    const target = document.getElementById(elementId);
    if (!target) {
      return;
    }
    target.textContent = value;
  }

  function setSessionState(userText, statusText, noteText) {
    currentUser.textContent = userText;
    if (sessionStatus) {
      sessionStatus.textContent = statusText;
    }
    if (sessionNote) {
      sessionNote.textContent = noteText;
    }
  }

  function updateMetrics(payload) {
    const classifications = payload ? payload.classifications.length : "--";
    const groups = payload ? payload.entraGroupNames.length : "--";
    const visibilityCodes = payload ? payload.visibilityCodes.length : "--";
    const policyRows = payload ? payload.policyRows.length : "--";

    setMetricValue("metric-classifications", classifications);
    setMetricValue("metric-groups", groups);
    setMetricValue("metric-visibility", visibilityCodes);
    setMetricValue("metric-policies", policyRows);

    setMetricValue("badge-classifications", payload ? payload.classifications.length : "0");
    setMetricValue("badge-groups", payload ? payload.entraGroupNames.length : "0");
    setMetricValue("badge-visibility", payload ? payload.visibilityCodes.length : "0");
    setMetricValue("badge-policies", payload ? payload.policyRows.length + " rows" : "0 rows");
  }

  function renderSimpleList(elementId, values, propertyName, emptyText) {
    const target = document.getElementById(elementId);
    target.innerHTML = "";
    if (!values.length) {
      const li = document.createElement("li");
      li.className = "list-group-item empty-state-item";
      li.textContent = emptyText;
      target.appendChild(li);
      return;
    }
    values.forEach((item) => {
      const li = document.createElement("li");
      li.className = "list-group-item";
      li.textContent = item[propertyName];
      target.appendChild(li);
    });
  }

  function populateSelect(elementId, values, propertyName) {
    const select = document.getElementById(elementId);
    const placeholder = select.options[0];
    select.innerHTML = "";
    select.appendChild(placeholder);
    values.forEach((item) => {
      const option = document.createElement("option");
      option.value = item[propertyName];
      option.textContent = item[propertyName];
      select.appendChild(option);
    });
  }

  function getSortedPolicyRows() {
    const rows = currentPolicyRows.slice();
    if (!currentPolicySort.key || !currentPolicySort.direction) {
      return rows;
    }
    const sortDirection = currentPolicySort.direction === "desc" ? -1 : 1;
    return rows.sort((left, right) => {
      const leftValue = String(left[currentPolicySort.key] || "");
      const rightValue = String(right[currentPolicySort.key] || "");
      return leftValue.localeCompare(rightValue, undefined, { sensitivity: "base" }) * sortDirection;
    });
  }

  function refreshPolicySortButtons() {
    policySortButtons.forEach((button) => {
      const isActive =
        button.dataset.policySortKey === currentPolicySort.key &&
        button.dataset.policySortDirection === currentPolicySort.direction;
      button.classList.toggle("sort-button-active", isActive);
      button.setAttribute("aria-pressed", isActive ? "true" : "false");
    });
  }

  function drawPolicyRows() {
    policyRowsBody.innerHTML = "";
    const rows = getSortedPolicyRows();
    if (!rows.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 3;
      td.className = "empty-table-cell";
      td.textContent = "No policy rows are currently available.";
      tr.appendChild(td);
      policyRowsBody.appendChild(tr);
      setMetricValue("badge-policies", "0 rows");
      return;
    }

    setMetricValue("badge-policies", rows.length + " rows");
    rows.forEach((row) => {
      const tr = document.createElement("tr");
      ["classification", "entraGroupName", "visibilityCode"].forEach((key) => {
        const td = document.createElement("td");
        td.textContent = row[key];
        tr.appendChild(td);
      });
      policyRowsBody.appendChild(tr);
    });
  }

  window.renderPolicyRows = function (rows) {
    currentPolicyRows = Array.isArray(rows) ? rows.slice() : [];
    drawPolicyRows();
  };

  async function loadSession() {
    const response = await fetch("/api/web/session", { headers: { Accept: "application/json" } });
    const payload = await response.json();
    if (!response.ok) {
      if (payload.failureCode === "AUTH_REQUIRED" || payload.failureCode === "AUTH_SESSION_INVALID") {
        setSessionState(
          "Not signed in.",
          "Authentication required",
          "Sign in with your company account to review or update visibility policy."
        );
        setBanner(payload.failureMessage || "Session expired or login is required.", "warning");
        return null;
      }
      setSessionState(
        "Session unavailable.",
        "Attention needed",
        "Review the warning above before continuing with policy review."
      );
      setBanner(payload.failureMessage || "Unable to load session.", "warning");
      return null;
    }
    setSessionState(
      payload.userPrincipalName + " (" + payload.authSource + ")",
      payload.authSource === "mock" ? "Test session active" : "Company session active",
      "Reference data and policy controls are now available for review and controlled updates."
    );
    return payload;
  }

  async function loadBootstrap() {
    const response = await fetch("/api/web/bootstrap", { headers: { Accept: "application/json" } });
    const payload = await response.json();
    if (!response.ok) {
      updateMetrics(null);
      setBanner(payload.failureMessage || "Failed to load bootstrap data.", "warning");
      return null;
    }
    setBanner("", "");
    renderSimpleList(
      "classification-list",
      payload.classifications,
      "classification",
      "No classifications are currently available."
    );
    renderSimpleList(
      "group-list",
      payload.entraGroupNames,
      "entraGroupName",
      "No Entra groups are currently available."
    );
    renderSimpleList(
      "visibility-list",
      payload.visibilityCodes,
      "visibilityCode",
      "No visibility codes are currently available."
    );
    populateSelect("classification-select", payload.classifications, "classification");
    populateSelect("group-select", payload.entraGroupNames, "entraGroupName");
    populateSelect("visibility-select", payload.visibilityCodes, "visibilityCode");
    window.renderPolicyRows(payload.policyRows || []);
    updateMetrics(payload);
    return payload;
  }

  async function initialize() {
    const session = await loadSession();
    if (!session) {
      return;
    }
    await loadBootstrap();
    if (window.policyEditor) {
      window.policyEditor.initialize({ currentVisibility: "" });
    }
  }

  loginButton.addEventListener("click", function () {
    window.location.href = "/auth/login";
  });

  logoutButton.addEventListener("click", async function () {
    await fetch("/auth/logout");
    window.location.reload();
  });

  policySortButtons.forEach((button) => {
    button.addEventListener("click", function () {
      currentPolicySort = {
        key: this.dataset.policySortKey || null,
        direction: this.dataset.policySortDirection || null,
      };
      refreshPolicySortButtons();
      drawPolicyRows();
    });
  });

  refreshPolicySortButtons();
  initialize();
})();
