/* Results page controller: ranked pairs table, heatmap matrix, SVG group graph, live threshold */

document.addEventListener("DOMContentLoaded", () => {
  const runDataEl = document.getElementById("run-data-json");
  if (!runDataEl) return;
  const runData = JSON.parse(runDataEl.textContent);
  const runId = runData.run_id;

  const PAGE_SIZE = 12;
  let currentThreshold = Number(runData.settings.threshold);
  let currentGroups = runData.groups || [];
  let currentHeatmap = runData.heatmap || { order: [], matrix: [] };
  let activeRiskFilter = "ALL";
  let activeLanguage = "ALL";
  let currentPage = 1;
  const isMultiLang = (runData.languages || []).length > 1;

  const flaggedCard = document.getElementById("flagged-count-card");
  const groupsCard = document.getElementById("groups-count-card");
  const thresholdSlider = document.getElementById("live-threshold-slider");
  const thresholdLabel = document.getElementById("live-threshold-label");

  const searchInput = document.getElementById("pair-search");
  const sortSelect = document.getElementById("pair-sort");
  const riskButtons = document.querySelectorAll(".pill-btn[data-risk]");
  const langButtons = document.querySelectorAll(".lang-btn[data-lang]");
  const tbody = document.getElementById("pairs-tbody");
  const tableCard = document.getElementById("pairs-table-card");
  const emptyState = document.getElementById("pairs-empty-state");
  const paginationInfo = document.getElementById("pagination-info");
  const prevPageBtn = document.getElementById("prev-page-btn");
  const nextPageBtn = document.getElementById("next-page-btn");
  const lowerThresholdBtn = document.getElementById("lower-threshold-btn");

  const tabBtns = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");

  const heatmapContainer = document.getElementById("heatmap-container");
  const tooltip = document.getElementById("hm-tooltip");
  const graphSvgWrap = document.getElementById("graph-svg-wrap");
  const groupCardsWrap = document.getElementById("group-cards-wrap");

  function pairUrl(a, b) {
    return `/pair/${encodeURIComponent(runId)}/${encodeURIComponent(a)}/${encodeURIComponent(b)}`;
  }

  function riskColor(risk) {
    if (risk === "High") return "#DC2626";
    if (risk === "Medium") return "#D97706";
    if (risk === "Low") return "#2563EB";
    return "#94A3B8";
  }

  function riskBadgeClass(risk) {
    return `badge badge-${risk.toLowerCase().replace(/\s+/g, "-")}`;
  }

  /* ---- Tabs ---- */
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      tabBtns.forEach((b) => b.classList.toggle("active", b === btn));
      tabPanels.forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));
    });
  });

  /* ---- Ranked Pairs Table ---- */
  function getFilteredPairs() {
    const q = searchInput.value.trim().toLowerCase();
    const sortBy = sortSelect.value;

    let items = (runData.pairs || []).filter((p) => {
      if (activeLanguage !== "ALL" && p.language !== activeLanguage) {
        return false;
      }
      if (q && !p.file_a.toLowerCase().includes(q) && !p.file_b.toLowerCase().includes(q)) {
        return false;
      }
      if (activeRiskFilter === "FLAGGED") {
        return p.risk !== "Not enough data" && p.final_score >= currentThreshold;
      }
      if (activeRiskFilter !== "ALL") {
        return p.risk === activeRiskFilter;
      }
      return true;
    });

    items = items.slice();
    if (sortBy === "block") {
      items.sort((a, b) => b.longest_block - a.longest_block || b.final_score - a.final_score);
    } else if (sortBy === "blocks") {
      items.sort((a, b) => b.num_blocks - a.num_blocks || b.final_score - a.final_score);
    } else {
      items.sort((a, b) => b.final_score - a.final_score || b.longest_block - a.longest_block);
    }
    return items;
  }

  function renderTable() {
    const filtered = getFilteredPairs();
    const total = filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (currentPage > totalPages) currentPage = totalPages;

    tbody.textContent = "";

    if (total === 0) {
      tableCard.style.display = "none";
      emptyState.style.display = "block";
      return;
    }

    tableCard.style.display = "block";
    emptyState.style.display = "none";

    const startIdx = (currentPage - 1) * PAGE_SIZE;
    const pageItems = filtered.slice(startIdx, startIdx + PAGE_SIZE);

    pageItems.forEach((p, idx) => {
      const tr = document.createElement("tr");

      const tdRank = document.createElement("td");
      tdRank.className = "mono subtext";
      tdRank.textContent = `#${startIdx + idx + 1}`;

      const tdA = document.createElement("td");
      tdA.className = "mono";
      tdA.textContent = p.file_a;
      if (isMultiLang && p.language_label) {
        const lBadge = document.createElement("span");
        lBadge.className = "badge badge-lang";
        lBadge.style.marginLeft = "6px";
        lBadge.textContent = p.language_label;
        tdA.appendChild(lBadge);
      }

      const tdB = document.createElement("td");
      tdB.className = "mono";
      tdB.textContent = p.file_b;

      const tdSim = document.createElement("td");
      const simWrap = document.createElement("div");
      simWrap.className = "sim-cell";
      const pctSpan = document.createElement("strong");
      pctSpan.className = "tabular-nums";
      pctSpan.textContent = `${p.final_score.toFixed(1)}%`;
      const track = document.createElement("div");
      track.className = "sim-bar-track";
      const fill = document.createElement("div");
      fill.className = "sim-bar-fill";
      fill.style.width = `${Math.min(100, Math.max(0, p.final_score))}%`;
      fill.style.backgroundColor = riskColor(p.risk);
      track.appendChild(fill);
      simWrap.appendChild(pctSpan);
      simWrap.appendChild(track);
      tdSim.appendChild(simWrap);

      const tdRisk = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = riskBadgeClass(p.risk);
      badge.textContent = p.risk;
      tdRisk.appendChild(badge);

      const tdLongest = document.createElement("td");
      tdLongest.className = "tabular-nums";
      tdLongest.textContent = `${p.longest_block} ${p.unit_label || "lines"}`;

      const tdBlocks = document.createElement("td");
      tdBlocks.className = "tabular-nums";
      tdBlocks.textContent = `${p.num_blocks} blocks`;

      const tdAction = document.createElement("td");
      const viewLink = document.createElement("a");
      viewLink.href = pairUrl(p.file_a, p.file_b);
      viewLink.className = "btn btn-secondary btn-sm";
      viewLink.textContent = "View";
      tdAction.appendChild(viewLink);

      tr.append(tdRank, tdA, tdB, tdSim, tdRisk, tdLongest, tdBlocks, tdAction);
      tbody.appendChild(tr);
    });

    paginationInfo.textContent = `Showing ${startIdx + 1}-${startIdx + pageItems.length} of ${total} pairs`;
    prevPageBtn.disabled = currentPage <= 1;
    nextPageBtn.disabled = currentPage >= totalPages;
  }

  riskButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeRiskFilter = btn.dataset.risk;
      currentPage = 1;
      riskButtons.forEach((b) => b.classList.toggle("active", b === btn));
      renderTable();
    });
  });

  searchInput.addEventListener("input", () => {
    currentPage = 1;
    renderTable();
  });

  sortSelect.addEventListener("change", () => {
    currentPage = 1;
    renderTable();
  });

  prevPageBtn.addEventListener("click", () => {
    if (currentPage > 1) {
      currentPage -= 1;
      renderTable();
    }
  });

  nextPageBtn.addEventListener("click", () => {
    currentPage += 1;
    renderTable();
  });

  lowerThresholdBtn.addEventListener("click", () => {
    activeRiskFilter = "ALL";
    searchInput.value = "";
    riskButtons.forEach((b) => b.classList.toggle("active", b.dataset.risk === "ALL"));
    renderTable();
  });

  /* ---- Heatmap ---- */
  function heatColor(score) {
    const t = Math.min(1, Math.max(0, score / 100));
    if (t === 0) return "#FFFFFF";
    const r = Math.round(254 - t * 68);
    const g = Math.round(242 - t * 214);
    const b = Math.round(242 - t * 214);
    return `rgb(${r}, ${g}, ${b})`;
  }

  function renderSingleHeatmapGrid(order, matrix, titleText) {
    if (!order || order.length === 0) return;

    if (titleText) {
      const hdr = document.createElement("div");
      hdr.style.cssText = "font-size:13px;font-weight:700;margin:14px 0 6px;color:#334155;";
      hdr.textContent = titleText;
      heatmapContainer.appendChild(hdr);
    }

    const grid = document.createElement("div");
    grid.className = "heatmap-grid";
    grid.style.gridTemplateColumns = `110px repeat(${order.length}, 28px)`;

    // Top-left empty corner
    const corner = document.createElement("div");
    grid.appendChild(corner);

    // Column headers
    order.forEach((id) => {
      const lbl = document.createElement("div");
      lbl.className = "hm-label-col";
      lbl.textContent = id;
      lbl.title = id;
      grid.appendChild(lbl);
    });

    // Rows
    order.forEach((rowId, rIdx) => {
      const rLbl = document.createElement("div");
      rLbl.className = "hm-label-row";
      rLbl.textContent = rowId;
      rLbl.title = rowId;
      grid.appendChild(rLbl);

      order.forEach((colId, cIdx) => {
        const val = matrix[rIdx][cIdx];
        const cell = document.createElement("div");
        if (val === null) {
          cell.className = "hm-cell diag";
        } else {
          cell.className = "hm-cell";
          cell.style.backgroundColor = heatColor(val);
          cell.addEventListener("mouseenter", (e) => {
            tooltip.textContent = `${rowId} vs ${colId}: ${val.toFixed(1)}%`;
            tooltip.style.display = "block";
            tooltip.style.left = `${e.clientX + 12}px`;
            tooltip.style.top = `${e.clientY - 28}px`;
          });
          cell.addEventListener("mousemove", (e) => {
            tooltip.style.left = `${e.clientX + 12}px`;
            tooltip.style.top = `${e.clientY - 28}px`;
          });
          cell.addEventListener("mouseleave", () => {
            tooltip.style.display = "none";
          });
          cell.addEventListener("click", () => {
            window.location.href = pairUrl(rowId, colId);
          });
        }
        grid.appendChild(cell);
      });
    });

    heatmapContainer.appendChild(grid);
  }

  function renderHeatmap() {
    heatmapContainer.textContent = "";
    const byLang = runData.heatmaps_by_language || {};
    if (activeLanguage !== "ALL" && byLang[activeLanguage]) {
      renderSingleHeatmapGrid(byLang[activeLanguage].order, byLang[activeLanguage].matrix, null);
      return;
    }
    if (isMultiLang && Object.keys(byLang).length > 0) {
      (runData.languages || []).forEach((langMeta) => {
        const hm = byLang[langMeta.id];
        if (hm && hm.order && hm.order.length > 0) {
          renderSingleHeatmapGrid(hm.order, hm.matrix, `${langMeta.label} (${hm.order.length} files)`);
        }
      });
      return;
    }
    renderSingleHeatmapGrid(currentHeatmap.order || [], currentHeatmap.matrix || [], null);
  }

  /* ---- Inline SVG Group Graph ---- */
  function createSvgEl(tag, attrs = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  }

  function renderGraph() {
    graphSvgWrap.textContent = "";
    groupCardsWrap.textContent = "";

    const allIds = (runData.file_ids || []).filter((id) => {
      if (activeLanguage === "ALL") return true;
      return runData.files && runData.files[id] && runData.files[id].language === activeLanguage;
    });
    const groupedSet = new Set();
    currentGroups.forEach((g) => g.members.forEach((m) => groupedSet.add(m)));
    const ungrouped = allIds.filter((id) => !groupedSet.has(id));

    const cols = Math.max(1, Math.min(2, currentGroups.length));
    const boxW = 350;
    const boxH = 275;
    const gap = 24;
    const rows = Math.max(1, Math.ceil(currentGroups.length / cols));
    const svgW = Math.max(700, cols * boxW + (cols + 1) * gap);
    const ungroupedH = ungrouped.length > 0 ? 110 : 20;
    const svgH = (currentGroups.length > 0 ? rows * (boxH + gap) + gap : 120) + ungroupedH;

    const svg = createSvgEl("svg", {
      viewBox: `0 0 ${svgW} ${svgH}`,
      width: "100%",
      style: "max-height: 540px; display: block;",
    });

    if (currentGroups.length === 0) {
      const msg = createSvgEl("text", {
        x: svgW / 2,
        y: 65,
        "text-anchor": "middle",
        fill: "#64748B",
        "font-size": "14",
      });
      msg.textContent = `No plagiarism groups found at threshold >= ${currentThreshold}%.`;
      svg.appendChild(msg);
    }

    currentGroups.forEach((grp, gIdx) => {
      const col = gIdx % cols;
      const row = Math.floor(gIdx / cols);
      const bx = gap + col * (boxW + gap);
      const by = gap + row * (boxH + gap);

      const boxFill = grp.risk === "High" ? "#FEF2F2" : "#FFFBEB";
      const boxStroke = grp.risk === "High" ? "#FCA5A5" : "#FCD34D";

      svg.appendChild(
        createSvgEl("rect", {
          x: bx,
          y: by,
          width: boxW,
          height: boxH,
          rx: 12,
          fill: boxFill,
          stroke: boxStroke,
          "stroke-width": 1.5,
          "stroke-dasharray": "6 4",
        })
      );

      const headerTxt = createSvgEl("text", {
        x: bx + boxW / 2,
        y: by + 24,
        "text-anchor": "middle",
        fill: grp.risk === "High" ? "#B91C1C" : "#92400E",
        "font-size": "12",
        "font-weight": "700",
      });
      const langPrefix = isMultiLang && grp.language_label ? `[${grp.language_label}] ` : "";
      headerTxt.textContent = `${langPrefix}Group ${grp.group_id} — ${grp.size} students — max ${grp.max_score.toFixed(0)}%`;
      svg.appendChild(headerTxt);

      // Lay out 2-node groups horizontally and 3+ node groups around a circle
      const cx = bx + boxW / 2;
      const cy = by + 152;
      const nodePos = {};

      if (grp.members.length === 2) {
        nodePos[grp.members[0]] = { x: cx - 80, y: cy };
        nodePos[grp.members[1]] = { x: cx + 80, y: cy };
      } else {
        const radius = Math.min(76, 48 + grp.members.length * 8);
        grp.members.forEach((m, mIdx) => {
          const angle = -Math.PI / 2 + (2 * Math.PI * mIdx) / grp.members.length;
          nodePos[m] = {
            x: cx + radius * Math.cos(angle),
            y: cy + radius * Math.sin(angle),
          };
        });
      }

      // Draw clickable edges first
      grp.edges.forEach((edge) => {
        const p1 = nodePos[edge.source];
        const p2 = nodePos[edge.target];
        if (!p1 || !p2) return;

        const strokeW = Math.max(2, (edge.score / 100) * 5.5);
        const colHex = riskColor(edge.risk);

        const link = createSvgEl("a", { href: pairUrl(edge.source, edge.target) });
        const line = createSvgEl("line", {
          x1: p1.x,
          y1: p1.y,
          x2: p2.x,
          y2: p2.y,
          stroke: colHex,
          "stroke-width": strokeW,
          "stroke-linecap": "round",
          style: "cursor: pointer;",
        });
        const titleEl = createSvgEl("title");
        titleEl.textContent = `${edge.source} vs ${edge.target}: ${edge.score.toFixed(1)}% (click to inspect)`;
        line.appendChild(titleEl);
        link.appendChild(line);

        const mx = (p1.x + p2.x) / 2;
        const my = (p1.y + p2.y) / 2;
        const badgeW = 38;
        const badgeH = 18;
        link.appendChild(
          createSvgEl("rect", {
            x: mx - badgeW / 2,
            y: my - badgeH / 2,
            width: badgeW,
            height: badgeH,
            rx: 9,
            fill: "#FFFFFF",
            stroke: colHex,
            "stroke-width": 1.2,
          })
        );
        const edgeLbl = createSvgEl("text", {
          x: mx,
          y: my + 3.5,
          "text-anchor": "middle",
          fill: colHex,
          "font-size": "10.5",
          "font-weight": "700",
        });
        edgeLbl.textContent = `${edge.score.toFixed(0)}%`;
        link.appendChild(edgeLbl);
        svg.appendChild(link);
      });

      // Draw student nodes
      grp.members.forEach((m) => {
        const pos = nodePos[m];
        svg.appendChild(
          createSvgEl("circle", {
            cx: pos.x,
            cy: pos.y,
            r: 21,
            fill: "#FFFFFF",
            stroke: riskColor(grp.risk),
            "stroke-width": 2.5,
          })
        );
        const prefix = m.split("_")[0];
        const shortLabel = prefix.length <= 5 ? prefix : m.slice(0, 5);
        const nodeTxt = createSvgEl("text", {
          x: pos.x,
          y: pos.y + 4,
          "text-anchor": "middle",
          fill: "#0F172A",
          "font-size": "11",
          "font-weight": "700",
        });
        nodeTxt.textContent = shortLabel;
        svg.appendChild(nodeTxt);

        // Place full label above top-half nodes so it never overlaps downward edges
        const labelY = grp.members.length >= 3 && pos.y < cy - 15 ? pos.y - 27 : pos.y + 34;
        const subLbl = createSvgEl("text", {
          x: pos.x,
          y: labelY,
          "text-anchor": "middle",
          fill: "#334155",
          "font-size": "10.5",
          "font-weight": "500",
        });
        subLbl.textContent = m;
        svg.appendChild(subLbl);
      });

      // Right-hand group summary card
      const card = document.createElement("div");
      card.className = "card group-card";

      const topRow = document.createElement("div");
      topRow.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;";
      const titleWrap = document.createElement("div");
      titleWrap.style.cssText = "display:flex;align-items:center;gap:6px;";
      const title = document.createElement("strong");
      title.textContent = `Group ${grp.group_id}`;
      titleWrap.appendChild(title);
      if (isMultiLang && grp.language_label) {
        const gLang = document.createElement("span");
        gLang.className = "badge badge-lang";
        gLang.textContent = grp.language_label;
        titleWrap.appendChild(gLang);
      }
      const badge = document.createElement("span");
      badge.className = riskBadgeClass(grp.risk);
      badge.textContent = `${grp.risk} · Avg ${grp.avg_score.toFixed(0)}%`;
      topRow.append(titleWrap, badge);

      const meta = document.createElement("div");
      meta.className = "subtext";
      meta.style.marginTop = "4px";
      meta.textContent = `${grp.size} students · Max pairwise ${grp.max_score.toFixed(1)}%`;

      const chips = document.createElement("div");
      chips.className = "member-chips";
      grp.members.forEach((m) => {
        const chip = document.createElement("span");
        chip.className = "member-chip";
        chip.textContent = m;
        chips.appendChild(chip);
      });

      const inspectLink = document.createElement("a");
      inspectLink.href = pairUrl(grp.strongest_pair[0], grp.strongest_pair[1]);
      inspectLink.style.cssText = "color: var(--primary); font-size: 12px; font-weight: 600;";
      inspectLink.textContent = `Inspect strongest pair (${grp.strongest_pair[0]} vs ${grp.strongest_pair[1]}) →`;

      card.append(topRow, meta, chips, inspectLink);
      groupCardsWrap.appendChild(card);
    });

    if (ungrouped.length > 0) {
      const baseY = currentGroups.length > 0 ? rows * (boxH + gap) + gap + 18 : 110;
      const uTitle = createSvgEl("text", {
        x: svgW / 2,
        y: baseY,
        "text-anchor": "middle",
        fill: "#64748B",
        "font-size": "11",
      });
      uTitle.textContent = `Unrelated / below-threshold submissions (${ungrouped.length} students)`;
      svg.appendChild(uTitle);

      const shown = ungrouped.slice(0, 8);
      const spacing = Math.min(84, (svgW - 80) / Math.max(1, shown.length));
      const startX = svgW / 2 - ((shown.length - 1) * spacing) / 2;
      shown.forEach((uid, i) => {
        const ux = startX + i * spacing;
        const uy = baseY + 34;
        svg.appendChild(
          createSvgEl("circle", {
            cx: ux,
            cy: uy,
            r: 14,
            fill: "#FFFFFF",
            stroke: "#CBD5E1",
            "stroke-width": 1.5,
          })
        );
        const uLbl = createSvgEl("text", {
          x: ux,
          y: uy + 28,
          "text-anchor": "middle",
          fill: "#64748B",
          "font-size": "9.5",
        });
        uLbl.textContent = uid.length > 10 ? uid.slice(0, 10) : uid;
        svg.appendChild(uLbl);
      });
    }

    graphSvgWrap.appendChild(svg);
  }

  /* ---- Language Filter + Live Threshold Slider ---- */
  async function fetchUpdatedGroups() {
    try {
      const langParam = activeLanguage !== "ALL" ? `&language=${encodeURIComponent(activeLanguage)}` : "";
      const resp = await fetch(
        `/api/run/${encodeURIComponent(runId)}/groups?threshold=${currentThreshold}${langParam}`
      );
      if (!resp.ok) return;
      const data = await resp.json();
      currentGroups = data.groups || [];
      if (data.heatmap) currentHeatmap = data.heatmap;
      flaggedCard.textContent = String(data.pairs_flagged);
      groupsCard.textContent = String(data.groups_count);
      renderTable();
      renderHeatmap();
      renderGraph();
    } catch (_err) {
      // Ignore transient fetch errors during fast dragging
    }
  }

  langButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeLanguage = btn.dataset.lang;
      currentPage = 1;
      langButtons.forEach((b) => b.classList.toggle("active", b === btn));
      fetchUpdatedGroups();
    });
  });

  let debounceTimer = null;
  thresholdSlider.addEventListener("input", () => {
    currentThreshold = Number(thresholdSlider.value);
    thresholdLabel.textContent = `${currentThreshold}%`;

    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(fetchUpdatedGroups, 120);
  });

  renderTable();
  renderHeatmap();
  renderGraph();
});
