<!DOCTYPE html>
<html lang="nl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>RK Haarlem Vieringen Agenda</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; max-width: 680px; margin: 40px auto; padding: 0 20px; color: #1f2937; line-height: 1.6; }
    h1 { color: #7c2d12; margin-bottom: 8px; }
    .card { border: 1px solid #e5e7eb; border-radius: 10px; padding: 16px 20px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
    .church-name { font-weight: 600; font-size: 1.05rem; }
    .actions { display: flex; gap: 8px; }
    a.btn, button { background: #7c2d12; color: white; border: none; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 0.9rem; cursor: pointer; }
    button.secondary { background: #f3f4f6; color: #1f2937; border: 1px solid #d1d5db; }
    .note { background: #fef3c7; padding: 12px 16px; border-radius: 8px; font-size: 0.9rem; margin-bottom: 24px; }
  </style>
</head>
<body>
  <h1>Vieringen Agenda – RK Haarlem & BOAZ</h1>
  <p>Kies uw parochiekerk om alle vieringen automatisch in uw Apple Agenda, Google Agenda of Outlook te zetten. De agenda wordt elke ochtend bijgewerkt vanaf <a href="https://rkhaarlem.nl/vieringen/">rkhaarlem.nl</a>.</p>
  <div class="note"><strong>Tip voor Google Agenda:</strong> Klik op <em>Kopieer link</em> en plak deze in Google Agenda op uw computer via <em>Andere agenda's (+) → Via URL</em>.</div>

  <div id="list"></div>

  <script>
    const base = "https://raw.githubusercontent.com/dising-max/rkhaarlem-calendar/main/";
    const feeds = [
      { name: "Alle kerken (compleet overzicht)", file: "rkhaarlem.ics" },
      { name: "St. Bavo Kathedraal (Haarlem)", file: "st-bavo-kathedraal.ics" },
      { name: "St. Joseph (Haarlem)", file: "st-joseph.ics" },
      { name: "Moeder van de Verlosser (Schalkwijk)", file: "moeder-van-de-verlosser.ics" },
      { name: "H. Antonius (Groenmarkt Haarlem)", file: "antonius-groenmarkt.ics" },
      { name: "H. Drie-Eenheid (Bloemendaal)", file: "drie-eenheid-bloemendaal.ics" },
      { name: "O.L.V. Onbevlekt Ontvangen (Overveen)", file: "olv-overveen.ics" },
      { name: "H. Antonius (Aerdenhout)", file: "antonius-aerdenhout.ics" },
      { name: "St. Agatha (Zandvoort)", file: "st-agatha-zandvoort.ics" }
    ];

    const list = document.getElementById("list");
    feeds.forEach(f => {
      const httpsUrl = base + f.file;
      const webcalUrl = httpsUrl.replace("https://", "webcal://");
      const div = document.createElement("div");
      div.className = "card";
      div.innerHTML = `
        <span class="church-name">${f.name}</span>
        <div class="actions">
          <a class="btn" href="${webcalUrl}">Open in Agenda</a>
          <button class="secondary" onclick="navigator.clipboard.writeText('${httpsUrl}'); this.textContent='Gekopieerd!'">Kopieer link</button>
        </div>
      `;
      list.appendChild(div);
    });
  </script>
</body>
</html>
