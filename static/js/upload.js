/* Upload page controller: drag-and-drop, file removal, settings, loading overlay */

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("analyze-form");
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const fileListSection = document.getElementById("file-list-section");
  const fileListEl = document.getElementById("file-list");
  const fileCountEl = document.getElementById("file-count");
  const typeSummaryEl = document.getElementById("type-summary");
  const unsupportedWarningsEl = document.getElementById("unsupported-warnings");
  const clearFilesBtn = document.getElementById("clear-files-btn");
  const runBtn = document.getElementById("run-btn");

  const templateInput = document.getElementById("template-input");
  const templateBrowseBtn = document.getElementById("template-browse-btn");
  const templateClearBtn = document.getElementById("template-clear-btn");
  const templateLabel = document.getElementById("template-label");

  const thresholdSlider = document.getElementById("threshold-slider");
  const thresholdVal = document.getElementById("threshold-val");
  const kInput = document.getElementById("k-input");
  const kDec = document.getElementById("k-dec");
  const kInc = document.getElementById("k-inc");
  const kTextInput = document.getElementById("k-text-input");
  const kTextDec = document.getElementById("k-text-dec");
  const kTextInc = document.getElementById("k-text-inc");

  const EXT_GROUPS = {
    ".py": "Python",
    ".ipynb": "Python",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".c": "C",
    ".h": "C",
    ".java": "Java",
    ".js": "JavaScript",
    ".txt": "Text",
    ".docx": "Text",
    ".zip": "ZIP",
  };

  function getExtension(filename) {
    const idx = filename.lastIndexOf(".");
    return idx >= 0 ? filename.slice(idx).toLowerCase() : "";
  }

  function unsupportedReason(filename) {
    const ext = getExtension(filename);
    if (ext === ".pdf") return "PDF is not supported yet";
    if (ext === ".doc") return "Legacy .doc binary format is not supported (convert to .docx or .txt)";
    if ([".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"].includes(ext)) {
      return "Images and OCR are not supported";
    }
    return `Unsupported file type (${ext || "no extension"})`;
  }

  const overlay = document.getElementById("loading-overlay");
  const overlayPct = document.getElementById("overlay-pct");
  const overlayBar = document.getElementById("overlay-bar");
  const overlaySteps = document.querySelectorAll("#overlay-steps .step-item");

  let selectedFiles = [];

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  function syncInputFiles() {
    const dt = new DataTransfer();
    selectedFiles.forEach((f) => dt.items.add(f));
    fileInput.files = dt.files;
  }

  function renderFileList() {
    fileListEl.textContent = "";
    typeSummaryEl.textContent = "";
    unsupportedWarningsEl.textContent = "";

    if (selectedFiles.length === 0) {
      fileCountEl.textContent = "0";
      fileListSection.style.display = "none";
      unsupportedWarningsEl.style.display = "none";
      runBtn.disabled = true;
      return;
    }

    fileListSection.style.display = "block";

    const counts = {};
    let supportedCount = 0;
    let hasZip = false;
    const unsupportedMsgs = [];

    selectedFiles.forEach((file) => {
      const ext = getExtension(file.name);
      const grp = EXT_GROUPS[ext];
      if (!grp) {
        unsupportedMsgs.push(`${file.name}: ${unsupportedReason(file.name)} (will be skipped)`);
      } else {
        supportedCount += 1;
        if (ext === ".zip") hasZip = true;
        counts[grp] = (counts[grp] || 0) + 1;
      }
    });

    fileCountEl.textContent = String(supportedCount);
    Object.entries(counts).forEach(([grp, count]) => {
      const chip = document.createElement("span");
      chip.className = "badge badge-lang";
      chip.textContent = `${count} ${grp}`;
      typeSummaryEl.appendChild(chip);
    });

    if (unsupportedMsgs.length > 0) {
      unsupportedWarningsEl.style.display = "flex";
      unsupportedMsgs.forEach((msg) => {
        const wChip = document.createElement("span");
        wChip.className = "warning-chip";
        wChip.textContent = msg;
        unsupportedWarningsEl.appendChild(wChip);
      });
    } else {
      unsupportedWarningsEl.style.display = "none";
    }

    runBtn.disabled = !(supportedCount >= 2 || hasZip);

    selectedFiles.forEach((file, idx) => {
      const ext = getExtension(file.name);
      const grp = EXT_GROUPS[ext];
      const row = document.createElement("div");
      row.className = "file-row";

      const leftWrap = document.createElement("div");
      leftWrap.style.cssText = "display:flex;align-items:center;gap:8px;min-width:0;";

      const nameSpan = document.createElement("span");
      nameSpan.className = "mono";
      nameSpan.textContent = file.name;
      leftWrap.appendChild(nameSpan);

      const typeBadge = document.createElement("span");
      typeBadge.className = grp ? "badge badge-lang" : "badge badge-medium";
      typeBadge.textContent = grp || "Skipped";
      leftWrap.appendChild(typeBadge);

      const meta = document.createElement("div");
      meta.className = "file-row-meta";

      const sizeSpan = document.createElement("span");
      sizeSpan.textContent = formatSize(file.size);

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn btn-ghost btn-sm";
      removeBtn.textContent = "Remove";
      removeBtn.addEventListener("click", () => {
        selectedFiles.splice(idx, 1);
        syncInputFiles();
        renderFileList();
      });

      meta.appendChild(sizeSpan);
      meta.appendChild(removeBtn);
      row.appendChild(leftWrap);
      row.appendChild(meta);
      fileListEl.appendChild(row);
    });
  }

  function addFiles(fileCollection) {
    const existingKeys = new Set(selectedFiles.map((f) => `${f.name}:${f.size}`));
    for (const file of fileCollection) {
      const key = `${file.name}:${file.size}`;
      if (!existingKeys.has(key)) {
        selectedFiles.push(file);
        existingKeys.add(key);
      }
    }
    syncInputFiles();
    renderFileList();
  }

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer && e.dataTransfer.files) {
      addFiles(e.dataTransfer.files);
    }
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files) {
      addFiles(fileInput.files);
    }
  });

  clearFilesBtn.addEventListener("click", () => {
    selectedFiles = [];
    syncInputFiles();
    renderFileList();
  });

  templateBrowseBtn.addEventListener("click", () => templateInput.click());
  templateInput.addEventListener("change", () => {
    if (templateInput.files && templateInput.files.length > 0) {
      templateLabel.textContent = `Selected template: ${templateInput.files[0].name}`;
      templateClearBtn.style.display = "inline-flex";
    }
  });
  templateClearBtn.addEventListener("click", () => {
    templateInput.value = "";
    templateLabel.textContent = "Upload starter code given to students so it is excluded from matching.";
    templateClearBtn.style.display = "none";
  });

  thresholdSlider.addEventListener("input", () => {
    thresholdVal.textContent = thresholdSlider.value;
  });

  kDec.addEventListener("click", () => {
    const val = Math.max(3, parseInt(kInput.value, 10) - 1);
    kInput.value = String(val);
  });

  kInc.addEventListener("click", () => {
    const val = Math.min(15, parseInt(kInput.value, 10) + 1);
    kInput.value = String(val);
  });

  if (kTextDec && kTextInc && kTextInput) {
    kTextDec.addEventListener("click", () => {
      const val = Math.max(3, parseInt(kTextInput.value, 10) - 1);
      kTextInput.value = String(val);
    });
    kTextInc.addEventListener("click", () => {
      const val = Math.min(12, parseInt(kTextInput.value, 10) + 1);
      kTextInput.value = String(val);
    });
  }

  form.addEventListener("submit", () => {
    overlay.classList.add("visible");
    overlay.setAttribute("aria-hidden", "false");
    let step = 0;
    const pcts = [20, 40, 62, 82, 95];
    const timer = setInterval(() => {
      if (step >= overlaySteps.length - 1) {
        clearInterval(timer);
        return;
      }
      overlaySteps[step].classList.remove("active");
      overlaySteps[step].classList.add("done");
      overlaySteps[step].lastElementChild.textContent = "Done";
      step += 1;
      overlaySteps[step].classList.add("active");
      overlaySteps[step].lastElementChild.textContent = "In progress";
      overlayPct.textContent = `${pcts[step]}%`;
      overlayBar.style.width = `${pcts[step]}%`;
    }, 260);
  });
});
