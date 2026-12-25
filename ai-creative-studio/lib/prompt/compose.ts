import { CAMERAS, LIGHTS, STYLES, phrase } from "./options";

export type CharacterTraits = { name: string; description: string; face: string; hair: string; clothing: string; accessories: string; age: string; personality: string };

/** The same words every time, because repeating one fixed description is what keeps a character recognisable. */
export function characterSheet(c: CharacterTraits): string {
  const traits = [
    ["age", c.age], ["face", c.face], ["hair", c.hair], ["wearing", c.clothing], ["accessories", c.accessories], ["demeanour", c.personality],
  ].filter(([, v]) => v.trim()).map(([k, v]) => `${k}: ${v.trim()}`);
  return `${c.name}${c.description.trim() ? `, ${c.description.trim()}` : ""}${traits.length ? ` (${traits.join("; ")})` : ""}`;
}

export function characterBlock(characters: CharacterTraits[], hasReferences: boolean): string {
  if (!characters.length) return "";
  return `Characters, keep each one identical in every image: ${characters.map(characterSheet).join(". ")}.` +
    (hasReferences ? " Match the faces, hair and clothing in the reference images exactly." : "");
}

const sentence = (text: string) => { const t = text.trim(); return !t ? "" : /[.!?]$/.test(t) ? t : `${t}.`; };

export function composePrompt(parts: {
  subject: string; background?: string; style?: string; camera?: string; lighting?: string; characters?: CharacterTraits[]; hasReferences?: boolean;
}): string {
  return [
    sentence(parts.subject),
    parts.background?.trim() ? sentence(`Setting: ${parts.background.trim()}`) : "",
    characterBlock(parts.characters ?? [], !!parts.hasReferences),
    sentence([parts.camera && phrase(CAMERAS, parts.camera), parts.lighting && phrase(LIGHTS, parts.lighting)].filter(Boolean).join(", ")),
    parts.style ? sentence(`Style: ${phrase(STYLES, parts.style)}`) : "",
  ].filter(Boolean).join(" ");
}
