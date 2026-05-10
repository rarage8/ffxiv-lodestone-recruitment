const recruitmentBody = document.getElementById("recruitmentBody");
const warningBox = document.getElementById("warningBox");
const refreshButton = document.getElementById("refreshButton");
const cancelRefreshButton = document.getElementById("cancelRefreshButton");
const countValue = document.getElementById("countValue");
const generatedAtValue = document.getElementById("generatedAtValue");
const statusChip = document.getElementById("statusChip");
const loadedCountChip = document.getElementById("loadedCountChip");
const themeToggleButton = document.getElementById("themeToggleButton");
const roleChart = document.getElementById("roleChart");
const MAX_DISPLAY_COUNT = 100;
let refreshPollingTimer = null;
const ALLOWED_CONTENTS = [
  "絶妖星乱舞",
  "絶もうひとつの未来",
  "絶オメガ検証戦",
  "絶アレキサンダー討滅戦",
  "絶バハムート討滅戦",
  "絶竜詩戦争",
  "絶アルテマウェポン破壊作戦",
];

const ROLE_BUCKETS = [
  { key: "tank", label: "TANK" },
  { key: "ph", label: "PH" },
  { key: "bh", label: "BH" },
  { key: "melee", label: "MELEE" },
  { key: "ranged", label: "Ranged" },
  { key: "caster", label: "Caster" },
];

const ROLE_SLOTS = [
  { key: "MT", bucket: "tank" },
  { key: "ST", bucket: "tank" },
  { key: "PH", bucket: "ph" },
  { key: "BH", bucket: "bh" },
  { key: "D1", bucket: "melee" },
  { key: "D2", bucket: "melee" },
  { key: "D3", bucket: "ranged" },
  { key: "D4", bucket: "caster" },
];

function parseTimeToken(token) {
  const match = String(token).match(/(\d{1,2})(?:[:：時](\d{1,2}))?/);
  if (!match) return null;
  return {
    hour: Number(match[1]),
    minute: Number(match[2] || 0),
  };
}

function normalizeContent(value, title = "") {
  const raw = `${value || ""}\n${title || ""}`.trim();
  if (!raw) return "";
  if (raw.includes("絶ケフカ") || raw.includes("妖星乱舞")) return "絶妖星乱舞";
  if (raw.includes("絶エデン") || raw.includes("もうひとつの未来")) return "絶もうひとつの未来";
  if (raw.includes("絶オメガ") || raw.includes("オメガ検証戦")) return "絶オメガ検証戦";
  if (raw.includes("絶アレキ") || raw.includes("アレキサンダー討滅戦")) return "絶アレキサンダー討滅戦";
  if (raw.includes("絶バハ") || raw.includes("バハムート討滅戦")) return "絶バハムート討滅戦";
  if (raw.includes("絶竜詩") || raw.includes("竜詩戦争")) return "絶竜詩戦争";
  if (raw.includes("絶アルテマ") || raw.includes("アルテマウェポン破壊作戦")) return "絶アルテマウェポン破壊作戦";
  return ALLOWED_CONTENTS.find((content) => raw.includes(content)) || "";
}

function normalizeMonthExpression(text) {
  return text
    .replace(/ヶ月半/g, ".5か月")
    .replace(/ヵ月半/g, ".5か月")
    .replace(/カ月半/g, ".5か月")
    .replace(/か月半/g, ".5か月")
    .replace(/ヶ月/g, "か月")
    .replace(/ヵ月/g, "か月")
    .replace(/カ月/g, "か月");
}

