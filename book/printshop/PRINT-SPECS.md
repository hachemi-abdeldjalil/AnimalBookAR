# Yalla Book: print specifications · Cahier des charges d'impression

Seven children's books, each a stapled A4 booklet (saddle-stitched).
Sept livres pour enfants, chacun en cahier A4 agrafé (piqûre à cheval).

| Book · Livre | Folder · Dossier | AR pages | Interior + cover · Intérieur + couverture | Total pages |
|---|---|---|---|---|
| Animals | `animals/` | 14 | 16 + 4 | 20 |
| Cars and trucks | `cars/` | 9 | 12 + 4 | 16 |
| Arabic letters | `letters_ar/` | 28 | 32 + 4 | 36 |
| Colours | `colors/` | 10 | 12 + 4 | 16 |
| Algeria | `algeria/` | 11 | 12 + 4 | 16 |
| Shapes | `shapes/` | 10 | 12 + 4 | 16 |
| Numbers | `numbers/` | 10 | 12 + 4 | 16 |

## Files · Fichiers

Each folder has two print-ready PDFs:
- `<book>-cover-CMYK.pdf`: 4 pages, in this order: 1 front cover, 2 inside front, 3 inside back, 4 back cover.
- `<book>-interior-CMYK.pdf`: the interior pages in reading order (a multiple of 4).
- `<book>-preview.jpg`: back and front cover side by side, for checking only.

Chaque dossier contient : couverture 4 pages (1re, 2e, 3e, 4e de couverture) et intérieur (multiple de 4),
plus un aperçu JPG.

## Technical · Technique

| | |
|---|---|
| Trim size · Format fini | A4, 210 × 297 mm, portrait |
| Bleed · Fond perdu | 3 mm on every side (PDF page 228 × 315 mm, TrimBox and BleedBox set) |
| Crop marks · Traits de coupe | yes, outside the bleed |
| Colour · Couleur | CMYK (converted from RGB with Ghostscript), 4/4 |
| Images | 300 dpi |
| Binding · Reliure | saddle stitch, 2 staples · piqûre à cheval, 2 agrafes |
| Suggested paper · Papier conseillé | cover 250–300 g/m² gloss or silk, interior 150–170 g/m² silk (matte/silk reduces glare for the camera) · couverture 250–300 g couché brillant/satiné, intérieur 150–170 g couché satiné |
| Finish · Finition | cover: matte or soft-touch lamination recommended · pelliculage mat conseillé |

## Important for the app · Important pour l'application

The pages are also pictures the Yalla Book app recognises with the camera.
Please print them as supplied: **no scaling, no cropping inside the trim, no colour "enhancement"**.
A slight colour difference is fine.

Les pages sont reconnues par l'application via la caméra : imprimer tel quel,
**sans mise à l'échelle, sans recadrage, sans retouche des couleurs**.

## Barcode · Code-barres

The back cover has an empty white box (46 × 28 mm, bottom right) for an EAN/ISBN barcode if you sell
the books in shops. Leave it white if there is no barcode.
La 4e de couverture comporte un cadre blanc (46 × 28 mm) pour un code-barres EAN/ISBN.

Contact: hachemi.abdeldjalil.pro@gmail.com
