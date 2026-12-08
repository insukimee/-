// 설정 도우미: 화면에서 요소를 클릭하면 CSS 선택자를 만들어 window.__pick 에 넣습니다.
// mode: "item"  → 리뷰 카드 (같은 모양의 카드 여러 개와 맞는 선택자)
//       "child" → 리뷰 카드 안의 요소 (카드 기준 상대 선택자)
(() => {
  if (window.__pickerReady) return;
  window.__pickerReady = true;

  const esc = (s) => (window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/([^\w-])/g, "\\$1"));
  // 빌드 도구가 만든 무작위 클래스(예: a1B2c3, sc-xyz123)는 가급적 피함
  const stableClasses = (el) =>
    [...el.classList].filter((c) => !/\d{3,}|^[a-zA-Z]{1,2}\d|^sc-|^css-|__\w{5,}$/.test(c));
  const allClasses = (el) => [...el.classList];

  // 클릭한 요소에서 위로 올라가며 "여러 개 반복되는" 조상을 모두 찾고,
  // 그중 클릭한 요소와 같은 종류를 딱 하나만 품고 있는 가장 바깥 조상을 리뷰 카드로 봄
  function repeatSel(cur) {
    for (const pool of [stableClasses(cur), allClasses(cur)])
      for (const c of pool) {
        const sel = `${cur.tagName.toLowerCase()}.${esc(c)}`;
        const n = document.querySelectorAll(sel).length;
        if (n >= 2 && n <= 500) return { sel, n };
      }
    const parent = cur.parentElement;
    if (parent && parent.id) {
      const same = [...parent.children].filter((x) => x.tagName === cur.tagName);
      if (same.length >= 2) return { sel: `#${esc(parent.id)} > ${cur.tagName.toLowerCase()}`, n: same.length };
    }
    return null;
  }

  function itemSelector(el) {
    const cands = [];
    for (let cur = el; cur && cur !== document.body && cur !== document.documentElement; cur = cur.parentElement) {
      const r = repeatSel(cur);
      if (r) cands.push({ sel: r.sel, el: cur, count: r.n });
    }
    if (!cands.length) return null;
    const inner = cands[0].sel;
    let best = cands[0];
    for (const c of cands) if (c.el.querySelectorAll(inner).length + (c.el.matches(inner) ? 1 : 0) <= 1) best = c;
    return best;
  }

  function childSelector(item, el) {
    if (!item.contains(el) || item === el) return null;
    const tryOne = (sel) => {
      try {
        const found = item.querySelectorAll(sel);
        return found.length >= 1 && found[0] === el ? sel : null;
      } catch { return null; }
    };
    for (const pool of [stableClasses(el), allClasses(el)])
      for (const c of pool) {
        const s = tryOne(`${el.tagName.toLowerCase()}.${esc(c)}`) || tryOne(`.${esc(c)}`);
        if (s) return s;
      }
    for (const a of ["data-testid", "name", "aria-label", "placeholder", "type"]) {
      const v = el.getAttribute(a);
      if (v) { const s = tryOne(`${el.tagName.toLowerCase()}[${a}="${v.replace(/"/g, '\\"')}"]`); if (s) return s; }
    }
    const t = tryOne(el.tagName.toLowerCase());
    if (t) return t;
    // 마지막 수단: 카드 기준 경로
    const parts = [];
    for (let cur = el; cur && cur !== item; cur = cur.parentElement) {
      const idx = [...cur.parentElement.children].indexOf(cur) + 1;
      parts.unshift(`${cur.tagName.toLowerCase()}:nth-child(${idx})`);
    }
    return `:scope > ${parts.join(" > ")}`;
  }

  const box = document.createElement("div");
  box.style.cssText = "position:fixed;pointer-events:none;border:2px solid #e11d48;background:rgba(225,29,72,.08);z-index:2147483646;transition:all .05s";
  const panel = document.createElement("div");
  panel.style.cssText = "position:fixed;top:12px;right:12px;max-width:340px;z-index:2147483647;background:#111;color:#fff;font:14px/1.5 system-ui,sans-serif;padding:12px 14px;border-radius:10px;box-shadow:0 4px 16px rgba(0,0,0,.3)";
  panel.innerHTML = '<div id="__pk_title" style="font-weight:700;margin-bottom:4px"></div><div id="__pk_desc"></div><button id="__pk_skip" style="margin-top:8px;display:none">이 항목 없음 (건너뛰기)</button>';
  document.documentElement.append(box, panel);
  panel.querySelector("#__pk_skip").addEventListener("click", (e) => {
    e.stopPropagation();
    window.__pick = { skipped: true };
    state = null;
  }, true);

  let state = null; // { mode, itemSel, optional }
  window.__pickerStart = (title, desc, mode, itemSel, optional) => {
    state = { mode, itemSel, optional, startedAt: Date.now() };
    window.__pick = null;
    panel.querySelector("#__pk_title").textContent = title;
    panel.querySelector("#__pk_desc").textContent = desc;
    panel.querySelector("#__pk_skip").style.display = optional ? "inline-block" : "none";
  };
  window.__pickerStop = () => { state = null; box.style.display = "none"; panel.remove(); box.remove(); window.__pickerReady = false; };

  document.addEventListener("mousemove", (e) => {
    if (!state || panel.contains(e.target)) { box.style.display = "none"; return; }
    let el = e.target;
    if (state.mode === "item") { const r = itemSelector(el); if (r) el = r.el; }
    const b = el.getBoundingClientRect();
    Object.assign(box.style, { display: "block", left: b.left + "px", top: b.top + "px", width: b.width + "px", height: b.height + "px" });
  }, true);

  document.addEventListener("click", (e) => {
    if (!state || panel.contains(e.target)) return;
    e.preventDefault();
    e.stopPropagation();
    if (Date.now() - state.startedAt < 700) return; // 앞 단계 더블클릭이 넘어온 것
    const el = e.target;
    if (state.mode === "item") {
      const r = itemSelector(el);
      if (!r) { alert("리뷰 카드를 인식하지 못했습니다. 리뷰 한 건 전체를 감싸는 영역을 다시 눌러 주세요."); return; }
      window.__pick = { selector: r.sel, count: r.count };
      state = null; box.style.display = "none";
      return;
    }
    const item = el.closest(state.itemSel);
    if (!item) { alert("리뷰 카드 안의 요소를 눌러 주세요."); return; }
    const sel = childSelector(item, el);
    if (!sel) { alert("선택자를 만들지 못했습니다. 바로 옆 요소를 눌러 보세요."); return; }
    const items = [...document.querySelectorAll(state.itemSel)];
    window.__pick = { selector: sel, index: items.indexOf(item) };
    state = null; box.style.display = "none";
  }, true);
})();
