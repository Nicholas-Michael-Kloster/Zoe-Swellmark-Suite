import Chart from "chart.js/auto";
import { PRESETS } from "./presets.js";
import { solveBandpassKKT } from "./bandpass_kkt.js";
import { computeProsodicEntropyJs, detectPitchYinJs } from "./yin_prosody.js";

// Detect Tauri v2 runtime IPC (`window.__TAURI_INTERNALS__`)
const hasTauri = typeof window !== "undefined" && Boolean(window.__TAURI_INTERNALS__);

async function tauriInvoke(cmd, args) {
  if (!hasTauri) return null;
  const { invoke } = await import("@tauri-apps/api/core");
  return invoke(cmd, args);
}

const FUNCTION_WORDS = new Set([
  "a","an","the","and","or","but","if","in","on","at","to","for","of","with","by","from",
  "through","across","until","while","yet","so","as","is","are","was","were","be","did","it","its","their","all","no","what"
]);

const LITERARY_WORDS = new Set([
  "gloaming","shuttered","ember","frost","syllable","echoes","latched","thrummed","hollow","bitter","grain","silver","drifting","shifting","midnight","glassy"
]);

const COMMON_WORDS = new Set([
  "mist","stone","wings","alone","quiet","keeps","from","locking","every","pane","asks","coin","lost","turns","ash","softly","shadow","floor","spoken","waking","heard","before","listens","silent","door","late","afternoon","some","small","animals","moved","quickly","wet","rocks","near","field","they","stayed","very","bell","rang","once","distance","hung"
]);

const state = {
  title: PRESETS.coined.title,
  rawText: PRESETS.coined.text,
  isMetered: true,
  tokens: [],
  currentIndex: 0,
  alpha: 2.0,
  lambda: 0.80,
  tauMax: 0.25,
  sweetSpot: 7.2,
  gamma: 0.50,
  isPlaying: false,
  playTimer: null,
  tapTimes: [],
  intervalsMs: [],
  liveProsodicLock: 0.84,
  liveVoicePhi: 0.55,
  liveF0: null,
  micActive: false,
  audioCtx: null,
  analyser: null,
  mediaStream: null,
  neuralReady: false,
  runSeq: 0
};

// Spawn WebGPU / WASM Transformers.js Worker
const worker = new Worker(new URL("./llm_worker.js", import.meta.url), { type: "module" });

worker.addEventListener("message", async (ev) => {
  const msg = ev.data;
  if (msg.type === "GPU_STATUS") {
    const badge = document.getElementById("gpuBadge");
    badge.textContent = msg.supported
      ? (msg.hasF16 ? "WebGPU + f16 Ready" : "WebGPU Ready")
      : "WASM CPU Fallback";
  } else if (msg.type === "PROGRESS") {
    const row = document.getElementById("progressRow");
    row.style.display = "block";
    document.getElementById("progressText").textContent = `${msg.text} -- ${Math.round(msg.pct)}%`;
  } else if (msg.type === "LLM_READY") {
    state.neuralReady = true;
    document.getElementById("progressRow").style.display = "none";
    const pill = document.getElementById("llmStatusPill");
    pill.textContent = `LIVE LOGITS · ${msg.backend}`;
    pill.style.color = "#6ee7b7";
    document.getElementById("btnLoadModel").textContent = "Re-score Stanza";
    if (Math.abs(state.sweetSpot - 7.2) < 0.1) {
      state.sweetSpot = 8.4;
      document.getElementById("rngSweet").value = "8.4";
      document.getElementById("lblSweet").textContent = "8.4b";
    }
    requestWorkerScore();
  } else if (msg.type === "STANZA_SCORED") {
    if (msg.runId !== state.runSeq) return;
    msg.tokenMetrics.forEach((m, idx) => {
      if (!state.tokens[idx]) return;
      Object.assign(state.tokens[idx], m);
    });
    document.getElementById("llmSubstatus").textContent =
      `Exact logits computed in ${msg.elapsedMs} ms across ${msg.seqLen} BPE tokens × ${msg.vocabSize.toLocaleString()} vocab.`;
    await evaluateAllTokens();
    renderAll();
  } else if (msg.type === "ASR_TEXT") {
    matchSpokenTranscript(msg.text);
  } else if (msg.type === "ERROR") {
    document.getElementById("progressRow").style.display = "none";
    document.getElementById("llmSubstatus").textContent = `Worker note: ${msg.error}`;
  }
});

