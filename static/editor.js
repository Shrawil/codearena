const key = id => "draft:" + document.body.dataset.user + ":" + id;
const editors = new WeakMap();

document.querySelectorAll("textarea[data-draft]").forEach(area => {
  try { area.value = localStorage.getItem(key(area.dataset.draft)) || ""; } catch (e) {}
  const editor = CodeMirror.fromTextArea(area, {
    mode: "python", lineNumbers: true, indentUnit: 4,
    extraKeys: {
      Tab: cm => cm.somethingSelected() ? cm.indentSelection("add") : cm.replaceSelection("    "),
      Esc: () => area.form.querySelector("button").focus(),
    },
  });
  editors.set(area.form, editor);
  editor.on("change", () => {
    try { localStorage.setItem(key(area.dataset.draft), editor.getValue()); } catch (e) {}
  });
  if (area.form) {
    area.form.addEventListener("submit", () => editor.save());
  }
});

// Reuse a single Pyodide worker across runs; only terminate it on timeout or error.
const WORKER_URL = "/static/runner.js?v=2";
let sharedWorker = null;
let workerReady = false;
const runButtons = Array.from(document.querySelectorAll("[data-run]"));

function resetWorker() {
  if (sharedWorker) {
    sharedWorker.terminate();
    sharedWorker = null;
  }
  workerReady = false;
}

function setButtonsDisabled(disabled) {
  runButtons.forEach(btn => { btn.disabled = disabled; });
}

function runCode(code, input, show, done) {
  let timer;
  let finished = false;
  const finish = (text, killWorker) => {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    if (killWorker) resetWorker();
    show(text);
    done();
  };

  const startExecution = worker => {
    clearTimeout(timer);
    show("Running…");
    timer = setTimeout(() => finish("Stopped: ran for more than 5 seconds.", true), 5000);
    try {
      worker.postMessage({ code, input });
    } catch (error) {
      finish("Could not send code to Python: " + (error && error.message ? error.message : String(error)), true);
    }
  };

  try {
    if (!sharedWorker) {
      workerReady = false;
      sharedWorker = new Worker(WORKER_URL);
    }
  } catch (error) {
    finish("Could not start Python runner: " + (error && error.message ? error.message : String(error)), true);
    return;
  }

  const worker = sharedWorker;
  worker.onerror = event => {
    const detail = event && event.message ? " (" + event.message + ")" : "";
    finish("Python could not run" + detail + ". Check your internet connection.", true);
  };
  worker.onmessage = event => {
    if (event.data.error) {
      finish(event.data.error, true);
    } else if (event.data.ready) {
      workerReady = true;
      startExecution(worker);
    } else {
      finish(event.data.output || "(no output)", false);
    }
  };

  if (workerReady) {
    startExecution(worker);
  } else {
    show("Loading Python…");
    timer = setTimeout(() => finish("Python did not load. Check your internet connection.", true), 60000);
  }
}

runButtons.forEach(button => {
  button.addEventListener("click", () => {
    const form = button.form;
    const output = form.querySelector("[data-output], pre[role='status']");
    const show = text => { output.hidden = false; output.textContent = text; };
    const editor = editors.get(form);
    const codeArea = form.querySelector("textarea[name='code']");
    const inputArea = form.querySelector("[data-input]");
    const code = editor ? editor.getValue() : (codeArea ? codeArea.value : "");
    const input = inputArea ? inputArea.value : "";
    setButtonsDisabled(true);
    runCode(code, input, show, () => setButtonsDisabled(false));
  });
});
