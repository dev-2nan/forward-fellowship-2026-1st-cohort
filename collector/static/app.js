// 나라장터 공고 수집기 - 화면 동작
const $ = (sel) => document.querySelector(sel);

const state = {
  sources: [],
  notices: [],          // 현재 리스트 (삭제하면 여기서 빠진다)
  selected: new Set(),  // 선택한 공고 notice_id
  results: {},          // notice_id -> 다운로드 결과
  searched: false,      // 지금 보고 있는 플랫폼에서 검색을 했는지
  views: {},            // 플랫폼 id -> 그 플랫폼의 검색 결과 (플랫폼을 바꾸면 결과도 바뀐다)
  viewSource: null,     // 지금 화면에 보이는 결과의 플랫폼 id
  sort: { key: null, dir: 1 },   // 결과 표 정렬 (열 제목을 누르면 오름차순 → 내림차순 → 원래 순서)
  downloadDir: "",
  busy: false,
};

// ---------- 공통 ----------
async function api(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({ ok: false, error: `서버 응답 오류 (${res.status})` }));
  if (!data.ok) throw new Error(data.error || "알 수 없는 오류");
  return data;
}

let toastTimer;
function toast(msg, isError = false) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.toggle("error", isError);
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), isError ? 6000 : 3000);
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fmtDate(iso, withTime = false) {
  if (!iso) return "-";
  const d = iso.slice(0, 10);
  return withTime && iso.length >= 16 ? `${d} ${iso.slice(11, 16)}` : d;
}

function dday(iso) {
  if (!iso) return "";
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const close = new Date(iso.slice(0, 10) + "T00:00:00");
  const diff = Math.round((close - today) / 86400000);
  const label = diff === 0 ? "D-day" : `D-${diff}`;
  return `<span class="dday ${diff <= 3 ? "soon" : ""}">${label}</span>`;
}

function currentSource() {
  return state.sources.find((s) => s.id === $("#source").value);
}

// ---------- 초기화 ----------
async function init() {
  const data = await api("GET", "/api/state");
  state.sources = data.sources;
  state.downloadDir = data.download_dir;
  state.keyDir = data.key_dir;
  renderSourceSelect();
  renderApiUsage(data.api_usage);
  renderHistory(data.keywords);
  fillSearchForm(data.default_search);
  renderDir();

  // 처음 실행이면 API 키 입력 창을 띄운다.
  const g2b = data.sources.find((s) => s.id === "g2b");
  if (g2b && !g2b.has_key && isEnabled("g2b")) openSettings(true);
  renderExpiryBanner(true);
}

// 플랫폼 선택 목록: 설정에서 숨기지 않은 플랫폼만 보여준다.
function renderSourceSelect() {
  const sel = $("#source");
  const prev = sel.value;
  const enabled = state.sources.filter((s) => s.enabled !== false);
  sel.innerHTML = enabled.map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join("");
  if (enabled.some((s) => s.id === prev)) sel.value = prev;   // 숨겨졌으면 첫 번째 플랫폼으로
  switchView(sel.value);
}

// ---------- 플랫폼별 결과 ----------
// 결과 리스트는 플랫폼마다 따로 둔다. 플랫폼을 바꾸면 그 플랫폼에서 마지막으로 검색한 결과가 보인다.
function switchView(sourceId) {
  if (state.viewSource === sourceId) return;
  if (state.viewSource) {
    state.views[state.viewSource] = {
      notices: state.notices, selected: state.selected, results: state.results,
      searched: state.searched, summary: $("#result-summary").textContent,
    };
  }
  const v = state.views[sourceId];
  const src = state.sources.find((s) => s.id === sourceId);
  state.viewSource = sourceId;
  // 업무구분은 그 옵션을 쓰는 플랫폼에서만 보인다.
  $("#kinds").classList.toggle("hidden", !(src && (src.options || []).includes("kinds")));
  state.notices = v ? v.notices : [];
  state.selected = v ? v.selected : new Set();
  state.results = v ? v.results : {};
  state.searched = v ? v.searched : false;
  $("#result-summary").textContent = v ? v.summary
    : "키워드를 입력하고 검색하세요.";
  renderResults();
}
$("#source").addEventListener("change", () => switchView($("#source").value));

function isEnabled(id) {
  const s = state.sources.find((x) => x.id === id);
  return !!s && s.enabled !== false;
}

