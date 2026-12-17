/* Interactive source tree: a flow diagram from elements and their attributes to the
   dataset collections, datasets and raw data they are calculated from. The facts
   are generated from the code by docs/source_tree_docs.py; this script only walks
   and draws them.

   Each node has a button on each side that opens the next level in that
   direction: ‹ what uses the node (the element and the attributes that read an
   attribute; the attributes and collections that use a dataset or collection),
   › what the node uses (the attributes of an element; the datasets, collections
   and attributes an attribute reads; the inputs of a collection). Clicking the
   button again closes that direction, and the × on a node removes it; both also
   close everything that was only opened from it. */
(function () {
  "use strict";

  const KIND_NAMES = {
    element: "Element",
    attribute: "Attribute",
    collection: "Dataset collection",
    dataset: "Dataset",
    function: "Function",
  };
  const NODE_H = 36;
  const ROW_GAP = 10;
  const COL_GAP = 80;
  const MIN_W = 120;
  const MAX_W = 340;
  // half the width of the buttons on the sides of a node
  const PILL_R = 10;
  // which state wins when two expansions draw the same edge
  const STATE_RANK = { attr: 0, dep: 0, read: 0, possibly: 1, load: 2 };
  const SVG_NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    setAttributes(node, attrs);
    appendChildren(node, children);
    return node;
  }

  function sv(tag, attrs, ...children) {
    const node = document.createElementNS(SVG_NS, tag);
    setAttributes(node, attrs);
    appendChildren(node, children);
    return node;
  }

  function setAttributes(node, attrs) {
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") node.setAttribute("class", value);
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
  }

  function appendChildren(node, children) {
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(child));
    }
  }

  function replaceContent(node, ...children) {
    node.replaceChildren();
    appendChildren(node, children);
  }

  function link(href, text) {
    return href ? el("a", { href, target: "_blank", rel: "noopener" }, text) : text;
  }

  // ---------- the model: facts to graphs ----------

  function makeModel(data) {
    const { elements, nodes } = data;

    // nodes are named by class in the URL, by id where two classes share a name
    const classCount = {};
    for (const node of Object.values(nodes)) classCount[node.class] = (classCount[node.class] || 0) + 1;
    const idOfClass = {};
    for (const [id, node] of Object.entries(nodes)) if (classCount[node.class] === 1) idOfClass[node.class] = id;

    const E = (name) => "E:" + name;
    const A = (element, attribute) => `A:${element}.${attribute}`;
    const N = (id) => "N:" + id;

    function splitAttribute(key) {
      const dot = key.indexOf(".");
      return [key.slice(2, dot), key.slice(dot + 1)];
    }

    function exists(key) {
      if (key.startsWith("E:")) return key.slice(2) in elements;
      if (key.startsWith("A:")) {
        const [element, attribute] = splitAttribute(key);
        return element in elements && attribute in elements[element].attributes;
      }
      return key.slice(2) in nodes;
    }

    function token(key) {
      if (!key.startsWith("N:")) return key;
      const node = nodes[key.slice(2)];
      return idOfClass[node.class] ? "N:" + node.class : key;
    }

    function fromToken(text) {
      if (text.startsWith("N:") && idOfClass[text.slice(2)]) return N(idOfClass[text.slice(2)]);
      return text;
    }

    const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

    function countText(prefix, counts) {
      const parts = Object.entries(counts)
        .filter(([, n]) => n)
        .map(([word, n]) => plural(n, word));
      return parts.length ? `${prefix} ${parts.join(" · ")}` : `${prefix} nothing`;
    }

    // "used by 2 collections · 6 attributes (1 element)": the direct users of a
    // node, the nodes that "Used by" opens
    function usedByText(id) {
      const users = [...new Set((directUsers[id] || []).map((user) => user.key))];
      const kindOf = (key) => (key.startsWith("A:") ? "attribute" : nodes[key.slice(2)].kind);
      const count = (kind) => users.filter((key) => kindOf(key) === kind).length;
      const attributes = users.filter((key) => kindOf(key) === "attribute");
      const elementCount = new Set(attributes.map((key) => splitAttribute(key)[0])).size;
      const parts = [
        count("collection") && plural(count("collection"), "collection"),
        attributes.length && `${plural(attributes.length, "attribute")} (${plural(elementCount, "element")})`,
        count("dataset") && plural(count("dataset"), "dataset"),
        count("function") && plural(count("function"), "function"),
      ].filter(Boolean);
      return parts.length ? `used by ${parts.join(" · ")}` : "used by nothing";
    }

    // "uses 1 collection · 4 datasets": the inputs of a collection
    function usesText(node) {
      const counts = { collection: 0, dataset: 0 };
      for (const id of new Set(Object.values(node.inputs))) counts[nodes[id].kind === "collection" ? "collection" : "dataset"]++;
      return countText("uses", counts);
    }

    function info(key) {
      if (key.startsWith("E:")) {
        const element = elements[key.slice(2)];
        return { kind: "element", label: key.slice(2), lines: [element.type], element };
      }
      if (key.startsWith("A:")) {
        const [elementName, name] = splitAttribute(key);
        const attribute = elements[elementName].attributes[name];
        const n = attribute.uses.length;
        const source = n ? plural(n, "source") : attribute.information.includes("assumption") ? "assumption" : "set in the code";
        return { kind: "attribute", label: name, lines: [`${elementName} · ${source}`], attribute, elementName, name };
      }
      const id = key.slice(2);
      const node = nodes[id];
      const lines =
        node.kind === "collection"
          ? [usedByText(id), usesText(node)]
          : [node.metadata ? node.metadata.short : KIND_NAMES[node.kind], usedByText(id)];
      return { kind: node.kind, label: node.class, lines, node, id };
    }

    // ----- what uses a node directly -----

    const directUsers = {};
    const addUser = (id, user) => (directUsers[id] = directUsers[id] || []).push(user);
    for (const [elementName, element] of Object.entries(elements)) {
      for (const [name, attribute] of Object.entries(element.attributes)) {
        for (const use of attribute.uses) addUser(use.id, { key: A(elementName, name), use });
      }
    }
    for (const [id, node] of Object.entries(nodes)) {
      if (node.kind === "collection") {
        for (const [inputKey, inputId] of Object.entries(node.inputs)) addUser(inputId, { key: N(id), inputKey });
        const outside = new Map();
        for (const facts of Object.values(node.methods)) for (const use of facts.uses) outside.set(use.id, use);
        for (const [useId, use] of outside) addUser(useId, { key: N(id), use });
      } else {
        for (const use of node.uses) addUser(use.id, { key: N(id), use });
      }
    }

    // ----- every attribute that reaches a node, for "used by" -----

    function nodeChild(id, use, state) {
      return { id, methods: use ? use.methods : null, state };
    }

    // the nodes an attribute or node reads, with the methods called on them
    function reads(item) {
      if (item.attribute) return item.attribute.uses.map((use) => nodeChild(use.id, use, "read"));
      const node = nodes[item.id];
      if (node.kind !== "collection") return node.uses.map((use) => nodeChild(use.id, use, "read"));
      const { keys, dynamic, outside } = collectionReads(node, item.methods ? [item.methods] : [], item.state === "possibly");
      return Object.entries(node.inputs)
        .map(([key, id]) => (key in keys ? nodeChild(id, keys[key], "read") : dynamic ? nodeChild(id, null, "possibly") : null))
        .filter(Boolean)
        .concat(outside.map((use) => nodeChild(use.id, use, "read")));
    }

    let usedBy = null;
    function usersOf(id) {
      if (!usedBy) {
        usedBy = {};
        const walk = (item, attributeKey, ids, possibly) => {
          for (const child of reads(item)) {
            if (ids.has(child.id)) continue;
            const maybe = possibly || child.state === "possibly";
            const users = (usedBy[child.id] = usedBy[child.id] || new Map());
            users.set(attributeKey, (users.get(attributeKey) ?? true) && maybe);
            walk(child, attributeKey, new Set([...ids, child.id]), maybe);
          }
        };
        for (const [elementName, element] of Object.entries(elements)) {
          for (const [name, attribute] of Object.entries(element.attributes)) {
            walk({ attribute }, A(elementName, name), new Set(), false);
          }
        }
      }
      return [...(usedBy[id] || new Map()).entries()].map(([key, possibly]) => ({ key, possibly }));
    }

    // the inputs of a collection that the given method lists read
    function collectionReads(node, methodLists, unknownCaller) {
      let dynamic = unknownCaller || methodLists.length === 0;
      const keys = {};
      const outside = [];
      for (const list of methodLists) {
        const methods = list.filter((m) => m in node.methods);
        if (!methods.length) dynamic = true;
        for (const method of methods) {
          const facts = node.methods[method];
          dynamic = dynamic || facts.dynamic;
          for (const [key, use] of Object.entries(facts.keys)) {
            const merged = (keys[key] = keys[key] || { methods: [], conditions: [] });
            merged.methods = [...new Set(merged.methods.concat(use.methods))];
            merged.conditions = merged.conditions.concat(use.conditions);
          }
          outside.push(...facts.uses);
        }
      }
      return { keys, dynamic, outside };
    }

    // ----- graphs -----

    function emptyGraph() {
      return { nodes: new Set(), edges: new Map() };
    }

    function edgeOf(graph, from, to, state) {
      const key = from + ">" + to;
      let edge = graph.edges.get(key);
      if (!edge) {
        edge = { key, from, to, state, unconditional: false, conditions: new Set(), methods: new Set(), inputKeys: new Set() };
        graph.edges.set(key, edge);
      }
      if (STATE_RANK[state] < STATE_RANK[edge.state]) edge.state = state;
      return edge;
    }

    function addEdge(graph, from, to, state, use, inputKey) {
      const edge = edgeOf(graph, from, to, state);
      const conditions = (use && use.conditions) || [];
      if (!conditions.length) edge.unconditional = true;
      conditions.forEach((c) => edge.conditions.add(c));
      ((use && use.methods) || []).forEach((m) => edge.methods.add(m));
      if (inputKey) edge.inputKeys.add(inputKey);
    }

    function mergeInto(target, graph, visible) {
      for (const key of graph.nodes) if (visible.has(key)) target.nodes.add(key);
      for (const edge of graph.edges.values()) {
        if (!visible.has(edge.from) || !visible.has(edge.to)) continue;
        const own = edgeOf(target, edge.from, edge.to, edge.state);
        own.unconditional = own.unconditional || edge.unconditional;
        edge.conditions.forEach((c) => own.conditions.add(c));
        edge.methods.forEach((m) => own.methods.add(m));
        edge.inputKeys.forEach((k) => own.inputKeys.add(k));
      }
    }

    // the next level around `key` in one direction: "uses" (what the node is
    // calculated from) or "usedby" (what is calculated from the node)
    function expansion(key, direction) {
      const graph = emptyGraph();
      graph.nodes.add(key);
      const link = (from, to, state, use, inputKey) => {
        graph.nodes.add(from === key ? to : from);
        addEdge(graph, from, to, state, use, inputKey);
      };
      const uses = direction === "uses";
      if (key.startsWith("E:")) {
        if (uses) for (const name of Object.keys(elements[key.slice(2)].attributes)) link(key, A(key.slice(2), name), "attr");
      } else if (key.startsWith("A:")) {
        const [elementName, name] = splitAttribute(key);
        const element = elements[elementName];
        if (uses) {
          for (const use of element.attributes[name].uses) link(key, N(use.id), "read", use);
          for (const dependency of element.attributes[name].depends_on) link(A(elementName, dependency), key, "dep");
        } else {
          link(E(elementName), key, "attr");
          for (const [other, attribute] of Object.entries(element.attributes)) {
            if (attribute.depends_on.includes(name)) link(key, A(elementName, other), "dep");
          }
        }
      } else {
        const id = key.slice(2);
        const node = nodes[id];
        if (!uses) {
          for (const user of directUsers[id] || []) link(user.key, key, user.inputKey ? "load" : "read", user.use, user.inputKey);
        } else if (node.kind === "collection") {
          for (const [inputKey, inputId] of Object.entries(node.inputs)) link(key, N(inputId), "load", null, inputKey);
        } else {
          for (const use of node.uses) link(key, N(use.id), "read", use);
        }
      }
      return graph;
    }

    // mark the inputs of each shown collection as read, possibly read or only
    // loaded, from the methods that the shown nodes call on the collection
    function contextualize(graph) {
      const loads = [...graph.edges.values()].filter((e) => e.inputKeys.size && nodes[e.from.slice(2)]);
      for (const edge of loads) {
        edge.state = "load";
        edge.methods = new Set();
      }
      for (let pass = 0; pass < 6; pass++) {
        let changed = false;
        for (const edge of loads) {
          const node = nodes[edge.from.slice(2)];
          const callers = [...graph.edges.values()].filter((e) => e.to === edge.from);
          const calling = callers.filter((e) => e.methods.size || e.state === "possibly");
          let state = "load";
          let use = null;
          if (calling.length) {
            const unknown = calling.some((e) => e.state === "possibly" || !e.methods.size);
            const { keys, dynamic } = collectionReads(node, calling.map((e) => [...e.methods]), unknown);
            const key = [...edge.inputKeys][0];
            if (key in keys) [state, use] = ["read", keys[key]];
            else if (dynamic) state = "possibly";
          }
          const methods = new Set(use ? use.methods : []);
          if (state !== edge.state || methods.size !== edge.methods.size) changed = true;
          edge.state = state;
          edge.methods = methods;
          edge.conditions = new Set(use ? use.conditions : []);
          edge.unconditional = !use || !use.conditions.length;
        }
        if (!changed) break;
      }
    }

    return { elements, nodes, E, A, N, exists, token, fromToken, info, usersOf, emptyGraph, mergeInto, expansion, contextualize };
  }

  // ---------- layout: layers from left to right ----------

  function layerOf(key) {
    return key.startsWith("E:") ? 0 : key.startsWith("A:") ? 1 : 2;
  }

  // Lay out the graph in layers. An edge that crosses layers runs through a slot
  // reserved in each layer it crosses, so that it passes between the boxes.
  // Returns the box of each node and the slots of each long edge.
  function layout(graph, sizeOf) {
    const nodeKeys = [...graph.nodes];
    const layer = new Map(nodeKeys.map((key) => [key, layerOf(key)]));
    // a dataset sits to the right of every collection that loads it
    const sourceEdges = [...graph.edges.values()].filter((e) => e.from.startsWith("N:") && e.to.startsWith("N:"));
    for (let i = 0; i < nodeKeys.length; i++) {
      let changed = false;
      for (const edge of sourceEdges) {
        const next = layer.get(edge.from) + 1;
        if (next > layer.get(edge.to)) {
          layer.set(edge.to, next);
          changed = true;
        }
      }
      if (!changed) break;
    }

    // a slot ("dummy") per crossed layer for each edge that skips layers
    const keys = nodeKeys.slice();
    const up = new Map(keys.map((k) => [k, []]));
    const down = new Map(keys.map((k) => [k, []]));
    const connect = (from, to) => {
      down.get(from).push(to);
      up.get(to).push(from);
    };
    const slots = new Map();
    for (const edge of graph.edges.values()) {
      const first = layer.get(edge.from);
      const last = layer.get(edge.to);
      if (last <= first) continue;
      let previous = edge.from;
      const chain = [];
      for (let li = first + 1; li < last; li++) {
        const dummy = `D:${edge.key}:${li}`;
        keys.push(dummy);
        layer.set(dummy, li);
        up.set(dummy, []);
        down.set(dummy, []);
        connect(previous, dummy);
        chain.push(dummy);
        previous = dummy;
      }
      connect(previous, edge.to);
      if (chain.length) slots.set(edge.key, chain);
    }
    const isDummy = (key) => key.startsWith("D:");
    const height = (key) => (isDummy(key) ? 4 : sizeOf(key).h);

    const layers = [];
    for (const key of keys) (layers[layer.get(key)] = layers[layer.get(key)] || []).push(key);
    for (let i = 0; i < layers.length; i++) layers[i] = layers[i] || [];

    // order within the layers by the mean position of the neighbours
    const index = new Map();
    const reindex = () => layers.forEach((list) => list.forEach((k, i) => index.set(k, i)));
    reindex();
    const mean = (list, of) => list.reduce((s, k) => s + of(k), 0) / list.length;
    for (let sweep = 0; sweep < 8; sweep++) {
      const downward = sweep % 2 === 0;
      const order = downward ? layers.map((_, i) => i).slice(1) : layers.map((_, i) => i).slice(0, -1).reverse();
      for (const li of order) {
        const centre = new Map();
        for (const key of layers[li]) {
          const neighbours = (downward ? up : down).get(key);
          centre.set(key, neighbours.length ? mean(neighbours, (k) => index.get(k)) : index.get(key));
        }
        layers[li].sort((a, b) => centre.get(a) - centre.get(b));
        reindex();
      }
    }

    // x by layer; the centre y close to the neighbours, without overlap
    const widths = layers.map((list) => Math.min(MAX_W, Math.max(MIN_W, ...list.filter((k) => !isDummy(k)).map((k) => sizeOf(k).w))));
    const xs = [];
    widths.reduce((x, w, i) => ((xs[i] = x), x + w + COL_GAP), 0);
    const distance = (a, b) => (height(a) + height(b)) / 2 + (isDummy(a) || isDummy(b) ? 6 : ROW_GAP);
    const y = new Map();
    for (const list of layers) list.reduce((at, k, i) => (y.set(k, i ? at + distance(list[i - 1], k) : 0), y.get(k)), 0);
    const place = (list, neighbours) => {
      if (!list.length) return;
      const desired = list.map((k) => {
        const near = neighbours.get(k);
        return near.length ? mean(near, (n) => y.get(n)) : y.get(k);
      });
      const placed = desired.slice();
      for (let i = 1; i < placed.length; i++) placed[i] = Math.max(placed[i], placed[i - 1] + distance(list[i - 1], list[i]));
      const shift = placed.reduce((s, v, i) => s + v - desired[i], 0) / placed.length;
      list.forEach((k, i) => y.set(k, placed[i] - shift));
    };
    for (let round = 0; round < 3; round++) {
      for (let li = 1; li < layers.length; li++) place(layers[li], up);
      for (let li = layers.length - 2; li >= 0; li--) place(layers[li], down);
    }
    const top = Math.min(...keys.map((k) => y.get(k) - height(k) / 2));
    const positions = new Map();
    for (const key of nodeKeys) {
      const li = layer.get(key);
      const h = height(key);
      positions.set(key, { x: xs[li], y: y.get(key) - h / 2 - top, w: widths[li], h, layer: li });
    }
    const routes = new Map();
    for (const [edgeKey, chain] of slots) {
      routes.set(
        edgeKey,
        chain.map((dummy) => {
          const li = layer.get(dummy);
          return { x1: xs[li], x2: xs[li] + widths[li], y: y.get(dummy) - top };
        })
      );
    }
    return { positions, routes };
  }

  // ---------- the view ----------

  function SourceTreeView(root, model) {
    let roots = []; // nodes added from the sidebar or a link
    let expansions = []; // nodes that are open
    let shown = null; // the graph drawn last
    const hidden = new Set(); // nodes removed by the user
    let selected = null;
    let mode = "elements";
    let query = "";
    let sector = "";
    const view = { k: 1, tx: 20, ty: 20 };
    let positions = new Map();
    let routes = new Map(); // the slots of the edges that cross layers
    const cache = new Map();

    // ----- layout of the page -----

    const search = el("input", { type: "search", placeholder: "Filter elements…", class: "source-graph__search", oninput: (e) => ((query = e.target.value.toLowerCase()), renderList()) });
    const sectors = [...new Set(Object.values(model.elements).flatMap((e) => e.sectors))].sort();
    const sectorSelect = el(
      "select",
      { class: "source-graph__sector", onchange: (e) => ((sector = e.target.value), renderList()) },
      el("option", { value: "" }, "All sectors"),
      sectors.map((name) => el("option", { value: name }, name))
    );
    const tabs = ["elements", "datasets"].map((name) =>
      el(
        "button",
        {
          type: "button",
          class: "source-graph__tab",
          "data-mode": name,
          onclick: () => {
            mode = name;
            search.placeholder = name === "elements" ? "Filter elements…" : "Search datasets, collections, authors…";
            sectorSelect.hidden = name !== "elements";
            renderList();
          },
        },
        name === "elements" ? "Elements" : "Datasets"
      )
    );
    const list = el("ul", { class: "source-graph__list" });
    const fullscreenButton = el("button", { type: "button", class: "source-graph__button", onclick: toggleFullscreen }, "Full screen");
    const toolbar = el(
      "div",
      { class: "source-graph__toolbar" },
      el("button", { type: "button", class: "source-graph__button", onclick: () => fit() }, "Fit"),
      el("button", { type: "button", class: "source-graph__button", onclick: clear }, "Clear"),
      fullscreenButton
    );
    const legend = el(
      "div",
      { class: "source-graph__legend" },
      ["element", "attribute", "collection", "dataset"].map((kind) =>
        el("span", { class: "source-graph__legend-item" }, el("span", { class: `source-graph__swatch kind-${kind}` }), KIND_NAMES[kind])
      ),
      el("span", { class: "source-graph__legend-item" }, el("span", { class: "source-graph__line state-read" }), "read"),
      el("span", { class: "source-graph__legend-item" }, el("span", { class: "source-graph__line state-possibly" }), "possibly read (key set at run time)"),
      el("span", { class: "source-graph__legend-item" }, el("span", { class: "source-graph__line state-load" }), "loaded, not read by the attributes shown"),
      el("span", { class: "source-graph__legend-item" }, el("span", { class: "source-graph__if" }, "if"), "only under a condition")
    );

    const edgeLayer = sv("g", { class: "source-graph__edges" });
    const nodeLayer = sv("g", { class: "source-graph__nodes" });
    const scene = sv("g", {}, edgeLayer, nodeLayer);
    const svgRoot = sv(
      "svg",
      { class: "source-graph__svg", tabindex: "0" },
      sv("defs", {}, sv("marker", { id: "source-graph-arrow", viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "7", markerHeight: "7", orient: "auto-start-reverse" }, sv("path", { d: "M 0 0 L 10 5 L 0 10 z" }))),
      scene
    );
    const hint = el("div", { class: "source-graph__hint" }, "Pick an element or a dataset on the left. On a node, ‹ shows what uses it and › what it uses; click again to hide them. × removes the node.");
    const canvas = el("div", { class: "source-graph__canvas" }, svgRoot, hint);
    const details = el("div", { class: "source-graph__details" });
    const sidebar = el(
      "div",
      { class: "source-graph__sidebar" },
      el("div", { class: "source-graph__tabs" }, tabs),
      search,
      sectorSelect,
      list
    );
    root.classList.add("source-graph");
    root.append(toolbar, legend, sidebar, canvas, details);

    // ----- the sidebar -----

    function renderList() {
      tabs.forEach((tab) => tab.classList.toggle("is-active", tab.dataset.mode === mode));
      const items = [];
      if (mode === "elements") {
        let group = null;
        const names = Object.keys(model.elements)
          .filter((name) => !query || name.toLowerCase().includes(query))
          .filter((name) => !sector || model.elements[name].sectors.includes(sector))
          .sort((a, b) => model.elements[a].type.localeCompare(model.elements[b].type) || a.toLowerCase().localeCompare(b.toLowerCase()));
        for (const name of names) {
          if (model.elements[name].type !== group) {
            group = model.elements[name].type;
            items.push(el("li", { class: "source-graph__group" }, group));
          }
          items.push(listEntry(model.E(name), name, null, "element"));
        }
      } else {
        const entries = Object.entries(model.nodes)
          .filter(([, node]) => node.kind !== "function")
          .filter(([, node]) => !query || [node.class, node.name, node.metadata ? node.metadata.citation : ""].join(" ").toLowerCase().includes(query))
          .sort(([, a], [, b]) => a.class.localeCompare(b.class));
        for (const [id, node] of entries) {
          items.push(listEntry(model.N(id), node.class, node.metadata ? node.metadata.short : "collection", node.kind));
        }
      }
      if (!items.length) items.push(el("li", { class: "source-graph__empty" }, "Nothing found"));
      replaceContent(list, items);
    }

    function listEntry(key, label, meta, kind) {
      const shown = positions.has(key);
      return el(
        "li",
        {},
        el(
          "button",
          { type: "button", class: "source-graph__entry" + (shown ? " is-shown" : ""), title: shown ? "Shown in the diagram" : null, onclick: () => show(key) },
          el("span", { class: `source-graph__swatch kind-${kind}` }),
          el("span", { class: "source-graph__entry-text" }, el("span", {}, label), meta ? el("span", { class: "source-graph__meta" }, meta) : null)
        )
      );
    }

    // ----- state -----

    // an expansion is a node and a direction: "<key>|uses" or "<key>|usedby"
    const expansionKey = (key, direction) => `${key}|${direction}`;
    const anchorOf = (expansion) => expansion.slice(0, expansion.lastIndexOf("|"));
    const isOpen = (key, direction) => expansions.includes(expansionKey(key, direction));

    function expansionOf(expansion) {
      if (!cache.has(expansion)) {
        const cut = expansion.lastIndexOf("|");
        cache.set(expansion, model.expansion(expansion.slice(0, cut), expansion.slice(cut + 1)));
      }
      return cache.get(expansion);
    }

    // the number of nodes that opening `key` in `direction` adds
    const countOf = (key, direction) => expansionOf(expansionKey(key, direction)).nodes.size - 1;

    // a direction gets a button while it is open or would show something new:
    // not when all its nodes and connections are already in the diagram
    function canToggle(key, direction) {
      if (isOpen(key, direction)) return true;
      const graph = expansionOf(expansionKey(key, direction));
      if (graph.nodes.size < 2) return false;
      return !shown || [...graph.nodes].some((k) => !shown.nodes.has(k)) || [...graph.edges.keys()].some((k) => !shown.edges.has(k));
    }

    // the open expansions that can be reached from the roots, and the nodes shown
    function reachable() {
      const visible = new Set(roots.filter((k) => !hidden.has(k)));
      const open = [];
      let changed = true;
      while (changed) {
        changed = false;
        for (const expansion of expansions) {
          const anchor = anchorOf(expansion);
          if (open.includes(expansion) || hidden.has(anchor) || !visible.has(anchor)) continue;
          open.push(expansion);
          changed = true;
          for (const node of expansionOf(expansion).nodes) if (!hidden.has(node)) visible.add(node);
        }
      }
      return { visible, open };
    }

    // forget the open expansions that are no longer shown
    function prune() {
      const { visible, open } = reachable();
      expansions = open;
      if (selected && !visible.has(selected)) selected = null;
    }

    function open(key, direction) {
      const expansion = expansionKey(key, direction);
      if (!expansions.includes(expansion)) expansions.push(expansion);
      for (const node of expansionOf(expansion).nodes) hidden.delete(node);
    }

    // from the sidebar: an element opens its attributes, a dataset or
    // collection what uses it
    function show(key) {
      hidden.delete(key);
      if (!roots.includes(key)) roots.push(key);
      const direction = key.startsWith("N:") ? "usedby" : "uses";
      if (countOf(key, direction)) open(key, direction);
      selected = key;
      render(null);
      centreOn(key);
    }

    function toggle(key, direction) {
      if (isOpen(key, direction)) {
        expansions = expansions.filter((e) => e !== expansionKey(key, direction));
        prune();
      } else {
        open(key, direction);
      }
      selected = key;
      render(key);
    }

    function select(key) {
      selected = key;
      render(key);
    }

    function remove(key) {
      roots = roots.filter((k) => k !== key);
      expansions = expansions.filter((e) => anchorOf(e) !== key);
      hidden.add(key);
      prune();
      if (selected === key) selected = null;
      render(null);
    }

    function clear() {
      roots = [];
      expansions = [];
      hidden.clear();
      selected = null;
      render(null);
    }

    function currentGraph() {
      const { visible, open } = reachable();
      const graph = model.emptyGraph();
      roots.forEach((key) => visible.has(key) && graph.nodes.add(key));
      open.forEach((key) => model.mergeInto(graph, expansionOf(key), visible));
      model.contextualize(graph);
      return graph;
    }

    // ----- drawing -----

    const measure = document.createElement("canvas").getContext("2d");
    function textWidth(text, font) {
      measure.font = font;
      return measure.measureText(text).width;
    }
    const fontFamily = getComputedStyle(root).fontFamily || "sans-serif";
    const labelFont = `600 13px ${fontFamily}`;
    const metaFont = `11px ${fontFamily}`;
    // 13 px more per line of text below the label
    const sizeOf = (key) => {
      const info = model.info(key);
      const w = Math.max(textWidth(info.label, labelFont), ...info.lines.map((line) => textWidth(line, metaFont))) + 24;
      return { w, h: NODE_H + 13 * (info.lines.length - 1) };
    };

    function fitText(text, width, font) {
      if (textWidth(text, font) <= width) return text;
      let end = text.length;
      while (end > 1 && textWidth(text.slice(0, end) + "…", font) > width) end--;
      return text.slice(0, end) + "…";
    }

    function render(anchor) {
      const graph = currentGraph();
      shown = graph;
      const previous = anchor && positions.get(anchor);
      ({ positions, routes } = graph.nodes.size ? layout(graph, sizeOf) : { positions: new Map(), routes: new Map() });
      if (previous && positions.has(anchor)) {
        const now = positions.get(anchor);
        view.tx += view.k * (previous.x - now.x);
        view.ty += view.k * (previous.y - now.y);
      }
      hint.hidden = graph.nodes.size > 0;
      draw(graph);
      applyView();
      renderDetails();
      renderList();
      writeHash();
    }

    function highlightOf(graph) {
      if (!selected || !graph.nodes.has(selected)) return null;
      const edges = [...graph.edges.values()].filter((e) => e.from === selected || e.to === selected);
      return { nodes: new Set([selected, ...edges.flatMap((e) => [e.from, e.to])]), edges: new Set(edges.map((e) => e.key)) };
    }

    // an edge from the right of its source to the left of its target, straight
    // through the slots of the layers it crosses; between attributes, an arc on
    // the right. Edges start and end outside the buttons on the sides of the
    // nodes, and at the box where a side has no button.
    function edgePath(edge, slots) {
      const a = positions.get(edge.from);
      const b = positions.get(edge.to);
      const gap = (key, direction) => (canToggle(key, direction) ? PILL_R : 0);
      const start = a.x + a.w + gap(edge.from, "uses");
      if (a.layer === b.layer) {
        const [x1, y1, x2, y2] = [start, a.y + a.h / 2, b.x + b.w + gap(edge.to, "uses"), b.y + b.h / 2];
        return { d: `M ${x1} ${y1} C ${x1 + 40} ${y1}, ${x2 + 40} ${y2}, ${x2} ${y2}`, mid: [Math.max(x1, x2) + 30, (y1 + y2) / 2] };
      }
      const points = [[start, a.y + a.h / 2]];
      for (const slot of slots) points.push([slot.x1, slot.y], [slot.x2, slot.y]);
      points.push([b.x - gap(edge.to, "usedby"), b.y + b.h / 2]);
      let d = `M ${points[0][0]} ${points[0][1]}`;
      for (let i = 1; i < points.length; i++) {
        const [px, py] = points[i - 1];
        const [qx, qy] = points[i];
        if (i % 2 === 0) d += ` L ${qx} ${qy}`; // across a slot
        else {
          const dx = Math.max(20, (qx - px) / 2);
          d += ` C ${px + dx} ${py}, ${qx - dx} ${qy}, ${qx} ${qy}`;
        }
      }
      const [[x1, y1], [x2, y2]] = points;
      return { d, mid: [(x1 + x2) / 2, (y1 + y2) / 2] };
    }

    // what the two directions are called for each kind of node
    function directionLabel(info, direction) {
      if (direction === "uses") return info.kind === "element" ? "Attributes" : "Uses";
      return info.kind === "attribute" ? "Element and readers" : "Used by";
    }

    // the button on a side of a node: ‹ opens what uses it, › what it uses
    function sidePill(key, info, direction, x, y) {
      if (!canToggle(key, direction)) return null;
      const count = countOf(key, direction);
      const opened = isOpen(key, direction);
      const label = directionLabel(info, direction);
      return sv(
        "g",
        { class: "source-graph__pill" + (opened ? " is-open" : ""), "data-direction": direction, transform: `translate(${x},${y})` },
        sv("title", {}, `${label}: ${opened ? "hide" : "show"} ${count} node${count === 1 ? "" : "s"}`),
        sv("rect", { x: -PILL_R, y: -8, width: 2 * PILL_R, height: 16, rx: 8 }),
        sv("text", { y: 4 }, direction === "uses" ? "›" : "‹")
      );
    }

    function draw(graph) {
      const highlight = highlightOf(graph);
      const edgeNodes = [];
      for (const edge of graph.edges.values()) {
        const { d, mid } = edgePath(edge, routes.get(edge.key) || []);
        const conditions = edge.unconditional ? [] : [...edge.conditions];
        const dim = highlight && !highlight.edges.has(edge.key);
        const title = [
          edge.inputKeys.size ? `self.data[${[...edge.inputKeys].map((k) => `"${k}"`).join(", ")}]` : null,
          edge.methods.size ? [...edge.methods].map((m) => `.${m}()`).join(" ") : null,
          conditions.length ? "if " + conditions.join(" or ") : null,
          edge.state === "possibly" ? "possibly read: the key is computed at run time" : null,
          edge.state === "load" ? "loaded by the collection, not read by the attributes shown" : null,
        ]
          .filter(Boolean)
          .join("\n");
        edgeNodes.push(
          sv(
            "g",
            { class: `source-graph__edge state-${edge.state}${dim ? " is-dim" : ""}${highlight && !dim ? " is-lit" : ""}` },
            title ? sv("title", {}, title) : null,
            sv("path", { d: d, "marker-end": "url(#source-graph-arrow)" }),
            sv("path", { d: d, class: "source-graph__hit" }),
            conditions.length
              ? sv("g", { class: "source-graph__cond", transform: `translate(${mid[0]},${mid[1]})` }, sv("rect", { x: -9, y: -7, width: 18, height: 14, rx: 7 }), sv("text", { y: 3.5 }, "if"))
              : null
          )
        );
      }
      replaceContent(edgeLayer, edgeNodes);

      const nodeElements = [];
      for (const [key, pos] of positions) {
        const info = model.info(key);
        const dim = highlight && !highlight.nodes.has(key);
        nodeElements.push(
          sv(
            "g",
            {
              class: `source-graph__node kind-${info.kind}${key === selected ? " is-selected" : ""}${dim ? " is-dim" : ""}`,
              transform: `translate(${pos.x},${pos.y})`,
              "data-key": key,
            },
            sv("title", {}, `${KIND_NAMES[info.kind]}: ${info.label}`),
            sv("rect", { class: "source-graph__box", width: pos.w, height: pos.h, rx: 6 }),
            sv("text", { class: "source-graph__label", x: 12, y: 15 }, fitText(info.label, pos.w - 24, labelFont)),
            info.lines.map((line, i) => sv("text", { class: "source-graph__node-meta", x: 12, y: 29 + 13 * i }, fitText(line, pos.w - 24, metaFont))),
            sidePill(key, info, "usedby", 0, pos.h / 2),
            sidePill(key, info, "uses", pos.w, pos.h / 2),
            sv(
              "g",
              { class: "source-graph__remove", transform: `translate(${pos.w - 1},1)` },
              sv("title", {}, "Remove from the diagram"),
              sv("circle", { r: 7 }),
              sv("path", { d: "M -3 -3 L 3 3 M 3 -3 L -3 3" })
            )
          )
        );
      }
      replaceContent(nodeLayer, nodeElements);
    }

    // ----- pan and zoom -----

    function applyView() {
      scene.setAttribute("transform", `translate(${view.tx},${view.ty}) scale(${view.k})`);
    }

    function fit() {
      if (!positions.size) return;
      let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
      for (const p of positions.values()) {
        x1 = Math.min(x1, p.x);
        y1 = Math.min(y1, p.y);
        x2 = Math.max(x2, p.x + p.w + 60);
        y2 = Math.max(y2, p.y + p.h);
      }
      const width = canvas.clientWidth || 800;
      const height = canvas.clientHeight || 500;
      view.k = Math.min(1.2, Math.max(0.1, Math.min((width - 40) / (x2 - x1), (height - 40) / (y2 - y1))));
      view.tx = 20 - x1 * view.k;
      view.ty = (height - (y2 - y1) * view.k) / 2 - y1 * view.k;
      applyView();
    }

    function centreOn(key) {
      const pos = positions.get(key);
      if (!pos) return;
      const width = canvas.clientWidth || 800;
      const height = canvas.clientHeight || 500;
      view.k = Math.max(view.k, 0.6);
      view.tx = width / 3 - (pos.x + pos.w / 2) * view.k;
      view.ty = height / 2 - (pos.y + pos.h / 2) * view.k;
      applyView();
    }

    svgRoot.addEventListener(
      "wheel",
      (event) => {
        event.preventDefault();
        const rect = svgRoot.getBoundingClientRect();
        const px = event.clientX - rect.left;
        const py = event.clientY - rect.top;
        const k = Math.min(3, Math.max(0.05, view.k * Math.exp(-event.deltaY * 0.0015)));
        view.tx = px - ((px - view.tx) * k) / view.k;
        view.ty = py - ((py - view.ty) * k) / view.k;
        view.k = k;
        applyView();
      },
      { passive: false }
    );

    let drag = null;
    svgRoot.addEventListener("pointerdown", (event) => {
      drag = { x: event.clientX, y: event.clientY, tx: view.tx, ty: view.ty, moved: false, target: event.target };
      svgRoot.setPointerCapture(event.pointerId);
    });
    svgRoot.addEventListener("pointermove", (event) => {
      if (!drag) return;
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
      if (drag.moved) {
        view.tx = drag.tx + dx;
        view.ty = drag.ty + dy;
        applyView();
      }
    });
    svgRoot.addEventListener("pointerup", () => {
      const press = drag;
      drag = null;
      if (press && !press.moved) clickAt(press.target);
    });
    // environments without pointer events
    svgRoot.addEventListener("click", (event) => {
      if (typeof PointerEvent === "undefined") clickAt(event.target);
    });
    svgRoot.addEventListener("keydown", (event) => {
      if ((event.key === "Delete" || event.key === "Backspace") && selected) {
        event.preventDefault();
        remove(selected);
      }
    });

    function clickAt(target) {
      const node = target && target.closest ? target.closest(".source-graph__node") : null;
      if (!node) return;
      const key = node.getAttribute("data-key");
      const pill = target.closest(".source-graph__pill");
      if (target.closest(".source-graph__remove")) remove(key);
      else if (pill) toggle(key, pill.getAttribute("data-direction"));
      else select(key);
    }

    function toggleFullscreen() {
      root.classList.toggle("source-graph--fullscreen");
      fullscreenButton.textContent = root.classList.contains("source-graph--fullscreen") ? "Close" : "Full screen";
      fit();
    }

    // ----- details -----

    function codeLink(url) {
      return url ? el("a", { href: url, target: "_blank", rel: "noopener", class: "source-graph__code" }, "View code") : null;
    }

    function field(name, ...value) {
      return el("div", { class: "source-graph__field" }, el("span", { class: "source-graph__field-name" }, name), el("span", {}, ...value));
    }

    function keyButton(key, label, possibly) {
      return el("button", { type: "button", class: "source-graph__jump" + (possibly ? " is-possibly" : ""), onclick: () => show(key) }, label);
    }

    function renderDetails() {
      if (!selected) {
        replaceContent(details, el("p", { class: "source-graph__meta" }, "Select a node to see its details."));
        return;
      }
      const info = model.info(selected);
      const key = selected;
      const directionButton = (direction) => {
        if (!canToggle(key, direction)) return null;
        const count = countOf(key, direction);
        const opened = isOpen(key, direction);
        return el(
          "button",
          { type: "button", class: "source-graph__button" + (opened ? " is-open" : ""), title: opened ? "Hide" : "Show", onclick: () => toggle(key, direction) },
          `${direction === "usedby" ? "‹ " : ""}${directionLabel(info, direction)} (${count})${direction === "uses" ? " ›" : ""}`
        );
      };
      const parts = [
        el(
          "h3",
          {},
          el("span", { class: `source-graph__swatch kind-${info.kind}` }),
          info.kind === "attribute" ? `${info.elementName}.${info.name}` : info.label,
          codeLink((info.element || info.attribute || info.node).code)
        ),
        el(
          "div",
          { class: "source-graph__actions" },
          directionButton("usedby"),
          directionButton("uses"),
          el("button", { type: "button", class: "source-graph__button source-graph__remove-button", onclick: () => remove(key) }, "Remove from diagram")
        ),
      ];
      if (info.kind === "element") {
        parts.push(el("p", {}, info.element.doc), field("Type", info.element.type), field("Sectors", info.element.sectors.join(", ") || "none"));
      } else if (info.kind === "attribute") {
        const a = info.attribute;
        parts.push(
          el("p", {}, a.doc),
          field("Taken from", a.uses.length ? `${a.uses.length} dataset(s) or collection(s)` : a.information.includes("assumption") ? "an assumption (AssumptionInformation)" : "set in the code, without a dataset"),
          a.depends_on.length ? field("Reads attributes", a.depends_on.join(", ")) : null
        );
      } else {
        const node = info.node;
        parts.push(el("p", {}, node.doc), field("Kind", KIND_NAMES[node.kind]), field("Name", el("code", {}, node.name)));
        if (node.kind === "dataset") {
          if (node.metadata) parts.push(field("Source", node.metadata.citation, " ", link(node.metadata.link, "↗")));
          parts.push(
            field(
              "Raw data",
              node.raw.length
                ? el("ul", { class: "source-graph__files" }, node.raw.map((file) => el("li", {}, link(file.url, el("code", {}, file.path)))))
                : node.downloads
                  ? "downloaded when the dataset is built"
                  : "values typed in the dataset class"
            )
          );
        } else if (node.kind === "collection") {
          parts.push(
            field(
              "Loads",
              Object.entries(node.inputs).map(([key, id], i) => [i ? ", " : "", keyButton(model.N(id), model.nodes[id].class), key !== model.nodes[id].name ? ` (${key})` : ""])
            )
          );
        }
        const users = model.usersOf(info.id);
        if (users.length) {
          parts.push(
            el(
              "details",
              { class: "source-graph__usedby", open: users.length <= 15 },
              el("summary", {}, `Reaches ${users.length} attribute${users.length === 1 ? "" : "s"}, directly or through collections` + (users.some((u) => u.possibly) ? " (italic: possibly)" : "")),
              el("ul", {}, users.map((u) => el("li", {}, keyButton(u.key, u.key.slice(2), u.possibly))))
            )
          );
        }
      }
      replaceContent(details, parts);
    }

    // ----- links: "*<node>" for a root, "<node>:uses" and "<node>:usedby" for
    // an open direction -----

    function writeHash() {
      const tokens = roots.filter((key) => !hidden.has(key)).map((key) => "*" + model.token(key));
      for (const expansion of expansions) {
        const direction = expansion.slice(expansion.lastIndexOf("|") + 1);
        tokens.push(`${model.token(anchorOf(expansion))}:${direction}`);
      }
      const hash = tokens.length ? "#" + tokens.map((t) => encodeURIComponent(t).replace(/%3A/g, ":")).join(",") : "";
      if (location.hash !== hash) history.replaceState(null, "", hash || location.pathname + location.search);
    }

    function readHash() {
      for (const raw of location.hash.slice(1).split(",").filter(Boolean)) {
        const text = decodeURIComponent(raw);
        const match = text.match(/^(\*?)(.*?)(?::(uses|usedby))?$/);
        const key = model.fromToken(match[2]);
        if (!model.exists(key)) continue;
        if (match[1] && !roots.includes(key)) roots.push(key);
        if (match[3]) expansions.push(expansionKey(key, match[3]));
      }
      if (!roots.length && expansions.length) roots = [anchorOf(expansions[0])];
      selected = expansions.length ? anchorOf(expansions[expansions.length - 1]) : roots[roots.length - 1] || null;
    }

    readHash();
    render(null);
    fit();
  }

  function init() {
    const root = document.getElementById("source-tree-app");
    const script = document.getElementById("source-tree-data");
    if (!root || !script) return;
    SourceTreeView(root, makeModel(JSON.parse(script.textContent)));
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
