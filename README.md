# SlipSurfaceIQ Bearing

Bağımsız, yerel **Python / PySide6** geoteknik mühendislik masaüstü uygulaması (**Temel Taşıma Gücü** · LE tarzı arayüz · Açık / Koyu tema · TR / EN).

Standalone native **Python / PySide6** geotechnical desktop application (**Bearing Capacity**).

---

## Özellikler / Features

- **Mühendislik Motoru**: Yüzeysel temel taşıma gücü, tabakalı zemin, kaya ve sismik analiz (Shallow foundation bearing capacity, layered soil, rock and seismic analysis).
- **Gömülü İnteraktif Grafikler**: PySide6 içine doğrudan gömülü Matplotlib (`FigureCanvasQTAgg`) ile yakınlaştırma, kaydırma, sıfırlama, canlı koordinat okuma ve PNG kaydı.
- **Parametrik ve Güvenilirlik Çalışması**: OAT, LHS ve Monte Carlo örneklemesi, ilerleme çubuğu, tornado/histogram/saçılım grafikleri ve CSV/XLSX dışa aktarma.
- **Raporlama ve Proje Dosyaları**: Tek tıkla **PDF**, **HTML** ve **DOCX** hesap raporu dışa aktarma; `.bearing` / `.json` proje kaydetme ve açma.
- **Arayüz**: **SlipSurfaceIQ LE** tarzı çalışma kabuğu — iş akışı adımları, adıma göre değişen bağlam araç çubukları, solda ikon rayı ve durum çubuğu; **açık / koyu tema** ve canlı **Türkçe / English** dil geçişi (Source Sans 3 fontu pakete dahil).

---

## Ekran Görüntüleri / Screenshots

| Açık tema — Özet ve KPI Kartları | Açık tema — İnteraktif Grafikler |
| --- | --- |
| ![Summary (light)](docs/screenshots/bearing-summary-light.png) | ![Chart (light)](docs/screenshots/bearing-chart-light.png) |

| Koyu tema — Özet | Koyu tema — Grafikler |
| --- | --- |
| ![Summary (dark)](docs/screenshots/bearing-summary-dark.png) | ![Chart (dark)](docs/screenshots/bearing-chart-dark.png) |

| Zemin profili adımı ve bağlam araç çubuğu |
| --- |
| ![Soil profile step](docs/screenshots/bearing-soil-light.png) |

---

## Kurulum ve Çalıştırma / Install & Run

```bash
python -m pip install -r requirements.txt
python main.py
```

Diğer komutlar:

```bash
python main.py --lang en
python main.py gui project.bearing
python -m bearing_app
python main.py example -o demo.bearing
python main.py --lang tr run demo.bearing -o rapor.pdf
```

---

## Testler / Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
ruff check main.py bearing_app tests scripts
```

---

## Lisans / License

Copyright © 2026 **Hasan Deniz Altuntaş**.
Özgün kaynak kodu **GNU Affero General Public License, Version 3 only (`AGPL-3.0-only`)** ile lisanslanmıştır. Bkz. [LICENSE](LICENSE), [NOTICE](NOTICE) ve [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