// ---------- API 키 만료 알림 ----------
const EXPIRY_WARN_DAYS = 7;
function renderExpiryBanner(onLoad = false) {
  const el = $("#expiry-banner");
  if (!el) return;
  const g2b = state.sources.find((s) => s.id === "g2b");
  let text = "";
  let kind = "";
  if (g2b && g2b.has_key && !g2b.key_expiry) {
    kind = "info";
    text = "API 키 만료일이 등록되지 않았어요. ⚙ 설정에서 만료일을 넣으면 만료 7일 전부터 알려드려요.";
  } else if (g2b && g2b.key_expiry && g2b.days_left !== null && g2b.days_left <= EXPIRY_WARN_DAYS) {
    const d = g2b.days_left;
    const exp = g2b.key_expiry;
    if (d < 0) {
      kind = "expired";
      text = `나라장터 API 키가 ${exp}에 만료되었습니다. 활용연장 후 ⚙ 설정에서 만료일을 바꿔주세요.`;
    } else {
      kind = "warn";
      const when = d === 0 ? "오늘 만료됩니다" : `${d}일 뒤(${exp}) 만료됩니다`;
      text = `나라장터 API 키가 ${when}. 공공데이터포털 마이페이지 > 활용신청 현황에서 '활용연장'을 신청해주세요.`;
    }
  }
  el.className = text ? kind : "hidden";
  $("#expiry-banner-text").textContent = text;
  if (text && onLoad && kind !== "info") toast(text, kind === "expired");
}
$("#expiry-banner-settings").addEventListener("click", () => openSettings(false));

// ---------- 오늘 API 사용량 ----------
function renderApiUsage(u) {
  if (!u) return;
  state.apiUsage = u;
  const el = $("#api-usage");
  el.textContent = `오늘 API 사용 ${u.today.toLocaleString()} / ${u.limit.toLocaleString()} ⓘ`;
  el.classList.toggle("warn", u.today >= u.limit * 0.8 && u.today < u.limit);
  el.classList.toggle("over", u.today >= u.limit);
}

function renderDir() {
  $("#dir-label").textContent = `저장 위치: ${state.downloadDir}`;
}

// ---------- 검색 조건 (포함·제외 키워드) ----------
const splitKw = (s) => s.split(/[,，\n]/).map((k) => k.trim()).filter(Boolean);   // 줄바꿈도 쉼표처럼

// 키워드 칸: 내용 길이에 맞춰 높이가 늘어나고(최대 약 5줄), Enter 는 줄바꿈 대신 검색.
function fitKwBox(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight + 2, 5 * 22 + 18) + "px";
}
document.querySelectorAll(".kw-box").forEach((el) => {
  el.addEventListener("input", () => fitKwBox(el));
  el.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.isComposing) {
      e.preventDefault();
      $("#search-form").requestSubmit();
    }
  });
});
window.addEventListener("resize", () => document.querySelectorAll(".kw-box").forEach(fitKwBox));

// 기본 조건(또는 처음 쓰는 사람의 기본값)으로 검색 칸을 채운다.
function fillSearchForm(d) {
  if (!d) return;
  $("#include").value = (d.include || []).join(", ");
  $("#exclude").value = (d.exclude || []).join(", ");
  document.querySelectorAll(".kw-box").forEach(fitKwBox);
  if (d.max_count) $("#max-count").value = d.max_count;
  if (d.lookback_days) $("#lookback").value = d.lookback_days;
  if (d.kinds) document.querySelectorAll("#kinds input").forEach((i) => (i.checked = d.kinds.includes(i.value)));
}

function currentConditions() {
  return {
    include: splitKw($("#include").value),
    exclude: splitKw($("#exclude").value),
    max_count: Number($("#max-count").value) || 20,
    lookback_days: Number($("#lookback").value) || 60,
    kinds: [...document.querySelectorAll("#kinds input:checked")].map((i) => i.value),
  };
}

$("#btn-save-default").addEventListener("click", async () => {
  try {
    const data = await api("POST", "/api/default-search", currentConditions());
    fillSearchForm(data.default_search);
    toast("기본 조건으로 저장했어요. 다음에 앱을 열면 이 조건이 자동으로 채워져요.");
  } catch (err) {
    toast(err.message, true);
  }
});

