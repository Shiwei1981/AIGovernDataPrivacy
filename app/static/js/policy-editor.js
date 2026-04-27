// Policy editor helpers.

(function () {
  function setBanner(element, message, level) {
    const normalizedLevel = level === "success" ? "success" : level === "info" ? "info" : "warning";
    if (!element) {
      return;
    }
    if (!message) {
      element.textContent = "";
      element.className = "banner hidden";
      return;
    }
    element.textContent = message;
    element.className = "banner " + normalizedLevel;
  }

  function getValue(select) {
    return select ? select.value : "";
  }

  function setSummary(element, message, tone) {
    if (!element) {
      return;
    }
    element.textContent = message;
    element.className = "selection-summary" + (tone ? " selection-summary--" + tone : "");
  }

  window.policyEditor = {
    initialize(formState) {
      const classificationSelect = document.getElementById("classification-select");
      const groupSelect = document.getElementById("group-select");
      const visibilitySelect = document.getElementById("visibility-select");
      const submitButton = document.getElementById("policy-submit");
      const banner = document.getElementById("policy-banner");
      const summary = document.getElementById("policy-current-summary");
      const submitHint = document.getElementById("policy-submit-hint");
      const defaultSubmitLabel = submitButton.textContent.trim();

      const refreshSubmitState = function () {
        submitButton.disabled =
          !formState.currentVisibility ||
          !getValue(classificationSelect) ||
          !getValue(groupSelect) ||
          getValue(visibilitySelect) === formState.currentVisibility;
        if (!submitHint) {
          return;
        }
        if (!getValue(classificationSelect) || !getValue(groupSelect)) {
          submitHint.textContent = "Select a classification and an Entra group to load the current mapping.";
          return;
        }
        if (!formState.currentVisibility) {
          submitHint.textContent = "Current mapped visibility is still loading or unavailable for this pair.";
          return;
        }
        if (getValue(visibilitySelect) === formState.currentVisibility) {
          submitHint.textContent = "Choose a different visibility code to enable submission.";
          return;
        }
        submitHint.textContent = "Ready to submit the updated visibility code for the selected pair.";
      };

      const loadCurrentPolicy = async function () {
        setBanner(banner, "", "");
        formState.currentVisibility = "";
        refreshSubmitState();
        if (!getValue(classificationSelect) || !getValue(groupSelect)) {
          visibilitySelect.value = "";
          setSummary(
            summary,
            "Select a classification and an Entra group to load the current mapped visibility code.",
            "info"
          );
          return;
        }
        setSummary(summary, "Loading the current mapped visibility code for the selected pair...", "info");
        const query = new URLSearchParams({
          classification: getValue(classificationSelect),
          entraGroupName: getValue(groupSelect),
        });
        const response = await fetch("/api/web/policy/current?" + query.toString(), {
          headers: { Accept: "application/json" },
        });
        const payload = await response.json();
        if (!response.ok) {
          visibilitySelect.value = "";
          setBanner(banner, payload.failureMessage || "Failed to load current policy.", "warning");
          setSummary(
            summary,
            "The current mapped visibility code could not be loaded for the selected pair.",
            "warning"
          );
          return;
        }
        const optionExists = Array.from(visibilitySelect.options).some(
          (option) => option.value === payload.visibilityCode
        );
        if (!optionExists) {
          visibilitySelect.value = "";
          setBanner(
            banner,
            "Current visibility code is missing from available options.",
            "warning"
          );
          setSummary(
            summary,
            "The current mapped visibility code is missing from the available options and cannot be submitted.",
            "warning"
          );
          return;
        }
        visibilitySelect.value = payload.visibilityCode;
        formState.currentVisibility = payload.visibilityCode;
        setSummary(
          summary,
          "Current mapped visibility code: " + payload.visibilityCode + ". Change it only when an update is required.",
          "success"
        );
        refreshSubmitState();
      };

      classificationSelect.addEventListener("change", loadCurrentPolicy);
      groupSelect.addEventListener("change", loadCurrentPolicy);
      visibilitySelect.addEventListener("change", refreshSubmitState);

      document.getElementById("policy-form").addEventListener("submit", async function (event) {
        event.preventDefault();
        refreshSubmitState();
        if (submitButton.disabled) {
          return;
        }
        submitButton.textContent = "Saving...";
        submitButton.disabled = true;
        const response = await fetch("/api/web/policy", {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            classification: getValue(classificationSelect),
            entraGroupName: getValue(groupSelect),
            visibilityCode: getValue(visibilitySelect),
          }),
        });
        const payload = await response.json();
        if (!response.ok) {
          submitButton.textContent = defaultSubmitLabel;
          setBanner(banner, payload.failureMessage || "Failed to update policy.", "warning");
          setSummary(
            summary,
            "The visibility policy update failed. Review the warning above before trying again.",
            "warning"
          );
          refreshSubmitState();
          return;
        }
        formState.currentVisibility = getValue(visibilitySelect);
        submitButton.textContent = defaultSubmitLabel;
        refreshSubmitState();
        setBanner(banner, payload.message || "Policy updated.", "success");
        setSummary(
          summary,
          "Current mapped visibility code updated to " +
            formState.currentVisibility +
            ". The policy table below has been refreshed.",
          "success"
        );
        if (window.renderPolicyRows) {
          window.renderPolicyRows(payload.policyRows || []);
        }
      });

      setSummary(
        summary,
        "Select a classification and an Entra group to load the current mapped visibility code.",
        "info"
      );
      refreshSubmitState();
    },
  };
})();
