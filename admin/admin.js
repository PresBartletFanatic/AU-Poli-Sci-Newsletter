(function () {
  "use strict";

  const loginScreen = document.getElementById("login-screen");
  const editorScreen = document.getElementById("editor-screen");
  const passwordInput = document.getElementById("password-input");
  const loginBtn = document.getElementById("login-btn");
  const loginError = document.getElementById("login-error");
  const logoutBtn = document.getElementById("logout-btn");
  const issueSelect = document.getElementById("issue-select");
  const form = document.getElementById("issue-form");
  const publishBtn = document.getElementById("publish-btn");
  const publishStatus = document.getElementById("publish-status");

  const briefsList = document.getElementById("briefs-list");
  const sourcesList = document.getElementById("sources-list");

  const tabButtons = document.querySelectorAll(".tab-btn");
  tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.hidden = panel.id !== btn.dataset.tab;
      });
    });
  });

  const siteForm = document.getElementById("site-form");
  const sitePublishBtn = document.getElementById("site-publish-btn");
  const sitePublishStatus = document.getElementById("site-publish-status");
  const SITE_FIELDS = [
    "mission",
    "president",
    "vicePresident",
    "treasurer",
    "secretary",
    "facultyAdvisor1",
    "facultyAdvisor2",
    "facultyAdvisor3",
    "email",
    "meetingWhen",
    "meetingWhere",
    "instagram",
    "heroLede",
    "coversText",
    "involvedIntro",
  ];

  async function loadSiteData() {
    const res = await fetch("/admin/api/site");
    const data = await res.json();
    for (const key of SITE_FIELDS) {
      const el = document.getElementById(`s-${key}`);
      if (el) el.value = data[key] || "";
    }
  }

  siteForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    sitePublishStatus.textContent = "Publishing…";
    sitePublishStatus.className = "";
    sitePublishBtn.disabled = true;

    const payload = { password: getPassword() };
    for (const key of SITE_FIELDS) {
      payload[key] = document.getElementById(`s-${key}`).value;
    }

    try {
      const res = await fetch("/admin/api/publish-site", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      sitePublishBtn.disabled = false;
      if (data.ok) {
        sitePublishStatus.textContent = "Published. Review it, then commit with git.";
        sitePublishStatus.className = "ok";
      } else if (res.status === 401) {
        showLogin("Session expired — log in again.");
      } else {
        sitePublishStatus.textContent = `Error: ${data.error}`;
        sitePublishStatus.className = "err";
      }
    } catch (err) {
      sitePublishBtn.disabled = false;
      sitePublishStatus.textContent = `Request failed: ${err.message}`;
      sitePublishStatus.className = "err";
    }
  });

  function getPassword() {
    return sessionStorage.getItem("admin-password") || "";
  }

  async function verifyPassword(pw) {
    const res = await fetch("/admin/api/verify", {
      headers: { "X-Admin-Password": pw },
    });
    const data = await res.json();
    return !!data.ok;
  }

  async function showEditor() {
    loginScreen.hidden = true;
    editorScreen.hidden = false;
    await loadIssueList();
    await loadSiteData();
  }

  function showLogin(message) {
    sessionStorage.removeItem("admin-password");
    editorScreen.hidden = true;
    loginScreen.hidden = false;
    if (message) {
      loginError.textContent = message;
      loginError.hidden = false;
    }
  }

  loginBtn.addEventListener("click", async () => {
    const pw = passwordInput.value;
    loginError.hidden = true;
    const ok = await verifyPassword(pw);
    if (ok) {
      sessionStorage.setItem("admin-password", pw);
      showEditor();
    } else {
      loginError.textContent = "Wrong password.";
      loginError.hidden = false;
    }
  });

  passwordInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") loginBtn.click();
  });

  logoutBtn.addEventListener("click", () => showLogin());

  (async function init() {
    const pw = getPassword();
    if (pw && (await verifyPassword(pw))) {
      showEditor();
    }
  })();

  async function loadIssueList() {
    const res = await fetch("/admin/api/issues");
    const issues = await res.json();
    issueSelect.innerHTML = '<option value="__new__">+ New issue</option>';
    for (const issue of issues) {
      const opt = document.createElement("option");
      opt.value = issue.id;
      opt.textContent = `Issue ${issue.issueNumber} — ${issue.title} (${issue.status})`;
      issueSelect.appendChild(opt);
    }
    const nextNumber = issues.reduce((max, i) => Math.max(max, i.issueNumber), 0) + 1;
    issueSelect.dataset.nextNumber = String(nextNumber);
    resetFormForNew(nextNumber);
  }

  issueSelect.addEventListener("change", async () => {
    if (issueSelect.value === "__new__") {
      resetFormForNew(Number(issueSelect.dataset.nextNumber || 1));
      return;
    }
    const res = await fetch(`/admin/api/issues/${issueSelect.value}`);
    const data = await res.json();
    populateForm(data);
  });

  function resetFormForNew(nextNumber) {
    form.reset();
    document.getElementById("f-issueNumber").value = nextNumber;
    document.getElementById("f-status").value = "draft";
    setPreview("hero-preview", null);
    setPreview("secondary-preview", null);
    briefsList.innerHTML = "";
    sourcesList.innerHTML = "";
    addBriefRow();
    addSourceRow();
    form.dataset.id = `issue-${String(nextNumber).padStart(2, "0")}`;
  }

  function populateForm(data) {
    form.dataset.id = data.id;
    document.getElementById("f-issueNumber").value = data.issueNumber;
    document.getElementById("f-status").value = data.status || "draft";
    document.getElementById("f-title").value = data.title || "";
    document.getElementById("f-byline").value = data.byline || "";
    document.getElementById("f-date").value = data.date || "";
    document.getElementById("f-dateShort").value = data.dateShort || "";
    document.getElementById("f-dek").value = data.dek || "";
    document.getElementById("f-teaser").value = data.teaser || "";
    document.getElementById("f-body").value = (data.body || []).join("\n\n");
    document.getElementById("f-draftNote").value = data.draftNote || "";
    document.getElementById("f-heroImageAlt").value = (data.heroImage && data.heroImage.alt) || "";
    document.getElementById("f-removeHeroImage").checked = false;
    setPreview("hero-preview", data.heroImage ? `../${data.heroImage.src}` : null);

    const secondary = data.secondary || {};
    document.getElementById("f-secondaryEyebrow").value = secondary.eyebrow || "";
    document.getElementById("f-secondaryHeadline").value = secondary.headline || "";
    document.getElementById("f-secondaryBody").value = (secondary.body || []).join("\n\n");
    document.getElementById("f-secondaryImageAlt").value = (secondary.image && secondary.image.alt) || "";
    document.getElementById("f-removeSecondaryImage").checked = false;
    setPreview("secondary-preview", secondary.image ? `../${secondary.image.src}` : null);

    briefsList.innerHTML = "";
    (data.briefs || []).forEach((b) => addBriefRow(b));
    if (!(data.briefs || []).length) addBriefRow();

    sourcesList.innerHTML = "";
    (data.sources || []).forEach((s) => addSourceRow(s));
    if (!(data.sources || []).length) addSourceRow();
  }

  function setPreview(id, src) {
    const img = document.getElementById(id);
    if (src) {
      img.src = src;
      img.hidden = false;
    } else {
      img.removeAttribute("src");
      img.hidden = true;
    }
  }

  function addBriefRow(brief) {
    const row = document.createElement("div");
    row.className = "repeat-row";
    row.innerHTML = `
      <input type="text" class="brief-label" placeholder="Label, e.g. California">
      <textarea class="brief-text" rows="2" placeholder="Brief text"></textarea>
      <button type="button" class="remove-row" aria-label="Remove brief">&times;</button>
    `;
    row.querySelector(".brief-label").value = (brief && brief.label) || "";
    row.querySelector(".brief-text").value = (brief && brief.text) || "";
    row.querySelector(".remove-row").addEventListener("click", () => row.remove());
    briefsList.appendChild(row);
  }

  function addSourceRow(source) {
    const row = document.createElement("div");
    row.className = "repeat-row";
    row.innerHTML = `
      <input type="text" class="source-label" placeholder="Label, e.g. Axios — headline">
      <input type="text" class="source-url" placeholder="https://...">
      <button type="button" class="remove-row" aria-label="Remove source">&times;</button>
    `;
    row.querySelector(".source-label").value = (source && source.label) || "";
    row.querySelector(".source-url").value = (source && source.url) || "";
    row.querySelector(".remove-row").addEventListener("click", () => row.remove());
    sourcesList.appendChild(row);
  }

  document.getElementById("add-brief").addEventListener("click", () => addBriefRow());
  document.getElementById("add-source").addEventListener("click", () => addSourceRow());

  function previewFileInput(inputId, previewId) {
    const input = document.getElementById(inputId);
    input.addEventListener("change", () => {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => setPreview(previewId, reader.result);
      reader.readAsDataURL(file);
    });
  }
  previewFileInput("f-heroImage", "hero-preview");
  previewFileInput("f-secondaryImage", "secondary-preview");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    publishStatus.textContent = "Publishing…";
    publishStatus.className = "";
    publishBtn.disabled = true;

    const briefs = Array.from(briefsList.querySelectorAll(".repeat-row"))
      .map((row) => ({
        label: row.querySelector(".brief-label").value.trim(),
        text: row.querySelector(".brief-text").value.trim(),
      }))
      .filter((b) => b.label || b.text);

    const sources = Array.from(sourcesList.querySelectorAll(".repeat-row"))
      .map((row) => ({
        label: row.querySelector(".source-label").value.trim(),
        url: row.querySelector(".source-url").value.trim(),
      }))
      .filter((s) => s.label || s.url);

    const fd = new FormData();
    fd.append("password", getPassword());
    fd.append("id", form.dataset.id);
    fd.append("issueNumber", document.getElementById("f-issueNumber").value);
    fd.append("status", document.getElementById("f-status").value);
    fd.append("title", document.getElementById("f-title").value);
    fd.append("byline", document.getElementById("f-byline").value);
    fd.append("date", document.getElementById("f-date").value);
    fd.append("dateShort", document.getElementById("f-dateShort").value);
    fd.append("dek", document.getElementById("f-dek").value);
    fd.append("teaser", document.getElementById("f-teaser").value);
    fd.append("body", document.getElementById("f-body").value);
    fd.append("draftNote", document.getElementById("f-draftNote").value);
    fd.append("secondaryEyebrow", document.getElementById("f-secondaryEyebrow").value);
    fd.append("secondaryHeadline", document.getElementById("f-secondaryHeadline").value);
    fd.append("secondaryBody", document.getElementById("f-secondaryBody").value);
    fd.append("heroImageAlt", document.getElementById("f-heroImageAlt").value);
    fd.append("secondaryImageAlt", document.getElementById("f-secondaryImageAlt").value);
    fd.append("removeHeroImage", document.getElementById("f-removeHeroImage").checked ? "1" : "0");
    fd.append("removeSecondaryImage", document.getElementById("f-removeSecondaryImage").checked ? "1" : "0");
    fd.append("briefsJson", JSON.stringify(briefs));
    fd.append("sourcesJson", JSON.stringify(sources));

    const heroFile = document.getElementById("f-heroImage").files[0];
    if (heroFile) fd.append("heroImage", heroFile);
    const secondaryFile = document.getElementById("f-secondaryImage").files[0];
    if (secondaryFile) fd.append("secondaryImage", secondaryFile);

    try {
      const res = await fetch("/admin/api/publish", { method: "POST", body: fd });
      const data = await res.json();
      publishBtn.disabled = false;
      if (data.ok) {
        publishStatus.textContent = `Published ${data.id}. Review it, then commit with git.`;
        publishStatus.className = "ok";
        await loadIssueList();
      } else if (res.status === 401) {
        showLogin("Session expired — log in again.");
      } else {
        publishStatus.textContent = `Error: ${data.error}`;
        publishStatus.className = "err";
      }
    } catch (err) {
      publishBtn.disabled = false;
      publishStatus.textContent = `Request failed: ${err.message}`;
      publishStatus.className = "err";
    }
  });
})();
