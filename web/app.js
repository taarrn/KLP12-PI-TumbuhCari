const $ = selector => document.querySelector(selector);
const E = (tag, className, text) => {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text != null) element.textContent = text;
  return element;
};
const A = {
  bm25: { name: "BM25", className: "b", other: "tfidf" },
  tfidf: { name: "TF-IDF", className: "t", other: "bm25" },
};
const params = new URLSearchParams(location.search);
const urlK = Number(params.get("k"));
const urlKParam = params.get("k");
let K = urlKParam === "all"
  ? "all"
  : ([5, 10, 20].includes(urlK)
    ? urlK
    : (matchMedia("(max-width: 560px)").matches ? 5 : 10));
let activeSearch = null;
let evLoaded = false;
let evLoading = false;

function syncKButtons() {
  document.querySelectorAll(".kk button").forEach(button => {
    button.setAttribute("aria-pressed", String(button.dataset.k) === String(K));
  });
}

function updateSearchUrl(query, mode) {
  if (mode === "none") return;
  const url = new URL(location.href);
  if (query) url.searchParams.set("q", query);
  else url.searchParams.delete("q");
  url.searchParams.set("k", String(K));
  url.hash = "cari";
  if (mode === "replace") history.replaceState(null, "", url);
  else history.pushState(null, "", url);
}

function formatCollectionDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat("id-ID", { dateStyle: "medium" }).format(date);
}

async function run(query, historyMode = "push") {
  query = query.trim().slice(0, 200);
  $("#q").value = query;
  document.body.classList.toggle("searching", Boolean(query));

  const out = $("#out");
  const status = $("#search-status");
  if (activeSearch) activeSearch.abort();

  if (!query) {
    updateSearchUrl("", historyMode === "push" ? "replace" : historyMode);
    out.replaceChildren();
    out.setAttribute("aria-busy", "false");
    status.textContent = "";
    activeSearch = null;
    return;
  }

  updateSearchUrl(query, historyMode);
  const controller = new AbortController();
  activeSearch = controller;
  out.setAttribute("aria-busy", "true");
  status.textContent = `Mencari “${query}”…`;

  try {
    const response = await fetch(
      `/api/search?q=${encodeURIComponent(query)}&k=${K}`,
      { signal: controller.signal },
    );
    if (!response.ok) throw new Error(`Pencarian gagal (${response.status}).`);
    const data = await response.json();
    if (controller.signal.aborted) return;
    const count = draw(data);
    status.textContent = count
      ? (data.unlimited
        ? `${count} hasil per metode ditampilkan (Semua).`
        : `${count} hasil per metode.`)
      : `Tidak ada artikel yang cocok dengan “${query}”.`;
  } catch (error) {
    if (error.name === "AbortError") return;
    out.replaceChildren(E("p", "note", "Pencarian gagal. Pastikan server berjalan, lalu coba lagi."));
    status.textContent = "Pencarian gagal.";
  } finally {
    if (activeSearch === controller) {
      activeSearch = null;
      out.setAttribute("aria-busy", "false");
    }
  }
}

function item(key, result) {
  const other = A[A[key].other];
  const listItem = E("li");
  listItem.append(E("span", "rk", result.rank));

  const body = E("div");
  const title = E("a", "ttl", result.title);
  title.href = result.url;
  title.target = "_blank";
  title.rel = "noopener";
  title.setAttribute("aria-label", `${result.title} (membuka tab baru)`);

  const date = formatCollectionDate(result.crawled_at);
  const meta = E("p", "meta");
  meta.append(`${result.source}${date ? ` · Dihimpun ${date}` : ""}. `);
  meta.append(E(
    "span",
    other.className === "b" ? "bt" : "tt",
    result.other_rank ? `Peringkat ${result.other_rank} di ${other.name}` : `Di luar hasil ${other.name}`,
  ));

  const snippet = E("p", "snip");
  if (result.snippet.pre) snippet.append("… ");
  for (const [text, highlighted] of result.snippet.segs) {
    snippet.append(highlighted ? E("mark", null, text) : text);
  }
  if (result.snippet.post) snippet.append(" …");

  body.append(title, meta, snippet);
  listItem.append(body);
  return listItem;
}