function compactClearGoal(text) {
  if (!text) return "未記載";
  const raw = String(text).trim();
  const normalized = normalizeMonthExpression(raw);
  if (raw.includes("パッチ内")) return "パッチ内";
  if (raw.includes("なるべく早く")) return "早め";

  const monthRange = normalized.match(/(\d+(?:\.\d+)?)\s*(?:[～〜-]\s*(\d+(?:\.\d+)?))?\s*か月/);
  if (monthRange) {
    const start = monthRange[1];
    const end = monthRange[2];
    if (end) return raw.includes("以内") || raw.includes("内") ? `${start}-${end}月内` : `${start}-${end}月`;
    return raw.includes("以内") || raw.includes("内") ? `${start}月内` : `${start}月`;
  }

  const weekRange = raw.match(/(\d+)\s*(?:[～〜-]\s*(\d+))?\s*週間/);
  if (weekRange) {
    const start = weekRange[1];
    const end = weekRange[2];
    if (end) return raw.includes("以内") || raw.includes("内") ? `${start}-${end}週内` : `${start}-${end}週`;
    return raw.includes("以内") || raw.includes("内") ? `${start}週内` : `${start}週`;
  }

  const dayRange = raw.match(/(\d+)\s*(?:[～〜-]\s*(\d+))?\s*日/);
  if (dayRange) {
    const start = dayRange[1];
    const end = dayRange[2];
    if (end) return raw.includes("以内") || raw.includes("内") ? `${start}-${end}日内` : `${start}-${end}日`;
    return raw.includes("以内") ? `${start}日内` : `${start}日`;
  }

  return raw.slice(0, 7);
}

function compactReclearPlan(text) {
  if (!text) return "未記載";
  const raw = String(text).trim();
  const rangeMatch = raw.match(/(\d+)\s*[～〜\-]\s*(\d+)\s*周/);
  if (rangeMatch) return `${rangeMatch[1]}～${rangeMatch[2]}周`;
  const countMatch = raw.match(/(\d+)\s*周/);
  if (countMatch) return `${countMatch[1]}周`;
  const countTimesMatch = raw.match(/(\d+)\s*回/);
  if (countTimesMatch) return `${countTimesMatch[1]}回以上`;
  if (raw.includes("1周") || raw.includes("1回")) return "1周のみ";
  if (raw.includes("相談") || raw.includes("応相談") || raw.includes("希望")) return "要相談";
  return raw.length > 20 ? `${raw.slice(0, 20)}…` : raw;
}

function summarizeDaysPerWeek(text) {
  if (!text) return "未記載";
  const raw = String(text).trim();
  const rangeMatch = raw.match(/週\s*(\d)\s*(?:[～〜\-]\s*(\d))?/);
  if (rangeMatch) {
    const maxDays = Number(rangeMatch[2] || rangeMatch[1]);
    return `${maxDays}日/週`;
  }

  const dayChars = [...new Set((raw.match(/[月火水木金土日]/g) || []))];
  if (dayChars.length > 0) {
    return `${dayChars.length}日/週`;
  }

  if (raw.includes("土日")) return "2日/週";
  return raw.length > 16 ? `${raw.slice(0, 16)}…` : raw;
}

function parseActivitySchedule(text) {
  if (!text) return null;
  const raw = String(text).trim();
  const match = raw.match(/(\d{1,2}(?:[:：]\d{1,2})?|\d{1,2}時(?:\d{1,2}分)?)\s*[～〜\-]\s*(\d{1,2}(?:[:：]\d{1,2})?|\d{1,2}時(?:\d{1,2}分)?)/);
  if (!match) {
    return { label: raw, durationLabel: "", detailed: true, parsed: false };
  }

  const start = parseTimeToken(match[1]);
  const end = parseTimeToken(match[2]);
  if (!start || !end) {
    return { label: raw, durationLabel: "", detailed: true, parsed: false };
  }

  let startMinutes = start.hour * 60 + start.minute;
  let endMinutes = end.hour * 60 + end.minute;
  if (endMinutes < startMinutes) endMinutes += 24 * 60;
  const durationHours = (endMinutes - startMinutes) / 60;
  const hasMultiplePatterns = (raw.match(/(\d{1,2}(?:[:：]\d{1,2})?|\d{1,2}時(?:\d{1,2}分)?)\s*[～〜\-]\s*(\d{1,2}(?:[:：]\d{1,2})?|\d{1,2}時(?:\d{1,2}分)?)/g) || []).length > 1;
  const detailed = hasMultiplePatterns || /平日|土日|祝|金土|場合|のみ|変動|詳細|相談|前後/.test(raw);
  return {
    parsed: true,
    startHour: start.hour + start.minute / 60,
    endHour: end.hour + end.minute / 60,
    label: `${String(start.hour).padStart(2, "0")}:${String(start.minute).padStart(2, "0")}～${String(end.hour).padStart(2, "0")}:${String(end.minute).padStart(2, "0")}`,
    durationLabel: `${Number.isInteger(durationHours) ? durationHours : durationHours.toFixed(1)}時間/日`,
    detailed,
    raw,
  };
}

