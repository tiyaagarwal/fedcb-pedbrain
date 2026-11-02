// Prints explainer.html to ../FedCB_PedBrain_Explained.pdf with Chromium.
// Run from the repository root:  node docs/explainer/build.js
const path = require("path");
const { chromium } = require("playwright");

(async () => {
  const src = path.resolve(__dirname, "explainer.html");
  const out = path.resolve(__dirname, "..", "FedCB_PedBrain_Explained.pdf");
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto("file://" + src, { waitUntil: "networkidle" });
  await page.evaluate(() => Promise.all([...document.images].map(
    (img) => img.complete ? null : new Promise((r) => { img.onload = img.onerror = r; }))));
  const broken = await page.evaluate(() =>
    [...document.images].filter((i) => !i.naturalWidth).map((i) => i.getAttribute("src")));
  if (broken.length) { console.error("missing images:", broken); process.exit(1); }
  await page.pdf({
    path: out,
    format: "A4",
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: "<div></div>",
    footerTemplate:
      '<div style="width:100%; font-family:Inter, sans-serif; font-size:7.5pt; color:#6b6b73; ' +
      'padding:0 14mm; display:flex; justify-content:space-between;">' +
      "<span>FedCB-PedBrain, explained</span>" +
      '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>',
    margin: { top: "13mm", bottom: "15mm", left: "14mm", right: "14mm" },
  });
  await browser.close();
  console.log("wrote", out);
})();