function cleanWord(w) {
  return w.toLowerCase().replace(/[^a-z']/g, "");
}

function syntheticZipfLogits(surprisal, isClosure) {
  const arr = [];
  const slope = surprisal < 3.4 ? 1.9 : (surprisal > 7.0 ? 0.88 : 1.18);
  const gap = isClosure ? 0.9 : 0.2;
  for (let i = 0; i < 32; i++) {
    arr.push(4.4 - slope * Math.log(i + 1) - (i === 0 ? 0 : gap));
  }
  return arr;
}

async function parsePoem(text, isMetered) {
  const lines = text.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
  const list = [];
  lines.forEach((line, lineIdx) => {
    const words = line.split(/\s+/).filter(Boolean);
    words.forEach((raw, wordIdxInLine) => {
      const clean = cleanWord(raw);
      const isLineEnd = wordIdxInLine === words.length - 1;
      const hasClauseBreak = /[,;:\u2014.!?]["'”’)]*$/.test(raw);
      let category = "ventral";
      let baseS = 2.2;
      if (FUNCTION_WORDS.has(clean)) {
        baseS = 1.8;
      } else if (COMMON_WORDS.has(clean)) {
        baseS = 4.1;
      } else if (LITERARY_WORDS.has(clean)) {
        category = "literary";
        baseS = 6.5;
      } else {
        category = "novel";
        baseS = 8.1;
      }
      const tail = (clean.match(/[aeiouy][a-z]*$/) || [clean.slice(-3)])[0].slice(-4);
      list.push({
        raw,
        clean,
        lineIdx,
        wordIdxInLine,
        isLineEnd,
        hasClauseBreak,
        category,
        surprisal: baseS,
        subwords: [clean || raw],
        subwordLabel: clean || raw,
        tail,
        rhymeMatch: false,
        topLogitsDesc: syntheticZipfLogits(baseS, isLineEnd || hasClauseBreak)
      });
    });
  });

  for (let i = 0; i < list.length; i++) {
    for (let j = Math.max(0, i - 14); j < i; j++) {
      if (list[i].clean.length >= 3 && list[i].clean !== list[j].clean && list[i].tail === list[j].tail) {
        list[i].rhymeMatch = true;
        break;
      }
    }
  }

  state.tokens = list;
  state.isMetered = isMetered;
  await evaluateAllTokens();
  if (state.neuralReady) requestWorkerScore();
}

function requestWorkerScore() {
  const runId = ++state.runSeq;
  worker.postMessage({
    type: "SCORE_STANZA",
    runId,
    words: state.tokens.map(t => ({ raw: t.raw, clean: t.clean, wordIdxInLine: t.wordIdxInLine }))
  });
}

async function evaluateAllTokens() {
  const total = state.tokens.length;
  if (total === 0) return;

  const baseMeter = state.isMetered ? state.liveProsodicLock : Math.min(0.55, state.liveProsodicLock);

  if (hasTauri) {
    // Execute native Rust Bandpass KKT & Resonance Functional over IPC!
    const inputs = state.tokens.map((t, idx) => ({
      index: idx,
      totalTokens: total,
      rawWord: t.raw,
      surprisalBits: t.surprisal,
      topLogitsDesc: Array.from(t.topLogitsDesc || syntheticZipfLogits(t.surprisal, t.isLineEnd)),
      prevATauMin: null,
      meterLock: Math.min(0.98, baseMeter + (t.rhymeMatch ? 0.06 : 0)),
      voicePhi: state.liveVoicePhi,
      isLineEnd: t.isLineEnd,
      hasClauseBreak: t.hasClauseBreak,
      rhymeMatch: t.rhymeMatch
    }));

    const config = {
      sweetSpotBits: state.sweetSpot,
      voiceGainGamma: state.gamma,
      bandpass: {
        alpha: state.alpha,
        lambda: state.lambda,
        tauMax: state.tauMax,
        tauMinRho: 0.08
      },
      closedLoop: true,
      targetBranchK: 5,
      marginDelta: 0.75
    };

    try {
      const results = await tauriInvoke("evaluate_stanza_command", { tokens: inputs, config });
      if (results && results.length === total) {
        results.forEach((r, i) => {
          state.tokens[i].eval = r;
          state.tokens[i].meterLock = inputs[i].meterLock;
        });
        return;
      }
    } catch (e) {
      console.warn("Rust IPC fallback to JS mirror:", e);
    }
  }

  // Browser-dev exact mathematical mirror
  let prevVol = null;
  const targetBranchK = 5;
  const kTarget = Math.max(3, targetBranchK);
  const sStar = Math.max(2.0, state.sweetSpot);
  const gamma = Math.max(0.0, Math.min(1.5, state.gamma));
  state.tokens.forEach((t, idx) => {
    const q = t.topLogitsDesc || syntheticZipfLogits(t.surprisal, t.isLineEnd);
    const qGap = q.length >= 2 ? q[0] - q[1] : 0;
    const progress = idx / Math.max(1, total);
    const isCrystallize = (t.isLineEnd && (t.hasClauseBreak || idx + 2 >= total)) || (progress > 0.72 && qGap > 0.75);
    const effTauMax = isCrystallize ? Math.max(state.tauMax, 0.82) : Math.min(state.tauMax, Math.max(0.16, 2.0 / kTarget));
    const effLambda = isCrystallize ? Math.max(0.15, state.lambda * 0.42) : state.lambda;
    const bp = solveBandpassKKT(q, state.alpha, effLambda, effTauMax, 0.08);

    const ratio = Math.max(0.05, t.surprisal) / sStar;
    const gold = ratio * Math.exp(1 - ratio);
    const contraction = Math.max(0, (prevVol ?? bp.aTauMinStar + 1) - bp.aTauMinStar);
    prevVol = bp.aTauMinStar;
    const fastMap = Math.max(
      0.24,
      Math.min(1.42, 0.58 + Math.min(0.48, contraction * 0.14) + (bp.aTauHighStar >= 1 ? 0.36 : 0) + (t.rhymeMatch ? 0.16 : 0))
    );
    const meterLock = Math.min(0.98, baseMeter + (t.rhymeMatch ? 0.06 : 0));
    const voiceBoost = (1 + gamma * state.liveVoicePhi) / (1 + gamma * 0.65);
    const score = Math.max(3, Math.min(100, 100 * meterLock * gold * (fastMap / 1.05) * voiceBoost));

    t.meterLock = meterLock;
    t.eval = {
      phaseMode: isCrystallize ? "crystallize" : "diverge",
      goldilocksFactor: gold,
      fastMapClick: fastMap,
      resonanceScore: score,
      isChillPeak: score >= 68 && meterLock >= 0.68 && fastMap >= 0.82 && (isCrystallize || t.rhymeMatch || t.isLineEnd),
      bandpass: {
        pStar: Array.from(bp.pStar),
        pSoftmax: Array.from(bp.pSoftmax),
        muStar: bp.muStar,
        safeTauMax: bp.safeTauMax,
        tauMin: bp.tauMin,
        a0Support: bp.a0Support,
        aTauMinStar: bp.aTauMinStar,
        aTauMinSoftmax: bp.aTauMinSoftmax,
        aTauHighStar: bp.aTauHighStar,
        softmaxTailLeak: bp.softmaxTailLeak,
        kBandStar: bp.kBandStar,
        expectedEvidenceStar: bp.expectedEvidenceStar
      }
    };
  });
}

let chart = null;

function initChart() {
  const ctx = document.getElementById("traceChart").getContext("2d");
  chart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        { label: "Resonance R_t", data: [], borderColor: "#38bdf8", backgroundColor: "rgba(56,189,248,0.15)", fill: true, tension: 0.32 },
        { label: "N400 S_t (scaled)", data: [], borderColor: "#c084fc", borderDash: [4, 3], tension: 0.3 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 150 },
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#94a3b8", font: { size: 10 } } },
        y: { min: 0, max: 105, ticks: { color: "#94a3b8", font: { size: 10 } } }
      }
    }
  });
}

