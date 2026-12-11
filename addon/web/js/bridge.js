/* Promise wrapper around Anki's pycmd bridge. In the preview harness,
 * window.__mockBridge(cmd, args) answers instead of Python. */
(function () {
  "use strict";
  function call(cmd, args) {
    var payload = Object.assign({ cmd: cmd }, args || {});
    return new Promise(function (resolve, reject) {
      if (window.__mockBridge) {
        Promise.resolve(window.__mockBridge(cmd, args || {})).then(function (res) {
          if (res && res.error) reject(res); else resolve(res);
        }, reject);
        return;
      }
      if (typeof pycmd !== "function") {
        reject({ error: "The bridge to Anki is not ready yet." });
        return;
      }
      pycmd(JSON.stringify(payload), function (res) {
        if (res && res.error) reject(res); else resolve(res);
      });
    });
  }
  window.Bridge = { call: call };
})();
