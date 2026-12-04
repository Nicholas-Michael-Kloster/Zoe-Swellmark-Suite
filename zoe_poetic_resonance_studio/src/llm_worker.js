/**
 * Dedicated Web Worker running @huggingface/transformers on WebGPU (with WASM fallback):
 * 1. Causal LM exact BPE subword surprisal S_t = -log2 P(w_t | context) & top-64 logit extraction.
 * 2. Optional offline Whisper (`onnx-community/whisper-tiny.en`) speech-to-text for Linux WebKitGTK
 *    and Android WebView environments where cloud `webkitSpeechRecognition` is unavailable.
 */

import { AutoTokenizer, AutoModelForCausalLM, pipeline, Tensor, env } from "@huggingface/transformers";

env.allowLocalModels = false;

let activeModelId = null;
let activeBackend = null;
let tokenizer = null;
let causalLM = null;
let asrPipe = null;

async function detectWebGpu() {
  if (typeof navigator === "undefined" || !("gpu" in navigator)) {
    return { supported: false, hasF16: false };
  }
  try {
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) return { supported: false, hasF16: false };
    const hasF16 = Boolean(adapter.features && adapter.features.has("shader-f16"));
    return { supported: true, hasF16 };
  } catch {
    return { supported: false, hasF16: false };
  }
}

function analyzeLogitSlot(data, vocabSize, slotIdx, targetId, captureTopK = true) {
  const base = slotIdx * vocabSize;
  let maxL = -Infinity;
  for (let v = 0; v < vocabSize; v++) {
    const val = data[base + v];
    if (val > maxL) maxL = val;
  }

  let sumExp = 0;
  let weightedZ = 0;
  for (let v = 0; v < vocabSize; v++) {
    const z = data[base + v] - maxL;
    const e = Math.exp(z);
    sumExp += e;
    weightedZ += e * z;
  }

  const logZ = Math.log(sumExp);
  const targetZ = targetId >= 0 && targetId < vocabSize ? data[base + targetId] - maxL : -20;
  const surprisalBits = Math.max(0.05, (logZ - targetZ) / Math.LN2);
  const entropyBits = Math.max(0.05, (logZ - weightedZ / sumExp) / Math.LN2);

  // Exact Accessible Volume A_tau(p) at tau = 0.02 in zero extra exp() calls: z_v > logZ + ln(tau)
  const cutoff02 = logZ + Math.log(0.02);
  let aTau02 = 0;
  for (let v = 0; v < vocabSize; v++) {
    if (data[base + v] - maxL > cutoff02) aTau02++;
  }

  let topLogitsDesc = null;
  let topTokenIds = null;
  let top3 = null;

  if (captureTopK) {
    const topK = Math.min(64, vocabSize);
    const pairs = [];
    // Fast threshold scan for top-64 logits
    const sortedCopy = Float32Array.from(data.subarray(base, base + vocabSize));
    sortedCopy.sort();
    const minTopVal = sortedCopy[vocabSize - topK];
    for (let v = 0; v < vocabSize; v++) {
      const val = data[base + v];
      if (val >= minTopVal) pairs.push([val, v]);
    }
    pairs.sort((a, b) => b[0] - a[0]);
    const sliced = pairs.slice(0, topK);
    topLogitsDesc = sliced.map(p => p[0]);
    topTokenIds = sliced.slice(0, 12).map(p => p[1]);
    top3 = sliced.slice(0, 3).map(([val, id]) => ({
      id,
      prob: Math.exp(val - maxL - logZ)
    }));
  }

  return { surprisalBits, entropyBits, aTau02, topLogitsDesc, topTokenIds, top3 };
}