function buildClockGradient(schedule) {
  const startDeg = (schedule.startHour / 24) * 360;
  const normalizedEndHour = schedule.endHour >= 24 ? schedule.endHour - 24 : schedule.endHour;
  const endDeg = (normalizedEndHour / 24) * 360;
  const wraps = schedule.endHour >= 24 || schedule.endHour < schedule.startHour;
  if (wraps) {
    return `conic-gradient(from -90deg, var(--clock-fill) 0deg ${endDeg}deg, var(--clock-track) ${endDeg}deg ${startDeg}deg, var(--clock-fill) ${startDeg}deg 360deg)`;
  }
  return `conic-gradient(from -90deg, var(--clock-track) 0deg ${startDeg}deg, var(--clock-fill) ${startDeg}deg ${endDeg}deg, var(--clock-track) ${endDeg}deg 360deg)`;
}

function createActivityTimeCell(text) {
  const td = document.createElement("td");
  const schedule = parseActivitySchedule(text);
  if (!schedule) {
    td.textContent = "未記載";
    return td;
  }

  if (!schedule.parsed) {
    td.textContent = schedule.label;
    return td;
  }

  const wrapper = document.createElement("div");
  wrapper.className = "activity-time";

  const clock = document.createElement("div");
  clock.className = "activity-clock";
  clock.style.background = buildClockGradient(schedule);

  const label = document.createElement("span");
  label.className = "activity-time__label";
  label.textContent = schedule.label;

  const duration = document.createElement("div");
  duration.className = "activity-time__duration";
  duration.textContent = schedule.durationLabel;

  wrapper.appendChild(clock);
  wrapper.appendChild(label);
  wrapper.appendChild(duration);
  td.appendChild(wrapper);
  return td;
}

function markRoleStatus(statusMap, slotKeys, nextStatus) {
  for (const key of slotKeys) {
    if (statusMap[key] === "open") continue;
    statusMap[key] = nextStatus;
  }
}

function buildRoleStatusMap(openRoles) {
  const statusMap = Object.fromEntries(ROLE_SLOTS.map((slot) => [slot.key, "filled"]));
  for (const role of openRoles || []) {
    const lower = String(role).toLowerCase();
    const exactKeys = [];
    if (lower.includes("mt")) exactKeys.push("MT");
    if (lower.includes("st")) exactKeys.push("ST");
    if (lower.includes("ph") || lower.includes("h1")) exactKeys.push("PH");
    if (lower.includes("bh") || lower.includes("h2")) exactKeys.push("BH");
    if (lower.includes("d1")) exactKeys.push("D1");
    if (lower.includes("d2")) exactKeys.push("D2");
    if (lower.includes("d3")) exactKeys.push("D3");
    if (lower.includes("d4")) exactKeys.push("D4");

    if (exactKeys.length === 1) {
      statusMap[exactKeys[0]] = "open";
      continue;
    }
    if (exactKeys.length > 1) {
      markRoleStatus(statusMap, exactKeys, "group-open");
      continue;
    }

    if (lower.includes("タンク") || lower.includes("tank")) markRoleStatus(statusMap, ["MT", "ST"], "group-open");
    if (lower.includes("ヒーラー")) markRoleStatus(statusMap, ["PH", "BH"], "group-open");
    if (lower.includes("近接") || lower.includes("メレー") || lower.includes("melee")) markRoleStatus(statusMap, ["D1", "D2"], "group-open");
    if (lower.includes("レンジ") || lower.includes("ranged")) markRoleStatus(statusMap, ["D3"], "group-open");
    if (lower.includes("キャス") || lower.includes("caster") || lower.includes("遠隔")) markRoleStatus(statusMap, ["D4"], "group-open");
  }
  return statusMap;
}

