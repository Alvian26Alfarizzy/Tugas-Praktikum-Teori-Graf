/**
 * LMIS Visualizer (Teori Graf — Kelompok 4)
 * Implementasi murni JavaScript:
 * - Directed Acyclic Graph (DAG) Longest Path O(n^2)
 * - Konstruksi Pohon LMIS (LMIS Tree)
 * - Patience Sorting + Binary Search O(n log n)
 * - Simulasi Step-by-Step DP & Ekspor SVG/JSON
 */

const state = {
  sequence: [],
  strict: true,
  result: null,
  patience: null,
  selectedSolIdx: 0,
  view: "dag", // "dag" | "tree"
  showAllEdges: true,
  stepIndex: -1, // -1 = selesai/tampilkan hasil akhir
  playTimer: null,
};

// ===== Core Algorithms =====

function parseSequence(raw) {
  const tokens = raw
    .replace(/[,;\n\t]+/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  const nums = [];
  for (const tok of tokens) {
    const val = Number(tok);
    if (!Number.isFinite(val)) {
      throw new Error(`Token tidak valid (bukan angka): "${tok}"`);
    }
    nums.push(val);
  }
  return nums;
}

function canConnect(a, b, strict) {
  return strict ? a < b : a <= b;
}

function solveDAG(seq, strict, maxPaths = 100) {
  const t0 = performance.now();
  const n = seq.length;
  const adj = Array.from({ length: n }, () => []);
  const revAdj = Array.from({ length: n }, () => []);
  const edges = [];

  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      if (canConnect(seq[i], seq[j], strict)) {
        adj[i].push(j);
        revAdj[j].push(i);
        edges.push([i, j]);
      }
    }
  }

  if (n === 0) {
    return {
      sequence: [],
      strict,
      adj,
      revAdj,
      edges,
      dp: [],
      parents: [],
      maxLength: 0,
      totalOptimal: 0,
      pathsIndices: [],
      subsequences: [],
      truncated: false,
      timeMs: performance.now() - t0,
    };
  }

  const dp = new Array(n).fill(1);
  const count = new Array(n).fill(1);
  const parents = Array.from({ length: n }, () => []);

  for (let j = 0; j < n; j++) {
    for (const i of revAdj[j]) {
      const cand = dp[i] + 1;
      if (cand > dp[j]) {
        dp[j] = cand;
        count[j] = count[i];
        parents[j] = [i];
      } else if (cand === dp[j]) {
        count[j] += count[i];
        parents[j].push(i);
      }
    }
  }

  const maxLength = Math.max(...dp);
  const endNodes = [];
  let totalOptimal = 0;
  for (let i = 0; i < n; i++) {
    if (dp[i] === maxLength) {
      endNodes.push(i);
      totalOptimal += count[i];
    }
  }

  const pathsIndices = [];
  let truncated = false;

  function backtrack(node, currRev) {
    if (pathsIndices.length >= maxPaths) {
      truncated = true;
      return;
    }
    if (parents[node].length === 0) {
      pathsIndices.push([...currRev].reverse());
      return;
    }
    for (const p of parents[node]) {
      currRev.push(p);
      backtrack(p, currRev);
      currRev.pop();
      if (pathsIndices.length >= maxPaths) {
        truncated = true;
        return;
      }
    }
  }

  for (const end of endNodes) {
    backtrack(end, [end]);
    if (pathsIndices.length >= maxPaths) break;
  }

  if (totalOptimal > pathsIndices.length) truncated = true;

  pathsIndices.sort((a, b) => {
    for (let k = 0; k < Math.min(a.length, b.length); k++) {
      if (a[k] !== b[k]) return a[k] - b[k];
    }
    return a.length - b.length;
  });

  const subsequences = pathsIndices.map((path) => path.map((idx) => seq[idx]));

  return {
    sequence: [...seq],
    strict,
    adj,
    revAdj,
    edges,
    dp,
    parents,
    maxLength,
    totalOptimal,
    pathsIndices,
    subsequences,
    truncated,
    timeMs: performance.now() - t0,
  };
}