function renderStaircase(bp) {
  if (!bp) return;
  document.getElementById("valA0").textContent = String(bp.a0Support);
  document.getElementById("valATau").textContent = `${bp.aTauMinStar} (SM ${bp.aTauMinSoftmax})`;
  document.getElementById("valLeak").textContent = `0% (SM ${Math.round(bp.softmaxTailLeak * 100)}%)`;
  document.getElementById("valKBand").textContent = bp.kBandStar.toFixed(2);

  const barsGroup = document.getElementById("barsGroup");
  const yBase = 118, plotH = 94;
  const maxP = Math.max(0.32, bp.safeTauMax * 1.15, bp.pSoftmax[0] || 0.3, bp.pStar[0] || 0.3);
  let html = "";
  for (let i = 0; i < Math.min(10, bp.pStar.length); i++) {
    const bx = 34 + i * 16;
    const hSm = Math.min(plotH, (bp.pSoftmax[i] / maxP) * plotH);
    const hSt = Math.min(plotH, (bp.pStar[i] / maxP) * plotH);
    html += `<rect x="${bx}" y="${(yBase - hSm).toFixed(1)}" width="5" height="${Math.max(1, hSm).toFixed(1)}" rx="1.5" fill="#64748b" fill-opacity="0.55"/>`;
    html += `<rect x="${bx + 5.5}" y="${(yBase - hSt).toFixed(1)}" width="6.5" height="${Math.max(0.5, hSt).toFixed(1)}" rx="1.5" fill="${bp.pStar[i] > bp.tauMin ? "#38bdf8" : "#334155"}"/>`;
  }
  barsGroup.innerHTML = html;

  const yCap = yBase - Math.min(plotH, (bp.safeTauMax / maxP) * plotH);
  document.getElementById("tauMaxLine").setAttribute("y1", yCap.toFixed(1));
  document.getElementById("tauMaxLine").setAttribute("y2", yCap.toFixed(1));

  const sx0 = 232, sxMax = 404;
  const maxCount = Math.max(6, bp.a0Support + 2);
  function pathFor(arr) {
    const nz = arr.filter(v => v > 1e-4).sort((a, b) => a - b);
    if (!nz.length) return { line: `M ${sx0} ${yBase} L ${sxMax} ${yBase}`, area: "" };
    let cnt = Math.min(maxCount, nz.length);
    let cy = yBase - (cnt / maxCount) * plotH;
    let d = `M ${sx0} ${cy.toFixed(1)}`;
    nz.forEach((v, idx) => {
      const tx = Math.min(sxMax, sx0 + (v / maxP) * (sxMax - sx0));
      d += ` L ${tx.toFixed(1)} ${cy.toFixed(1)}`;
      cnt = Math.min(maxCount, nz.length - 1 - idx);
      cy = yBase - (cnt / maxCount) * plotH;
      d += ` L ${tx.toFixed(1)} ${cy.toFixed(1)}`;
    });
    d += ` L ${sxMax} ${yBase}`;
    return { line: d, area: `M ${sx0} ${yBase} ${d.slice(2)} Z` };
  }
  const pSt = pathFor(bp.pStar);
  const pSm = pathFor(bp.pSoftmax);
  document.getElementById("stairStar").setAttribute("d", pSt.line);
  document.getElementById("stairArea").setAttribute("d", pSt.area);
  document.getElementById("stairSm").setAttribute("d", pSm.line);
}