// ---------- 최근 검색 조건 ----------
// 한 기록 = { include: [...], exclude: [...] }. 누르면 두 칸을 채우고 바로 검색한다.
function historyLabel(e) {
  return e.include.join(", ") + (e.exclude.length ? `  제외: ${e.exclude.join(", ")}` : "");
}
function renderHistory(entries) {
  state.history = entries || [];
  const ul = $("#history-list");
  if (!state.history.length) {
    ul.innerHTML = `<li class="empty">검색한 조건이 여기에 쌓입니다</li>`;
    return;
  }
  ul.innerHTML = state.history
    .map((e, i) => `<li><span class="kw" data-i="${i}" data-tip="포함: ${esc(e.include.join(", "))}${e.exclude.length ? ` / 제외: ${esc(e.exclude.join(", "))}` : ""} (누르면 이 조건으로 다시 검색)">${esc(e.include.join(", "))}${
        e.exclude.length ? ` <span class="ex">제외: ${esc(e.exclude.join(", "))}</span>` : ""}</span>
                 <button title="기록에서 삭제" data-del="${i}">✕</button></li>`)
    .join("");
}

$("#history-list").addEventListener("click", async (e) => {
  const del = e.target.closest("button[data-del]");
  if (del) {
    try {
      const data = await api("DELETE", "/api/keywords", { entry: state.history[+del.dataset.del] });
      renderHistory(data.keywords);
    } catch (err) {
      toast(`검색 기록을 지우지 못했어요: ${err.message}`, true);
    }
    return;
  }
  const kw = e.target.closest(".kw");
  if (kw) {
    const entry = state.history[+kw.dataset.i];
    $("#include").value = entry.include.join(", ");
    $("#exclude").value = entry.exclude.join(", ");
    document.querySelectorAll(".kw-box").forEach(fitKwBox);
    doSearch();
  }
});

$("#btn-clear-history").addEventListener("click", async () => {
  if (!confirm("최근 키워드를 모두 지울까요?")) return;
  try {
    const data = await api("DELETE", "/api/keywords", { all: true });
    renderHistory(data.keywords);
  } catch (err) {
    toast(`검색 기록을 지우지 못했어요: ${err.message}`, true);
  }
});

// ---------- 검색 ----------
$("#search-form").addEventListener("submit", (e) => {
  e.preventDefault();
  doSearch();
});

async function doSearch() {
  if (state.busy) return;
  const cond = currentConditions();
  if (!cond.include.length) return toast("포함 키워드를 입력해주세요.", true);
  const keyword = cond.include.join(", ");
  const src = currentSource();
  if (src && src.needs_key && !src.has_key) return openSettings(true);

  const useKinds = !!src && (src.options || []).includes("kinds");
  const kinds = useKinds ? [...document.querySelectorAll("#kinds input:checked")].map((i) => i.value) : undefined;
  const srcName = src ? src.name : "";
  setBusy(true, `${srcName} 검색 중… (공고가 많으면 수십 초 걸릴 수 있어요)`);
  try {
    const data = await api("POST", "/api/search", {
      source: $("#source").value,
      include: cond.include,
      exclude: cond.exclude,
      max_count: cond.max_count,
      lookback_days: cond.lookback_days,
      kinds,
    });
    state.notices = data.notices;
    state.notices.forEach((n, i) => (n._order = i + 1));   // 검색된 순서 (정렬 값이 같을 때 기준)
    state.sort = { key: null, dir: 1 };   // 새 검색은 기본 순서(마감 임박순)로
    renderSortMarks();
    state.selected = new Set();
    state.results = {};
    state.searched = true;
    renderHistory(data.keywords);
    renderResults();
    $("#result-summary").textContent =
      `[${srcName}] ‘${keyword}’ 진행중 공고 ${data.notices.length}건` +
      (data.notices.length >= cond.max_count ? " (검색 공고 수만큼만 표시)" : "") +
      (data.excluded ? ` · 제외 키워드로 ${data.excluded}건 뺌` : "") +
      (data.api_calls ? ` · API ${data.api_calls}회` : "");
    renderApiUsage(data.api_usage);
    if (data.warnings && data.warnings.length) toast(data.warnings.join(" "), true);
    hideProgress();
    refreshDownloaded();
  } catch (err) {
    toast(err.message, true);
    hideProgress();
  } finally {
    setBusy(false);
  }
}