function solvePatience(seq, strict) {
  const t0 = performance.now();
  const tailsVal = [];
  const tailsIdx = [];
  const prevIdx = new Array(seq.length).fill(-1);

  for (let i = 0; i < seq.length; i++) {
    const x = seq[i];
    let lo = 0;
    let hi = tailsVal.length;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      const cond = strict ? tailsVal[mid] < x : tailsVal[mid] <= x;
      if (cond) lo = mid + 1;
      else hi = mid;
    }
    tailsVal[lo] = x;
    tailsIdx[lo] = i;
    if (lo > 0) prevIdx[i] = tailsIdx[lo - 1];
  }

  return {
    maxLength: tailsVal.length,
    timeMs: performance.now() - t0,
  };
}

function buildLMISTree(seq, adj, maxNodes = 90) {
  const root = { id: 0, index: -1, value: "ROOT", depth: 0, children: [] };
  let count = 1;
  let truncated = false;

  function expand(node) {
    const nexts = node.index === -1 ? seq.map((_, i) => i) : adj[node.index];
    for (const nxt of nexts) {
      if (count >= maxNodes) {
        truncated = true;
        return;
      }
      const child = {
        id: count++,
        index: nxt,
        value: seq[nxt],
        depth: node.depth + 1,
        children: [],
      };
      node.children.push(child);
      expand(child);
    }
  }
  expand(root);
  return { root, truncated, nodeCount: count };
}

// ===== SVG Rendering =====

function renderVisualization() {
  const svg = document.getElementById("graphSvg");
  const allEdgesWrap = document.getElementById("allEdgesWrap");
  allEdgesWrap.style.display = state.view === "dag" ? "flex" : "none";

  if (!state.result || state.result.sequence.length === 0) {
    svg.setAttribute("width", 600);
    svg.setAttribute("height", 200);
    svg.innerHTML = `<text x="300" y="105" text-anchor="middle" fill="#94a3b8" font-size="15">Masukkan barisan angka untuk melihat visualisasi graf.</text>`;
    return;
  }

  if (state.view === "dag") {
    renderDAG(svg);
  } else {
    renderTree(svg);
  }
}

