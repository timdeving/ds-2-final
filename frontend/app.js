/**
 * Tashkent Navigator: the browser side.
 *
 * Every route is computed in Python (see src/). This file only:
 *   - sends requests to the API (/api/...),
 *   - draws the answers on a Leaflet map,
 *   - keeps the side panel (search boxes, options, results) up to date.
 *
 * Classes:
 *   ApiClient     fetch() wrappers for the API endpoints
 *   MapView       the Leaflet map: tiles, A/B pins, route line, search animation
 *   SearchBox     one input with autocomplete suggestions (answered by the Python API)
 *   ResultsPanel  route summary and the algorithm comparison
 *   App           holds the state and connects everything
 */
"use strict";

const ALGORITHMS = {
  bfs: { label: "BFS", hint: "Breadth-first search: fewest road pieces, ignores how long they are." },
  dijkstra: { label: "Dijkstra", hint: "Explores outward from A in order of distance: always the shortest route." },
};

// Standard OpenStreetMap tiles (free, no API key). Dark mode is a CSS filter on them (see styles.css).
const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

const EXAMPLE_TRIP = { start: "Chorsu Bazaar", end: "Tashkent Tower" };

/* ------------------------------------------------------------------ small helpers */

const Format = {
  number(value) {
    return Math.round(value).toLocaleString("en-US");
  },
  distance(metres) {
    if (metres < 1000) return { value: Math.round(metres), unit: "m", decimals: 0 };
    const km = metres / 1000;
    return { value: km, unit: "km", decimals: km < 10 ? 2 : 1 };
  },
  distanceText(metres) {
    const { value, unit, decimals } = Format.distance(metres);
    return `${value.toFixed(decimals)} ${unit}`;
  },
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text; // textContent: map names can never inject HTML
  return node;
}

