import { expect, it } from "vitest";
import { buildAssistPrompt, parseAssist } from "@/lib/prompt/assist";
import { composePrompt } from "@/lib/prompt/compose";

const who = { name: "Mak Som", description: "", face: "", hair: "grey bun", clothing: "blue baju kurung", accessories: "", age: "60", personality: "" };
it("adds the same character description to any scene", () => {
  const a = composePrompt({ subject: "At the market", style: "cinematic", characters: [who], hasReferences: true }); const b = composePrompt({ subject: "On a boat", characters: [who] });
  const sheet = "Mak Som (age: 60; hair: grey bun; wearing: blue baju kurung)";
  expect(a).toContain(sheet); expect(b).toContain(sheet); expect(a).toContain("reference images"); expect(b).not.toContain("reference images");
});
it("leaves out empty parts", () => expect(composePrompt({ subject: "A cat" })).toBe("A cat."));
it("adds the depiction rule to Islamic categories only", () => {
  const ask = (category: string) => buildAssistPrompt({ action: "story", idea: "x", category, style: "2d", ratio: "9:16", sceneCount: 3, language: "ms" }).system;
  expect(ask("prophets")).toMatch(/Never depict prophets/); expect(ask("mystery")).not.toMatch(/prophets/);
});
it("accepts fenced JSON, clears unknown cameras, and rejects broken answers", () => {
  const story = parseAssist("story", '```json\n{"title":"T","outline":"O","main_prompt":"M","scenes":[{"title":"S","description":"D","image_prompt":"P","camera_angle":"drone","lighting":"soft"}]}\n```');
  expect(story.scenes[0]).toMatchObject({ camera_angle: "", lighting: "soft", characters: [] });
  expect(() => parseAssist("story", '{"title":"T"}')).toThrow(); expect(() => parseAssist("ideas", "sorry")).toThrow();
});