function renderDAG(svg) {
  const res = state.result;
  const n = res.sequence.length;
  const selectedPath = res.pathsIndices[state.selectedSolIdx] || [];
  const selectedSet = new Set(selectedPath);
  const selectedEdgeSet = new Set();
  for (let k = 0; k < selectedPath.length - 1; k++) {
    selectedEdgeSet.add(`${selectedPath[k]}-${selectedPath[k + 1]}`);
  }

  const gapX = Math.max(76, Math.min(115, 760 / Math.max(n, 1)));
  const padX = 56;
  const width = Math.max(720, padX * 2 + (n - 1) * gapX);
  const height = 400;
  const baseY = 255;

  svg.setAttribute("width", width);
  svg.setAttribute("height", height);
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

  const positions = res.sequence.map((_, i) => ({
    x: padX + i * gapX,
    y: baseY,
  }));

  const parts = [];
  parts.push(`
    <defs>
      <marker id="arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
      </marker>
      <marker id="arrow-active" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#10b981" />
      </marker>
      <marker id="arrow-step" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" />
      </marker>
    </defs>
  `);

  const stepActive = state.stepIndex >= 0;

  // Render edges as curved arcs above the nodes
  for (const [u, v] of res.edges) {
    const key = `${u}-${v}`;
    const isOpt = !stepActive && selectedEdgeSet.has(key);
    const isStepEdge = stepActive && v === state.stepIndex && u < state.stepIndex;

    if (!state.showAllEdges && !isOpt && !isStepEdge) continue;

    const p1 = positions[u];
    const p2 = positions[v];
    const dist = v - u;
    const arcHeight = Math.min(210, 34 + dist * 24);
    const cx = (p1.x + p2.x) / 2;
    const cy = baseY - arcHeight;

    let stroke = "#334155";
    let strokeWidth = 1.4;
    let opacity = 0.55;
    let marker = "url(#arrow-muted)";

    if (isStepEdge) {
      stroke = "#f59e0b";
      strokeWidth = 2.4;
      opacity = 0.95;
      marker = "url(#arrow-step)";
    } else if (isOpt) {
      stroke = "#10b981";
      strokeWidth = 3.2;
      opacity = 1;
      marker = "url(#arrow-active)";
    }

    parts.push(
      `<path d="M ${p1.x} ${p1.y - 22} Q ${cx} ${cy} ${p2.x} ${p2.y - 24}" fill="none" stroke="${stroke}" stroke-width="${strokeWidth}" opacity="${opacity}" marker-end="${marker}" />`
    );
  }

  // Render nodes
  for (let i = 0; i < n; i++) {
    const { x, y } = positions[i];
    const isOptNode = !stepActive && selectedSet.has(i);
    const isCurrentStep = stepActive && i === state.stepIndex;
    const isDoneStep = stepActive && i < state.stepIndex;

    let fill = "#1e293b";
    let stroke = "#64748b";
    let textColor = "#f1f5f9";

    if (isCurrentStep) {
      fill = "#78350f";
      stroke = "#f59e0b";
      textColor = "#fef3c7";
    } else if (isOptNode) {
      fill = "#064e3b";
      stroke = "#10b981";
      textColor = "#ecfdf5";
    } else if (isDoneStep) {
      fill = "#1e3a5f";
      stroke = "#38bdf8";
    }

    const dpText = !stepActive || i <= state.stepIndex ? `dp=${res.dp[i]}` : "dp=?";

    parts.push(`
      <g class="dag-node">
        <title>v${i} | nilai = ${res.sequence[i]} | dp = ${res.dp[i]} | in-deg = ${res.revAdj[i].length} | out-deg = ${res.adj[i].length}</title>
        <circle cx="${x}" cy="${y}" r="22" fill="${fill}" stroke="${stroke}" stroke-width="${isOptNode || isCurrentStep ? 3 : 2}" />
        <text x="${x}" y="${y + 5}" text-anchor="middle" fill="${textColor}" font-size="14" font-weight="700">${res.sequence[i]}</text>
        <text x="${x}" y="${y + 42}" text-anchor="middle" fill="#94a3b8" font-size="11">idx ${i}</text>
        <text x="${x}" y="${y + 58}" text-anchor="middle" fill="${isOptNode ? "#10b981" : "#38bdf8"}" font-size="11" font-weight="600">${dpText}</text>
      </g>
    `);
  }

  // Legend
  parts.push(`
    <g transform="translate(18, 16)">
      <circle cx="8" cy="8" r="6" fill="#064e3b" stroke="#10b981" stroke-width="2" />
      <text x="20" y="12" fill="#cbd5e1" font-size="12">Lintasan LMIS Terpilih</text>
      <circle cx="178" cy="8" r="6" fill="#78350f" stroke="#f59e0b" stroke-width="2" />
      <text x="190" y="12" fill="#cbd5e1" font-size="12">Simpul Aktif (Simulasi DP)</text>
    </g>
  `);

  svg.innerHTML = parts.join("");
}

