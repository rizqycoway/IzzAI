import type { Bilingual } from "../errors";

export type Option = { id: string; label: Bilingual; prompt?: string };
const o = (id: string, ms: string, en: string, prompt?: string): Option => ({ id, label: { ms, en }, prompt });

export const STYLES = [
  o("cinematic", "Sinematik realistik", "Cinematic realistic", "cinematic realistic film still, natural depth of field, rich color grading"),
  o("photo", "Fotorealistik", "Photorealistic", "photorealistic, true-to-life detail, natural light"),
  o("2d", "Animasi 2D", "2D animation", "2D animation style, clean line art, flat expressive color"),
  o("3d", "Animasi 3D", "3D animation", "3D animated film style, soft global illumination, stylized characters"),
  o("scrapbook", "Dokumentari kertas skrap", "Paper scrapbook documentary", "handmade paper scrapbook collage, torn paper edges, tape, archival documentary feel"),
  o("motion", "Grafik gerakan", "Motion graphics", "motion graphics key frame, bold flat shapes, clear graphic composition"),
  o("anime", "Anime", "Anime", "anime illustration, detailed background art, expressive lighting"),
  o("watercolor", "Cat air", "Watercolor", "watercolor painting, soft washes, visible paper texture"),
  o("comic", "Ilustrasi komik", "Comic illustration", "comic book illustration, confident ink lines, dynamic shading"),
  o("historical", "Dokumentari sejarah", "Historical documentary", "historical documentary photography, period-accurate detail, subdued tones"),
];
export const CATEGORIES = [
  o("islamic", "Kisah Islamik", "Islamic stories"), o("prophets", "Nabi dan sejarah Islam", "Prophets and Islamic history"),
  o("world", "Sejarah dunia", "World history"), o("documentary", "Dokumentari", "Documentary"),
  o("educational", "Pendidikan", "Educational"), o("mystery", "Misteri", "Mystery"), o("fantasy", "Fantasi", "Fantasy"),
  o("lifestyle", "Gaya hidup", "Lifestyle"), o("product", "Iklan produk", "Product advertising"),
  o("cinematic", "Penceritaan sinematik", "Cinematic storytelling"), o("fiction", "Fiksyen", "Fiction"),
];
export const RATIOS = [
  o("9:16", "Menegak", "Portrait"), o("16:9", "Melebar", "Landscape"), o("1:1", "Segi empat", "Square"), o("4:5", "Potret", "Tall post"),
];
export const QUALITIES = [o("draft", "Draf", "Draft"), o("standard", "Standard", "Standard"), o("high", "Tinggi", "High")];
export const CAMERAS = [
  o("eye", "Paras mata", "Eye level", "eye-level shot"), o("low", "Sudut rendah", "Low angle", "low-angle shot"),
  o("high", "Sudut tinggi", "High angle", "high-angle shot"), o("wide", "Syot luas", "Wide shot", "wide establishing shot"),
  o("medium", "Syot sederhana", "Medium shot", "medium shot"), o("close", "Dekat", "Close-up", "close-up shot"),
  o("shoulder", "Atas bahu", "Over the shoulder", "over-the-shoulder shot"), o("top", "Dari atas", "Top-down", "top-down overhead shot"),
];
export const LIGHTS = [
  o("golden", "Senja keemasan", "Golden hour", "warm golden hour light"), o("soft", "Cahaya lembut", "Soft light", "soft diffused light"),
  o("dramatic", "Dramatik", "Dramatic", "dramatic high-contrast light"), o("night", "Malam", "Night", "moonlit night with practical lights"),
  o("window", "Cahaya tingkap", "Window light", "directional window light"), o("backlit", "Cahaya belakang", "Backlit", "backlit with rim light"),
  o("overcast", "Mendung", "Overcast", "even overcast daylight"),
];
export const LIGHT_IDS = LIGHTS.map((l) => l.id);
export const phrase = (list: Option[], id: string) => list.find((x) => x.id === id)?.prompt ?? id;
