/* Pair Detail page controller: block jump chips, synchronized scrolling, cleaned toggle */

document.addEventListener("DOMContentLoaded", () => {
  const leftScroll = document.getElementById("left-scroll");
  const rightScroll = document.getElementById("right-scroll");
  const syncToggle = document.getElementById("sync-scroll-toggle");
  const cleanedToggle = document.getElementById("cleaned-toggle");
  const rawView = document.getElementById("raw-code-view");
  const cleanedView = document.getElementById("cleaned-code-view");
  const blockChips = document.querySelectorAll(".block-chip");

  // Synchronized vertical scrolling between Student A and Student B panes
  let isSyncing = false;
  function syncScroll(source, target) {
    if (!syncToggle || !syncToggle.checked || isSyncing) return;
    isSyncing = true;
    const maxSrc = Math.max(1, source.scrollHeight - source.clientHeight);
    const maxDst = Math.max(1, target.scrollHeight - target.clientHeight);
    target.scrollTop = (source.scrollTop / maxSrc) * maxDst;
    requestAnimationFrame(() => {
      isSyncing = false;
    });
  }

  if (leftScroll && rightScroll) {
    leftScroll.addEventListener("scroll", () => syncScroll(leftScroll, rightScroll));
    rightScroll.addEventListener("scroll", () => syncScroll(rightScroll, leftScroll));
  }

  // Block jump pills scroll both code panes to the matching block
  blockChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      if (cleanedToggle && cleanedToggle.checked) {
        cleanedToggle.checked = false;
        rawView.style.display = "grid";
        cleanedView.style.display = "none";
      }
      const lineA = chip.dataset.aAnchor
        ? document.getElementById(chip.dataset.aAnchor)
        : document.getElementById(`left-line-${chip.dataset.aLine}`);
      const lineB = chip.dataset.bAnchor
        ? document.getElementById(chip.dataset.bAnchor)
        : document.getElementById(`right-line-${chip.dataset.bLine}`);
      isSyncing = true;
      if (lineA && leftScroll) {
        leftScroll.scrollTo({ top: Math.max(0, lineA.offsetTop - 60), behavior: "smooth" });
      }
      if (lineB && rightScroll) {
        rightScroll.scrollTo({ top: Math.max(0, lineB.offsetTop - 60), behavior: "smooth" });
      }
      setTimeout(() => {
        isSyncing = false;
      }, 450);
    });
  });

  // Toggle between raw original source and normalized cleaned tokens
  if (cleanedToggle) {
    cleanedToggle.addEventListener("change", () => {
      if (cleanedToggle.checked) {
        rawView.style.display = "none";
        cleanedView.style.display = "grid";
      } else {
        rawView.style.display = "grid";
        cleanedView.style.display = "none";
      }
    });
  }
});
