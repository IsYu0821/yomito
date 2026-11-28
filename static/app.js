const form = document.querySelector("#translation-form");
const sourceText = document.querySelector("#source-text");
const translateButton = document.querySelector("#translate-button");
const buttonLabel = document.querySelector("#translate-button-label");
const charCount = document.querySelector("#char-count");
const outputPanel = document.querySelector("#output-panel");
const outputEmpty = document.querySelector("#output-empty");
const loadingState = document.querySelector("#loading-state");
const outputResult = document.querySelector("#output-result");
const errorMessage = document.querySelector("#error-message");
const statusMessage = document.querySelector("#status-message");
const evidence = document.querySelector("#evidence");
const toast = document.querySelector("#toast");
const speakButton = document.querySelector("#speak-button");
let currentResult = null;
let activeController = null;
let toastTimer = null;

function updateInputState() {
  const length = Array.from(sourceText.value).length;
  charCount.textContent = String(length);
  charCount.parentElement.classList.toggle("over-limit", length > 900);
  translateButton.disabled = length === 0;
  if (currentResult && sourceText.value.trim() !== currentResult.source) {
    outputPanel.classList.add("is-stale");
    statusMessage.textContent = "入力が変更されました。もう一度翻訳してください。";
  } else {
    outputPanel.classList.remove("is-stale");
  }
}

function setLoading(loading) {
  outputPanel.setAttribute("aria-busy", String(loading));
  translateButton.classList.toggle("is-loading", loading);
  translateButton.disabled = loading || sourceText.value.trim().length === 0;
  buttonLabel.textContent = loading ? "翻訳中…" : "翻訳する";
  errorMessage.hidden = true;
  if (loading) {
    outputEmpty.hidden = true;
    outputResult.hidden = true;
    loadingState.hidden = false;
    evidence.hidden = true;
    statusMessage.textContent = "英語を翻訳し、発音を解析しています…";
  } else {
    loadingState.hidden = true;
  }
}

function showError(message) {
  outputEmpty.hidden = true;
  outputResult.hidden = true;
  loadingState.hidden = true;
  errorMessage.textContent = message;
  errorMessage.hidden = false;
  statusMessage.textContent = "翻訳を完了できませんでした。";
}

function showToast(message) {
  toast.textContent = message;
  toast.hidden = false;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => { toast.hidden = true; }, 2400);
}

function formatPhonemes(phonemes) {
  return phonemes.length ? phonemes.map((phoneme) => `/${phoneme}/`).join("、") : "なし";
}

function renderWarnings(warnings) {
  const list = document.querySelector("#warning-list");
  list.replaceChildren(...warnings.map((warning) => {
    const item = document.createElement("li");
    item.textContent = warning;
    return item;
  }));
}

function renderResult(result) {
  currentResult = result;
  outputPanel.classList.remove("is-stale");
  document.querySelector("#english-text").textContent = result.translation;
  document.querySelector("#reading-text").textContent = result.reading;
  const provider = document.querySelector("#provider-badge");
  provider.textContent = result.provider;
  provider.classList.toggle("external", !result.offline);
  document.querySelector("#provider-privacy").textContent = result.offline
    ? "入力テキストは外部送信されません"
    : "DeepL に入力テキストを送信します";
  document.querySelector("#ipa-text").textContent = result.pronunciation.ipa;
  document.querySelector("#pronunciation-engine").textContent =
    `${result.pronunciation.engine}・${result.pronunciation.voice}`;
  const pronunciation = result.pronunciation;
  document.querySelector("#coverage-status").textContent =
    `${pronunciation.mapped_phonemes} / ${pronunciation.total_phonemes} 音素を変換`;
  document.querySelector("#unsupported-status").textContent = formatPhonemes(pronunciation.unsupported);
  document.querySelector("#approximate-status").textContent = formatPhonemes(pronunciation.approximate);
  document.querySelector("#unknown-status").textContent =
    pronunciation.unknown_words.length ? pronunciation.unknown_words.join("、") : "未検出";
  document.querySelector("#heteronym-status").textContent =
    pronunciation.heteronyms.length ? pronunciation.heteronyms.join("、") : "未検出";
  document.querySelector("#notice-text").textContent = result.notice;
  renderWarnings(result.warnings);
  outputResult.hidden = false;
  outputEmpty.hidden = true;
  evidence.hidden = false;
  statusMessage.textContent = "翻訳とカタカナ読みを表示しました。";
}

async function requestTranslation() {
  const text = sourceText.value.trim();
  if (!text) {
    sourceText.focus();
    return;
  }
  if (activeController) activeController.abort();
  const controller = new AbortController();
  activeController = controller;
  setLoading(true);
  try {
    const response = await fetch("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      signal: controller.signal,
    });
    const payload = await response.json();
    if (!response.ok) {
      let message = "翻訳に失敗しました。時間をおいてお試しください。";
      if (typeof payload.detail === "string") message = payload.detail;
      if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
        message = payload.detail[0].msg.replace("Value error, ", "");
      }
      throw new Error(message);
    }
    renderResult(payload);
  } catch (error) {
    if (error.name !== "AbortError") {
      showError(error.message || "翻訳に失敗しました。時間をおいてお試しください。");
    }
  } finally {
    if (activeController === controller) {
      activeController = null;
      setLoading(false);
    }
  }
}

async function copyText(text, label) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.className = "copy-helper";
    document.body.appendChild(helper);
    helper.select();
    const copied = document.execCommand("copy");
    helper.remove();
    if (!copied) throw new Error("copy failed");
  }
  showToast(`${label}をコピーしました`);
}

function stopSpeech() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  speakButton.setAttribute("aria-pressed", "false");
  speakButton.lastChild.textContent = " 発音を再生";
}

function speakTranslation() {
  if (!currentResult) return;
  if (!("speechSynthesis" in window)) {
    showToast("このブラウザーは音声再生に対応していません");
    return;
  }
  if (speakButton.getAttribute("aria-pressed") === "true") {
    stopSpeech();
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(currentResult.translation);
  utterance.lang = "en-US";
  utterance.rate = 0.88;
  const voices = window.speechSynthesis.getVoices();
  const voice = voices.find((item) => item.lang === "en-US")
    || voices.find((item) => item.lang.startsWith("en"));
  if (voice) utterance.voice = voice;
  utterance.onend = stopSpeech;
  utterance.onerror = () => {
    stopSpeech();
    showToast("音声を再生できませんでした");
  };
  speakButton.setAttribute("aria-pressed", "true");
  speakButton.lastChild.textContent = " 再生を停止";
  window.speechSynthesis.speak(utterance);
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  requestTranslation();
});
sourceText.addEventListener("input", updateInputState);
sourceText.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    requestTranslation();
  }
});
document.querySelectorAll("[data-sample]").forEach((button) => {
  button.addEventListener("click", () => {
    sourceText.value = button.dataset.sample;
    updateInputState();
    requestTranslation();
  });
});
document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", () => {
    if (!currentResult) return;
    const isEnglish = button.dataset.copy === "english";
    copyText(isEnglish ? currentResult.translation : currentResult.reading, isEnglish ? "英語" : "カタカナ読み");
  });
});
speakButton.addEventListener("click", speakTranslation);
window.addEventListener("beforeunload", stopSpeech);

fetch("/api/health")
  .then((response) => response.json())
  .then((health) => {
    document.querySelector("#privacy-label").textContent = health.translation_offline
      ? "標準はオフライン翻訳"
      : "DeepLを使用中";
  })
  .catch(() => {});

updateInputState();