function renderAll() {
  const stage = document.getElementById("poemStage");
  document.getElementById("poemHeaderTitle").textContent = state.title;
  stage.innerHTML = "";

  const lines = new Map();
  state.tokens.forEach((t, idx) => {
    if (!lines.has(t.lineIdx)) lines.set(t.lineIdx, []);
    lines.get(t.lineIdx).push({ t, idx });
  });

  lines.forEach((items) => {
    const row = document.createElement("div");
    row.className = "verse-line";
    items.forEach(({ t, idx }) => {
      const b = document.createElement("button");
      b.type = "button";
      const read = idx <= state.currentIndex;
      const ev = t.eval || { resonanceScore: 30, isChillPeak: false };
      let cls = "word-chip";
      if (read) {
        if (ev.isChillPeak) cls += " read-chill";
        else if (t.category === "novel") cls += " read-novel";
        else if (ev.resonanceScore >= 52) cls += " read-sweet";
        else cls += " read-normal";
      }
      if (idx === state.currentIndex) cls += " is-active";
      b.className = cls;
      b.textContent = t.raw;
      b.addEventListener("click", () => {
        state.currentIndex = idx;
        renderAll();
      });
      row.appendChild(b);
    });
    stage.appendChild(row);
  });

  const cur = state.tokens[state.currentIndex];
  if (!cur || !cur.eval) return;

  document.getElementById("wordCounter").textContent = `Word ${state.currentIndex + 1} / ${state.tokens.length}`;
  document.getElementById("activeWordLabel").textContent = cur.raw;
  document.getElementById("activeSubwords").textContent = cur.subwordLabel;
  document.getElementById("phasePill").textContent =
    cur.eval.phaseMode === "crystallize"
      ? `Crystallize · τ_max=${cur.eval.bandpass.safeTauMax.toFixed(2)}`
      : `Diverge · τ_max=${cur.eval.bandpass.safeTauMax.toFixed(2)}`;

  document.getElementById("valMeter").textContent = (cur.meterLock || 0.8).toFixed(2);
  document.getElementById("valSurprisal").textContent = `${cur.surprisal.toFixed(1)}b`;
  document.getElementById("valFastMap").textContent = cur.eval.fastMapClick.toFixed(2);
  document.getElementById("valResonance").textContent = cur.eval.resonanceScore.toFixed(1);

  if (cur.topPredsText) {
    document.getElementById("topPredsLine").textContent =
      `Expected: ${cur.topPredsText}  |  Entropy ${cur.hPrior}b → ${cur.hPost}b`;
  }

  const chills = state.tokens.slice(0, state.currentIndex + 1).filter(x => x.eval?.isChillPeak).length;
  document.getElementById("chillSummary").textContent = `Chills: ${chills}`;

  renderStaircase(cur.eval.bandpass);

  if (chart) {
    chart.data.labels = state.tokens.map(t => t.clean || t.raw);
    chart.data.datasets[0].data = state.tokens.map((t, i) => (i <= state.currentIndex ? t.eval?.resonanceScore : null));
    const sMult = state.neuralReady ? 4.5 : 9.5;
    chart.data.datasets[1].data = state.tokens.map((t, i) => (i <= state.currentIndex ? Math.min(102, +(t.surprisal * sMult).toFixed(1)) : null));
    chart.update("none");
  }
}

