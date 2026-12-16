// FIT gym — рисунки на уредите, текст за гласа, килограми от миналия път по упражнение
import { readFileSync } from "fs";
import vm from "vm";
import assert from "assert";
const ctx = { console }; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(readFileSync(new URL("../www/fit-core.js", import.meta.url), "utf8"), ctx);
vm.runInContext(readFileSync(new URL("../www/fit-gym.js", import.meta.url), "utf8"), ctx);
const FC = ctx.FITCore || ctx.window?.FITCore, G = ctx.FITGym;
let n = 0; const t = (name, f) => { f(); n++; console.log("✓ " + name); };

t("всеки уред от библиотеката има своя рисунка", () => {
  for (const id of ["legpress","lat","row","cable","smith","db","pec","curl","ext","chest","abs","tread","bike","ellip"]) assert.equal(G.iconKey(id, "legs"), id);
  assert.equal(G.iconKey("u123", "cardio"), "_cardio");
  assert.equal(G.iconKey("bw-push-1", "chest"), "_body");
  assert.ok(G.svg("legpress", "legs").startsWith("<svg"));
});
t("гласът казва серия, уред и килограми", () => {
  assert.equal(G.cueText("end", { setNo: 3, name: "Лег преса", kg: 40 }), "Време е. Серия 3. Лег преса, 40 килограма.");
  assert.equal(G.cueText("end", { setNo: 2, name: "Кабелна кула", kg: 12.5 }), "Време е. Серия 2. Кабелна кула, 12,5 килограма.");
  assert.equal(G.cueText("end", { setNo: 1, name: "Бягаща пътека", kg: 0, cardio: true }), "Време е. Серия 1. Бягаща пътека.");
  assert.equal(G.cueText("next", { name: "Гребна машина", kg: 30 }), "Следва Гребна машина, 30 килограма.");
});
t("килограмите от миналия път са по упражнение, после по уред", () => {
  const sess = (name, kg, at) => ({ exercises: [{ id: "e1", name, machineId: "cable" }], sets: [{ exerciseId: "e1", machineId: "cable", state: "completed", weightKg: kg, reps: 10, endedAt: at }] });
  const all = [sess("Кросоувър", 15, "2026-12-01T10:00:00Z"), sess("Лицево придърпване", 25, "2026-12-10T10:00:00Z")];
  assert.equal(FC.lastFor(all, "cable", "Кросоувър").weightKg, 15);       // своето упражнение, не последното на уреда
  assert.equal(FC.lastFor(all, "cable", "Лицево придърпване").weightKg, 25);
  assert.equal(FC.lastFor(all, "cable", "Ново упражнение").weightKg, 25); // ново → последното на уреда
  assert.equal(FC.lastFor(all, "legpress", "Лег преса"), null);
});
console.log(`test_gym: ${n} теста минават`);