function renderTree(svg) {
  const res = state.result;
  const { root, truncated } = buildLMISTree(res.sequence, res.adj, 95);
  const selectedPath = res.pathsIndices[state.selectedSolIdx] || [];

  // Tandai node yang cocok dengan selectedPath dari ROOT
  function markSelected(node, depthIdx) {
    if (node.index === -1) {
      node.onSelected = true;
      for (const ch of node.children) markSelected(ch, 0);
      return;
    }
    if (depthIdx < selectedPath.length && node.index === selectedPath[depthIdx]) {
      node.onSelected = true;
      for (const ch of node.children) markSelected(ch, depthIdx + 1);
    } else {
      node.onSelected = false;
      for (const ch of node.children) markSelected(ch, selectedPath.length + 1);
    }
  }
  markSelected(root, 0);

  // Assign x coordinates via leaf counting
  let nextLeafX = 0;
  const spacingX = 56;
  const levelH = 74;
  let maxDepth = 0;

  function layout(node) {
    maxDepth = Math.max(maxDepth, node.depth);
    if (node.children.length === 0) {
      node.x = nextLeafX * spacingX + 46;
      nextLeafX++;
    } else {
      for (const ch of node.children) layout(ch);
      const first = node.children[0].x;
      const last = node.children[node.children.length - 1].x;
      node.x = (first + last) / 2;
    }
    node.y = 44 + node.depth * levelH;
  }
  layout(root);

  const width = Math.max(720, nextLeafX * spacingX + 80);
  const height = Math.max(380, (maxDepth + 1) * levelH + 70);

  svg.setAttribute("width", width);
  svg.setAttribute("height", height);
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

  const edgeParts = [];
  const nodeParts = [];

  function draw(node) {
    for (const ch of node.children) {
      const highlight = node.onSelected && ch.onSelected;
      edgeParts.push(
        `<line x1="${node.x}" y1="${node.y}" x2="${ch.x}" y2="${ch.y}" stroke="${highlight ? "#10b981" : "#334155"}" stroke-width="${highlight ? 3 : 1.4}" />`
      );
      draw(ch);
    }
    const isRoot = node.index === -1;
    const isOpt = node.onSelected;
    const fill = isRoot ? "#0c4a6e" : isOpt ? "#064e3b" : "#1e293b";
    const stroke = isRoot ? "#38bdf8" : isOpt ? "#10b981" : "#64748b";
    const label = isRoot ? "ROOT" : String(node.value);
    const r = isRoot ? 22 : 17;

    nodeParts.push(`
      <g>
        <title>${isRoot ? "ROOT Virtual" : `Nilai=${node.value}, idx=${node.index}, kedalaman=${node.depth}`}</title>
        <circle cx="${node.x}" cy="${node.y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${isOpt ? 2.8 : 1.6}" />
        <text x="${node.x}" y="${node.y + 4}" text-anchor="middle" fill="#f1f5f9" font-size="${isRoot ? 10 : 12}" font-weight="700">${label}</text>
      </g>
    `);
  }
  draw(root);

  const note = truncated
    ? `<text x="16" y="${height - 14}" fill="#f59e0b" font-size="12">Catatan: Pohon dibatasi hingga 95 simpul agar visualisasi tetap terbaca.</text>`
    : "";

  svg.innerHTML = edgeParts.join("") + nodeParts.join("") + note;
}

// ===== UI Updates =====

function renderStats() {
  const res = state.result;
  const pat = state.patience;
  document.getElementById("statMaxLen").textContent = res.maxLength;
  document.getElementById("statTotalSol").textContent = res.totalOptimal;
  document.getElementById("statDagSize").textContent = `${res.sequence.length} simpul, ${res.edges.length} sisi`;
  document.getElementById("statBench").textContent = `${res.timeMs.toFixed(2)} ms vs ${pat.timeMs.toFixed(2)} ms`;
}

function renderSolutionsList() {
  const container = document.getElementById("solutionsList");
  const res = state.result;
  container.innerHTML = "";

  if (res.subsequences.length === 0) {
    container.innerHTML = `<div class="hint">Tidak ada subsequence.</div>`;
    return;
  }

  res.subsequences.forEach((sub, idx) => {
    const div = document.createElement("div");
    div.className = `solution-item ${idx === state.selectedSolIdx ? "selected" : ""}`;
    div.innerHTML = `
      <span>#${idx + 1}: [${sub.join(", ")}]</span>
      <span class="solution-idx">idx: (${res.pathsIndices[idx].join(",")})</span>
    `;
    div.addEventListener("click", () => {
      stopPlay();
      state.stepIndex = -1;
      state.selectedSolIdx = idx;
      renderSolutionsList();
      renderDPTable();
      renderVisualization();
      updateStepDesc();
    });
    container.appendChild(div);
  });

  if (res.truncated) {
    const note = document.createElement("div");
    note.className = "hint";
    note.textContent = `Menampilkan ${res.subsequences.length} dari total ${res.totalOptimal} solusi optimal.`;
    container.appendChild(note);
  }
}