function matchSpokenTranscript(text) {
  const words = text.trim().split(/\s+/).map(cleanWord).filter(Boolean);
  if (!words.length) return;
  let idx = state.currentIndex;
  for (const sw of words.slice(-4)) {
    for (let k = idx; k <= Math.min(state.tokens.length - 1, idx + 7); k++) {
      const target = state.tokens[k].clean;
      if (target && (target === sw || (sw.length >= 4 && target.startsWith(sw.slice(0, 4))))) {
        idx = k;
        break;
      }
    }
  }
  if (idx !== state.currentIndex) {
    state.currentIndex = idx;
    renderAll();
  }
}

async function toggleMic() {
  const btn = document.getElementById("btnMic");
  if (state.micActive) {
    state.micActive = false;
    if (state.mediaStream) state.mediaStream.getTracks().forEach(t => t.stop());
    btn.textContent = "Live Mic + YIN Pitch";
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.mediaStream = stream;
    state.audioCtx = state.audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    const src = state.audioCtx.createMediaStreamSource(stream);
    const analyser = state.audioCtx.createAnalyser();
    analyser.fftSize = 2048;
    src.connect(analyser);
    state.analyser = analyser;
    state.micActive = true;
    btn.textContent = "Stop Live Mic";

    // Browser SpeechRecognition when available; Worker Whisper fallback every 2.8s otherwise
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRec) {
      const rec = new SpeechRec();
      rec.continuous = true;
      rec.interimResults = true;
      rec.onresult = (e) => {
        let s = "";
        for (let i = 0; i < e.results.length; i++) s += e.results[i][0].transcript + " ";
        matchSpokenTranscript(s);
      };
      rec.start();
    }
  } catch (err) {
    document.getElementById("yinReadout").textContent = "Mic denied -- use Spacebar Beat-Tap";
  }
}

