// Chrome DevTools Protocol transport for the running Antigravity desktop app.
// Discovery -> WebSocket -> Runtime.evaluate / Input.insertText / Network.*
// Authentication stays entirely inside Antigravity; this never touches credentials.
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const APPDATA = process.env.APPDATA || join(process.env.USERPROFILE || "", "AppData", "Roaming");
export const PORT_FILE = process.env.ANTIGRAVITY_PORT_FILE
  || join(APPDATA, "Antigravity", "DevToolsActivePort");

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Read DevToolsActivePort, then ask the CDP HTTP endpoint for a live page target. */
export async function discover() {
  let raw;
  try {
    raw = await readFile(PORT_FILE, "utf8");
  } catch {
    throw new Error(
      `Antigravity DevTools port file not found at ${PORT_FILE}. Start the Antigravity desktop app first.`
    );
  }
  const [portLine] = raw.trim().split(/\r?\n/);
  const port = Number(portLine);
  if (!Number.isInteger(port) || port <= 0) {
    throw new Error(`Antigravity DevTools port is unreadable (got ${JSON.stringify(portLine)})`);
  }

  let targets;
  try {
    const response = await fetch(`http://127.0.0.1:${port}/json/list`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    targets = await response.json();
  } catch (error) {
    throw new Error(
      `Antigravity DevTools discovery failed on port ${port}: ${error.message}. `
      + `The app is not running, or its debug port is not reachable on localhost.`
    );
  }

  const page = targets.find((t) => t.type === "page" && /127\.0\.0\.1/.test(t.url || ""))
    || targets.find((t) => t.type === "page");
  if (!page?.webSocketDebuggerUrl) {
    throw new Error(`No live Antigravity page target found among ${targets.length} CDP target(s)`);
  }
  return { port, page, targets };
}

export class CdpClient {
  constructor(url) {
    this.url = url;
    this.nextId = 1;
    this.pending = new Map();
    this.socket = null;
    this.closed = false;
    this.eventHandlers = new Set();
  }

  onEvent(handler) {
    this.eventHandlers.add(handler);
    return () => this.eventHandlers.delete(handler);
  }

  async connect() {
    this.socket = new WebSocket(this.url);

    this.socket.addEventListener("message", (event) => {
      let message;
      try {
        message = JSON.parse(event.data);
      } catch {
        return;
      }
      if (message.method) {
        for (const handler of this.eventHandlers) {
          try {
            handler(message);
          } catch {
            /* a bad listener must never break the transport */
          }
        }
        return;
      }
      const pending = this.pending.get(message.id);
      if (!pending) return;
      this.pending.delete(message.id);
      clearTimeout(pending.timer);
      if (message.error) {
        pending.reject(new Error(message.error.message || JSON.stringify(message.error)));
      } else {
        pending.resolve(message.result);
      }
    });

    const markClosed = (reason) => {
      this.closed = true;
      for (const [id, pending] of this.pending) {
        clearTimeout(pending.timer);
        pending.reject(new Error(`Antigravity CDP connection ${reason}`));
        this.pending.delete(id);
      }
    };
    this.socket.addEventListener("close", () => markClosed("closed"));
    this.socket.addEventListener("error", () => markClosed("errored"));

    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("Timed out connecting to Antigravity DevTools")), 15000);
      this.socket.addEventListener("open", () => {
        clearTimeout(timer);
        resolve();
      }, { once: true });
      this.socket.addEventListener("error", () => {
        clearTimeout(timer);
        reject(new Error("Unable to connect to Antigravity DevTools"));
      }, { once: true });
    });

    this.closed = false;
    return this;
  }

  get alive() {
    return !this.closed && this.socket?.readyState === WebSocket.OPEN;
  }

  call(method, params = {}, timeoutMs = 30000) {
    if (!this.alive) return Promise.reject(new Error("Antigravity CDP connection is not open"));
    return new Promise((resolve, reject) => {
      const id = this.nextId++;
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`Antigravity CDP call ${method} timed out after ${timeoutMs}ms`));
      }, timeoutMs);
      this.pending.set(id, { resolve, reject, timer });
      try {
        this.socket.send(JSON.stringify({ id, method, params }));
      } catch (error) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(error);
      }
    });
  }

  /** Run JS inside the Antigravity renderer and return the value. */
  async evaluate(expression, { awaitPromise = true, timeoutMs = 30000 } = {}) {
    const response = await this.call("Runtime.evaluate", {
      expression,
      awaitPromise,
      returnByValue: true,
      userGesture: true,
    }, timeoutMs);
    if (response.exceptionDetails) {
      throw new Error(
        response.exceptionDetails.exception?.description
        || response.exceptionDetails.text
        || "Antigravity evaluation failed"
      );
    }
    return response.result?.value;
  }

  close() {
    this.closed = true;
    try {
      if (this.socket?.readyState === WebSocket.OPEN) this.socket.close();
    } catch {
      /* already gone */
    }
  }
}