function draw(data) {
  const fragment = document.createDocumentFragment();
  const count = Math.max(
    data.results.bm25.items.length,
    data.results.tfidf.items.length,
  );

  if (!count) {
    fragment.append(E(
      "p",
      "note",
      "Coba kata yang lebih umum, misalnya nama gejala atau usia anak.",
    ));
  } else {
    const overlapNote = data.unlimited
      ? `Kedua metode sepakat pada ${data.overlap} artikel dari seluruh hasil yang ditemukan. Bandingkan urutannya, bukan skor mentah antar-metode.`
      : `Kedua metode sepakat pada ${data.overlap} dari ${data.k} artikel teratas. Bandingkan urutannya, bukan skor mentah antar-metode.`;
    fragment.append(E("p", "note", overlapNote));

    const methodSwitch = E("div", "method-switch");
    methodSwitch.setAttribute("role", "group");
    methodSwitch.setAttribute("aria-label", "Pilih metode pencarian");
    for (const key of ["bm25", "tfidf"]) {
      const button = E("button", null, A[key].name);
      button.type = "button";
      button.dataset.method = key;
      button.setAttribute("aria-pressed", key === "bm25");
      methodSwitch.append(button);
    }

    const columns = E("div", "cols");
    columns.dataset.active = "bm25";
    for (const key of ["bm25", "tfidf"]) {
      const column = E("section", `col ${A[key].className}`);
      const heading = E("h2");
      heading.append(E("span", null, A[key].name));
      heading.append(E("small", null, `${data.results[key].ms} ms`));
      const list = E("ol");
      data.results[key].items.forEach(result => list.append(item(key, result)));
      column.append(heading, list);
      columns.append(column);
    }

    methodSwitch.addEventListener("click", event => {
      const button = event.target.closest("button[data-method]");
      if (!button) return;
      columns.dataset.active = button.dataset.method;
      methodSwitch.querySelectorAll("button").forEach(tab => {
        tab.setAttribute("aria-pressed", String(tab === button));
      });
    });

    fragment.append(methodSwitch, columns);
  }

  $("#out").replaceChildren(fragment);
  return count;
}

async function loadInfo() {
  try {
    const response = await fetch("/api/info");
    if (!response.ok) throw new Error(`Info gagal dimuat (${response.status}).`);
    const data = await response.json();
    const sources = new Intl.ListFormat("id", {
      style: "long",
      type: "conjunction",
    }).format(Object.keys(data.sources));
    $("#lede").textContent =
      `${data.docs.toLocaleString("id-ID")} artikel dari ${sources}. ` +
      "Masukkan kata kunci, lalu bandingkan urutan hasil BM25 dan TF-IDF.";
  } catch {
    $("#lede").textContent = "Server belum terhubung. Jalankan python app.py.";
  }
}

function addMetricGlossary(container) {
  const details = E("details", "glossary");
  details.append(E("summary", null, "Arti metrik evaluasi"));
  const definitions = [
    ["P@10", "Proporsi 10 hasil teratas yang dinilai relevan."],
    ["R@10", "Proporsi dokumen relevan dalam pool yang ditemukan di 10 hasil teratas."],
    ["F1@10", "Ringkasan keseimbangan antara precision dan recall."],
    ["nDCG@10", "Kualitas urutan hasil; dokumen relevan di posisi lebih tinggi bernilai lebih besar."],
    ["MAP", "Rata-rata precision pada posisi dokumen relevan di seluruh kueri."],
  ];
  const list = E("dl");
  for (const [term, definition] of definitions) {
    list.append(E("dt", null, term), E("dd", null, definition));
  }
  details.append(list);
  container.append(details);
}