// 저장 폴더를 보고 이미 첨부파일을 받은 공고를 표시한다.
async function refreshDownloaded() {
  const notices = state.notices;
  if (!notices.length) return;
  try {
    const data = await api("POST", "/api/downloaded", { notices });
    notices.forEach((n) => (n.downloaded = data.downloaded[n.notice_id] || null));
    if (notices === state.notices) renderResults();
  } catch (err) {
    /* 표시만 못 할 뿐 검색에는 지장 없음 */
  }
}

// ---------- 결과 리스트 ----------
// 열 제목을 누르면 그 열로 오름차순, 다시 누르면 내림차순 정렬한다. 기본은 검색된 순서(마감 임박순).
const SORT_KEYS = {
  title: (n) => n.title || "",
  org: (n) => n.org || "",
  posted: (n) => n.posted_at || "",
  close: (n) => n.close_at || "9999",
  files: (n) => n.attachments.length,
  dl: (n) => (n.downloaded ? 1 : 0),
};
function sortedNotices() {
  const { key, dir } = state.sort;
  const list = [...state.notices];
  if (!key) return list;
  const get = SORT_KEYS[key];
  return list.sort((a, b) => {
    const x = get(a), y = get(b);
    const c = typeof x === "number" ? x - y : String(x).localeCompare(String(y), "ko");
    return c * dir || (a._order || 0) - (b._order || 0);
  });
}
function renderSortMarks() {
  document.querySelectorAll("th.sortable").forEach((th) => {
    th.classList.toggle("sorted", th.dataset.sort === state.sort.key);
    th.dataset.dir = th.dataset.sort === state.sort.key ? (state.sort.dir > 0 ? "▲" : "▼") : "⇅";
  });
}
document.querySelectorAll("th.sortable").forEach((th) =>
  th.addEventListener("click", () => {
    const key = th.dataset.sort;
    state.sort = state.sort.key === key ? { key, dir: -state.sort.dir } : { key, dir: 1 };
    renderSortMarks();
    renderResults();
  }));