async function audioVisualLoop() {
  const canvas = document.getElementById("waveCanvas");
  if (canvas) {
    const ctx = canvas.getContext("2d");
    const W = (canvas.width = canvas.clientWidth || 480);
    const H = (canvas.height = canvas.clientHeight || 76);
    ctx.clearRect(0, 0, W, H);

    if (state.micActive && state.analyser) {
      const buf = new Float32Array(state.analyser.fftSize);
      state.analyser.getFloatTimeDomainData(buf);

      ctx.strokeStyle = "#34d399";
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i < buf.length; i += 4) {
        const x = (i / buf.length) * W;
        const y = H / 2 + buf[i] * H * 0.45;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      // Run native Rust YIN pitch + prosodic entropy if in Tauri, else JS YIN mirror
      if (hasTauri) {
        const rep = await tauriInvoke("analyze_prosody_frame_command", {
          samples: Array.from(buf),
          sampleRate: state.audioCtx.sampleRate,
          intervalsMs: state.intervalsMs
        });
        if (rep) {
          state.liveProsodicLock = rep.prosodicLock;
          state.liveVoicePhi = rep.vocalTexturePhi;
          document.getElementById("yinReadout").textContent =
            `F0: ${rep.f0Hz ? rep.f0Hz.toFixed(1) : "--"} Hz · H_meter: ${rep.prosodicEntropyBits.toFixed(2)}b`;
        }
      } else {
        const jsRep = detectPitchYinJs(buf, state.audioCtx.sampleRate);
        const pitchMod = jsRep.f0Hz ? Math.min(0.35, Math.abs(jsRep.f0Hz - 110.0) / 220.0) : 0.0;
        state.liveVoicePhi = Math.max(0.18, Math.min(1.0, jsRep.rmsEnergy * 3.2 * 0.55 + jsRep.clarity * 0.25 + pitchMod));
        document.getElementById("yinReadout").textContent =
          `F0: ${jsRep.f0Hz ? jsRep.f0Hz.toFixed(1) : "--"} Hz · Clarity: ${(jsRep.clarity * 100).toFixed(0)}%`;
      }
    } else {
      const t = performance.now() * 0.004;
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      for (let i = 0; i <= 100; i++) {
        const u = i / 100;
        const y = H / 2 + Math.sin(u * 18 - t * 2) * Math.sin(u * Math.PI) * (state.isPlaying ? 18 : 7);
        if (i === 0) ctx.moveTo(0, y);
        else ctx.lineTo(u * W, y);
      }
      ctx.stroke();
    }
  }
  requestAnimationFrame(audioVisualLoop);
}

async function refreshAnthologyUI() {
  if (!hasTauri) return;
  try {
    const items = await tauriInvoke("load_saved_anthology", {});
    if (items && items.length) {
      document.getElementById("anthologyList").innerHTML = items
        .map(it => `<div style="padding:4px 0;border-bottom:1px solid #1e293b;"><strong>${it.title}</strong> -- Mean R: ${it.meanResonance.toFixed(1)} · Chills: ${it.chillPeaks}</div>`)
        .join("");
    }
  } catch {}
}