function createRoleStatusCell(openRoles) {
  const td = document.createElement("td");
  const wrapper = document.createElement("div");
  wrapper.className = "role-status";
  const statusMap = buildRoleStatusMap(openRoles);

  for (const slot of ROLE_SLOTS) {
    const badge = document.createElement("span");
    badge.className = `role-badge role-badge--${slot.bucket} role-badge--${statusMap[slot.key]}`;
    badge.textContent = slot.key;
    badge.title = statusMap[slot.key] === "filled" ? "埋まり" : "募集中";
    wrapper.appendChild(badge);
  }

  td.appendChild(wrapper);
  return td;
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("ja-JP", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function showWarnings(title, warnings) {
  if (!warnings || warnings.length === 0) {
    warningBox.classList.add("hidden");
    warningBox.innerHTML = "";
    return;
  }

  warningBox.classList.remove("hidden");
  warningBox.innerHTML = `
    <h2>${title}</h2>
    <ul>${warnings.map((warning) => `<li>${warning}</li>`).join("")}</ul>
  `;
}

function renderWarnings(warnings) {
  showWarnings("注意", warnings || []);
}

function createCell(text, className = "") {
  const td = document.createElement("td");
  td.textContent = text || "-";
  if (className) td.className = className;
  return td;
}

function navigateToArticle(url) {
  if (!url) return;
  window.location.href = url;
}

function attachRowNavigation(row, url) {
  row.classList.add("recruitment-row");
  row.tabIndex = 0;
  row.setAttribute("role", "link");
  row.setAttribute("aria-label", "元の Lodestone 記事を開く");

  row.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      return;
    }
    navigateToArticle(url);
  });

  row.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      navigateToArticle(url);
    }
  });
}

function normalizeOpenRole(role) {
  if (!role) return null;
  const value = String(role).trim();
  const lower = value.toLowerCase();

  if (
    lower.includes("詩") ||
    lower.includes("機") ||
    lower.includes("踊") ||
    lower.includes("ranged") ||
    lower.includes("レンジ")
  ) {
    return "ranged";
  }

  if (
    lower.includes("黒") ||
    lower.includes("召") ||
    lower.includes("赤") ||
    lower.includes("ピ") ||
    lower.includes("caster") ||
    lower.includes("キャス") ||
    lower.includes("遠隔")
  ) {
    return "caster";
  }

  if (
    lower.includes("白") ||
    lower.includes("占") ||
    lower.includes("ph") ||
    lower.includes("h1")
  ) {
    return "ph";
  }

  if (
    lower.includes("学") ||
    lower.includes("賢") ||
    lower.includes("bh") ||
    lower.includes("h2")
  ) {
    return "bh";
  }

  if (
    lower.includes("暗") ||
    lower.includes("ナ") ||
    lower.includes("ガ") ||
    lower.includes("戦") ||
    lower.includes("mt") ||
    lower.includes("st") ||
    lower.includes("tank") ||
    lower.includes("タンク")
  ) {
    return "tank";
  }

  if (
    lower.includes("侍") ||
    lower.includes("忍") ||
    lower.includes("竜") ||
    lower.includes("モ") ||
    lower.includes("リ") ||
    lower.includes("ヴ") ||
    lower.includes("melee") ||
    lower.includes("近接") ||
    lower.includes("メレー") ||
    lower.includes("d1") ||
    lower.includes("d2")
  ) {
    return "melee";
  }

  if (lower.includes("d3")) return "ranged";
  if (lower.includes("d4")) return "caster";
  return null;
}

function buildRoleStats(items) {
  const counts = Object.fromEntries(ROLE_BUCKETS.map((bucket) => [bucket.key, 0]));
  for (const item of items || []) {
    for (const role of item.open_roles || []) {
      const bucket = normalizeOpenRole(role);
      if (bucket) {
        counts[bucket] += 1;
      }
    }
  }
  return counts;
}

