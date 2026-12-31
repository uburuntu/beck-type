"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const { labels, levels } = JSON.parse($("content").textContent);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const slot = "nectar-meadows-2";
  const styles = ["poppy", "daisy", "cornflower", "marigold"];
  const blooms = [
    ["POPPY", "МАК"],
    ["DAISY", "РОМАШКА"],
    ["CORNFLOWER", "ВАСИЛЁК"],
    ["MARIGOLD", "КАЛЕНДУЛА"],
  ];
  const directions = {
    ArrowLeft: [-1, 0],
    ArrowRight: [1, 0],
    ArrowUp: [0, -1],
    ArrowDown: [0, 1],
  };
  let lang = 0,
    index = 0,
    grid,
    routes,
    width,
    count,
    cells,
    path,
    hint = null;
  let completed = new Set(),
    drag = null,
    rewardTimer,
    messageTimer;
  const tr = (id) => labels[id][lang];
  const pair = (en, ru) => (lang ? ru : en);
  const num = (n) => String(n).padStart(2, "0");
  const tail = () => path[path.length - 1];
  const won = () => grid[tail()] === "H";
  const col = (i) => i % width;
  const row = (i) => Math.floor(i / width);
  const near = (a, b) => Math.abs(col(a) - col(b)) + Math.abs(row(a) - row(b)) === 1;
  const nextNumber = () => 1 + path.filter((i) => /[1-9]/.test(grid[i])).length;
  const filled = () => path.length - 1 - Number(won());
  const position = (p) => (100 * p) / width + "%";

  function readSave() {
    try {
      return JSON.parse(localStorage.getItem(slot));
    } catch {
      return null;
    }
  }
  function save() {
    try {
      // A different puzzle book may share this origin. Keep those wins, too.
      const previous = readSave();
      const wins = new Set(
        Array.isArray(previous?.completed)
          ? previous.completed.filter((grid) => typeof grid === "string")
          : [],
      );
      for (const i of completed) wins.add(levels[i].grid);
      localStorage.setItem(
        slot,
        JSON.stringify({
          current: levels[index].grid,
          lang,
          completed: [...wins],
        }),
      );
    } catch {
      /* Play also works when storage is unavailable. */
    }
  }
  function resume() {
    try {
      const last = readSave();
      if (!last || !Array.isArray(last.completed)) return;
      // Restore by puzzle so a reordered or revised book never awards the wrong meadow.
      const grids = levels.map((level) => level.grid);
      completed = new Set(
        last.completed.map((grid) => grids.indexOf(grid)).filter((i) => i !== -1),
      );
      index = Math.max(0, grids.indexOf(last.current));
      lang = Number(last.lang === 1);
    } catch {
      /* Begin at Poppy Hill. */
    }
  }
  function chooseLanguage() {
    document.documentElement.lang = lang ? "ru" : "en";
    document.title = tr("title") + " · " + levels[index].name[lang];
    document.querySelectorAll("textPath").forEach((t) => (t.textContent = tr("title")));
    document.querySelector("h1").setAttribute("aria-label", tr("title"));
    $("language").textContent = tr("switch");
    $("language").setAttribute("aria-label", pair("Русский", "English"));
    $("language").lang = lang ? "en" : "ru";
    $("help").setAttribute("aria-label", tr("help"));
    $("serial").textContent = num(index + 1);
    $("place").textContent = levels[index].name[lang];
    $("select").setAttribute("aria-label", levels[index].name[lang] + ". " + tr("open"));
    for (const key of ["undo", "reset", "hint"]) $(key).querySelector("span").textContent = tr(key);
    document.querySelectorAll(".close").forEach((b) => b.setAttribute("aria-label", tr("close")));
    document.querySelector("#rules h2").textContent = tr("help");
    document.querySelector("#map h2").textContent = tr("pick");
    document.querySelector("#rules section").replaceChildren(
      ...[1, 2, 3, 4].map((i) => {
        const p = document.createElement("p");
        p.textContent = tr("rules" + i);
        return p;
      }),
    );
    $("garden").setAttribute("aria-label", pair("Meadow", "Луг"));
    $("garden").setAttribute("role", "group");
  }

  function start(level, focus = true) {
    drag = null;
    index = level;
    clearTimeout(rewardTimer);
    clearTimeout(messageTimer);
    grid = levels[level].grid;
    document.querySelector(".board").dataset.season = Math.floor(level / 3);
    routes = levels[level].routes;
    width = Math.sqrt(grid.length);
    count = grid.replace(/[#SH]/g, "").length;
    path = [grid.indexOf("S")];
    hint = null;
    $("sky").style.setProperty("--cell", 100 / width + "%");
    $("sky").style.setProperty("--num", "calc(175 * var(--u) / " + width + ")");
    $("thread").setAttribute("viewBox", "0 0 " + width * 100 + " " + width * 100);
    $("visitor").style.transition = "none";
    $("visitor").style.setProperty("--heading", "210deg");
    $("garden").replaceChildren();
    // Small variations keep the seed-packet print from looking like a set of stamps.
    let seed = 321 + index * 302;
    const speciesMap = [];
    for (let i = 0; i < grid.length; i++) {
      seed = (seed * 16807) % 2147483647;
      const options = [0, 1, 2, 3].filter(
        (j) => speciesMap[i - width] !== j && (!col(i) || speciesMap[i - 1] !== j),
      );
      speciesMap.push(options[seed % options.length]);
    }
    cells = [...grid].map((mark, i) => {
      const jitter = Math.sin(7 * i + index * 3);
      const x = col(i) + 0.5 + 0.025 * jitter;
      const y = row(i) + 0.5 + 0.024 * Math.cos(i * 9);
      const tile = document.createElement(mark === "#" ? "div" : "button");
      tile.dataset.cell = i;
      tile.className = "tile";
      tile.style.left = position(x - 0.5);
      tile.style.top = position(y - 0.5);
      const species =
        width === 4 ? (i + 2 * row(i) + index + Math.floor(i / 5)) % 4 : speciesMap[i];
      const name = styles[species];
      const tilt = Math.round(jitter * 31);
      const turn = 38 + Math.round(24 * Math.cos(i * 4));
      let flower;
      if (mark === "H") {
        flower =
          '<use href="#sun" transform="scale(.91)" opacity=".58"/><use href="#hive" transform="translate(0 14) scale(.87)"/>';
      } else if (mark === "S") {
        tile.classList.add("start");
        flower =
          '<circle r="95" fill="#fff1af" fill-opacity=".13" stroke="#edbc4c" stroke-width="2"/>' +
          '<circle r="84" fill="#19513c" stroke="#edbc4c" stroke-width="3" stroke-dasharray="2 10"/>';
      } else if (mark === "#") {
        tile.classList.add("clover");
        tile.setAttribute("aria-hidden", "true");
        flower = '<use href="#trefoil" transform="scale(1.28) rotate(19)"/>';
      } else {
        const scale = name === "poppy" ? 0.35 : 0.87;
        flower =
          '<g transform="rotate(' +
          tilt +
          ") scale(" +
          scale +
          ')"><use href="#' +
          name +
          '"/></g>';
      }
      const leaves =
        mark === "S" || mark === "#"
          ? ""
          : '<g color="#648c49"><use href="#sprig" transform="rotate(' +
            turn +
            ') scale(.65)"/>' +
            '<use href="#sprig" transform="rotate(' +
            (turn + 179) +
            ') scale(.62)"/></g>' +
            '<use href="#leaf" transform="rotate(' +
            (turn + 64) +
            ') scale(.4)"/>' +
            '<use href="#leaf" transform="rotate(' +
            (turn + 231) +
            ') scale(.4)"/>';
      tile.innerHTML =
        '<svg aria-hidden="true" viewBox="-120 -120 240 240">' +
        leaves +
        "</svg>" +
        '<svg aria-hidden="true" viewBox="-120 -120 240 240" class="bloom">' +
        flower +
        "</svg>";
      if (/[1-9]/.test(mark)) {
        const span = document.createElement("span");
        span.textContent = mark;
        tile.append(span);
      }
      $("garden").append(tile);
      return { tile, x, y, mark, species };
    });
    chooseLanguage();
    render();
    if (focus) focusBee();
    save();
    // Establish the start position before re-enabling motion.
    $("visitor").getBoundingClientRect();
    $("visitor").style.transition = "";
  }

  function allowed(i) {
    if (i < 0 || i >= grid.length || !near(tail(), i) || path.includes(i) || won()) return false;
    const mark = grid[i];
    return mark === "." || (mark === "H" ? filled() === count : Number(mark) === nextNumber());
  }
  function status(first, second, stuck = false) {
    $("line1").textContent = first;
    $("line2").textContent = second;
    document.querySelector(".note").classList.toggle("stuck", stuck);
  }
  function guidance() {
    if (won()) return status(tr("finished"), tr("continue"));
    if (hint !== null) {
      const loc = tr("row") + " " + (row(hint) + 1) + " · " + tr("column") + " " + (col(hint) + 1);
      return status(tr(path.includes(hint) ? "backHint" : "seeHint"), loc);
    }
    if (!cells.some((_, i) => allowed(i))) return status(tr("trapped"), tr("return"), true);
    if (filled() === count) return status(tr("toHive"), tr("home"));
    if (/[1-9]/.test(grid)) return status(tr("order"), tr("order2"));
    status(tr("goal"), tr("goal2"));
  }
  function render() {
    clearTimeout(messageTimer);
    const choices = [];
    for (const [i, c] of cells.entries()) {
      const { tile, mark, species } = c;
      if (mark === "#") continue;
      const picked = path.includes(i);
      const available = allowed(i);
      tile.classList.toggle("picked", picked && mark !== "H");
      tile.classList.toggle("ready", available);
      tile.classList.toggle("hinted", hint === i);
      tile.tabIndex = available || hint === i || (won() && i === tail()) ? 0 : -1;
      const place =
        pair("Row ", "Ряд ") + (row(i) + 1) + pair(", column ", ", столбец ") + (col(i) + 1);
      const label =
        mark === "H"
          ? pair("Hive", "Улей")
          : mark === "S"
            ? pair("Start", "Старт")
            : blooms[species][lang] + (mark === "." ? "" : " " + mark);
      const action =
        i === tail()
          ? pair("Bee", "Пчела")
          : picked
            ? tr("undo")
            : available
              ? pair("Fly", "Лететь")
              : pair("Unavailable", "Недоступно");
      tile.setAttribute("aria-label", [place, label, action].join(". "));
      if (available) choices.push([place, label].join(" "));
    }
    const points = path.map((i) => [100 * cells[i].x, 100 * cells[i].y]);
    let d = "M" + points[0];
    for (let i = 1; i < points.length - 1; i++) {
      const [x, y] = points[i];
      const mid = (j) => [x * 0.8 + points[j][0] * 0.2, y * 0.8 + points[j][1] * 0.2];
      d += " L" + mid(i - 1) + " Q" + points[i] + " " + mid(i + 1);
    }
    d += " L" + points[points.length - 1];
    for (const id of ["under", "trail", "pollen"]) $(id).setAttribute("d", d);
    const c = cells[tail()];
    $("visitor").style.left = position(c.x);
    $("visitor").style.top = position(c.y);
    $("score").textContent = "✿  " + num(filled()) + " / " + num(count);
    $("status").textContent = filled() + " / " + count + ". " + choices.join(". ");
    $("undo").disabled = $("reset").disabled = path.length === 1;
    $("hint").disabled = won();
    guidance();
  }

  function sparks() {
    if (reduced.matches) return;
    const c = cells[tail()];
    for (let k = 0; k < 11; k++) {
      const particle = document.createElement("i");
      particle.style.left = position(c.x);
      particle.style.top = position(c.y);
      particle.style.setProperty("--dx", Math.sin(k * 2) * 46 + "px");
      particle.style.setProperty("--dy", Math.cos(k * 2) * 46 + "px");
      particle.addEventListener("animationend", () => particle.remove(), { once: true });
      $("sparks").append(particle);
    }
  }
  function hintStep() {
    if (won()) return;
    let best = -1,
      suggestion;
    // Prefer a route that matches the whole flight. Otherwise mark the latest
    // point from which there is still a way home, even across multiple moves.
    for (const route of routes) {
      let k = 0;
      while (k < path.length && route[k] === path[k]) k++;
      if (k > best) {
        best = k;
        suggestion = k === path.length ? route[k] : route[k - 1];
      }
    }
    hint = suggestion;
    render();
    cells[hint].tile.focus({ preventScroll: true });
  }
  function reject(i) {
    const c = cells[i];
    if (c) {
      c.tile.classList.remove("bump");
      void c.tile.offsetWidth;
      c.tile.classList.add("bump");
    }
    const msg =
      c?.mark === "H" && filled() !== count
        ? tr("tooSoon")
        : /[1-9]/.test(c?.mark) && Number(c.mark) !== nextNumber()
          ? tr("number") + " " + nextNumber()
          : tr("invalid");
    status(msg, tr("directions"), true);
    clearTimeout(messageTimer);
    messageTimer = setTimeout(guidance, 1600);
  }
  function move(i, quiet = false) {
    if (i === tail()) {
      if (won() && !quiet) reward();
      return;
    }
    const back = path.indexOf(i);
    if (back < 0 && !allowed(i)) {
      if (!quiet) reject(i);
      return;
    }
    const from = tail();
    clearTimeout(rewardTimer);
    if (back < 0) path.push(i);
    else path.length = back + 1;
    hint = null;
    const angle = (Math.atan2(row(i) - row(from), col(i) - col(from)) * 180) / Math.PI;
    $("visitor").style.setProperty("--heading", 180 + angle + "deg");
    render();
    if (back < 0) sparks();
    if (won()) {
      drag = null;
      completed.add(index);
      save();
      rewardTimer = setTimeout(reward, reduced.matches ? 0 : 550);
    }
  }
  function focusBee() {
    cells[tail()].tile.focus({ preventScroll: true });
  }
  function undo() {
    if (path.length > 1) move(path[path.length - 2]);
    focusBee();
  }
  function restart() {
    if (path.length > 1) move(path[0]);
    focusBee();
  }

  function reward() {
    clearTimeout(rewardTimer);
    if (!won() || document.querySelector("dialog[open]")) return;
    const final = completed.size === levels.length;
    document.querySelector("#reward h2").textContent = tr(final ? "final" : "finished");
    document.querySelector("#reward p").textContent = final
      ? tr("complete")
      : tr("done") + "  " + completed.size + " / " + levels.length;
    $("badges").replaceChildren(
      ...levels.map((_, i) => {
        const badge = document.createElement("span");
        badge.textContent = "✿";
        badge.classList.toggle("filled", completed.has(i));
        return badge;
      }),
    );
    $("advance").textContent = tr(final ? "pick" : "next");
    $("replay").textContent = tr("again");
    $("reward").showModal();
    $("advance").focus();
  }
  function pick() {
    const list = document.querySelector("#map section");
    list.replaceChildren(
      ...levels.map((level, i) => {
        const b = document.createElement("button");
        b.classList.toggle("active", i === index);
        b.dataset.level = i;
        if (i === index) b.setAttribute("aria-current", "step");
        const n = document.createElement("span");
        n.textContent = num(i + 1);
        b.append(n, level.name[lang]);
        if (completed.has(i)) {
          b.insertAdjacentHTML(
            "beforeend",
            '<svg viewBox="0 0 32 32" class="tick" aria-hidden="true"><use href="#check"/></svg>',
          );
          b.setAttribute("aria-label", level.name[lang] + ". " + pair("Completed", "Пройдено"));
        }
        b.onclick = () => {
          $("map").close();
          if (i !== index || won()) start(i);
          else focusBee();
        };
        return b;
      }),
    );
    $("map").showModal();
  }

  $("advance").onclick = () => {
    $("reward").close();
    if (completed.size === levels.length) return pick();
    let i = index;
    do i = (i + 1) % levels.length;
    while (completed.has(i));
    start(i);
  };
  $("replay").onclick = () => {
    $("reward").close();
    start(index);
  };
  $("language").onclick = () => {
    lang = 1 - lang;
    chooseLanguage();
    render();
    save();
  };
  $("select").onclick = pick;
  $("help").onclick = () => $("rules").showModal();
  $("undo").onclick = undo;
  $("reset").onclick = restart;
  $("hint").onclick = hintStep;
  document.querySelectorAll("dialog").forEach((dialog) => {
    dialog.querySelector(".close").onclick = () => dialog.close();
    dialog.addEventListener("click", (e) => {
      if (e.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
        dialog.close();
    });
  });

  // Move continuously over adjacent cells. Earlier stops are rewind handles
  // on taps. A brush of a finger can only undo one move at a time.
  const sky = $("sky");
  function point(e) {
    const r = sky.getBoundingClientRect();
    const x = (width * (e.clientX - r.left)) / r.width;
    const y = (width * (e.clientY - r.top)) / r.height;
    return {
      x,
      y,
      i: x < 0 || y < 0 || x >= width || y >= width ? -1 : Math.floor(y) * width + Math.floor(x),
    };
  }
  sky.addEventListener("pointerdown", (e) => {
    if (!e.isPrimary || e.button !== 0) return;
    const p = point(e);
    if (p.i < 0) return;
    e.preventDefault();
    sky.setPointerCapture(e.pointerId);
    drag = {
      ...p,
      origin: p.i,
      id: e.pointerId,
      moved: false,
      fly: p.i === tail() || allowed(p.i),
    };
    if (allowed(p.i)) move(p.i);
  });
  sky.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const p = point(e);
    if (p.i !== drag.origin) drag.moved = true;
    if (!drag.fly || won()) return;
    // Interpolate sparse pointer events to avoid dropping a cell on quick swipes.
    const dx = p.x - drag.x,
      dy = p.y - drag.y;
    const steps = Math.min(80, Math.ceil(Math.hypot(dx, dy) * 6));
    for (let s = 1; s <= steps && drag; s++) {
      const x = drag.x + (dx * s) / steps,
        y = drag.y + (dy * s) / steps;
      if (x < 0 || y < 0 || x >= width || y >= width) continue;
      const i = Math.floor(y) * width + Math.floor(x);
      if (Math.hypot(x - cells[i].x, y - cells[i].y) > 0.43) continue;
      if (allowed(i) || i === path[path.length - 2]) move(i, true);
    }
    if (drag) Object.assign(drag, p);
  });
  sky.addEventListener("pointerup", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const p = point(e);
    const tap = !drag.moved && drag.origin === p.i;
    drag = null;
    if (tap) move(p.i);
  });
  sky.addEventListener("lostpointercapture", () => {
    drag = null;
  });
  sky.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-cell]");
    if (b && e.detail === 0) move(Number(b.dataset.cell));
  });
  document.addEventListener("keydown", (e) => {
    if (e.altKey || e.metaKey || e.ctrlKey || document.querySelector("dialog[open]")) return;
    const dir = directions[e.key];
    if (dir) {
      e.preventDefault();
      if (won()) return;
      const x = col(tail()) + dir[0],
        y = row(tail()) + dir[1];
      const i = y * width + x;
      if (x < 0 || y < 0 || x >= width || y >= width) return reject();
      if (path.includes(i) && i !== path[path.length - 2]) return reject(i);
      move(i);
      focusBee();
    } else if (!e.repeat) {
      if (e.code === "KeyZ" || e.key === "Backspace") {
        e.preventDefault();
        undo();
      }
      if (e.code === "KeyH") hintStep();
      if (e.code === "KeyR") restart();
      if (e.key === "?") $("rules").showModal();
    }
  });
  resume();
  start(index, false);
})();