function renderResults() {
  const tbody = $("#result-body");
  if (!state.searched) {
    tbody.innerHTML = "";
  } else if (!state.notices.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="muted" style="text-align:center;padding:30px">조건에 맞는 진행중 공고가 없습니다.</td></tr>`;
  } else {
    tbody.innerHTML = sortedNotices().map((n, idx) => {
      const id = esc(n.notice_id);
      const r = state.results[n.notice_id];
      let status = "";
      if (r) {
        status = r.error
          ? `<div class="sub error">다운로드 실패: ${esc(r.error)}</div>`
          : `<div class="sub ${r.failed.length ? "error" : "ok"}">
               저장 ${r.saved.length}개${r.skipped.length ? `, 이미 있음 ${r.skipped.length}개` : ""}${r.failed.length ? `, 실패 ${r.failed.length}개` : ""}${r.extra_count ? ` (제안요청정보 ${r.extra_count}개 포함)` : ""}${r.warning ? ` · <span class="error">${esc(r.warning)}</span>` : ""}
               · <a href="#" class="open-folder" data-path="${esc(r.folder)}">폴더 열기</a></div>`;
      }
      const dl = n.downloaded;
      const dlCell = !dl ? `<span class="dl-no" title="아직 받지 않은 공고">-</span>`
        : `<a href="#" class="${dl.partial ? "dl-part" : "dl-yes"} open-folder" data-path="${esc(dl.folder)}"
             title="${esc(dl.folder)}\n${esc(dl.date)} · 파일 ${dl.files}개${dl.partial ? " · 일부 파일 실패" : ""} · 누르면 폴더 열기">${dl.partial ? "일부" : "✓ 받음"}</a>`;
      return `<tr data-id="${id}" class="${state.selected.has(n.notice_id) ? "selected" : ""}">
        <td class="col-check"><input type="checkbox" class="row-check" ${state.selected.has(n.notice_id) ? "checked" : ""}></td>
        <td class="col-no">${idx + 1}</td>
        <td>
          <a href="#" class="title" title="공고 원문 열기">${esc(n.title)}</a>
          <div class="sub">${esc(n.notice_id)}${n.kind ? " · " + esc(n.kind) : ""}${(n.matched || []).map((k) => `<span class="kw-tag" title="이 키워드로 찾은 공고">${esc(k)}</span>`).join("")}</div>
          ${status}
        </td>
        <td class="col-org">${esc(n.org)}</td>
        <td class="col-date">${fmtDate(n.posted_at)}</td>
        <td class="col-date">${fmtDate(n.close_at, true)}${dday(n.close_at)}</td>
        <td class="col-num">${n.attachments.length}</td>
        <td class="col-dl">${dlCell}</td>
      </tr>`;
    }).join("");
  }
  updateButtons();
}

function updateButtons() {
  const n = state.selected.size;
  $("#btn-download").disabled = !n || state.busy;
  $("#btn-remove-selected").disabled = !n || state.busy;
  $("#btn-download").textContent = n ? `선택 공고 ${n}건 첨부파일 다운로드` : "선택 공고 첨부파일 다운로드";
  const all = $("#check-all");
  all.checked = state.notices.length > 0 && n === state.notices.length;
  all.indeterminate = n > 0 && n < state.notices.length;
}

function openNoticePopup(notice) {
  if (!notice.url) return toast("이 공고에는 바로가기 주소가 없습니다.", true);
  const w = Math.min(1200, screen.availWidth - 80);
  const h = Math.min(900, screen.availHeight - 80);
  const popup = window.open(notice.url, "noticePopup",
    `width=${w},height=${h},left=40,top=40,scrollbars=yes,resizable=yes`);
  if (!popup) toast("팝업이 차단되었습니다. 브라우저 주소창 옆에서 팝업을 허용해주세요.", true);
  else popup.focus();
}

$("#result-body").addEventListener("click", (e) => {
  const tr = e.target.closest("tr[data-id]");
  if (!tr) return;
  const id = tr.dataset.id;
  const notice = state.notices.find((n) => n.notice_id === id);

  if (e.target.closest("a.title")) {
    e.preventDefault();
    openNoticePopup(notice);
  } else if (e.target.closest("a.open-folder")) {
    e.preventDefault();
    api("POST", "/api/open-folder", { path: e.target.closest("a.open-folder").dataset.path }).catch((err) => toast(err.message, true));
  } else if (e.target.classList.contains("row-check")) {
    e.target.checked ? state.selected.add(id) : state.selected.delete(id);
    tr.classList.toggle("selected", e.target.checked);
    updateButtons();
  }
});

$("#check-all").addEventListener("change", (e) => {
  state.selected = e.target.checked ? new Set(state.notices.map((n) => n.notice_id)) : new Set();
  renderResults();
});

function removeNotices(ids) {
  const drop = new Set(ids);
  state.notices = state.notices.filter((n) => !drop.has(n.notice_id));
  ids.forEach((id) => state.selected.delete(id));
  const src = currentSource();
  $("#result-summary").textContent = `[${src ? src.name : ""}] 리스트 ${state.notices.length}건`;
  renderResults();
}

$("#btn-remove-selected").addEventListener("click", () => removeNotices([...state.selected]));

// ---------- 다운로드 ----------
$("#btn-download").addEventListener("click", async () => {
  const targets = state.notices.filter((n) => state.selected.has(n.notice_id));
  if (!targets.length) return;
  setBusy(true);
  let ok = 0, files = 0, failed = 0, apiCalls = 0;
  for (let i = 0; i < targets.length; i++) {
    const n = targets[i];
    showProgress(`다운로드 중 ${i + 1}/${targets.length}: ${n.title}`);
    try {
      const r = await api("POST", "/api/download", { notice: n });
      state.results[n.notice_id] = r;
      if (r.attachments) n.attachments = r.attachments;   // 제안요청정보(e발주) 첨부까지 반영
      if (r.saved.length || r.skipped.length) {
        n.downloaded = { folder: r.folder, files: r.saved.length + r.skipped.length,
                         date: new Date().toLocaleString("ko-KR"), partial: r.failed.length > 0 };
      }
      files += r.saved.length;
      apiCalls += r.api_calls || 0;
      renderApiUsage(r.api_usage);
      failed += r.failed.length;
      ok++;
    } catch (err) {
      state.results[n.notice_id] = { error: err.message };
      failed++;
    }
    renderResults();
  }
  setBusy(false);
  showProgress(
    `완료: 공고 ${ok}/${targets.length}건, 새로 받은 파일 ${files}개${failed ? `, 실패 ${failed}건` : ""}${apiCalls ? ` · API ${apiCalls}회` : ""}. ` +
    `<a href="#" class="folder-link" id="open-root-inline">저장 폴더 열기</a>`, true);
});

$("#progress").addEventListener("click", (e) => {
  if (e.target.id === "open-root-inline") {
    e.preventDefault();
    api("POST", "/api/open-folder", {}).catch((err) => toast(err.message, true));
  }
});
$("#btn-open-root").addEventListener("click", () =>
  api("POST", "/api/open-folder", {}).catch((err) => toast(err.message, true)));

function showProgress(html, isHtml = false) {
  const el = $("#progress");
  el.classList.remove("hidden");
  if (isHtml) el.innerHTML = html; else el.textContent = html;
}
function hideProgress() { $("#progress").classList.add("hidden"); }

function setBusy(busy, msg) {
  state.busy = busy;
  $("#btn-search").disabled = busy;
  $("#source").disabled = busy;   // 검색·다운로드 중에는 플랫폼을 바꾸지 못하게
  $("#btn-search").textContent = busy && msg ? "검색 중…" : "검색";
  if (busy && msg) showProgress(msg);
  updateButtons();
}

// ---------- 설정 / 최초 API 키 입력 ----------
function openSettings(firstRun = false) {
  $("#settings-title").textContent = firstRun ? "API 키 입력" : "설정";
  $("#settings-intro").classList.toggle("hidden", !firstRun);
  $("#settings-error").classList.add("hidden");
  $("#api-key").value = "";
  const g2b = state.sources.find((s) => s.id === "g2b");
  $("#api-key").placeholder = g2b && g2b.has_key ? "저장된 키가 있습니다 (바꿀 때만 입력)" : "공공데이터포털 인증키";
  $("#download-dir").value = state.downloadDir;
  if ($("#key-dir")) $("#key-dir").value = state.keyDir || "";
  if ($("#key-expiry")) $("#key-expiry").value = (g2b && g2b.key_expiry) || "";
  if ($("#api-limit") && state.apiUsage) $("#api-limit").value = state.apiUsage.limit;
  if ($("#platform-list")) {
    $("#platform-list").innerHTML = state.sources
      .map((s) => `<label class="platform-item"><input type="checkbox" value="${esc(s.id)}" ${s.enabled !== false ? "checked" : ""}> ${esc(s.name)}</label>`)
      .join("");
  }
  $("#settings-dialog").showModal();
}

$("#btn-settings").addEventListener("click", () => openSettings(false));
$("#btn-settings-cancel").addEventListener("click", () => $("#settings-dialog").close());
// API 키 없이 창을 닫으면 데모 공고로 바로 써볼 수 있게 플랫폼을 데모로 바꾼다.
$("#settings-dialog").addEventListener("close", () => {
  const g2b = state.sources.find((s) => s.id === "g2b");
  if (g2b && !g2b.has_key && $("#source").value === "g2b" && isEnabled("demo")) {
    $("#source").value = "demo";
    switchView("demo");   // 코드로 값을 바꾸면 change 이벤트가 나지 않으므로 화면 상태도 직접 데모로 맞춘다
    toast("API 키가 없어서 데모(가상 공고)로 바꿨어요. 키가 생기면 ⚙ 설정에서 입력하세요.");
  }
});
$("#show-key").addEventListener("change", (e) => ($("#api-key").type = e.target.checked ? "text" : "password"));

$("#btn-settings-save").addEventListener("click", async () => {
  const btn = $("#btn-settings-save");
  btn.disabled = true;
  btn.textContent = "확인 중…";
  try {
    const data = await api("POST", "/api/settings", {
      source: "g2b",
      api_key: $("#api-key").value.trim(),
      download_dir: $("#download-dir").value.trim(),
      key_dir: $("#key-dir") ? $("#key-dir").value.trim() : "",
      key_expiry: $("#key-expiry") ? $("#key-expiry").value : "",
      ...($("#api-limit") && { api_daily_limit: Number($("#api-limit").value) || 1000 }),
      ...($("#platform-list") && {
        hidden_sources: [...document.querySelectorAll("#platform-list input:not(:checked)")].map((i) => i.value),
      }),
    });
    const st = await api("GET", "/api/state");
    state.sources = st.sources;
    state.downloadDir = st.download_dir;
    state.keyDir = st.key_dir;
    renderDir();
    renderSourceSelect();
    renderApiUsage(st.api_usage);
    renderExpiryBanner();
    $("#settings-dialog").close();
    toast(data.warning || "저장했습니다.", !!data.warning);
  } catch (err) {
    const el = $("#settings-error");
    el.textContent = err.message;
    el.classList.remove("hidden");
  } finally {
    btn.disabled = false;
    btn.textContent = "저장";
  }
});

// "찾아보기": 내 컴퓨터의 폴더 선택 창 (창이 브라우저 뒤에 뜰 수도 있어요)
document.querySelectorAll("button.pick").forEach((btn) =>
  btn.addEventListener("click", async () => {
    const input = $("#" + btn.dataset.target);
    btn.disabled = true;
    btn.textContent = "선택 중…";
    try {
      const data = await api("POST", "/api/pick-folder", { initial: input.value.trim(), title: btn.dataset.title });
      if (data.path) input.value = data.path;
    } catch (err) {
      const el = $("#settings-error");
      el.textContent = err.message;
      el.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "찾아보기";
    }
  }));

// ---------- 프로그램 종료 ----------
$("#btn-quit").addEventListener("click", () => {
  $("#quit-busy").classList.toggle("hidden", !state.busy);
  $("#quit-dialog").showModal();
});
$("#btn-quit-cancel").addEventListener("click", () => $("#quit-dialog").close());
$("#btn-quit-ok").addEventListener("click", async () => {
  $("#quit-dialog").close();
  try {
    await api("POST", "/api/shutdown");
  } catch (err) {
    /* 이미 꺼졌으면 응답이 없을 수 있어요 */
  }
  $("#quit-screen").classList.remove("hidden");
});

// ---------- 설명 말풍선 ----------
// data-tip 이 있는 글자(업무구분, 플랫폼, 검색 공고 수, 조회 기간 등)에 마우스를 올리면 커서 바로 옆에 설명을 띄운다.
(() => {
  const tip = $("#tip");
  let current = null;
  const place = (e) => {
    const pad = 14, w = tip.offsetWidth, h = tip.offsetHeight;
    let x = e.clientX + pad, y = e.clientY + pad;
    if (x + w > window.innerWidth - 8) x = Math.max(8, e.clientX - w - pad);   // 오른쪽이 모자라면 커서 왼쪽에
    if (y + h > window.innerHeight - 8) y = Math.max(8, e.clientY - h - pad);  // 아래가 모자라면 커서 위에
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  };
  document.addEventListener("mouseover", (e) => {
    const el = e.target.closest("[data-tip]");
    if (el === current) return;
    current = el;
    if (!el) return tip.classList.add("hidden");
    tip.textContent = el.dataset.tip;
    tip.classList.remove("hidden");
    place(e);
  });
  document.addEventListener("mousemove", (e) => { if (current) place(e); });
  document.addEventListener("scroll", () => { current = null; tip.classList.add("hidden"); }, true);
  document.addEventListener("mouseout", (e) => { if (!e.relatedTarget) { current = null; tip.classList.add("hidden"); } });
  // 키보드(Tab)로 들어오면 그 요소 바로 아래에 띄운다.
  document.querySelectorAll("[data-tip]").forEach((el) => {
    if (!el.querySelector("input, select, button, a") && !el.hasAttribute("tabindex")) el.tabIndex = 0;
  });
  document.addEventListener("focusin", (e) => {
    const el = e.target.closest("[data-tip]");
    if (!el) return;
    current = el;
    tip.textContent = el.dataset.tip;
    tip.classList.remove("hidden");
    const r = el.getBoundingClientRect();
    tip.style.left = Math.max(8, Math.min(r.left, window.innerWidth - tip.offsetWidth - 8)) + "px";
    tip.style.top = (r.bottom + 6) + "px";
  });
  document.addEventListener("focusout", (e) => {
    if (e.target.closest("[data-tip]")) { current = null; tip.classList.add("hidden"); }
  });
})();

// ---------- 화면이 열려 있다고 서버에 알리기 ----------
// 창 없이 도는 서버는 열린 화면이 몇 분 동안 하나도 없으면 스스로 꺼진다(브라우저만 닫아도 정리되게).
const heartbeat = () => fetch("/api/heartbeat", { method: "POST" }).catch(() => {});
setInterval(heartbeat, 30000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) heartbeat(); });

renderSortMarks();
init().catch((err) => toast(err.message, true));
