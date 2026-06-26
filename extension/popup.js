const SERVER = "http://localhost:5005";

const $ = (id) => document.getElementById(id);
const views = {
  idle: $("view-idle"),
  loading: $("view-loading"),
  result: $("view-result"),
  error: $("view-error"),
};

function showView(name) {
  Object.entries(views).forEach(([key, el]) => {
    el.hidden = key !== name;
  });
}

function setStatus(state, text) {
  const dot = document.querySelector(".status-dot");
  const txt = document.querySelector(".status-text");
  dot.classList.remove("status-dot-ok", "status-dot-error", "status-dot-checking");
  dot.classList.add(`status-dot-${state}`);
  txt.textContent = text;
}

async function checkServer() {
  setStatus("checking", "检查后端...");
  try {
    const res = await fetch(`${SERVER}/health`);
    if (!res.ok) throw new Error("后端无响应");
    setStatus("ok", "后端已就绪 · localhost:5005");
    return true;
  } catch (e) {
    setStatus("error", "后端未启动，请先运行 server.py");
    return false;
  }
}

async function captureCurrentTab() {
  return new Promise((resolve, reject) => {
    chrome.tabs.captureVisibleTab(null, { format: "png" }, (dataUrl) => {
      if (chrome.runtime.lastError) {
        reject(new Error(chrome.runtime.lastError.message));
      } else {
        resolve(dataUrl);
      }
    });
  });
}

async function analyzeScreenshot(dataUrl) {
  $("loading-text").textContent = "AI 分析中（10-20 秒）...";

  const res = await fetch(`${SERVER}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ image_base64: dataUrl }),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`分析失败: ${errText}`);
  }
  return res.json();
}

function renderResult(result) {
  const { heatmap_base64, metrics } = result;

  $("result-img").src = `data:image/png;base64,${heatmap_base64}`;

  $("m-entropy").textContent = metrics.entropy.toFixed(3);
  $("m-center").textContent = metrics.center_density.toFixed(2);
  $("m-edge").textContent = metrics.edge_neglect.toFixed(2);

  const list = $("top3-list");
  list.innerHTML = "";
  metrics.top3.forEach((p) => {
    const li = document.createElement("li");
    li.innerHTML = `
      <span class="top3-rank">${p.rank}</span>
      <span class="top3-zone">${p.zone}</span>
      <span class="top3-ratio">${(p.ratio * 100).toFixed(1)}%</span>
    `;
    list.appendChild(li);
  });

  showView("result");
}

async function runAnalysis() {
  showView("loading");
  $("loading-text").textContent = "检查后端...";

  const alive = await checkServer();
  if (!alive) {
    $("error-text").textContent = "后端未运行。请在终端执行：\n\ncd ~/Desktop/attention-skill\nsource venv/bin/activate\npython server.py";
    showView("error");
    return;
  }

  $("loading-text").textContent = "截图中...";

  try {
    const dataUrl = await captureCurrentTab();
    const result = await analyzeScreenshot(dataUrl);
    renderResult(result);
  } catch (e) {
    $("error-text").textContent = e.message || "未知错误";
    showView("error");
  }
}

function downloadHeatmap() {
  const src = $("result-img").src;
  if (!src) return;
  const a = document.createElement("a");
  a.href = src;
  a.download = `attention-${Date.now()}.png`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

document.addEventListener("DOMContentLoaded", async () => {
  await checkServer();
  $("btn-analyze").addEventListener("click", runAnalysis);
  $("btn-restart").addEventListener("click", runAnalysis);
  $("btn-retry").addEventListener("click", runAnalysis);
  $("btn-download").addEventListener("click", downloadHeatmap);
});