function renderRoleChart(items) {
  const counts = buildRoleStats(items);
  const max = Math.max(1, ...Object.values(counts));

  roleChart.innerHTML = "";
  for (const bucket of ROLE_BUCKETS) {
    const value = counts[bucket.key] || 0;
    const row = document.createElement("div");
    row.className = "role-chart__row";

    const label = document.createElement("div");
    label.className = "role-chart__label";
    label.textContent = bucket.label;

    const barWrap = document.createElement("div");
    barWrap.className = "role-chart__bar-wrap";

    const bar = document.createElement("div");
    bar.className = `role-chart__bar role-chart__bar--${bucket.key}`;
    bar.style.width = `${(value / max) * 100}%`;
    bar.setAttribute("aria-hidden", "true");

    const valueLabel = document.createElement("span");
    valueLabel.className = "role-chart__value";
    valueLabel.textContent = `${value}件`;

    barWrap.appendChild(bar);
    row.appendChild(label);
    row.appendChild(barWrap);
    row.appendChild(valueLabel);
    roleChart.appendChild(row);
  }
}

function renderItems(items) {
  recruitmentBody.innerHTML = "";
  if (!items || items.length === 0) {
    recruitmentBody.innerHTML = `<tr><td colspan="8" class="empty">募集記事はまだありません。</td></tr>`;
    renderRoleChart([]);
    return;
  }

  for (const item of items) {
    const tr = document.createElement("tr");
    attachRowNavigation(tr, item.url);

    tr.appendChild(createCell(formatDate(item.posted_at)));
    tr.appendChild(createCell(item.content));
    tr.appendChild(createCell(compactClearGoal(item.clear_goal)));
    tr.appendChild(createCell(compactReclearPlan(item.reclear_plan)));
    tr.appendChild(createActivityTimeCell(item.activity_time_per_day));
    tr.appendChild(createCell(summarizeDaysPerWeek(item.activity_days_per_week)));
    tr.appendChild(createRoleStatusCell(item.open_roles || []));

    const linkCell = document.createElement("td");
    linkCell.className = "article-cell";

    const link = document.createElement("a");
    link.href = item.url;
    link.textContent = item.title;
    link.title = `${item.title} / ${item.author} / ${item.world}`;
    linkCell.appendChild(link);
    tr.appendChild(linkCell);

    recruitmentBody.appendChild(tr);
  }

  renderRoleChart(items);
}

function renderPayload(payload) {
  const safeItems = (payload.items || [])
    .map((item) => ({ ...item, content: normalizeContent(item.content, item.title) }))
    .filter((item) => item.content);
  countValue.textContent = safeItems.length;
  generatedAtValue.textContent = formatDate(payload.generated_at);
  statusChip.textContent = payload.generated_at ? "取得済み" : "未取得";
  loadedCountChip.textContent = `読み込み完了数：${safeItems.length} / ${MAX_DISPLAY_COUNT}`;
  renderWarnings(payload.warnings || []);
  renderItems(safeItems);
}

function isFileMode() {
  return window.location.protocol === "file:";
}

function buildFetchError(error, fallbackMessage) {
  if (error instanceof Error && /Failed to fetch/i.test(error.message)) {
    if (isFileMode()) {
      return "HTML を直接開いているため API に接続できません。`python app.py` でローカルサーバーを起動し、`http://127.0.0.1:8014` から開いてください。";
    }
    return "API に接続できませんでした。ローカルサーバーが起動しているか確認してください。";
  }
  return error instanceof Error ? error.message : fallbackMessage;
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json();
  } else {
    const text = await response.text();
    payload = text ? { error: text } : null;
  }

  if (!response.ok) {
    throw new Error(payload?.error || payload?.message || `HTTP ${response.status}`);
  }
  return payload;
}

function clearRefreshPolling() {
  if (refreshPollingTimer) {
    clearInterval(refreshPollingTimer);
    refreshPollingTimer = null;
  }
}

