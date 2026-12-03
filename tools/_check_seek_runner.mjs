/**
 * Deterministic Node DOM + SVG + Canvas 2D command-buffer verifier for tools.check_seek.
 * Parses a scene's index.html, executes all local scripts in document order inside a fresh
 * Node vm context, seeks window.__edopiSeek(frame) in forward, backward, and seeded-random
 * orders, and hashes the canonical serialized DOM + SVG + Canvas state with SHA-256.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import vm from "node:vm";

function normalizeNum(v) {
  if (typeof v !== "number") return v;
  if (!Number.isFinite(v)) return String(v);
  // Avoid -0 vs 0 differences and tiny floating-point noise
  const rounded = Math.abs(v) < 1e-9 ? 0 : Number(v.toFixed(6));
  return Object.is(rounded, -0) ? 0 : rounded;
}

class MockCanvas2DContext {
  constructor(canvas) {
    this.canvas = canvas;
    this._ops = [];
    this._stateStack = [];
    this._state = {
      fillStyle: "#000000",
      strokeStyle: "#000000",
      lineWidth: 1,
      globalAlpha: 1,
      font: "10px sans-serif",
      textAlign: "start",
      textBaseline: "alphabetic",
      lineCap: "butt",
      lineJoin: "miter",
      globalCompositeOperation: "source-over",
      shadowBlur: 0,
      shadowColor: "rgba(0, 0, 0, 0)",
      shadowOffsetX: 0,
      shadowOffsetY: 0,
      lineDash: [],
    };
    return new Proxy(this, {
      get(target, prop) {
        if (prop in target) return target[prop];
        if (prop in target._state) return target._state[prop];
        return undefined;
      },
      set(target, prop, value) {
        if (prop in target._state) {
          target._state[prop] = typeof value === "number" ? normalizeNum(value) : String(value);
          target._ops.push(["set", prop, target._state[prop]]);
          return true;
        }
        target[prop] = value;
        return true;
      },
    });
  }

  _record(op, ...args) {
    this._ops.push([op, ...args.map(normalizeNum)]);
  }

  clearRect(x, y, w, h) {
    const nx = normalizeNum(Number(x) || 0);
    const ny = normalizeNum(Number(y) || 0);
    const nw = normalizeNum(Number(w) || 0);
    const nh = normalizeNum(Number(h) || 0);
    if (nx <= 0 && ny <= 0 && nw >= (this.canvas.width || 0) && nh >= (this.canvas.height || 0)) {
      // Full-frame clear resets prior frame draw commands so pure redraws hash identically
      this._ops = [["clearRect", nx, ny, nw, nh]];
    } else {
      this._record("clearRect", nx, ny, nw, nh);
    }
  }

  fillRect(x, y, w, h) {
    this._record("fillRect", Number(x) || 0, Number(y) || 0, Number(w) || 0, Number(h) || 0);
  }
  strokeRect(x, y, w, h) {
    this._record("strokeRect", Number(x) || 0, Number(y) || 0, Number(w) || 0, Number(h) || 0);
  }
  beginPath() {
    this._record("beginPath");
  }
  closePath() {
    this._record("closePath");
  }
  moveTo(x, y) {
    this._record("moveTo", Number(x) || 0, Number(y) || 0);
  }
  lineTo(x, y) {
    this._record("lineTo", Number(x) || 0, Number(y) || 0);
  }
  bezierCurveTo(cp1x, cp1y, cp2x, cp2y, x, y) {
    this._record(
      "bezierCurveTo",
      Number(cp1x) || 0,
      Number(cp1y) || 0,
      Number(cp2x) || 0,
      Number(cp2y) || 0,
      Number(x) || 0,
      Number(y) || 0
    );
  }
  quadraticCurveTo(cpx, cpy, x, y) {
    this._record("quadraticCurveTo", Number(cpx) || 0, Number(cpy) || 0, Number(x) || 0, Number(y) || 0);
  }
  arc(x, y, r, sAngle, eAngle, ccw = false) {
    this._record(
      "arc",
      Number(x) || 0,
      Number(y) || 0,
      Number(r) || 0,
      Number(sAngle) || 0,
      Number(eAngle) || 0,
      Boolean(ccw)
    );
  }
  ellipse(x, y, rx, ry, rot, sAngle, eAngle, ccw = false) {
    this._record(
      "ellipse",
      Number(x) || 0,
      Number(y) || 0,
      Number(rx) || 0,
      Number(ry) || 0,
      Number(rot) || 0,
      Number(sAngle) || 0,
      Number(eAngle) || 0,
      Boolean(ccw)
    );
  }
  rect(x, y, w, h) {
    this._record("rect", Number(x) || 0, Number(y) || 0, Number(w) || 0, Number(h) || 0);
  }
  fill(rule) {
    this._record("fill", rule ? String(rule) : "nonzero");
  }
  stroke() {
    this._record("stroke");
  }
  clip() {
    this._record("clip");
  }
  save() {
    this._stateStack.push({ ...this._state });
    this._record("save");
  }
  restore() {
    if (this._stateStack.length > 0) {
      this._state = this._stateStack.pop();
    }
    this._record("restore");
  }
  translate(x, y) {
    this._record("translate", Number(x) || 0, Number(y) || 0);
  }
  rotate(angle) {
    this._record("rotate", Number(angle) || 0);
  }
  scale(x, y) {
    this._record("scale", Number(x) || 0, Number(y) || 0);
  }
  transform(a, b, c, d, e, f) {
    this._record("transform", Number(a) || 0, Number(b) || 0, Number(c) || 0, Number(d) || 0, Number(e) || 0, Number(f) || 0);
  }
  setTransform(a, b, c, d, e, f) {
    this._record("setTransform", Number(a) || 0, Number(b) || 0, Number(c) || 0, Number(d) || 0, Number(e) || 0, Number(f) || 0);
  }
  resetTransform() {
    this._record("resetTransform");
  }
  setLineDash(segments) {
    this._state.lineDash = Array.isArray(segments) ? segments.map((n) => normalizeNum(Number(n) || 0)) : [];
    this._record("setLineDash", ...this._state.lineDash);
  }
  getLineDash() {
    return [...this._state.lineDash];
  }
  fillText(text, x, y) {
    this._record("fillText", String(text), Number(x) || 0, Number(y) || 0);
  }
  strokeText(text, x, y) {
    this._record("strokeText", String(text), Number(x) || 0, Number(y) || 0);
  }
  measureText(text) {
    return { width: String(text || "").length * 6 };
  }
  drawImage(_img, ...args) {
    this._record("drawImage", ...args.map((a) => Number(a) || 0));
  }
  getImageData(_x, _y, w, h) {
    return { width: w || 1, height: h || 1, data: new Uint8ClampedArray((w || 1) * (h || 1) * 4) };
  }
  putImageData(_imgData, x, y) {
    this._record("putImageData", Number(x) || 0, Number(y) || 0);
  }
  createLinearGradient(x0, y0, x1, y1) {
    return { _type: "linearGradient", x0, y0, x1, y1, addColorStop() {} };
  }
  createRadialGradient(x0, y0, r0, x1, y1, r1) {
    return { _type: "radialGradient", x0, y0, r0, x1, y1, r1, addColorStop() {} };
  }
}

function createStyleObject() {
  const store = Object.create(null);
  return new Proxy(store, {
    get(target, prop) {
      if (prop === "setProperty") {
        return (k, v) => {
          target[String(k)] = String(v);
        };
      }
      if (prop === "getPropertyValue") {
        return (k) => target[String(k)] || "";
      }
      if (prop === "removeProperty") {
        return (k) => {
          const old = target[String(k)] || "";
          delete target[String(k)];
          return old;
        };
      }
      if (prop === "_raw") return target;
      return target[prop] !== undefined ? target[prop] : "";
    },
    set(target, prop, value) {
      if (value === null || value === undefined || value === "") {
        delete target[prop];
      } else {
        target[prop] = String(value);
      }
      return true;
    },
  });
}

class MockNode {
  constructor(nodeType, nodeName) {
    this.nodeType = nodeType;
    this.nodeName = nodeName;
    this.parentNode = null;
    this.childNodes = [];
  }
}

class MockTextNode extends MockNode {
  constructor(text) {
    super(3, "#text");
    this.nodeValue = String(text);
  }
  get textContent() {
    return this.nodeValue;
  }
  set textContent(v) {
    this.nodeValue = String(v);
  }
}

class MockElement extends MockNode {
  constructor(tagName, ownerDocument, namespaceURI = null) {
    super(1, String(tagName).toUpperCase());
    this.tagName = String(tagName).toUpperCase();
    this.localName = String(tagName).toLowerCase();
    this.ownerDocument = ownerDocument;
    this.namespaceURI = namespaceURI;
    this.attributes = new Map();
    this.style = createStyleObject();
    this._listeners = new Map();
    this._ctx2d = null;
    this._width = this.tagName === "CANVAS" ? 300 : 0;
    this._height = this.tagName === "CANVAS" ? 150 : 0;

    this.classList = {
      add: (...cls) => {
        const cur = new Set(this.className.split(/\s+/).filter(Boolean));
        for (const c of cls) cur.add(String(c));
        this.className = Array.from(cur).join(" ");
      },
      remove: (...cls) => {
        const cur = new Set(this.className.split(/\s+/).filter(Boolean));
        for (const c of cls) cur.delete(String(c));
        this.className = Array.from(cur).join(" ");
      },
      contains: (c) => this.className.split(/\s+/).filter(Boolean).includes(String(c)),
      toggle: (c) => {
        if (this.classList.contains(c)) {
          this.classList.remove(c);
          return false;
        }
        this.classList.add(c);
        return true;
      },
    };

    const el = this;
    this.dataset = new Proxy(
      {},
      {
        get(_t, prop) {
          if (typeof prop !== "string") return undefined;
          const attr = "data-" + prop.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase());
          return el.attributes.get(attr);
        },
        set(_t, prop, val) {
          const attr = "data-" + prop.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase());
          el.attributes.set(attr, String(val));
          return true;
        },
      }
    );
  }

  get children() {
    return this.childNodes.filter((n) => n.nodeType === 1);
  }

  get id() {
    return this.attributes.get("id") || "";
  }
  set id(v) {
    this.setAttribute("id", String(v));
  }

  get className() {
    return this.attributes.get("class") || "";
  }
  set className(v) {
    this.setAttribute("class", String(v));
  }

  get width() {
    if (this.attributes.has("width")) {
      const n = Number(this.attributes.get("width"));
      if (Number.isFinite(n)) return n;
    }
    return this._width;
  }
  set width(v) {
    const n = Number(v) || 0;
    this._width = n;
    this.attributes.set("width", String(n));
  }

  get height() {
    if (this.attributes.has("height")) {
      const n = Number(this.attributes.get("height"));
      if (Number.isFinite(n)) return n;
    }
    return this._height;
  }
  set height(v) {
    const n = Number(v) || 0;
    this._height = n;
    this.attributes.set("height", String(n));
  }

  get clientWidth() {
    return this.width || (this.ownerDocument && this.ownerDocument._viewportWidth) || 540;
  }
  get clientHeight() {
    return this.height || (this.ownerDocument && this.ownerDocument._viewportHeight) || 960;
  }
  get offsetWidth() {
    return this.clientWidth;
  }
  get offsetHeight() {
    return this.clientHeight;
  }

  get textContent() {
    return this.childNodes.map((n) => n.textContent).join("");
  }
  set textContent(v) {
    this.childNodes = [];
    const s = String(v);
    if (s.length > 0) {
      const t = new MockTextNode(s);
      t.parentNode = this;
      this.childNodes.push(t);
    }
  }

  get innerHTML() {
    return serializeNodeToHtml(this);
  }
  set innerHTML(html) {
    this.childNodes = [];
    const parsed = parseHtmlFragment(String(html || ""), this.ownerDocument);
    for (const child of parsed.slice()) {
      this.appendChild(child);
    }
  }

  setAttribute(name, value) {
    const k = String(name);
    const v = String(value);
    if (k === "style") {
      for (const decl of v.split(";")) {
        const idx = decl.indexOf(":");
        if (idx > 0) {
          const prop = decl.slice(0, idx).trim();
          const pval = decl.slice(idx + 1).trim();
          if (prop) this.style[prop] = pval;
        }
      }
      return;
    }
    this.attributes.set(k, v);
    if (k === "width") this._width = Number(v) || this._width;
    if (k === "height") this._height = Number(v) || this._height;
  }

  getAttribute(name) {
    const k = String(name);
    return this.attributes.has(k) ? this.attributes.get(k) : null;
  }

  hasAttribute(name) {
    return this.attributes.has(String(name));
  }

  removeAttribute(name) {
    this.attributes.delete(String(name));
  }

  appendChild(child) {
    if (!child) return child;
    if (child.parentNode && typeof child.parentNode.removeChild === "function") {
      child.parentNode.removeChild(child);
    }
    child.parentNode = this;
    this.childNodes.push(child);
    return child;
  }

  removeChild(child) {
    const idx = this.childNodes.indexOf(child);
    if (idx >= 0) {
      this.childNodes.splice(idx, 1);
      child.parentNode = null;
    }
    return child;
  }

  insertBefore(newNode, refNode) {
    if (!refNode) return this.appendChild(newNode);
    const idx = this.childNodes.indexOf(refNode);
    if (idx < 0) return this.appendChild(newNode);
    newNode.parentNode = this;
    this.childNodes.splice(idx, 0, newNode);
    return newNode;
  }

  addEventListener(type, fn) {
    if (!this._listeners.has(type)) this._listeners.set(type, []);
    this._listeners.get(type).push(fn);
  }

  removeEventListener(type, fn) {
    const list = this._listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(fn);
    if (idx >= 0) list.splice(idx, 1);
  }

  getBoundingClientRect() {
    const w = this.width || 540;
    const h = this.height || 960;
    return { left: 0, top: 0, right: w, bottom: h, width: w, height: h, x: 0, y: 0 };
  }

  getTotalLength() {
    if (this.attributes.has("data-stroke-length")) {
      const n = Number(this.attributes.get("data-stroke-length"));
      if (Number.isFinite(n) && n > 0) return n;
    }
    if (this.localName === "circle" && this.attributes.has("r")) {
      const r = Number(this.attributes.get("r")) || 0;
      if (r > 0) return 2 * Math.PI * r;
    }
    if (this.localName === "line") {
      const x1 = Number(this.attributes.get("x1")) || 0;
      const y1 = Number(this.attributes.get("y1")) || 0;
      const x2 = Number(this.attributes.get("x2")) || 0;
      const y2 = Number(this.attributes.get("y2")) || 0;
      const d = Math.hypot(x2 - x1, y2 - y1);
      if (d > 0) return d;
    }
    return 240;
  }

  getContext(type) {
    if (this.tagName !== "CANVAS") return null;
    if (type === "2d") {
      if (!this._ctx2d) {
        this._ctx2d = new MockCanvas2DContext(this);
      }
      return this._ctx2d;
    }
    return null;
  }

  querySelector(selector) {
    const list = this.querySelectorAll(selector);
    return list.length > 0 ? list[0] : null;
  }

  querySelectorAll(selector) {
    const groups = String(selector || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const out = [];
    const seen = new Set();
    const walk = (node) => {
      for (const child of node.childNodes) {
        if (child.nodeType === 1) {
          for (const g of groups) {
            if (matchesSelectorChain(child, g, this) && !seen.has(child)) {
              seen.add(child);
              out.push(child);
            }
          }
          walk(child);
        }
      }
    };
    walk(this);
    return out;
  }

  getElementsByTagName(tag) {
    const want = String(tag || "").toUpperCase();
    const out = [];
    const walk = (node) => {
      for (const child of node.childNodes) {
        if (child.nodeType === 1) {
          if (want === "*" || child.tagName === want) out.push(child);
          walk(child);
        }
      }
    };
    walk(this);
    return out;
  }
}

function matchesSimpleSelector(el, sel) {
  if (!el || el.nodeType !== 1) return false;
  if (sel === "*") return true;
  let rest = sel.trim();
  const attrMatches = [];
  rest = rest.replace(/\[([^\]=]+)(?:=["']?([^"'\]]*)["']?)?\]/g, (_m, k, v) => {
    attrMatches.push([k.trim(), v]);
    return "";
  });
  let idMatch = null;
  rest = rest.replace(/#([A-Za-z0-9_-]+)/g, (_m, id) => {
    idMatch = id;
    return "";
  });
  const classes = [];
  rest = rest.replace(/\.([A-Za-z0-9_-]+)/g, (_m, c) => {
    classes.push(c);
    return "";
  });
  const tag = rest.trim().toUpperCase();
  if (tag && el.tagName !== tag) return false;
  if (idMatch !== null && el.id !== idMatch) return false;
  if (classes.length > 0) {
    const elClasses = el.className.split(/\s+/).filter(Boolean);
    for (const c of classes) {
      if (!elClasses.includes(c)) return false;
    }
  }
  for (const [k, v] of attrMatches) {
    if (!el.hasAttribute(k)) return false;
    if (v !== undefined && el.getAttribute(k) !== v) return false;
  }
  return true;
}

function matchesSelectorChain(el, selector, rootBoundary) {
  const parts = selector.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return false;
  if (!matchesSimpleSelector(el, parts[parts.length - 1])) return false;
  let cur = el.parentNode;
  for (let i = parts.length - 2; i >= 0; i -= 1) {
    let found = false;
    while (cur && cur !== rootBoundary && cur.nodeType === 1) {
      if (matchesSimpleSelector(cur, parts[i])) {
        found = true;
        cur = cur.parentNode;
        break;
      }
      cur = cur.parentNode;
    }
    if (!found) return false;
  }
  return true;
}

const VOID_TAGS = new Set([
  "area",
  "base",
  "br",
  "col",
  "embed",
  "hr",
  "img",
  "input",
  "link",
  "meta",
  "param",
  "source",
  "track",
  "wbr",
]);

function parseAttributes(attrStr) {
  const attrs = [];
  const re = /([A-Za-z_:][A-Za-z0-9_.:-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
  let m;
  while ((m = re.exec(attrStr)) !== null) {
    attrs.push([m[1], m[2] ?? m[3] ?? m[4] ?? ""]);
  }
  return attrs;
}

function parseHtmlFragment(html, doc) {
  const root = new MockElement("__fragment__", doc);
  const stack = [root];
  const tokenRe = /<!--[\s\S]*?-->|<\/([A-Za-z][A-Za-z0-9:-]*)\s*>|<([A-Za-z][A-Za-z0-9:-]*)((?:\s+[^<>]*?)?)\s*(\/?)>|([^<]+)/g;
  let m;
  while ((m = tokenRe.exec(html)) !== null) {
    const parent = stack[stack.length - 1];
    if (m[0].startsWith("<!--")) {
      continue;
    } else if (m[1]) {
      const closeTag = m[1].toUpperCase();
      for (let i = stack.length - 1; i >= 1; i -= 1) {
        if (stack[i].tagName === closeTag) {
          stack.length = i;
          break;
        }
      }
    } else if (m[2]) {
      const tag = m[2];
      const attrStr = m[3] || "";
      const selfClose = m[4] === "/" || VOID_TAGS.has(tag.toLowerCase());
      const el = doc.createElement(tag);
      for (const [k, v] of parseAttributes(attrStr)) {
        el.setAttribute(k, v);
      }
      parent.appendChild(el);
      if (!selfClose) {
        stack.push(el);
      }
    } else if (m[5]) {
      const text = m[5];
      if (text.length > 0) {
        const t = new MockTextNode(text);
        parent.appendChild(t);
      }
    }
  }
  return root.childNodes;
}

function serializeNodeToHtml(node) {
  if (node.nodeType === 3) return node.nodeValue;
  if (node.nodeType !== 1) return "";
  const tag = node.localName;
  const parts = [];
  for (const [k, v] of node.attributes.entries()) {
    parts.push(`${k}="${v}"`);
  }
  const attrStr = parts.length ? " " + parts.join(" ") : "";
  const inner = node.childNodes.map(serializeNodeToHtml).join("");
  return `<${tag}${attrStr}>${inner}</${tag}>`;
}

function serializeDomSnapshot(doc) {
  function serializeNode(node) {
    if (node.nodeType === 3) {
      const trimmed = node.nodeValue.trim();
      return trimmed ? { t: trimmed } : null;
    }
    if (node.nodeType !== 1) return null;
    if (node.tagName === "SCRIPT" || node.tagName === "STYLE") return null;

    const attrs = {};
    for (const k of Array.from(node.attributes.keys()).sort()) {
      attrs[k] = node.attributes.get(k);
    }
    const rawStyle = node.style._raw || {};
    const style = {};
    for (const k of Object.keys(rawStyle).sort()) {
      style[k] = rawStyle[k];
    }

    const out = {
      tag: node.tagName,
    };
    if (Object.keys(attrs).length > 0) out.attrs = attrs;
    if (Object.keys(style).length > 0) out.style = style;
    if (node.tagName === "CANVAS") {
      out.canvas = {
        width: node.width,
        height: node.height,
        ops: node._ctx2d ? node._ctx2d._ops : [],
      };
    }
    const children = [];
    for (const c of node.childNodes) {
      const s = serializeNode(c);
      if (s !== null) children.push(s);
    }
    if (children.length > 0) out.children = children;
    return out;
  }

  return serializeNode(doc.body || doc.documentElement);
}

class MockDocument {
  constructor(width, height) {
    this._viewportWidth = width;
    this._viewportHeight = height;
    this._listeners = new Map();
    this.readyState = "loading";
    this.documentElement = new MockElement("html", this);
    this.head = new MockElement("head", this);
    this.body = new MockElement("body", this);
    this.documentElement.appendChild(this.head);
    this.documentElement.appendChild(this.body);
  }
  createElement(tag) {
    return new MockElement(tag, this);
  }
  createElementNS(ns, tag) {
    return new MockElement(tag, this, ns);
  }
  createTextNode(text) {
    return new MockTextNode(text);
  }
  getElementById(id) {
    return this.documentElement.querySelector(`#${id}`);
  }
  querySelector(sel) {
    return this.documentElement.querySelector(sel);
  }
  querySelectorAll(sel) {
    return this.documentElement.querySelectorAll(sel);
  }
  getElementsByTagName(tag) {
    return this.documentElement.getElementsByTagName(tag);
  }
  addEventListener(type, fn) {
    if (!this._listeners.has(type)) this._listeners.set(type, []);
    this._listeners.get(type).push(fn);
  }
  removeEventListener(type, fn) {
    const list = this._listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(fn);
    if (idx >= 0) list.splice(idx, 1);
  }
  _dispatch(type) {
    const list = this._listeners.get(type) || [];
    for (const fn of list) fn({ type });
  }
}

function extractScriptsAndCleanHtml(html) {
  const scripts = [];
  const scriptRe = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi;
  const cleaned = html.replace(scriptRe, (_full, attrStr, body) => {
    const attrs = Object.fromEntries(parseAttributes(attrStr || ""));
    scripts.push({
      src: attrs.src || null,
      type: (attrs.type || "text/javascript").toLowerCase(),
      code: body || "",
    });
    return "";
  });
  return { scripts, cleanedHtml: cleaned };
}

function resolveLocalPath(src, sceneDir, workspaceRoot) {
  if (/^https?:\/\//i.test(src)) {
    throw new Error(`EXTERNAL_SCRIPT_URL_NOT_ALLOWED: ${src}`);
  }
  if (src.startsWith("/")) {
    return path.resolve(workspaceRoot, src.slice(1));
  }
  return path.resolve(sceneDir, src);
}

async function runScriptInContext(script, context, sceneDir, workspaceRoot) {
  if (script.src) {
    const resolved = resolveLocalPath(script.src, sceneDir, workspaceRoot);
    if (!fs.existsSync(resolved)) {
      throw new Error(`SCRIPT_NOT_FOUND: ${script.src} (resolved: ${resolved})`);
    }
    const lower = resolved.toLowerCase();

    // Handle real ESM module scripts (e.g. three.module.js)
    if (script.type === "module" || lower.endsWith(".mjs") || lower.endsWith("three.module.js")) {
      const mod = await import(pathToFileURL(resolved).href);
      if (lower.includes("three")) {
        context.window.THREE = mod;
        context.THREE = mod;
      }
      return;
    }

    const code = fs.readFileSync(resolved, "utf-8");
    try {
      vm.runInContext(code, context, { filename: resolved });
    } catch (err) {
      // Only allow browser-only bundle fallback for third-party bundles under node_modules.
      // Never swallow syntax or runtime errors in brand/components/ or scene scripts.
      const isThirdPartyBundle = lower.includes(`${path.sep}node_modules${path.sep}`) || lower.includes("/node_modules/");
      if (isThirdPartyBundle && lower.includes("paper")) {
        context.window.paper = context.window.paper || { __loadedScript: script.src };
      } else if (isThirdPartyBundle && lower.includes("pixi")) {
        context.window.PIXI = context.window.PIXI || { __loadedScript: script.src };
      } else if (isThirdPartyBundle && lower.includes("p5")) {
        context.window.p5 = context.window.p5 || { __loadedScript: script.src };
      } else {
        throw err;
      }
    }
    return;
  }

  let code = script.code || "";
  if (script.type === "module") {
    // Resolve local static ES imports (e.g. `import * as THREE from "/node_modules/three/build/three.module.js";`)
    const importRe = /^\s*import\s+\*\s+as\s+([A-Za-z_$][A-Za-z0-9_$]*)\s+from\s+["']([^"']+)["']\s*;?/gm;
    const bindings = [];
    code = code.replace(importRe, (_m, alias, spec) => {
      bindings.push({ alias, spec });
      return "";
    });
    for (const { alias, spec } of bindings) {
      const resolved = resolveLocalPath(spec, sceneDir, workspaceRoot);
      const mod = await import(pathToFileURL(resolved).href);
      context[alias] = mod;
      context.window[alias] = mod;
    }
  }
  vm.runInContext(code, context, { filename: path.join(sceneDir, "index.html#inline-script") });
}

function hashSnapshot(snapshot) {
  const canonical = JSON.stringify(snapshot);
  return crypto.createHash("sha256").update(canonical).digest("hex");
}

async function main() {
  const rawInput = fs.readFileSync(0, "utf-8");
  const payload = JSON.parse(rawInput);
  const { sceneDir, workspaceRoot, width = 540, height = 960, orders } = payload;

  const indexPath = path.join(sceneDir, "index.html");
  if (!fs.existsSync(indexPath)) {
    throw new Error(`INDEX_HTML_NOT_FOUND: ${indexPath}`);
  }
  const html = fs.readFileSync(indexPath, "utf-8");
  const { scripts, cleanedHtml } = extractScriptsAndCleanHtml(html);

  const doc = new MockDocument(width, height);
  const bodyMatch = cleanedHtml.match(/<body\b[^>]*>([\s\S]*?)<\/body>/i);
  const bodyHtml = bodyMatch ? bodyMatch[1] : cleanedHtml;
  doc.body.innerHTML = bodyHtml;

  const winListeners = new Map();
  const win = {
    document: doc,
    innerWidth: width,
    innerHeight: height,
    devicePixelRatio: 1,
    navigator: {
      userAgent: `Node/${process.version} EdopiCheckSeek/1.0`,
      platform: process.platform,
      language: "en-US",
      hardwareConcurrency: 4,
    },
    location: {
      href: `http://127.0.0.1/scene/index.html`,
      protocol: "http:",
      host: "127.0.0.1",
      hostname: "127.0.0.1",
      pathname: "/scene/index.html",
      search: "",
      hash: "",
    },
    performance: {
      now: () => 0,
    },
    screen: { width, height, availWidth: width, availHeight: height },
    HTMLElement: MockElement,
    SVGElement: MockElement,
    HTMLCanvasElement: MockElement,
    CanvasRenderingContext2D: MockCanvas2DContext,
    Element: MockElement,
    Node: MockNode,
    Event: class MockEvent {
      constructor(type) {
        this.type = type;
      }
    },
    CustomEvent: class MockCustomEvent {
      constructor(type, init = {}) {
        this.type = type;
        this.detail = init.detail;
      }
    },
    Image: class MockImage {
      constructor() {
        this.src = "";
        this.width = 0;
        this.height = 0;
      }
    },
    MutationObserver: class {
      observe() {}
      disconnect() {}
    },
    ResizeObserver: class {
      observe() {}
      disconnect() {}
    },
    getComputedStyle: (el) => (el && el.style ? el.style : createStyleObject()),
    requestAnimationFrame: () => 0,
    cancelAnimationFrame: () => {},
    setTimeout: () => 0,
    clearTimeout: () => {},
    setInterval: () => 0,
    clearInterval: () => {},
    addEventListener(type, fn) {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
    removeEventListener(type, fn) {
      const list = winListeners.get(type);
      if (!list) return;
      const idx = list.indexOf(fn);
      if (idx >= 0) list.splice(idx, 1);
    },
    console: {
      log() {},
      info() {},
      warn() {},
      error() {},
      debug() {},
    },
    URL,
    Math,
    Date,
    JSON,
    Number,
    String,
    Boolean,
    Array,
    Object,
    Map,
    Set,
    WeakMap,
    WeakSet,
    Promise,
    Proxy,
    Reflect,
    Symbol,
    RegExp,
    Error,
    TypeError,
    RangeError,
    Float32Array,
    Float64Array,
    Int32Array,
    Uint8Array,
    Uint8ClampedArray,
    Uint16Array,
    Uint32Array,
    ArrayBuffer,
    DataView,
    parseInt,
    parseFloat,
    isNaN,
    isFinite,
  };
  win.window = win;
  win.self = win;
  win.globalThis = win;
  win.top = win;
  win.parent = win;

  const context = vm.createContext(win);

  for (const script of scripts) {
    await runScriptInContext(script, context, sceneDir, workspaceRoot);
  }

  doc.readyState = "complete";
  doc._dispatch("DOMContentLoaded");
  for (const fn of winListeners.get("load") || []) {
    fn({ type: "load" });
  }

  if (typeof win.__edopiSeek !== "function") {
    throw new Error("WINDOW_EDOPI_SEEK_NOT_DEFINED");
  }

  const loadedGlobals = {
    EDOPI: Boolean(win.EDOPI),
    paper: Boolean(win.paper),
    PIXI: Boolean(win.PIXI),
    THREE: Boolean(win.THREE),
    p5: Boolean(win.p5),
  };

  function runOrder(frameList) {
    const results = [];
    for (const f of frameList) {
      win.__edopiSeek(Number(f));
      const snap = serializeDomSnapshot(doc);
      const digest = hashSnapshot(snap);
      results.push({ frame: Number(f), hash: digest });
    }
    return results;
  }

  const forwardRuns = runOrder(orders.forward || []);
  const backwardRuns = runOrder(orders.backward || []);
  const randomRuns = runOrder(orders.random || []);

  process.stdout.write(
    JSON.stringify({
      ok: true,
      nodeVersion: process.version,
      loadedGlobals,
      runs: {
        forward: forwardRuns,
        backward: backwardRuns,
        random: randomRuns,
      },
    })
  );
}

main().catch((err) => {
  process.stdout.write(
    JSON.stringify({
      ok: false,
      nodeVersion: process.version,
      error: err && err.stack ? err.stack : String(err),
    })
  );
  process.exit(1);
});