function renderDPTable() {
  const tbody = document.querySelector("#dpTable tbody");
  const res = state.result;
  const selectedSet = new Set(res.pathsIndices[state.selectedSolIdx] || []);
  tbody.innerHTML = "";

  res.sequence.forEach((val, i) => {
    const tr = document.createElement("tr");
    if (state.stepIndex === i) {
      tr.className = "active-step-row";
    } else if (state.stepIndex === -1 && selectedSet.has(i)) {
      tr.className = "highlight-row";
    }
    const dpDisp = state.stepIndex === -1 || i <= state.stepIndex ? res.dp[i] : "?";
    tr.innerHTML = `
      <td>${i}</td>
      <td>${val}</td>
      <td>${dpDisp}</td>
      <td>${res.revAdj[i].length}</td>
      <td>${res.adj[i].length}</td>
    `;
    tbody.appendChild(tr);
  });
}

function updateStepDesc() {
  const el = document.getElementById("stepDesc");
  const res = state.result;
  if (!res || res.sequence.length === 0) {
    el.textContent = "Masukkan barisan angka terlebih dahulu.";
    return;
  }
  if (state.stepIndex === -1) {
    const sub = res.subsequences[state.selectedSolIdx] || [];
    el.innerHTML = `Selesai! Panjang LMIS maksimum = <strong>${res.maxLength}</strong>. Lintasan terpilih: <strong>[${sub.join(", ")}]</strong>.`;
    return;
  }
  const i = state.stepIndex;
  const preds = res.revAdj[i];
  const predText =
    preds.length > 0
      ? preds.map((p) => `v${p}(${res.sequence[p]}, dp=${res.dp[p]})`).join(", ")
      : "tidak ada (simpul awal)";
  el.innerHTML = `Langkah <strong>${i + 1}/${res.sequence.length}</strong> — Memproses simpul <strong>v${i} (nilai = ${res.sequence[i]})</strong>: pendahulu di DAG = ${predText} &rArr; <strong>dp[${i}] = ${res.dp[i]}</strong>.`;
}

function stopPlay() {
  if (state.playTimer) {
    clearInterval(state.playTimer);
    state.playTimer = null;
    document.getElementById("stepPlayBtn").textContent = "Play Simulasi DP";
  }
}

function runAnalysis() {
  stopPlay();
  const raw = document.getElementById("sequenceInput").value;
  const errEl = document.getElementById("inputError");

  try {
    state.sequence = parseSequence(raw);
    errEl.hidden = true;
  } catch (err) {
    errEl.textContent = err.message;
    errEl.hidden = false;
    return;
  }

  state.strict = document.getElementById("modeSelect").value === "strict";
  state.result = solveDAG(state.sequence, state.strict);
  state.patience = solvePatience(state.sequence, state.strict);
  state.selectedSolIdx = 0;
  state.stepIndex = -1;

  renderStats();
  renderSolutionsList();
  renderDPTable();
  renderVisualization();
  updateStepDesc();
}

// ===== Event Bindings =====

document.getElementById("solveBtn").addEventListener("click", runAnalysis);
document.getElementById("modeSelect").addEventListener("change", runAnalysis);
document.getElementById("sequenceInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") runAnalysis();
});

document.querySelectorAll("[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById("sequenceInput").value = btn.dataset.preset;
    runAnalysis();
  });
});

document.getElementById("randomBtn").addEventListener("click", () => {
  const len = Math.max(1, Math.min(60, Number(document.getElementById("randLen").value) || 9));
  const min = Number(document.getElementById("randMin").value) || 0;
  const max = Number(document.getElementById("randMax").value) || 25;
  const lo = Math.min(min, max);
  const hi = Math.max(min, max);
  const arr = Array.from({ length: len }, () => Math.floor(Math.random() * (hi - lo + 1)) + lo);
  document.getElementById("sequenceInput").value = arr.join(", ");
  runAnalysis();
});