function renderRefreshStatus(status) {
  if (!status?.running) {
    refreshButton.disabled = false;
    cancelRefreshButton.disabled = true;
    if (status?.phase === "completed") {
      statusChip.textContent = "更新完了";
    } else if (status?.phase === "cancelled") {
      statusChip.textContent = "中止済み";
      showWarnings("更新中止", [status.last_error || "更新処理は中止されました。"]);
    } else if (status?.phase === "failed") {
      statusChip.textContent = "失敗";
      showWarnings("更新エラー", [status.last_error || "更新に失敗しました。"]);
    }
    return;
  }

  refreshButton.disabled = true;
  cancelRefreshButton.disabled = Boolean(status.cancel_requested);
  const processed = status.processed ?? 0;
  const total = status.total ?? 0;
  const matched = status.matched ?? 0;
  if (status.cancel_requested || status.phase === "cancelling") {
    statusChip.textContent = total > 0 ? `中止要求中 ${processed}/${total}` : "中止要求中";
  } else {
    statusChip.textContent = total > 0 ? `更新中 ${processed}/${total}` : "更新準備中";
  }
  loadedCountChip.textContent =
    total > 0
      ? `読み込み完了数：${matched} / ${MAX_DISPLAY_COUNT}  処理中 ${processed}/${total}`
      : `読み込み完了数：- / ${MAX_DISPLAY_COUNT}  取得準備中`;
}

async function fetchRefreshStatus() {
  return fetchJson("/api/refresh-status");
}

async function syncRefreshStatus() {
  const status = await fetchRefreshStatus();
  renderRefreshStatus(status);

  if (!status.running) {
    clearRefreshPolling();
    if (status.phase === "completed") {
      await loadPayload();
    }
  }
}

function startRefreshPolling() {
  clearRefreshPolling();
  refreshPollingTimer = setInterval(() => {
    syncRefreshStatus().catch((error) => {
      clearRefreshPolling();
      refreshButton.disabled = false;
      showWarnings("更新エラー", [buildFetchError(error, "更新状況の確認に失敗しました。")]);
      statusChip.textContent = "失敗";
    });
  }, 1500);
}

async function loadPayload() {
  statusChip.textContent = "読込中";
  const payload = await fetchJson("/api/recruitments");
  renderPayload(payload);
  const refreshStatus = await fetchRefreshStatus().catch(() => null);
  if (refreshStatus?.running) {
    renderRefreshStatus(refreshStatus);
    startRefreshPolling();
  } else {
    statusChip.textContent = "待機中";
  }
}

async function refreshPayload() {
  refreshButton.disabled = true;
  cancelRefreshButton.disabled = false;
  statusChip.textContent = "更新開始";
  try {
    const status = await fetchJson("/api/refresh", { method: "POST" });
    renderRefreshStatus(status);
    startRefreshPolling();
  } catch (error) {
    showWarnings("更新エラー", [buildFetchError(error, "更新に失敗しました。")]);
    statusChip.textContent = "失敗";
    refreshButton.disabled = false;
    cancelRefreshButton.disabled = true;
  }
}

async function cancelRefresh() {
  cancelRefreshButton.disabled = true;
  try {
    const status = await fetchJson("/api/refresh-cancel", { method: "POST" });
    renderRefreshStatus(status);
  } catch (error) {
    showWarnings("中止エラー", [buildFetchError(error, "更新中止に失敗しました。")]);
    cancelRefreshButton.disabled = false;
  }
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("theme", theme);
  themeToggleButton.textContent = theme === "dark" ? "ライトモード" : "ダークモード";
}

function initializeTheme() {
  const storedTheme = localStorage.getItem("theme");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(storedTheme || (prefersDark ? "dark" : "light"));
}

themeToggleButton.addEventListener("click", () => {
  const currentTheme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";
  applyTheme(currentTheme === "dark" ? "light" : "dark");
});

refreshButton.addEventListener("click", refreshPayload);
cancelRefreshButton.addEventListener("click", cancelRefresh);

initializeTheme();

if (isFileMode()) {
  refreshButton.disabled = true;
  showWarnings("利用方法", [
    "HTML を直接開くと更新 API は使えません。`python app.py` を実行して、`http://127.0.0.1:8014` から開いてください。",
  ]);
}

loadPayload().catch((error) => {
  const message = buildFetchError(error, "データを読み込めませんでした。");
  showWarnings("読込エラー", [message]);
  recruitmentBody.innerHTML = `<tr><td colspan="8" class="empty">データを読み込めませんでした。</td></tr>`;
  renderRoleChart([]);
  statusChip.textContent = "失敗";
});

setInterval(() => {
  if (document.visibilityState === "visible") {
    loadPayload().catch(() => {});
  }
}, 90_000);