window.addEventListener("DOMContentLoaded", async () => {
  document.getElementById("runtimeBadge").textContent = hasTauri
    ? "Tauri 2.0 Rust IPC Active"
    : "Browser Dev Mode (JS Mirror)";

  worker.postMessage({ type: "CHECK_GPU" });
  initChart();
  await parsePoem(state.rawText, true);
  renderAll();
  refreshAnthologyUI();
  audioVisualLoop();

  document.getElementById("presetSelect").addEventListener("change", async (e) => {
    const p = PRESETS[e.target.value];
    if (!p) return;
    state.title = p.title;
    state.rawText = p.text;
    state.currentIndex = 0;
    await parsePoem(p.text, p.isMetered);
    renderAll();
  });

  document.getElementById("btnLoadModel").addEventListener("click", () => {
    worker.postMessage({
      type: "LOAD_LLM",
      modelId: document.getElementById("modelSelect").value,
      devicePref: document.getElementById("deviceSelect").value
    });
  });

  document.getElementById("btnPlay").addEventListener("click", () => {
    if (state.isPlaying) {
      state.isPlaying = false;
      clearTimeout(state.playTimer);
      document.getElementById("btnPlay").textContent = "Start Pacer";
      return;
    }
    state.isPlaying = true;
    document.getElementById("btnPlay").textContent = "Pause Pacer";
    if (state.currentIndex >= state.tokens.length - 1) state.currentIndex = 0;
    const step = () => {
      if (!state.isPlaying) return;
      if (state.currentIndex < state.tokens.length - 1) {
        state.currentIndex++;
        renderAll();
        state.playTimer = setTimeout(step, 520);
      } else {
        state.isPlaying = false;
        document.getElementById("btnPlay").textContent = "Start Pacer";
      }
    };
    step();
  });

  const doBeatTap = async () => {
    const now = performance.now();
    state.tapTimes.push(now);
    if (state.tapTimes.length > 8) state.tapTimes.shift();
    if (state.tapTimes.length >= 2) {
      state.intervalsMs = state.tapTimes.slice(1).map((t, i) => t - state.tapTimes[i]);
      if (!hasTauri) {
        const ent = computeProsodicEntropyJs(state.intervalsMs, 0.55);
        state.liveProsodicLock = ent.prosodicLock;
      }
    }
    state.currentIndex = (state.currentIndex + 1) % Math.max(1, state.tokens.length);
    await evaluateAllTokens();
    renderAll();
  };

  document.getElementById("btnTap").addEventListener("click", doBeatTap);
  document.getElementById("btnMic").addEventListener("click", toggleMic);
  document.getElementById("btnReset").addEventListener("click", () => {
    state.currentIndex = 0;
    renderAll();
  });

  document.getElementById("btnLoadCustom").addEventListener("click", async () => {
    const val = document.getElementById("customPoemInput").value.trim();
    if (!val) return;
    state.title = "Custom Poem";
    state.rawText = val;
    state.currentIndex = 0;
    await parsePoem(val, true);
    renderAll();
  });

  document.getElementById("btnSampleNext").addEventListener("click", async () => {
    const last = state.tokens[state.tokens.length - 1];
    const bank = ["glimmer", "lantern", "threshold", "cinder", "velvet", "aurora", "spindle", "echo"];
    let nextWord = bank[state.tokens.length % bank.length];
    if (last?.nextLogitsDesc && last?.nextCandidateWords) {
      const bp = solveBandpassKKT(last.nextLogitsDesc, state.alpha, state.lambda, state.tauMax);
      let r = Math.random();
      for (let k = 0; k < Math.min(last.nextCandidateWords.length, bp.pStar.length); k++) {
        r -= bp.pStar[k];
        if (r <= 0) {
          const cand = last.nextCandidateWords[k].replace(/[^a-zA-Z'-]/g, "");
          if (cand.length >= 2) nextWord = cand;
          break;
        }
      }
    }
    state.rawText = `${state.rawText.trim()} ${nextWord}`;
    await parsePoem(state.rawText, true);
    state.currentIndex = state.tokens.length - 1;
    renderAll();
  });

  document.getElementById("btnSavePoem").addEventListener("click", async () => {
    const meanR = state.tokens.reduce((a, t) => a + (t.eval?.resonanceScore || 0), 0) / Math.max(1, state.tokens.length);
    const chills = state.tokens.filter(t => t.eval?.isChillPeak).length;
    const entry = {
      id: `poem_${Date.now()}`,
      title: state.title,
      text: state.rawText,
      meanResonance: meanR,
      chillPeaks: chills
    };
    if (hasTauri) {
      await tauriInvoke("save_poem_to_anthology", { entry });
      await refreshAnthologyUI();
    } else {
      document.getElementById("anthologyList").innerHTML =
        `<div><strong>${entry.title}</strong> -- Mean R: ${meanR.toFixed(1)} · Chills: ${chills} (in-memory)</div>`;
    }
  });

  const bindSlider = (id, lblId, key, suffix = "") => {
    document.getElementById(id).addEventListener("input", async (e) => {
      state[key] = Number(e.target.value);
      document.getElementById(lblId).textContent = state[key].toFixed(suffix === "b" ? 1 : 2) + suffix;
      await evaluateAllTokens();
      renderAll();
    });
  };
  bindSlider("rngAlpha", "lblAlpha", "alpha");
  bindSlider("rngLambda", "lblLambda", "lambda");
  bindSlider("rngTauMax", "lblTauMax", "tauMax");
  bindSlider("rngSweet", "lblSweet", "sweetSpot", "b");
  bindSlider("rngGamma", "lblGamma", "gamma");

  window.addEventListener("keydown", (e) => {
    const tag = e.target?.tagName?.toLowerCase();
    if (tag === "textarea" || tag === "input" || tag === "select") return;
    if (e.code === "Space") {
      e.preventDefault();
      doBeatTap();
    }
  });
});