document.getElementById("fileInput").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const text = await file.text();
  document.getElementById("sequenceInput").value = text.trim();
  runAnalysis();
  e.target.value = "";
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    state.view = tab.dataset.view;
    renderVisualization();
  });
});

document.getElementById("showAllEdges").addEventListener("change", (e) => {
  state.showAllEdges = e.target.checked;
  renderVisualization();
});

// Step-by-step controls
document.getElementById("stepResetBtn").addEventListener("click", () => {
  stopPlay();
  state.stepIndex = -1;
  renderDPTable();
  renderVisualization();
  updateStepDesc();
});

document.getElementById("stepPrevBtn").addEventListener("click", () => {
  stopPlay();
  if (!state.result || state.result.sequence.length === 0) return;
  if (state.stepIndex <= 0) state.stepIndex = -1;
  else state.stepIndex--;
  renderDPTable();
  renderVisualization();
  updateStepDesc();
});

document.getElementById("stepNextBtn").addEventListener("click", () => {
  stopPlay();
  if (!state.result || state.result.sequence.length === 0) return;
  if (state.view !== "dag") {
    document.querySelector('[data-view="dag"]').click();
  }
  if (state.stepIndex === -1) state.stepIndex = 0;
  else if (state.stepIndex < state.result.sequence.length - 1) state.stepIndex++;
  else state.stepIndex = -1;
  renderDPTable();
  renderVisualization();
  updateStepDesc();
});

document.getElementById("stepPlayBtn").addEventListener("click", () => {
  if (state.playTimer) {
    stopPlay();
    return;
  }
  if (!state.result || state.result.sequence.length === 0) return;
  if (state.view !== "dag") {
    document.querySelector('[data-view="dag"]').click();
  }
  state.stepIndex = 0;
  renderDPTable();
  renderVisualization();
  updateStepDesc();
  document.getElementById("stepPlayBtn").textContent = "Pause";

  state.playTimer = setInterval(() => {
    if (state.stepIndex < state.result.sequence.length - 1) {
      state.stepIndex++;
    } else {
      state.stepIndex = -1;
      stopPlay();
    }
    renderDPTable();
    renderVisualization();
    updateStepDesc();
  }, 950);
});

// Export actions
document.getElementById("copyBtn").addEventListener("click", async () => {
  if (!state.result) return;
  const r = state.result;
  const lines = [
    `Barisan: [${r.sequence.join(", ")}]`,
    `Mode: ${r.strict ? "Strict (<)" : "Non-Decreasing (<=)"}`,
    `Panjang LMIS Maksimum: ${r.maxLength}`,
    `Total Solusi Optimal: ${r.totalOptimal}`,
    ...r.subsequences.map((s, idx) => `${idx + 1}. [${s.join(", ")}]`),
  ];
  await navigator.clipboard.writeText(lines.join("\n"));
  const btn = document.getElementById("copyBtn");
  btn.textContent = "Tersalin!";
  setTimeout(() => (btn.textContent = "Salin"), 1400);
});

document.getElementById("exportJsonBtn").addEventListener("click", () => {
  if (!state.result) return;
  const r = state.result;
  const payload = {
    sequence: r.sequence,
    mode: r.strict ? "strict" : "non-decreasing",
    max_length: r.maxLength,
    total_optimal_count: r.totalOptimal,
    subsequences: r.subsequences,
    subsequence_indices: r.pathsIndices,
    dp_lengths: r.dp,
    dag_stats: { vertices: r.sequence.length, edges: r.edges.length },
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "lmis_result.json";
  a.click();
});

document.getElementById("downloadSvgBtn").addEventListener("click", () => {
  const svg = document.getElementById("graphSvg");
  const blob = new Blob([svg.outerHTML], { type: "image/svg+xml;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `lmis_${state.view}.svg`;
  a.click();
});

// Initial run
runAnalysis();