function countUp(id, target, decimals = 0) {
  const node = document.getElementById(id);
  const startedAt = performance.now();
  const duration = 700;

  const frame = (now) => {
    const t = Math.min(1, (now - startedAt) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    node.textContent = (target * eased).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
    if (t < 1) requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

function searchColor(progress) {
  // Explored nodes fade from violet (visited first) to cyan (visited last).
  return `hsl(${265 - 75 * progress}, 90%, ${66 - 6 * progress}%)`;
}

/* ------------------------------------------------------------------ API */

class ApiClient {
  async request(path, options = {}) {
    let response;
    try {
      response = await fetch(path, { ...options, headers: { "Content-Type": "application/json" } });
    } catch (error) {
      if (error.name === "AbortError") throw error;
      throw new Error("Can't reach the server. Is it running?");
    }

    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = body && typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`;
      throw new Error(detail);
    }
    return body;
  }

  mapInfo() {
    return this.request("/api/map");
  }

  search(query, signal) {
    return this.request(`/api/search?q=${encodeURIComponent(query)}`, { signal });
  }

  nearest(lat, lon) {
    return this.request(`/api/nearest?lat=${lat}&lon=${lon}`);
  }

  route(body) {
    return this.request("/api/route", { method: "POST", body: JSON.stringify(body) });
  }

  compare(body) {
    return this.request("/api/compare", { method: "POST", body: JSON.stringify(body) });
  }
}

/* ------------------------------------------------------------------ map */

class MapView {
  constructor(elementId, { onClick, onPinMoved }) {
    this.map = L.map(elementId, { zoomControl: false, minZoom: 10 }).setView([41.3111, 69.2797], 12);
    L.control.zoom({ position: "bottomright" }).addTo(this.map);
    this.map.attributionControl.setPrefix(false);

    L.tileLayer(TILE_URL, { attribution: TILE_ATTRIBUTION, maxZoom: 19 }).addTo(this.map);

    this.dotRenderer = L.canvas({ padding: 0.3 }); // thousands of dots draw much faster on a canvas
    this.pins = { start: null, end: null };
    this.routeLayer = L.layerGroup().addTo(this.map);
    this.searchLayer = L.layerGroup().addTo(this.map);
    this.animationId = 0;
    this.onPinMoved = onPinMoved;

    this.map.on("click", (event) => onClick(event.latlng));
  }

  showCity(bounds) {
    const box = L.latLngBounds(bounds);
    this.map.setMaxBounds(box.pad(0.3));
    this.fit(box);
  }

  fit(bounds) {
    this.map.fitBounds(bounds, { ...this.padding(), maxZoom: 16 });
  }

  padding() {
    // Keep things out from under the panel: it sits on the left on a laptop, at the bottom on a phone.
    const panel = document.querySelector(".panel").getBoundingClientRect();
    if (window.innerWidth > 760) return { paddingTopLeft: [panel.right + 30, 40], paddingBottomRight: [50, 40] };
    return { paddingTopLeft: [30, 30], paddingBottomRight: [30, window.innerHeight - panel.top + 30] };
  }

  setPin(role, lat, lon) {
    if (this.pins[role]) {
      this.pins[role].setLatLng([lat, lon]);
      return;
    }

    const icon = L.divIcon({
      className: "",
      html:
        `<div class="pin-wrap"><div class="pin-pulse"></div>` +
        `<div class="pin pin--${role}"><span>${role === "start" ? "A" : "B"}</span></div></div>`,
      iconSize: [36, 48],
      iconAnchor: [18, 44],
    });

    const pin = L.marker([lat, lon], { icon, draggable: true, keyboard: false, zIndexOffset: 1000 });
    pin.on("dragend", () => {
      const position = pin.getLatLng();
      this.onPinMoved(role, position.lat, position.lng);
    });
    this.pins[role] = pin.addTo(this.map);
  }

  removePin(role) {
    if (this.pins[role]) {
      this.pins[role].remove();
      this.pins[role] = null;
    }
  }

  clearRoute() {
    this.animationId += 1; // makes a running search animation stop
    this.routeLayer.clearLayers();
    this.searchLayer.clearLayers();
  }

  /** Draw the explored nodes in the order the algorithm visited them. Resolves false if cancelled. */
  animateSearch(points) {
    const animationId = ++this.animationId;
    const duration = Math.min(2600, 700 + points.length / 6);

    return new Promise((resolve) => {
      if (!points.length) return resolve(true);

      const startedAt = performance.now();
      let drawn = 0;

      const frame = (now) => {
        if (animationId !== this.animationId) return resolve(false);

        const target = Math.min(points.length, Math.ceil(((now - startedAt) / duration) * points.length));
        for (; drawn < target; drawn += 1) {
          L.circleMarker(points[drawn], {
            renderer: this.dotRenderer,
            radius: 2.2,
            stroke: false,
            fillOpacity: 0.8,
            fillColor: searchColor(drawn / points.length),
            interactive: false,
          }).addTo(this.searchLayer);
        }

        if (drawn < points.length) requestAnimationFrame(frame);
        else resolve(true);
      };
      requestAnimationFrame(frame);
    });
  }

  drawRoute(path, start, end) {
    const style = { lineCap: "round", lineJoin: "round", interactive: false };

    // Dashed links from the pins to the road (a searched place can be a little off the road).
    for (const [from, to] of [[start, path[0]], [path[path.length - 1], end]]) {
      L.polyline([from, to], { className: "route-connector", weight: 2.5, dashArray: "2 7", interactive: false })
        .addTo(this.routeLayer);
    }

    const glow = L.polyline(path, { ...style, className: "route-glow", weight: 13 }).addTo(this.routeLayer);
    const line = L.polyline(path, { ...style, className: "route-line", weight: 5.5 }).addTo(this.routeLayer);
    this.animateStroke(glow.getElement());
    this.animateStroke(line.getElement());
  }

  animateStroke(path) {
    // "Draw" the line: hide it behind one long dash, then slide the dash into place.
    const length = path.getTotalLength();
    path.style.strokeDasharray = `${length} ${length}`;
    path.style.strokeDashoffset = `${length}`;
    path.getBoundingClientRect(); // apply the starting state before the transition
    path.style.transition = "stroke-dashoffset 1s ease-in-out";
    path.style.strokeDashoffset = "0";
    path.addEventListener(
      "transitionend",
      () => {
        path.style.strokeDasharray = "";
        path.style.strokeDashoffset = "";
        path.style.transition = "";
      },
      { once: true },
    );
  }
}

/* ------------------------------------------------------------------ search box */

class SearchBox {
  constructor(root, api, { onSelect, onClear }) {
    this.root = root;
    this.input = root.querySelector("input");
    this.list = root.querySelector(".suggestions");
    this.api = api;
    this.onSelect = onSelect;
    this.places = [];
    this.activeIndex = -1;
    this.timer = null;
    this.controller = null;

    this.input.addEventListener("input", () => this.handleInput());
    this.input.addEventListener("keydown", (event) => this.handleKey(event));
    this.input.addEventListener("focus", () => {
      this.input.select();
      if (this.places.length) this.open();
    });
    this.input.addEventListener("blur", () => setTimeout(() => this.close(), 120));
    this.list.addEventListener("mousedown", (event) => {
      const item = event.target.closest("li[data-index]");
      if (item) {
        event.preventDefault();
        this.choose(Number(item.dataset.index));
      }
    });
    root.querySelector(".field__clear").addEventListener("click", () => {
      this.setText("");
      this.places = [];
      this.close();
      onClear();
    });
  }

  setText(text) {
    this.input.value = text;
    this.root.classList.toggle("has-value", text.length > 0);
  }

  handleInput() {
    const query = this.input.value.trim();
    this.root.classList.toggle("has-value", this.input.value.length > 0);
    clearTimeout(this.timer);

    if (query.length < 2) {
      this.places = [];
      this.close();
      return;
    }
    // Wait until the user pauses typing, so we don't send a request for every key.
    this.timer = setTimeout(() => this.fetchSuggestions(query), 140);
  }

  async fetchSuggestions(query) {
    if (this.controller) this.controller.abort(); // forget the answer to an older, slower request
    this.controller = new AbortController();

    try {
      this.places = await this.api.search(query, this.controller.signal);
      this.render(query);
    } catch (error) {
      if (error.name !== "AbortError") this.close();
    }
  }

  render(query) {
    this.list.replaceChildren();
    this.activeIndex = this.places.length ? 0 : -1;

    if (!this.places.length) this.list.append(element("li", "empty", "No matching places"));

    this.places.forEach((place, index) => {
      const item = element("li");
      item.dataset.index = index;
      item.setAttribute("role", "option");
      item.append(this.highlightedName(place.name, query), element("span", "chip", place.category));
      this.list.append(item);
    });

    this.highlight();
    this.open();
  }

  highlightedName(name, query) {
    // The search matches the start of the name, so the first query.length letters are the match.
    const box = element("span", "suggestion__name");
    box.append(element("mark", null, name.slice(0, query.length)), name.slice(query.length));
    return box;
  }

  handleKey(event) {
    if (!this.list.classList.contains("is-open") || !this.places.length) return;

    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      this.activeIndex = (this.activeIndex + step + this.places.length) % this.places.length;
      this.highlight();
    } else if (event.key === "Enter") {
      event.preventDefault();
      this.choose(this.activeIndex);
    } else if (event.key === "Escape") {
      this.close();
    }
  }

  highlight() {
    [...this.list.children].forEach((item, index) => item.classList.toggle("is-active", index === this.activeIndex));
    this.list.children[this.activeIndex]?.scrollIntoView({ block: "nearest" });
  }

  choose(index) {
    const place = this.places[index];
    if (!place) return;
    this.setText(place.name);
    this.close();
    this.input.blur();
    this.onSelect(place);
  }

  open() {
    this.list.classList.add("is-open");
  }

  close() {
    this.list.classList.remove("is-open");
  }
}

/* ------------------------------------------------------------------ results */

class ResultsPanel {
  constructor({ onCompareRowClick }) {
    this.resultCard = document.getElementById("result");
    this.compareCard = document.getElementById("compare");
    this.onCompareRowClick = onCompareRowClick;
  }

  hideRoute() {
    this.resultCard.hidden = true;
  }

  hideComparison() {
    this.compareCard.hidden = true;
  }

  showRoute(route, showLegend) {
    const distance = Format.distance(route.distance_m);
    countUp("result-distance", distance.value, distance.decimals);
    document.getElementById("result-distance-unit").textContent = distance.unit;
    document.getElementById("result-algorithm").textContent = ALGORITHMS[route.algorithm].label;
    countUp("stat-visited", route.visited_count);
    countUp("stat-ms", route.elapsed_ms, route.elapsed_ms < 10 ? 1 : 0);
    // The path lists the route's nodes; the road pieces (edges) are the gaps between them.
    countUp("stat-pieces", route.path.length - 1);
    document.getElementById("search-legend").hidden = !showLegend;

    this.resultCard.hidden = false;
  }

  showComparison(results, activeAlgorithm) {
    const rows = document.getElementById("compare-rows");
    rows.replaceChildren();

    const found = results.filter((result) => result.found);
    const shortest = Math.min(...found.map((result) => result.distance_m));
    const leastWork = Math.min(...found.map((result) => result.visited_count));
    const mostWork = Math.max(1, ...results.map((result) => result.visited_count));

    for (const result of results) {
      const row = element("div", "compare-row");
      row.dataset.algorithm = result.algorithm;
      row.classList.toggle("is-active", result.algorithm === activeAlgorithm);

      const top = element("div", "compare-row__top");
      top.append(element("span", "compare-row__name", ALGORITHMS[result.algorithm].label));
      if (result.found && result.visited_count === leastWork) top.append(element("span", "compare-row__tag", "least work"));
      if (result.found && result.distance_m > shortest * 1.001) {
        top.append(element("span", "compare-row__tag compare-row__tag--warn", "longer route"));
      }
      const numbers = result.found
        ? `${Format.number(result.visited_count)} nodes explored · ${result.elapsed_ms.toFixed(0)} ms · ` +
          Format.distanceText(result.distance_m)
        : "no route";

      const bar = element("div", "compare-row__bar");
      const fill = element("div", "compare-row__fill");
      bar.append(fill);
      row.append(top, element("div", "compare-row__numbers", numbers), bar);
      row.addEventListener("click", () => this.onCompareRowClick(result.algorithm));
      rows.append(row);

      // Grow the bar after the row is on screen, so the width change animates.
      requestAnimationFrame(() => requestAnimationFrame(() => {
        fill.style.width = `${(100 * result.visited_count) / mostWork}%`;
      }));
    }

    this.compareCard.hidden = false;
  }

  setActiveAlgorithm(algorithm) {
    for (const row of document.querySelectorAll(".compare-row")) {
      row.classList.toggle("is-active", row.dataset.algorithm === algorithm);
    }
  }
}

/* ------------------------------------------------------------------ app */

class App {
  constructor() {
    this.api = new ApiClient();
    this.state = { start: null, end: null, algorithm: "dijkstra", animate: true };
    this.mapInfo = null;
    this.requestId = 0;

    this.mapView = new MapView("map", {
      onClick: (latlng) => this.handleMapClick(latlng),
      onPinMoved: (role, lat, lon) => this.dropPin(role, lat, lon),
    });

    this.searchBoxes = {};
    for (const role of ["start", "end"]) {
      this.searchBoxes[role] = new SearchBox(document.getElementById(`${role}-field`), this.api, {
        onSelect: (place) => this.setPoint(role, place),
        onClear: () => this.clearPoint(role),
      });
    }

    this.results = new ResultsPanel({
      onCompareRowClick: (algorithm) => this.setAlgorithm(algorithm),
    });

    this.routeButton = document.getElementById("route-button");
    this.compareButton = document.getElementById("compare-button");
    this.toastElement = document.getElementById("toast");

    this.bindControls();
    this.applyTheme(localStorage.getItem("theme") || "dark");
    this.render();
    this.loadMap();
  }

  bindControls() {
    document.querySelectorAll("#algorithm-control button").forEach((button) =>
      button.addEventListener("click", () => this.setAlgorithm(button.dataset.value)));

    document.getElementById("animate-toggle").addEventListener("change", (event) => {
      this.state.animate = event.target.checked;
      this.findRoute();
    });

    this.routeButton.addEventListener("click", () => this.findRoute());
    this.compareButton.addEventListener("click", () => this.compareAlgorithms());
    document.getElementById("swap-button").addEventListener("click", () => this.swap());
    document.getElementById("theme-toggle").addEventListener("click", () =>
      this.applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
    document.getElementById("hint").addEventListener("click", (event) => {
      if (event.target.closest("button")) this.loadExampleTrip();
    });
  }

  async loadMap() {
    try {
      this.mapInfo = await this.api.mapInfo();
      this.mapView.showCity(this.mapInfo.bounds);
      document.getElementById("map-stats").textContent =
        `${this.mapInfo.name}: ${Format.number(this.mapInfo.node_count)} road points · ` +
        `${Format.number(this.mapInfo.edge_count)} road segments · ${Format.number(this.mapInfo.place_count)} places`;
    } catch (error) {
      document.getElementById("map-stats").textContent = "Could not load the map.";
      this.toast(error.message);
    }
  }

  /* --- choosing points --- */

  handleMapClick(latlng) {
    let role = !this.state.start ? "start" : !this.state.end ? "end" : null;
    if (!role) {
      // Both points are set: a new click starts a new trip.
      this.clearPoint("end");
      role = "start";
    }
    this.dropPin(role, latlng.lat, latlng.lng);
  }

  async dropPin(role, lat, lon) {
    try {
      const nearest = await this.api.nearest(lat, lon);
      if (this.mapInfo && nearest.distance_m > this.mapInfo.max_snap_distance_m) {
        this.toast("That spot is outside the Tashkent road network.");
        const previous = this.state[role];
        if (previous) this.mapView.setPin(role, previous.lat, previous.lon);
        else this.mapView.removePin(role);
        return;
      }
      this.setPoint(role, { name: `Dropped pin (${lat.toFixed(4)}, ${lon.toFixed(4)})`, lat, lon });
    } catch (error) {
      this.toast(error.message);
    }
  }

  setPoint(role, place) {
    this.state[role] = { lat: place.lat, lon: place.lon, label: place.name };
    this.searchBoxes[role].setText(place.name);
    this.mapView.setPin(role, place.lat, place.lon);
    this.results.hideComparison();
    this.render();

    if (this.state.start && this.state.end) this.findRoute();
    else this.mapView.map.flyTo([place.lat, place.lon], Math.max(this.mapView.map.getZoom(), 14), { duration: 0.8 });
  }

  clearPoint(role) {
    this.state[role] = null;
    this.searchBoxes[role].setText("");
    this.mapView.removePin(role);
    this.mapView.clearRoute();
    this.results.hideRoute();
    this.results.hideComparison();
    this.requestId += 1;
    this.setLoading(false);
    this.render();
  }

  swap() {
    [this.state.start, this.state.end] = [this.state.end, this.state.start];
    for (const role of ["start", "end"]) {
      const point = this.state[role];
      this.searchBoxes[role].setText(point ? point.label : "");
      if (point) this.mapView.setPin(role, point.lat, point.lon);
      else this.mapView.removePin(role);
    }
    this.results.hideComparison();
    this.render();
    this.findRoute();
  }

  async loadExampleTrip() {
    try {
      for (const role of ["start", "end"]) {
        const [place] = await this.api.search(EXAMPLE_TRIP[role]);
        if (!place) throw new Error(`"${EXAMPLE_TRIP[role]}" is not on this map.`);
        this.state[role] = { lat: place.lat, lon: place.lon, label: place.name };
        this.searchBoxes[role].setText(place.name);
        this.mapView.setPin(role, place.lat, place.lon);
      }
      this.results.hideComparison();
      this.render();
      this.findRoute();
    } catch (error) {
      this.toast(error.message);
    }
  }

  /* --- options --- */

  setAlgorithm(algorithm) {
    this.state.algorithm = algorithm;
    this.results.setActiveAlgorithm(algorithm);
    this.render();
    this.findRoute();
  }

  applyTheme(theme) {
    document.documentElement.dataset.theme = theme; // the CSS does the rest, map tiles included
    localStorage.setItem("theme", theme);
  }

  /* --- asking the API --- */

  tripPayload() {
    const { start, end } = this.state;
    return { start: { lat: start.lat, lon: start.lon }, end: { lat: end.lat, lon: end.lon } };
  }

  async findRoute() {
    if (!this.state.start || !this.state.end) return;

    const requestId = ++this.requestId; // lets us ignore answers to requests the user has replaced
    const { start, end, algorithm, animate } = this.state;
    this.setLoading(true);
    this.mapView.clearRoute();

    try {
      const route = await this.api.route({ ...this.tripPayload(), algorithm, include_visited: animate });
      if (requestId !== this.requestId) return;

      if (!route.found) {
        this.results.hideRoute();
        this.toast("No route found between these two points.");
        return;
      }

      this.mapView.fit(L.latLngBounds(route.path).extend([start.lat, start.lon]).extend([end.lat, end.lon]));
      if (animate) {
        const finished = await this.mapView.animateSearch(route.visited);
        if (!finished || requestId !== this.requestId) return;
      }

      this.mapView.drawRoute(route.path, [start.lat, start.lon], [end.lat, end.lon]);
      this.results.showRoute(route, animate);
    } catch (error) {
      if (requestId === this.requestId) this.toast(error.message);
    } finally {
      if (requestId === this.requestId) this.setLoading(false);
    }
  }

  async compareAlgorithms() {
    if (!this.state.start || !this.state.end) return;

    this.compareButton.disabled = true;
    try {
      const results = await this.api.compare(this.tripPayload());
      this.results.showComparison(results, this.state.algorithm);
    } catch (error) {
      this.toast(error.message);
    } finally {
      this.render();
    }
  }

  /* --- drawing the panel --- */

  render() {
    const { start, end, algorithm } = this.state;

    document.querySelectorAll("#algorithm-control button").forEach((button) =>
      button.classList.toggle("is-active", button.dataset.value === algorithm));
    document.getElementById("algorithm-hint").textContent = ALGORITHMS[algorithm].hint;

    const ready = Boolean(start && end);
    this.routeButton.disabled = !ready;
    this.compareButton.disabled = !ready;

    const hint = document.getElementById("hint");
    if (!start && !end) {
      hint.replaceChildren(
        "Search for a place or click the map to drop A. ",
        element("button", "link-button", "Try an example trip"),
      );
    } else if (!end) {
      hint.textContent = "Now choose the destination (B): search, or click the map.";
    } else {
      hint.textContent = "Drag A or B to adjust the trip. Clicking the map starts a new one.";
    }
  }

  setLoading(isLoading) {
    this.routeButton.classList.toggle("is-loading", isLoading);
    this.routeButton.querySelector(".button__label").textContent = isLoading ? "Finding route…" : "Find route";
  }

  toast(message) {
    this.toastElement.textContent = message;
    this.toastElement.classList.add("is-visible");
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => this.toastElement.classList.remove("is-visible"), 3500);
  }
}

new App();
