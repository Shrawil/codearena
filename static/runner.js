// Web Worker: runs the player's own code in their own browser. Not used for verdicts.
const BASE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
const HARNESS = `
import io, sys, traceback

class Capped(io.StringIO):
    def write(self, text):
        if self.tell() + len(text) > 10000:
            super().write(text[:max(0, 10000 - self.tell())])
            raise RuntimeError("Output limit exceeded")
        return super().write(text)

def run(code, data):
    out = Capped()
    old = sys.stdin, sys.stdout, sys.stderr
    sys.stdin, sys.stdout, sys.stderr = io.StringIO(data), out, out
    try:
        exec(compile(code, "main.py", "exec"), {"__name__": "__main__"})
    except SystemExit:
        pass
    except BaseException as error:
        text = "".join(traceback.format_exception_only(type(error), error))
        line = [f.lineno for f in traceback.extract_tb(error.__traceback__) if f.filename == "main.py"]
        out.seek(0, 2)
        io.StringIO.write(out, (f"Line {line[-1]}: " if line else "") + text)
    finally:
        sys.stdin, sys.stdout, sys.stderr = old
    return out.getvalue()
`;

let ready = null;
try {
  importScripts(BASE + "pyodide.js");
  ready = loadPyodide({ indexURL: BASE })
    .then(py => {
      py.runPython(HARNESS);
      self.postMessage({ ready: true });
      return py;
    })
    .catch(error => {
      const msg = error && error.message ? error.message : String(error);
      self.postMessage({ error: "Python failed to load: " + msg });
      ready = null;
      return null;
    });
} catch (error) {
  const msg = error && error.message ? error.message : String(error);
  self.postMessage({ error: "Python failed to load: " + msg });
}

self.onmessage = async event => {
  if (!ready) {
    self.postMessage({ error: "Python is not loaded. Please try again." });
    return;
  }
  try {
    const py = await ready;
    if (!py) return;
    const run = py.globals.get("run");
    try {
      self.postMessage({ output: run(event.data.code, event.data.input) });
    } finally {
      run.destroy();
    }
  } catch (error) {
    const msg = error && error.message ? error.message : String(error);
    self.postMessage({ error: "Python could not run: " + msg });
  }
};
