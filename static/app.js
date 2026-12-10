const $ = (s) => document.querySelector(s);
const input = $("#json-input");
if ($("#format-json")) {
  $("#format-json").addEventListener("click", () => {
    try { input.value = JSON.stringify(JSON.parse(input.value), null, 2); $("#json-status").textContent = "✓ Valid JSON — formatted successfully."; $("#json-status").className="tool-status good"; }
    catch(e) { $("#json-status").textContent = "Invalid JSON: " + e.message; $("#json-status").className="tool-status bad"; }
  });
  $("#clear-json").addEventListener("click", () => { input.value=""; $("#json-status").textContent=""; });
}
if ($("#generate-password")) {
  $("#generate-password").addEventListener("click", () => {
    const len = Math.max(12, Math.min(64, Number($("#pw-length").value) || 20));
    const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*()-_=+";
    const bytes = new Uint32Array(len); crypto.getRandomValues(bytes);
    $("#pw-output").textContent = Array.from(bytes, b => chars[b % chars.length]).join("");
    $("#pw-status").textContent = "Generated locally. Store it in a trusted password manager.";
  });
  $("#copy-password").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("#pw-output").textContent); $("#pw-status").textContent="Copied to clipboard."; }
    catch { $("#pw-status").textContent="Clipboard access unavailable. Select and copy the password manually."; }
  });
}