self.addEventListener("message", async (event) => {
  const msg = event.data;
  if (!msg || !msg.type) return;

  if (msg.type === "CHECK_GPU") {
    const info = await detectWebGpu();
    self.postMessage({ type: "GPU_STATUS", ...info });
    return;
  }

  if (msg.type === "LOAD_LLM") {
    const { modelId, devicePref } = msg;
    try {
      if (causalLM && activeModelId !== modelId && typeof causalLM.dispose === "function") {
        try { await causalLM.dispose(); } catch {}
      }

      const gpu = await detectWebGpu();
      let device = "wasm";
      let dtype = "q8";
      if (devicePref === "webgpu" || (devicePref === "auto" && gpu.supported)) {
        device = "webgpu";
        dtype = modelId.includes("gpt2") ? "fp32" : (gpu.hasF16 ? "q4f16" : "q4");
      }

      const fileProgress = {};
      const progress_callback = (info) => {
        if (info && info.file && typeof info.progress === "number") {
          fileProgress[info.file] = info.progress;
          const vals = Object.values(fileProgress);
          const pct = vals.reduce((a, b) => a + b, 0) / Math.max(1, vals.length);
          self.postMessage({
            type: "PROGRESS",
            text: `Downloading ${info.file.split("/").pop()} (${device.toUpperCase()} ${dtype})`,
            pct
          });
        }
      };

      tokenizer = await AutoTokenizer.from_pretrained(modelId, { progress_callback });
      try {
        causalLM = await AutoModelForCausalLM.from_pretrained(modelId, {
          device,
          dtype,
          progress_callback
        });
      } catch (err) {
        if (device === "webgpu") {
          device = "wasm";
          dtype = "q8";
          causalLM = await AutoModelForCausalLM.from_pretrained(modelId, {
            device: "wasm",
            dtype: "q8",
            progress_callback
          });
        } else {
          throw err;
        }
      }

      activeModelId = modelId;
      activeBackend = `${device.toUpperCase()} · ${dtype}`;
      self.postMessage({ type: "LLM_READY", modelId, backend: activeBackend });
    } catch (err) {
      self.postMessage({ type: "ERROR", error: err?.message || String(err) });
    }
    return;
  }

  if (msg.type === "SCORE_STANZA") {
    if (!tokenizer || !causalLM) return;
    const { runId, words } = msg;
    try {
      const t0 = performance.now();
      let prefixIds = tokenizer.encode("\n", { add_special_tokens: true });
      if (!prefixIds || prefixIds.length === 0) prefixIds = tokenizer.encode("Poem:\n");

      const allIds = Array.from(prefixIds);
      const spans = [];
      for (let i = 0; i < words.length; i++) {
        const w = words[i];
        const sep = i === 0 ? "" : (w.wordIdxInLine === 0 ? "\n" : " ");
        let cIds = tokenizer.encode(sep + w.raw, { add_special_tokens: false });
        if (!cIds || cIds.length === 0) cIds = tokenizer.encode(w.clean || w.raw, { add_special_tokens: false });
        const startPos = allIds.length;
        for (let k = 0; k < cIds.length; k++) allIds.push(cIds[k]);
        spans.push({ startPos, endPos: allIds.length });
      }
      const tail = tokenizer.encode("\n", { add_special_tokens: false });
      if (tail && tail.length > 0) allIds.push(tail[0]);

      const seqLen = allIds.length;
      const input_ids = new Tensor("int64", BigInt64Array.from(allIds, x => BigInt(x)), [1, seqLen]);
      const attention_mask = new Tensor("int64", new BigInt64Array(seqLen).fill(1n), [1, seqLen]);

      const outputs = await causalLM({ input_ids, attention_mask });
      const rawLogits = outputs.logits;
      const floatLogits = rawLogits.type === "float32" ? rawLogits : rawLogits.to("float32");
      const data = floatLogits.data;
      const vocabSize = floatLogits.dims[2];

      const tokenMetrics = spans.map((sp, idx) => {
        let wordBits = 0;
        const pieces = [];
        const pieceBits = [];
        let onsetRes = null;

        for (let pos = sp.startPos; pos < sp.endPos; pos++) {
          const isFirst = pos === sp.startPos;
          const res = analyzeLogitSlot(data, vocabSize, Math.max(0, pos - 1), allIds[pos], isFirst);
          wordBits += res.surprisalBits;
          pieceBits.push(res.surprisalBits);
          pieces.push(tokenizer.decode([allIds[pos]]).replace(/\n/g, "↵").trim() || words[idx].clean);
          if (isFirst) onsetRes = res;
        }

        const isLast = idx === words.length - 1;
        const postSlot = Math.min(seqLen - 1, sp.endPos - 1);
        const postRes = analyzeLogitSlot(data, vocabSize, postSlot, allIds[Math.min(seqLen - 1, sp.endPos)] || 0, isLast);

        const topPredsText = (onsetRes?.top3 || [])
          .map(item => `"${tokenizer.decode([item.id]).replace(/\s+/g, " ").trim() || "↵"}" (${(item.prob * 100).toFixed(1)}%)`)
          .join(" · ");

        const nextWords = isLast && postRes.topTokenIds
          ? postRes.topTokenIds.map(id => tokenizer.decode([id]).trim())
          : null;

        return {
          subwords: pieces,
          subwordLabel: pieces.map((p, k) => `${p} (${pieceBits[k].toFixed(1)}b)`).join(" + "),
          surprisal: +Math.min(26.0, wordBits).toFixed(2),
          hPrior: +(onsetRes?.entropyBits || 4.0).toFixed(2),
          hPost: +postRes.entropyBits.toFixed(2),
          aTau02Prior: onsetRes?.aTau02 || 0,
          topLogitsDesc: onsetRes?.topLogitsDesc || [],
          topPredsText,
          nextLogitsDesc: isLast ? postRes.topLogitsDesc : null,
          nextCandidateWords: nextWords
        };
      });

      self.postMessage({
        type: "STANZA_SCORED",
        runId,
        elapsedMs: Math.round(performance.now() - t0),
        seqLen,
        vocabSize,
        tokenMetrics
      });
    } catch (err) {
      self.postMessage({ type: "ERROR", error: err?.message || String(err) });
    }
    return;
  }

  if (msg.type === "TRANSCRIBE_PCM") {
    // Offline 16kHz Float32Array ASR fallback for Linux WebKitGTK & Android WebView
    try {
      if (!asrPipe) {
        self.postMessage({ type: "ASR_STATUS", status: "Loading offline Whisper-tiny.en..." });
        const gpu = await detectWebGpu();
        asrPipe = await pipeline("automatic-speech-recognition", "onnx-community/whisper-tiny.en", {
          device: gpu.supported ? "webgpu" : "wasm",
          dtype: "q8"
        });
      }
      const out = await asrPipe(msg.pcm16k);
      if (out && out.text) {
        self.postMessage({ type: "ASR_TEXT", text: out.text });
      }
    } catch (err) {
      self.postMessage({ type: "ASR_STATUS", status: `Offline ASR error: ${err?.message || err}` });
    }
  }
});