async function loadEval() {
  if (evLoaded || evLoading) return;
  evLoading = true;
  const box = $("#ev");
  const note = $("#evnote");
  note.textContent = "Memuat evaluasi…";

  try {
    const response = await fetch("/api/evaluasi");
    if (!response.ok) throw new Error(`Evaluasi gagal dimuat (${response.status}).`);
    const data = await response.json();
    if (!data.summary) {
      note.textContent = "Belum ada hasil evaluasi. Jalankan python run.py eval.";
      evLoaded = true;
      box.replaceChildren();
      return;
    }

    const summaries = {};
    data.summary.forEach(row => {
      summaries[row.algoritma.includes("BM25") ? "bm25" : "tfidf"] = row;
    });
    if (!summaries.bm25 || !summaries.tfidf) {
      throw new Error("Hasil evaluasi belum memuat kedua metode.");
    }

    box.replaceChildren();
    const metrics = Object.keys(summaries.bm25).filter(key => key !== "algoritma");
    const wins = { bm25: 0, tfidf: 0 };
    let ties = 0;
    for (const metric of metrics) {
      const bm25 = Number(summaries.bm25[metric]);
      const tfidf = Number(summaries.tfidf[metric]);
      if (bm25 > tfidf) wins.bm25++;
      else if (tfidf > bm25) wins.tfidf++;
      else ties++;

      const row = E("div", "mrow");
      const bars = E("div", "bars");
      const values = E("div", "vals");
      const bm25Bar = E("i");
      bm25Bar.style.setProperty("--w", `${bm25 * 100}%`);
      const tfidfBar = E("i", "t");
      tfidfBar.style.setProperty("--w", `${tfidf * 100}%`);
      bars.append(bm25Bar, tfidfBar);
      values.append(
        `BM25 ${bm25.toFixed(3)}`,
        E("br"),
        `TF-IDF ${tfidf.toFixed(3)}`,
      );
      row.append(E("span", "nm", metric), bars, values);
      box.append(row);
    }

    const leader = wins.bm25 === wins.tfidf
      ? "Kedua metode memiliki jumlah kemenangan metrik yang sama"
      : `${wins.bm25 > wins.tfidf ? "BM25" : "TF-IDF"} unggul pada ${Math.max(wins.bm25, wins.tfidf)} metrik`;
    const queryCount = new Set(data.per_query.map(row => row.kueri)).size;
    note.textContent =
      `${leader}${ties ? `; ${ties} metrik seri` : ""}. ` +
      `Dihitung dari ${queryCount} kueri berlabel manual lewat pooling. ` +
      (data.limitation || "");

    addMetricGlossary(box);

    const grouped = {};
    data.per_query.forEach(row => {
      if (!grouped[row.kueri]) grouped[row.kueri] = { relevant: row.jumlah_relevan };
      const query = grouped[row.kueri];
      query[row.algoritma.includes("BM25") ? "bm25" : "tfidf"] = row.AP;
    });
    const table = E("table", "pq");
    table.createCaption().textContent = "Average precision per kueri";
    const header = table.createTHead().insertRow();
    for (const label of ["Kueri", "Artikel relevan", "AP BM25", "AP TF-IDF"]) {
      const cell = E("th", null, label);
      cell.scope = "col";
      header.append(cell);
    }
    const body = table.createTBody();
    for (const [query, values] of Object.entries(grouped)) {
      const row = body.insertRow();
      row.insertCell().textContent = query;
      row.insertCell().textContent = values.relevant;
      const bm25Cell = row.insertCell();
      const tfidfCell = row.insertCell();
      bm25Cell.className = "bt";
      tfidfCell.className = "tt";
      bm25Cell.textContent = Number(values.bm25 || 0).toFixed(3);
      tfidfCell.textContent = Number(values.tfidf || 0).toFixed(3);
    }
    box.append(E("h3", null, "Per kueri"), table);
    evLoaded = true;
  } catch {
    note.textContent = "Evaluasi gagal dimuat. Periksa server, lalu coba lagi.";
    const retry = E("button", "retry", "Coba lagi");
    retry.type = "button";
    retry.addEventListener("click", loadEval);
    box.replaceChildren(retry);
    evLoaded = false;
  } finally {
    evLoading = false;
  }
}

function view() {
  const currentView = location.hash === "#evaluasi" ? "evaluasi" : "cari";
  document.querySelectorAll(".view").forEach(section => {
    section.hidden = section.id !== currentView;
  });
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === `#${currentView}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (currentView === "evaluasi") loadEval();
}

$("#f").addEventListener("submit", event => {
  event.preventDefault();
  run($("#q").value);
});
document.querySelectorAll(".aids a").forEach(link => {
  link.addEventListener("click", event => {
    event.preventDefault();
    run(new URL(link.href).searchParams.get("q"));
  });
});
document.querySelectorAll(".kk button").forEach(button => {
  button.addEventListener("click", () => {
    K = button.dataset.k === "all" ? "all" : Number(button.dataset.k);
    syncKButtons();
    if ($("#q").value.trim()) run($("#q").value, "replace");
  });
});
addEventListener("hashchange", view);
addEventListener("popstate", () => {
  const nextParams = new URLSearchParams(location.search);
  const nextK = Number(nextParams.get("k"));
  K = nextParams.get("k") === "all"
    ? "all"
    : ([5, 10, 20].includes(nextK) ? nextK : K);
  syncKButtons();
  $("#q").value = nextParams.get("q") || "";
  view();
  run($("#q").value, "none");
});

const examples = [
  "cara mengatasi anak tantrum",
  "menu mpasi bayi 6 bulan",
  "jadwal imunisasi dasar lengkap",
  "anak susah makan",
  "penyebab stunting pada anak",
];
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  let index = 0;
  setInterval(() => {
    if (!$("#q").value && document.activeElement !== $("#q")) {
      $("#q").placeholder = examples[++index % examples.length];
    }
  }, 3500);
}

syncKButtons();
view();
loadInfo();
$("#q").value = params.get("q") || "";
run($("#q").value, "none");
